from datetime import date, datetime
from flask import jsonify, request


def payload():
    value = request.get_json(silent=True)
    return value if isinstance(value, dict) else {}


def error(message, status=400, code="invalid_request", details=None):
    body = {"error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return jsonify(body), status


def required_text(data, key, label, max_length, optional=False):
    value = data.get(key, "")
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValueError(f"{label} must be text.")
    value = value.strip()
    if not value and not optional:
        raise ValueError(f"{label} is required.")
    if len(value) > max_length:
        raise ValueError(f"{label} must be {max_length} characters or fewer.")
    return value


def parse_date(value, label="Date", optional=False):
    if optional and (value is None or value == ""):
        return None
    if not isinstance(value, str):
        raise ValueError(f"{label} must use YYYY-MM-DD format.")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{label} must use YYYY-MM-DD format.") from exc


def parse_time(value, label="Time"):
    if not isinstance(value, str):
        raise ValueError(f"{label} must use HH:MM 24-hour format.")
    try:
        parsed = datetime.strptime(value, "%H:%M").time()
    except ValueError as exc:
        raise ValueError(f"{label} must use HH:MM 24-hour format.") from exc
    return parsed.strftime("%H:%M")
