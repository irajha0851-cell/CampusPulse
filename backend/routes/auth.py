from flask import Blueprint, jsonify, request, session
from flask_login import current_user, login_user, logout_user
from flask_wtf.csrf import generate_csrf
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import StudentProfile, User
from . import error, payload, required_text

bp = Blueprint("auth", __name__)


@bp.get("/csrf")
def csrf_token():
    return jsonify(data={"csrf_token": generate_csrf()})


@bp.post("/register")
def register():
    data = payload()
    try:
        name = required_text(data, "name", "Name", 100)
        email = required_text(data, "email", "Email", 254).lower()
        password = data.get("password", "")
        if not isinstance(password, str) or len(password) < 8 or len(password) > 128:
            return error("Password must be between 8 and 128 characters.")
        if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
            return error("Enter a valid email address.")
    except ValueError as exc:
        return error(str(exc))
    if db.session.scalar(db.select(User).where(func.lower(User.email) == email)):
        return error("An account with this email already exists.", 409, "email_exists")
    user = User(name=name, email=email)
    user.set_password(password)
    user.profile = StudentProfile()
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("An account with this email already exists.", 409, "email_exists")
    session.clear()
    login_user(user)
    return jsonify(data={"user": user.to_dict()}), 201


@bp.post("/login")
def login():
    data = payload()
    email = data.get("email", "")
    password = data.get("password", "")
    if not isinstance(email, str) or not isinstance(password, str):
        return error("Enter your email and password.", 400)
    user = db.session.scalar(db.select(User).where(func.lower(User.email) == email.strip().lower()))
    if not user or not user.check_password(password):
        return error("Email or password is incorrect.", 401, "invalid_credentials")
    session.clear()
    login_user(user)
    return jsonify(data={"user": user.to_dict()})


@bp.post("/logout")
def logout():
    if current_user.is_authenticated:
        logout_user()
    session.clear()
    return jsonify(data={"message": "Logged out."})


@bp.get("/me")
def me():
    if not current_user.is_authenticated:
        return error("Sign in to continue.", 401, "authentication_required")
    return jsonify(data={"user": current_user.to_dict()})
