"""Central configuration for Sentinel."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
WEB_DIR = ROOT / "web"
DB_PATH = Path(os.environ.get("SENTINEL_DB", DATA_DIR / "sentinel.db"))
PLAYBOOKS_PATH = DATA_DIR / "playbooks.json"

DEMO_PORT = int(os.environ.get("DEMO_PORT", 9000))
# In the cloud (single free-tier service) we run the demo app in-process.
EMBED_DEMO = os.environ.get("SENTINEL_EMBED_DEMO", "0") == "1"
DEMO_URL = os.environ.get(
    "DEMO_URL", f"http://127.0.0.1:{DEMO_PORT}" if EMBED_DEMO else "http://127.0.0.1:9000")
HOST = os.environ.get("SENTINEL_HOST", "0.0.0.0")
PORT = int(os.environ.get("SENTINEL_PORT", 8000))

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
LLM_TIMEOUT = float(os.environ.get("LLM_TIMEOUT", 12))

UNLOCK_CODE = os.environ.get("SENTINEL_UNLOCK_CODE", "SENTINEL-2026")
POLL_SECONDS = float(os.environ.get("SENTINEL_POLL", 5))
VERIFY_WAIT = float(os.environ.get("SENTINEL_VERIFY_WAIT", 6))
APPROVAL_TIMEOUT_MIN = int(os.environ.get("SENTINEL_APPROVAL_TIMEOUT", 10))
LOCKDOWN_ON_GOD = os.environ.get("SENTINEL_LOCKDOWN_ON_GOD", "1") == "1"
QUARANTINE_MODE = os.environ.get("SENTINEL_QUARANTINE_MODE", "isolate")
