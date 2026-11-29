#!/bin/bash
# The fresh-start night (docs/plans/fresh-start-27nov.md; build design docs/plans/fresh-build-design.md, section 5).
#
#   bash scripts/fresh_night.sh            start it; it goes on in the background, also when the terminal closes
#   bash scripts/fresh_night.sh --inner    the same in the foreground, for a terminal you keep open. Never as a
#                                          Claude background task: when that task or session ends, the night ends.
#   FRESH_PLAN_ONLY=1 bash scripts/fresh_night.sh     print the steps and stop. Nothing runs.
#   FRESH_FAKE=1 FRESH_HOURS=2 bash scripts/fresh_night.sh --inner
#                                          the dry run: every step with the fake model, into results/fresh-dry/
#   tail -f runs/fresh-night/night.log     watch it       cat runs/fresh-night/STATUS.md     one line per step
#
# What the night does, in order (design 5.3): pre-flight, smoke step, the gate loop (untrained test, up to three
# practice rounds with gates A, B, C), choose, the learning runs, solution 2, the bonus runs, the report.
#
# The night must give results when nobody is awake. So:
#   - Only a failed pre-flight and a failed smoke step stop it (a person is still there then).
#   - Every other step has a time limit. A step that is too slow is stopped and the night goes on.
#   - A step that crashes runs once more, then it is skipped. A step the memory guard or macOS stopped for memory
#     (exit 137 or 247) is never started again with the same settings: it runs once more with a new id "<id>b" and
#     smaller settings. (Only the smoke step is tried again as it is at a new start: a person is there then.)
#   - No step starts after the deadline (FRESH_HOURS minus 20 minutes). The last 20 minutes belong to the report.
#   - The report is always written, also when the script gets a stop signal (trap).
#   - A new start after a hard kill of this script (kill -9) first stops the step that was left running.
#   - A step that is done is skipped, so the night can be started again. The gate loop runs again at a new start
#     when the earlier start did not get through it (a crash, a time limit, a stop) and the mode is not full.
#
# Env switches (design 5.1): FRESH_HOURS (10), FRESH_GATE_HOURS (4), FRESH_NEED_GB (5.0), FRESH_FAKE,
# FRESH_PLAN_ONLY, FRESH_TIER (full), FRESH_PRACTICE_CASES, FRESH_HEARTBEAT_SEC (300), FRESH_NIGHT_DIR,
# FRESH_RESULTS, FRESH_RUNS, FRESH_REDO_GATES=1 (a new start runs the gate loop again, also when the earlier start
# got through it). Dry-run switches (5.6, only with FRESH_FAKE=1): FRESH_FAKE_UNTRAINED,
# FRESH_FAKE_GATES, FRESH_FAKE_TIMEOUT, FRESH_FAKE_KILL, FRESH_FAKE_CRASH, FRESH_FAKE_DEADLINE, FRESH_FAKE_BUDGET,
# and more for the tests: FRESH_FAKE_SLOW=<step>[:seconds] (the step sleeps first), FRESH_FAKE_GUARD=1 (the dry
# step also runs through scripts/guard.py, with a lock in the night folder), FRESH_FAKE_KILL=<step>:247 (the kill
# with the exit code of a macOS memory kill), FRESH_FAKE_SMOKE=1 (the smoke step runs, with a fake command that
# writes a smoke.json; "smoke" can then be named in the other switches).
# FRESH_FAKE_PREFLIGHT=fail (the pre-flight fails: the night must stop at once, with a report).
#
# Written for the bash 3.2 of macOS. No `set -e`: no single step may end the night.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
REPO=$(pwd)
PY=$REPO/.venv/bin/python

# ---------------------------------------------------------------------------------- constants and folders (5.1)
FAKE=""
case "${FRESH_FAKE:-}" in
  "") ;;
  1) FAKE=1 ;;
  *) # any other value would silently be a REAL night with the real model and the real folders
    echo "fresh_night: FRESH_FAKE=${FRESH_FAKE} is not understood. Use FRESH_FAKE=1 (dry run) or leave it unset (real night). Stopped." >&2
    exit 2
    ;;
esac
# real_path PATH: the path made absolute, with every symlink and ".." followed (a relative path starts at the repo).
real_path() { "$PY" -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$1" 2> /dev/null || echo "$1"; }
if [ -n "$FAKE" ]; then
  PRE="dry-"
  FAKE_FLAG="--fake"
  D=$(real_path "${FRESH_NIGHT_DIR:-$REPO/runs/fresh-night-dry}")
  R=$(real_path "${FRESH_RESULTS:-$REPO/results/fresh-dry}")
  # A dry run must never load a model or train. Every child reads this switch (argo.fresh: make_score_model,
  # make_trainer), also scripts/run.py, which has no --fake flag.
  export ARGO_FRESH_FAKE=1
  if [ "$("$PY" -c 'import os; print(os.environ.get("ARGO_FRESH_FAKE", ""))' 2> /dev/null)" != "1" ]; then
    echo "fresh_night: cannot hand ARGO_FRESH_FAKE=1 to the steps. A dry run could load a model. Stopped." >&2
    exit 2
  fi
  # The real folders are compared as real paths, so a relative path, a ".." or a symlink does not get through.
  case "$D/" in "$(real_path "$REPO/runs/fresh-night")/"*) echo "fresh_night: a dry run must not use the real night folder $D. Stopped." >&2; exit 2 ;; esac
  case "$R/" in "$(real_path "$REPO/results/fresh")/"*) echo "fresh_night: a dry run must not use the real results folder $R. Stopped." >&2; exit 2 ;; esac
else
  PRE=""
  FAKE_FLAG=""
  D=$(real_path "${FRESH_NIGHT_DIR:-$REPO/runs/fresh-night}")
  R=$(real_path "${FRESH_RESULTS:-$REPO/results/fresh}")
  if [ -n "${ARGO_FRESH_FAKE:-}" ]; then
    echo "fresh_night: ARGO_FRESH_FAKE is set, but FRESH_FAKE=1 is not. That would be a real night with the fake" >&2
    echo "model: its numbers would look real. Run 'unset ARGO_FRESH_FAKE' (real night) or set FRESH_FAKE=1 (dry run)." >&2
    exit 2
  fi
