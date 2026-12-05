"""Explainable anomaly detection: thresholds + z-score over a rolling window."""
from collections import deque

HISTORY = deque(maxlen=60)
CONSEC = {"cpu": 0, "error": 0, "latency": 0, "down": 0}


def _mean_std(values):
    n = len(values)
    if n < 2:
        return (values[0] if values else 0), 0
    m = sum(values) / n
    var = sum((v - m) ** 2 for v in values) / n
    return m, var ** 0.5


def push(snapshot):
    HISTORY.append(snapshot)


def evaluate(snapshot):
    """Returns a detection dict or None."""
    if snapshot is None:
        CONSEC["down"] += 1
        if CONSEC["down"] >= 2:
            return {"rule": "service_down", "title": "Demo service is unreachable",
                    "severity": "Critical", "metric": "service_up", "value": 0, "baseline": 1}
        return None
    CONSEC["down"] = 0

    cpu = snapshot.get("cpu_pct", 0)
    err = snapshot.get("error_rate", 0)
    lat = snapshot.get("latency_ms", 0)
    mem = snapshot.get("mem_mb", 0)
    up = snapshot.get("service_up", True)

    CONSEC["cpu"] = CONSEC["cpu"] + 1 if cpu > 80 else 0
    CONSEC["error"] = CONSEC["error"] + 1 if err > 5 else 0
    CONSEC["latency"] = CONSEC["latency"] + 1 if lat > 800 else 0

    if not up:
        return {"rule": "service_down", "title": "Demo service is down",
                "severity": "Critical", "metric": "service_up", "value": 0, "baseline": 1}
    if CONSEC["cpu"] >= 3:
        return {"rule": "cpu_high", "title": "CPU usage sustained above 80%",
                "severity": "High", "metric": "cpu_pct", "value": cpu, "baseline": 12}
    if len(HISTORY) >= 10:
        mems = [h.get("mem_mb", 0) for h in HISTORY if h]
        if len(mems) >= 10 and mem - mems[-10] > 200:
            return {"rule": "memory_leak", "title": "Memory is growing continuously",
                    "severity": "High", "metric": "mem_mb", "value": mem,
                    "baseline": mems[-10]}
    if CONSEC["error"] >= 3:
        return {"rule": "error_rate", "title": "Error rate above 5%",
                "severity": "High", "metric": "error_rate", "value": err, "baseline": 0}
    if CONSEC["latency"] >= 5:
        return {"rule": "high_latency", "title": "Response latency is very high",
                "severity": "Medium", "metric": "latency_ms", "value": lat, "baseline": 5}

    if len(HISTORY) >= 20:
        cpus = [h.get("cpu_pct", 0) for h in HISTORY if h]
        m, s = _mean_std(cpus)
        if s > 0 and cpu > m + 2.5 * s and cpu > 30:
            return {"rule": "cpu_spike", "title": "Unusual CPU spike (z-score)",
                    "severity": "Medium", "metric": "cpu_pct", "value": cpu,
                    "baseline": round(m, 1)}
    return None
