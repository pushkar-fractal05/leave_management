from datetime import date
from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required
from ..extensions import db, cache
from ..models import LeaveRequest
from ..utils import current_employee, roles_required


#leave workflow
bp = Blueprint("leaves", __name__, url_prefix="/api/leaves")
VALID_TYPES = {"Annual", "Casual", "Sick", "Unpaid"}


def parse_payload(data, partial=False):
    fields = ("leave_type", "start_date", "end_date", "reason")
    if not isinstance(data, dict):
        return None, "A JSON object is required."
    if not partial:
        missing = [field for field in fields if not str(data.get(field, "")).strip()]
        if missing:
            return None, f"Missing required fields: {', '.join(missing)}."
    values = {}
    for field in fields:
        if field not in data:
            continue
        value = data[field]
        if field == "leave_type":
            value = str(value).strip()
            if value not in VALID_TYPES:
                return None, "Leave type must be Annual, Casual, Sick or Unpaid."
        elif field in ("start_date", "end_date"):
            try:
                value = date.fromisoformat(str(value))
            except (TypeError, ValueError):
                return None, f"{field} must use YYYY-MM-DD format."
        else:
            value = str(value).strip()
            if not value:
                return None, "Reason cannot be empty."
            if len(value) > 1000:
                return None, "Reason must be 1000 characters or fewer."
        values[field] = value
    return values, None


def invalidate_leave_cache():
    cache.clear()


@bp.get("")
@roles_required("Admin", "Employee")
def list_leaves():
    """List leave requests for the current role and optional status.
    ---
    tags: [Leave Requests]
    parameters:
      - in: query
        name: status
        type: string
        required: false
    responses:
      200: {description: Scoped leave request list}
      401: {description: Authentication required}
    """
    employee = current_employee()
    status = request.args.get("status")
    if status and status not in {"Pending", "Approved", "Rejected"}:
        return jsonify({"error": "Invalid status filter."}), 400
    # Cache is partitioned by role, employee and filter so private data cannot cross users.
    key = f"leaves:{employee.role}:{employee.id}:{status or 'all'}"
    cached = cache.get(key)
    if cached is not None:
        current_app.logger.info("Leave list cache HIT actor_id=%s", employee.id)
        return jsonify({"items": cached, "source": "cache"}), 200
    current_app.logger.info("Leave list cache MISS actor_id=%s", employee.id)
    query = LeaveRequest.query
    if employee.role != "Admin":
        query = query.filter_by(employee_id=employee.id)
    if status:
        query = query.filter_by(status=status)
    rows = query.order_by(LeaveRequest.created_at.desc()).all()
    items = [row.to_dict(include_employee=employee.role == "Admin") for row in rows]
    cache.set(key, items, timeout=30)
    return jsonify({"items": items, "source": "database"}), 200


@bp.post("")
@roles_required("Employee")
def create_leave():
    """Create a leave request for the authenticated employee.
    ---
    tags: [Leave Requests]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [leave_type, start_date, end_date, reason]
          properties:
            leave_type: {type: string, example: Casual}
            start_date: {type: string, example: "2027-02-01"}
            end_date: {type: string, example: "2027-02-02"}
            reason: {type: string, example: Personal work}
    responses:
      201: {description: Request created}
      400: {description: Invalid input}
      403: {description: Employee role required}
    """
    employee = current_employee()
    values, error = parse_payload(request.get_json(silent=True))
    if error:
        return jsonify({"error": error}), 400
    if values["end_date"] < values["start_date"]:
        return jsonify({"error": "End date cannot be before start date."}), 400
    leave = LeaveRequest(employee_id=employee.id, **values)
    db.session.add(leave)
    db.session.commit()
    invalidate_leave_cache()
    current_app.logger.info("Leave created request_id=%s actor_id=%s", leave.id, employee.id)
    return jsonify({"item": leave.to_dict()}), 201


@bp.get("/<int:leave_id>")
@roles_required("Admin", "Employee")
def get_leave(leave_id):
    """Get one request; Admin or owner only.
    ---
    tags: [Leave Requests]
    parameters:
      - in: path
        name: leave_id
        type: integer
        required: true
    responses:
      200: {description: Leave request}
      404: {description: Request not found or not accessible}
    """
    employee = current_employee()
    leave = db.session.get(LeaveRequest, leave_id)
    if leave is None:
        return jsonify({"error": "Leave request not found."}), 404
    if employee.role != "Admin" and leave.employee_id != employee.id:
        current_app.logger.warning("Ownership denied request_id=%s actor_id=%s", leave_id, employee.id)
        return jsonify({"error": "Leave request not found."}), 404
    return jsonify({"item": leave.to_dict(include_employee=employee.role == "Admin")}), 200


