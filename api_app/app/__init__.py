import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
from flasgger import Swagger
from .config import Config
from .extensions import db, migrate, jwt, cache


def configure_logging(app):
    log_dir = Path(app.instance_path)
    log_dir.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(log_dir / "api.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setLevel(logging.INFO)
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
    if not any(isinstance(item, RotatingFileHandler) for item in app.logger.handlers):
        app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    configure_logging(app)
    db.init_app(app)
    migrate.init_app(app, db, directory=str(Path(__file__).resolve().parents[2] / "migrations"))
    jwt.init_app(app)
    cache.init_app(app)
    Swagger(app, template={
        "swagger": "2.0",
        "info": {"title": "Employee Leave Management API", "version": "1.0"},
        "securityDefinitions": {"Bearer": {"type": "apiKey", "name": "Authorization", "in": "header", "description": "Enter: Bearer <JWT>"}},
    })

    from .routes.auth import bp as auth_bp
    from .routes.leaves import bp as leaves_bp
    from .routes.employees import bp as employees_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(leaves_bp)
    app.register_blueprint(employees_bp)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({"error": error.description}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("Unhandled API exception")
        return jsonify({"error": "Something went wrong. Please try again later."}), 500

    @app.cli.command("create-admin")
    def create_admin():
        """Create or update the evaluation Admin from environment variables."""
        import os
        from .models import Employee
        email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        password = os.getenv("ADMIN_PASSWORD", "")
        full_name = os.getenv("ADMIN_NAME", "System Administrator")
        if not email or len(password) < 12:
            raise SystemExit("Set ADMIN_EMAIL and ADMIN_PASSWORD (at least 12 characters) in .env first.")
        admin = Employee.query.filter_by(email=email).first()
        if admin is None:
            admin = Employee(full_name=full_name, email=email, role="Admin", is_active=True)
        admin.full_name, admin.role, admin.is_active = full_name, "Admin", True
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        print(f"Admin account ready: {email}")

    return app
