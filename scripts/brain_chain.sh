#!/bin/sh
# Brain builder's model steps in order, each through the guard (it waits for runs/night/model.lock).
# Usage: sh scripts/brain_chain.sh > runs/brain/chain.out 2>&1 &
cd "$(dirname "$0")/.." || exit 1
export PYTHONPATH=src HF_HUB_OFFLINE=1
G=".venv/bin/python scripts/guard.py"
P=".venv/bin/python"
[ -f runs/brain/retrain_check.json ] || $G --name retrain-check -- $P scripts/retrain_check.py
[ -f runs/brain/notebook/summary.json ] || $G --name nb-train -- $P scripts/train_v2.py --kind notebook --out runs/brain/notebook
[ -f runs/brain/obey/notebook.json ] || $G --name obey-nb -- $P scripts/obey_test.py --adapter runs/brain/notebook/best --out runs/brain/obey/notebook.json
[ -f runs/brain/notebook-aug/summary.json ] || $G --name nb-aug-train -- $P scripts/train_v2.py --kind notebook --augment 300 --out runs/brain/notebook-aug
[ -f runs/brain/obey/notebook-aug.json ] || $G --name obey-nb-aug -- $P scripts/obey_test.py --adapter runs/brain/notebook-aug/best --out runs/brain/obey/notebook-aug.json
[ -f runs/brain/obey/base.json ] || $G --name obey-base -- $P scripts/obey_test.py --out runs/brain/obey/base.json
echo chain done
