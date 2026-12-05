"""Playbook knowledge base + fuzzy matching (adaptability)."""
import json
import re

from . import config, db

STOP = set("the a an and or of to in on for with is are was were be by from at as it its this that "
           "service server application system problem issue error failure failed using use".split())


def _tokens(text):
    return {t for t in re.findall(r"[a-z0-9_]+", (text or "").lower()) if len(t) > 2 and t not in STOP}


def seed():
    """Load playbooks.json into the database (idempotent)."""
    if not config.PLAYBOOKS_PATH.exists():
        return 0
    items = json.loads(config.PLAYBOOKS_PATH.read_text())
    count = 0
    for p in items:
        db.execute(
            """INSERT OR IGNORE INTO playbooks
               (code, topic, name, severity, detection, cause, solution, action, approval, verification, source)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (p["code"], p["topic"], p["name"], p.get("severity", "Medium"),
             p.get("detection", ""), p.get("cause", ""), p.get("solution", ""),
             p.get("action", "restart_service"), p.get("approval", "Required"),
             p.get("verification", ""), p.get("source", "team")),
        )
        count += 1
    return count


def all_playbooks():
    return db.rows("SELECT * FROM playbooks ORDER BY code")


def match(text, limit=3):
    """Fuzzy match: weighted token overlap across fields.

    No exact match required - nearest playbooks are always returned with a score,
    so the agent can compose an answer for problems it has never seen.
    """
    wanted = _tokens(text)
    if not wanted:
        return []
    weights = {"name": 3, "topic": 2, "detection": 3, "cause": 1, "solution": 1}
    scored = []
    for p in all_playbooks():
        total = 0
        for field, w in weights.items():
            total += w * len(wanted & _tokens(p.get(field)))
        if total:
            score = round(total / ((len(wanted) + 1) ** 0.5 * 3), 3)
            scored.append((score, total, p))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    results = []
    for score, _, p in scored[:limit]:
        results.append({**p, "score": score, "confidence": "exact" if score >= 0.35 else "fuzzy"})
    return results
