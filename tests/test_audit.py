import sqlite3
import pytest
from app import audit


def test_event_is_recorded(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "a.db"))
    audit.log_event("alice", "upload", "file1", True, "127.0.0.1")
    rows = audit.recent_events()
    assert len(rows) == 1
    assert rows[0][2] == "alice" and rows[0][3] == "upload"


def test_log_cannot_be_modified_or_deleted(tmp_path, monkeypatch):
    path = str(tmp_path / "a.db")
    monkeypatch.setenv("AUDIT_DB_PATH", path)
    audit.log_event("alice", "download", "file1", True, None)
    conn = sqlite3.connect(path)
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM audit_log")
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("UPDATE audit_log SET username = 'bob'")


def test_newlines_cannot_forge_entries(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "a.db"))
    audit.log_event("evil\n2026-01-01 admin download", "login", None, False, None)
    assert "\n" not in audit.recent_events()[0][2]