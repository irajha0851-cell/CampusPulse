from tests.conftest import csrf_header, register


def test_timetable_create_overlap_update_delete(client):
    register(client)
    first = client.post("/api/timetable", json={"day": 0, "subject": "DBMS", "start": "09:00", "end": "10:00"}, headers=csrf_header(client))
    assert first.status_code == 201, first.get_json()
    overlap = client.post("/api/timetable", json={"day": 0, "subject": "Networks", "start": "09:30", "end": "10:30"}, headers=csrf_header(client))
    assert overlap.status_code == 409
    bad = client.post("/api/timetable", json={"day": 9, "subject": "Bad", "start": "12:00", "end": "11:00"}, headers=csrf_header(client))
    assert bad.status_code == 400
    row_id = first.get_json()["data"]["id"]
    changed = client.put(f"/api/timetable/{row_id}", json={"day": 1, "subject": "DBMS II", "start": "10:00", "end": "11:00"}, headers=csrf_header(client))
    assert changed.get_json()["data"]["subject"] == "DBMS II"
    assert client.delete(f"/api/timetable/{row_id}", headers=csrf_header(client)).status_code == 200


def test_timetable_isolation(client):
    register(client)
    row = client.post("/api/timetable", json={"day": 1, "subject": "Private", "start": "10:00", "end": "11:00"}, headers=csrf_header(client)).get_json()["data"]
    client.post("/api/auth/logout", headers=csrf_header(client))
    register(client, "sam@example.edu", "Sam")
    assert client.get("/api/timetable").get_json()["data"] == []
    assert client.put(f"/api/timetable/{row['id']}", json={"day": 1, "subject": "stolen", "start": "10:00", "end": "11:00"}, headers=csrf_header(client)).status_code == 404
