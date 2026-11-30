#!/bin/bash
# Stream-watch, extra runs thought of after the first D1 result (29 Nov, written by Claude): the same runs with
# the optimizer's bias correction switched on (scripts/sw_train.py, recipe_runner). Every weekly training starts a new
# optimizer; without bias correction its first steps are several times larger than the learning rate says.
#     bash scripts/sw_queue_e.sh D1        # the one-desk pair
#     bash scripts/sw_queue_e.sh A         # the 40-desk pair
#     bash scripts/sw_queue_e.sh C         # the corrections-first pair
# Every model step goes through scripts/guard.py with the same lock as the main queue, so a step waits its turn.
# Written for the bash 3.2 of macOS. No `set -e`.

cd "$(dirname "$0")/.." || exit 1
REPO=$(pwd)
PY=$REPO/.venv/bin/python
export PYTHONPATH=$REPO/src HF_HUB_OFFLINE=1
unset ARGO_FRESH_FAKE
D=$REPO/runs/stream-watch
C=$D/cases
P=$D/PROGRESS.md
BASE=$D/base/ckpt/final
WHICH=${1:-D1}
mkdir -p "$D/logs" "$D/done"
GUARD="$PY scripts/guard.py --log $D/guard.log --lock $D/model.lock"

log() {
  echo "- $(date +%H:%M) $*" >> "$P"
  echo "$(date +%H:%M) $*"
}

job() {
  local name=$1
  shift
  [ -e "$D/done/$name" ] && return 0
  log "$name: start"
  local t0 code
  t0=$(date +%s)
  $GUARD --name "sw-$name" -- "$PY" "$@" > "$D/logs/$name.out" 2>&1
  code=$?
  local mins=$((($(date +%s) - t0) / 60))
  if [ $code -eq 0 ]; then
    touch "$D/done/$name"
    log "$name: done in $mins min"
  else
    log "$name: FAILED with exit $code after $mins min (see logs/$name.out)"
  fi
  return $code
}

report() { "$PY" scripts/sw_report.py >> "$D/logs/report.out" 2>&1 && log "report updated: results/stream-watch/REPORT.md"; }

for mode in replay norep; do
  R=1
  [ "$mode" = norep ] && R=0
  name="$WHICH-$mode-bc"
  case $WHICH in
    D1) job "$name-train" scripts/sw_train.py --run "$name" --pool "$C/look_cases.jsonl" --cap 100000 --replay "$R" \
          --bias-correction --base "$BASE" --out "$D/$name" --progress "$P" ;;
    A) job "$name-train" scripts/sw_train.py --run "$name" --pool "$C/pool.jsonl" --cap 100 --replay "$R" \
          --bias-correction --base "$BASE" --out "$D/$name" --progress "$P" ;;
    C) job "$name-train" scripts/sw_train.py --run "$name" --protocol corrections --mails "$C/pool_mails.jsonl" \
          --worlds 20 --cap 100 --replay "$R" --bias-correction --base "$BASE" --out "$D/$name" --progress "$P" ;;
  esac
  [ -e "$D/done/$name-train" ] && job "$name-eval-quick" scripts/sw_eval.py --run "$name" --dir "$D/$name" \
    --all-mails-weeks 8 --stream-weeks "" --history-weeks 8 --progress "$P"
  report
done
log "**extra $WHICH (bias correction) end.**"
