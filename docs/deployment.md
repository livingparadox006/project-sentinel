# Deploying Sentinel to the cloud (Render, free tier)

Sentinel deploys as **one service**. With `SENTINEL_EMBED_DEMO=1` the instrumented demo app
runs in-process on `127.0.0.1:9000`, so the public instance is fully interactive.

Repository: <https://github.com/livingparadox006/project-sentinel>

**Deployed instance:** <https://project-sentinel-lia3.onrender.com>
(Render service `srv-dca4m4qvcj2c73det1h0`, region Singapore, free plan)

## Option A — Blueprint (recommended, ~2 minutes)

1. Open <https://render.com/deploy?repo=https://github.com/livingparadox006/project-sentinel>
2. Sign in with GitHub and allow Render to see the repo.
3. Render reads `render.yaml`; set the secret values when prompted:
   - `SENTINEL_UNLOCK_CODE` — the God-level unlock code (e.g. `SENTINEL-2026`)
   - `GEMINI_API_KEY` / `GROQ_API_KEY` — optional; leave blank to use template diagnosis
4. Click **Apply**. Wait for the first build (~2–4 min).
5. Your URL: `https://project-sentinel-xxxx.onrender.com`

## Option B — Render API (one command, needs an API key)

Create a key at **Render Dashboard → Account Settings → API Keys**, then:

```bash
export RENDER_API_KEY=rnd_xxxxxxxx
./scripts/deploy_render.sh
```

The script finds your owner id, creates the web service from the GitHub repo, sets the
environment variables, and prints the service URL.

## Service settings

| Setting | Value |
|---|---|
| Runtime | Python 3 |
| Plan | Free |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health check | `/api/overview` |
| Env | `SENTINEL_EMBED_DEMO=1`, `DEMO_URL=http://127.0.0.1:9000` |

## Post-deploy verification

```bash
BASE=https://your-service.onrender.com
curl -s $BASE/api/overview | head -c 300
curl -s -X POST $BASE/api/demo/fault/cpu?seconds=20
sleep 15
curl -s $BASE/api/incidents
```

Then open `$BASE` in a browser and run the demo script in the README.

## Free-tier caveats (state these honestly in the pitch)

- The instance **sleeps after ~15 min idle**; the next request wakes it in ~30 s.
- SQLite lives on **ephemeral disk**: history resets on redeploy/restart.
- 512 MB RAM: the memory-leak demo allocates 260 MB, which fits but is close to the limit.
- A production version would use Postgres + an always-on instance.

## Rollback / teardown

Render Dashboard → the service → **Settings → Delete Service**.
Nothing outside Render is touched; no cloud resources are created besides the web service.
