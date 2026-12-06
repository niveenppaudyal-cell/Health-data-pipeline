import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone


def _conn():
    conn = sqlite3.connect(os.environ.get("AUDIT_DB_PATH", "audit.db"))
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS audit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        username TEXT,
        action TEXT NOT NULL,
        target TEXT,
        success INTEGER NOT NULL,
        ip TEXT
    );
    CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit_log
    BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
    CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit_log
    BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
    """)
    return conn


def _clean(value, limit=64):
    """Strip newlines and cap length so attackers can't forge log lines."""
    if value is None:
        return None
    return str(value).replace("\n", " ").replace("\r", " ")[:limit]


def log_event(username, action, target=None, success=True, ip=None):
    with closing(_conn()) as conn, conn:
        conn.execute(
            "INSERT INTO audit_log (ts, username, action, target, success, ip) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), _clean(username), _clean(action),
             _clean(target), 1 if success else 0, _clean(ip)),
        )


def recent_events(limit=100):
    with closing(_conn()) as conn:
        return conn.execute(
            "SELECT id, ts, username, action, target, success, ip "
            "FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()