#!/bin/bash
# The exam (docs/plans/exam-30nov.md): every final system once on the sealed exam world ext-seed3, unattended.
# Commits and pushes after every step, so the team sees each result on GitHub without anyone at the laptop.
#
#   mkdir -p runs/exam-night && caffeinate -dimsu scripts/exam_run.sh > runs/exam-night/queue.out 2>&1 &
#
#   0. checks: not on main; the plan with its guesses is committed; pre-flight (tried up to 6 times, 10 min apart)
#   1. the exam world's emails for R7 (scripts/final_mails.py --final, no model)
#   2. R2, R1, R3, R5 (scripts/run.py --final), R7 (the company weights of the final night, scripts/sw_eval.py),
#      R4, R8: the systems of the check world, unchanged, one at a time through scripts/guard.py
#   3. after every job: scores (fresh_scores.py --final), results/exam/SUMMARY.md, git commit, git push
#
# Once per system: a job that failed is written to runs/exam-night/failed/ and never started again by this script.
# A step whose marker is in runs/exam-night/done/ is skipped, so the script can be started again after a stop.

cd "$(dirname "$0")/.." || exit 1
export PYTHONPATH=src HF_HUB_OFFLINE=1
PY=.venv/bin/python
D=runs/exam-night
P=$D/PROGRESS.md
PLAN=docs/plans/exam-30nov.md
CW=runs/final-night/company-norep-yesno
mkdir -p "$D/logs" "$D/done" "$D/failed" "$D/cases" results/exam

# shellcheck source=scripts/exam_lib.sh
. scripts/exam_lib.sh

export ARGO_MIN_BATTERY=${ARGO_MIN_BATTERY:-40} # the pre-flight passes on battery from this level (30 Nov)
STOP_BATTERY=${STOP_BATTERY:-20}                  # below this, on battery, no new job starts

battery_low() { # true when on battery and below STOP_BATTERY
  local t level
  t=$(pmset -g batt)
  echo "$t" | grep -q "AC Power" && return 1
  level=$(echo "$t" | grep -oE '[0-9]+%' | head -1 | tr -d '%')
  [ -n "$level" ] && [ "$level" -lt "$STOP_BATTERY" ]
}

job() { # NAME CMD...: one guarded job, once
  local name=$1
  shift
  [ -e "$D/done/$name" ] && return 0
  if battery_low; then
    log "**$name: not started, battery below $STOP_BATTERY%**. Start the script again on the charger to go on."
    return 1
  fi
  if [ -e "$D/failed/$name" ]; then
    log "$name: failed before, not started again (once per system)"
    return 1
  fi
  log "$name: start"
  local t0
  t0=$(date +%s)
  $PY scripts/guard.py --name "exam-$name" -- $PY "$@" > "$D/logs/$name.out" 2>&1
  local code=$?
  local mins=$((($(date +%s) - t0) / 60))
  if [ $code -eq 0 ]; then
    touch "$D/done/$name"
    log "$name: done in $mins min"
  else
    touch "$D/failed/$name"
    log "**$name: FAILED (exit $code) after $mins min**, see $D/logs/$name.out"
  fi
  return $code
}

summary() {
  $PY scripts/exam_summary.py > "$D/logs/summary.out" 2>&1 || log "**exam_summary failed**, see $D/logs/summary.out"
}

fresh() { # SYSTEM RUN_ID CONFIG: one system on the exam world, scored, summed up, pushed
  local system=$1 id=$2 config=$3
  job "$system" scripts/run.py --final --system "F-$system" --tier full --run-id "$id" --config "$config"
  FRESH_RESULTS=results/exam $PY scripts/fresh_scores.py --final --runs "$id" > "$D/logs/score-$system.out" 2>&1
  grep -E "delta [0-9]" "$D/logs/score-$system.out" | sed 's/^/- score: /' >> "$P"
  summary
  save "$system on the exam world"
}

# 0. checks
B=$(git branch --show-current)
if [ "$B" = "main" ] || [ -z "$B" ]; then
  echo "exam_run: on '$B'. Work on a branch, never on main. Stopped." >&2
  exit 1
fi
if ! git cat-file -e "HEAD:$PLAN" 2> /dev/null || ! git diff --quiet HEAD -- "$PLAN"; then
  echo "exam_run: $PLAN is not committed as it is on disk. Commit the guesses first. Stopped." >&2
  exit 1
fi
log "**exam start** (branch $B, commit $(git rev-parse --short HEAD); plan $PLAN committed)"

if [ ! -s runs/exam_opens.log ]; then # the pre-flight checks that the exam world is untouched: only before it opens
  ok=0
  for i in 1 2 3 4 5 6; do
    if $PY scripts/fresh_preflight.py --night-dir "$D" > "$D/logs/preflight.out" 2>&1; then
      ok=1
      break
    fi
    log "pre-flight try $i failed: $(grep FAIL "$D/logs/preflight.out" | head -3 | tr '\n' ' ')"
    [ $i -lt 6 ] && sleep 600
  done
  if [ $ok -eq 0 ]; then
    log "**pre-flight FAILED 6 times, nothing was started. The exam world is still sealed.**"
    save "pre-flight failed, the exam world is still sealed"
    exit 1
  fi
  log "pre-flight: ok"
fi
save "start, the pre-flight passed"

# 1. the exam world's emails for R7 (no model)
if [ ! -e "$D/done/mails" ]; then
  if $PY scripts/final_mails.py --final --world ext-seed3 --out "$D/cases" > "$D/logs/mails.out" 2>&1; then
    touch "$D/done/mails"
    log "mails: $(tail -1 "$D/logs/mails.out")"
  else
    log "**mails FAILED**, see $D/logs/mails.out: R7 is left out"
  fi
fi

# 2. the systems, the most important first
fresh R2 final-exam-r2-1 configs/final_exam.yaml
fresh R1 final-exam-r1-1 configs/final_exam.yaml
fresh R3 final-exam-r3-1 configs/final_exam.yaml
fresh R5 final-exam-r5-1 configs/final_exam.yaml
if [ -e "$D/done/mails" ]; then
  job R7 scripts/sw_eval.py --run company-norep-yesno --dir "$CW" --out "$CW/eval-exam" \
    --mails "$D/cases/ext-seed3_mails.jsonl" --all-mails-weeks "" --stream-weeks "" --history-weeks "" \
    --variant yesno --progress "$P"
  summary
  save "R7 on the exam world"
fi
fresh R4 final-exam-r4-1 configs/final_exam.yaml
fresh R8 final-exam-r8-1 configs/final_company_exam.yaml

summary
log "**exam end**. Table: results/exam/SUMMARY.md"
save "end, the table of every system"
