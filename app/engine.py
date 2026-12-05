"""The Sentinel pipeline: detect → diagnose → propose → approve → execute → verify."""
import json
import time

from . import (audit, config, db, detector, evidence, lockdown, notifier,
               playbooks, risk, verifier)

SEVERITY_LEVEL = {"Critical": "Dragon", "High": "Demon", "Medium": "Tiger", "Low": "Wolf"}
FAMILY = {"cpu_high": "cpu", "cpu_spike": "cpu", "memory_leak": "mem",
          "service_down": "down", "error_rate": "errors", "high_latency": "latency"}
PAUSED = False


# ------------------------------------------------------------------ intake
def process_metrics(snapshot):
    """One pass of the loop. Returns an incident id if a new incident opened."""
    if PAUSED:
        return None
    if lockdown.active():
        return None
    detector.push(snapshot)
    det = detector.evaluate(snapshot)
    if not det:
        return None
    existing = db.row(
        "SELECT * FROM incidents WHERE rule = ? AND status NOT IN ('recovered','denied','closed')",
        (det["rule"],),
    )
    if existing:
        return None
    family = FAMILY.get(det["rule"])
    if family:
        open_incs = db.rows("SELECT rule FROM incidents WHERE status NOT IN ('recovered','denied','closed')")
        if any(FAMILY.get(i["rule"]) == family for i in open_incs):
            return None

    level = SEVERITY_LEVEL.get(det["severity"], "Tiger")
    inc_id = db.execute(
        """INSERT INTO incidents
           (server_id, title, summary, severity, beast_level, status, rule, detected_at)
           VALUES (1, ?, ?, ?, ?, 'investigating', ?, ?)""",
        (det["title"], "", det["severity"], level, det["rule"], db.now()),
    )
    audit.record("sentinel", "incident.detected", {"incident_id": inc_id, **det})
    notifier.add(level, f"Incident #{inc_id}: {det['title']}",
                 f"{det['metric']} = {det['value']} (baseline {det['baseline']})", inc_id)

    ev = evidence.build(snapshot, det)
    for e in ev:
        db.execute(
            "INSERT INTO evidence (incident_id, ref, kind, source, content, created_at) VALUES (?,?,?,?,?,?)",
            (inc_id, e.split(" ", 1)[0], "metric", "collector", e, db.now()),
        )

    text = f"{det['title']} {det['metric']} {snapshot.get('config') if snapshot else ''}"
    candidates = playbooks.match(text)
    diagnosis, source, provider = llm_diagnose(det["title"], ev, candidates)

    db.execute(
        """UPDATE incidents SET root_cause = ?, confidence = ?, diagnosis_source = ?,
           matched_playbooks = ? WHERE id = ?""",
        (diagnosis["root_cause"], diagnosis["confidence"], source,
         json.dumps([c["code"] for c in candidates]), inc_id),
    )
    audit.record("sentinel", "incident.diagnosed",
                 {"incident_id": inc_id, "provider": provider, "confidence": diagnosis["confidence"],
                  "root_cause": diagnosis["root_cause"]})

    fuzzy = (not candidates) or candidates[0]["confidence"] == "fuzzy"
    _propose_actions(inc_id, diagnosis, fuzzy)

    open_actions = db.row(
        "SELECT COUNT(*) AS n FROM actions WHERE incident_id = ? AND status IN ('proposed','pending_approval','executing')",
        (inc_id,),
    )
    status = "awaiting_approval" if open_actions and open_actions["n"] else "recovering"
    db.execute("UPDATE incidents SET status = ? WHERE id = ?", (status, inc_id))
    return inc_id


def llm_diagnose(title, ev, candidates):
    from . import llm
    return llm.diagnose(title, ev, candidates)


# ------------------------------------------------------------------ actions
def _propose_actions(incident_id, diagnosis, fuzzy):
    for i, pa in enumerate(diagnosis["proposed_actions"][:2]):
        ctx = {"uncertain_match": fuzzy and i == 0, "production": False}
        cls = risk.classify(pa["action_id"], pa["params"], ctx)
        action_id = db.execute(
            """INSERT INTO actions
               (incident_id, action_id, params_json, command_preview, beast_level,
                risk_reason, status, created_at)
               VALUES (?,?,?,?,?,?,?,?)""",
            (incident_id, pa["action_id"], db.jdump(pa["params"]), cls["preview"],
             cls["level"], cls["reason"], "blocked" if cls["blocked"] else "proposed", db.now()),
        )
        audit.record("sentinel", "action.proposed",
                     {"action_row": action_id, "action": pa["action_id"],
                      "beast_level": cls["level"], "blocked": cls["blocked"]})

        if cls["blocked"]:
            notifier.add("God", f"BLOCKED: {pa['action_id']}",
                         "A God-level action was proposed and refused.", incident_id)
            if config.LOCKDOWN_ON_GOD:
                lockdown.engage(f"God-level action proposed: {pa['action_id']}")
            continue

        if cls["level"] == "Wolf":
            _execute_proposed(incident_id, action_id)
            continue

        ap_id = db.execute(
            "INSERT INTO approvals (action_id, requested_at, decision) VALUES (?,?, 'pending')",
            (action_id, db.now()),
        )
        db.execute("UPDATE actions SET status = 'pending_approval' WHERE id = ?", (action_id,))
        notifier.add(cls["level"], f"Approval needed: {cls['preview']}",
                     f"Action #{action_id} · {cls['reason']}", incident_id)
        audit.record("sentinel", "approval.requested",
                     {"approval_id": ap_id, "action_row": action_id, "level": cls["level"]})


