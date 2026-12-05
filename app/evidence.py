"""Builds the evidence pack E1..En cited by the AI diagnosis."""
from . import db


def build(snapshot, detection, recent_change=None):
    ev = []
    if snapshot is None:
        ev.append("E1 metrics: unreachable (no response)")
    else:
        ev.append(f"E1 {detection['metric']} = {detection['value']} (baseline {detection['baseline']})")
        ev.append(f"E2 cpu_pct = {snapshot.get('cpu_pct')} mem_mb = {snapshot.get('mem_mb')}")
        ev.append(f"E3 latency_ms = {snapshot.get('latency_ms')} error_rate = {snapshot.get('error_rate')}%")
        ev.append(f"E4 service_up = {snapshot.get('service_up')} crashed = {snapshot.get('crashed')}")
        ev.append(f"E5 config = {db.jdump(snapshot.get('config', {}))}")
        ev.append(f"E6 disk_pct = {snapshot.get('disk_pct')} threads = {snapshot.get('threads')}")
    ev.append(f"E7 recent_change = {recent_change or 'none'}")
    return ev
