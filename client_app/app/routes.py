import requests
from flask import Blueprint, current_app, jsonify, redirect, render_template, request, session, url_for
from flask_wtf.csrf import generate_csrf

bp = Blueprint("client", __name__)


def api_request(method, path, **kwargs):
    headers = kwargs.pop("headers", {})
    token = session.get("access_token")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = requests.request(
            method, current_app.config["API_BASE_URL"].rstrip("/") + path,
            headers=headers, timeout=5, **kwargs
        )
        if response.status_code == 401:
            session.clear()
        return response
    except requests.RequestException:
        return None


def json_response(response):
    if response is None:
        return jsonify({"error": "The API service is unavailable. Please try again."}), 503
    headers = {"Content-Type": "application/json"}
    if response.status_code == 401 and request.path.startswith("/client-api/"):
        headers["X-Session-Expired"] = "1"
    return response.content, response.status_code, headers


def session_required_response():
    response = jsonify({"error": "Please log in."})
    response.headers["X-Session-Expired"] = "1"
    return response, 401


@bp.get("/")
def index():
    if session.get("user"):
        return redirect(url_for("client.dashboard"))
    return redirect(url_for("client.login_page"))


@bp.get("/login")
def login_page():
    if session.get("user"):
        return redirect(url_for("client.dashboard"))
    return render_template("login.html", csrf_token=generate_csrf())


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or request.form.to_dict()
    response = api_request("POST", "/api/auth/login", json=data)
    if response is None:
        return json_response(response)
    if response.status_code == 200:
        payload = response.json()
        session.clear()
        session["access_token"] = payload["access_token"]
        session["user"] = payload["user"]
        current_app.logger.info("Client login established user_id=%s", payload["user"]["id"])
        # Never send the API credential back to browser JavaScript.
        return jsonify({"user": payload["user"]}), 200
    return json_response(response)


@bp.post("/logout")
def logout():
    user = session.get("user", {})
    session.clear()
    current_app.logger.info("Client logout user_id=%s", user.get("id", "unknown"))
    return jsonify({"message": "Logged out."}), 200


@bp.get("/dashboard")
def dashboard():
    if not session.get("user"):
        return redirect(url_for("client.login_page"))
    return render_template("dashboard.html", user=session["user"], csrf_token=generate_csrf())


@bp.get("/client-api/leaves")
def client_list_leaves():
    if not session.get("user"):
        return session_required_response()
    response = api_request("GET", "/api/leaves", params=request.args)
    return json_response(response)


@bp.post("/client-api/leaves")
def client_create_leave():
    if not session.get("user"):
        return session_required_response()
    response = api_request("POST", "/api/leaves", json=request.get_json(silent=True) or {})
    return json_response(response)


@bp.route("/client-api/leaves/<int:leave_id>", methods=["GET", "PUT", "PATCH", "DELETE"])
def client_leave_detail(leave_id):
    if not session.get("user"):
        return session_required_response()
    response = api_request(request.method, f"/api/leaves/{leave_id}", json=request.get_json(silent=True) if request.method in {"PUT", "PATCH"} else None)
    return json_response(response)


@bp.patch("/client-api/leaves/<int:leave_id>/decision")
def client_decision(leave_id):
    if not session.get("user"):
        return session_required_response()
    response = api_request("PATCH", f"/api/leaves/{leave_id}/decision", json=request.get_json(silent=True) or {})
    return json_response(response)


@bp.route("/client-api/profile", methods=["GET", "PATCH"])
def client_profile():
    if not session.get("user"):
        return session_required_response()
    payload = request.get_json(silent=True) if request.method == "PATCH" else None
    response = api_request(request.method, "/api/auth/me", json=payload)
    if response is not None and response.status_code == 200 and request.method == "PATCH":
        session["user"] = response.json()["user"]
    return json_response(response)


@bp.route("/client-api/employees", methods=["GET", "POST"])
def client_employees():
    if not session.get("user"):
        return session_required_response()
    payload = request.get_json(silent=True) if request.method == "POST" else None
    response = api_request(request.method, "/api/employees", json=payload)
    return json_response(response)
