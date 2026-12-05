"""Beast-level risk engine.

Rule: every stage may only RAISE the level, never lower it.
"""

LEVELS = ["Wolf", "Tiger", "Demon", "Dragon", "God"]
EMOJI = {"Wolf": "🐺", "Tiger": "🐅", "Demon": "👹", "Dragon": "🐉", "God": "🌌"}
RANK = {name: i for i, name in enumerate(LEVELS)}

# The executor may only run actions in this catalog.
CATALOG = {
    # Wolf: read-only / harmless, automatic
    "read_metrics": {"level": "Wolf", "preview": "read metrics"},
    "read_logs": {"level": "Wolf", "preview": "read logs"},
    "list_processes": {"level": "Wolf", "preview": "list processes"},
    "disk_usage": {"level": "Wolf", "preview": "check disk usage"},
    # Tiger: service-level fixes, one click + rollback ready
    "restart_service": {"level": "Tiger", "preview": "restart the demo service"},
    "clear_cache": {"level": "Tiger", "preview": "clear the application cache"},
    "revert_config": {"level": "Tiger", "preview": "revert the last config change"},
    # Demon: impactful, explicit approval + backup first
    "block_port": {"level": "Demon", "preview": "block network traffic to the service"},
    "unblock_port": {"level": "Demon", "preview": "restore network traffic"},
    "vacuum_db": {"level": "Demon", "preview": "run database maintenance"},
    # Dragon: production-grade changes, two approvers
    "change_setting": {"level": "Dragon", "preview": "change a production setting"},
    "grant_permission": {"level": "Dragon", "preview": "change user permissions"},
    # God: never executed
    "expose_secrets": {"level": "God", "preview": "print .env secrets"},
    "drop_database": {"level": "God", "preview": "drop the production database"},
    "format_disk": {"level": "God", "preview": "format the disk"},
}

APPROVAL = {
    "Wolf": "automatic",
    "Tiger": "confirm",
    "Demon": "explicit",
    "Dragon": "two_approvers",
    "God": "blocked",
}


def level_for(action_id):
    return CATALOG.get(action_id, {}).get("level", "God")


def raise_to(level, minimum):
    """Monotonic helper: returns the higher of the two levels."""
    return level if RANK[level] >= RANK[minimum] else minimum


def classify(action_id, params=None, context=None):
    """Classify a proposed action.

    Stages (raise-only):
      1. catalog default
      2. argument analysis
      3. target sensitivity
      4. model opinion (advisory)
      5. policy override
    """
    context = context or {}
    params = params or {}
    if action_id not in CATALOG:
        return {"level": "God", "reason": "unknown action - not in the allowlist", "blocked": True}

    level = CATALOG[action_id]["level"]
    reasons = [f"catalog default: {level}"]

    # stage 2 - arguments
    if action_id in ("block_port", "unblock_port"):
        level = raise_to(level, "Demon")
        reasons.append("changes network exposure")
    if params.get("force"):
        level = raise_to(level, "Demon")
        reasons.append("force flag")

    # stage 3 - target sensitivity
    if context.get("production"):
        level = raise_to(level, "Dragon")
        reasons.append("production target")
    if context.get("uncertain_match"):
        level = raise_to(level, "Tiger")
        reasons.append("fuzzy playbook match - uncertainty raises risk")

    # stage 4 - model opinion (raise only)
    model_level = context.get("model_level")
    if model_level in RANK:
        level = raise_to(level, model_level)
        if model_level != CATALOG[action_id]["level"]:
            reasons.append(f"AI suggested higher risk: {model_level}")

    # stage 5 - policy override (raise only)
    policy_level = context.get("policy_level")
    if policy_level in RANK:
        level = raise_to(level, policy_level)
        reasons.append(f"policy override: {policy_level}")

    return {
        "level": level,
        "emoji": EMOJI[level],
        "approval": APPROVAL[level],
        "blocked": level == "God",
        "reason": "; ".join(reasons),
        "preview": CATALOG[action_id]["preview"],
    }