def _execute_proposed(incident_id, action_row_id):
    act = db.row("SELECT * FROM actions WHERE id = ?", (action_row_id,))
    db.execute("UPDATE actions SET status = 'executing' WHERE id = ?", (action_row_id,))
    res = verifier.execute_and_verify(incident_id, act)
    db.execute("UPDATE actions SET executed_at = ?, output = ? WHERE id = ?",
               (db.now(), res["output"], action_row_id))
    _finalize(incident_id, act, res)
    return res


def _finalize(incident_id, act, res):
    inc = db.row("SELECT * FROM incidents WHERE id = ?", (incident_id,))
    if res["passed"]:
        db.execute("UPDATE actions SET status = 'verified' WHERE id = ?", (act["id"],))
        db.execute("UPDATE incidents SET status = 'recovered', closed_at = ? WHERE id = ?",
                   (db.now(), incident_id))
        audit.record("sentinel", "incident.recovered",
                     {"incident_id": incident_id, "action": act["action_id"]})
        notifier.add("Wolf", f"Incident #{incident_id} recovered",
                     f"Fix '{act['action_id']}' verified · rollback not needed", incident_id)
        return
    db.execute("UPDATE actions SET status = 'failed' WHERE id = ?", (act["id"],))
    audit.record("sentinel", "verification.failed",
                 {"incident_id": incident_id, "action": act["action_id"],
                  "rolled_back": res["rolled_back"]})
    notifier.add("Demon", f"Fix failed for incident #{incident_id}",
                 f"'{act['action_id']}' did not improve the metrics"
                 + (" · rolled back" if res["rolled_back"] else ""), incident_id)

    # propose an alternative (max 2 retries)
    tried = db.rows("SELECT action_id FROM actions WHERE incident_id = ?", (incident_id,))
    tried_ids = {t["action_id"] for t in tried}
    if len(tried) >= 3:
        db.execute("UPDATE incidents SET status = 'needs_human' WHERE id = ?", (incident_id,))
        notifier.add("Dragon", f"Incident #{incident_id} needs a human",
                     "All automatic options failed. Evidence is attached.", incident_id)
        return
    alt = "revert_config" if "restart_service" in tried_ids else "restart_service"
    cls = risk.classify(alt, {}, {"uncertain_match": False})
    alt_id = db.execute(
        """INSERT INTO actions (incident_id, action_id, params_json, command_preview,
           beast_level, risk_reason, status, created_at) VALUES (?,?,?,?,?,?,?,?)""",
        (incident_id, alt, "{}", cls["preview"], cls["level"],
         "alternative after failed fix", "pending_approval", db.now()),
    )
    db.execute("INSERT INTO approvals (action_id, requested_at, decision) VALUES (?,?, 'pending')",
               (alt_id, db.now()))
    db.execute("UPDATE incidents SET status = 'awaiting_approval' WHERE id = ?", (incident_id,))
    notifier.add(cls["level"], f"Alternative proposed for incident #{incident_id}",
                 f"{cls['preview']} · after the first fix failed", incident_id)


# ------------------------------------------------------------------ approvals
def decide_approval(approval_id, decision, by, note=""):
    ap = db.row("SELECT * FROM approvals WHERE id = ?", (approval_id,))
    if not ap or ap["decision"] != "pending":
        return {"ok": False, "error": "approval is not pending"}
    act = db.row("SELECT * FROM actions WHERE id = ?", (ap["action_id"],))
    if not act:
        return {"ok": False, "error": "action missing"}

    if decision == "approve":
        if act["beast_level"] == "Dragon":
            approvers = json.loads(ap["approvers"] or "[]")
            approvers.append(by)
            unique = sorted(set(approvers))
            if len(unique) < 2:
                db.execute("UPDATE approvals SET approvers = ? WHERE id = ?",
                           (json.dumps(unique), approval_id))
                audit.record(by, "approval.first_of_two", {"approval_id": approval_id})
                return {"ok": True, "waiting_for": "a second approver",
                        "approvers": unique}
            db.execute(
                "UPDATE approvals SET decided_at=?, decided_by=?, decision='approved', approvers=? WHERE id=?",
                (db.now(), by, json.dumps(unique), approval_id))
        else:
            db.execute(
                "UPDATE approvals SET decided_at=?, decided_by=?, decision='approved', note=? WHERE id=?",
                (db.now(), by, note, approval_id))
        audit.record(by, "approval.approved", {"approval_id": approval_id, "action": act["action_id"]})
        res = _execute_proposed(act["incident_id"], act["id"])
        return {"ok": True, "executed": True, "verification": res}

    db.execute("UPDATE approvals SET decided_at=?, decided_by=?, decision='denied', note=? WHERE id=?",
               (db.now(), by, note, approval_id))
    db.execute("UPDATE actions SET status = 'denied' WHERE id = ?", (act["id"],))
    db.execute("UPDATE incidents SET status = 'denied', closed_at = ? WHERE id = ?",
               (db.now(), act["incident_id"]))
    audit.record(by, "approval.denied", {"approval_id": approval_id, "action": act["action_id"]})
    notifier.add("Tiger", f"Action denied for incident #{act['incident_id']}",
                 f"'{act['action_id']}' was denied by {by}", act["incident_id"])
    return {"ok": True, "denied": True}


def expire_approvals():
    cutoff = time.time() - config.APPROVAL_TIMEOUT_MIN * 60
    for ap in db.rows("SELECT * FROM approvals WHERE decision='pending' AND requested_at < ?", (cutoff,)):
        decide_approval(ap["id"], "deny", "system", "auto-denied after timeout")
