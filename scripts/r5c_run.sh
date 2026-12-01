#!/bin/bash
# R5c and R3c (docs/plans/r5c-30nov.md). The same commands as scripts/exam_run.sh:
# every model job through scripts/guard.py, run.py --final, fresh_scores.py --final. New run ids only.
#
#   mkdir -p runs/r5c && caffeinate -dimsu scripts/r5c_run.sh > runs/r5c/queue.out 2>&1 &
#
# Order: R5c and R3c on ext-1, then both on the exam world.
# It stops at the first job that fails or that the battery stops (no new job below 20% on battery), and goes on
# where it stopped when started again. At the end: results/ablations/R5C.md, commit, push.

cd "$(dirname "$0")/.." || exit 1
export PYTHONPATH=src HF_HUB_OFFLINE=1
PY=.venv/bin/python
D=runs/r5c
P=$D/PROGRESS.md
PLAN=docs/plans/r5c-30nov.md
mkdir -p "$D/logs" "$D/done" results/ablations

log() { echo "- $(date +%H:%M) $*" >> "$P"; }

battery_low() {
  local t level
  t=$(pmset -g batt)
  echo "$t" | grep -q "AC Power" && return 1
  level=$(echo "$t" | grep -oE '[0-9]+%' | head -1 | tr -d '%')
  [ -n "$level" ] && [ "$level" -lt 20 ]
}

run() { # NAME SYSTEM RUN_ID CONFIG: one run, scored; exits the script when it cannot run or fails
  local name=$1 system=$2 id=$3 config=$4
  [ -e "$D/done/$name" ] && return 0
  if [ -e "runs/$id" ]; then
    log "**$name: runs/$id exists already, not overwritten. Stopped.**"
    exit 1
  fi
  if battery_low; then
    log "**$name: not started, battery below 20%. Stopped.**"
    exit 1
  fi
  log "$name: start ($system, $config)"
  local t0
  t0=$(date +%s)
  $PY scripts/guard.py --name "r5c-$name" -- $PY scripts/run.py --final --system "$system" --tier full \
    --run-id "$id" --config "$config" > "$D/logs/$name.out" 2>&1
  local code=$?
  MINS=$((($(date +%s) - t0) / 60))
  if [ $code -ne 0 ]; then
    log "**$name: FAILED (exit $code) after $MINS min**, see $D/logs/$name.out. Stopped."
    exit 1
  fi
  touch "$D/done/$name"
  echo "$MINS" > "$D/done/$name"
  log "$name: done in $MINS min"
  FRESH_RESULTS=results/ablations $PY scripts/fresh_scores.py --final --runs "$id" > "$D/logs/score-$name.out" 2>&1
  grep -E "delta [0-9]" "$D/logs/score-$name.out" | sed 's/^/- score: /' >> "$P"
}

B=$(git branch --show-current)
if [ "$B" != "final/r5c-30nov" ]; then
  echo "ablation_run: on '$B', not final/r5c-30nov. Stopped." >&2
  exit 1
fi
if ! git cat-file -e "HEAD:$PLAN" 2> /dev/null || ! git diff --quiet HEAD -- "$PLAN"; then
  echo "ablation_run: $PLAN is not committed as it is on disk. Stopped." >&2
  exit 1
fi
log "**r5c start** (commit $(git rev-parse --short HEAD))"

run R5c-ext1 F-R5 ablation-r5c-ext1-1 configs/ablation_r5c_look.yaml
run R3c-ext1 F-R3 ablation-r3c-ext1-1 configs/ablation_r3c_look.yaml
run R5c-exam F-R5 ablation-r5c-exam-1 configs/ablation_r5c_exam.yaml
run R3c-exam F-R3 ablation-r3c-exam-1 configs/ablation_r3c_exam.yaml

$PY scripts/r5c_summary.py > "$D/logs/summary.out" 2>&1 || log "**ablation_summary failed**, see $D/logs/summary.out"
log "**r5c end**. Table: results/ablations/R5C.md"
git add "$D" results/ablations runs/ablation-r5c-* runs/ablation-r3c-* runs/exam_opens.log > /dev/null 2>&1
git commit -q -m "R5c and R3c: weights on the week's real decisions, without and with replay" \
  -m "Plan with the guesses: $PLAN. Table: results/ablations/R5C.md." \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" > /dev/null 2>&1
git push -q origin final/r5c-30nov > "$D/logs/push.out" 2>&1 || log "**git push failed**, see $D/logs/push.out"
