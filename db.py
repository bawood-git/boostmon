import os
import sqlite3
from pathlib import Path


def database_path() -> Path:
    configured = os.environ.get("BOOSTMON_DB")
    if configured:
        return Path(configured)
    return Path(__file__).resolve().parent / "instance" / "boostmon.db"


def connect() -> sqlite3.Connection:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


SCHEMA = """
CREATE TABLE IF NOT EXISTS ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_at TEXT NOT NULL,
    device_id TEXT NOT NULL,
    status TEXT NOT NULL,
    kiosk_id TEXT,
    bay_id INTEGER,
    charge INTEGER NOT NULL,
    rental_id TEXT
);

CREATE TABLE IF NOT EXISTS system_health (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_at TEXT NOT NULL,
    source TEXT NOT NULL,
    subject TEXT NOT NULL,
    status TEXT NOT NULL,
    detail TEXT
);
"""


def init_db() -> None:
    with connect() as connection:
        connection.executescript(SCHEMA)


def record_ledger(rows: list[dict]) -> int:
    with connect() as connection:
        connection.executemany(
            """
            INSERT INTO ledger (
                recorded_at, device_id, status, kiosk_id, bay_id, charge, rental_id
            ) VALUES (
                :recorded_at, :device_id, :status, :kiosk_id, :bay_id, :charge, :rental_id
            )
            """,
            rows,
        )
        return connection.execute("SELECT last_insert_rowid()").fetchone()[0]


def ledger_rows(*, history: bool, limit: int) -> list[dict]:
    if history:
        query = "SELECT * FROM ledger ORDER BY id DESC LIMIT ?"
        parameters = (limit,)
    else:
        query = """
            SELECT ledger.*
            FROM ledger
            JOIN (
                SELECT device_id, MAX(id) AS id
                FROM ledger
                GROUP BY device_id
            ) latest ON latest.id = ledger.id
            ORDER BY ledger.device_id
        """
        parameters = ()
    with connect() as connection:
        return [_row(row) for row in connection.execute(query, parameters)]


def record_health(rows: list[dict]) -> int:
    with connect() as connection:
        connection.executemany(
            """
            INSERT INTO system_health (
                recorded_at, source, subject, status, detail
            ) VALUES (
                :recorded_at, :source, :subject, :status, :detail
            )
            """,
            rows,
        )
        return connection.execute("SELECT last_insert_rowid()").fetchone()[0]


def health_rows(*, history: bool, limit: int) -> list[dict]:
    if history:
        query = "SELECT * FROM system_health ORDER BY id DESC LIMIT ?"
        parameters = (limit,)
    else:
        query = """
            SELECT system_health.*
            FROM system_health
            JOIN (
                SELECT source, subject, MAX(id) AS id
                FROM system_health
                GROUP BY source, subject
            ) latest ON latest.id = system_health.id
            ORDER BY system_health.source, system_health.subject
        """
        parameters = ()
    with connect() as connection:
        return [_row(row) for row in connection.execute(query, parameters)]


def _row(row: sqlite3.Row) -> dict:
    return {key: row[key] for key in row.keys()}


def check_db() -> bool:
    try:
        with connect() as connection:
            connection.execute("SELECT 1")
    except sqlite3.Error:
        return False
    return True
