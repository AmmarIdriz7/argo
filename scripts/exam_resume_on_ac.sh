#!/bin/bash
# The exam (docs/plans/exam-30nov.md) stopped at 14:51 on 30 Nov: the battery was below 20%. This waits until the
# laptop is on the charger and then starts scripts/exam_run.sh again. Finished systems are skipped; R5, R7, R4, R8
# follow, each pushed when it is done.
#   nohup scripts/exam_resume_on_ac.sh > runs/exam-night/resume.out 2>&1 &
cd "$(dirname "$0")/.." || exit 1
until pmset -g batt | grep -q "AC Power"; do sleep 60; done
echo "- $(date +%H:%M) on the charger again: the exam goes on" >> runs/exam-night/PROGRESS.md
exec caffeinate -dimsu scripts/exam_run.sh >> runs/exam-night/queue.out 2>&1