@bp.route("/<int:leave_id>", methods=["PUT", "PATCH"])
@roles_required("Employee")
def update_leave(leave_id):
    """Update permitted fields on an owned Pending request.
    ---
    tags: [Leave Requests]
    parameters:
      - in: path
        name: leave_id
        type: integer
        required: true
      - in: body
        name: body
        schema:
          type: object
          properties:
            reason: {type: string}
            leave_type: {type: string}
            start_date: {type: string}
            end_date: {type: string}
    responses:
      200: {description: Request updated}
      400: {description: Invalid update}
      404: {description: Request not found}
    """
    employee = current_employee()
    leave = db.session.get(LeaveRequest, leave_id)
    if leave is None or leave.employee_id != employee.id:
        return jsonify({"error": "Leave request not found."}), 404
    if leave.status != "Pending":
        return jsonify({"error": "Only Pending requests can be edited."}), 400
    data = request.get_json(silent=True) or {}
    forbidden = {"status", "admin_comment", "employee_id"}.intersection(data)
    if forbidden:
        return jsonify({"error": "You cannot change status, admin_comment or employee_id."}), 400
    values, error = parse_payload(data, partial=True)
    if error:
        return jsonify({"error": error}), 400
    start = values.get("start_date", leave.start_date)
    end = values.get("end_date", leave.end_date)
    if end < start:
        return jsonify({"error": "End date cannot be before start date."}), 400
    for key, value in values.items():
        setattr(leave, key, value)
    db.session.commit()
    invalidate_leave_cache()
    current_app.logger.info("Leave updated request_id=%s actor_id=%s", leave.id, employee.id)
    return jsonify({"item": leave.to_dict()}), 200


@bp.delete("/<int:leave_id>")
@roles_required("Employee")
def cancel_leave(leave_id):
    """Cancel an owned Pending request.
    ---
    tags: [Leave Requests]
    parameters:
      - in: path
        name: leave_id
        type: integer
        required: true
    responses:
      200: {description: Request cancelled}
      400: {description: Request is not Pending}
      404: {description: Request not found}
    """
    employee = current_employee()
    leave = db.session.get(LeaveRequest, leave_id)
    if leave is None or leave.employee_id != employee.id:
        return jsonify({"error": "Leave request not found."}), 404
    if leave.status != "Pending":
        return jsonify({"error": "Only Pending requests can be cancelled."}), 400
    db.session.delete(leave)
    db.session.commit()
    invalidate_leave_cache()
    current_app.logger.info("Leave cancelled request_id=%s actor_id=%s", leave_id, employee.id)
    return jsonify({"message": "Leave request cancelled."}), 200


@bp.patch("/<int:leave_id>/decision")
@roles_required("Admin")
def decide_leave(leave_id):
    """Approve or reject a Pending request (Admin only).
    ---
    tags: [Leave Requests]
    parameters:
      - in: path
        name: leave_id
        type: integer
        required: true
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [status]
          properties:
            status: {type: string, enum: [Approved, Rejected]}
            admin_comment: {type: string}
    responses:
      200: {description: Decision saved}
      400: {description: Invalid decision or non-Pending request}
      403: {description: Admin role required}
      404: {description: Request not found}
    """
    employee = current_employee()
    leave = db.session.get(LeaveRequest, leave_id)
    if leave is None:
        return jsonify({"error": "Leave request not found."}), 404
    if leave.status != "Pending":
        return jsonify({"error": "Only Pending requests can be decided."}), 400
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in {"Approved", "Rejected"}:
        return jsonify({"error": "Status must be Approved or Rejected."}), 400
    comment = data.get("admin_comment")
    if comment is not None and len(str(comment)) > 1000:
        return jsonify({"error": "Admin comment must be 1000 characters or fewer."}), 400
    leave.status = status
    leave.admin_comment = str(comment).strip() if comment is not None else None
    db.session.commit()
    invalidate_leave_cache()
    current_app.logger.info("Leave %s request_id=%s actor_id=%s", status.lower(), leave.id, employee.id)
    return jsonify({"item": leave.to_dict(include_employee=True)}), 200
