from tests.conftest import csrf_header, register


def test_task_create_complete_and_delete(client):
    register(client)
    created = client.post("/api/tasks", json={"title": "Read chapter", "due": "2026-12-01", "priority": "High", "course": "Networks"}, headers=csrf_header(client))
    assert created.status_code == 201
    task_id = created.get_json()["data"]["id"]
    completed = client.patch(f"/api/tasks/{task_id}/complete", json={"completed": True}, headers=csrf_header(client))
    assert completed.get_json()["data"]["done"] is True
    assert client.get("/api/tasks?status=completed").get_json()["data"][0]["id"] == task_id
    assert client.delete(f"/api/tasks/{task_id}", headers=csrf_header(client)).status_code == 200


def test_task_validation_and_user_isolation(client):
    register(client)
    bad = client.post("/api/tasks", json={"title": "", "priority": "urgent"}, headers=csrf_header(client))
    assert bad.status_code == 400
    created = client.post("/api/tasks", json={"title": "Private task"}, headers=csrf_header(client))
    task_id = created.get_json()["data"]["id"]
    client.post("/api/auth/logout", headers=csrf_header(client))
    register(client, "sam@example.edu", "Sam")
    assert client.get("/api/tasks").get_json()["data"] == []
    assert client.delete(f"/api/tasks/{task_id}", headers=csrf_header(client)).status_code == 404
