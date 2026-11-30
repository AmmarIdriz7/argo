#!/bin/bash
# Stream-watch, part A (29 Nov, written by Claude). Runs after the base training:
#   1. tests the base adapter (the watching night's run W, trained again on this Mac) on the watching night's sets;
#   2. run F again with MORE new cases: the watching night stopped at k = 40 new Parana cases, here k goes to 800.
# Only the watching night's own scripts are used, unchanged. Every model step goes through scripts/guard.py with
# one lock, so the steps run one after another. A step that is done is skipped at a new start.
# Written for the bash 3.2 of macOS. No `set -e`: no single step may end the queue.

cd "$(dirname "$0")/.." || exit 1
REPO=$(pwd)
PY=$REPO/.venv/bin/python
export PYTHONPATH=$REPO/src HF_HUB_OFFLINE=1
unset ARGO_FRESH_FAKE
D=$REPO/runs/stream-watch
C=$REPO/runs/watch-night/cases
P=$D/PROGRESS.md
mkdir -p "$D/logs" "$D/done"
GUARD="$PY scripts/guard.py --log $D/guard.log --lock $D/model.lock"

log() {
  echo "- $(date +%H:%M) $*" >> "$P"
  echo "$(date +%H:%M) $*"
}

# job NAME SCRIPT ARGS...: one guarded model step; skipped when done.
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

# wait for the base adapter (the base training runs in its own guarded job and holds the lock until it ends)
i=0
while [ ! -e "$D/base/train_done.json" ] && [ $i -lt 360 ]; do
  sleep 10
  i=$((i + 1))
done
if [ ! -d "$D/base/ckpt/final" ]; then
  log "**part A stops: no base adapter**"
  exit 1
fi

job base-eval scripts/watch_eval.py --run base --variant W --ckpts "$D/base/ckpt/final" \
  --sets "test=$C/test.jsonl,heldout=$C/heldout.jsonl" --out "$D/base/eval" --progress "$P"

KS="20 40 100 200 400 800"
for k in $KS; do
  job "F-train-$k" scripts/watch_train.py --run "F-k$k" --variant W --cases "$C/train_seq.jsonl" \
    --new "$C/f_new.jsonl" --k "$k" --resume "$D/base/ckpt/final" --save-every 0 --seed "$k" --out "$D/F/k$k" \
    --progress "$P"
done
F_CK="$D/base/ckpt/final"
for k in $KS; do
  [ -d "$D/F/k$k/ckpt/final" ] && F_CK="$F_CK,$D/F/k$k/ckpt/final"
done
# the Parana test of the watching night (150 cases), and the old-rules main test (600 cases) to see forgetting
job F-eval scripts/watch_eval.py --run F --variant W --no-reason --ckpts "$F_CK" \
  --sets "f_test=$C/f_test.jsonl,test=$C/test.jsonl" --out "$D/F/eval" --progress "$P"
log "**part A end.**"
