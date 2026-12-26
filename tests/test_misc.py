from backend import create_app
from tests.conftest import csrf_header, register


def test_health_and_dashboard(client):
    assert client.get("/api/health").get_json() == {"status": "ok", "application": "Campus Pulse"}
    register(client)
    result = client.get("/api/dashboard")
    assert result.status_code == 200
    assert "classes_today" in result.get_json()["data"]


def test_saved_duplicate_and_user_isolation(client):
    register(client)
    notice_id = client.get("/api/notices").get_json()["data"][0]["id"]
    body = {"type": "notice", "id": notice_id}
    assert client.post("/api/saved", json=body, headers=csrf_header(client)).status_code == 201
    client.post("/api/saved", json=body, headers=csrf_header(client))
    assert len(client.get("/api/saved").get_json()["data"]) == 1
    client.post("/api/auth/logout", headers=csrf_header(client))
    register(client, "sam@example.edu", "Sam")
    assert client.get("/api/saved").get_json()["data"] == []


def test_profile_and_personal_event_notice_access(client):
    register(client)
    profile = client.put("/api/profile", json={"name": "Ira Sen", "department": "Engineering", "semester": "6", "section": "B", "college": "IEM"}, headers=csrf_header(client))
    assert profile.status_code == 200 and profile.get_json()["data"]["college"] == "IEM"
    event = client.post("/api/events", json={"title": "My seminar", "date": "2026-12-10", "time": "10:30", "location": "Hall 1", "category": "Academic"}, headers=csrf_header(client))
    assert event.status_code == 201
    notice = client.post("/api/notices", json={"title": "My club update", "body": "Meet after class.", "date": "2026-11-21", "category": "Campus"}, headers=csrf_header(client))
    assert notice.status_code == 201
    event_id = event.get_json()["data"]["id"]
    client.post("/api/auth/logout", headers=csrf_header(client))
    register(client, "sam@example.edu", "Sam")
    assert client.get("/api/profile").get_json()["data"]["name"] == "Sam"
    assert str(event_id) not in [x["id"] for x in client.get("/api/events").get_json()["data"]]
    assert client.delete(f"/api/events/{event_id}", headers=csrf_header(client)).status_code == 404


def test_catalog_persistence_and_static_file_allowlist(client):
    register(client)
    created = client.post("/api/catalog/resource", json={"title": "My notes", "subject": "Math", "type": "Notes", "semester": "3"}, headers=csrf_header(client))
    assert created.status_code == 201
    assert any(x["title"] == "My notes" for x in client.get("/api/catalog/resource").get_json()["data"])
    rejected = client.post("/api/catalog/resource", json={"title": "Unsafe", "link": "javascript:alert(1)"}, headers=csrf_header(client))
    assert rejected.status_code == 400
    assert client.get("/config.py").status_code == 404
    assert client.get("/styles.css").status_code == 200


def test_legacy_import_is_scoped_and_idempotent(client):
    register(client)
    legacy = {
        "profile": {"name": "Ira", "department": "CS", "semester": "5"},
        "timetable": [{"id": "old-class", "day": 0, "subject": "Legacy DB", "start": "09:00", "end": "10:00"}],
        "tasks": [{"id": "old-task", "title": "Legacy work", "due": "2026-12-01", "priority": "High", "course": "DB"}],
        "attendance": [{"id": "old-att", "subject": "Legacy math", "attended": 8, "total": 10, "target": 75}],
        "notices": [{"id": "old-notice", "title": "Legacy notice", "body": "Saved notice", "category": "Campus", "date": "2026-11-20"}],
        "events": [], "saved": [{"type": "notice", "id": "old-notice"}],
    }
    first = client.post("/api/import/local-data", json=legacy, headers=csrf_header(client))
    assert first.status_code == 200
    assert first.get_json()["data"]["imported"]["saved"] == 1
    second = client.post("/api/import/local-data", json=legacy, headers=csrf_header(client))
    assert second.status_code == 200
    assert second.get_json()["data"]["imported"]["tasks"] == 0
    assert len(client.get("/api/tasks").get_json()["data"]) == 1
    assert len(client.get("/api/saved").get_json()["data"]) == 1


def test_clear_data_only_clears_current_account(client):
    register(client)
    client.post("/api/tasks", json={"title": "My task"}, headers=csrf_header(client))
    client.delete("/api/profile/data", headers=csrf_header(client))
    assert client.get("/api/tasks").get_json()["data"] == []
    assert client.get("/api/auth/me").status_code == 200


def test_database_records_survive_app_restart(app):
    client1 = app.test_client()
    register(client1)
    created = client1.post("/api/tasks", json={"title": "Persistent task", "due": "2026-12-04"}, headers=csrf_header(client1))
    assert created.status_code == 201
    restarted = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret-only",
        "SQLALCHEMY_DATABASE_URI": app.config["SQLALCHEMY_DATABASE_URI"],
        "WTF_CSRF_ENABLED": True,
        "SEED_DEMO_DATA": True,
    })
    client2 = restarted.test_client()
    token = csrf_header(client2)
    logged = client2.post("/api/auth/login", json={"email": "ira@example.edu", "password": "campuspulse123"}, headers=token)
    assert logged.status_code == 200
    assert client2.get("/api/tasks").get_json()["data"][0]["title"] == "Persistent task"
