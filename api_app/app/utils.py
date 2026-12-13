from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from .models import Employee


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
                return jsonify({"error": "You do not have permission to perform this action."}), 403
            return function(*args, **kwargs)
        return wrapped
    return decorator
