from app import create_app


def test_health(monkeypatch, tmp_path):
    monkeypatch.setenv("BOOSTMON_DB", str(tmp_path / "boostmon.db"))
    response = create_app().test_client().get("/health")
    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "ok"
    assert body["service"] == "boostmon"
    assert body["database"] == "ok"
    assert (tmp_path / "boostmon.db").is_file()


def test_api_v1(monkeypatch, tmp_path):
    monkeypatch.setenv("BOOSTMON_DB", str(tmp_path / "boostmon.db"))
    response = create_app().test_client().get("/api/v1")
    assert response.status_code == 200
    body = response.get_json()
    assert body["service"] == "boostmon"
    assert body["version"] == "0.1.0"
    assert body["ledger"] == "/api/v1/ledger"
    assert body["system_health"] == "/api/v1/system-health"


def test_ledger_keeps_latest_device(monkeypatch, tmp_path):
    monkeypatch.setenv("BOOSTMON_DB", str(tmp_path / "boostmon.db"))
    client = create_app().test_client()
    first = client.post(
        "/api/v1/ledger",
        json={
            "devices": [
                {
                    "id": "PB-01",
                    "status": "available",
                    "kiosk_id": "A",
                    "bay_id": 1,
                    "charge": 97,
                    "rental_id": None,
                }
            ]
        },
    )
    assert first.status_code == 201
    second = client.post(
        "/api/v1/ledger",
        json={
            "id": "PB-01",
            "status": "activated",
            "kiosk_id": None,
            "bay_id": None,
            "charge": 90,
            "rental_id": "rnt-1",
        },
    )
    assert second.status_code == 201

    current = client.get("/api/v1/ledger").get_json()["devices"]
    assert len(current) == 1
    assert current[0]["status"] == "activated"
    assert current[0]["kiosk_id"] is None
    assert current[0]["rental_id"] == "rnt-1"

    history = client.get("/api/v1/ledger?history=1").get_json()["devices"]
    assert [row["status"] for row in history] == ["activated", "available"]


def test_system_health_from_kiosk_snapshot(monkeypatch, tmp_path):
    monkeypatch.setenv("BOOSTMON_DB", str(tmp_path / "boostmon.db"))
    client = create_app().test_client()
    response = client.post(
        "/api/v1/system-health",
        json={
            "kiosks": {
                "A": {"id": "A", "name": "Location A", "online": True, "reader": "idle"},
                "B": {"id": "B", "name": "Location B", "online": False, "reader": "idle"},
            },
            "host": {"status": "online", "detail": "flow idle"},
        },
    )
    assert response.status_code == 201
    assert response.get_json()["recorded"] == 3

    samples = client.get("/api/v1/system-health").get_json()["samples"]
    by_subject = {row["subject"]: row for row in samples}
    assert by_subject["A"]["status"] == "online"
    assert by_subject["A"]["detail"] == "Location A reader idle"
    assert by_subject["B"]["status"] == "offline"
    assert by_subject["host"]["source"] == "host"


def test_ledger_rejects_bad_charge(monkeypatch, tmp_path):
    monkeypatch.setenv("BOOSTMON_DB", str(tmp_path / "boostmon.db"))
    client = create_app().test_client()
    response = client.post(
        "/api/v1/ledger",
        json={"id": "PB-01", "status": "available", "charge": 120},
    )
    assert response.status_code == 400
