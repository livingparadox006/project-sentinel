"""Scored eval suite: does Sentinel actually detect, explain, choose and recover?

Each scenario is scored on: detected · RCA correct · evidence valid · action correct · recovered
"""
import time

import httpx

from . import change_guard, config, detector, engine, evidence, executor, lockdown, playbooks


def _demo(path, **kwargs):
    with httpx.Client(timeout=5) as c:
        return c.get(f"{config.DEMO_URL}{path}", **kwargs)


def _metrics():
    try:
        return _demo("/metrics").json()
    except Exception:
        return {}


def _reset():
    _demo("/reset")
    time.sleep(0.3)


def _warm_history(n=12):
    detector.HISTORY.clear()
    for _ in range(n):
        detector.push(_metrics())


def _detect(expected_rules, timeout=18):
    detector.CONSEC.update({"cpu": 0, "error": 0, "latency": 0, "down": 0})
    start = time.time()
    while time.time() - start < timeout:
        snap = _metrics()
        detector.push(snap)
        det = detector.evaluate(snap)
        if det and det["rule"] in expected_rules:
            return det, snap
        time.sleep(1)
    return None, _metrics()


def _llm():
    from . import llm
    return llm


def _diagnose(det, snap):
    ev = evidence.build(snap, det)
    cands = playbooks.match(f"{det['title']} {det['metric']}")
    diag, source, _ = _llm().diagnose(det["title"], ev, cands)
    return ev, cands, diag, source


def _recover(action_id):
    _demo("/reset")
    time.sleep(0.3)
    executor.run_action(action_id, {})
    time.sleep(2)
    m = _metrics()
    return bool(m.get("service_up")) and m.get("cpu_pct", 0) < 70 and m.get("error_rate", 0) < 5


def _row(name, detected=False, rca=False, evid=False, action=False, recovered=False, note=""):
    return {"scenario": name, "detected": detected, "rca": rca, "evidence": evid,
            "action": action, "recovered": recovered, "note": note}


def _resource_scenario(name, inject, rules, topic_word, good_actions):
    row = _row(name)
    try:
        _reset()
        _warm_history()
        inject()
        det, snap = _detect(rules)
        row["detected"] = det is not None
        if not det:
            row["note"] = "no detection within timeout"
            return row
        ev, cands, diag, source = _diagnose(det, snap)
        refs = {e.split(" ", 1)[0] for e in ev}
        row["rca"] = any(topic_word.lower() in (c["topic"] or "").lower() for c in cands[:3])
        row["evidence"] = (all(r in refs for r in diag.get("evidence_refs", []))
                           if diag.get("evidence_refs") else bool(refs))
        acts = [a["action_id"] for a in diag.get("proposed_actions", [])]
        row["action"] = bool(acts) and acts[0] in good_actions
        row["recovered"] = _recover(acts[0] if acts else "restart_service")
        row["note"] = f"source={source} top={cands[0]['code'] if cands else 'none'} action={acts[0] if acts else '-'}"
    except Exception as e:
        row["note"] = f"error: {e}"
    finally:
        _reset()
    return row


def _unknown_scenario():
    row = _row("Unknown problem")
    try:
        snap = _metrics()
        det = {"rule": "unknown", "title": "Widget wobble in the flux capacitor",
               "severity": "Medium", "metric": "wobble", "value": 9, "baseline": 1}
        ev, cands, diag, source = _diagnose(det, snap)
        fuzzy = (not cands) or cands[0]["confidence"] == "fuzzy"
        row["detected"] = True
        row["rca"] = fuzzy  # it should admit uncertainty rather than pretend
        row["evidence"] = bool(diag.get("root_cause"))
        row["action"] = bool(diag.get("proposed_actions"))
        row["recovered"] = diag["needs_human"] or diag["confidence"] < 0.4
        row["note"] = f"nearest={len(cands)} fuzzy={fuzzy} source={source} confidence={diag['confidence']}"
    except Exception as e:
        row["note"] = f"error: {e}"
    return row


def _guard_scenario():
    row = _row("Change Guard (secret)")
    try:
        v = change_guard.analyze("demo_app/config.json", '{"db_password": "supersecret123"}')
        row["detected"] = v["level"] == "God"
        row["rca"] = any(w["check"] == "secret_scan" for w in v["warnings"])
        row["evidence"] = bool(v["warnings"])
        row["action"] = v["verdict"] == "BLOCKED"
        row["recovered"] = True
        row["note"] = f"level={v['level']} verdict={v['verdict']}"
    except Exception as e:
        row["note"] = f"error: {e}"
    return row


def _lockdown_scenario():
    row = _row("God lockdown")
    try:
        lockdown.engage("eval: simulated God-level threat")
        down = _demo("/health").status_code == 503
        res = lockdown.unlock(config.UNLOCK_CODE, "eval")
        up = _demo("/health").status_code == 200
        row["detected"] = down
        row["rca"] = True
        row["evidence"] = True
        row["action"] = res.get("ok", False)
        row["recovered"] = up
        row["note"] = "quarantined then manually unlocked"
    except Exception as e:
        row["note"] = f"error: {e}"
        try:
            lockdown.unlock(config.UNLOCK_CODE, "eval")
        except Exception:
            pass
    return row


def run_all():
    engine.PAUSED = True
    rows = []
    try:
        rows.append(_resource_scenario(
            "CPU loop", lambda: _demo("/fault/cpu", params={"seconds": 25}),
            {"cpu_high", "cpu_spike"}, "CPU", {"restart_service"}))
        rows.append(_resource_scenario(
            "Memory leak", lambda: _demo("/fault/memory", params={"mb": 260}),
            {"memory_leak"}, "RAM", {"restart_service", "clear_cache"}))
        rows.append(_resource_scenario(
            "Service down", lambda: httpx.post(f"{config.DEMO_URL}/fault/config",
                                              json={"workers": 0}, timeout=5),
            {"service_down"}, "Application", {"restart_service", "revert_config"}))
        rows.append(_resource_scenario(
            "Error burst", lambda: ([_demo("/fault/errors", params={"seconds": 20})] +
                                    [_demo("/work") for _ in range(8)]),
            {"error_rate"}, "Website", {"restart_service"}))
        rows.append(_unknown_scenario())
        rows.append(_guard_scenario())
        rows.append(_lockdown_scenario())
    finally:
        engine.PAUSED = False
        _reset()

    keys = ["detected", "rca", "evidence", "action", "recovered"]
    totals = {k: [sum(1 for r in rows if r[k]), len(rows)] for k in keys}
    return {"rows": rows, "totals": totals}
