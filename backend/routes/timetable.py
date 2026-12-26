from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Timetable
from . import error, payload, required_text, parse_time

bp = Blueprint("timetable", __name__)


def validate(data):
    subject = required_text(data, "subject", "Subject", 140)
    faculty = required_text(data, "faculty", "Faculty", 140, optional=True)
    room = required_text(data, "room", "Room", 100, optional=True)
    day = data.get("day")
    if isinstance(day, bool) or not isinstance(day, int) or not 0 <= day <= 6:
        raise ValueError("Day must be an integer from 0 (Monday) to 6 (Sunday).")
    start = parse_time(data.get("start", data.get("start_time")), "Start time")
    end = parse_time(data.get("end", data.get("end_time")), "End time")
    if end <= start:
        raise ValueError("End time must be later than start time.")
    return subject, faculty, room, day, start, end


def conflict(day, start, end, exclude_id=None):
    query = db.select(Timetable).where(Timetable.user_id == current_user.id, Timetable.day == day)
    if exclude_id is not None:
        query = query.where(Timetable.id != exclude_id)
    return any(start < c.end_time and end > c.start_time for c in db.session.scalars(query))


@bp.get("/timetable")
@login_required
def list_timetable():
    day = request.args.get("day")
    query = db.select(Timetable).where(Timetable.user_id == current_user.id)
    if day is not None:
        try:
            day_number = int(day)
            if not 0 <= day_number <= 6:
                raise ValueError
        except ValueError:
            return error("Day filter must be between 0 and 6.")
        query = query.where(Timetable.day == day_number)
    rows = db.session.scalars(query.order_by(Timetable.day, Timetable.start_time)).all()
    return jsonify(data=[c.to_dict() for c in rows])


@bp.post("/timetable")
@login_required
def create_class():
    try:
        subject, faculty, room, day, start, end = validate(payload())
    except ValueError as exc:
        return error(str(exc))
    if conflict(day, start, end):
        return error("This class overlaps another class on that day.", 409, "timetable_overlap")
    row = Timetable(user_id=current_user.id, subject=subject, faculty=faculty or None, room=room or None, day=day, start_time=start, end_time=end)
    db.session.add(row)
    db.session.commit()
    return jsonify(data=row.to_dict()), 201


@bp.put("/timetable/<int:item_id>")
@login_required
def update_class(item_id):
    row = db.session.scalar(db.select(Timetable).where(Timetable.id == item_id, Timetable.user_id == current_user.id))
    if not row:
        return error("Class not found.", 404, "not_found")
    try:
        subject, faculty, room, day, start, end = validate(payload())
    except ValueError as exc:
        return error(str(exc))
    if conflict(day, start, end, row.id):
        return error("This class overlaps another class on that day.", 409, "timetable_overlap")
    row.subject, row.faculty, row.room, row.day, row.start_time, row.end_time = subject, faculty or None, room or None, day, start, end
    db.session.commit()
    return jsonify(data=row.to_dict())


@bp.delete("/timetable/<int:item_id>")
@login_required
def delete_class(item_id):
    row = db.session.scalar(db.select(Timetable).where(Timetable.id == item_id, Timetable.user_id == current_user.id))
    if not row:
        return error("Class not found.", 404, "not_found")
    db.session.delete(row)
    db.session.commit()
    return jsonify(data={"message": "Class deleted."})
