from tests.conftest import csrf_header, register


def test_register_duplicate_login_logout_and_me(client):
    created = register(client)
    assert created.status_code == 201
    assert "password_hash" not in created.get_json()["data"]["user"]
    assert client.get("/api/auth/me").status_code == 200
    duplicate = client.post("/api/auth/register", json={"name": "Ira", "email": "IRA@example.edu", "password": "campuspulse123"}, headers=csrf_header(client))
    assert duplicate.status_code == 409
    client.post("/api/auth/logout", headers=csrf_header(client))
    assert client.get("/api/auth/me").status_code == 401
    failed = client.post("/api/auth/login", json={"email": "ira@example.edu", "password": "wrongpass"}, headers=csrf_header(client))
    assert failed.status_code == 401
    logged = client.post("/api/auth/login", json={"email": "ira@example.edu", "password": "campuspulse123"}, headers=csrf_header(client))
    assert logged.status_code == 200


def test_auth_mutations_require_csrf(client):
    response = client.post("/api/auth/register", json={"name": "Ira", "email": "ira@example.edu", "password": "campuspulse123"})
    assert response.status_code == 400


def test_protected_endpoint(client):
    assert client.get("/api/tasks").status_code == 401
