from tests.conftest import csrf_header, register


def test_attendance_math_and_zero_denominator(client):
    register(client)
    below = client.post("/api/attendance", json={"subject": "Math", "attended": 10, "total": 20, "target": 75}, headers=csrf_header(client))
    result = below.get_json()["data"]
    assert result["percentage"] == 50
    assert result["classes_needed"] == 20
    enough = client.post("/api/attendance", json={"subject": "Art", "attended": 17, "total": 22, "target": 75}, headers=csrf_header(client)).get_json()["data"]
    assert enough["classes_needed"] == 0
    empty = client.post("/api/attendance", json={"subject": "New", "attended": 0, "total": 0}, headers=csrf_header(client)).get_json()["data"]
    assert empty["percentage"] == 0 and empty["classes_needed"] == 1
    perfect = client.post("/api/attendance", json={"subject": "Perfect", "attended": 21, "total": 25, "target": 75}, headers=csrf_header(client)).get_json()["data"]
    assert perfect["can_miss"] == 3


def test_attendance_validation(client):
    register(client)
    response = client.post("/api/attendance", json={"subject": "Math", "attended": 8, "total": 7}, headers=csrf_header(client))
    assert response.status_code == 400
    assert client.get("/api/attendance").get_json()["data"] == []
