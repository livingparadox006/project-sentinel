# 🛡️ PROJECT SENTINEL

**AI-powered autonomous operations: detect · explain · repair · verify.**

**Live demo:** <https://project-sentinel-lia3.onrender.com> — free tier, so the first request may take ~30 s to wake.

Built for **TRIVORA 2026** (Generative AI × Cloud, 5–6 Dec 2026) · Challenge: **PROJECT SENTINEL** (Autonomous AI Operations)

**Team Spartans (TRIV224):** Subash Chandra Bose S B G (leader) · Muralibabu K · Priyadharshini S · Madhusri G

---

## Submission checklist

| Deliverable | Where |
|---|---|
| Working prototype | Live: <https://project-sentinel-lia3.onrender.com> · Local: `./scripts/run_demo.sh` |
| Cloud deployment | Render, Singapore, free plan, HTTPS |
| Architecture documentation | [`docs/architecture.md`](docs/architecture.md) |
| AI implementation | [`docs/ai-implementation.md`](docs/ai-implementation.md) |
| Reproducible demonstration | [Watch the 1:58 demo](https://livingparadox006.github.io/project-sentinel/) · [MP4](PROJECT%20SENTINEL%20-%20Demo%20Final.mp4) · **Demo in 2 minutes** below |
| Source code + setup | This repository, `README.md` |
| Pitch deck | [`PROJECT SENTINEL - Pitch Deck.pptx`](PROJECT%20SENTINEL%20-%20Pitch%20Deck.pptx) |
| Disclosures | FastAPI · Uvicorn · httpx · Gemini/Groq · references in `docs/ai-implementation.md` |
| Team | Spartans · **TRIV224** · 4 members |

## What it does

Sentinel watches a server/application, and when something breaks it:

1. **Detects** the anomaly (thresholds + z-score, fully explainable)
2. **Investigates** and builds an evidence pack (`E1…En`)
3. **Diagnoses** the root cause with an LLM that must cite evidence (or admits "inconclusive")
4. **Proposes** fixes ranked by the **beast-level risk scale**
5. **Asks a human** before anything risky (the AI can only *raise* risk, never lower it)
6. **Executes** allowlisted actions only
7. **Verifies** the fix really worked, auto-rolls back if not, and retries an alternative
8. **Records** everything in a tamper-evident hash-chained audit trail

Plus three extras:

- **Pre-change guard**: before you change a config, Sentinel predicts what will break.
- **God-level lockdown**: containment (quarantine + traffic block + manual unlock), never destruction.
- **Operator inbox**: every incident arrives as a ranked decision — what happened, how to fix it,
  how it was fixed, and which patches are still pending.

The knowledge base ships with **200 playbooks across 39 domains** (detection, cause, fix, allowlisted
action, approval gate, verification). When nothing matches exactly, weighted fuzzy matching finds the
nearest problems and the uncertainty raises the risk level instead of auto-executing.

## Beast levels

| Level | Meaning | Examples | Approval |
|---|---|---|---|
| 🐺 **Wolf** | Low | read metrics/logs | automatic |
| 🐅 **Tiger** | Medium | restart service, clear cache | one click + rollback ready |
| 👹 **Demon** | High | firewall change, DB maintenance | explicit approval, backup first |
| 🐉 **Dragon** | Severe | production settings, permissions | two approvers |
| 🌌 **God** | Critical | expose secrets, drop DB | blocked + lockdown |

## Quick start (local)

```bash
cd "PROJECT SENTINEL"
./scripts/run_demo.sh
```

- Dashboard → http://127.0.0.1:8000
- Demo app → http://127.0.0.1:9000

Requires Python 3.10+. Dependencies (`fastapi`, `uvicorn`, `httpx`) are installed into `.deps/` automatically if missing.

### Add AI keys (optional)

Without keys, Sentinel uses a deterministic template diagnosis (the demo still works). With keys, it calls the LLM:

```bash
export GEMINI_API_KEY=...   # https://aistudio.google.com
export GROQ_API_KEY=...     # https://console.groq.com
./scripts/run_demo.sh
```

Never commit keys. `.env` is gitignored.

## Demo in 2 minutes

1. Open the dashboard → Overview.
2. Click **Inject CPU loop** → watch an incident appear with evidence and an AI diagnosis.
3. Go to **Approvals** → approve the Tiger action.
4. Watch the verification: metrics before/after, incident → `recovered`.
5. **Change Guard** tab: paste `{"workers": 0}` → Sentinel warns 👹 DEMON before you apply it.
6. Click **Apply anyway** → the service breaks → Sentinel detects and repairs it.
7. **🌌 Simulate God threat** → the system locks, traffic is cut, and only the unlock code releases it.
   Demo unlock code: `SENTINEL-2026`.
8. **Eval** tab → run the scored evaluation.

## Scored evaluation

`eval` runs 7 real scenarios against the live demo app and scores: **detected · RCA · evidence · action · recovered**.

Latest run: **7/7 · 7/7 · 7/7 · 7/7 · 7/7** — verified both locally and on the deployed
Render instance (44 s per full suite; template diagnosis, LLM keys improve the RCA quality further).

## Architecture

```
Demo app (instrumented, fault injection)  ←HTTP→  Sentinel (FastAPI)
                                                    ├── collector → detector → evidence
                                                    ├── LLM diagnosis (Gemini/Groq + fallback)
                                                    ├── risk engine (beast levels, monotonic)
                                                    ├── approvals → executor → verifier (+rollback)
                                                    ├── audit (SHA-256 hash chain)
                                                    ├── change guard (pre-change check)
                                                    ├── lockdown (quarantine + manual unlock)
                                                    └── notifications + pending patches
                                                          │
                                                         SQLite
```

Pitch deck: [`PROJECT SENTINEL - Pitch Deck.pptx`](PROJECT%20SENTINEL%20-%20Pitch%20Deck.pptx) (16 slides, 16:9, Morph transitions).

Demo video: **<https://livingparadox006.github.io/project-sentinel/>** · [`PROJECT SENTINEL - Demo Final.mp4`](PROJECT%20SENTINEL%20-%20Demo%20Final.mp4) (1:58, 720p, AI narration + matching subtitles).

Demo video script: [`docs/video-script.md`](docs/video-script.md) (shot-by-shot narration, exact demo click path, 60-second cut).

Full details in [`docs/architecture.md`](docs/architecture.md) and [`docs/ai-implementation.md`](docs/ai-implementation.md).

## Deploy (cloud requirement)

The app deploys as **one free service**: when `SENTINEL_EMBED_DEMO=1`, Sentinel starts the
instrumented demo app in-process on `127.0.0.1:9000`, so the public instance is fully
interactive (fault injection, eval suite, lockdown) with no second server.

1. Push this repo to GitHub (already done: `livingparadox006/project-sentinel`).
2. On [Render](https://render.com): **New → Blueprint** → connect the repo (uses `render.yaml`),
   or **New → Web Service** with:
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Env: `SENTINEL_EMBED_DEMO=1`, `DEMO_URL=http://127.0.0.1:9000`
3. Add `GEMINI_API_KEY` / `GROQ_API_KEY` as environment variables (never in the repo).
4. Deploy → you get a public URL like `https://project-sentinel.onrender.com`.

`render.yaml` and a `Dockerfile` (also embedded-demo mode) are included.
Step-by-step guide: [`docs/deployment.md`](docs/deployment.md).
Free-tier notes: the instance sleeps after ~15 min idle (first request wakes it in ~30 s) and
the SQLite file resets on redeploy/restart — fine for a demo, documented in
[`docs/architecture.md`](docs/architecture.md).

## API (main endpoints)

```
GET  /api/overview                 system + incidents + lockdown state
GET  /api/incidents[/{id}]         incidents with evidence, actions, verifications, timeline
GET  /api/incidents/{id}/postmortem  Markdown postmortem export
GET  /api/approvals               pending approvals
POST /api/approvals/{id}/decide    {decision, by, note}
GET  /api/audit[/verify]          hash-chained audit + integrity check
POST /api/change-guard            {target, text} → risk verdict
POST /api/change-guard/apply      apply a config change to the demo app
GET  /api/notifications           ranked feed + pending patches
GET  /api/playbooks?q=            fuzzy playbook search
POST /api/eval/run                run the scored eval suite
POST /api/lockdown/{engage,unlock}
```

## Third-party components (disclosed)

- [FastAPI](https://fastapi.tiangolo.com/) · [Uvicorn](https://www.uvicorn.org/) · [httpx](https://www.python-httpx.org/) (MIT/BSD)
- LLM providers (optional): Google Gemini · Groq

All project code was written during the hackathon. Public repositories listed below were studied for **patterns only**; no code was copied.

## References (patterns studied, no code copied)

**AIOps / self-healing**
- [microsoft/AIOpsLab](https://github.com/microsoft/AIOpsLab) · [HolmesGPT](https://github.com/HolmesGPT/holmesgpt) · [Keep](https://github.com/keephq/keep) · [SupOps](https://github.com/SupOps/SupOps) · [ASHIA](https://github.com/ammarkhan081/Agentic-AIOps-Platform-Self-Healing-Infrastructure-Agent) · [SRE-agent](https://github.com/martinimarcello00/SRE-agent) · [zenith](https://github.com/Nikhil-creat/zenith)

**Safety / approvals / rollback**
- [IRAS](https://github.com/krishnashakula/IRAS) · [Aether-guard](https://github.com/jnzm02/Aether-guard) · [responseiq](https://github.com/infoyouth/responseiq) · [Mission-Control](https://github.com/ADITYA-tp01/Mission-Control)

**Verification / evaluation**
- [SRE-agent](https://github.com/monsterdev914/SRE-agent) · [opensre](https://github.com/Tracer-Cloud/opensre)

**Explanations / onboarding**
- [aurora](https://github.com/Arvo-AI/aurora) · [kube-rca/kuberca](https://github.com/kube-rca/kuberca) · [infra-agent](https://github.com/paoloronco/infra-agent) · [Chaterm](https://github.com/chaterm/Chaterm)

**Real incidents used as case studies**
- Cloudflare (20 Jun 2024) · CrowdStrike (19 Jul 2024) · Microsoft Azure (30 Jul 2024) · Cloudflare R2 (6 Feb 2025) · Google Cloud (12 Jun 2025)

**Standards**
- OWASP Top 10:2025
