#!/bin/sh
# Tries 3 and 4 of docs/plans/brain-reads-numbers.md (after try 2 failed R3/R4). Stop as soon as one passes all gates.
cd "$(dirname "$0")/.." || exit 1
G=".venv/bin/python scripts/guard.py --lock /Users/ammaridriz/argo/runs/night/model.lock --log runs/brain2/guard.log"
T="env PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/train_brain2.py --shuffle --rank --notebook --augment 900"
allpass() { .venv/bin/python -c "import json,sys; p=json.load(open('runs/brain2/$1/gates.json'))['pass']; sys.exit(0 if all(p.values()) else 1)"; }
$G --name b2-try3 -- $T --name try3 --lr 5e-5 > runs/brain2/try3.out 2>&1
allpass try3 && { echo "try3 passed all gates" > runs/brain2/chain34.done; exit 0; }
$G --name b2-try4 -- $T --name try4 --oversample-fake 2 > runs/brain2/try4.out 2>&1
echo "chain finished" > runs/brain2/chain34.done
