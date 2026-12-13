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
