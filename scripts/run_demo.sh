#!/usr/bin/env bash
# Run the full Sentinel demo locally: demo app on :9000, Sentinel on :8000.
set -e
cd "$(dirname "$0")/.."
export PYTHONPATH=".deps:."

if [ ! -d .deps ]; then
  echo "Installing dependencies into .deps ..."
  pip install -q --target .deps fastapi uvicorn httpx
fi

pkill -f "demo_app/app.py" 2>/dev/null || true
pkill -f "app.main" 2>/dev/null || true
sleep 0.5

echo "Starting demo app on http://127.0.0.1:9000 ..."
nohup python3 demo_app/app.py > /tmp/sentinel-demo-app.log 2>&1 &
echo $! > /tmp/sentinel-demo-app.pid

echo "Starting Sentinel on http://127.0.0.1:8000 ..."
nohup python3 -m app.main > /tmp/sentinel.log 2>&1 &
echo $! > /tmp/sentinel.pid

sleep 2
echo ""
echo "Sentinel dashboard : http://127.0.0.1:8000"
echo "Demo app           : http://127.0.0.1:9000"
echo "Logs               : /tmp/sentinel.log , /tmp/sentinel-demo-app.log"
echo "Stop with          : kill \$(cat /tmp/sentinel.pid) \$(cat /tmp/sentinel-demo-app.pid)"
