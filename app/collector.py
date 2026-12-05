"""Collects metrics from the demo app (agentless HTTP; SSH targets are a later step)."""
import httpx

from . import config


def fetch_metrics():
    try:
        with httpx.Client(timeout=3) as c:
            r = c.get(f"{config.DEMO_URL}/metrics")
            r.raise_for_status()
            return r.json()
    except Exception:
        return None


def fetch_health():
    try:
        with httpx.Client(timeout=3) as c:
            return c.get(f"{config.DEMO_URL}/health").status_code
    except Exception:
        return None
