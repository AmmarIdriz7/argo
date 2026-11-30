#!/bin/bash
# Stream-watch, the main queue (29 Nov, written by Claude; docs/plans/stream-watch.md): the 8
# test weeks. Starts when part A (scripts/sw_queue_a.sh: the base test and F-big) has ended. Order:
#   frozen     the base adapter answers all 8 weeks without any training (the baseline)
#   D1-replay  one desk (the look world's own decisions), weekly training with replay
#   D1-norep   one desk, without replay
#   A-replay   40 desks, at most 100 refused cases per reason and week, with replay
#   A-norep    40 desks, without replay
#   C-replay   the corrections come first ("whenever Argo was wrong"), with replay
#   C-norep    the same without replay
# After each training comes the short test (the look world's emails week by week, and the old emails' test after
# week 8), so the headline numbers are there early. The long test (the cases per rule for every weekly adapter)
# comes at the end. The number of desks of the C runs is read from runs/stream-watch/desks_c.txt (default 20).
# Every model step goes through scripts/guard.py with one lock, so the steps run one after another. A step that
# is done is skipped at a new start. Written for the bash 3.2 of macOS. No `set -e`.

cd "$(dirname "$0")/.." || exit 1
REPO=$(pwd)
PY=$REPO/.venv/bin/python
export PYTHONPATH=$REPO/src HF_HUB_OFFLINE=1
unset ARGO_FRESH_FAKE
D=$REPO/runs/stream-watch
C=$D/cases
P=$D/PROGRESS.md
BASE=$D/base/ckpt/final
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

quick() { # the short test of one run
  job "$1-eval-quick" scripts/sw_eval.py --run "$1" --dir "$D/$1" --all-mails-weeks 8 --stream-weeks "" \
    --history-weeks 8 --progress "$P"
  report
}

full() { # the long test of one run: NAME STREAM_WEEKS HISTORY_WEEKS
  job "$1-eval-full" scripts/sw_eval.py --run "$1" --dir "$D/$1" --all-mails-weeks 8 --stream-weeks "$2" \
    --history-weeks "$3" --progress "$P"
  report
}

# wait for part A (at most 2 hours)
i=0
while ! grep -q "part A end" "$P" 2> /dev/null && [ $i -lt 720 ]; do
  sleep 10
  i=$((i + 1))
done
if [ ! -d "$BASE" ]; then
  log "**main queue stops: no base adapter**"
  exit 1
fi
log "**main queue start.** Commit $(git rev-parse --short HEAD) plus the stream-watch files (not committed)."

# ---------------------------------------------------------------- the frozen baseline (no training in the 8 weeks)
mkdir -p "$D/frozen/week00/adapter"
cp "$BASE/adapters.safetensors" "$BASE/adapter_config.json" "$D/frozen/week00/adapter/" 2> /dev/null
job frozen-eval scripts/sw_eval.py --run frozen --dir "$D/frozen" --no-prequential --all-mails-weeks 0 \
  --stream-weeks 0 --history-weeks 0 --progress "$P"
report

# ---------------------------------------------------------------- one desk: the look world's own decisions
job D1-replay-train scripts/sw_train.py --run D1-replay --pool "$C/look_cases.jsonl" --cap 100000 --replay 1 \
  --base "$BASE" --out "$D/D1-replay" --progress "$P" && quick D1-replay
job D1-norep-train scripts/sw_train.py --run D1-norep --pool "$C/look_cases.jsonl" --cap 100000 --replay 0 \
  --base "$BASE" --out "$D/D1-norep" --progress "$P" && quick D1-norep

# ---------------------------------------------------------------- 40 desks, all decisions of every week
job A-replay-train scripts/sw_train.py --run A-replay --pool "$C/pool.jsonl" --cap 100 --replay 1 \
  --base "$BASE" --out "$D/A-replay" --progress "$P" && quick A-replay
job A-norep-train scripts/sw_train.py --run A-norep --pool "$C/pool.jsonl" --cap 100 --replay 0 \
  --base "$BASE" --out "$D/A-norep" --progress "$P" && quick A-norep

# ---------------------------------------------------------------- the corrections come first
DESKS=20
[ -e "$D/desks_c.txt" ] && DESKS=$(tr -dc '0-9' < "$D/desks_c.txt")
log "C runs: $DESKS desks"
job C-replay-train scripts/sw_train.py --run C-replay --protocol corrections --mails "$C/pool_mails.jsonl" \
  --worlds "$DESKS" --cap 100 --replay 1 --base "$BASE" --out "$D/C-replay" --progress "$P" && quick C-replay
job C-norep-train scripts/sw_train.py --run C-norep --protocol corrections --mails "$C/pool_mails.jsonl" \
  --worlds "$DESKS" --cap 100 --replay 0 --base "$BASE" --out "$D/C-norep" --progress "$P" && quick C-norep

# ---------------------------------------------------------------- the long tests
[ -e "$D/done/A-replay-train" ] && full A-replay 1,2,3,4,5,6,7,8 4,8
[ -e "$D/done/A-norep-train" ] && full A-norep 1,2,3,4,5,6,7,8 4,8
[ -e "$D/done/C-replay-train" ] && full C-replay 2,4,6,8 4,8
[ -e "$D/done/C-norep-train" ] && full C-norep 2,4,6,8 4,8
[ -e "$D/done/D1-replay-train" ] && full D1-replay 4,8 8
[ -e "$D/done/D1-norep-train" ] && full D1-norep 4,8 8
log "**main queue end.**"
