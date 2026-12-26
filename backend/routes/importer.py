from flask import Blueprint, jsonify
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Attendance, CatalogItem, Event, Notice, SavedItem, StudentProfile, Task, Timetable
from . import error, payload
from .attendance import validate as validate_attendance
from .campus import event_fields, notice_fields
from .tasks import validate as validate_task
from .timetable import validate as validate_class

bp = Blueprint("importer", __name__)


@bp.post("/import/local-data")
@login_required
def import_local_data():
    data = payload()
    counts = {"timetable": 0, "tasks": 0, "attendance": 0, "events": 0, "notices": 0, "directory": 0, "opportunities": 0, "resources": 0, "saved": 0}
    try:
        profile_data = data.get("profile") or {}
        if isinstance(profile_data, dict):
            current_user.name = (str(profile_data.get("name") or current_user.name).strip()[:100] or current_user.name)
            profile = current_user.profile or StudentProfile(user_id=current_user.id)
            profile.department = str(profile_data.get("department") or "")[:160]
            profile.semester = str(profile_data.get("semester") or "")[:80]
            profile.section = str(profile_data.get("section") or "")[:40]
            profile.college = str(profile_data.get("college") or "")[:180]
            db.session.add(profile)

        for item in data.get("timetable", []) if isinstance(data.get("timetable", []), list) else []:
            if not isinstance(item, dict):
                continue
            fields = validate_class(item)
            existing = db.session.scalar(db.select(Timetable).where(Timetable.user_id == current_user.id, Timetable.day == fields[3], Timetable.start_time == fields[4], Timetable.subject == fields[0]))
            if not existing:
                row = Timetable(user_id=current_user.id, subject=fields[0], faculty=fields[1] or None, room=fields[2] or None, day=fields[3], start_time=fields[4], end_time=fields[5])
                if any(fields[4] < x.end_time and fields[5] > x.start_time for x in db.session.scalars(db.select(Timetable).where(Timetable.user_id == current_user.id, Timetable.day == fields[3]))):
                    continue
                db.session.add(row)
                counts["timetable"] += 1

        for item in data.get("tasks", []) if isinstance(data.get("tasks", []), list) else []:
            if not isinstance(item, dict):
                continue
            fields = validate_task(item)
            existing = db.session.scalar(db.select(Task).where(Task.user_id == current_user.id, Task.title == fields[0], Task.due_date == fields[2]))
            if not existing:
                db.session.add(Task(user_id=current_user.id, title=fields[0], description=fields[1], due_date=fields[2], priority=fields[3], status=fields[4], category=fields[5]))
                counts["tasks"] += 1

        for item in data.get("attendance", []) if isinstance(data.get("attendance", []), list) else []:
            if not isinstance(item, dict):
                continue
            fields = validate_attendance(item)
            existing = db.session.scalar(db.select(Attendance).where(Attendance.user_id == current_user.id, Attendance.subject == fields[0]))
            if not existing:
                db.session.add(Attendance(user_id=current_user.id, subject=fields[0], attended_classes=fields[1], total_classes=fields[2], target_percentage=fields[3]))
                counts["attendance"] += 1

        imported_by_old_id = {"notice": {}, "event": {}, "opportunity": {}, "resource": {}}
        for raw, kind, model, field_fn, counter in ((data.get("notices", []), "notice", Notice, notice_fields, "notices"), (data.get("events", []), "event", Event, event_fields, "events")):
            for item in raw if isinstance(raw, list) else []:
                if not isinstance(item, dict):
                    continue
                old_id = str(item.get("id", ""))
                fields = field_fn(item)
                date_col = "published_at" if kind == "notice" else "event_date"
                query = db.select(model).where(model.owner_id == current_user.id, model.title == fields["title"])
                if kind == "notice":
                    query = query.where(model.published_at == fields["published_at"])
                else:
                    query = query.where(model.event_date == fields["event_date"])
                existing = db.session.scalar(query)
                if not existing:
                    existing = model(owner_id=current_user.id, **fields)
                    db.session.add(existing)
                    db.session.flush()
                    counts[counter] += 1
                imported_by_old_id[kind][old_id] = existing.id

        catalog_specs = (("directory", "directory", "name", ("type", "location", "hours", "contact", "keywords")), ("opportunities", "opportunity", "title", ("organizer", "category", "deadline", "eligibility", "link")), ("resources", "resource", "title", ("subject", "semester", "type", "link")))
        for source_key, kind, title_key, detail_keys in catalog_specs:
            raw_items = data.get(source_key, [])
            for item in raw_items if isinstance(raw_items, list) else []:
                if not isinstance(item, dict):
                    continue
                title = str(item.get(title_key) or "").strip()[:200]
                if not title:
                    continue
                details = {key: str(item.get(key) or "")[:1000] for key in detail_keys}
                description = str(item.get("description") or "")[:4000]
                existing = db.session.scalar(db.select(CatalogItem).where(CatalogItem.owner_id == current_user.id, CatalogItem.kind == kind, CatalogItem.title == title))
                if not existing:
                    existing = CatalogItem(owner_id=current_user.id, kind=kind, title=title, description=description, details=details)
                    db.session.add(existing)
                    db.session.flush()
                    counts[source_key] += 1
                if kind in ("opportunity", "resource"):
                    imported_by_old_id[kind][str(item.get("id", ""))] = existing.id

        db.session.flush()
        for saved in data.get("saved", []) if isinstance(data.get("saved", []), list) else []:
            if not isinstance(saved, dict):
                continue
            kind = saved.get("type")
            old_id = str(saved.get("id", ""))
            mapped = imported_by_old_id.get(kind, {}).get(old_id)
            if not mapped or kind not in ("notice", "event"):
                continue
            exists = db.session.scalar(db.select(SavedItem).where(SavedItem.user_id == current_user.id, SavedItem.item_type == kind, SavedItem.item_id == mapped))
            if not exists:
                db.session.add(SavedItem(user_id=current_user.id, item_type=kind, item_id=mapped))
                counts["saved"] += 1
        db.session.commit()
    except (ValueError, TypeError, KeyError) as exc:
        db.session.rollback()
        return error(f"Import stopped because some saved browser data is invalid: {exc}")
    return jsonify(data={"message": "Browser data imported.", "imported": counts})
