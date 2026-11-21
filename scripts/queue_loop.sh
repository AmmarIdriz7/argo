#!/bin/sh
# Keep the night queue alive: run scripts/queue.py again every 60 s so jobs appended to
# configs/jobs.yaml get picked up. Stop by creating runs/night/STOP.
cd "$(dirname "$0")/.." || exit 1
while [ ! -f runs/night/STOP ]; do
  PYTHONPATH=src .venv/bin/python scripts/queue.py >> runs/night/queue.out 2>&1
  sleep 60
done
