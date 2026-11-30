#!/bin/bash
# Stream-watch, the last step (29 Nov, late; written by Claude; docs/plans/stream-watch.md, section 8): the second
# age probe. The first probe asked ages from 10 to 30, and the age run had seen every one of them in its training.
# This one asks ages that no training case shows: 1 and 2 (younger than any), and 31 to 50 (older than any). It
# starts when the tail queue (scripts/sw_queue_tail.sh) has ended, and goes through scripts/guard.py with the same
# lock. It trains nothing. Written for the bash 3.2 of macOS. No `set -e`.

cd "$(dirname "$0")/.." || exit 1
REPO=$(pwd)
PY=$REPO/.venv/bin/python
export PYTHONPATH=$REPO/src HF_HUB_OFFLINE=1
unset ARGO_FRESH_FAKE
D=$REPO/runs/stream-watch
P=$D/PROGRESS.md
mkdir -p "$D/logs" "$D/done"
GUARD="$PY scripts/guard.py --log $D/guard.log --lock $D/model.lock"

log() {
  echo "- $(date +%H:%M) $*" >> "$P"
  echo "$(date +%H:%M) $*"
}

# wait for the tail queue (at most 6 hours)
i=0
while ! grep -q "tail queue end" "$P" 2> /dev/null && [ $i -lt 2160 ]; do
  sleep 10
  i=$((i + 1))
done
name=ages-probe-far
if [ ! -e "$D/done/$name" ]; then
  log "$name: start"
  $GUARD --name "sw-$name" -- "$PY" scripts/sw_ages.py probe \
    --adapters "base=$D/base/ckpt/final,ages=$D/base-ages/ckpt/final" --ages 1,2,31,32,35,40,50 \
    --file ages_probe_far.json > "$D/logs/$name.out" 2>&1
  code=$?
  if [ $code -eq 0 ]; then
    touch "$D/done/$name"
    log "$name: done. $(grep 'sw_ages:' "$D/logs/$name.out" | tr '\n' ' ')"
  else
    log "$name: FAILED with exit $code (see logs/$name.out)"
  fi
fi
log "**last queue end.**"
