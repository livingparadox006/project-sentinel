"""Sentinel web server: API + dashboard + background monitor loop."""
import asyncio
import contextlib
import json
import threading
import time

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import (audit, change_guard, collector, config, db, engine, evals,
               lockdown, notifier, playbooks)


def _start_embedded_demo():
    """Run the instrumented demo app in this same process (cloud single-service mode)."""
    import uvicorn

    from demo_app.app import app as demo_app

    server = uvicorn.Server(uvicorn.Config(
        demo_app, host="127.0.0.1", port=config.DEMO_PORT, log_level="warning"))
    threading.Thread(target=server.run, daemon=True, name="embedded-demo").start()
    for _ in range(50):
        try:
            if httpx.get(f"{config.DEMO_URL}/health", timeout=0.5).status_code < 600:
                return
        except Exception:
            time.sleep(0.1)


@contextlib.asynccontextmanager
async def lifespan(app):
    db.init_db()
    playbooks.seed()
    if config.EMBED_DEMO:
        await asyncio.to_thread(_start_embedded_demo)
    if not db.row("SELECT id FROM servers LIMIT 1"):
        db.execute(
            "INSERT INTO servers (name, host, port, user, auth_method, status, created_at) VALUES (?,?,?,?,?,?,?)",
            ("demo-server", "127.0.0.1", config.DEMO_PORT, "demo", "local", "online", db.now()),
        )
    tasks = [asyncio.create_task(monitor_loop()), asyncio.create_task(approval_watcher())]
    yield
    for t in tasks:
        t.cancel()


async def monitor_loop():
    while True:
        try:
            snapshot = await asyncio.to_thread(collector.fetch_metrics)
            await asyncio.to_thread(engine.process_metrics, snapshot)
        except Exception:
            pass
        await asyncio.sleep(config.POLL_SECONDS)


async def approval_watcher():
    while True:
        try:
            await asyncio.to_thread(engine.expire_approvals)
        except Exception:
            pass
        await asyncio.sleep(30)


app = FastAPI(title="Sentinel", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(config.WEB_DIR)), name="static")


@app.get("/")
def index():
    return FileResponse(config.WEB_DIR / "index.html")


# ---------------------------------------------------------------- overview
@app.get("/api/overview")
def overview():
    metrics = collector.fetch_metrics()
    active = db.rows(
        "SELECT * FROM incidents WHERE status NOT IN ('recovered','denied','closed') ORDER BY detected_at DESC LIMIT 5")
    counts = db.row("""SELECT
        (SELECT COUNT(*) FROM incidents) AS incidents,
        (SELECT COUNT(*) FROM approvals WHERE decision='pending') AS pending_approvals,
        (SELECT COUNT(*) FROM notifications) AS notifications""")
    return {"metrics": metrics, "lockdown": lockdown.status(), "active_incidents": active,
            "counts": counts, "servers": db.rows("SELECT * FROM servers"),
            "beast_legend": [{"level": l, "approval": a} for l, a in
                             [("Wolf", "automatic"), ("Tiger", "confirm"), ("Demon", "explicit"),
                              ("Dragon", "two approvers"), ("God", "blocked + lockdown")]]}


# ---------------------------------------------------------------- incidents
@app.get("/api/incidents")
def incidents():
    return db.rows("SELECT * FROM incidents ORDER BY detected_at DESC LIMIT 100")


@app.get("/api/incidents/{incident_id}")
def incident_detail(incident_id: int):
    inc = db.row("SELECT * FROM incidents WHERE id = ?", (incident_id,))
    if not inc:
        return JSONResponse(status_code=404, content={"error": "not found"})
    acts = db.rows("SELECT * FROM actions WHERE incident_id = ? ORDER BY id", (incident_id,))
    for a in acts:
        a["approval"] = db.row("SELECT * FROM approvals WHERE action_id = ? ORDER BY id DESC LIMIT 1", (a["id"],))
    return {
        "incident": inc,
        "evidence": db.rows("SELECT * FROM evidence WHERE incident_id = ? ORDER BY id", (incident_id,)),
        "actions": acts,
        "verifications": db.rows("SELECT * FROM verifications WHERE incident_id = ? ORDER BY id", (incident_id,)),
        "timeline": _timeline(incident_id),
    }


