from datetime import date, datetime, time

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from urllib.parse import urlparse

from ..extensions import db
from ..models import Event, Notice, SavedItem
from . import error, parse_date, parse_time, payload, required_text

bp = Blueprint("campus", __name__)


@bp.get("/events")
def list_events():
    query = db.select(Event).where(db.or_(Event.owner_id.is_(None), Event.owner_id == (current_user.id if current_user.is_authenticated else -1)))
    if request.args.get("category"):
        query = query.where(Event.category == request.args["category"])
    try:
        if request.args.get("from"):
            query = query.where(Event.event_date >= parse_date(request.args["from"], "Start date"))
        if request.args.get("to"):
            query = query.where(Event.event_date <= parse_date(request.args["to"], "End date"))
    except ValueError as exc:
        return error(str(exc))
    return jsonify(data=[event.to_dict() for event in db.session.scalars(query.order_by(Event.event_date, Event.event_time)).all()])


@bp.get("/events/<int:item_id>")
def get_event(item_id):
    row = db.session.scalar(db.select(Event).where(Event.id == item_id, db.or_(Event.owner_id.is_(None), Event.owner_id == (current_user.id if current_user.is_authenticated else -1))))
    if not row:
        return error("Event not found.", 404, "not_found")
    return jsonify(data=row.to_dict())


def event_fields(data):
    return {"title": required_text(data, "title", "Title", 180), "description": required_text(data, "description", "Description", 4000, optional=True), "location": required_text(data, "location", "Location", 180, optional=True), "event_date": parse_date(data.get("date", data.get("event_date")), "Event date"), "event_time": parse_time(data.get("time", "12:00"), "Event time"), "category": required_text(data, "category", "Category", 80, optional=True) or "Community"}


@bp.post("/events")
@login_required
def create_event():
    try:
        row = Event(owner_id=current_user.id, **event_fields(payload()))
    except ValueError as exc:
        return error(str(exc))
    db.session.add(row)
    db.session.commit()
    return jsonify(data=row.to_dict()), 201


@bp.put("/events/<int:item_id>")
@login_required
def update_event(item_id):
    row = db.session.scalar(db.select(Event).where(Event.id == item_id, Event.owner_id == current_user.id))
    if not row:
        return error("Event not found.", 404, "not_found")
    try:
        for key, value in event_fields(payload()).items():
            setattr(row, key, value)
    except ValueError as exc:
        return error(str(exc))
    db.session.commit()
    return jsonify(data=row.to_dict())


@bp.delete("/events/<int:item_id>")
@login_required
def delete_event(item_id):
    row = db.session.scalar(db.select(Event).where(Event.id == item_id, Event.owner_id == current_user.id))
    if not row:
        return error("Event not found.", 404, "not_found")
    db.session.execute(db.delete(SavedItem).where(SavedItem.item_type == "event", SavedItem.item_id == row.id))
    db.session.delete(row)
    db.session.commit()
    return jsonify(data={"message": "Event deleted."})


@bp.get("/notices")
def list_notices():
    query = db.select(Notice).where(db.or_(Notice.owner_id.is_(None), Notice.owner_id == (current_user.id if current_user.is_authenticated else -1)))
    if request.args.get("category"):
        query = query.where(Notice.category == request.args["category"])
    query = query.order_by(Notice.important.desc(), Notice.published_at.desc())
    return jsonify(data=[notice.to_dict() for notice in db.session.scalars(query).all()])


@bp.get("/notices/<int:item_id>")
def get_notice(item_id):
    row = db.session.scalar(db.select(Notice).where(Notice.id == item_id, db.or_(Notice.owner_id.is_(None), Notice.owner_id == (current_user.id if current_user.is_authenticated else -1))))
    if not row:
        return error("Notice not found.", 404, "not_found")
    return jsonify(data=row.to_dict())


def notice_fields(data):
    published = data.get("date")
    published_at = datetime.combine(parse_date(published, "Notice date"), time.min) if published else datetime.utcnow()
    important = data.get("important", False)
    if not isinstance(important, bool):
        raise ValueError("Important must be true or false.")
    return {"title": required_text(data, "title", "Title", 200), "description": required_text(data, "body", "Description", 8000), "category": required_text(data, "category", "Category", 80, optional=True) or "Campus", "important": important, "published_at": published_at}


@bp.post("/notices")
@login_required
def create_notice():
    try:
        row = Notice(owner_id=current_user.id, **notice_fields(payload()))
    except ValueError as exc:
        return error(str(exc))
    db.session.add(row)
    db.session.commit()
    return jsonify(data=row.to_dict()), 201


@bp.put("/notices/<int:item_id>")
@login_required
def update_notice(item_id):
    row = db.session.scalar(db.select(Notice).where(Notice.id == item_id, Notice.owner_id == current_user.id))
    if not row:
        return error("Notice not found.", 404, "not_found")
    try:
        for key, value in notice_fields(payload()).items():
            setattr(row, key, value)
    except ValueError as exc:
        return error(str(exc))
    db.session.commit()
    return jsonify(data=row.to_dict())


@bp.delete("/notices/<int:item_id>")
@login_required
def delete_notice(item_id):
    row = db.session.scalar(db.select(Notice).where(Notice.id == item_id, Notice.owner_id == current_user.id))
    if not row:
        return error("Notice not found.", 404, "not_found")
    db.session.execute(db.delete(SavedItem).where(SavedItem.item_type == "notice", SavedItem.item_id == row.id))
    db.session.delete(row)
    db.session.commit()
    return jsonify(data={"message": "Notice deleted."})
