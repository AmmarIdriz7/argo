#!/bin/sh
# Try 1b (shuffled rows + rank column), then try 2 (+ notebook, new made-up line mix) only if 1b passes R1 and R2.
# Every model job goes through the guard with the shared laptop lock (docs/NIGHT_RUN.md B1a).
cd "$(dirname "$0")/.." || exit 1
G=".venv/bin/python scripts/guard.py --lock /Users/ammaridriz/argo/runs/night/model.lock --log runs/brain2/guard.log"
T="env PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/train_brain2.py"
$G --name b2-try1b -- $T --name try1b --shuffle --rank > runs/brain2/try1b.out 2>&1
.venv/bin/python -c "import json,sys; p=json.load(open('runs/brain2/try1b/gates.json'))['pass']; sys.exit(0 if p['R1'] and p['R2'] else 1)" || { echo "try1b failed R1/R2, stop" > runs/brain2/chain.done; exit 0; }
$G --name b2-try2 -- $T --name try2 --shuffle --rank --notebook --augment 900 > runs/brain2/try2.out 2>&1
echo "chain finished" > runs/brain2/chain.done
