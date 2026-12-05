"""SQLite storage for Sentinel."""
import json
import sqlite3
import time

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS servers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT, host TEXT, port INTEGER, user TEXT,
    auth_method TEXT, key_path TEXT, status TEXT, created_at REAL
);
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    server_id INTEGER, title TEXT, summary TEXT, severity TEXT,
    beast_level TEXT, status TEXT, rule TEXT,
    detected_at REAL, diagnosed_at REAL, closed_at REAL,
    root_cause TEXT, confidence REAL, diagnosis_source TEXT,
    matched_playbooks TEXT
);
CREATE TABLE IF NOT EXISTS evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER, ref TEXT, kind TEXT, source TEXT,
    content TEXT, created_at REAL
);
CREATE TABLE IF NOT EXISTS playbooks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE, topic TEXT, name TEXT, severity TEXT,
    detection TEXT, cause TEXT, solution TEXT, action TEXT,
    approval TEXT, verification TEXT, source TEXT
);
CREATE TABLE IF NOT EXISTS actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER, action_id TEXT, params_json TEXT,
    command_preview TEXT, beast_level TEXT, risk_reason TEXT,
    status TEXT, output TEXT, rollback_of INTEGER,
    created_at REAL, executed_at REAL
);
CREATE TABLE IF NOT EXISTS approvals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action_id INTEGER, requested_at REAL, decided_at REAL,
    decided_by TEXT, decision TEXT, note TEXT,
    approvers TEXT
);
CREATE TABLE IF NOT EXISTS verifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER, action_id INTEGER, metric TEXT,
    before TEXT, after TEXT, threshold TEXT, passed INTEGER,
    note TEXT, created_at REAL
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL, actor TEXT, event TEXT, payload_json TEXT,
    prev_hash TEXT, hash TEXT
);
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    level TEXT, title TEXT, body TEXT, incident_id INTEGER,
    read INTEGER DEFAULT 0, created_at REAL
);
CREATE TABLE IF NOT EXISTS changes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target TEXT, diff TEXT, verdict TEXT, beast_level TEXT,
    warnings TEXT, created_at REAL
);
CREATE TABLE IF NOT EXISTS lockdown (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    active INTEGER, reason TEXT, triggered_at REAL,
    unlocked_by TEXT, unlocked_at REAL
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
"""


def connect():
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    with connect() as conn:
        conn.executescript(SCHEMA)


def rows(sql, params=()):
    with connect() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def row(sql, params=()):
    r = rows(sql, params)
    return r[0] if r else None


def execute(sql, params=()):
    with connect() as conn:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid


def now():
    return time.time()


def jdump(v):
    return json.dumps(v, default=str)
