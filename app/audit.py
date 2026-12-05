"""Tamper-evident audit trail: every entry is chained to the previous one."""
import hashlib

from . import db

GENESIS = "GENESIS"


def _hash(prev, ts, actor, event, payload):
    material = f"{prev}|{ts}|{actor}|{event}|{payload}".encode()
    return hashlib.sha256(material).hexdigest()


def record(actor, event, payload=None):
    payload_json = db.jdump(payload or {})
    ts = db.now()
    last = db.row("SELECT hash FROM audit_log ORDER BY id DESC LIMIT 1")
    prev = last["hash"] if last else GENESIS
    h = _hash(prev, ts, actor, event, payload_json)
    db.execute(
        "INSERT INTO audit_log (ts, actor, event, payload_json, prev_hash, hash) VALUES (?,?,?,?,?,?)",
        (ts, actor, event, payload_json, prev, h),
    )
    return h


def entries(limit=200):
    return db.rows("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))


def verify():
    """Recompute the whole chain and report the first broken link, if any."""
    all_rows = db.rows("SELECT * FROM audit_log ORDER BY id ASC")
    prev = GENESIS
    for r in all_rows:
        expected = _hash(prev, r["ts"], r["actor"], r["event"], r["payload_json"])
        if r["prev_hash"] != prev or r["hash"] != expected:
            return {"ok": False, "broken_at": r["id"], "checked": len(all_rows)}
        prev = r["hash"]
    return {"ok": True, "checked": len(all_rows)}
