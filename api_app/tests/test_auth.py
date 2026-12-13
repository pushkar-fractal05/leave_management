def test_valid_login_returns_token_and_minimum_user(client):
    response = client.post("/api/auth/login", json={"email": "one@example.com", "password": "Employee-password-123"})
    assert response.status_code == 200
    data = response.get_json()
    assert data["access_token"]
    assert data["user"]["role"] == "Employee"
    assert "password_hash" not in data["user"]


def test_invalid_login_is_rejected(client):
    response = client.post("/api/auth/login", json={"email": "one@example.com", "password": "wrong"})
    assert response.status_code == 401
    assert "access_token" not in response.get_json()


def test_me_requires_valid_token(client):
    assert client.get("/api/auth/me").status_code == 401
