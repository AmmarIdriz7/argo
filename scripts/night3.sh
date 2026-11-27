#!/bin/bash
# The night of 24 to 25 Nov (docs/plans/night-25nov.md): everything on the delta (docs/plans/delta-plan.md).
#
#   bash scripts/night3.sh            start it; it goes on in the background, also when the terminal closes
#   bash scripts/night3.sh --inner    the same in the foreground, for a terminal you keep open. Never as a Claude
#                                     background task: when that task or session ends, the night ends with it.
#   tail -f runs/night3/night.log     watch it
#
# Every model job runs through scripts/guard.py, one at a time (CLAUDE.md, memory rules). A step that is done is
# skipped, so the night can be started again. A step the guard stopped for memory is NOT started again (rule).
# No new step starts later than NIGHT3_HOURS (default 11) hours after the start.
set -uo pipefail
cd "$(dirname "$0")/.."
D=runs/night3
mkdir -p "$D" results

if [ "${1:-}" != "--inner" ]; then
  nohup bash scripts/night3.sh --inner > /dev/null 2>&1 &
  echo "The night is started (pid $!). Watch it: tail -f $(pwd)/$D/night.log"
  exit 0
fi

PY=.venv/bin/python
export PYTHONPATH=src HF_HUB_OFFLINE=1
LOCK=/Users/ammaridriz/argo/runs/night/model.lock
[ -d "$(dirname "$LOCK")" ] || LOCK="$D/model.lock"
NEED_GB="${NIGHT3_NEED_GB:-5.0}"
DEADLINE=$(( $(date +%s) + ${NIGHT3_HOURS:-11} * 3600 ))

log() { echo "$(date '+%d %b %H:%M:%S') $*" | tee -a "$D/night.log"; }
free_gb() { $PY -c "import psutil; print(round(psutil.virtual_memory().available / 1024**3, 1))"; }

if [ -f "$D/running.pid" ] && kill -0 "$(cat "$D/running.pid")" 2>/dev/null; then
  log "a night is running already (pid $(cat "$D/running.pid")). Nothing started."; exit 1
fi
echo $$ > "$D/running.pid"
caffeinate -dimsu -w $$ &
pgrep -f scripts/battery_pause.py > /dev/null || { nohup $PY scripts/battery_pause.py > "$D/battery.out" 2>&1 & BATTERY_PID=$!; }
trap '[ -n "${BATTERY_PID:-}" ] && kill "$BATTERY_PID" 2>/dev/null; rm -f "$D/running.pid"' EXIT

log "=== night start. free memory $(free_gb) GB, need $NEED_GB. $(pmset -g batt | tail -1 | cut -c1-70)"
pmset -g batt | grep -q "AC Power" || log "!!! ON BATTERY. Plug in the charger. Jobs pause at 3% battery."

# wait_mem <minutes>: wait until NEED_GB is free. 1 = still not free after that time.
wait_mem() {
  local left=$1
  while :; do
    local f; f=$(free_gb)
    if $PY -c "import sys; sys.exit(0 if $f >= $NEED_GB else 1)"; then return 0; fi
    if [ "$left" -le 0 ]; then log "still only $f GB free (need $NEED_GB)"; return 1; fi
    [ $(( left % 10 )) -eq 0 ] && log "waiting for memory: $f GB free, need $NEED_GB ($left min left). Close Chrome and other apps."
    sleep 60; left=$(( left - 1 ))
  done
}

# job <name> <done-file> <minutes to wait for memory> <command...>
job() {
  local name=$1 done_file=$2 wait_min=$3; shift 3
  if [ -e "$done_file" ]; then log "skip $name: done ($done_file)"; return 0; fi
  if [ -e "$D/$name.killed" ]; then log "skip $name: the guard stopped it before (not started again)"; return 1; fi
  if [ "$(date +%s)" -gt "$DEADLINE" ]; then log "skip $name: past the time limit of the night"; return 1; fi
  wait_mem "$wait_min" || { log "skip $name: not enough free memory"; return 1; }
  log "start $name"
  local t0; t0=$(date +%s)
  $PY scripts/guard.py --max-gb 8 --min-free-gb 1.5 --lock "$LOCK" --log "$D/guard.log" --name "$name" -- \
    env PYTHONPATH=src HF_HUB_OFFLINE=1 "$@" > "$D/$name.out" 2>&1
  local code=$?
  local min=$(( ( $(date +%s) - t0 ) / 60 ))
  [ "$code" -eq 137 ] && touch "$D/$name.killed"
  printf '%s\t%s\t%s\t%s min\n' "$(date '+%d %b %H:%M')" "$name" "exit $code" "$min" >> "$D/state.tsv"
  log "end $name: exit $code, $min min$([ "$code" -eq 137 ] && echo ' (stopped by the memory guard)')"
  return "$code"
}

