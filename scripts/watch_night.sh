#!/bin/bash
# The watching night (docs/plans/night-28nov-watching.md). The real model only: Qwen2.5-3B-Instruct, 4-bit, MLX,
# with a LoRA adapter. No fake model anywhere.
#
#     caffeinate -is scripts/watch_night.sh        # keeps the Mac awake while it runs
#
# Every step that is done is skipped at a new start (runs/watch-night/done/). Model steps go through
# scripts/guard.py (one model at a time, memory watched) and every step has a time limit (scripts/fresh_step.py).
# No step starts after start + WATCH_HOURS (default 10) minus 20 minutes. Order: W, T, F, W-yesno, W-names,
# W-fast; what does not fit is cut from the end. Progress: runs/watch-night/PROGRESS.md. Report:
# results/watch/REPORT.md, written after every run.
# Written for the bash 3.2 of macOS. No `set -e`: no single step may end the night.

cd "$(dirname "$0")/.." || exit 1
REPO=$(pwd)
PY=$REPO/.venv/bin/python
export PYTHONPATH=$REPO/src HF_HUB_OFFLINE=1
unset ARGO_FRESH_FAKE
D=$REPO/runs/watch-night
C=$D/cases
P=$D/PROGRESS.md
mkdir -p "$D/logs" "$D/done"
START=$(date +%s)
DEADLINE=$((START + ${WATCH_HOURS:-10} * 3600 - 1200))
TRAIN=30001-30040
TEST=30101-30110
KEEP_W=50,100,200,400,800,1600,3200,6400
KEEP_S=50,100,200,400,800,1600
SETS="test=$C/test.jsonl,heldout=$C/heldout.jsonl"

log() {
  echo "- $(date +%H:%M) $*" >> "$P"
  echo "$(date +%H:%M) $*"
}

free_tenths() { "$PY" -c 'import psutil; print(int(psutil.virtual_memory().available / 2**30 * 10))' 2> /dev/null || echo 0; }

wait_memory() { # up to 10 minutes for 4 GB; then it starts anyway and the guard watches
  local i=0 gb
  while [ $i -lt 20 ]; do
    gb=$(free_tenths)
    [ "$gb" -ge 40 ] && return 0
    [ $((i % 10)) -eq 0 ] && log "waiting for memory: $((gb / 10)).$((gb % 10)) GB free, 4 GB wanted (close big apps)"
    sleep 30
    i=$((i + 1))
  done
  log "memory still at $((gb / 10)).$((gb % 10)) GB: the step starts anyway, the guard stops it if memory gets critical"
}

# job NAME MAX_MIN MODEL(0|1) SCRIPT ARGS...: one step with a time limit; model steps through the guard.
job() {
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
  [ "$model" = 1 ] && wait_memory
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

ckpts() { # base (unless "nobase"), every kept step, then final
  local d=$1 out=""
  [ "$2" = "nobase" ] || out="base"
  for s in $(ls -d "$d"/ckpt/step* 2> /dev/null | sort); do out="${out:+$out,}$s"; done
  [ -d "$d/ckpt/final" ] && out="${out:+$out,}$d/ckpt/final"
  echo "$out"
}

report() { "$PY" scripts/watch_report.py --night "$D" --out "$REPO/results/watch" >> "$D/logs/report.out" 2>&1 && log "report updated: results/watch/REPORT.md"; }

# run NAME VARIANT N LR KEEP BASE: train, then test every kept checkpoint, then the report.
run() {
  local name=$1 variant=$2 n=$3 lr=$4 keep=$5 base=$6
  local train_min=$(( n * ${SEC_STEP_X100:-40} / 100 / 60 * 2 + 15 ))
  local eval_min=$(( 11 * ${SEC_CASE_X100:-40} * ${N_EVAL:-750} / 100 / 60 * 2 + 15 ))
  [ "$train_min" -gt 240 ] && train_min=240
  [ "$eval_min" -gt 180 ] && eval_min=180
  if job "$name-train" "$train_min" 1 scripts/watch_train.py --run "$name" --variant "$variant" \
    --cases "$C/train_seq.jsonl" --n "$n" --lr "$lr" --dev "$C/dev.jsonl" --out "$D/$name" --keep "$keep" \
    --progress "$P"; then
    job "$name-eval" "$eval_min" 1 scripts/watch_eval.py --run "$name" --variant "$variant" \
      --ckpts "$(ckpts "$D/$name" "$base")" --sets "$SETS" --out "$D/$name/eval" --progress "$P"
  fi
  report
}

log "**Night start.** Commit $(git rev-parse --short HEAD). Model Qwen2.5-3B-Instruct-4bit (MLX), LoRA rank 8, last 8 layers, batch 1. No step starts after $(date -r "$DEADLINE" +%H:%M)."

# ---------------------------------------------------------------- the data (no model)
job worlds 30 0 scripts/watch_build.py worlds --train "$TRAIN" --test "$TEST"
job cases 30 0 scripts/watch_build.py cases --train "$TRAIN" --test "$TEST" --out "$C"
if [ $? -eq 3 ]; then # the held-out ships have fewer than 20 age cases: 10 more test worlds
  log "cases: fewer than 20 age cases for the held-out ships, so 10 more test worlds"
  TEST=30101-30120
  job worlds2 30 0 scripts/watch_build.py worlds --train "$TRAIN" --test "$TEST"
  job cases2 30 0 scripts/watch_build.py cases --train "$TRAIN" --test "$TEST" --out "$C"
fi
if [ ! -e "$C/train_seq.jsonl" ] || [ ! -e "$C/test.jsonl" ]; then
  log "**No case files: the night stops.** See logs/cases.out"
  exit 1
fi
log "cases: $("$PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); print("; ".join(k+" "+str(v["n"]) for k,v in d["files"].items()), "| held-out age cases", d["held_out_age_cases"])' "$C/counts.json")"
N_W=$("$PY" -c 'import sys; print(sum(1 for _ in open(sys.argv[1])))' "$C/train_seq.jsonl")
N_EVAL=$("$PY" -c 'import sys; print(sum(1 for f in sys.argv[1:] for _ in open(f)))' "$C/test.jsonl" "$C/heldout.jsonl")

