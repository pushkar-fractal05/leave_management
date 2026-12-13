import os
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from flask import Flask, jsonify, redirect, request, session, url_for
from flask_session import Session
from flask_wtf.csrf import CSRFProtect, CSRFError
from dotenv import load_dotenv

load_dotenv()
csrf = CSRFProtect()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("CLIENT_SECRET_KEY", "local-client-secret-change-me"),
        SESSION_TYPE="filesystem",
        SESSION_FILE_DIR=os.getenv("SESSION_FILE_DIR", str(Path.cwd() / ".flask_session")),
        SESSION_PERMANENT=False,
        SESSION_USE_SIGNER=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        WTF_CSRF_TIME_LIMIT=None,
        API_BASE_URL=os.getenv("API_BASE_URL", "http://127.0.0.1:5001"),
    )
    if test_config:
        app.config.update(test_config)
    Path(app.config["SESSION_FILE_DIR"]).mkdir(parents=True, exist_ok=True)
    Session(app)
    csrf.init_app(app)
    log_dir = Path(app.instance_path)
    log_dir.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(log_dir / "client.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setLevel(logging.INFO)
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
    if not any(isinstance(item, RotatingFileHandler) for item in app.logger.handlers):
        app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)

    from .routes import bp
    app.register_blueprint(bp)

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        from werkzeug.exceptions import HTTPException
        if isinstance(error, HTTPException):
            return error
        app.logger.exception("Unhandled client exception")
        if request.is_json or request.path.startswith("/client-api/"):
            return jsonify({"error": "Something went wrong. Please try again later."}), 500
        return "Something went wrong. Please try again later.", 500

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        if request.is_json:
            return jsonify({"error": "CSRF validation failed."}), 400
        return "CSRF validation failed.", 400

    return app
