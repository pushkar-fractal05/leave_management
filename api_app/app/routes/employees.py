from flask import Blueprint, current_app, jsonify, request

from ..extensions import db
from ..models import Employee
from ..utils import current_employee, is_valid_email, roles_required


bp = Blueprint("employees", __name__, url_prefix="/api/employees")


@bp.get("")
@roles_required("Admin")
def list_employees():
    employees = Employee.query.order_by(Employee.full_name.asc()).all()
    return jsonify({"items": [employee.to_dict() for employee in employees]}), 200


@bp.post("")
@roles_required("Admin")
def create_employee():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON object is required."}), 400

    full_name = data.get("full_name")
    email = data.get("email")
    password = data.get("password")
    if not isinstance(full_name, str) or not full_name.strip() or len(full_name.strip()) > 120:
        return jsonify({"error": "Name must be between 1 and 120 characters."}), 400
    if not isinstance(email, str):
        return jsonify({"error": "A valid email address is required."}), 400
    email = email.strip().lower()
    if not is_valid_email(email):
        return jsonify({"error": "A valid email address is required."}), 400
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        return jsonify({"error": "Password must be between 12 and 128 characters."}), 400
    if Employee.query.filter_by(email=email).first():
        return jsonify({"error": "An account with that email already exists."}), 409

    employee = Employee(full_name=full_name.strip(), email=email, role="Employee", is_active=True)
    employee.set_password(password)
    db.session.add(employee)
    db.session.commit()
    current_app.logger.info(
        "Employee created employee_id=%s actor_id=%s", employee.id, current_employee().id
    )
    return jsonify({"item": employee.to_dict()}), 201