#!/bin/bash
# The final night, part 2 (~/argo/PLAN_FINAL_NIGHT.md, 30 Nov 2026): R8 and R9 (notes plus company weights), then
# the extra steps. Starts when part 1 (scripts/final_night.sh) has written "part 1 end". Same rules: every model job
# through scripts/guard.py with the default lock, one at a time; no new job after STOP_AT (default 08:15); the exam
# world ext-seed3 is never opened. Scores go to results/final-night (never to results/fresh).
#   caffeinate -i scripts/final_night2.sh > runs/final-night/logs/queue2.out 2>&1 &
#
#   1. R8, R9 on the look world, scores, gate S (R8: at least 312 of 322 right and at most 6 safe broken; R9 scored)
#   2. if gates R and S passed: R7, R8, R9 on the check world
#   3. extra steps while time is left: R4 on the check world; R3 with a second seed on the look world; company
#      weights from 10 desks and R9 with them; from one desk (the look world's own decisions) and R9 with them;
#      with replay and R9 with them (all on the look world)

cd "$(dirname "$0")/.." || exit 1
export PYTHONPATH=src HF_HUB_OFFLINE=1  # never FRESH_RESULTS here: it also moves chosen.json (the adapter)
PY=.venv/bin/python
D=runs/final-night
P=$D/PROGRESS.md
STOP_AT=${STOP_AT:-0815}
C=runs/stream-watch/cases
BASE=$D/company-base-yesno/ckpt/final
CW=$D/company-norep-yesno
mkdir -p "$D/logs" "$D/done" results/final-night

log() { echo "- $(date +%H:%M) $*" >> "$P"; }
late() {
  local now
  now=$(date +%H%M)
  [ "$now" -ge "$STOP_AT" ] && [ "$now" -lt 1200 ]
}
job() {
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
fresh() { # NAME SYSTEM RUN_ID CONFIG [more run.py args]
  local name=$1 system=$2 id=$3 config=$4
  shift 4
  job "$name" scripts/run.py --system "$system" --tier full --run-id "$id" --config "$config" "$@"
}
score() { # RUN_ID...: the main night's scores, written next to each run and to results/final-night
  FRESH_RESULTS=results/final-night $PY scripts/fresh_scores.py --runs "$@" > "$D/logs/score-$1.out" 2>&1
  grep -E "delta [0-9]" "$D/logs/score-$1.out" | sed 's/^/- score: /' >> "$P"
}
stream_of() { # RUN_ID FIELD
  $PY -c "import json,sys; print(json.load(open('runs/$1/fresh_scores.json'))['stream'].get('$2', -1))" 2> /dev/null || echo -1
}
company_run() { # NAME DIR [sw_train.py args]: company weights, yes or no only
  local name=$1 dir=$2
  shift 2
  job "$name" scripts/sw_train.py --run "$(basename "$dir")" --variant yesno --base "$BASE" --out "$dir" \
    --progress "$P" "$@"
}
config_for() { # DIR: a config for R9 on the look world with these company weights
  local f=$D/configs/$(basename "$1").yaml
  mkdir -p "$D/configs"
  printf 'extends: ../../../configs/fresh_look.yaml\nfresh:\n  company:\n    dir: %s\n' "$1" > "$f"
  echo "$f"
}

i=0
while ! grep -q "part 1 end" "$P" 2> /dev/null && [ $i -lt 4000 ]; do
  sleep 15
  i=$((i + 1))
done
log "**part 2 start** (commit $(git rev-parse --short HEAD))"

GATE_R=$(cat "$CW/eval/gate_r.txt" 2> /dev/null)
if [ "$GATE_R" = "passed" ]; then
  # 0. a short real-model check of the adapter swap (10 old emails, tier tiny: no test-week email is spent); without it R8 and R9 are left out
  job smoke-R8 scripts/run.py --system F-R8 --tier tiny --run-id final-smoke-r8 --config configs/final_company_look.yaml
  NCOMP=$(grep -c '"q": "company"' runs/final-smoke-r8/questions.jsonl 2> /dev/null || echo 0)
  NDIFF=$($PY -c "import json; ps={round(json.loads(l)['p_yes'],3) for l in open('runs/final-smoke-r8/questions.jsonl') if '\"q\": \"company\"' in l}; print(len(ps))" 2> /dev/null || echo 0)
  log "smoke R8: $NCOMP company questions, $NDIFF different P(yes)"
  if [ "$NCOMP" -lt 3 ] || [ "$NDIFF" -lt 2 ]; then
    log "**smoke R8 failed: R8 and R9 are left out**"
    GATE_R=smoke-failed
  fi
fi
if [ "$GATE_R" = "passed" ]; then
  # 1. the look world
  fresh look-R8 F-R8 final-look-r8-1 configs/final_company_look.yaml
  fresh look-R9 F-R9 final-look-r9-1 configs/final_company_look.yaml
  score final-look-r8-1 final-look-r9-1
  R8_DELTA=$(stream_of final-look-r8-1 delta_right)
  R8_BROKEN=$(stream_of final-look-r8-1 safe_broken)
  R9_N=$(stream_of final-look-r9-1 n)
  GATE_S=failed
  if [ "$R8_DELTA" -ge 0 ] && [ $((R8_DELTA + 231 - R8_BROKEN)) -ge 312 ] && [ "$R8_BROKEN" -le 6 ] && [ "$R9_N" -eq 322 ]; then
    GATE_S=passed
  fi
  log "gate S: R8 hard right $R8_DELTA, safe broken $R8_BROKEN; R9 counted $R9_N: **$GATE_S**"

  # 2. the check world
  if [ "$GATE_S" = "passed" ]; then
    job check-R7 scripts/sw_eval.py --run company-norep-yesno --dir "$CW" --out "$CW/eval-check" \
      --mails "$D/cases/ext-seed2_mails.jsonl" --all-mails-weeks "" --stream-weeks "" --history-weeks "" \
      --variant yesno --progress "$P"
    fresh check-R8 F-R8 final-check-r8-1 configs/final_company_check.yaml
    fresh check-R9 F-R9 final-check-r9-1 configs/final_company_check.yaml
  fi
else
  log "gate R did not pass (\"$GATE_R\"): R8 and R9 are left out"
fi
score final-check-r1-1 final-check-r2-1 final-check-r3-1 final-check-r5-1 final-check-r6-1 final-check-r8-1 final-check-r9-1

# 3. extra steps, in this order, while time is left
fresh check-R4 F-R4 final-check-r4-1 configs/fresh_check.yaml && score final-check-r4-1
fresh look-R3-seed1 F-R3 final-look-r3-s1 configs/fresh_look.yaml --set seeds.global=1 && score final-look-r3-s1
if [ "$GATE_R" = "passed" ]; then
  company_run company10 "$D/company10-norep-yesno" --pool "$C/pool.jsonl" --worlds 10 --cap 100 --replay 0 &&
    fresh look-R9-10desks F-R9 final-look-r9-10desks "$(config_for "$D/company10-norep-yesno")" &&
    score final-look-r9-10desks
  company_run company1 "$D/company1-norep-yesno" --pool "$C/look_cases.jsonl" --cap 100000 --replay 0 &&
    fresh look-R9-1desk F-R9 final-look-r9-1desk "$(config_for "$D/company1-norep-yesno")" &&
    score final-look-r9-1desk
  company_run company-replay "$D/company-replay-yesno" --pool "$C/pool.jsonl" --cap 100 --replay 1 &&
    fresh look-R9-replay F-R9 final-look-r9-replay "$(config_for "$D/company-replay-yesno")" &&
    score final-look-r9-replay
fi
log "**part 2 end**"
