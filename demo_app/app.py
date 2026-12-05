"""Demo App - an instrumented service we can break on purpose.

Runs on port 9000. Sentinel monitors it, detects faults, and repairs it.
All faults are real: a busy thread really burns CPU, memory is really held,
the config really breaks the service.
"""
import json
import os
import threading
import time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

BASE = Path(__file__).parent
CONFIG_FILE = BASE / "config.json"
DEFAULT_CONFIG = {
    "workers": 2,
    "port": 9000,
    "cache_limit_mb": 128,
    "db_url": "sqlite:///demo.db",
    "debug": False,
}

app = FastAPI(title="Sentinel Demo App")

# ---------------------------------------------------------------- state
STATE_LOCK = threading.Lock()
STATE = {
    "cpu_until": 0.0,
    "mem_hold_mb": 0,
    "errors_until": 0.0,
    "crashed": False,
    "quarantined": False,
    "config": dict(DEFAULT_CONFIG),
    "requests": 0,
    "errors": 0,
}
MEM_HOLD = []  # kept alive on purpose

# CPU accounting: sample process CPU time in a background thread.
CPU = {"pct": 0.0, "last_proc": time.process_time(), "last_wall": time.time()}


def _cpu_quota():
    """Cores available to this container (cgroup quota). None = no limit."""
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        if quota != "max":
            return int(quota) / int(period)
    except Exception:
        pass
    try:
        q = int(Path("/sys/fs/cgroup/cpu/cpu.cfs_quota_us").read_text())
        p = int(Path("/sys/fs/cgroup/cpu/cpu.cfs_period_us").read_text())
        if q > 0 and p > 0:
            return q / p
    except Exception:
        pass
    return None


CPU_QUOTA = _cpu_quota()


def _cpu_sampler():
    while True:
        time.sleep(1.0)
        with STATE_LOCK:
            now_proc, now_wall = time.process_time(), time.time()
            dp = now_proc - CPU["last_proc"]
            dw = now_wall - CPU["last_wall"] or 1.0
            pct = dp / dw * 100.0
            if CPU_QUOTA:
                # e.g. Render free = 0.1 core: 10% of the machine is 100% of our slice
                pct /= CPU_QUOTA
            CPU["pct"] = max(0.0, min(100.0, pct))
            CPU["last_proc"], CPU["last_wall"] = now_proc, now_wall


threading.Thread(target=_cpu_sampler, daemon=True).start()


def _busy_loop():
    """Really burns CPU while the fault is active (this thread holds the GIL on purpose)."""
    while True:
        with STATE_LOCK:
            until = STATE["cpu_until"]
        if time.time() >= until:
            return
        x = 0
        for i in range(200000):
            x += i * i


def _load_config():
    if CONFIG_FILE.exists():
        try:
            return {**DEFAULT_CONFIG, **json.loads(CONFIG_FILE.read_text())}
        except Exception:
            return dict(DEFAULT_CONFIG)
    return dict(DEFAULT_CONFIG)


def _save_config(cfg):
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2))


def _service_up():
    cfg = STATE["config"]
    return (
        not STATE["crashed"]
        and not STATE["quarantined"]
        and int(cfg.get("workers", 0)) > 0
        and int(cfg.get("port", 9000)) == 9000
    )


def _rss_mb():
    try:
        for line in Path("/proc/self/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return round(int(line.split()[1]) / 1024, 1)
    except Exception:
        pass
    return 0.0


@app.on_event("startup")
def _startup():
    STATE["config"] = _load_config()


# ---------------------------------------------------------------- endpoints
@app.get("/health")
def health():
    up = _service_up()
    return JSONResponse(
        status_code=200 if up else 503,
        content={"up": up, "quarantined": STATE["quarantined"], "crashed": STATE["crashed"]},
    )


@app.get("/metrics")
def metrics():
    t0 = time.perf_counter()
    # a small real workload, so CPU contention genuinely raises this number
    s = 0
    for i in range(150000):
        s += i
    latency_ms = round((time.perf_counter() - t0) * 1000, 2)

    with STATE_LOCK:
        req, err = STATE["requests"], STATE["errors"]
        error_rate = round(err / max(req, 1) * 100, 1)
        mem = _rss_mb()
        import shutil

        disk = shutil.disk_usage("/")
        return {
            "cpu_pct": round(CPU["pct"], 1),
            "mem_mb": mem,
            "latency_ms": latency_ms,
            "error_rate": error_rate,
            "requests": req,
            "errors": err,
            "service_up": _service_up(),
            "quarantined": STATE["quarantined"],
            "crashed": STATE["crashed"],
            "config": STATE["config"],
            "disk_pct": round(disk.used / disk.total * 100, 1),
            "threads": threading.active_count(),
        }


@app.get("/work")
def work():
    with STATE_LOCK:
        STATE["requests"] += 1
        broken = not _service_up()
        if broken or time.time() < STATE["errors_until"]:
            STATE["errors"] += 1
    if broken:
        return JSONResponse(status_code=503, content={"error": "service unavailable"})
    if time.time() < STATE["errors_until"]:
        return JSONResponse(status_code=500, content={"error": "internal server error"})
    return {"ok": True, "served_by": "demo-app"}


@app.get("/fault/cpu")
def fault_cpu(seconds: int = 60):
    with STATE_LOCK:
        STATE["cpu_until"] = time.time() + seconds
    threading.Thread(target=_busy_loop, daemon=True).start()
    return {"fault": "cpu", "seconds": seconds}


@app.get("/fault/memory")
def fault_memory(mb: int = 260):
    for _ in range(mb):
        MEM_HOLD.append(bytearray(1024 * 1024))  # distinct 1 MB blocks = real RSS growth
    with STATE_LOCK:
        STATE["mem_hold_mb"] += mb
    return {"fault": "memory", "held_mb": STATE["mem_hold_mb"]}


@app.get("/fault/crash")
def fault_crash():
    with STATE_LOCK:
        STATE["crashed"] = True
    return {"fault": "crash", "note": "service marked down until restart"}


@app.get("/fault/errors")
def fault_errors(seconds: int = 30):
    with STATE_LOCK:
        STATE["errors_until"] = time.time() + seconds
    return {"fault": "errors", "seconds": seconds}


@app.post("/fault/config")
async def fault_config(request: Request):
    cfg = await request.json()
    merged = {**STATE["config"], **cfg}
    with STATE_LOCK:
        STATE["config"] = merged
    _save_config(merged)
    return {"config": merged, "service_up": _service_up()}


@app.get("/cache/clear")
def cache_clear():
    global MEM_HOLD
    with STATE_LOCK:
        MEM_HOLD = []
        STATE["mem_hold_mb"] = 0
    return {"cache_cleared": True}


@app.get("/quarantine")
def quarantine(on: int = 1):
    with STATE_LOCK:
        STATE["quarantined"] = bool(on)
    return {"quarantined": STATE["quarantined"]}


@app.get("/reset")
def reset():
    global MEM_HOLD
    with STATE_LOCK:
        STATE.update(
            cpu_until=0.0,
            mem_hold_mb=0,
            errors_until=0.0,
            crashed=False,
            quarantined=False,
            config=dict(DEFAULT_CONFIG),
            requests=0,
            errors=0,
        )
        MEM_HOLD = []
    _save_config(dict(DEFAULT_CONFIG))
    return {"reset": True, "service_up": _service_up()}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("DEMO_PORT", 9000)))
