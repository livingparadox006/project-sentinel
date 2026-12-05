#!/usr/bin/env bash
# Stop both servers, wipe the demo DB, and start fresh.
cd "$(dirname "$0")/.."
for f in /tmp/sentinel.pid /tmp/sentinel-demo-app.pid; do
  [ -f "$f" ] && kill "$(cat "$f")" 2>/dev/null || true
done
sleep 1
rm -f data/sentinel.db data/sentinel.db-wal data/sentinel.db-shm
bash scripts/run_demo.sh >/dev/null
sleep 2
echo "clean restart done"
