from unittest.mock import Mock, patch


def test_dashboard_redirects_when_not_logged_in(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_dashboard_opens_for_authenticated_session(client):
    with client.session_transaction() as session:
        session["user"] = {"id": 5, "full_name": "Test User", "role": "Employee"}
        session["access_token"] = "test-token"
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert b"My leave dashboard" in response.data


def test_client_leave_proxy_requires_session(client):
    response = client.get("/client-api/leaves")
    assert response.status_code == 401


def test_logout_clears_session(client):
    with client.session_transaction() as session:
        session["user"] = {"id": 5, "role": "Employee"}
        session["access_token"] = "test-token"
    response = client.post("/logout")
    assert response.status_code == 200
    assert "access_token" not in response.get_json()
    with client.session_transaction() as session:
        assert "user" not in session
        assert "access_token" not in session


def test_login_stores_token_server_side(client):
    mocked = Mock(status_code=200, content=b'{"access_token":"secret-token","user":{"id":7,"role":"Employee","full_name":"Test","email":"test@example.com"}}')
    mocked.json.return_value = {"access_token":"secret-token","user":{"id":7,"role":"Employee","full_name":"Test","email":"test@example.com"}}
    with patch("client_app.app.routes.requests.request", return_value=mocked):
        response = client.post("/login", json={"email":"test@example.com","password":"password"})
    assert response.status_code == 200
    assert "access_token" not in response.get_json()
    with client.session_transaction() as session:
        assert session["access_token"] == "secret-token"


def test_profile_proxy_requires_session(client):
    response = client.get("/client-api/profile")
    assert response.status_code == 401
    assert response.headers["X-Session-Expired"] == "1"


def test_profile_proxy_forwards_token_and_refreshes_session_user(client):
    with client.session_transaction() as session:
        session["user"] = {"id": 5, "full_name": "Old Name", "role": "Admin"}
        session["access_token"] = "admin-token"
    mocked = Mock(status_code=200, content=b'{"user":{"id":5,"full_name":"New Name","email":"new@example.com","role":"Admin"}}')
    mocked.json.return_value = {"user": {"id": 5, "full_name": "New Name", "email": "new@example.com", "role": "Admin"}}
    with patch("client_app.app.routes.requests.request", return_value=mocked) as api_call:
        response = client.patch("/client-api/profile", json={"full_name": "New Name"})
    assert response.status_code == 200
    assert api_call.call_args.kwargs["headers"]["Authorization"] == "Bearer admin-token"
    with client.session_transaction() as session:
        assert session["user"]["full_name"] == "New Name"


def test_expired_api_session_is_cleared_and_signaled(client):
    with client.session_transaction() as session:
        session["user"] = {"id": 5, "role": "Employee"}
        session["access_token"] = "expired-token"
    mocked = Mock(status_code=401, content=b'{"error":"Authentication required."}')
    with patch("client_app.app.routes.requests.request", return_value=mocked):
        response = client.get("/client-api/profile")
    assert response.status_code == 401
    assert response.headers["X-Session-Expired"] == "1"
    with client.session_transaction() as session:
        assert "user" not in session
        assert "access_token" not in session


def test_admin_dashboard_shows_employee_management_and_profile(client):
    with client.session_transaction() as session:
        session["user"] = {"id": 5, "full_name": "Admin User", "email": "admin@example.com", "role": "Admin"}
        session["access_token"] = "admin-token"
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert b"Add employee" in response.data
    assert b"Employee ID 5" in response.data
