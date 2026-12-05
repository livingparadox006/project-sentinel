# Sentinel Architecture

## Overview

Sentinel is a single FastAPI service (API + dashboard + background monitor loop) backed by SQLite,
monitoring a separate instrumented demo application over HTTP.

```
┌──────────────────────────── Sentinel ─────────────────────────────┐
│ web dashboard (HTML/CSS/JS, served by FastAPI)                     │
│                                                                   │
│ monitor loop (every 5 s)                                          │
│   collector ──► detector ──► evidence ──► LLM diagnosis            │
│       │                                       │                   │
│       │                                  playbook fuzzy match     │
│       ▼                                       ▼                   │
│  demo app metrics                      risk engine (beast)        │
│                                           │                       │
│                               ┌───────────┴────────────┐          │
│                               ▼                        ▼          │
│                        Wolf: auto-run          Tiger+: approval   │
│                               │                        │          │
│                               └────────► executor ◄───┘          │
│                                            │                      │
│                                        verifier                   │
│                                     pass / rollback               │
│                                            │                      │
│                                   audit hash chain                │
└────────────────────────────────────────────────────────────��──────┘
        │                                            │
        ▼                                            ▼
  Demo app (:9000)                        SQLite (sentinel.db)
  real faults: CPU loop, memory leak,
  crash, error burst, bad config
```

## Components

| Module | Responsibility |
|---|---|
| `app/collector.py` | Fetch metrics from the demo app |
| `app/detector.py` | Thresholds + z-score over a rolling window |
| `app/evidence.py` | Build the evidence pack `E1…En` |
| `app/llm.py` | Gemini/Groq calls, schema validation, template fallback |
| `app/playbooks.py` | 200-entry knowledge base + weighted fuzzy matching |
| `app/risk.py` | Beast-level classification (monotonic, allowlist) |
| `app/engine.py` | Orchestration of the whole pipeline |
| `app/executor.py` | Allowlisted actions only |
| `app/verifier.py` | Before/after checks, auto-rollback |
| `app/approver.py`* | Approval state (via `approvals` table + engine) |
| `app/lockdown.py` | God-level containment + manual unlock |
| `app/change_guard.py` | Pre-change vulnerability analysis |
| `app/notifier.py` | Ranked notifications + pending patches |
| `app/audit.py` | SHA-256 hash-chained audit log |
| `app/evals.py` | Scored evaluation suite |

\* approval state machine lives in `engine.decide_approval` + the `approvals` table.

## Data model (SQLite)

`servers`, `incidents`, `evidence`, `playbooks`, `actions`, `approvals`, `verifications`,
`audit_log`, `notifications`, `changes`, `lockdown`, `settings`.

The audit chain: `hash = SHA256(prev_hash | ts | actor | event | payload)` with `prev_hash = GENESIS`
for the first entry. `/api/audit/verify` recomputes the whole chain.

## Knowledge base

`data/playbooks.json` holds **200 de-duplicated playbooks across 39 operational domains**. Each
entry carries `detection`, `cause`, `solution`, `action`, `approval`, `verification`. Matching is
weighted token overlap (name 3, topic 2, detection 3, cause 1, solution 1); score ≥ 0.35 counts as
exact, anything below is fuzzy and forces the risk level to at least **Tiger**.

## Risk model (beast levels)

Stages, each of which may only **raise** the level:

1. Catalog default (per action)
2. Argument analysis (force flags, network actions…)
3. Target sensitivity (production) and uncertainty (fuzzy match → at least Tiger)
4. Model opinion (advisory, raise-only)
5. Policy override (raise-only)

The executor rejects any action not in the catalog.

## Approval lifecycle

`pending → approved | denied | timed_out | superseded`

- Persisted in SQLite → survives restarts
- 10-minute timeout → auto-deny
- Dragon actions need two distinct approver names
- Approval triggers execution + verification

## Verification loop

1. Snapshot metrics before
2. Validate the action (allowlist)
3. Execute
4. Wait, re-measure
5. Pass → close · Fail → rollback (LIFO) and propose an alternative (max 2 retries)
6. Record verification rows + audit + notification

## God-level lockdown

- Snapshots evidence, never deletes
- Quarantines the demo component (traffic blocked, service returns 503)
- Freezes approvals and actions
- Dashboard switches to LOCKED
- Manual unlock with a code held by the team (`SENTINEL_UNLOCK_CODE`)
- `quarantine_mode`: `isolate` (default, keeps a management channel) or `full-disconnect`

## Demo app

`demo_app/app.py` is a real FastAPI service with genuine faults:
- CPU: a busy thread that burns CPU for N seconds
- Memory: distinct 1 MB blocks held in memory (real RSS growth)
- Crash: marks the service down until restarted
- Errors: forces 500 responses
- Config: reads/writes `config.json` at runtime (e.g. `workers: 0` breaks the service)

## Deployment topology

| Mode | How | Use |
|---|---|---|
| Local demo | `scripts/run_demo.sh` → two processes (:8000, :9000) | development |
| Cloud single service | `SENTINEL_EMBED_DEMO=1` → demo app runs in-process on 127.0.0.1:9000 | Render free tier |

In embedded mode the demo's uvicorn server runs on a daemon thread inside Sentinel's process,
so every dashboard control, approval and eval scenario behaves exactly like the local demo.

**Free-tier trade-offs (documented honestly):** the instance sleeps after idle, and SQLite lives
on ephemeral disk, so history resets on redeploy. Production would use Postgres and a paid
always-on instance.

## Postmortems

`GET /api/incidents/{id}/postmortem` renders a Markdown postmortem (root cause, evidence,
actions, verification, timeline) and the incident view has a one-click **Export postmortem** button.
