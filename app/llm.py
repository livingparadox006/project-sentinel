"""LLM diagnosis with strict validation and a deterministic fallback.

Never lets the demo die: if no key, no network, bad JSON or a timeout,
a playbook template produces the diagnosis instead.
"""
import json
import re

import httpx

from . import config, risk

SYSTEM = """You are Sentinel, an AI SRE. Diagnose one incident from the evidence.
Rules:
- Cite evidence IDs for every claim (e.g. E2).
- "inconclusive" is an acceptable root cause.
- Only propose action_ids from this list: {actions}
- Never invent evidence.
Answer with JSON only, exactly this shape:
{{"summary": str, "root_cause": str, "confidence": number 0..1,
 "evidence_refs": [str], "proposed_actions": [{{"action_id": str, "params": {{}}, "why": str}}],
 "needs_human": bool}}"""


def _prompt(title, evidence, candidates):
    lines = [f"INCIDENT: {title}", "", "EVIDENCE:"]
    lines += [f"- {e}" for e in evidence]
    if candidates:
        lines += ["", "NEAREST PLAYBOOKS (may not match exactly):"]
        for c in candidates:
            lines.append(f"- {c['code']} [{c['topic']}] {c['name']}: {c['cause']} -> {c['solution']}")
    return "\n".join(lines)


def _validate(raw, evidence_refs):
    data = json.loads(raw)
    out = {
        "summary": str(data.get("summary", ""))[:500],
        "root_cause": str(data.get("root_cause", ""))[:500],
        "confidence": max(0.0, min(1.0, float(data.get("confidence", 0.5)))),
        "evidence_refs": [r for r in data.get("evidence_refs", []) if r in evidence_refs],
        "proposed_actions": [],
        "needs_human": bool(data.get("needs_human", False)),
    }
    for a in data.get("proposed_actions", [])[:3]:
        aid = a.get("action_id")
        if aid in risk.CATALOG:
            out["proposed_actions"].append(
                {"action_id": aid, "params": a.get("params") or {}, "why": str(a.get("why", ""))[:300]}
            )
    if not out["proposed_actions"]:
        out["proposed_actions"] = [{"action_id": "restart_service", "params": {}, "why": "safe default"}]
    return out


def _gemini(prompt):
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           "gemini-2.0-flash:generateContent")
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
    }
    with httpx.Client(timeout=config.LLM_TIMEOUT) as c:
        r = c.post(url, params={"key": config.GEMINI_API_KEY}, json=body)
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def _groq(prompt):
    url = "https://api.groq.com/openai/v1/chat/completions"
    body = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }
    headers = {"Authorization": f"Bearer {config.GROQ_API_KEY}"}
    with httpx.Client(timeout=config.LLM_TIMEOUT) as c:
        r = c.post(url, headers=headers, json=body)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


def _fallback(title, candidates):
    top = candidates[0] if candidates else None
    if top:
        return {
            "summary": f"Detected: {title}. Closest known problem: {top['name']}.",
            "root_cause": top["cause"] or "Likely resource or configuration problem.",
            "confidence": round(min(0.6, top.get("score", 0) or 0.4), 2),
            "evidence_refs": [],
            "proposed_actions": [
                {"action_id": top.get("action") or "restart_service", "params": {},
                 "why": top.get("solution") or "Apply the known playbook fix."}
            ],
            "needs_human": True,
        }
    return {
        "summary": f"Detected: {title}.",
        "root_cause": "inconclusive",
        "confidence": 0.2,
        "evidence_refs": [],
        "proposed_actions": [{"action_id": "read_metrics", "params": {}, "why": "Gather more evidence."}],
        "needs_human": True,
    }


def diagnose(title, evidence, candidates):
    """Returns (diagnosis, source). source ∈ AI | AI (fallback model) | Template."""
    refs = {e.split(" ", 1)[0] for e in evidence}
    prompt = SYSTEM.format(actions=", ".join(risk.CATALOG)) + "\n\n" + _prompt(title, evidence, candidates)
    attempts = []
    if config.GEMINI_API_KEY:
        attempts.append(("Gemini", _gemini))
    if config.GROQ_API_KEY:
        attempts.append(("Groq", _groq))
    for i, (name, fn) in enumerate(attempts):
        try:
            raw = fn(prompt)
            # tolerate markdown fences
            raw = re.sub(r"^```(json)?|```$", "", raw.strip(), flags=re.M).strip()
            out = _validate(raw, refs)
            source = "AI" if i == 0 else "AI (fallback model)"
            return out, source, name
        except Exception:
            continue
    return _fallback(title, candidates), "Template", "template"
