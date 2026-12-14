# Employee Leave Management System

A two-application Flask project: a REST API (`api_app`) owns authentication, authorization, business rules and the database; a separate Flask client (`client_app`) renders the UI and proxies browser AJAX requests to the API. The API token stays in the client's server-side Flask-Session store; the login proxy returns only the user identity to JavaScript, never the token.

## 1. Project structure

```text
employee_leave_management_final/
├── api_app/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── extensions.py
│   │   ├── models.py
│   │   ├── utils.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── auth.py
│   │       ├── employees.py
│   │       └── leaves.py
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_auth.py
│   │   ├── test_employees_api.py
│   │   ├── test_leaves_api.py
│   │   ├── test_permissions.py
│   │   └── test_cache.py
│   ├── instance/              # created at runtime; ignored by Git
│   ├── migrations/            # create once with Flask-Migrate commands
│   ├── requirements.txt
│   └── run.py
├── client_app/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   ├── templates/
│   │   │   ├── base.html
│   │   │   ├── login.html
│   │   │   └── dashboard.html
│   │   └── static/
│   │       ├── css/style.css
│   │       └── js/app.js
│   ├── tests/
│   │   ├── conftest.py
│   │   └── test_client_routes.py
│   ├── requirements.txt
│   └── run.py
├── .env.example
├── .gitignore
├── pytest.ini
└── README.md
```

The two business tables are exactly `employee` and `leave_request`. `LeaveRequest.employee_id` is the foreign key on the many/child side. `Employee.leave_requests` and `LeaveRequest.employee` define the relationship in both directions.

## 2. Prerequisites and environment

Use Python 3.10 or later and Git. Open a terminal in this repository root.

```bash
python -m venv venv
```

Windows PowerShell:
```powershell
.env\Scripts\Activate.ps1
```
Windows CMD:
```cmd
venv\Scriptsctivate.bat
```
Linux/macOS:
```bash
source venv/bin/activate
```

```bash
python -m pip install -r api_app/requirements.txt
python -m pip install -r client_app/requirements.txt
```

## 3. Database and admin setup

Run the Flask-Migrate commands from the repository root. The API app package must be on `PYTHONPATH` and Flask's app target is `api_app.run:app`:

Windows PowerShell:
```powershell
$env:PYTHONPATH = "api_app"
$env:FLASK_APP = "api_app.run:app"
flask db init
flask db migrate -m "Create Employee and LeaveRequest tables"
flask db upgrade
flask create-admin
```

Linux/macOS:
```bash
export PYTHONPATH=api_app
export FLASK_APP=api_app.run:app
flask db init
flask db migrate -m "Create Employee and LeaveRequest tables"
flask db upgrade
flask create-admin
```

Run `flask db init` only once. Keep the generated `api_app/migrations/` directory in Git. For later model changes, run only `flask db migrate -m "Describe change"` and `flask db upgrade`. The SQLite file and log files are generated locally and ignored by Git.

## 4. Run the two applications

Terminal 1 — API (port 5001):
```bash
python -m api_app.run
```

Terminal 2 — Client (port 5000):
```bash
python -m client_app.run
```

Open `http://127.0.0.1:5000`. Swagger UI for the API is at `http://127.0.0.1:5001/apidocs/`.

## 5. API endpoint list

| Method | Endpoint | Access |
|---|---|---|
| POST | `/api/auth/login` | Public |
| GET | `/api/auth/me` | Authenticated |
| PATCH | `/api/auth/me` | Authenticated; update own name, email or password |
| GET | `/api/employees` | Admin; list employee accounts |
| POST | `/api/employees` | Admin; create an Employee account |
| GET | `/api/leaves` | Admin / Employee (scoped by role) |
| POST | `/api/leaves` | Employee |
| GET | `/api/leaves/<id>` | Admin / Owner |
| PUT/PATCH | `/api/leaves/<id>` | Owner, Pending only |
| DELETE | `/api/leaves/<id>` | Owner, Pending only |
| PATCH | `/api/leaves/<id>/decision` | Admin, Pending only |

The API returns JSON and uses 200, 201, 400, 401, 403 and 404 responses as appropriate. Employee update input cannot change `status`, `admin_comment` or `employee_id`. Admin decisions are allowed only while a request is Pending.

After signing in with the Admin account, use **Add employee** on the Admin dashboard to create Employee accounts. The API assigns each employee's numeric ID; the Admin supplies a name, email and initial password. New account passwords must be 12-128 characters and are stored as hashes. Both Admin and Employee users can edit their own name, email and password in **My profile**; role and active status cannot be changed through the self-service profile. Employee accounts are not self-registered.

## 6. Caching, logging and errors

The API uses Flask-Caching `SimpleCache` with a 30-second TTL. Leave-list cache keys include role, employee ID and status filter to prevent private results from being shared. Create, update, cancel and decision operations clear the cache. The first read reports `source: database`; a repeated read reports `source: cache`.

Both apps write rotating log files under their respective runtime/instance locations. Logs include authentication outcomes, business events, access-denied events and unexpected exceptions. Passwords, password hashes, JWTs, session cookies and secret keys are never logged. Unexpected exceptions are recorded with `logger.exception()` and return a safe JSON response. HTTP exceptions retain their appropriate status code.

The client uses Flask-Session filesystem sessions (server-side), HttpOnly and SameSite=Lax cookies, and Flask-WTF CSRF protection. Set `COOKIE_SECURE=true` only when serving over HTTPS. This is a local development setup; use Redis/database-backed sessions, HTTPS and a production cache backend for deployment.

## 7. Run pytest

From the repository root, with both dependency sets installed:

```bash
pytest -v
```

Tests use temporary SQLite databases and Flask's test clients; they do not start development servers or use the development database. The suite covers API authentication, CRUD/validation, ownership/role security, Admin employee creation, profile updates, cache invalidation, client session/proxy behavior and expired-token handling. Test dependencies are included in the requirements files.

## 8. Git branches and commits

The implementation history is organized into local feature branches: `feature/database-models`, `feature/api-auth`, `feature/leave-workflow`, `feature/client-dashboard` and `feature/caching-logging-pytest`. The current local `main` points to the same commit as `feature/caching-logging-pytest`. The configured remote currently has `origin/master`; the feature branches and `main` are local branches, so confirm the intended hosting default branch before publishing or merging.

For new work, branch from the agreed integration branch and keep each branch focused:

```bash
git switch main
git switch -c feature/employee-profile
# make and test one focused change
pytest -q
git add api_app client_app README.md
git commit -m "Add employee profile management"
git push -u origin feature/employee-profile
```

Use `feature/` for functionality, `fix/` for bug fixes, `test/` for test-only work and `docs/` for documentation. Review the diff and open a pull request against the repository's configured default branch; avoid committing secrets, databases, logs or virtual environments.

