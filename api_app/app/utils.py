from functools import wraps
import re
from flask import current_app, jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from .models import Employee

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(value):
    return isinstance(value, str) and len(value) <= 255 and EMAIL_PATTERN.fullmatch(value) is not None


def current_employee():
    identity = get_jwt_identity()
    return db_get_employee(identity)


def db_get_employee(identity):
    from .extensions import db
    try:
        return db.session.get(Employee, int(identity))
    except (TypeError, ValueError):
        return None


def roles_required(*roles):
    def decorator(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            verify_jwt_in_request()
            employee = current_employee()
            if employee is None or not employee.is_active:
                return jsonify({"error": "Account is unavailable."}), 401
            if employee.role not in roles:
                current_app.logger.warning(
                    "Authorization denied employee_id=%s role=%s",
                    employee.id,
                    employee.role,
                )
                return jsonify({"error": "You do not have permission to perform this action."}), 403
            return function(*args, **kwargs)
        return wrapped
    return decorator
