from app import create_app


def test_health():
    response = create_app().test_client().get("/health")
    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "ok"
    assert body["service"] == "boostmon"


def test_api_v1():
    response = create_app().test_client().get("/api/v1")
    assert response.status_code == 200
    body = response.get_json()
    assert body["service"] == "boostmon"
    assert body["version"] == "0.1.0"
