#!/usr/bin/env bash
# Safely restart the Sentinel server in the background.
cd "$(dirname "$0")/.."
PIDS=$(pgrep -f "python3 -m app.main" || true)
if [ -n "$PIDS" ]; then
  kill $PIDS 2>/dev/null || true
  sleep 1
fi
PYTHONPATH=".deps:." nohup python3 -m app.main > /tmp/sentinel.log 2>&1 &
echo "sentinel pid $!"
