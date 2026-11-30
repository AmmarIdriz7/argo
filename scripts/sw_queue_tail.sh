#!/bin/bash
# Stream-watch, the tail (29 Nov, late; written by Claude; docs/plans/stream-watch.md, section 8). The extra runs
# (scripts/sw_queue_extra.sh) only had the short test: the look world's emails, and the old emails' test after
# week 8. This adds the long test for them: the 825 cases per rule from the 10 test worlds, for every weekly
# adapter, and the old emails' test after week 4. It trains nothing. Order (the most useful first):
#   A-replay-s1     does "replay slows a new rule" show again with another seed?
#   A-norep-s1      does "one week and 100 cases" show again with another seed?
#   A10-replay      the same curve with 10 desks
#   A-norep-yesno   the same curve with yes/no answers only
#   A-replay-yesno  the same with replay
# It starts when the extra queue has ended. Every model step goes through scripts/guard.py with the same lock. A
# step that is done is skipped at a new start. Written for the bash 3.2 of macOS. No `set -e`.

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

full() { # NAME VARIANT STREAM_WEEKS: the long test of one run, when the run is trained
  [ -e "$D/done/$1-train" ] || return 0
  job "$1-eval-full" scripts/sw_eval.py --run "$1" --dir "$D/$1" --all-mails-weeks 8 --stream-weeks "$3" \
    --history-weeks 4,8 --variant "$2" --progress "$P"
  report
}

# wait for the extra queue (at most 5 hours)
i=0
while ! grep -q "extra queue end" "$P" 2> /dev/null && [ $i -lt 1800 ]; do
  sleep 10
  i=$((i + 1))
done
log "**tail queue start** (the long test for the extra runs)."
full A-replay-s1 W 1,2,3,4,5,6,7,8
full A-norep-s1 W 1,2,3,4,5,6,7,8
full A10-replay W 1,2,3,4,5,6,7,8
full A-norep-yesno yesno 0,1,2,3,4,5,6,7,8
full A-replay-yesno yesno 0,1,2,3,4,5,6,7,8
log "**tail queue end.**"
