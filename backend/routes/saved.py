from flask import Blueprint, jsonify
from flask_login import current_user, login_required

from ..extensions import db
from ..models import CatalogItem, Event, Notice, SavedItem
from . import error, payload

bp = Blueprint("saved", __name__)


@bp.get("/saved")
@login_required
def list_saved():
    rows = db.session.scalars(db.select(SavedItem).where(SavedItem.user_id == current_user.id).order_by(SavedItem.created_at.desc())).all()
    result = []
    for saved in rows:
        model = {"notice": Notice, "event": Event, "opportunity": CatalogItem, "resource": CatalogItem}.get(saved.item_type)
        owner_clause = db.or_(model.owner_id.is_(None), model.owner_id == current_user.id)
        query = db.select(model).where(model.id == saved.item_id, owner_clause)
        if saved.item_type in ("opportunity", "resource"):
            query = query.where(model.kind == saved.item_type)
        item = db.session.scalar(query) if model else None
        if item:
            result.append({**saved.to_dict(), "item": item.to_dict()})
    return jsonify(data=result)


@bp.post("/saved")
@login_required
def save_item():
    data = payload()
    item_type = data.get("item_type", data.get("type"))
    try:
        item_id = int(data.get("item_id", data.get("id")))
    except (TypeError, ValueError):
        return error("Item ID must be an integer.")
    if item_type not in ("notice", "event", "opportunity", "resource"):
        return error("Unsupported saved item type.")
    model = {"notice": Notice, "event": Event, "opportunity": CatalogItem, "resource": CatalogItem}[item_type]
    query = db.select(model).where(model.id == item_id, db.or_(model.owner_id.is_(None), model.owner_id == current_user.id))
    if item_type in ("opportunity", "resource"):
        query = query.where(model.kind == item_type)
    item = db.session.scalar(query)
    if not item:
        return error("Item not found.", 404, "not_found")
    row = db.session.scalar(db.select(SavedItem).where(SavedItem.user_id == current_user.id, SavedItem.item_type == item_type, SavedItem.item_id == item_id))
    if not row:
        row = SavedItem(user_id=current_user.id, item_type=item_type, item_id=item_id)
        db.session.add(row)
        db.session.commit()
    return jsonify(data={**row.to_dict(), "item": item.to_dict()}), 201


@bp.delete("/saved/<int:item_id>")
@login_required
def unsave_item(item_id):
    row = db.session.scalar(db.select(SavedItem).where(SavedItem.id == item_id, SavedItem.user_id == current_user.id))
    if not row:
        return error("Saved item not found.", 404, "not_found")
    db.session.delete(row)
    db.session.commit()
    return jsonify(data={"message": "Saved item removed."})
