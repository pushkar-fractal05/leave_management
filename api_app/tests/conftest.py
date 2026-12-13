import pytest
from api_app.app import create_app
from api_app.app.extensions import db
from api_app.app.models import Employee, LeaveRequest


@pytest.fixture()
def app(tmp_path):
    test_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'api-test.db'}",
        "JWT_SECRET_KEY": "test-jwt-secret",
        "SECRET_KEY": "test-secret",
        "CACHE_TYPE": "SimpleCache",
    })
    with test_app.app_context():
        db.create_all()
        admin = Employee(full_name="Admin User", email="admin@example.com", role="Admin")
        admin.set_password("Admin-password-123")
        employee = Employee(full_name="Employee One", email="one@example.com", role="Employee")
        employee.set_password("Employee-password-123")
        other = Employee(full_name="Employee Two", email="two@example.com", role="Employee")
        other.set_password("Employee-password-123")
        db.session.add_all([admin, employee, other])
        db.session.commit()
        yield test_app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def tokens(client):
    result = {}
    for role, email, password in [
        ("admin", "admin@example.com", "Admin-password-123"),
        ("employee", "one@example.com", "Employee-password-123"),
        ("other", "two@example.com", "Employee-password-123"),
    ]:
        response = client.post("/api/auth/login", json={"email": email, "password": password})
        result[role] = response.get_json()["access_token"]
    return result


@pytest.fixture()
def leave_id(app):
    with app.app_context():
        employee = Employee.query.filter_by(email="one@example.com").first()
        leave = LeaveRequest(employee_id=employee.id, leave_type="Annual", start_date=__import__('datetime').date(2027, 1, 10), end_date=__import__('datetime').date(2027, 1, 12), reason="Family trip")
        db.session.add(leave)
        db.session.commit()
        return leave.id
