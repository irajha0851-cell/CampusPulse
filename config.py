import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Optional dotenv support if python-dotenv is installed
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR, ".env"))
except ImportError:
    pass


def _resolve_database_uri():
    db_url = os.environ.get("DATABASE_URL")
    if db_url:
        if db_url.startswith("postgres://"):
            db_url = db_url.replace("postgres://", "postgresql://", 1)
        return db_url

    custom_path = os.environ.get("CAMPUSPULSE_DB_PATH") or os.environ.get("DATABASE_PATH")
    if custom_path:
        return f"sqlite:///{os.path.abspath(custom_path)}"

    # Default to persistent SQLite database inside the instance/ folder
    instance_dir = os.path.join(BASE_DIR, "instance")
    os.makedirs(instance_dir, exist_ok=True)
    db_file = os.path.join(instance_dir, "campuspulse.db")
    return f"sqlite:///{db_file}"


class Config:
    # Environment & Debugging
    DEBUG = os.environ.get("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
    TESTING = False

    # Database
    SQLALCHEMY_DATABASE_URI = _resolve_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Security & Secret Key
    SECRET_KEY = os.environ.get("SECRET_KEY") or os.environ.get("CAMPUSPULSE_SECRET_KEY")

    # Session & Cookie Security
    SESSION_COOKIE_NAME = "campuspulse_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("CAMPUSPULSE_COOKIE_SECURE", os.environ.get("SESSION_COOKIE_SECURE", "0")).lower() in ("1", "true", "yes")
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 7

    # Remember Cookie Security (Flask-Login)
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE

    # CSRF Protection
    WTF_CSRF_ENABLED = True
    WTF_CSRF_HEADERS = ["X-CSRFToken", "X-CSRF-Token"]
    WTF_CSRF_TIME_LIMIT = 60 * 60 * 8

    # Seed demo data toggle (defaults to True)
    SEED_DEMO_DATA = os.environ.get("CAMPUSPULSE_SEED_DEMO_DATA", "1").lower() in ("1", "true", "yes")

    # JSON Formatting
    JSON_SORT_KEYS = False
