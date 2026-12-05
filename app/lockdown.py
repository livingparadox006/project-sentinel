"""God-level lockdown: containment, never destruction.

Freezes actions, quarantines the demo component, requires a manual unlock code.
Data is never deleted.
"""
import httpx

from . import audit, config, db


def active():
    r = db.row("SELECT * FROM lockdown WHERE active = 1 ORDER BY id DESC LIMIT 1")
    return r


def status():
    r = active()
    return {"locked": bool(r), "reason": (r or {}).get("reason"),
            "since": (r or {}).get("triggered_at")}


def engage(reason, actor="sentinel"):
    if active():
        return status()
    db.execute("INSERT INTO lockdown (active, reason, triggered_at) VALUES (1, ?, ?)",
               (reason, db.now()))
    # quarantine the demo component (safe simulation of network isolation)
    try:
        with httpx.Client(timeout=3) as c:
            c.get(f"{config.DEMO_URL}/quarantine?on=1")
    except Exception:
        pass
    audit.record(actor, "lockdown.engaged", {"reason": reason,
                                              "mode": config.QUARANTINE_MODE})
    db.execute(
        "INSERT INTO notifications (level, title, body, incident_id, created_at) VALUES (?,?,?,?,?)",
        ("God", "GOD-LEVEL THREAT CONTAINED",
         "System locked. Traffic blocked. No actions allowed. Manual repair by the official team required.",
         None, db.now()),
    )
    return status()


def unlock(code, by):
    if code != config.UNLOCK_CODE:
        audit.record(by or "unknown", "lockdown.unlock_denied", {})
        return {"ok": False, "error": "invalid unlock code"}
    r = active()
    if not r:
        return {"ok": True, "note": "not locked"}
    db.execute("UPDATE lockdown SET active = 0, unlocked_by = ?, unlocked_at = ? WHERE id = ?",
               (by, db.now(), r["id"]))
    try:
        with httpx.Client(timeout=3) as c:
            c.get(f"{config.DEMO_URL}/quarantine?on=0")
    except Exception:
        pass
    audit.record(by, "lockdown.unlocked", {"lockdown_id": r["id"]})
    return {"ok": True}