# stream <run id> <system> <config>: one run on the test weeks (tier full). A half-written folder is moved away.
stream() {
  local id=$1 system=$2 config=$3
  if [ -d "runs/$id" ] && [ ! -e "runs/$id/done.json" ] && [ ! -e "$D/$id.killed" ]; then
    mkdir -p "$D/half"; mv "runs/$id" "$D/half/$id-$(date +%H%M%S)"; log "moved a half-written runs/$id away"
  fi
  job "$id" "runs/$id/done.json" 60 $PY scripts/run.py --system "$system" --tier full --run-id "$id" --config "$config"
}

# ---- step 1: the fair "before" numbers for the hand-notes test: try 6b and try 8 as plain brains, no notebook
stream ext1-v2-n6b-full V2 configs/ext_v2_n6b.yaml
stream ext1-v2-t8-full V2 configs/ext_v2_t8.yaml
# ---- step 2: hand notes in a fixed notebook (delta plan step 2), with the trained model (try 5), both shapes
stream ext1-hand-a-r-full V3-hand configs/ext_hand_a_r.yaml
stream ext1-hand-b-r-full V3-hand configs/ext_hand_b_r.yaml
# ---- step 3: training on the delta (delta plan step 4), history only, checked on history/dev
job b2-t1 runs/brain2/t1/gates.json 60 $PY scripts/train_brain2.py --name t1 --shuffle --rank --age \
  --delta-mix 1 --epochs 3 --pick all --save-every 136 --reference runs/brain2/try5/best
job b2-t2 runs/brain2/t2/gates.json 60 $PY scripts/train_brain2.py --name t2 --shuffle --rank --age \
  --delta-only --start-from runs/brain2/try5/best --epochs 3 --pick all --save-every 68 --reference runs/brain2/try5/best
# ---- step 4: hand notes with the two brains that follow notes (try 6b, try 8), both shapes
stream ext1-hand-a-n6b-full V3-hand configs/ext_hand_a_n6b.yaml
stream ext1-hand-b-n6b-full V3-hand configs/ext_hand_b_n6b.yaml
stream ext1-hand-a-t8-full V3-hand configs/ext_hand_a_t8.yaml
stream ext1-hand-b-t8-full V3-hand configs/ext_hand_b_t8.yaml
# ---- step 5: the two brains trained on the delta, on the test weeks, no notes
if [ -f runs/brain2/t1/gates.json ]; then stream ext1-v2-t1-full V2 configs/ext_v2_t1.yaml; else log "skip ext1-v2-t1-full: t1 did not finish"; fi
if [ -f runs/brain2/t2/gates.json ]; then stream ext1-v2-t2-full V2 configs/ext_v2_t2.yaml; else log "skip ext1-v2-t2-full: t2 did not finish"; fi
# ---- step 6: both together: the better delta brain (chosen on dev) with the better note shape (chosen in step 2)
$PY scripts/night3_pick.py > "$D/pick.out" 2>&1; log "pick: $(tr '\n' ' ' < "$D/pick.out")"
BRAIN=$($PY scripts/night3_pick.py --field brain 2>/dev/null || echo none)
SHAPE=$($PY scripts/night3_pick.py --field shape 2>/dev/null || echo a)
if [ "$BRAIN" != "none" ]; then stream "ext1-hand-${SHAPE}-${BRAIN}-full" V3-hand "configs/ext_hand_${SHAPE}_${BRAIN}.yaml"; else log "skip both together: no delta brain"; fi
# ---- step 7: weekly retraining on the delta, only if it is built and its guess is committed (configs/ext_v4b_delta.yaml)
if [ -f configs/ext_v4b_delta.yaml ] && git log --oneline -1 -- configs/ext_v4b_delta.yaml | grep -q .; then
  stream ext1-v4b-delta-full V4b-replay configs/ext_v4b_delta.yaml
else log "skip ext1-v4b-delta-full: not built or not committed"; fi

# ---- step 8 (added 27 Nov 03:30, after the night): hand notes (c) = shape (a) without its two wide notes (ballast
# limit: no scope, on 250 of the 331 stream emails; EU carbon cost: 82), with the two brains that follow notes
stream ext1-hand-c-n6b-full V3-hand configs/ext_hand_c_n6b.yaml
stream ext1-hand-c-t8-full V3-hand configs/ext_hand_c_t8.yaml

# ---- step 9 (added 27 Nov, after the night; order set 27 Nov 11:55): the model on top of rules in code. First
# V4a-rules (the notebook learns the rules itself), then V3-hand-filter (hand notes (a)). Code applies the notes it
# can check (closed port, blocked customer, scrubber, age, ballast limit, a named ship), the model ranks what is left.
stream ext1-v4a-rules-r-full V4a-rules configs/ext_rules_r.yaml
stream ext1-v4a-rules-t8-full V4a-rules configs/ext_rules_t8.yaml
stream ext1-handfilter-a-r-full V3-hand-filter configs/ext_handfilter_a_r.yaml
stream ext1-handfilter-a-t8-full V3-hand-filter configs/ext_handfilter_a_t8.yaml

# ---- the morning table (no model)
$PY scripts/night3_report.py > "$D/report.txt" 2>&1; cat "$D/report.txt" | tee -a "$D/night.log"
log "=== night end"
