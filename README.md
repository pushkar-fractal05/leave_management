# Leave Management API

## Database setup

From the repository root, activate the project's virtual environment and run:

```sh
source venv/bin/activate
export PYTHONPATH=api_app
export FLASK_APP=api_app.run:app

flask db init
flask db migrate -m "Create Employee and LeaveRequest tables"
flask db upgrade
flask create-admin
```

`flask db init` is needed only once to create the migrations directory. The
default database is SQLite; `DATABASE_URL` can be set to use a different
SQLAlchemy database URL. `flask create-admin` prompts for the administrator's
name, email, and password.