# ---------------------------------------------------------------- the speed check (real model, 150 steps, 40 cases)
job speed-train 25 1 scripts/watch_train.py --run speed --variant W --cases "$C/train_seq.jsonl" --n 150 \
  --out "$D/speed" --save-every 0 --progress "$P"
job speed-eval 20 1 scripts/watch_eval.py --run speed --variant W --ckpts "$D/speed/ckpt/final" \
  --sets "test=$C/test.jsonl" --limit 40 --every 20 --out "$D/speed/eval" --progress "$P"
SEC_STEP_X100=$("$PY" -c 'import json,sys,math; s=json.load(open(sys.argv[1]))["sec_per_step"]; print(40 if s!=s else max(5, int(s*100)))' "$D/speed/train_done.json" 2> /dev/null || echo 40)
SEC_CASE_X100=$("$PY" -c 'import json,sys; print(max(5, int(json.load(open(sys.argv[1]))["sec_per_case"]*100)))' "$D/speed/eval/speed.json" 2> /dev/null || echo 40)
export SEC_STEP_X100 SEC_CASE_X100 N_EVAL
log "**Speed:** $((SEC_STEP_X100)) hundredths of a second per training step, $((SEC_CASE_X100)) per test case. Run W: about $((N_W * SEC_STEP_X100 / 100 / 60)) min training and $((11 * SEC_CASE_X100 * N_EVAL / 100 / 60)) min testing ($N_W training cases, $N_EVAL test cases per checkpoint)."

# ---------------------------------------------------------------- the runs, in order
run W W "$N_W" 2e-5 "$KEEP_W" base
run T T 3200 2e-5 "$KEEP_S" base

# Run F: from W's last adapter, k new Parana cases (after 8 Oct) and k replay cases.
if [ -d "$D/W/ckpt/final" ]; then
  for k in 5 10 20 40; do
    job "F-train-$k" 20 1 scripts/watch_train.py --run "F-k$k" --variant W --cases "$C/train_seq.jsonl" \
      --new "$C/f_new.jsonl" --k "$k" --resume "$D/W/ckpt/final" --save-every 0 --seed "$k" --out "$D/F/k$k" \
      --progress "$P"
  done
  F_CK="$D/W/ckpt/final"
  for k in 5 10 20 40; do
    [ -d "$D/F/k$k/ckpt/final" ] && F_CK="$F_CK,$D/F/k$k/ckpt/final"
  done
  job F-eval 40 1 scripts/watch_eval.py --run F --variant W --no-reason --ckpts "$F_CK" \
    --sets "f_test=$C/f_test.jsonl" --out "$D/F/eval" --progress "$P"
  report
else
  log "F: CUT, run W left no adapter"
fi

run yesno yesno 3200 2e-5 "$KEEP_S" base
run names names 3200 2e-5 "$KEEP_S" base
run fast W 3200 1e-4 "$KEEP_S" nobase

report
log "**Night end.** $(grep -c 'done in' "$P") steps done. Report: results/watch/REPORT.md"
