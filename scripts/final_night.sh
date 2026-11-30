#!/bin/bash
# The final night, part 1 (~/argo/PLAN_FINAL_NIGHT.md, 30 Nov 2026). Runs only code that exists and the systems as
# frozen on 29 Nov. Every model job goes through scripts/guard.py with the default lock, one at a time.
#   1. pre-flight (the exam world untouched, memory, disk)
#   2. the company base, yes or no only, on all 5,886 old cases (watch_train.py, variant yesno)
#   3. the company weights: 8 weekly trainings on all decisions of the 40 training desks, no replay (sw_train.py)
#   4. R7 on the look world: each week answered by last week's adapter; then gate R
#   5. the check world ext-seed2: R1, R2, R3, R5, R6 (scripts/run.py, configs/fresh_check.yaml)
# The exam world ext-seed3 is never opened here. No new job starts after STOP_AT (default 08:15).
# A step whose marker is in runs/final-night/done/ is skipped, so the script can be started again.
#   caffeinate -i scripts/final_night.sh > runs/final-night/logs/queue1.out 2>&1 &

cd "$(dirname "$0")/.." || exit 1
export PYTHONPATH=src HF_HUB_OFFLINE=1
PY=.venv/bin/python
D=runs/final-night
P=$D/PROGRESS.md
STOP_AT=${STOP_AT:-0815}
mkdir -p "$D/logs" "$D/done"

log() { echo "- $(date +%H:%M) $*" >> "$P"; }

late() { # true when it is past STOP_AT in the morning
  local now
  now=$(date +%H%M)
  [ "$now" -ge "$STOP_AT" ] && [ "$now" -lt 1200 ]
}

job() { # NAME CMD...: one guarded job
  local name=$1
  shift
  [ -e "$D/done/$name" ] && return 0
  if late; then
    log "$name: not started, past $STOP_AT"
    return 1
  fi
  log "$name: start"
  local t0=$(date +%s)
  $PY scripts/guard.py --name "fn-$name" -- $PY "$@" > "$D/logs/$name.out" 2>&1
  local code=$?
  local mins=$((($(date +%s) - t0) / 60))
  if [ $code -eq 0 ]; then
    touch "$D/done/$name"
    log "$name: done in $mins min"
  else
    log "**$name: FAILED (exit $code) after $mins min**, see $D/logs/$name.out"
  fi
  return $code
}

log "**part 1 start** (branch $(git branch --show-current), commit $(git rev-parse --short HEAD))"

# 1. pre-flight: if it fails, nothing runs
if ! $PY scripts/fresh_preflight.py --night-dir "$D" > "$D/logs/preflight.out" 2>&1; then
  log "**pre-flight FAILED**, see $D/logs/preflight.out. Nothing was started."
  exit 1
fi
log "pre-flight: ok"

# 2. to 4.: the company weights and R7
BASE=$D/company-base-yesno
CW=$D/company-norep-yesno
C=runs/stream-watch/cases
if job base-yesno scripts/watch_train.py --run base-yesno --variant yesno \
  --cases runs/watch-night/cases/train_seq.jsonl --n 9000 --out "$BASE" --save-every 0 --progress "$P"; then
  if job company-weights scripts/sw_train.py --run company-norep-yesno --pool "$C/pool.jsonl" --cap 100 \
    --replay 0 --variant yesno --base "$BASE/ckpt/final" --out "$CW" --progress "$P"; then
    job r7-look scripts/sw_eval.py --run company-norep-yesno --dir "$CW" --all-mails-weeks 8 --stream-weeks "" \
      --history-weeks 8 --variant yesno --progress "$P"
    # gate R (plan, section 5): 68 to 82 of 91 hard requests right, at most 30 corrections
    $PY - "$CW/eval/prequential.summary.json" >> "$P" 2>&1 << 'EOF'
import json, sys
t = json.load(open(sys.argv[1]))["total"]
ok = 68 <= t["delta_right"] <= 82 and t["corrections"] <= 30
print(f"- gate R: hard right {t['delta_right']} of {t['delta_n']}, safe broken {t['safe_broken']} of {t['safe_n']}, "
      f"corrections {t['corrections']} of {t['asked']}: {'PASSED' if ok else 'FAILED'}")
open(sys.argv[1].replace("prequential.summary.json", "gate_r.txt"), "w").write("passed" if ok else "failed")
EOF
  fi
fi

# 5. the check world, the systems as frozen on 29 Nov
for s in R1 R2 R3 R5 R6; do
  id=final-check-$(echo "$s" | tr 'R' 'r')-1
  job "check-$s" scripts/run.py --system "F-$s" --tier full --run-id "$id" --config configs/fresh_check.yaml
done

log "**part 1 end**"
