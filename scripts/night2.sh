#!/bin/bash
# The night of 23 to 24 Nov (docs/plans/night-23nov.md): new test-week runs with the quick fixes.
#
#   bash scripts/night2.sh            start it; it goes on in the background, also when the terminal closes
#   bash scripts/night2.sh --inner    the same in the foreground, for a terminal you keep open. Never as a Claude
#                                     background task: when that task or session ends, the night ends with it.
#   tail -f runs/night2/night.log     watch it
#
# Every model job runs through scripts/guard.py, one at a time (CLAUDE.md, memory rules). A step that is done is
# skipped, so the night can be started again. A step the guard stopped for memory is NOT started again (rule).
# No new step starts later than NIGHT2_HOURS (default 11) hours after the start.
set -uo pipefail
cd "$(dirname "$0")/.."
D=runs/night2
mkdir -p "$D" results

if [ "${1:-}" != "--inner" ]; then
  nohup bash scripts/night2.sh --inner > /dev/null 2>&1 &
  echo "The night is started (pid $!). Watch it: tail -f $(pwd)/$D/night.log"
  exit 0
fi

PY=.venv/bin/python
export PYTHONPATH=src HF_HUB_OFFLINE=1
LOCK=/Users/ammaridriz/argo/runs/night/model.lock
[ -d "$(dirname "$LOCK")" ] || LOCK="$D/model.lock"
NEED_GB="${NIGHT2_NEED_GB:-6.5}"
DEADLINE=$(( $(date +%s) + ${NIGHT2_HOURS:-11} * 3600 ))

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

# ---- step 1: try 6b with the note rule, on old emails
job n2-gates-try6b results/night2_gates_try6b.json 240 $PY scripts/obey_rule.py --adapter runs/brain2/try6b/best --name try6b
# ---- step 2: test weeks, + notebook (try 6b, note rule)
stream ext1-v4a-n6b-full V4a configs/ext_n6b.yaml
# ---- step 3: test weeks, + weekly retraining (every surprise 10 times)
stream ext1-v4b-replay-s10-full V4b-replay configs/ext_s10.yaml
# ---- step 4: train try 8, then check it like try 6b
job b2-try8 runs/brain2/try8/gates.json 60 $PY scripts/train_brain2.py --name try8 --shuffle --rank --notebook \
  --augment 900 --oversample-fake 2 --mix near --note-rule --notebook-last --age --exceptions 3 --pick r1r2 --obey-n 150
[ -f runs/brain2/try8/gates.json ] && cp runs/brain2/try8/gates.json results/brain2_try8_gates.json
[ -f runs/brain2/try8/gates.json ] && job n2-gates-try8 results/night2_gates_try8.json 60 $PY scripts/obey_rule.py \
  --adapter runs/brain2/try8/best --name try8 --notebook-last --age
# ---- the choice between the two notebook models, on old emails only
$PY scripts/night2_pick.py > "$D/pick.out" 2>&1; log "pick: $(tail -1 "$D/pick.out")"
BETTER=$($PY scripts/night2_pick.py --field better 2>/dev/null || echo try6b)
TRY8_OK=$($PY scripts/night2_pick.py --field try8_stream 2>/dev/null || echo no)
[ "$BETTER" = "try8" ] && NB=t8 || NB=n6b
# ---- step 5: test weeks, + notebook (try 8), only if it passes its checks
if [ "$TRY8_OK" = "yes" ]; then stream ext1-v4a-t8-full V4a configs/ext_t8.yaml; else log "skip ext1-v4a-t8-full: try 8 did not pass the table test and the note test"; fi
# ---- step 6: test weeks, both together (the better notebook model, every surprise 10 times)
stream ext1-v4c-n-s10-full V4c "configs/ext_${NB}_s10.yaml"
# ---- step 7: the second world
stream "seed2-v4a-${NB}-full" V4a "configs/seed2_${NB}.yaml"
stream seed2-v4b-replay-s10-full V4b-replay configs/seed2_s10.yaml

$PY scripts/night2_report.py > "$D/report.txt" 2>&1; cat "$D/report.txt" | tee -a "$D/night.log"
log "=== night end"
