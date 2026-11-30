#!/bin/bash
# Stream-watch, the extra runs (29 Nov, written by Claude; docs/plans/stream-watch.md, section 8). They start when
# the main queue (scripts/sw_queue_main.sh) has ended, in this order (the most useful first):
#   base-yesno       the base again, but the answer is only "yes" or "no": no reason word (the watching night's
#                    variant "yesno", here with all 5,886 cases)
#   A-norep-yesno    the 40-desk run without replay, with yes/no answers only: the strictest wording
#   A-norep-s1       the 40-desk run without replay again, with another seed for the weekly part
#   A10-replay       10 desks instead of 40
#   ages             the old cases with ships of every age from 3 to 30 (scripts/sw_ages.py), and the age probe
#   A-replay-s1      the 40-desk run with replay again, with another seed
#   A-replay-yesno   the 40-desk run with replay, with yes/no answers only
# Every model step goes through scripts/guard.py with the same lock. A step that is done is skipped at a new start.
# Written for the bash 3.2 of macOS. No `set -e`.

cd "$(dirname "$0")/.." || exit 1
REPO=$(pwd)
PY=$REPO/.venv/bin/python
export PYTHONPATH=$REPO/src HF_HUB_OFFLINE=1
unset ARGO_FRESH_FAKE
D=$REPO/runs/stream-watch
C=$D/cases
WC=$REPO/runs/watch-night/cases
P=$D/PROGRESS.md
BASE=$D/base/ckpt/final
BASE_YN=$D/base-yesno/ckpt/final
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

quick() { # NAME [VARIANT]
  job "$1-eval-quick" scripts/sw_eval.py --run "$1" --dir "$D/$1" --all-mails-weeks 8 --stream-weeks "" \
    --history-weeks 8 --variant "${2:-W}" --progress "$P"
  report
}

i=0
while ! grep -q "main queue end" "$P" 2> /dev/null && [ $i -lt 2520 ]; do
  sleep 10
  i=$((i + 1))
done
log "**extra queue start.**"

# ---------------------------------------------------------------- yes/no answers only
if job base-yesno-train scripts/watch_train.py --run base-yesno --variant yesno --cases "$WC/train_seq.jsonl" \
  --n 9000 --out "$D/base-yesno" --save-every 0 --progress "$P"; then
  mkdir -p "$D/frozen-yesno/week00/adapter"
  cp "$BASE_YN/adapters.safetensors" "$BASE_YN/adapter_config.json" "$D/frozen-yesno/week00/adapter/" 2> /dev/null
  job frozen-yesno-eval scripts/sw_eval.py --run frozen-yesno --dir "$D/frozen-yesno" --no-prequential \
    --all-mails-weeks 0 --stream-weeks "" --history-weeks 0 --variant yesno --progress "$P"
  report
  job A-norep-yesno-train scripts/sw_train.py --run A-norep-yesno --pool "$C/pool.jsonl" --cap 100 --replay 0 \
    --variant yesno --base "$BASE_YN" --out "$D/A-norep-yesno" --progress "$P" && quick A-norep-yesno yesno
fi

# ---------------------------------------------------------------- a second seed, and fewer desks
job A-norep-s1-train scripts/sw_train.py --run A-norep-s1 --pool "$C/pool.jsonl" --cap 100 --replay 0 --seed 1 \
  --base "$BASE" --out "$D/A-norep-s1" --progress "$P" && quick A-norep-s1
job A10-replay-train scripts/sw_train.py --run A10-replay --pool "$C/pool.jsonl" --worlds 10 --cap 100 --replay 1 \
  --base "$BASE" --out "$D/A10-replay" --progress "$P" && quick A10-replay

# ---------------------------------------------------------------- ship ages from 3 to 30 in the old cases
"$PY" scripts/sw_ages.py cases > "$D/logs/ages-cases.out" 2>&1
if job ages-train scripts/watch_train.py --run base-ages --variant W --cases "$D/ages/train_seq.jsonl" --n 9000 \
  --out "$D/base-ages" --save-every 0 --progress "$P"; then
  job ages-probe scripts/sw_ages.py probe --adapters "base=$BASE,ages=$D/base-ages/ckpt/final"
  log "ages probe: $(grep 'sw_ages:' "$D/logs/ages-probe.out" | tr '\n' ' ')"
  job ages-eval scripts/watch_eval.py --run base-ages --variant W --ckpts "$D/base-ages/ckpt/final" \
    --sets "test=$WC/test.jsonl,heldout=$WC/heldout.jsonl" --out "$D/base-ages/eval" --progress "$P"
fi

# ---------------------------------------------------------------- the rest
job A-replay-s1-train scripts/sw_train.py --run A-replay-s1 --pool "$C/pool.jsonl" --cap 100 --replay 1 --seed 1 \
  --base "$BASE" --out "$D/A-replay-s1" --progress "$P" && quick A-replay-s1
[ -d "$BASE_YN" ] && job A-replay-yesno-train scripts/sw_train.py --run A-replay-yesno --pool "$C/pool.jsonl" \
  --cap 100 --replay 1 --variant yesno --base "$BASE_YN" --out "$D/A-replay-yesno" --progress "$P" \
  && quick A-replay-yesno yesno
log "**extra queue end.**"
