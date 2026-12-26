from collections.abc import Callable


def test_wsgi_application_import():
    import wsgi
    assert hasattr(wsgi, "application")
    assert isinstance(wsgi.application, Callable)
    assert hasattr(wsgi.application, "wsgi_app")


def test_wsgi_client_health():
    import wsgi
    client = wsgi.application.test_client()
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"
    assert response.get_json()["application"] == "Campus Pulse"


def test_wsgi_serves_frontend():
    import wsgi
    client = wsgi.application.test_client()
    index_res = client.get("/")
    assert index_res.status_code == 200
    assert "Campus Pulse" in index_res.get_data(as_text=True)
    css_res = client.get("/styles.css")
    assert css_res.status_code == 200
    js_res = client.get("/app.js")
    assert js_res.status_code == 200
