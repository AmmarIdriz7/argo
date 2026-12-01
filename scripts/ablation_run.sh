#!/bin/bash
# The two ablations after the exam (docs/plans/ablations-30nov.md). The same commands as scripts/exam_run.sh:
# every model job through scripts/guard.py, run.py --final, fresh_scores.py --final. New run ids only.
#
#   mkdir -p runs/ablations && caffeinate -dimsu scripts/ablation_run.sh > runs/ablations/queue.out 2>&1 &
#
# Order: A on ext-1, B on ext-1, A on the exam world (only if A on ext-1 took under 30 minutes).
# It stops at the first job that fails or that the battery stops (no new job below 20% on battery), and goes on
# where it stopped when started again. At the end: results/ablations/SUMMARY.md, commit, push.

cd "$(dirname "$0")/.." || exit 1
export PYTHONPATH=src HF_HUB_OFFLINE=1
PY=.venv/bin/python
D=runs/ablations
P=$D/PROGRESS.md
PLAN=docs/plans/ablations-30nov.md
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
  $PY scripts/guard.py --name "abl-$name" -- $PY scripts/run.py --final --system "$system" --tier full \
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
if [ "$B" != "final/ablations-30nov" ]; then
  echo "ablation_run: on '$B', not final/ablations-30nov. Stopped." >&2
  exit 1
fi
if ! git cat-file -e "HEAD:$PLAN" 2> /dev/null || ! git diff --quiet HEAD -- "$PLAN"; then
  echo "ablation_run: $PLAN is not committed as it is on disk. Stopped." >&2
  exit 1
fi
log "**ablations start** (commit $(git rev-parse --short HEAD))"

run A-ext1 F-R2 ablation-r2file-ext1-1 configs/fresh_filing.yaml
run B-ext1 F-R3 ablation-r5b-ext1-1 configs/ablation_r5b.yaml
if [ "$(cat "$D/done/A-ext1")" -lt 30 ]; then
  run A-exam F-R2 ablation-r2file-exam-1 configs/ablation_filing_exam.yaml
else
  log "A-exam: not run, A on ext-1 took $(cat "$D/done/A-ext1") min (30 or more)"
fi

$PY scripts/ablation_summary.py > "$D/logs/summary.out" 2>&1 || log "**ablation_summary failed**, see $D/logs/summary.out"
log "**ablations end**. Table: results/ablations/SUMMARY.md"
git add "$D" results/ablations runs/ablation-* runs/exam_opens.log > /dev/null 2>&1
git commit -q -m "Ablations: R2 with model filing, R5b (no old cases, practice only)" \
  -m "Plan with the guesses: $PLAN. Table: results/ablations/SUMMARY.md." \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" > /dev/null 2>&1
git push -q origin final/ablations-30nov > "$D/logs/push.out" 2>&1 || log "**git push failed**, see $D/logs/push.out"
