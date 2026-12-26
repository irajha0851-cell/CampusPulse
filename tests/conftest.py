import pytest

from backend import create_app
from backend.extensions import db


@pytest.fixture()
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret-only",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
        "WTF_CSRF_ENABLED": True,
        "SEED_DEMO_DATA": True,
    })
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def csrf_header(client):
    token = client.get("/api/auth/csrf").get_json()["data"]["csrf_token"]
    return {"X-CSRFToken": token}


def register(client, email="ira@example.edu", name="Ira", password="campuspulse123"):
    return client.post("/api/auth/register", json={"name": name, "email": email, "password": password}, headers=csrf_header(client))
