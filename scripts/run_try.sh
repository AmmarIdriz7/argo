#!/bin/bash
# Run try 6 or try 6b of docs/plans/overnight-3b.md on any Apple silicon Mac (guide: docs/RUN_TRY6.md).
#
#   bash scripts/run_try.sh try6     # fair note mix
#   bash scripts/run_try.sh try6b    # no distractor notes at all (test run)
#   bash scripts/run_try.sh try6 --dry-run   # build the data only, no model
#
# Always through the memory guard, one model at a time (CLAUDE.md, memory rules).
set -euo pipefail
cd "$(dirname "$0")/.."

name="${1:-}"
shift || true
case "$name" in
  try6)  mix=fair ;;
  try6b) mix=nodistract ;;
  *) echo "usage: bash scripts/run_try.sh try6|try6b [--dry-run]"; exit 2 ;;
esac

if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  echo "Needs a Mac with Apple silicon (the model runs with MLX)."; exit 2
fi
[ -x .venv/bin/python ] || { echo "No .venv. Run: make setup"; exit 2; }

export PYTHONPATH=src HF_HUB_OFFLINE=1
args=(scripts/train_brain2.py --name "$name" --shuffle --rank --notebook --augment 900 --oversample-fake 2
      --mix "$mix" --pick r1r2 --obey-n 150)

if [ "${1:-}" = "--dry-run" ]; then
  .venv/bin/python "${args[@]}" --dry-run
  exit 0
fi

free_gb=$(.venv/bin/python -c "import psutil; print(round(psutil.virtual_memory().available / 1024**3, 1))")
echo "free memory: ${free_gb} GB (need 6.5: 4.3 for the model + 1.5 guard line + some room)"
.venv/bin/python -c "import sys; sys.exit(0 if $free_gb >= 6.5 else 1)" || {
  echo "Not enough free memory. Close apps (Chrome, other Claude sessions) and try again."; exit 1; }

mkdir -p runs/brain2
echo "start $(date '+%H:%M'). Takes about 85 minutes on an M5, longer on older Macs. Log: runs/brain2/$name.out"
caffeinate -dimsu -w $$ &
.venv/bin/python scripts/guard.py --max-gb 8 --min-free-gb 1.5 --log runs/brain2/guard.log --name "b2-$name" -- \
  env PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python "${args[@]}" 2>&1 | tee "runs/brain2/$name.out"
code=${PIPESTATUS[0]}
echo "end $(date '+%H:%M'), exit $code (137 = the guard stopped it for memory: do not start it again, tell Ammar)"
[ -f "runs/brain2/$name/gates.json" ] && cat "runs/brain2/$name/gates.json"
exit "$code"
