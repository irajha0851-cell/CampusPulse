from flask import Blueprint, jsonify
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Attendance, CatalogItem, Event, Notice, SavedItem, StudentProfile, Task, Timetable
from . import error, payload, required_text

bp = Blueprint("profile", __name__)


@bp.get("/profile")
@login_required
def get_profile():
    if not current_user.profile:
        current_user.profile = StudentProfile()
        db.session.commit()
    return jsonify(data=current_user.profile.to_dict())


@bp.put("/profile")
@login_required
def update_profile():
    data = payload()
    try:
        name = required_text(data, "name", "Name", 100)
        department = required_text(data, "department", "Department", 160, optional=True)
        semester = required_text(data, "semester", "Semester", 80, optional=True)
        section = required_text(data, "section", "Section", 40, optional=True)
        college = required_text(data, "college", "College", 180, optional=True)
        student_id = required_text(data, "student_id", "Student ID", 80, optional=True)
    except ValueError as exc:
        return error(str(exc))
    current_user.name = name
    profile = current_user.profile or StudentProfile(user_id=current_user.id)
    profile.department, profile.semester, profile.section, profile.college, profile.student_id = department, semester, section, college, student_id
    db.session.add(profile)
    db.session.commit()
    return jsonify(data=profile.to_dict())


@bp.delete("/profile/data")
@login_required
def clear_personal_data():
    for model in (Timetable, Task, Attendance, SavedItem, Event, Notice, CatalogItem):
        query = db.delete(model).where(model.user_id == current_user.id) if model in (Timetable, Task, Attendance, SavedItem) else db.delete(model).where(model.owner_id == current_user.id)
        db.session.execute(query)
    profile = current_user.profile
    if profile:
        profile.department = profile.semester = profile.section = profile.college = profile.student_id = ""
    db.session.commit()
    return jsonify(data={"message": "Your Campus Pulse data was cleared."})
