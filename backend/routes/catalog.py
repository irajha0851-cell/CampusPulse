from flask import Blueprint, jsonify
from flask_login import current_user, login_required
from urllib.parse import urlparse

from ..extensions import db
from ..models import CatalogItem, SavedItem
from . import error, parse_date, payload, required_text

bp = Blueprint("catalog", __name__)
ALLOWED = {"directory", "opportunity", "resource"}
DETAILS = {
    "directory": {"type": 80, "location": 180, "hours": 120, "contact": 180, "keywords": 400},
    "opportunity": {"organizer": 180, "category": 80, "deadline": 10, "eligibility": 240, "link": 1000},
    "resource": {"subject": 140, "semester": 80, "type": 80, "link": 1000},
}


def validate(kind, data):
    title = required_text(data, "title", "Title", 200)
    description = required_text(data, "description", "Description", 4000, optional=True)
    details = {}
    for key, limit in DETAILS[kind].items():
        details[key] = required_text(data, key, key.replace("_", " ").title(), limit, optional=True)
    if kind in ("opportunity", "resource") and details["link"]:
        url = urlparse(details["link"])
        if url.scheme not in ("http", "https") or not url.netloc:
            raise ValueError("Resource links must start with http:// or https://.")
    if kind == "opportunity" and details["deadline"]:
        parse_date(details["deadline"], "Deadline")
    return title, description, details


@bp.get("/catalog/<kind>")
def list_items(kind):
    if kind not in ALLOWED:
        return error("Unknown catalog.", 404, "not_found")
    query = db.select(CatalogItem).where(CatalogItem.kind == kind, db.or_(CatalogItem.owner_id.is_(None), CatalogItem.owner_id == (current_user.id if current_user.is_authenticated else -1))).order_by(CatalogItem.title)
    return jsonify(data=[item.to_dict() for item in db.session.scalars(query).all()])


@bp.post("/catalog/<kind>")
@login_required
def create_item(kind):
    if kind not in ALLOWED:
        return error("Unknown catalog.", 404, "not_found")
    try:
        title, description, details = validate(kind, payload())
    except ValueError as exc:
        return error(str(exc))
    item = CatalogItem(kind=kind, owner_id=current_user.id, title=title, description=description, details=details)
    db.session.add(item)
    db.session.commit()
    return jsonify(data=item.to_dict()), 201


@bp.put("/catalog/<kind>/<int:item_id>")
@login_required
def update_item(kind, item_id):
    if kind not in ALLOWED:
        return error("Unknown catalog.", 404, "not_found")
    item = db.session.scalar(db.select(CatalogItem).where(CatalogItem.id == item_id, CatalogItem.kind == kind, CatalogItem.owner_id == current_user.id))
    if not item:
        return error("Catalog item not found.", 404, "not_found")
    try:
        item.title, item.description, item.details = validate(kind, payload())
    except ValueError as exc:
        return error(str(exc))
    db.session.commit()
    return jsonify(data=item.to_dict())


@bp.delete("/catalog/<kind>/<int:item_id>")
@login_required
def delete_item(kind, item_id):
    if kind not in ALLOWED:
        return error("Unknown catalog.", 404, "not_found")
    item = db.session.scalar(db.select(CatalogItem).where(CatalogItem.id == item_id, CatalogItem.kind == kind, CatalogItem.owner_id == current_user.id))
    if not item:
        return error("Catalog item not found.", 404, "not_found")
    item_type = "opportunity" if kind == "opportunity" else "resource" if kind == "resource" else None
    if item_type:
        db.session.execute(db.delete(SavedItem).where(SavedItem.item_type == item_type, SavedItem.item_id == item.id))
    db.session.delete(item)
    db.session.commit()
    return jsonify(data={"message": "Catalog item deleted."})
