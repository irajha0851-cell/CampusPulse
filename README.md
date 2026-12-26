<<<<<<< HEAD
# Campus Pulse

Campus Pulse is a local Smart Campus Companion. Flask serves the existing vanilla HTML/CSS/JavaScript interface and REST APIs from one origin. Personal records are stored in SQLite and scoped to the signed-in account.

## Stack and architecture

- Python 3.10+, Flask, Flask-SQLAlchemy, SQLAlchemy, Flask-Login, Flask-WTF, SQLite
- Vanilla HTML, CSS and JavaScript frontend served from the same origin
- `backend/models.py`: SQLAlchemy entities
- `backend/routes/`: authentication, dashboard, timetable, tasks, attendance, campus feeds, saved items, catalog, profile and legacy-data import blueprints
- `backend/seed.py`: idempotent sample campus notices, events and directory/resources/opportunity listings
- `wsgi.py`: WSGI entry point for production deployments (PythonAnywhere, Gunicorn, uWSGI)
- `instance/campuspulse.db`: persistent SQLite database (ignored by git)
- `instance_backup/`: local backup copy of database and keys
- `backup_frontend/`: snapshot of the approved frontend before backend integration
- `DEPLOYMENT_PYTHONANYWHERE.md`: comprehensive step-by-step guide for hosting on PythonAnywhere

Sample public notices, events, directory entries, opportunities, and study resources are labeled as sample/demo material. There is no seeded demo account and no real college service is connected.

## Database

- `users`: unique email and Werkzeug password hash
- `student_profiles`: one-to-one student details
- `timetable`, `tasks`, `attendance`: user-owned academic records
- `events`, `notices`: public sample rows and optional user-owned rows
- `saved_items`: user-owned, duplicate-constrained bookmarks
- `catalog_items`: sample campus directory/resources/opportunities and optional user-owned entries

SQLite check constraints validate weekdays, task state/priority, attendance counts/target, saved item types, and catalog types. On first start, Flask creates the database and inserts public samples only when their stable sample titles are absent. The database is persistent across reboots and reloads.

## Quick Start (Local Development)

### Windows

Install Python 3.10+ with the Python Launcher (`py`). Then double-click `run.bat`, or run from PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

### Linux / macOS

```bash
chmod +x run.sh
./run.sh
```

Open <http://127.0.0.1:5000>. Registration creates a new account; there are no demo credentials. The first run creates `instance/secret_key` and `instance/campuspulse.db`. The local cookie is HTTP-only and SameSite=Lax.

## Production & PythonAnywhere Deployment

Campus Pulse is pre-configured for deployment to **PythonAnywhere** or any standard WSGI web server.

See [DEPLOYMENT_PYTHONANYWHERE.md](DEPLOYMENT_PYTHONANYWHERE.md) for a complete step-by-step walkthrough.

### Key Environment Variables

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | Saved in `instance/secret_key` | Secret key for signed session cookies and CSRF protection |
| `CAMPUSPULSE_SECRET_KEY` | None | Alternative environment variable for `SECRET_KEY` |
| `DATABASE_URL` | `sqlite:///.../instance/campuspulse.db` | Full SQLAlchemy database connection string |
| `CAMPUSPULSE_DB_PATH` | None | Optional custom file path for the SQLite database |
| `CAMPUSPULSE_COOKIE_SECURE` | `0` | Set to `1` behind HTTPS (enables `Secure` flag on session cookies) |
| `SESSION_COOKIE_SECURE` | `0` | Alternative name for `CAMPUSPULSE_COOKIE_SECURE` |
| `USE_PROXY_FIX` | `0` | Set to `1` when running behind a reverse proxy like Nginx on PythonAnywhere |
| `FLASK_DEBUG` | `0` | Set to `1` only during local debugging; defaults to `0` (off) |
| `CAMPUSPULSE_SEED_DEMO_DATA` | `1` | Set to `0` to bypass checking/seeding public sample notices/events |

## Authentication, data and security

Registration and login use password hashes from Werkzeug. Flask-Login stores an account ID in a signed session cookie. Authenticated state-changing requests require a session-bound CSRF token from `GET /api/auth/csrf`, sent as `X-CSRFToken`. Core account data is loaded from APIs and is not persisted in browser localStorage.

