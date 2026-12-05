#!/usr/bin/env bash
# Stop both servers, wipe the demo DB, and start fresh.
cd "$(dirname "$0")/.."
for pat in "python3 -m app.main" "python3 demo_app/app.py"; do
  PIDS=$(pgrep -f "$pat" || true)
  if [ -n "$PIDS" ]; then kill $PIDS 2>/dev/null || true; fi
done
sleep 1
rm -f data/sentinel.db data/sentinel.db-wal data/sentinel.db-shm
bash scripts/run_demo.sh >/dev/null
sleep 2
echo "clean restart done"
