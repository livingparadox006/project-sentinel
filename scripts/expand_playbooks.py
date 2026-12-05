#!/usr/bin/env python3
"""Expand the playbook knowledge base to exactly 200 de-duplicated entries.

Existing curated entries are kept; new entries cover 38 operational
domains. Every action is restricted to the executor allowlist.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATH = ROOT / "data" / "playbooks.json"

APPROVAL = {
    "read_metrics": "Automatic", "read_logs": "Automatic",
    "list_processes": "Automatic", "disk_usage": "Automatic",
    "restart_service": "Required", "clear_cache": "Required", "revert_config": "Required",
    "block_port": "Explicit", "unblock_port": "Explicit", "vacuum_db": "Explicit",
    "change_setting": "Two approvers", "grant_permission": "Two approvers",
}

# (name, severity, detection, cause, solution, action, verification)
GROUPS = {
    ("CPU", "CPU performance"): [
        ("CPU steal time high", "High", "cpu steal > 10%", "noisy neighbour on a shared host",
         "move the workload or resize the instance", "change_setting", "steal time below 5%"),
        ("Runaway container CPU", "High", "container cpu above quota", "unbounded process inside a container",
         "restart the affected container", "restart_service", "container cpu below 70%"),
        ("CPU quota exhausted", "Medium", "cpu quota throttled", "limits too low for the workload",
         "raise the cpu limit", "change_setting", "throttling stops"),
        ("IRQ storm", "Medium", "high interrupt rate", "faulty driver or device",
         "inspect kernel logs and restart the service", "read_logs", "interrupt rate normal"),
    ],
    ("MEM", "RAM and memory"): [
        ("Swap thrashing", "High", "swap in and out rising", "memory pressure on the host",
         "restart the service and raise memory", "restart_service", "swap activity near zero"),
        ("Page cache pressure", "Medium", "cache reclaim high", "large file workload",
         "clear the page cache", "clear_cache", "cache pressure drops"),
        ("JVM heap exhaustion", "High", "heap used above 90%", "leak or undersized heap",
         "restart and adjust the heap size", "change_setting", "heap below 70%"),
        ("Memory quota exceeded", "High", "cgroup oom events", "container limit too low",
         "restart and raise the limit", "change_setting", "no oom kills"),
    ],
    ("DSK", "Disk and storage"): [
        ("Disk full", "Critical", "disk_pct > 90", "logs or data growth",
         "clean temporary files and rotate logs", "clear_cache", "disk below 80%"),
        ("Inode exhaustion", "High", "inodes used > 90%", "many small files",
         "clean temporary files", "clear_cache", "inodes below 80%"),
        ("Disk I/O saturation", "High", "iowait above 30%", "heavy writes or a failing disk",
         "inspect logs and restart the service", "read_logs", "iowait below 10%"),
        ("Disk latency spike", "Medium", "read and write latency high", "noisy neighbour or failing disk",
         "restart the affected service", "restart_service", "latency normal"),
        ("Log volume growth", "Medium", "log size rising fast", "debug logging left enabled",
         "change the log level", "change_setting", "log growth slows"),
        ("Database disk full", "Critical", "db disk usage > 90%", "table or binlog growth",
         "run database maintenance", "vacuum_db", "disk below 80%"),
    ],
    ("FSY", "File systems"): [
        ("Read-only filesystem", "High", "mount is read-only", "I/O error or full disk",
         "restart the service after checks", "restart_service", "writes succeed"),
        ("File descriptor exhaustion", "High", "open files near limit", "leaked descriptors",
         "restart the service", "restart_service", "fd usage below 70%"),
        ("Permission denied on data directory", "Medium", "EACCES in logs", "wrong ownership",
         "fix directory permissions", "change_setting", "service reads the directory"),
    ],
    ("NTW", "Network connectivity"): [
        ("Packet loss on uplink", "High", "packet loss > 1%", "congested link",
         "inspect logs and restart the service", "read_logs", "loss below 0.1%"),
        ("Network latency above threshold", "Medium", "rtt above 200ms", "routing or congestion",
         "check network metrics", "read_metrics", "rtt below 100ms"),
        ("Connection pool exhaustion", "High", "pool wait time high", "leaked connections",
         "restart the service", "restart_service", "pool wait normal"),
        ("Port already in use", "High", "bind address in use", "old process still running",
         "restart the service", "restart_service", "port binds"),
        ("Firewall blocks traffic", "Critical", "connection refused from clients", "rule change",
         "restore traffic", "unblock_port", "clients connect"),
        ("Network interface down", "Critical", "interface state down", "host or driver failure",
         "restart the service", "restart_service", "interface up"),
    ],
    ("DNX", "DNS and domain services"): [
        ("DNS resolution failure", "Critical", "dns lookup fails", "resolver or zone issue",
         "inspect logs and restore the resolver", "read_logs", "lookup succeeds"),
        ("DNS TTL misconfiguration", "Medium", "stale records served", "long TTL",
         "change the DNS setting", "change_setting", "new record visible"),
        ("DNS amplification attack", "Critical", "query volume spike", "open resolver",
         "block the traffic", "block_port", "query volume normal"),
        ("Split-horizon mismatch", "Medium", "internal and external answers differ", "zone drift",
         "change the DNS setting", "change_setting", "answers match"),
    ],
    ("TLS", "TLS and certificates"): [
        ("Certificate expired", "Critical", "cert expiry passed", "renewal failed",
         "renew the certificate", "change_setting", "cert valid"),
        ("Certificate expiring soon", "Medium", "cert expires in < 14 days", "renewal not scheduled",
         "renew the certificate", "change_setting", "expiry above 30 days"),
        ("TLS handshake failure", "High", "handshake errors", "cipher or protocol mismatch",
         "inspect the logs", "read_logs", "handshake succeeds"),
        ("Self-signed certificate in production", "Medium", "untrusted issuer", "manual certificate",
         "install a trusted certificate", "change_setting", "issuer trusted"),
    ],
    ("LB", "Load balancing"): [
        ("Load balancer health check failing", "High", "unhealthy targets", "application not ready",
         "restart the service", "restart_service", "targets healthy"),
        ("Uneven traffic distribution", "Medium", "one node gets most traffic", "sticky sessions or weights",
         "change the balancing setting", "change_setting", "traffic balanced"),
        ("Sticky session overload", "Medium", "session affinity hot spot", "long-lived sessions",
         "clear the session cache", "clear_cache", "load even"),
    ],
    ("CDN", "Content delivery"): [
        ("CDN cache hit rate drop", "Medium", "hit rate below 70%", "cache key churn",
         "change the cache setting", "change_setting", "hit rate above 85%"),
        ("Stale content served", "Medium", "old asset version", "long cache TTL",
         "clear the CDN cache", "clear_cache", "new version served"),
    ],
    ("WEB", "Website performance"): [
        ("HTTP 4xx surge", "Medium", "4xx rate above 10%", "bad links or auth failures",
         "inspect access logs", "read_logs", "4xx rate below 5%"),
        ("HTTP 429 rate limiting", "Medium", "429 responses rising", "traffic spike or low limits",
         "change the rate limit", "change_setting", "429 rate below 1%"),
        ("HTTP 401 unauthorized surge", "Medium", "401 rate above 5%", "expired tokens",
         "inspect access logs", "read_logs", "401 rate normal"),
        ("CORS errors", "Low", "browser CORS failures", "missing allowed origin",
         "change the header setting", "change_setting", "preflight passes"),
        ("Redirect loop", "High", "too many redirects", "misconfigured redirect rule",
         "revert the last config change", "revert_config", "single redirect"),
        ("Static assets 404", "Medium", "asset 404 rate rising", "bad build path",
         "redeploy the static assets", "restart_service", "assets return 200"),
    ],
    ("APX", "API management"): [
        ("API latency above SLO", "High", "p95 above 500ms", "slow dependency",
         "inspect the logs", "read_logs", "p95 below 300ms"),
        ("API error rate above SLO", "High", "5xx above 2%", "backend fault",
         "restart the service", "restart_service", "5xx below 0.5%"),
        ("API authentication failures", "Medium", "401 above 3%", "key rotation mismatch",
         "change the auth setting", "change_setting", "401 normal"),
        ("API request schema mismatch", "Medium", "400 validation errors", "client and server version drift",
         "revert the last config change", "revert_config", "validation errors drop"),
        ("API rate limit too strict", "Low", "clients throttled", "limit below demand",
         "change the rate limit", "change_setting", "throttling stops"),
    ],
    ("APP", "Application failures"): [
        ("Missing environment variable", "High", "startup fails on env", "deploy without a secret",
         "restore the previous config", "revert_config", "startup succeeds"),
        ("Dependency version mismatch", "High", "import error after deploy", "lockfile drift",
         "revert the last config change", "revert_config", "service starts"),
        ("Port conflict on startup", "High", "address already in use", "old process still bound",
         "restart the service", "restart_service", "port binds"),
        ("Thread pool exhaustion", "High", "queue wait rising", "slow tasks",
         "restart the service", "restart_service", "queue drains"),
        ("Deadlock in worker", "High", "workers stuck", "lock ordering bug",
         "restart the service", "restart_service", "workers progress"),
        ("Session store unavailable", "High", "session errors", "cache service down",
         "restart the cache service", "restart_service", "sessions work"),
        ("Unhandled exception spike", "High", "exception count rising", "bad input",
         "inspect the logs", "read_logs", "exceptions drop"),
    ],
    ("DB", "Database management"): [
        ("Database connection pool exhausted", "High", "connections at max", "leaked connections",
         "restart the service", "restart_service", "connections below 70%"),
        ("Slow query detected", "Medium", "query time above 2s", "missing index",
         "inspect the query logs", "read_logs", "query time below 500ms"),
        ("Database replication lag", "High", "lag above 30s", "write burst",
         "inspect the replication logs", "read_logs", "lag below 5s"),
        ("Deadlock detected in database", "Medium", "deadlock errors", "conflicting transactions",
         "inspect the database logs", "read_logs", "deadlocks stop"),
        ("Database storage nearly full", "Critical", "db disk > 90%", "table growth",
         "run database maintenance", "vacuum_db", "disk below 80%"),
        ("Database connection limit reached", "High", "connection count above limit", "pool misconfiguration",
         "change the connection setting", "change_setting", "connections normal"),
        ("Database backup failed", "High", "backup job failed", "storage or permission error",
         "inspect the backup logs", "read_logs", "next backup passes"),
    ],
    ("CAC", "Cache and Redis"): [
        ("Cache miss storm", "High", "miss rate above 80%", "cache flush or eviction",
         "clear the cache", "clear_cache", "miss rate below 30%"),
        ("Cache eviction thrash", "Medium", "evictions rising", "cache too small",
         "change the cache setting", "change_setting", "evictions drop"),
        ("Redis connection refused", "High", "redis unreachable", "service down",
         "restart the service", "restart_service", "redis reachable"),
        ("Stale cache after deploy", "Medium", "old values served", "no invalidation",
         "clear the cache", "clear_cache", "fresh values served"),
    ],
    ("MQ", "Queues and messaging"): [
        ("Queue backlog growing", "High", "queue depth rising", "consumer lag",
         "restart the consumer", "restart_service", "queue drains"),
        ("Dead letter queue growth", "Medium", "DLQ size rising", "poison messages",
         "inspect the consumer logs", "read_logs", "DLQ stable"),
        ("Message duplication", "Medium", "duplicate deliveries", "retry without idempotency",
         "inspect the broker logs", "read_logs", "duplicates stop"),
        ("Broker disk full", "Critical", "broker storage > 90%", "retention too long",
         "run broker maintenance", "vacuum_db", "broker disk below 80%"),
    ],
    ("DCK", "Docker containers"): [
        ("Container restart loop", "High", "restart count rising", "crash on start",
         "inspect the container logs", "read_logs", "container stable"),
        ("Container out of memory", "High", "oom kill event", "limit too low",
         "change the memory limit", "change_setting", "no oom kills"),
        ("Container image pull denied", "High", "pull access denied", "registry authentication",
         "inspect the pull logs", "read_logs", "image pulls"),
        ("Container disk pressure", "Medium", "container fs > 85%", "logs or temp data",
         "clear the container cache", "clear_cache", "disk below 70%"),
    ],
    ("K8S", "Kubernetes"): [
        ("Pod CrashLoopBackOff", "High", "pod restarting repeatedly", "bad config or probe",
         "inspect the pod logs", "read_logs", "pod running"),
        ("Pod pending unschedulable", "High", "pod pending", "insufficient resources",
         "check cluster metrics", "read_metrics", "pod scheduled"),
        ("Readiness probe failing", "High", "probe failures", "application not ready",
         "restart the deployment", "restart_service", "probe passes"),
        ("Node not ready", "Critical", "node status NotReady", "kubelet or network failure",
         "inspect the node logs", "read_logs", "node Ready"),
        ("PVC capacity exhausted", "High", "volume usage > 90%", "data growth",
         "run volume maintenance", "vacuum_db", "volume below 80%"),
        ("Service endpoint missing", "High", "no endpoints", "selector mismatch",
         "revert the last config change", "revert_config", "endpoints present"),
    ],
    ("CLX", "Cloud infrastructure"): [
        ("Cloud instance CPU credits exhausted", "Medium", "burstable credits low", "sustained load",
         "change the instance type", "change_setting", "credits recover"),
        ("Cloud autoscaling not keeping up", "High", "capacity below demand", "max size too low",
         "change the scaling setting", "change_setting", "capacity matches load"),
        ("Cloud storage throttling", "Medium", "429 from object store", "request burst",
         "check storage metrics", "read_metrics", "throttling stops"),
        ("Cloud region latency", "Medium", "cross-region rtt high", "wrong region",
         "change the region setting", "change_setting", "rtt below 100ms"),
        ("Cloud IAM permission denied", "High", "access denied errors", "policy change",
         "grant the required permission", "grant_permission", "access works"),
        ("Cloud quota exceeded", "High", "quota error", "limit reached",
         "change the quota setting", "change_setting", "quota available"),
        ("Cloud load balancer 5xx", "High", "lb 5xx rising", "unhealthy backend",
         "restart the service", "restart_service", "5xx below 1%"),
    ],
    ("SRV", "Serverless"): [
        ("Lambda cold start latency", "Medium", "p99 latency spike", "cold starts",
         "change the concurrency setting", "change_setting", "p99 below 1s"),
        ("Serverless timeout", "High", "function timeout", "slow dependency",
         "inspect the function logs", "read_logs", "timeouts stop"),
        ("Serverless concurrency limit", "High", "throttled invocations", "limit too low",
         "change the concurrency setting", "change_setting", "throttling stops"),
    ],
    ("CICD", "CI/CD"): [
        ("Pipeline failing on tests", "High", "test stage red", "flaky or broken test",
         "inspect the pipeline logs", "read_logs", "pipeline green"),
        ("Build cache miss", "Low", "build time doubled", "cache key change",
         "change the cache setting", "change_setting", "build time normal"),
        ("Deploy step timeout", "High", "deploy exceeds limit", "slow rollout",
         "inspect the deploy logs", "read_logs", "deploy completes"),
        ("Artifact registry auth failure", "High", "push denied", "expired token",
         "change the registry setting", "change_setting", "push succeeds"),
    ],
    ("GIT", "Version control"): [
        ("Repository size too large", "Medium", "repo clone slow", "large binaries",
         "check repository metrics", "read_metrics", "clone time normal"),
        ("Protected branch bypass", "High", "direct push to main", "policy gap",
         "change the branch policy", "change_setting", "policy enforced"),
        ("Webhook delivery failing", "Medium", "webhook 4xx or 5xx", "bad endpoint",
         "inspect the webhook logs", "read_logs", "webhook returns 200"),
    ],
    ("AUTH", "Authentication and access"): [
        ("Login failure spike", "High", "401 above 5%", "credential stuffing or bug",
         "inspect the auth logs", "read_logs", "401 normal"),
        ("Token expiry too short", "Low", "frequent re-login", "TTL too low",
         "change the token setting", "change_setting", "session stable"),
        ("MFA service unavailable", "High", "MFA errors", "provider down",
         "inspect the MFA logs", "read_logs", "MFA works"),
        ("Permission drift", "High", "unexpected access", "role change",
         "grant the correct permission", "grant_permission", "access matches policy"),
    ],
    ("SECX", "Security monitoring"): [
        ("Suspicious login from new region", "High", "geo anomaly", "credential compromise",
         "inspect the auth logs", "read_logs", "no further anomalies"),
        ("Port scan detected", "High", "scan pattern in logs", "reconnaissance",
         "block the traffic", "block_port", "scan stops"),
        ("Secret leaked in logs", "Critical", "secret pattern in logs", "debug logging",
         "block access and rotate the secret", "block_port", "secret absent"),
        ("Unexpected outbound traffic", "High", "egress spike", "compromise or misconfiguration",
         "block the traffic", "block_port", "egress normal"),
        ("Dependency vulnerability alert", "High", "critical CVE", "outdated package",
         "change the dependency setting", "change_setting", "scanner clean"),
    ],
    ("BKP", "Backup and recovery"): [
        ("Backup job missed", "High", "no backup in 24h", "scheduler failure",
         "inspect the backup logs", "read_logs", "backup present"),
        ("Restore test failed", "High", "restore checksum mismatch", "corrupt backup",
         "inspect the restore logs", "read_logs", "restore passes"),
        ("Backup storage full", "High", "backup target > 90%", "retention too long",
         "run backup maintenance", "vacuum_db", "storage below 80%"),
    ],
    ("LOG", "Logging and observability"): [
        ("Log ingestion lag", "Medium", "ingest delay > 5m", "agent backlog",
         "restart the log agent", "restart_service", "lag below 1m"),
        ("Log volume spike", "Medium", "log rate doubled", "error loop",
         "inspect the logs", "read_logs", "rate normal"),
        ("Missing logs from one host", "Medium", "host silent", "agent down",
         "restart the log agent", "restart_service", "logs arrive"),
        ("Sensitive data in logs", "High", "PII pattern found", "debug output",
         "change the logging setting", "change_setting", "pattern absent"),
    ],
    ("CFG", "Configuration management"): [
        ("Config drift from baseline", "Medium", "config differs", "manual edit",
         "revert the last config change", "revert_config", "config matches"),
        ("Invalid config value", "High", "validation error", "typo",
         "revert the last config change", "revert_config", "config valid"),
        ("Feature flag stuck on", "Medium", "flag enabled", "manual override",
         "change the flag setting", "change_setting", "flag off"),
    ],
    ("DEP", "Deployment and release"): [
        ("Canary error rate high", "High", "canary 5xx above baseline", "bad release",
         "revert the last config change", "revert_config", "error rate baseline"),
        ("Rollout stuck", "High", "deployment progress stalled", "unready pods",
         "restart the service", "restart_service", "rollout completes"),
        ("Version mismatch across nodes", "Medium", "different versions running", "partial rollout",
         "restart the service", "restart_service", "versions match"),
    ],
    ("COST", "Cost management"): [
        ("Cloud spend spike", "Medium", "daily cost above budget", "idle resources",
         "check cost metrics", "read_metrics", "spend within budget"),
        ("Idle instance running", "Low", "low cpu for 7 days", "forgotten resource",
         "change the instance setting", "change_setting", "instance stopped"),
        ("Egress cost spike", "Medium", "egress above baseline", "misconfigured CDN",
         "inspect the traffic logs", "read_logs", "egress normal"),
    ],
    ("MAIL", "Email and notifications"): [
        ("Email delivery failures", "High", "bounce rate rising", "auth or reputation",
         "inspect the mail logs", "read_logs", "bounce rate normal"),
        ("SMTP timeout", "Medium", "smtp timeouts", "provider issue",
         "restart the service", "restart_service", "mail sends"),
    ],
    ("NTP", "Time synchronization"): [
        ("Clock drift", "Medium", "offset above 500ms", "ntp failure",
         "restart the time service", "restart_service", "offset below 50ms"),
        ("Time sync unavailable", "Medium", "no ntp source", "firewall",
         "restore ntp traffic", "unblock_port", "sync works"),
    ],
    ("SRCH", "Search"): [
        ("Search index lag", "Medium", "index delay > 10m", "ingest backlog",
         "restart the indexer", "restart_service", "lag below 1m"),
        ("Search query errors", "High", "query 5xx", "cluster unhealthy",
         "inspect the search logs", "read_logs", "queries succeed"),
    ],
    ("JOB", "Batch jobs and schedulers"): [
        ("Scheduled job missed", "High", "job did not run", "scheduler failure",
         "restart the scheduler", "restart_service", "job runs"),
        ("Batch job duration spike", "Medium", "job time doubled", "data growth",
         "check job metrics", "read_metrics", "duration normal"),
        ("Job retry storm", "Medium", "retries rising", "transient dependency",
         "inspect the job logs", "read_logs", "retries stop"),
    ],
    ("PIPE", "Data pipeline"): [
        ("Data pipeline lag", "High", "consumer lag rising", "throughput drop",
         "restart the pipeline worker", "restart_service", "lag below 1m"),
        ("Schema change breaks pipeline", "High", "deserialize errors", "upstream schema change",
         "revert the last config change", "revert_config", "pipeline green"),
        ("Duplicate records in pipeline", "Medium", "duplicate count rising", "retry without idempotency",
         "inspect the pipeline logs", "read_logs", "duplicates stop"),
    ],
    ("AIM", "AI model operations"): [
        ("Model latency above SLO", "High", "inference p95 high", "large prompt or load",
         "check inference metrics", "read_metrics", "p95 below 2s"),
        ("Model error rate spike", "High", "5xx from provider", "provider outage",
         "restart the service", "restart_service", "errors normal"),
        ("Prompt token budget exceeded", "Medium", "token count above limit", "verbose prompt",
         "change the prompt setting", "change_setting", "tokens within budget"),
    ],
    ("INT", "Third-party integrations"): [
        ("Third-party API outage", "High", "upstream 5xx", "vendor incident",
         "inspect the integration logs", "read_logs", "upstream healthy"),
        ("Webhook signature mismatch", "Medium", "signature invalid", "secret rotation",
         "change the webhook setting", "change_setting", "signatures valid"),
    ],
    ("INCM", "Incident management"): [
        ("Alert storm after cascade", "Medium", "alerts above threshold", "cascading failure",
         "inspect the alert logs", "read_logs", "alert rate normal"),
        ("Runbook outdated", "Low", "steps do not match", "process drift",
         "change the runbook setting", "change_setting", "runbook validated"),
        ("On-call handoff missed", "Medium", "no acknowledgement", "routing error",
         "change the routing setting", "change_setting", "ack recorded"),
    ],
    ("CAP", "Capacity planning"): [
        ("Capacity headroom low", "Medium", "utilization above 80%", "growth",
         "change the capacity setting", "change_setting", "headroom above 30%"),
        ("Traffic growth above forecast", "Medium", "rps above plan", "campaign",
         "change the capacity setting", "change_setting", "capacity matches"),
    ],
    ("COMP", "Compliance"): [
        ("Audit log gap", "High", "missing audit entries", "agent failure",
         "restart the audit service", "restart_service", "audit continuous"),
        ("Retention policy violation", "Medium", "data older than policy", "cleanup job failed",
         "run retention maintenance", "vacuum_db", "retention enforced"),
    ],
}


def main():
    existing = json.loads(PATH.read_text())
    if len(existing) >= 200:
        print(f"playbooks already at {len(existing)} entries; nothing to do")
        return
    seen_codes = {p["code"] for p in existing}
    seen_names = {p["name"].lower() for p in existing}
    new = []
    for (prefix, topic), items in GROUPS.items():
        for i, (name, sev, det, cause, sol, action, ver) in enumerate(items, 1):
            code = f"{prefix}-{i:02d}"
            if code in seen_codes:
                raise SystemExit(f"duplicate code {code}")
            if name.lower() in seen_names:
                raise SystemExit(f"duplicate name {name}")
            if action not in APPROVAL:
                raise SystemExit(f"action not allowlisted: {action}")
            seen_codes.add(code)
            seen_names.add(name.lower())
            new.append({
                "code": code, "topic": topic, "name": name, "severity": sev,
                "detection": det, "cause": cause, "solution": sol,
                "action": action, "approval": APPROVAL[action],
                "verification": ver, "source": "team",
            })

    total = len(existing) + len(new)
    if total != 200:
        raise SystemExit(f"expected 200 total, got {total} ({len(new)} new)")

    PATH.write_text(json.dumps(existing + new, indent=2) + "\n")
    topics = {p["topic"] for p in existing + new}
    print(f"playbooks: {total} entries across {len(topics)} topics ({len(new)} new)")


if __name__ == "__main__":
    main()
