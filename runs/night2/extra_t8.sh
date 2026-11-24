#!/bin/bash
# The extra run after the night (docs/writeup/PREDICTIONS_NIGHT2.md, "Added ... try 8 on the test weeks as an extra").
cd /Users/ammaridriz/argo-brain2
caffeinate -dimsu -w $$ &
.venv/bin/python scripts/battery_pause.py > runs/night2/battery_extra.out 2>&1 & BP=$!
echo "$(date '+%d %b %H:%M:%S') start ext1-v4a-t8-full (extra)" >> runs/night2/night.log
.venv/bin/python scripts/guard.py --max-gb 8 --min-free-gb 1.5 --lock /Users/ammaridriz/argo/runs/night/model.lock \
  --log runs/night2/guard.log --name ext1-v4a-t8-full -- env PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python \
  scripts/run.py --system V4a --tier full --run-id ext1-v4a-t8-full --config configs/ext_t8.yaml > runs/night2/ext1-v4a-t8-full.out 2>&1
code=$?
echo "$(date '+%d %b %H:%M:%S') end ext1-v4a-t8-full (extra): exit $code" >> runs/night2/night.log
kill $BP 2>/dev/null
exit $code
