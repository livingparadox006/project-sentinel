#!/usr/bin/env bash
# Create the Render web service from the public GitHub repo using the Render API.
# Requires: export RENDER_API_KEY=rnd_...
set -euo pipefail

: "${RENDER_API_KEY:?Set RENDER_API_KEY first (Render Dashboard -> Account Settings -> API Keys)}"
API="https://api.render.com/v1"
REPO="https://github.com/livingparadox006/project-sentinel"
NAME="${SENTINEL_SERVICE_NAME:-project-sentinel}"
REGION="${SENTINEL_REGION:-singapore}"
UNLOCK="${SENTINEL_UNLOCK_CODE:-SENTINEL-2026}"

auth=(-H "Authorization: Bearer $RENDER_API_KEY" -H "Content-Type: application/json")

echo "Finding Render owner id ..."
OWNER=$(curl -sf "${auth[@]}" "$API/owners" | python3 -c 'import json,sys; d=json.load(sys.stdin); print((d[0].get("owner") or d[0])["id"])')
echo "owner: $OWNER"

payload=$(python3 - "$OWNER" "$REPO" "$NAME" "$REGION" "$UNLOCK" <<'PY'
import json, sys
owner, repo, name, region, unlock = sys.argv[1:6]
print(json.dumps({
    "type": "web_service",
    "name": name,
    "ownerId": owner,
    "repo": repo,
    "branch": "main",
    "autoDeploy": "yes",
    "envVars": [
        {"key": "SENTINEL_EMBED_DEMO", "value": "1"},
        {"key": "DEMO_URL", "value": "http://127.0.0.1:9000"},
        {"key": "SENTINEL_UNLOCK_CODE", "value": unlock},
    ],
    "serviceDetails": {
        "env": "python",
        "plan": "free",
        "region": region,
        "healthCheckPath": "/api/overview",
        "envSpecificDetails": {
            "buildCommand": "pip install -r requirements.txt",
            "startCommand": "uvicorn app.main:app --host 0.0.0.0 --port $PORT",
        },
    },
}))
PY
)

echo "Creating service '$NAME' ..."
curl -sf -X POST "${auth[@]}" "$API/services" -d "$payload" \
  | python3 -c 'import json,sys; d=json.load(sys.stdin); s=d.get("service",d); print("service id:", s.get("id")); print("dashboard:", s.get("dashboardUrl")); print("url:", s.get("serviceDetails",{}).get("url") or s.get("url"))'
