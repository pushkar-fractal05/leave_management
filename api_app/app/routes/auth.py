from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from ..extensions import db
from ..models import Employee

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
