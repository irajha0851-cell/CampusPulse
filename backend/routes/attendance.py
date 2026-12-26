from flask import Blueprint, jsonify
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Attendance
from . import error, payload, required_text

bp = Blueprint("attendance", __name__)


def validate(data):
    subject = required_text(data, "subject", "Subject", 140)
    try:
        attended_value = data.get("attended", data.get("attended_classes", 0))
        total_value = data.get("total", data.get("total_classes", 0))
        if isinstance(attended_value, bool) or isinstance(total_value, bool) or float(attended_value) != int(float(attended_value)) or float(total_value) != int(float(total_value)):
            raise ValueError
        attended = int(attended_value)
        total = int(total_value)
        target = float(data.get("target", data.get("target_percentage", 75)))
    except (TypeError, ValueError):
        raise ValueError("Attendance counts and target must be numbers.")
    if attended < 0 or total < 0 or attended > total:
        raise ValueError("Attendance counts must be nonnegative and attended cannot exceed total.")
    if not 0 < target <= 100:
        raise ValueError("Target percentage must be greater than 0 and at most 100.")
    return subject, attended, total, target


@bp.get("/attendance")
@login_required
def list_attendance():
    rows = db.session.scalars(db.select(Attendance).where(Attendance.user_id == current_user.id).order_by(Attendance.subject)).all()
    return jsonify(data=[a.to_dict() for a in rows])


@bp.post("/attendance")
@login_required
def create_attendance():
    try:
        fields = validate(payload())
    except ValueError as exc:
        return error(str(exc))
    row = Attendance(user_id=current_user.id, subject=fields[0], attended_classes=fields[1], total_classes=fields[2], target_percentage=fields[3])
    db.session.add(row)
    db.session.commit()
    return jsonify(data=row.to_dict()), 201


@bp.put("/attendance/<int:item_id>")
@login_required
def update_attendance(item_id):
    row = db.session.scalar(db.select(Attendance).where(Attendance.id == item_id, Attendance.user_id == current_user.id))
    if not row:
        return error("Attendance record not found.", 404, "not_found")
    try:
        fields = validate(payload())
    except ValueError as exc:
        return error(str(exc))
    row.subject, row.attended_classes, row.total_classes, row.target_percentage = fields
    db.session.commit()
    return jsonify(data=row.to_dict())


@bp.delete("/attendance/<int:item_id>")
@login_required
def delete_attendance(item_id):
    row = db.session.scalar(db.select(Attendance).where(Attendance.id == item_id, Attendance.user_id == current_user.id))
    if not row:
        return error("Attendance record not found.", 404, "not_found")
    db.session.delete(row)
    db.session.commit()
    return jsonify(data={"message": "Attendance removed."})
