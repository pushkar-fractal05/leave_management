from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from ..extensions import db
from ..models import Employee
from ..utils import current_employee, is_valid_email

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/login")
def login():
    """Authenticate an employee.
    ---
    tags: [Authentication]
    consumes: [application/json]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [email, password]
          properties:
            email: {type: string, example: employee@example.com}
            password: {type: string, example: password}
    responses:
      200: {description: Access token and user identity}
      400: {description: Missing credentials}
      401: {description: Invalid credentials}
    """
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")
    if not email or not isinstance(password, str) or not password:
        return jsonify({"error": "Email and password are required."}), 400
    employee = Employee.query.filter_by(email=email).first()
    if employee is None or not employee.is_active or not employee.check_password(password):
        current_app.logger.warning("Login failed for email=%s", email)
        return jsonify({"error": "Invalid email or password."}), 401
    token = create_access_token(identity=str(employee.id))
    current_app.logger.info("Login successful employee_id=%s", employee.id)
    return jsonify({"access_token": token, "user": employee.to_dict()}), 200


@bp.get("/me")
@jwt_required()
def me():
    """Return the current authenticated employee.
    ---
    tags: [Authentication]
    security:
      - Bearer: []
    responses:
      200: {description: Current user}
      401: {description: Missing or invalid token}
    """
    employee = db.session.get(Employee, int(get_jwt_identity()))
    if employee is None or not employee.is_active:
        return jsonify({"error": "Account is unavailable."}), 401
    return jsonify({"user": employee.to_dict()}), 200


@bp.patch("/me")
@jwt_required()
def update_me():
    employee = current_employee()
    if employee is None or not employee.is_active:
        return jsonify({"error": "Account is unavailable."}), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return jsonify({"error": "A JSON object with profile fields is required."}), 400
    allowed = {"full_name", "email", "password"}
    if set(data) - allowed:
        return jsonify({"error": "Only full_name, email and password can be updated."}), 400

    updates = {}
    if "full_name" in data:
        name = data["full_name"]
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
            return jsonify({"error": "Name must be between 1 and 120 characters."}), 400
        updates["full_name"] = name.strip()
    if "email" in data:
        email = data["email"]
        if not isinstance(email, str):
            return jsonify({"error": "A valid email address is required."}), 400
        email = email.strip().lower()
        if not is_valid_email(email):
            return jsonify({"error": "A valid email address is required."}), 400
        existing = Employee.query.filter(Employee.email == email, Employee.id != employee.id).first()
        if existing:
            return jsonify({"error": "An account with that email already exists."}), 409
        updates["email"] = email
    if "password" in data:
        password = data["password"]
        if not isinstance(password, str) or not 12 <= len(password) <= 128:
            return jsonify({"error": "Password must be between 12 and 128 characters."}), 400
        employee.set_password(password)

    for field, value in updates.items():
        setattr(employee, field, value)
    db.session.commit()
    current_app.logger.info("Profile updated employee_id=%s", employee.id)
    return jsonify({"user": employee.to_dict()}), 200
