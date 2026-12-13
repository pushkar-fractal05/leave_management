def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_employee_creates_leave(client, tokens):
    response = client.post("/api/leaves", headers=auth(tokens["employee"]), json={"leave_type":"Casual","start_date":"2027-02-01","end_date":"2027-02-02","reason":"Personal work"})
    assert response.status_code == 201
    assert response.get_json()["item"]["status"] == "Pending"


def test_employee_list_only_own_requests(client, tokens, leave_id):
    response = client.get("/api/leaves", headers=auth(tokens["employee"]))
    assert response.status_code == 200
    assert all(item["employee_id"] == 2 for item in response.get_json()["items"])


def test_admin_can_list_all_requests(client, tokens, leave_id):
    response = client.get("/api/leaves", headers=auth(tokens["admin"]))
    assert response.status_code == 200
    assert response.get_json()["items"][0]["employee_name"] == "Employee One"


def test_missing_fields_are_rejected(client, tokens):
    response = client.post("/api/leaves", headers=auth(tokens["employee"]), json={"leave_type":"Sick"})
    assert response.status_code == 400


def test_invalid_date_range_is_rejected(client, tokens):
    response = client.post("/api/leaves", headers=auth(tokens["employee"]), json={"leave_type":"Annual","start_date":"2027-03-10","end_date":"2027-03-01","reason":"Trip"})
    assert response.status_code == 400
