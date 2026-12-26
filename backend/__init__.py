import os
import secrets

from flask import Flask, jsonify, send_from_directory
from flask_login import LoginManager
from flask_wtf.csrf import CSRFError, CSRFProtect

from config import Config
from .extensions import db
from .models import User

login_manager = LoginManager()
csrf = CSRFProtect()


def create_app(test_config=None):
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app = Flask(__name__, static_folder=None, root_path=project_root)
    app.config.from_object(Config)
    app.config["INSTANCE_PATH"] = app.instance_path
    os.makedirs(app.instance_path, exist_ok=True)

    # Resolve SECRET_KEY:
    # 1. Config object (from environment variable SECRET_KEY / CAMPUSPULSE_SECRET_KEY)
    # 2. Local persistent instance/secret_key file
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _local_secret(app.instance_path)

    if test_config:
        app.config.update(test_config)

    # Optional ProxyFix support for deployment behind reverse proxies (Nginx on PythonAnywhere)
    if os.environ.get("USE_PROXY_FIX", "0").lower() in ("1", "true", "yes"):
        from werkzeug.middleware.proxy_fix import ProxyFix
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    @login_manager.unauthorized_handler
    def unauthorized():
        return jsonify(error={"code": "authentication_required", "message": "Sign in to continue."}), 401

    from .routes.auth import bp as auth_bp
    from .routes.attendance import bp as attendance_bp
    from .routes.campus import bp as campus_bp
    from .routes.catalog import bp as catalog_bp
    from .routes.dashboard import bp as dashboard_bp
    from .routes.saved import bp as saved_bp
    from .routes.tasks import bp as tasks_bp
    from .routes.timetable import bp as timetable_bp
    from .routes.profile import bp as profile_bp
    from .routes.importer import bp as importer_bp

    for blueprint in (auth_bp, attendance_bp, campus_bp, catalog_bp, dashboard_bp, saved_bp, tasks_bp, timetable_bp, profile_bp, importer_bp):
        app.register_blueprint(blueprint, url_prefix="/api" if blueprint.name != "auth" else "/api/auth")

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", application="Campus Pulse")

    @app.get("/")
    def index():
        return send_from_directory(app.root_path, "index.html")

    @app.get("/<path:filename>")
    def static_files(filename):
        if filename in {"styles.css", "app.js", "favicon.ico", "index.html"}:
            return send_from_directory(app.root_path, filename)
        return jsonify(error={"code": "not_found", "message": "The requested page was not found."}), 404

    @app.after_request
    def set_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return jsonify(error={"code": "csrf_failed", "message": "Your session security token expired. Refresh and try again."}), 400

    @app.errorhandler(404)
    def not_found(_error):
        from flask import request
        if request.path.startswith("/api/"):
            return jsonify(error={"code": "not_found", "message": "The requested endpoint or record was not found."}), 404
        return jsonify(error={"code": "not_found", "message": "The requested page was not found."}), 404

    @app.errorhandler(500)
    def server_error(_error):
        db.session.rollback()
        return jsonify(error={"code": "server_error", "message": "Something went wrong. Please try again."}), 500

    with app.app_context():
        db.create_all()
        if app.config.get("SEED_DEMO_DATA", True):
            from .seed import seed_public_data
            seed_public_data()

    return app


def _local_secret(instance_path):
    path = os.path.join(instance_path, "secret_key")
    try:
        with open(path, "r", encoding="utf-8") as secret_file:
            return secret_file.read().strip()
    except OSError:
        value = secrets.token_hex(32)
        try:
            with open(path, "w", encoding="utf-8") as secret_file:
                secret_file.write(value)
        except OSError:
            return value
        return value
