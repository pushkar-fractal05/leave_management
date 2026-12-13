from api_app.app.extensions import db
from api_app.app.models import LeaveRequest


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_employee_cannot_read_another_employees_request(client, tokens, leave_id):
    response = client.get(f"/api/leaves/{leave_id}", headers=auth(tokens["other"]))
    assert response.status_code == 404


def test_employee_cannot_approve_request(client, tokens, leave_id, app):
    response = client.patch(f"/api/leaves/{leave_id}/decision", headers=auth(tokens["employee"]), json={"status":"Approved"})
    assert response.status_code == 403
    with app.app_context():
        assert db.session.get(LeaveRequest, leave_id).status == "Pending"


def test_employee_cannot_change_status_in_update(client, tokens, leave_id):
    response = client.patch(f"/api/leaves/{leave_id}", headers=auth(tokens["employee"]), json={"status":"Approved"})
    assert response.status_code == 400


def test_admin_can_approve_pending_request(client, tokens, leave_id, app):
    response = client.patch(f"/api/leaves/{leave_id}/decision", headers=auth(tokens["admin"]), json={"status":"Approved","admin_comment":"Enjoy your leave"})
    assert response.status_code == 200
    assert response.get_json()["item"]["status"] == "Approved"
    with app.app_context():
        assert db.session.get(LeaveRequest, leave_id).admin_comment == "Enjoy your leave"


def test_only_pending_request_can_be_decided_again(client, tokens, leave_id):
    headers = auth(tokens["admin"])
    client.patch(f"/api/leaves/{leave_id}/decision", headers=headers, json={"status":"Rejected"})
    response = client.patch(f"/api/leaves/{leave_id}/decision", headers=headers, json={"status":"Approved"})
    assert response.status_code == 400