The prior `campusPulse.v1` browser store is only read if present. After sign-in, the app asks before importing it into the selected account; it removes that browser copy only after a successful import. Cancelling leaves it available under Profile & settings. The import endpoint is authenticated and CSRF-protected.

## API

Successful responses use `{ "data": ... }`; errors use `{ "error": { "code": ..., "message": ... } }`.

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | `/api/health` | Public | Health check |
| GET | `/api/auth/csrf` | Public | CSRF token for this session |
| POST | `/api/auth/register` | Public + CSRF | Create account and sign in |
| POST | `/api/auth/login` | Public + CSRF | Sign in |
| POST | `/api/auth/logout` | Session + CSRF | Sign out |
| GET | `/api/auth/me` | Public | Current user or 401 |
| GET | `/api/dashboard` | Session | Personalized daily summary |
| GET/POST | `/api/timetable` | Session | List/create classes |
| PUT/DELETE | `/api/timetable/<id>` | Owner | Update/delete class |
| GET/POST | `/api/tasks` | Session | List/create tasks; supports status, priority, category and sort filters |
| PUT/DELETE | `/api/tasks/<id>` | Owner | Update/delete task |
| PATCH | `/api/tasks/<id>/complete` | Owner | Complete/reopen task |
| GET/POST | `/api/attendance` | Session | List/create attendance records |
| PUT/DELETE | `/api/attendance/<id>` | Owner | Update/delete attendance |
| GET | `/api/events`, `/api/events/<id>` | Public | Shared samples and the signed-in user's own events; supports date/category filters |
| POST | `/api/events` | Session + CSRF | Add a personal event |
| PUT/DELETE | `/api/events/<id>` | Owner | Update/delete personal event |
| GET | `/api/notices`, `/api/notices/<id>` | Public | Shared samples and the signed-in user's own notices; supports category filter |
| POST | `/api/notices` | Session + CSRF | Add a personal notice |
| PUT/DELETE | `/api/notices/<id>` | Owner | Update/delete personal notice |
| GET/POST | `/api/saved` | Session | List/add notice, event, opportunity or resource bookmarks |
| DELETE | `/api/saved/<id>` | Owner | Remove bookmark |
| GET/PUT | `/api/profile` | Session | Read/update student profile |
| DELETE | `/api/profile/data` | Session + CSRF | Clear this account's academic records and personal campus entries, retaining the account |
| GET | `/api/catalog/directory`, `/api/catalog/opportunity`, `/api/catalog/resource` | Public | Shared samples plus the user's own entries |
| POST | `/api/catalog/<kind>` | Session + CSRF | Add a personal catalog entry |
| PUT/DELETE | `/api/catalog/<kind>/<id>` | Owner | Update/delete personal entry |
| POST | `/api/import/local-data` | Session + CSRF | Import the prior browser store once the user confirms |

## Tests

Tests use isolated temporary SQLite files and Flask's test client:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Coverage includes:
- Authentication (registration, duplicate checks, login, logout, session persistence)
- CSRF validation and header enforcement
- Protected endpoints and unauthorized access rejection
- User data isolation across accounts (timetable, tasks, attendance, profile, saved items)
- Attendance calculations and zero-denominator handling
- Task completion toggle and filtering
- Timetable overlap conflict checks
- Static file serving allowlist
- WSGI entry point and application importing
- Database persistence across application restarts
=======
# Campus Pulse – Campus Event Management System

Campus Pulse is a web-based campus event management application developed using Flask and SQLite. It aims to simplify campus event organization and provide students with a centralized platform to interact with college events.

## Features
- User Registration and Login
- Secure Authentication
- Event Management
- SQLite Database Integration
- CSRF Protection
- Backend Validation
- Automated Testing

## Tech Stack
- **Language:** Python
- **Backend:** Flask
- **Database:** SQLite
- **Frontend:** HTML, CSS, JavaScript
- **Testing:** Python unittest / pytest

## Project Structure
```text
CampusPulse/
├── app/
├── tests/
├── requirements.txt
├── config.py
└── run.py
```

## Getting Started

1. Clone the repository.
2. Install dependencies:
   `pip install -r requirements.txt`
3. Run the application:
   `python run.py`

## Testing
The application includes automated backend tests to verify core functionality.

## Purpose
Built as a college project to gain practical experience in backend development, database management, authentication, and software testing.
>>>>>>> origin/main