fi
RUNS=$(real_path "${FRESH_RUNS:-$REPO/runs}")
export FRESH_NIGHT_DIR="$D" FRESH_RESULTS="$R" FRESH_RUNS="$RUNS" PYTHONPATH=src HF_HUB_OFFLINE=1
CFG=configs/fresh_look.yaml
TIER=${FRESH_TIER:-full}
NEED_GB=${FRESH_NEED_GB:-5.0}
HB_SEC=${FRESH_HEARTBEAT_SEC:-300}
PN=${FRESH_PRACTICE_CASES:-}
LOCK=/Users/ammaridriz/argo/runs/night/model.lock # the laptop's shared lock (one model at a time)
[ -d "$(dirname "$LOCK")" ] || LOCK="$D/model.lock"
[ -n "$FAKE" ] && LOCK="$D/model.lock" # a dry run never touches the shared lock

# ---------------------------------------------------------------------------------- plan only: before the restart
if [ "${FRESH_PLAN_ONLY:-}" = "1" ]; then
  echo "Plan only. Nothing runs. Night folder: $D   results: $R   runs: $RUNS"
  echo "Steps in run order (name, time limit in minutes, what it is):"
  "$PY" scripts/fresh_nightlib.py steps --prefix "$PRE"
  exit 0
fi

# running_already: the pid file names a living night script. A pid that now belongs to another program (after a
# hard kill or a restart of the Mac) does not count, so an old pid file can never block a new start.
running_already() {
  local pid
  [ -f "$D/running.pid" ] || return 1
  pid=$(cat "$D/running.pid" 2> /dev/null)
  [ -n "$pid" ] && kill -0 "$pid" 2> /dev/null && ps -p "$pid" -o command= 2> /dev/null | grep -q "fresh_night\.sh"
}

if [ "${1:-}" != "--inner" ]; then
  if running_already; then
    echo "A night is running already (pid $(cat "$D/running.pid")). Nothing started."
    exit 1
  fi
  mkdir -p "$D"
  nohup "$BASH" scripts/fresh_night.sh --inner > /dev/null 2>&1 &
  echo "The night is started (pid $!). Watch it: tail -f $D/night.log   and: cat $D/STATUS.md"
  echo "Stay until STATUS.md shows 'preflight | done' and 'smoke | done' (about 25 minutes)."
  echo "Only these two steps can stop the night. After them it goes on alone."
  exit 0
fi

# ================================================================================== the night itself (--inner)
mkdir -p "$D/half" "$D/old" "$R" "$RUNS"

log() { echo "$(date '+%d %b %H:%M:%S') $*" | tee -a "$D/night.log"; }
lib() { "$PY" scripts/fresh_nightlib.py "$@"; }
free_gb() { "$PY" -c "import psutil; print(round(psutil.virtual_memory().available / 1024**3, 1))"; }
# hours_sec TEXT DEFAULT: hours as whole seconds; a bad value gives the default.
hours_sec() { awk -v h="$1" -v d="$2" 'BEGIN { if (h ~ /^[0-9]+(\.[0-9]+)?$/ && h + 0 > 0) printf "%d", h * 3600; else printf "%d", d * 3600 }'; }
# status NAME STATE [MINUTES] [NOTE]: one line into STATUS.md (the library adds the main number of the step).
status() {
  if [ -n "${4:-}" ]; then lib status "$1" "$2" "${3:-0}" --note "$4"; else lib status "$1" "$2" "${3:-0}"; fi > /dev/null 2>> "$D/night.log"
  log "status: $1: $2"
}
skip() { status "$1" "skipped ($2)"; }
# skip_dep NAME WHY: a step that cannot run because an earlier step did not finish. When the step itself is cut
# or the time of the night is over, that is the reason that is written.
skip_dep() {
  if [ "$(lib is-cut "$1" 2> /dev/null)" = "yes" ]; then
    status "$1" "cut (the night is too short for it, see plan.json)"
  elif past_deadline; then
    skip "$1" "time limit of the night"
  else
    skip "$1" "$2"
  fi
}
# cfg_get CONFIG KEY DEFAULT: one number of a config file, e.g. cfg_get configs/fresh_look.yaml fresh.practice.cases 6000
cfg_get() {
  "$PY" -c '
import sys
from argo.config import load_config
v = load_config(sys.argv[1])
for k in sys.argv[2].split("."):
    v = v[k]
print(int(v))' "$1" "$2" 2> /dev/null || echo "$3"
}

if running_already; then
  log "a night is running already (pid $(cat "$D/running.pid")). Nothing started."
  exit 1
fi
echo $$ > "$D/running.pid"

# H6, a new start after a hard kill of the night script (kill -9: the trap did not run): the step it was running
# may live on. It is stopped first, so it cannot write into the run folder of this start or hold the model.
ORPHAN=$(lib stop-orphan 2>> "$D/night.log")
if [ -n "$ORPHAN" ]; then
  echo "$(date '+%d %b %H:%M:%S') new start: $ORPHAN of the earlier start was still running (the night was killed hard). It is stopped." >> "$D/night.log"
  lib status "$ORPHAN" "failed (the night was killed while this step ran)" 0 \
    --note "it was still running at the new start and was stopped; this start runs it again" > /dev/null 2>> "$D/night.log"
fi

START=$(date +%s)
HOURS=${FRESH_HOURS:-10}
GATE_HOURS=${FRESH_GATE_HOURS:-4}
DEADLINE=$((START + $(hours_sec "$HOURS" 10) - 1200)) # the last 20 minutes belong to the report (5.5)
GATE_END=$((START + $(hours_sec "$GATE_HOURS" 4)))    # the budget of the gate loop (5.4)
JOB_END=$DEADLINE                                     # a step is stopped at this time at the latest
DEADLINE_FORCED=""                                    # dry run: FRESH_FAKE_DEADLINE was reached
STEP_PID=""                                           # the step runner that is running now
STEP_NAME=""
STEP_T0=$START
JOB_VARIANT="" # set before the changed second try after a guard kill; goes into the status line
NO_RETRY=""    # set for the smoke step: a failed smoke stops the night, it is not tried again
REPORT_RAN=""
FINISHING=""
GOT_SIGNAL="" # a stop signal came while the report was written (the report is finished first)
HB_PID=""
BATTERY_PID=""

