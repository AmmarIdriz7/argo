#!/bin/bash
# The second part of the watching night (docs/plans/night-28nov-watching.md): more data, and a repeat.
# It waits until scripts/watch_night.sh has ended (its pid in runs/watch-night/night.pid), then:
#   W-big  the same watching run on 160 training worlds (the 40 of the night plus seeds 30201 to 30320), about four
#          times the cases: Ammar's question "does it work with more data?"
#   W-rep  run W again on the same 3,200 first cases with another shuffle: how much of a difference is noise
# Same test sets as the night. The real model only. No step starts after 08:15.
#
#     nohup caffeinate -is scripts/watch_more.sh > runs/watch-night/more.out 2>&1 &

cd "$(dirname "$0")/.." || exit 1
REPO=$(pwd)
PY=$REPO/.venv/bin/python
export PYTHONPATH=$REPO/src HF_HUB_OFFLINE=1
unset ARGO_FRESH_FAKE
D=$REPO/runs/watch-night
C=$D/cases
B=$D/cases-big
P=$D/PROGRESS.md
mkdir -p "$D/logs" "$D/done"
DEADLINE=$(date -j -f "%Y-%m-%d %H:%M" "$(date -v+1d +%Y-%m-%d) 08:15" +%s 2> /dev/null)
[ "$(date +%H)" -lt 12 ] && DEADLINE=$(date -j -f "%Y-%m-%d %H:%M" "$(date +%Y-%m-%d) 08:15" +%s)
SETS="test=$C/test.jsonl,heldout=$C/heldout.jsonl"

log() {
  echo "- $(date +%H:%M) $*" >> "$P"
  echo "$(date +%H:%M) $*"
}

job() { # job NAME MAX_MIN MODEL(0|1) SCRIPT ARGS...
  local name=$1 max=$2 model=$3
  shift 3
  [ -e "$D/done/$name" ] && return 0
  local left=$((DEADLINE - $(date +%s)))
  local lim=$((max * 60))
  [ "$lim" -gt "$left" ] && lim=$left
  if [ "$lim" -lt 180 ]; then
    log "$name: CUT, the night has no time left for it"
    return 1
  fi
  log "$name: start (time limit $((lim / 60)) min)"
  local t0 code
  t0=$(date +%s)
  if [ "$model" = 1 ]; then
    "$PY" scripts/fresh_step.py --name "$name" --max-sec "$lim" --out "$D/logs/$name.out" \
      --timeout-file "$D/logs/$name.timeout" -- "$PY" scripts/guard.py --name "watch-$name" -- "$PY" "$@"
  else
    "$PY" scripts/fresh_step.py --name "$name" --max-sec "$lim" --out "$D/logs/$name.out" \
      --timeout-file "$D/logs/$name.timeout" -- "$PY" "$@"
  fi
  code=$?
  local mins=$((($(date +%s) - t0) / 60))
  case $code in
    0) touch "$D/done/$name"; log "$name: done in $mins min" ;;
    124) log "$name: STOPPED at its time limit after $mins min (see logs/$name.out)" ;;
    137) log "$name: KILLED by the memory guard after $mins min; not run again with the same settings" ;;
    *) log "$name: FAILED with exit $code after $mins min (see logs/$name.out)" ;;
  esac
  return $code
}

ckpts() {
  local d=$1 out=""
  for s in $(ls -d "$d"/ckpt/step* 2> /dev/null | sort); do out="${out:+$out,}$s"; done
  [ -d "$d/ckpt/final" ] && out="${out:+$out,}$d/ckpt/final"
  echo "$out"
}

report() { "$PY" scripts/watch_report.py --night "$D" --out "$REPO/results/watch" >> "$D/logs/report.out" 2>&1 && log "report updated: results/watch/REPORT.md"; }

# wait for the first part (it may still be training; the guard lock would make us wait anyway)
NIGHT_PID=$(cat "$D/night.pid" 2> /dev/null)
while [ -n "$NIGHT_PID" ] && kill -0 "$NIGHT_PID" 2> /dev/null; do sleep 60; done
log "**Second part starts** (more data, and a repeat). No step starts after $(date -r "$DEADLINE" +%H:%M)."

job big-worlds 30 0 scripts/watch_build.py worlds --train 30201-30320 --test 30101-30110
job big-cases 40 0 scripts/watch_build.py cases --train 30001-30040,30201-30320 --test 30101-30110 --out "$B" --n-max 30000
if [ -e "$B/train_seq.jsonl" ]; then
  N_BIG=$("$PY" -c 'import sys; print(sum(1 for _ in open(sys.argv[1])))' "$B/train_seq.jsonl")
  log "W-big: $N_BIG balanced training cases (the night's run W had $(wc -l < "$C/train_seq.jsonl" | tr -d ' '))"
  if job big-train 150 1 scripts/watch_train.py --run big --variant W --cases "$B/train_seq.jsonl" --dev "$C/dev.jsonl" \
    --out "$D/big" --keep 3200,6400,12800 --progress "$P"; then
    job big-eval 60 1 scripts/watch_eval.py --run big --variant W --ckpts "$(ckpts "$D/big")" --sets "$SETS" \
      --out "$D/big/eval" --progress "$P"
  fi
  report
fi

if job rep-train 40 1 scripts/watch_train.py --run rep --variant W --cases "$C/train_seq.jsonl" --n 3200 --seed 1 \
  --dev "$C/dev.jsonl" --out "$D/rep" --keep 400,1600 --progress "$P"; then
  job rep-eval 40 1 scripts/watch_eval.py --run rep --variant W --ckpts "$(ckpts "$D/rep")" --sets "$SETS" \
    --out "$D/rep/eval" --progress "$P"
fi
report
log "**Second part ends.** Report: results/watch/REPORT.md"
