#!/bin/bash
# After the watching night (docs/plans/night-28nov-watching.md): the probe "what did the weights learn?"
# (scripts/watch_probe.py) on the last adapters of the runs, then the report. Waits until scripts/watch_more.sh has
# ended. The real model only, through the guard (its lock keeps one model job at a time).
#
#     nohup caffeinate -is scripts/watch_after.sh > runs/watch-night/after.out 2>&1 &

cd "$(dirname "$0")/.." || exit 1
REPO=$(pwd)
PY=$REPO/.venv/bin/python
export PYTHONPATH=$REPO/src HF_HUB_OFFLINE=1
unset ARGO_FRESH_FAKE
D=$REPO/runs/watch-night
P=$D/PROGRESS.md

log() {
  echo "- $(date +%H:%M) $*" >> "$P"
  echo "$(date +%H:%M) $*"
}

until grep -q "Second part ends" "$P" 2> /dev/null; do sleep 60; done
ADAPTERS=""
for run in W big T names fast rep; do
  [ -d "$D/$run/ckpt/final" ] && ADAPTERS="${ADAPTERS:+$ADAPTERS,}$run=$D/$run/ckpt/final"
done
log "probe: start (what the weights learned, one fact changed at a time) for ${ADAPTERS:-no adapter}"
if [ -n "$ADAPTERS" ]; then
  "$PY" scripts/fresh_step.py --name probe --max-sec 3600 --out "$D/logs/probe.out" --timeout-file "$D/logs/probe.timeout" -- \
    "$PY" scripts/guard.py --name watch-probe -- "$PY" scripts/watch_probe.py --adapters "$ADAPTERS" --out "$REPO/results/watch"
  log "probe: ended with exit $? ($(grep -c 'probe answers right' "$D/logs/probe.out" 2> /dev/null) adapters probed)"
fi
"$PY" scripts/watch_report.py --night "$D" --out "$REPO/results/watch" >> "$D/logs/report.out" 2>&1 && log "report updated: results/watch/REPORT.md"
log "**After part ends.**"