def _timeline(incident_id):
    items = []
    for e in db.rows("SELECT * FROM audit_log WHERE payload_json LIKE ? ORDER BY id", (f'%"incident_id": {incident_id}%',)):
        items.append({"ts": e["ts"], "event": e["event"], "actor": e["actor"],
                      "payload": json.loads(e["payload_json"])})
    return items


@app.get("/api/incidents/{incident_id}/postmortem")
def incident_postmortem(incident_id: int):
    from datetime import datetime, timezone

    def fmt(ts):
        try:
            return datetime.fromtimestamp(float(ts), timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        except Exception:
            return str(ts)

    inc = db.row("SELECT * FROM incidents WHERE id = ?", (incident_id,))
    if not inc:
        return JSONResponse(status_code=404, content={"error": "not found"})
    evidence = db.rows("SELECT * FROM evidence WHERE incident_id = ? ORDER BY id", (incident_id,))
    actions = db.rows("SELECT * FROM actions WHERE incident_id = ? ORDER BY id", (incident_id,))
    verifications = db.rows("SELECT * FROM verifications WHERE incident_id = ? ORDER BY id", (incident_id,))
    timeline = _timeline(incident_id)

    lines = [
        f"# Incident #{inc['id']}: {inc['title']}",
        "",
        f"- **Status:** {inc['status']}",
        f"- **Beast level:** {inc['beast_level']}",
        f"- **Severity:** {inc['severity']}",
        f"- **Detected:** {fmt(inc['detected_at'])}",
        f"- **Resolved:** {fmt(inc['resolved_at']) if inc.get('resolved_at') else '—'}",
        f"- **Detection rule:** {inc.get('rule') or '—'}",
        "",
        "## Root cause",
        "",
        inc.get("root_cause") or "Not diagnosed.",
        "",
        f"Diagnosis source: {inc.get('diagnosis_source') or '—'} · confidence "
        f"{round((inc.get('confidence') or 0) * 100)}%",
        "",
        "## Evidence",
        "",
    ]
    lines += [f"- `{e['ref']}` {e['content']}" for e in evidence] or ["- none"]
    lines += ["", "## Actions taken", ""]
    if actions:
        for a in actions:
            lines.append(f"- **{a['action_id']}** ({a['beast_level']}) — {a['status']}")
            if a.get("risk_reason"):
                lines.append(f"  - why: {a['risk_reason']}")
            if a.get("output"):
                lines.append(f"  - output: {a['output']}")
    else:
        lines.append("- none")
    lines += ["", "## Verification", ""]
    if verifications:
        for v in verifications:
            mark = "PASS" if v["passed"] else "FAIL"
            lines.append(f"- {mark} `{v['metric']}`: {v['before']} → {v['after']} (target {v['threshold']})")
    else:
        lines.append("- not run")
    lines += ["", "## Timeline", ""]
    lines += [f"- `{fmt(t['ts'])}` **{t['event']}** by {t['actor']}" for t in timeline] or ["- none"]
    lines += ["", "---", "", "Generated by PROJECT SENTINEL (tamper-evident audit chain)."]

    body = "\n".join(lines)
    return JSONResponse(
        content={"incident_id": incident_id, "markdown": body},
        headers={"Content-Disposition": f'inline; filename="incident-{incident_id}-postmortem.md"'},
    )


# ---------------------------------------------------------------- approvals
@app.get("/api/approvals")
def approvals():
    rows = db.rows("SELECT * FROM approvals WHERE decision = 'pending' ORDER BY requested_at")
    for r in rows:
        r["action"] = db.row("SELECT * FROM actions WHERE id = ?", (r["action_id"],))
        if r["action"]:
            r["incident"] = db.row("SELECT * FROM incidents WHERE id = ?", (r["action"]["incident_id"],))
    return rows


@app.post("/api/approvals/{approval_id}/decide")
async def decide(approval_id: int, request: Request):
    body = await request.json()
    result = await asyncio.to_thread(
        engine.decide_approval, approval_id, body.get("decision", "deny"),
        body.get("by", "operator"), body.get("note", ""))
    return result


# ---------------------------------------------------------------- audit
@app.get("/api/audit")
def audit_entries(limit: int = 200):
    return audit.entries(limit)


@app.get("/api/audit/verify")
def audit_verify():
    return audit.verify()


# ---------------------------------------------------------------- change guard
@app.post("/api/change-guard")
async def change_guard_check(request: Request):
    body = await request.json()
    target = body.get("target", "demo_app/config.json")
    text = body.get("text", "")
    verdict = change_guard.analyze(target, text)
    db.execute("INSERT INTO changes (target, diff, verdict, beast_level, warnings, created_at) VALUES (?,?,?,?,?,?)",
               (target, text, verdict["verdict"], verdict["level"], db.jdump(verdict["warnings"]), db.now()))
    audit.record("operator", "change_guard.checked", {"target": target, "level": verdict["level"],
                                                     "verdict": verdict["verdict"]})
    if verdict["level"] != "Wolf":
        notifier.add(verdict["level"], f"Change Guard: {verdict['verdict']} ({verdict['level']})",
                     f"{target}: " + "; ".join(w["message"] for w in verdict["warnings"]))
    return verdict


@app.post("/api/change-guard/apply")
async def change_guard_apply(request: Request):
    body = await request.json()
    cfg = body.get("config", {})
    try:
        with httpx.Client(timeout=5) as c:
            r = c.post(f"{config.DEMO_URL}/fault/config", json=cfg)
            return {"ok": r.status_code < 400, "applied": cfg, "response": r.json()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ---------------------------------------------------------------- notifications
@app.get("/api/notifications")
def notifications():
    return {"items": notifier.list_all(), "pending": notifier.pending_patches()}


# ---------------------------------------------------------------- playbooks
@app.get("/api/playbooks")
def playbook_search(q: str = ""):
    if q.strip():
        return playbooks.match(q, limit=20)
    return playbooks.all_playbooks()


# ---------------------------------------------------------------- lockdown
@app.get("/api/lockdown/status")
def lockdown_status():
    return lockdown.status()


@app.post("/api/lockdown/unlock")
async def lockdown_unlock(request: Request):
    body = await request.json()
    return lockdown.unlock(body.get("code", ""), body.get("by", "operator"))


@app.post("/api/lockdown/engage")
async def lockdown_engage(request: Request):
    body = await request.json()
    return lockdown.engage(body.get("reason", "simulated God-level threat"), body.get("by", "operator"))


# ---------------------------------------------------------------- demo controls
@app.post("/api/demo/fault/{kind}")
async def demo_fault(kind: str, request: Request):
    qs = dict(request.query_params)
    paths = {"cpu": "/fault/cpu", "memory": "/fault/memory", "crash": "/fault/crash",
             "errors": "/fault/errors"}
    if kind not in paths:
        return JSONResponse(status_code=400, content={"error": "unknown fault"})
    try:
        with httpx.Client(timeout=5) as c:
            r = c.get(f"{config.DEMO_URL}{paths[kind]}", params=qs)
            return r.json()
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.post("/api/demo/reset")
def demo_reset():
    try:
        with httpx.Client(timeout=5) as c:
            return c.get(f"{config.DEMO_URL}/reset").json()
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ---------------------------------------------------------------- eval
@app.get("/api/eval")
def eval_results():
    row = db.row("SELECT value FROM settings WHERE key = 'eval_results'")
    return json.loads(row["value"]) if row else {"rows": [], "totals": {}}


@app.post("/api/eval/run")
async def eval_run():
    result = await asyncio.to_thread(evals.run_all)
    db.execute("INSERT INTO settings (key, value) VALUES ('eval_results', ?) "
               "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (json.dumps(result),))
    audit.record("operator", "eval.run", result.get("totals", {}))
    return result


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=config.HOST, port=config.PORT, reload=False)
