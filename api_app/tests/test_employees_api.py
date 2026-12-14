from api_app.app.extensions import db
from api_app.app.models import Employee


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_admin_creates_employee_with_hashed_password(client, tokens, app):
    response = client.post(
        "/api/employees",
        headers=auth(tokens["admin"]),
        json={"full_name": "New Employee", "email": "NEW@example.com", "password": "Employee-password-123"},
    )
    assert response.status_code == 201
    item = response.get_json()["item"]
    assert item["id"]
    assert item["role"] == "Employee"
    assert item["email"] == "new@example.com"
    assert "password_hash" not in item
    with app.app_context():
        employee = db.session.get(Employee, item["id"])
        assert employee.check_password("Employee-password-123")
        assert employee.password_hash != "Employee-password-123"


def test_employee_cannot_create_employee_account(client, tokens):
    response = client.post(
        "/api/employees",
        headers=auth(tokens["employee"]),
        json={"full_name": "New Employee", "email": "new@example.com", "password": "Employee-password-123"},
    )
    assert response.status_code == 403


def test_admin_can_list_employees_and_employee_cannot(client, tokens):
    response = client.get("/api/employees", headers=auth(tokens["admin"]))
    assert response.status_code == 200
    assert len(response.get_json()["items"]) == 3
    denied = client.get("/api/employees", headers=auth(tokens["employee"]))
    assert denied.status_code == 403


def test_employee_creation_rejects_weak_password(client, tokens):
    response = client.post(
        "/api/employees",
        headers=auth(tokens["admin"]),
        json={"full_name": "New Employee", "email": "new@example.com", "password": "short"},
    )
    assert response.status_code == 400