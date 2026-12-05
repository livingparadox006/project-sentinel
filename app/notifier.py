"""Ranked notification feed + pending patches."""
from . import db

ORDER = {"God": 0, "Dragon": 1, "Demon": 2, "Tiger": 3, "Wolf": 4}


def add(level, title, body, incident_id=None):
    db.execute(
        "INSERT INTO notifications (level, title, body, incident_id, created_at) VALUES (?,?,?,?,?)",
        (level, title, body, incident_id, db.now()),
    )


def list_all(limit=100):
    items = db.rows("SELECT * FROM notifications ORDER BY created_at DESC LIMIT ?", (limit,))
    items.sort(key=lambda n: ORDER.get(n["level"], 9))
    return items


def pending_patches():
    pending = []
    for inc in db.rows("SELECT * FROM incidents WHERE status NOT IN ('recovered','denied','closed')"):
        pending.append({"kind": "incident", "id": inc["id"], "title": inc["title"],
                        "level": inc["beast_level"], "status": inc["status"]})
    for a in db.rows("SELECT * FROM approvals WHERE decision = 'pending'"):
        pending.append({"kind": "approval", "id": a["id"],
                        "title": f"Action #{a['action_id']} waiting for approval",
                        "level": "Tiger", "status": "pending"})
    for v in db.rows("SELECT * FROM verifications WHERE passed = 0"):
        pending.append({"kind": "verification", "id": v["id"],
                        "title": f"Failed verification: {v['metric']}",
                        "level": "Demon", "status": "failed"})
    return pending
