import pytest
from client_app.app import create_app


@pytest.fixture()
def app(tmp_path):
    return create_app({"TESTING": True, "WTF_CSRF_ENABLED": False, "SECRET_KEY": "client-test-secret", "SESSION_FILE_DIR": str(tmp_path / "sessions"), "API_BASE_URL": "http://api.test"})


@pytest.fixture()
def client(app):
    return app.test_client()
