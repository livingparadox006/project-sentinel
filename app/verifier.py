"""Prove-it loop: measure before, execute, measure after, pass or roll back."""
import time

from . import collector, config, db, executor


def _snap():
    return collector.fetch_metrics() or {}


def evaluate(before, after, action_id):
    checks = []
    if after:
        checks.append(("service_up", before.get("service_up"), after.get("service_up"),
                        True, after.get("service_up") is True))
        checks.append(("cpu_pct", before.get("cpu_pct"), after.get("cpu_pct"),
                        "< 70", after.get("cpu_pct", 0) < 70))
        checks.append(("error_rate", before.get("error_rate"), after.get("error_rate"),
                        "< 5", after.get("error_rate", 0) < 5))
        if action_id == "clear_cache":
            checks.append(("mem_mb", before.get("mem_mb"), after.get("mem_mb"),
                           "lower", after.get("mem_mb", 0) < before.get("mem_mb", 0)))
    passed = bool(checks) and all(c[4] for c in checks)
    return passed, checks


def execute_and_verify(incident_id, action_row):
    """Run one action, verify, auto-rollback on failure. Returns a result dict."""
    before = _snap()
    result = executor.run_action(action_row["action_id"], {})
    time.sleep(config.VERIFY_WAIT)
    after = _snap()
    passed, checks = evaluate(before, after, action_row["action_id"])

    for metric, b, a, threshold, ok in checks:
        db.execute(
            """INSERT INTO verifications
               (incident_id, action_id, metric, before, after, threshold, passed, note, created_at)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (incident_id, action_row["id"], metric, str(b), str(a), threshold, int(ok), "", db.now()),
        )

    rolled_back = False
    if not passed and result.get("undo"):
        executor.run_action(result["undo"]["action_id"], result["undo"].get("params") or {})
        rolled_back = True

    return {
        "passed": passed,
        "checks": [{"metric": c[0], "before": c[1], "after": c[2], "threshold": c[3], "ok": c[4]}
                   for c in checks],
        "output": result.get("output", "")[:500],
        "rolled_back": rolled_back,
    }