# ---------------------------------------------------------------------------------- the report (step 10, H4)
# rpart NAME CMD...: one report script, at most 10 minutes, never stops the night.
rpart() {
  local name=$1
  shift
  "$PY" scripts/fresh_step.py --name "report-$name" --max-sec 600 --out "$D/report.out" -- "$@" > /dev/null 2>&1 ||
    log "report: part $name did not finish (exit $?). Going on."
}

# finished_run ID: prints the id that has a done.json: ID, or its changed second try IDb. Nothing when neither.
finished_run() {
  if [ -e "$RUNS/$1/done.json" ]; then
    echo "$1"
  elif [ -e "$RUNS/${1}b/done.json" ]; then
    echo "${1}b"
  fi
}

# report_ensure: the last safety. When no REPORT.md is there, the fallback report is written from STATUS.md; when
# that fails too, the report of the earlier start is put back.
report_ensure() {
  if [ ! -e "$R/REPORT.md" ]; then
    log "report: no REPORT.md is there. Writing the fallback report from STATUS.md."
    lib fallback-report --force >> "$D/night.log" 2>&1
  fi
  if [ ! -e "$R/REPORT.md" ] && [ -e "$R/REPORT.prev.md" ]; then cp "$R/REPORT.prev.md" "$R/REPORT.md"; fi
}

report_step() {
  # A stop signal from here on must not end the script: the old report is put aside below, so stopping in the
  # middle would leave no report at all. The signal is only noted; the script ends with 143 after the report.
  trap 'GOT_SIGNAL=1' TERM INT HUP
  [ -n "$REPORT_RAN" ] && return 0
  REPORT_RAN=1
  local t0 id run
  t0=$(date +%s)
  log "report: scores, funnel, figures, REPORT.md"
  # An old report is put aside first, so a report that is there afterwards is from this start.
  [ -e "$R/REPORT.md" ] && mv -f "$R/REPORT.md" "$R/REPORT.prev.md"
  rpart scores "$PY" scripts/fresh_scores.py
  for id in r4-ext1 r1-ext1 r4file-ext1 r3-ext1 r5-ext1 r2-ext1 noteout-ext1 wrongnote-ext1 r4-seed2; do
    run=$(finished_run "${PRE}fresh-$id-1")
    [ -n "$run" ] && rpart "funnel-$run" "$PY" scripts/fresh_funnel.py --run "$run"
  done
  rpart figures "$PY" scripts/fresh_figures.py
  rpart report "$PY" scripts/fresh_report.py
  report_ensure
  status report "$([ -e "$R/REPORT.md" ] && echo done || echo failed)" $((($(date +%s) - t0) / 60))
  # Once more, so the report also lists its own step (a fallback report is left as it is).
  if [ -e "$R/REPORT.md" ] && ! grep -q "fallback report" "$R/REPORT.md"; then rpart report "$PY" scripts/fresh_report.py; fi
  report_ensure
  log "report: $([ -e "$R/REPORT.md" ] && echo "$R/REPORT.md" || echo "NO REPORT could be written, see $D/report.out")"
}

# finish: runs at every end of the script (normal end, exit, TERM, INT, HUP). It writes the report once.
finish() {
  local code=$?
  [ -n "$FINISHING" ] && return
  FINISHING=1
  trap 'GOT_SIGNAL=1' TERM INT HUP # a second signal must not stop the report
  if [ -n "$STEP_PID" ]; then
    kill "$STEP_PID" 2> /dev/null # the step runner stops the step and everything it started
    wait "$STEP_PID" 2> /dev/null
    printf '%s\t%s\t%s\t%s min\n' "$(date '+%d %b %H:%M')" "$STEP_NAME" "stopped by a signal" $((($(date +%s) - STEP_T0) / 60)) >> "$D/state.tsv"
    status "$STEP_NAME" "failed (the night got a stop signal while this step ran)" $((($(date +%s) - STEP_T0) / 60)) \
      "stopped with the night; a new start of the night runs it again"
    STEP_PID=""
    rm -f "$D/step.pid"
  fi
  [ "$code" -ne 0 ] && log "!!! the night ends early (exit code $code). Writing the report."
  report_step
  report_ensure # also when the report step was cut off in the middle
  [ "$code" -eq 0 ] && [ -n "$GOT_SIGNAL" ] && code=143
  [ -n "$HB_PID" ] && kill "$HB_PID" 2> /dev/null
  [ -n "$BATTERY_PID" ] && kill "$BATTERY_PID" 2> /dev/null
  : > "$D/current_step"
  lib heartbeat > /dev/null 2>&1
  rm -f "$D/running.pid"
  log "=== night end (exit code $code)"
  exit "$code"
}
trap finish EXIT
trap 'exit 143' TERM INT HUP

# ---------------------------------------------------------------------------------- helpers that run all night
if [ -z "$FAKE" ]; then
  caffeinate -dimsu -w $$ > /dev/null 2>&1 &
  pgrep -f scripts/battery_pause.py > /dev/null || {
    nohup "$PY" scripts/battery_pause.py > "$D/battery.out" 2>&1 &
    BATTERY_PID=$!
  }
fi
: > "$D/current_step"
(
  s=""
  trap 'kill "$s" 2> /dev/null; exit 0' TERM
  while kill -0 $$ 2> /dev/null; do # $$ is the night script: when it is gone (also by kill -9), the loop ends
    "$PY" scripts/fresh_nightlib.py heartbeat
    sleep "$HB_SEC" &
    s=$!
    wait "$s"
  done
) > /dev/null 2>&1 &
HB_PID=$!

log "=== night start$([ -n "$FAKE" ] && echo ' (DRY RUN: fake model, no training, ARGO_FRESH_FAKE=1)'). $HOURS hours, gate loop $GATE_HOURS hours, tier $TIER."
log "folders: night $D, results $R, runs $RUNS"
if [ -z "$FAKE" ]; then
  log "free memory $(free_gb) GB, need $NEED_GB. $(pmset -g batt | tail -1 | cut -c1-70)"
  pmset -g batt | grep -q "AC Power" || log "!!! ON BATTERY. Plug in the charger. Jobs pause at 3% battery."
