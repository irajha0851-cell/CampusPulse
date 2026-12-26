from datetime import date

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Task
from . import error, payload, parse_date, required_text

bp = Blueprint("tasks", __name__)


def validate(data, row=None):
    title = required_text(data, "title", "Title", 180)
    description = required_text(data, "description", "Description", 4000, optional=True)
    due = parse_date(data.get("due", data.get("due_date", "")), "Due date", optional=True)
    priority = data.get("priority", row.priority if row else "Medium")
    if priority not in ("Low", "Medium", "High"):
        raise ValueError("Priority must be Low, Medium, or High.")
    status = data.get("status", "completed" if data.get("done") else (row.status if row else "open"))
    if status not in ("open", "completed"):
        raise ValueError("Status must be open or completed.")
    category = required_text(data, "category", "Category", 100, optional=True)
    if not category:
        category = required_text(data, "course", "Category", 100, optional=True)
    return title, description, due, priority, status, category


@bp.get("/tasks")
@login_required
def list_tasks():
    query = db.select(Task).where(Task.user_id == current_user.id)
    status = request.args.get("status")
    priority = request.args.get("priority")
    category = request.args.get("category")
    if status:
        if status not in ("open", "completed"):
            return error("Status filter must be open or completed.")
        query = query.where(Task.status == status)
    if priority:
        if priority not in ("Low", "Medium", "High"):
            return error("Priority filter must be Low, Medium, or High.")
        query = query.where(Task.priority == priority)
    if category:
        query = query.where(Task.category == category)
    ordering = request.args.get("sort", "due")
    if ordering == "created":
        query = query.order_by(Task.created_at.desc())
    elif ordering == "priority":
        query = query.order_by(Task.priority.desc(), Task.due_date)
    else:
        query = query.order_by(Task.due_date.is_(None), Task.due_date, Task.created_at)
    return jsonify(data=[t.to_dict() for t in db.session.scalars(query).all()])


@bp.post("/tasks")
@login_required
def create_task():
    try:
        fields = validate(payload())
    except (ValueError, TypeError) as exc:
        return error(str(exc))
    row = Task(user_id=current_user.id, title=fields[0], description=fields[1], due_date=fields[2], priority=fields[3], status=fields[4], category=fields[5])
    db.session.add(row)
    db.session.commit()
    return jsonify(data=row.to_dict()), 201


@bp.put("/tasks/<int:item_id>")
@login_required
def update_task(item_id):
    row = db.session.scalar(db.select(Task).where(Task.id == item_id, Task.user_id == current_user.id))
    if not row:
        return error("Task not found.", 404, "not_found")
    try:
        fields = validate(payload(), row)
    except (ValueError, TypeError) as exc:
        return error(str(exc))
    row.title, row.description, row.due_date, row.priority, row.status, row.category = fields
    db.session.commit()
    return jsonify(data=row.to_dict())


@bp.patch("/tasks/<int:item_id>/complete")
@login_required
def complete_task(item_id):
    row = db.session.scalar(db.select(Task).where(Task.id == item_id, Task.user_id == current_user.id))
    if not row:
        return error("Task not found.", 404, "not_found")
    data = payload()
    row.status = "completed" if data.get("completed", True) else "open"
    db.session.commit()
    return jsonify(data=row.to_dict())


@bp.delete("/tasks/<int:item_id>")
@login_required
def delete_task(item_id):
    row = db.session.scalar(db.select(Task).where(Task.id == item_id, Task.user_id == current_user.id))
    if not row:
        return error("Task not found.", 404, "not_found")
    db.session.delete(row)
    db.session.commit()
    return jsonify(data={"message": "Task deleted."})
