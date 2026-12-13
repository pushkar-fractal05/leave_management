import os

import click
from flask import Flask

from .config import Config
from .extensions import db, migrate


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)

    from . import models  # noqa: F401

    @app.cli.command("create-admin")
    def create_admin():
        """Create an administrator account."""
        from .models import Employee

        full_name = click.prompt("Full name")
        email = click.prompt("Email")
        if Employee.query.filter_by(email=email).first():
            raise click.ClickException(f"An employee with email {email} already exists.")

        password = click.prompt("Password", hide_input=True, confirmation_prompt=True)
        admin = Employee(full_name=full_name, email=email, role="Admin")
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Administrator account created for {email}.")

    return app