fi

# H6, a new start: steps that timed out or crashed before get one new try. Guard kills stay (never the same
# settings after a kill).
MOVED_LOOP_MARK="" # a marker of a gate-loop step was moved: the gate loop of the earlier start did not get through
for f in "$D"/*.timeout "$D"/*.failed; do
  [ -e "$f" ] || continue
  case "$(basename "$f")" in *fresh-gate[abc]-ext1-* | *fresh-practice-ext1-*) MOVED_LOOP_MARK=1 ;; esac
  mv -f "$f" "$D/old/$(basename "$f")-$(date +%d%H%M%S)"
  log "new start: $(basename "$f") of the earlier start is moved to old/ (that step gets one new try)"
done

# ---------------------------------------------------------------------------------- job: one step (5.2, 5.7)
past_deadline() { [ -n "$DEADLINE_FORCED" ] || [ "$(date +%s)" -ge "$DEADLINE" ]; }

# wait_mem MINUTES: wait until NEED_GB is free. 1 = still not free after that time (or the deadline came).
wait_mem() {
  local left=$1 f
  while :; do
    f=$(free_gb)
    if "$PY" -c "import sys; sys.exit(0 if $f >= $NEED_GB else 1)"; then return 0; fi
    if [ "$left" -le 0 ] || past_deadline; then
      log "still only $f GB free (need $NEED_GB)"
      return 1
    fi
    [ $((left % 10)) -eq 0 ] && log "waiting for memory: $f GB free, need $NEED_GB ($left min left). Close Chrome and other apps."
    sleep 60
    left=$((left - 1))
  done
}

# move_half NAME: a run folder without done.json is half written. It is moved away, the step starts from zero
# (an interrupted learning run starts again from week 1, D21).
move_half() {
  if [ -d "$RUNS/$1" ] && [ ! -e "$RUNS/$1/done.json" ]; then
    mv "$RUNS/$1" "$D/half/$1-$(date +%d%H%M%S)-$RANDOM" && log "moved the half-written $RUNS/$1 to $D/half/"
  fi
}

# fake_match SWITCH_VALUE NAME: the dry-run switches name a step without the "dry-" in front.
fake_match() { [ -n "$FAKE" ] && [ -n "$1" ] && [ "$1" = "${2#dry-}" ]; }

# one_try NAME MAX_MIN CMD...: runs the command once through the step runner (the watchdog) and, in a real night,
# through the memory guard. Returns the exit code: 0, 124 (time limit), 137 (guard kill), 247 (macOS killed the
# job for memory; scripts/guard.py passes that on as exit -9) or the command's own.
one_try() {
  local name=$1 max_min=$2
  shift 2
  local now sec left code crash n secs kill_code
  local cmd=("$@")
  local wrap=()
  now=$(date +%s)
  sec=$((max_min * 60))
  left=$((JOB_END - now))
  [ "$left" -lt "$sec" ] && sec=$left
  if [ -n "$FAKE" ]; then # the forced branches of the dry run (5.6)
    crash=${FRESH_FAKE_CRASH:-}
    n=1
    case "$crash" in *:*) n=${crash##*:} ;; esac
    if fake_match "${crash%%:*}" "$name" && [ "$(cat "$D/$name.crashes" 2> /dev/null || echo 0)" -lt "$n" ]; then
      echo $(($(cat "$D/$name.crashes" 2> /dev/null || echo 0) + 1)) > "$D/$name.crashes"
      cmd=("$PY" -c "import sys; print('dry run: forced crash (FRESH_FAKE_CRASH)'); sys.exit(1)")
    fi
    kill_code=137
    case "${FRESH_FAKE_KILL:-}" in *:247) kill_code=247 ;; esac
    if fake_match "${FRESH_FAKE_KILL%%:*}" "$name"; then
      cmd=("$PY" -c "import sys; print('dry run: forced memory kill (FRESH_FAKE_KILL)'); sys.exit($kill_code)")
    fi
    if fake_match "${FRESH_FAKE_TIMEOUT:-}" "$name"; then
      cmd=(sleep 30)
      sec=1
    fi
    secs=${FRESH_FAKE_SLOW:-}
    if fake_match "${secs%%:*}" "$name"; then
      case "$secs" in *:*) secs=${secs##*:} ;; *) secs=30 ;; esac
      cmd=(sh -c 'sleep "$0"; exec "$@"' "$secs" "${cmd[@]}")
    fi
  fi
  if [ -z "$FAKE" ] || [ "${FRESH_FAKE_GUARD:-}" = "1" ]; then
    wrap=("$PY" scripts/guard.py --max-gb 8 --min-free-gb 1.5 --lock "$LOCK" --log "$D/guard.log" --name "$name" -- env PYTHONPATH=src HF_HUB_OFFLINE=1)
  fi
  STEP_NAME=$name
  STEP_T0=$now
  printf '%s\n%s\n' "$name" "$now" > "$D/current_step"
  lib heartbeat > /dev/null 2>&1
  # In the background with `wait`, so a stop signal to this script is handled at once (the trap) and not only
  # when the step ends.
  "$PY" scripts/fresh_step.py --name "$name" --max-sec "$sec" --out "$D/$name.out" --timeout-file "$D/$name.timeout" \
    -- ${wrap[@]+"${wrap[@]}"} "${cmd[@]}" >> "$D/night.log" 2>&1 &
  STEP_PID=$!
  printf '%s\n%s\n' "$STEP_PID" "$name" > "$D/step.pid" # for a new start after a hard kill (stop-orphan)
  wait "$STEP_PID"
  code=$?
  STEP_PID=""
  rm -f "$D/step.pid"
  : > "$D/current_step"
  return "$code"
}

# job NAME DONE_FILE MAX_MIN CMD...: one step with every safety. Every CMD starts with $PY.
# Returns 0 (done now or before), 124 (time limit), 137 (memory kill, now or before), 1 (failed, skipped or cut).
# Every call site goes on whatever it returns.
job() {
  local name=$1 done_file=$2 max_min=$3
  shift 3
  local try code=1 t0 min state="" note="" variant=$JOB_VARIANT
  JOB_VARIANT=""
  if [ -e "$done_file" ]; then
    status "$name" "skipped (done)"
    return 0
  fi
  if [ -e "$D/$name.killed" ]; then
    skip "$name" "the memory guard stopped it before; never again with the same settings"
    return 137
  fi
  if [ -e "$D/$name.timeout" ]; then
    skip "$name" "it ran into its time limit before"
    return 124
  fi
  if [ -e "$D/$name.failed" ]; then
    skip "$name" "it crashed twice before"
    return 1
  fi
  if [ "$(lib is-cut "$name" 2> /dev/null)" = "yes" ]; then
    status "$name" "cut (the night is too short for it, see plan.json)"
    return 1
  fi
  fake_match "${FRESH_FAKE_DEADLINE:-}" "$name" && DEADLINE_FORCED=1
  if past_deadline; then
    skip "$name" "time limit of the night"
    return 1
  fi
  if [ -z "$FAKE" ] && ! wait_mem 60; then
    skip "$name" "not enough free memory"
    return 1
  fi
  move_half "$name"
  t0=$(date +%s)
  for try in 1 2; do
    log "start $name$([ "$try" -eq 2 ] && echo ' (second try)')$([ -n "$variant" ] && echo " (changed settings: $variant)")"
    one_try "$name" "$max_min" "$@"
    code=$?
    if [ "$code" -eq 0 ] && [ ! -e "$done_file" ]; then
      log "$name ended with exit 0 but wrote no $done_file: counted as a crash"
      code=1
    fi
    printf '%s\t%s\t%s\t%s min\n' "$(date '+%d %b %H:%M')" "$name" "exit $code" $((($(date +%s) - t0) / 60)) >> "$D/state.tsv"
    log "end $name: exit $code"
    case "$code" in
      0)
        state=$([ "$try" -eq 2 ] && echo retried || echo done)
        break
        ;;
      124) # the watchdog stopped it: no second try in the same night
        state=timeout
        [ -e "$D/$name.timeout" ] || echo "$name: stopped by the time limit" > "$D/$name.timeout"
        break
        ;;
      137 | 247) # the memory guard (137) or macOS itself (247) stopped it: never the same settings again
        state=killed
        touch "$D/$name.killed"
        code=137 # one code for the callers: they start the changed second try
        break
        ;;
      *) # a crash: once more, then give up
        state=failed
        if [ "$try" -eq 1 ] && [ -z "$NO_RETRY" ]; then
          move_half "$name"
          continue
        fi
        touch "$D/$name.failed"
        break
        ;;
    esac
  done
  min=$((($(date +%s) - t0) / 60))
  # A learning run: its main number is delta right and safe broken of the test weeks (from the score script,
  # which reads the run's own log; no model).
  if [ "$code" -eq 0 ] && [ "$done_file" = "$RUNS/$name/done.json" ] && [ -e "$RUNS/$name/log.jsonl" ]; then
    note=$("$PY" scripts/fresh_scores.py --note "$name" 2> /dev/null | head -1)
  fi
  [ -n "$variant" ] && state="$state (changed second try after a guard kill: $variant)"
  status "$name" "$state" "$min" "$note"
  [ "$code" -eq 0 ] || [ "$code" -eq 124 ] || [ "$code" -eq 137 ] || code=1
  return "$code"
}

passed() { [ "$(lib passed "$1" 2> /dev/null)" = "yes" ]; }
chosen() { lib chosen "$1" 2> /dev/null; }

# practice ID MAX CASES ARGS...: one practice round. CASES is the number of cases ("" = the config's own).
# After a guard kill it runs once more as IDb with half the cases. Sets PRACTICE_ID to the id that finished
# ("" when none did).
practice() {
  local id=$1 max=$2 n=$3
  shift 3
  local key half
  local cases=()
  [ -n "$n" ] && cases=(--cases "$n")
  PRACTICE_ID=""
  job "$id" "$RUNS/$id/done.json" "$max" "$PY" scripts/fresh_practice.py $FAKE_FLAG --run-id "$id" "$@" ${cases[@]+"${cases[@]}"}
  if [ $? -eq 137 ]; then
    if [ -z "$n" ]; then
      key=fresh.practice.cases
      case " $* " in *" --solution 2 "*) key=fresh.practice.s2_cases ;; *" --resume "*) key=fresh.practice.extra_cases ;; esac
      n=$(cfg_get "$CFG" "$key" 2000)
    fi
    half=$((n / 2))
    JOB_VARIANT="--cases $half"
    job "${id}b" "$RUNS/${id}b/done.json" "$max" "$PY" scripts/fresh_practice.py $FAKE_FLAG --run-id "${id}b" "$@" --cases "$half"
  fi
  PRACTICE_ID=$(finished_run "$id")
}

# gate ID MAX ARGS...: one gate. It writes its result file also when the gate is not passed.
gate() {
  local id=$1 max=$2
  shift 2
  job "$id" "$R/gates/$id/done.json" "$max" "$PY" scripts/fresh_gate.py $FAKE_FLAG --run-id "$id" "$@"
}

# gate_b ROUND ADAPTER: gate B. After a guard kill once more as IDb without the prompt log. Sets GATEB_ID to the
# id whose thresholds the next steps use.
gate_b() {
  local r=$1 adapter=$2
  local id="${PRE}fresh-gateb-ext1-$r"
  GATEB_ID=$id
  gate "$id" 45 --gate B --round "$r" --adapter "$adapter" --config configs/fresh_gateb.yaml
  if [ $? -eq 137 ]; then
    JOB_VARIANT="--set fresh.log_prompts=false"
    gate "${id}b" 45 --gate B --round "$r" --adapter "$adapter" --config configs/fresh_gateb.yaml --set fresh.log_prompts=false
  fi
  if [ ! -e "$R/gates/$id/done.json" ] && [ -e "$R/gates/${id}b/done.json" ]; then GATEB_ID="${id}b"; fi
}

# run_one ID SYSTEM CONFIG MAX [--set ...]: one learning run on the test weeks. After a guard kill it runs once
# more as IDb with smaller settings (a run with weekly training: half the cases per week and a smaller grid; a
# run without training: a smaller grid and no prompt log).
run_one() {
  local id=$1 system=$2 config=$3 max=$4
  shift 4
  local half
  local extra=()
  job "$id" "$RUNS/$id/done.json" "$max" "$PY" scripts/run.py --system "$system" --tier "$TIER" --run-id "$id" \
    --config "$config" --runs-dir "$RUNS" "$@"
  if [ $? -eq 137 ]; then
    case "$system" in
      F-R3 | F-R4 | F-R5)
        half=$(($(cfg_get "$config" fresh.weekly.max_cases 600) / 2))
        extra=(--set "fresh.weekly.max_cases=$half" --set fresh.grid.per_kind=8)
        ;;
      *) extra=(--set fresh.grid.per_kind=8 --set fresh.log_prompts=false) ;;
    esac
    JOB_VARIANT="${extra[*]}"
    job "${id}b" "$RUNS/${id}b/done.json" "$max" "$PY" scripts/run.py --system "$system" --tier "$TIER" --run-id "${id}b" \
      --config "$config" --runs-dir "$RUNS" "$@" "${extra[@]}"
  fi
}

# ================================================================================== step 0: pre-flight (H1)
T0=$(date +%s)
if [ -n "$FAKE" ]; then
  PRE_ARGS=(--dry --night-dir "$D")
  # FRESH_FAKE_PREFLIGHT=fail: the disk check asks for more space than any disk has, so the pre-flight really fails.
  [ "${FRESH_FAKE_PREFLIGHT:-}" = "fail" ] && PRE_ARGS+=(--need-disk-gb 100000000)
  "$PY" scripts/fresh_preflight.py "${PRE_ARGS[@]}" > "$D/preflight.out" 2>&1
else
  "$PY" scripts/fresh_step.py --name preflight --max-sec 1200 --out "$D/preflight.out" \
    -- "$PY" scripts/fresh_preflight.py --night-dir "$D" --lock "$LOCK" --need-gb "$NEED_GB" >> "$D/night.log" 2>&1
fi
CODE=$?
if [ "$CODE" -ne 0 ]; then
  FAILS=$(grep '^FAIL' "$D/preflight.txt" 2> /dev/null | tr '\n' ' ')
  status preflight failed $((($(date +%s) - T0) / 60)) "${FAILS:-the pre-flight did not finish (exit $CODE), see $D/preflight.out}"
  log "!!! PRE-FLIGHT FAILED. The night stops here. ${FAILS:-See $D/preflight.out}"
  exit 2
fi
status preflight done $((($(date +%s) - T0) / 60))

# ================================================================================== step 1: smoke (H5) and the plan
smoke_ok() { "$PY" -c 'import json, sys; sys.exit(0 if json.load(open(sys.argv[1])).get("failed") is None else 1)' "$D/smoke.json" 2> /dev/null; }

if [ -n "$FAKE" ] && [ "${FRESH_FAKE_SMOKE:-}" != "1" ]; then
  skip smoke "dry run: the smoke step needs the real model"
else
  if [ -e "$D/smoke.json" ] && ! smoke_ok; then mv -f "$D/smoke.json" "$D/old/smoke.json-$(date +%d%H%M%S)"; fi
  # The smoke step has no smaller second try, and a person is there when it runs. So a memory kill of an earlier
  # start does not block it: the person closed other apps and started again, the same settings are tried again.
  if [ -e "$D/smoke.killed" ]; then
    mv -f "$D/smoke.killed" "$D/old/smoke.killed-$(date +%d%H%M%S)"
    log "new start: smoke.killed of the earlier start is moved to old/ (the smoke step is tried again)"
  fi
  SMOKE_CMD=("$PY" scripts/fresh_smoke.py --out "$D/smoke.json")
  if [ -n "$FAKE" ]; then # the dry smoke step (FRESH_FAKE_SMOKE=1): no model, only a smoke.json with fast speeds
    SMOKE_CMD=("$PY" -c 'import json, sys
speeds = {"sec_per_question": 0.01, "questions_per_email": 2.0, "sec_per_train_step": 0.01, "sec_model_load": 0.1, "failed": None}
open(sys.argv[1], "w").write(json.dumps(speeds))' "$D/smoke.json")
  fi
  NO_RETRY=1
  job smoke "$D/smoke.json" 20 "${SMOKE_CMD[@]}"
  SMOKE_CODE=$?
  NO_RETRY=""
  if ! smoke_ok; then
    case "$SMOKE_CODE" in
      137) SMOKE_WHY="memory: the memory guard or macOS stopped it. Close Chrome and other apps, then start the night again (the smoke step is tried again). See $D/guard.log and $D/smoke.out" ;;
      124) SMOKE_WHY="time: it ran into its time limit of 20 minutes. See $D/smoke.out. A new start tries it again" ;;
      *) SMOKE_WHY="it crashed, did not start, or one of its checks failed. See $D/smoke.out, $D/smoke.json and the smoke line in $D/STATUS.md. A new start tries it again" ;;
    esac
    log "!!! THE SMOKE STEP FAILED. The night stops here. Reason: $SMOKE_WHY."
    exit 3
  fi
fi

# A new start: does the gate loop run (again)? It is skipped only when an earlier start got through it. With mode
# full it is always over. With mode limited it runs again when the earlier loop was cut short (a step of it
# crashed, ran into a time limit or was stopped: gateloop.open, or a marker of it was moved to old/ above), or
# when FRESH_REDO_GATES=1. Steps of the loop that are done are skipped by their done files, so this costs little.
GATE_LOOP=run
if [ -e "$R/chosen.json" ]; then
  if [ "$(lib chosen mode 2> /dev/null)" = "full" ]; then
    GATE_LOOP=skip
  elif [ "${FRESH_REDO_GATES:-}" = "1" ]; then
    log "gate loop: FRESH_REDO_GATES=1, it runs again (steps that are done are skipped)"
  elif [ -e "$D/gateloop.open" ] || [ -n "$MOVED_LOOP_MARK" ]; then
    log "gate loop: the earlier start did not get through it ($(cat "$D/gateloop.open" 2> /dev/null || echo "a step of it crashed or timed out")). It runs again; steps that are done are skipped."
  else
    GATE_LOOP=skip
  fi
fi

# The projection (5.5): only with measured speeds (a smoke.json). Steps that do not fit are cut; `job` skips them.
if [ -e "$D/smoke.json" ] && smoke_ok; then
  USED=$((($(date +%s) - START) / 60))
  lib project --smoke "$D/smoke.json" --hours "$HOURS" --gate-hours "$GATE_HOURS" --used-min "$USED" --prefix "$PRE" > /dev/null 2>> "$D/night.log"
  # A new start: steps that are done already need no time any more. Their projected minutes are taken off:
  # each finished run outside the gate loop, and the whole gate loop when it does not run again.
  DONE_MIN=$("$PY" -c '
import json, sys
from pathlib import Path
plan, runs, results = json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2]), Path(sys.argv[3])
done = 0.0
for name, minutes in (plan.get("steps") or {}).items():
    in_loop = "fresh-gate" in name or "fresh-practice-" in name
    if not in_loop and ((runs / name / "done.json").exists() or (results / "gates" / name / "done.json").exists()):
        done += minutes
if sys.argv[4] == "skip":
    done += plan.get("gate_loop_min") or 0
print(int(done))' "$D/plan.json" "$RUNS" "$R" "$GATE_LOOP" 2> /dev/null || echo 0)
  if [ "${DONE_MIN:-0}" -gt 0 ]; then
    log "plan: $DONE_MIN projected minutes belong to steps that are done already"
    lib project --smoke "$D/smoke.json" --hours "$HOURS" --gate-hours "$GATE_HOURS" "--used-min=$((USED - DONE_MIN))" --prefix "$PRE" > /dev/null 2>> "$D/night.log"
  fi
  status project done 0
fi

# ================================================================================== steps 2 to 6: the gate loop (5.4)
# skip_round R WHY [FROM]: status lines for the steps of round R that do not run. FROM = practice | a | b | c.
skip_round() {
  local r=$1 why=$2 from=${3:-practice} s on=""
  for s in practice a b c; do
    [ "$s" = "$from" ] && on=1
    [ -n "$on" ] || continue
    if [ "$s" = "practice" ]; then skip "${PRE}fresh-practice-ext1-$r" "$why"; else skip "${PRE}fresh-gate$s-ext1-$r" "$why"; fi
  done
}

# gate_ran ID: the gate wrote its result (passed or not). When not, the loop is "open": LOOP_OPEN says why.
gate_ran() { [ -e "$R/gates/$1/done.json" ] || LOOP_OPEN="$1 did not finish"; }

if [ "$GATE_LOOP" = "skip" ]; then
  log "chosen.json is there (mode $(chosen mode); an earlier start got through the gate loop): the gate loop does not run again. FRESH_REDO_GATES=1 runs it again."
  status choose "skipped (done)"
else
  # What the earlier start chose (nothing at a first start), to see below whether the choice changed.
  OLD_CHOSEN=""
  [ -e "$R/chosen.json" ] && OLD_CHOSEN="$(chosen adapter)|$(chosen gate_b_run)|$(chosen gate_c_run)"
  LOOP_OPEN=""
  JOB_END=$((GATE_END + 1200))
  [ "$JOB_END" -gt "$DEADLINE" ] && JOB_END=$DEADLINE
  # The untrained test: gate B picks the "sure enough" lines of the untrained model, gate C uses them (D22).
  gate_b 0 none
  gate_ran "$GATEB_ID"
  gate "${PRE}fresh-gatec-ext1-0" 60 --gate C --round 0 --system F-GIVEN --adapter none --thresholds-from "$GATEB_ID"
  gate_ran "${PRE}fresh-gatec-ext1-0"
  STOP=""
  passed "${PRE}fresh-gatec-ext1-0" && STOP="the untrained model passed gate C: no practice needed"
  WEAK=""
  PREV_ADAPTER=""
  for r in 1 2 3; do
    if [ -z "$STOP" ]; then
      if [ "$(date +%s)" -ge "$GATE_END" ] || { [ -n "$FAKE" ] && [ -n "${FRESH_FAKE_BUDGET:-}" ] && [ "$r" -gt "${FRESH_FAKE_BUDGET}" ]; }; then
        STOP="gate budget used up ($GATE_HOURS hours)"
        log "$STOP: the best round so far is taken"
      fi
    fi
    if [ -n "$STOP" ]; then
      skip_round "$r" "$STOP"
      continue
    fi
    ARGS=(--round "$r")
    [ -n "$PREV_ADAPTER" ] && ARGS+=(--resume "$PREV_ADAPTER")
    [ -n "$WEAK" ] && [ -e "$WEAK" ] && ARGS+=(--weak "$WEAK")
    practice "${PRE}fresh-practice-ext1-$r" 120 "$PN" "${ARGS[@]}"
    if [ -z "$PRACTICE_ID" ]; then
      STOP="practice round $r did not finish"
      past_deadline && STOP="time limit of the night"
      LOOP_OPEN=$STOP
      skip_round "$r" "$STOP" a
      continue
    fi
    ADAPTER="$RUNS/$PRACTICE_ID/work/adapter"
    PREV_ADAPTER=$ADAPTER
    GA="${PRE}fresh-gatea-ext1-$r"
    GC="${PRE}fresh-gatec-ext1-$r"
    gate "$GA" 30 --gate A --round "$r" --adapter "$ADAPTER"
    gate_ran "$GA"
    if ! passed "$GA"; then
      WEAK="$R/gates/$GA/result.json"
      skip_round "$r" "gate A of round $r was not passed" b
      continue
    fi
    gate_b "$r" "$ADAPTER"
    gate_ran "$GATEB_ID"
    if ! passed "$GATEB_ID"; then
      WEAK="$R/gates/$GATEB_ID/result.json"
      skip_round "$r" "gate B of round $r was not passed" c
      continue
    fi
    gate "$GC" 60 --gate C --round "$r" --system F-GIVEN --adapter "$ADAPTER" --thresholds-from "$GATEB_ID"
    gate_ran "$GC"
    if passed "$GC"; then STOP="round $r passed gate C"; else WEAK="$R/gates/$GC/result.json"; fi
  done
  JOB_END=$DEADLINE
  # choose: always runs. It writes chosen.json with the adapter, the thresholds, the mode and why (5.4).
  log "choose: $(lib choose --config "$CFG" 2>&1)"
  status choose "$([ -e "$R/chosen.json" ] && echo done || echo failed)"
  # Was the loop cut short? Then a new start runs it again (unless the mode is full).
  if [ -n "$LOOP_OPEN" ]; then
    echo "$LOOP_OPEN" > "$D/gateloop.open"
    log "gate loop: cut short ($LOOP_OPEN). A new start of the night runs it again."
  else
    rm -f "$D/gateloop.open"
  fi
  # The choice changed (another adapter or other thresholds than at the earlier start): the runs of the earlier
  # start used the old choice, so they must not stand beside the new ones. They are moved to old/ and run again.
  NEW_CHOSEN="$(chosen adapter)|$(chosen gate_b_run)|$(chosen gate_c_run)"
  if [ -n "$OLD_CHOSEN" ] && [ "$OLD_CHOSEN" != "$NEW_CHOSEN" ]; then
    log "!!! the choice changed since the earlier start (was $OLD_CHOSEN, is $NEW_CHOSEN): its runs are moved to $D/old/ and run again"
    STAMP=$(date +%d%H%M%S)
    for s in r4-ext1 r1-ext1 r4file-ext1 r3-ext1 r5-ext1 r2-ext1 noteout-ext1 wrongnote-ext1 r4-seed2; do
      for f in "$RUNS/${PRE}fresh-$s-1" "$RUNS/${PRE}fresh-$s-1b"; do
        [ -d "$f" ] && mv "$f" "$D/old/$(basename "$f")-$STAMP" && log "moved $f to $D/old/"
      done
    done
    for f in "$R/gates/${PRE}fresh-s2gatec-ext1-1" "$R/gates/${PRE}fresh-s2gatec-ext1-1b" "$RUNS/${PRE}fresh-s2gatec-ext1-1" "$RUNS/${PRE}fresh-s2gatec-ext1-1b"; do
      [ -d "$f" ] && mv "$f" "$D/old/$(basename "$f")-$STAMP-$RANDOM" && log "moved $f to $D/old/"
    done
  fi
fi
MODE=$(chosen mode)
[ -n "$MODE" ] || MODE=limited
log "mode: $MODE ($(chosen why))"

# ================================================================================== step 7: the learning runs
ID="${PRE}fresh"
run_one "$ID-r4-ext1-1" F-R4 "$CFG" 150
run_one "$ID-r1-ext1-1" F-R1 "$CFG" 90
if [ "$MODE" = "full" ]; then
  run_one "$ID-r4file-ext1-1" F-R4 configs/fresh_filing.yaml 150
  run_one "$ID-r3-ext1-1" F-R3 "$CFG" 150
  run_one "$ID-r5-ext1-1" F-R5 "$CFG" 150
  run_one "$ID-r2-ext1-1" F-R2 "$CFG" 90

  # ================================================================================ step 8: solution 2
  practice "$ID-s2practice-ext1-1" 90 "$PN" --solution 2 --round 1
  if [ -n "$PRACTICE_ID" ]; then
    ARGS=(--gate C --round 1 --system F-S2 --adapter "$RUNS/$PRACTICE_ID/work/adapter")
    GB=$(chosen gate_b_run)
    GC=$(chosen gate_c_run)
    [ -n "$GB" ] && ARGS+=(--thresholds-from "$GB")
    [ -n "$GC" ] && ARGS+=(--set "fresh.solution2.q1_from=$RUNS/$GC")
    gate "$ID-s2gatec-ext1-1" 90 "${ARGS[@]}"
  else
    skip_dep "$ID-s2gatec-ext1-1" "the practice of solution 2 did not finish"
  fi

  # ================================================================================ step 9: the bonus runs
  # Take the note away, and a wrong note in: R4's last adapter and R4's last cards (operator notes are taken out
  # by the config, the trained-card marks stay). "Last" is read from R4's own run folder, so it also fits a
  # short tier and a last week without training.
  R4=$(finished_run "$ID-r4-ext1-1")
  if [ -n "$R4" ]; then
    CARDS=$(ls -d "$RUNS/$R4"/cards/week*/cards.json 2> /dev/null | sort | tail -1)
    LAST=$("$PY" -c '
import json, sys
adapter = ""
for line in open(sys.argv[1]):
    if "\"kind\": \"train\"" in line:
        adapter = json.loads(line).get("adapter") or adapter
print(adapter)' "$RUNS/$R4/log.jsonl" 2> /dev/null)
    [ -n "$LAST" ] && [ -d "$LAST" ] || LAST=$(chosen adapter) # R4 never trained: it ended with the chosen adapter
    [ -n "$LAST" ] || LAST=none
    if [ -n "$CARDS" ]; then
      run_one "$ID-noteout-ext1-1" F-R1 configs/fresh_noteout.yaml 120 --set "fresh.adapter_override=$LAST" --set "fresh.cards.from_json=$CARDS"
      run_one "$ID-wrongnote-ext1-1" F-R1 configs/fresh_wrongnote.yaml 120 --set "fresh.adapter_override=$LAST" --set "fresh.cards.from_json=$CARDS"
    else
      skip_dep "$ID-noteout-ext1-1" "R4 left no cards.json"
      skip_dep "$ID-wrongnote-ext1-1" "R4 left no cards.json"
    fi
  else
    skip_dep "$ID-noteout-ext1-1" "R4 did not finish"
    skip_dep "$ID-wrongnote-ext1-1" "R4 did not finish"
  fi
  run_one "$ID-r4-seed2-1" F-R4 configs/fresh_check.yaml 120
else
  WHY="limited mode: the gate C bar was missed, so only R4 and R1 run"
  for s in r4file-ext1 r3-ext1 r5-ext1 r2-ext1 s2practice-ext1 s2gatec-ext1 noteout-ext1 wrongnote-ext1 r4-seed2; do
    skip "$ID-$s-1" "$WHY"
  done
fi

# ================================================================================== step 10: the report
# Never skipped for time. The trap runs the same function when the night ends early.
report_step
exit 0
