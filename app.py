from datetime import datetime, timezone

from flask import Flask, jsonify, request

from db import check_db, health_rows, init_db, ledger_rows, record_health, record_ledger


def create_app() -> Flask:
    init_db()
    app = Flask(__name__)

    @app.get("/")
    def index():
        return jsonify(
            service="boostmon",
            health="/health",
            api="/api/v1",
        )

    @app.get("/health")
    def health():
        database = "ok" if check_db() else "error"
        status = "ok" if database == "ok" else "error"
        code = 200 if status == "ok" else 503
        return jsonify(status=status, service="boostmon", database=database), code

    @app.get("/api/v1")
    def api_v1():
        return jsonify(
            service="boostmon",
            version="0.1.0",
            ledger="/api/v1/ledger",
            system_health="/api/v1/system-health",
        )

    @app.post("/api/v1/ledger")
    def post_ledger():
        body = request.get_json(silent=True) or {}
        devices = body.get("devices", body)
        if isinstance(devices, dict):
            devices = [devices]
        if not isinstance(devices, list) or not devices:
            return jsonify(error="devices is required"), 400
        if len(devices) > 100:
            return jsonify(error="devices exceeds 100 rows"), 400
        try:
            rows = [_ledger_row(device) for device in devices]
        except ValueError as error:
            return jsonify(error=str(error)), 400
        record_ledger(rows)
        return jsonify(recorded=len(rows)), 201

    @app.get("/api/v1/ledger")
    def get_ledger():
        history, limit, error = _list_args()
        if error:
            return jsonify(error=error), 400
        return jsonify(devices=ledger_rows(history=history, limit=limit))

    @app.post("/api/v1/system-health")
    def post_system_health():
        body = request.get_json(silent=True) or {}
        try:
            rows = _health_rows_from(body)
        except ValueError as error:
            return jsonify(error=str(error)), 400
        if not rows:
            return jsonify(error="kiosks or a health sample is required"), 400
        if len(rows) > 100:
            return jsonify(error="health exceeds 100 rows"), 400
        record_health(rows)
        return jsonify(recorded=len(rows)), 201

    @app.get("/api/v1/system-health")
    def get_system_health():
        history, limit, error = _list_args()
        if error:
            return jsonify(error=error), 400
        return jsonify(samples=health_rows(history=history, limit=limit))

    return app


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _list_args() -> tuple[bool, int, str | None]:
    history = request.args.get("history", "0") in {"1", "true", "yes"}
    raw_limit = request.args.get("limit", "50")
    try:
        limit = int(raw_limit)
    except ValueError:
        return False, 0, "limit must be an integer"
    if limit < 1 or limit > 200:
        return False, 0, "limit must be from 1 to 200"
    return history, limit, None


def _ledger_row(device: dict) -> dict:
    if not isinstance(device, dict):
        raise ValueError("each device must be an object")
    device_id = _short(device.get("device_id") or device.get("id"), "device_id", 20)
    status = _short(device.get("status"), "status", 20)
    if status not in {"available", "activated"}:
        raise ValueError("status must be available or activated")
    charge = device.get("charge")
    if isinstance(charge, bool) or not isinstance(charge, int) or charge < 0 or charge > 100:
        raise ValueError("charge must be an integer from 0 to 100")
    return {
        "recorded_at": _now(),
        "device_id": device_id,
        "status": status,
        "kiosk_id": _optional_short(device.get("kiosk_id"), "kiosk_id", 20),
        "bay_id": _optional_bay(device.get("bay_id")),
        "charge": charge,
        "rental_id": _optional_short(device.get("rental_id"), "rental_id", 40),
    }


def _health_rows_from(body: dict) -> list[dict]:
    if not isinstance(body, dict):
        raise ValueError("body must be an object")
    rows = []
    kiosks = body.get("kiosks")
    if isinstance(kiosks, dict):
        kiosks = list(kiosks.values())
    if isinstance(kiosks, list):
        for kiosk in kiosks:
            rows.append(_kiosk_health(kiosk))
    host = body.get("host")
    if isinstance(host, dict):
        rows.append(_sample("host", "host", host.get("status") or "online", host.get("detail")))
    if body.get("source") or body.get("subject"):
        rows.append(
            _sample(
                body.get("source"),
                body.get("subject"),
                body.get("status"),
                body.get("detail"),
            )
        )
    return rows


def _kiosk_health(kiosk: dict) -> dict:
    if not isinstance(kiosk, dict):
        raise ValueError("each kiosk must be an object")
    subject = _short(kiosk.get("id") or kiosk.get("subject"), "kiosk id", 20)
    online = kiosk.get("online")
    if not isinstance(online, bool):
        raise ValueError("kiosk online must be true or false")
    reader = _optional_short(kiosk.get("reader"), "reader", 20)
    name = _optional_short(kiosk.get("name"), "name", 80)
    detail = " ".join(part for part in (name, f"reader {reader}" if reader else None) if part)
    return _sample("kiosk", subject, "online" if online else "offline", detail or None)


def _sample(source, subject, status, detail) -> dict:
    return {
        "recorded_at": _now(),
        "source": _short(source, "source", 20),
        "subject": _short(subject, "subject", 40),
        "status": _short(status, "status", 20),
        "detail": _optional_short(detail, "detail", 200),
    }


def _short(value, name: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")
    value = value.strip()
    if len(value) > limit:
        raise ValueError(f"{name} is too long")
    return value


def _optional_short(value, name: str, limit: int) -> str | None:
    if value is None or value == "":
        return None
    return _short(value, name, limit)


def _optional_bay(value) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 1 or value > 64:
        raise ValueError("bay_id must be an integer from 1 to 64")
    return value
