"""Pre-change guard: predicts what a change could break, before it happens."""
import json
import re

from . import risk

SECRET_PATTERNS = [
    (r"AIza[0-9A-Za-z_\-]{20,}", "possible Google API key"),
    (r"gsk_[0-9A-Za-z]{20,}", "possible Groq API key"),
    (r"sk-[0-9A-Za-z]{20,}", "possible OpenAI-style secret"),
    (r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----", "private key"),
    (r"(password|passwd|secret|token)['\"]?\s*[:=]\s*['\"]?[^\s'\"]{6,}", "hard-coded credential"),
]


def analyze(target, diff_text):
    warnings = []
    level = "Wolf"

    def add(check, lvl, message):
        nonlocal level
        warnings.append({"check": check, "level": lvl, "message": message})
        level = risk.raise_to(level, lvl)

    text = diff_text or ""

    # secrets first (God)
    for pattern, label in SECRET_PATTERNS:
        if re.search(pattern, text, re.I):
            add("secret_scan", "God", f"{label} found in the change - never commit secrets")

    # try to read structured config
    parsed = None
    try:
        parsed = json.loads(text)
    except Exception:
        if text.strip().startswith("{"):
            add("syntax", "Tiger", "invalid JSON - the app may fail to start")

    if isinstance(parsed, dict):
        if "workers" in parsed and int(parsed["workers"]) <= 0:
            add("capacity", "Demon", "workers = 0 → the service will stop accepting requests")
        if "port" in parsed and int(parsed["port"]) != 9000:
            add("network", "Demon", f"port {parsed['port']} → the service will become unreachable on 9000")
        if parsed.get("debug") is True:
            add("exposure", "Tiger", "debug = true → internal details may be exposed")
        if "db_url" in parsed and "://" in str(parsed["db_url"]) and "@" in str(parsed["db_url"]):
            add("credentials", "Dragon", "database URL contains credentials")
        allowed = {"workers", "port", "cache_limit_mb", "db_url", "debug"}
        unknown = set(parsed) - allowed
        if unknown:
            add("schema", "Tiger", f"unknown keys: {', '.join(sorted(unknown))}")

    # dangerous snippets in code/diffs
    if re.search(r"chmod\s+777", text):
        add("permissions", "Demon", "chmod 777 grants full access to everyone")
    if re.search(r"rm\s+-rf\s+/", text):
        add("destructive", "God", "rm -rf / destroys the system")
    if re.search(r"DROP\s+(TABLE|DATABASE)", text, re.I):
        add("destructive", "God", "dropping a database is irreversible")
    if re.search(r"0\.0\.0\.0", text):
        add("network", "Demon", "binding to 0.0.0.0 exposes the service to the whole network")

    safer = None
    if any(w["check"] == "capacity" for w in warnings):
        safer = 'Set "workers": 2 or more so requests can be served.'
    elif any(w["check"] == "network" for w in warnings):
        safer = "Keep port 9000 or update the service registry before changing it."

    return {
        "target": target,
        "level": level,
        "emoji": risk.EMOJI[level],
        "approval": risk.APPROVAL[level],
        "verdict": "SAFE" if level == "Wolf" else ("BLOCKED" if level == "God" else "RISKY"),
        "warnings": warnings,
        "safer_alternative": safer,
    }
