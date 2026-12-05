"""Executes allowlisted actions against the demo app."""
import httpx

from . import config


def _get(path):
    with httpx.Client(timeout=5) as c:
        r = c.get(f"{config.DEMO_URL}{path}")
        return {"ok": r.status_code < 400, "output": r.text[:1000]}


def _post(path, body):
    with httpx.Client(timeout=5) as c:
        r = c.post(f"{config.DEMO_URL}{path}", json=body)
        return {"ok": r.status_code < 400, "output": r.text[:1000]}


def run_action(action_id, params=None):
    """Returns {ok, output, undo} where undo is an action to run on rollback."""
    params = params or {}
    if action_id == "restart_service":
        res = _get("/reset")
        return {**res, "undo": None, "note": "service restarted (demo state reset)"}
    if action_id == "clear_cache":
        res = _get("/cache/clear")
        return {**res, "undo": None, "note": "cache cleared"}
    if action_id == "revert_config":
        old = params.get("previous_config") or {}
        res = _post("/fault/config", {"workers": 2, "port": 9000})
        undo = {"action_id": "change_setting", "params": {"config": old}} if old else None
        return {**res, "undo": undo, "note": "config reverted to known-good values"}
    if action_id == "block_port":
        res = _get("/quarantine?on=1")
        return {**res, "undo": {"action_id": "unblock_port", "params": {}},
                "note": "traffic blocked (quarantine)"}
    if action_id == "unblock_port":
        res = _get("/quarantine?on=0")
        return {**res, "undo": None, "note": "traffic restored"}
    if action_id == "change_setting":
        res = _post("/fault/config", params.get("config") or {})
        return {**res, "undo": None, "note": "setting applied"}
    # read-only / no-op actions in the demo
    return {"ok": True, "output": f"{action_id}: no-op in demo", "undo": None, "note": ""}
