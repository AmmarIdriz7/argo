#!/bin/bash
# Helpers of scripts/exam_run.sh (docs/plans/exam-30nov.md), sourced by it and by tests/test_exam_run.py.
# Needs D (the exam's run folder), P (its PROGRESS.md), PLAN and CW set by the caller.

log() { echo "- $(date +%H:%M) $*" >> "$P"; }

save() { # MESSAGE: commit the exam's records and push them; a failed push is tried again at the next save
  local f
  for f in "$D" results/exam runs/exam_opens.log "$CW/eval-exam" runs/final-exam-*; do
    [ -e "$f" ] && git add -A "$f" > /dev/null 2>&1
  done
  if ! git diff --cached --quiet; then
    git commit -q -m "Exam: $1" -m "Written by scripts/exam_run.sh, unattended (plan: $PLAN)." \
      -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" > /dev/null 2>&1 ||
      log "**git commit failed** ($1)"
  fi
  local b
  b=$(git branch --show-current)
  if GIT_SSH_COMMAND="ssh -o BatchMode=yes -o ConnectTimeout=30" git push -q origin "$b" > "$D/logs/push.out" 2>&1; then
    echo "- $(date +%H:%M) pushed: $1" >> "$D/pushes.md"
  else
    log "**git push failed** ($1), see $D/logs/push.out; the next save tries again"
  fi
}
