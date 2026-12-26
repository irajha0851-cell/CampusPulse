from datetime import date, datetime

from flask import Blueprint, jsonify
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Attendance, Event, Notice, Task, Timetable

bp = Blueprint("dashboard", __name__)


@bp.get("/dashboard")
@login_required
def dashboard():
    now = datetime.now()
    today = date.today()
    day = (today.weekday())
    classes = db.session.scalars(db.select(Timetable).where(Timetable.user_id == current_user.id, Timetable.day == day).order_by(Timetable.start_time)).all()
    current = now.strftime("%H:%M")
    next_class = next((c for c in classes if c.end_time > current), None)
    tasks = db.session.scalars(db.select(Task).where(Task.user_id == current_user.id).order_by(Task.due_date.is_(None), Task.due_date, Task.created_at)).all()
    pending = [t for t in tasks if t.status == "open"]
    events = db.session.scalars(db.select(Event).where(Event.event_date >= today, db.or_(Event.owner_id.is_(None), Event.owner_id == current_user.id)).order_by(Event.event_date, Event.event_time).limit(5)).all()
    notices = db.session.scalars(db.select(Notice).where(db.or_(Notice.owner_id.is_(None), Notice.owner_id == current_user.id)).order_by(Notice.important.desc(), Notice.published_at.desc()).limit(5)).all()
    attendance = db.session.scalars(db.select(Attendance).where(Attendance.user_id == current_user.id).order_by(Attendance.subject)).all()
    return jsonify(data={
        "today": today.isoformat(), "day": day, "classes_today": [c.to_dict() for c in classes],
        "next_class": next_class.to_dict() if next_class else None,
        "classes_remaining": [c.to_dict() for c in classes if c.end_time > current],
        "tasks_today": [t.to_dict() for t in pending if t.due_date == today],
        "pending_tasks": [t.to_dict() for t in pending], "overdue_tasks": [t.to_dict() for t in pending if t.due_date and t.due_date < today],
        "upcoming_deadlines": [t.to_dict() for t in pending if t.due_date and today <= t.due_date],
        "attendance_summary": {"subjects": len(attendance), "average_percentage": round(sum(a.to_dict()["percentage"] for a in attendance) / len(attendance), 2) if attendance else 0, "records": [a.to_dict() for a in attendance]},
        "upcoming_events": [e.to_dict() for e in events], "recent_notices": [n.to_dict() for n in notices],
    })
