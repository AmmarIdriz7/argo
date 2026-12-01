# R5c: weights on the week's real decisions, no replay (30 Nov 2026)

Written by Claude for Ammar, before any real run of R5c. Branch `final/r5c-30nov` (from `final/ablations-30nov`).
The chosen systems R1 to R8 and every existing config are unchanged. The new code path is behind a config key
that is off by default (`fresh.weekly.real_only`).

## The challenge first: does the plan make sense?

**One premise is wrong.** The plan says "R5 trains only on corrections". The code says otherwise
(`src/argo/fresh/weekly.py`, `real_cases` and `train_week`). R5's weekly set has two parts:

- **real cases** from the operator's replies: accepted answers already give question 2 "yes" for the chosen ship;
  corrections give "no" for the ship offered and "yes" for the right one;
- **open-book cases**: for every card that changed, the model's own answer with the note on the table, stored
  without it. These are most of the lines, and they are where R5's "no" flood comes from: for Iskenderun the
  model's own reading gave 176 question 1 "no" cases against 18 "yes" from the operator (TECHNICAL_REPORT.md 5.3,
  "training on its own labels", 5.8).

Also, R5 trains only in a week where a card changed; a week with only accepted answers starts no training.

**So what R5c really tests** is: without the model's own labels (no open-book cases) and with all real decisions
(also question 1 "yes" for accepted ships, and question 2 "no" for the ships turned down before the answer), do
the weights still collapse? That is a clean question about self-training, and worth one run.

**The comparison with R3 is not clean.** R3 has open-book cases and practice cases; R5c has neither. So "R5c
close to R3" would not show that replay adds little. **Change: add R3c**, the same training set as R5c plus replay
of the earlier weeks' real cases (1 per new case, with the "yes first" rule), no practice cases. R3c against R5c
isolates the old cases. GC3 and GC4 are checked against R3 as asked, and also against R3c.

**Existing evidence.** Stream-watch's one-desk runs are close to this question (the week's real decisions,
with and without replay, but no cards and another base): D1-norep 47 of 91 hard right, 10 safe broken; D1-replay
53, 20 (`results/stream-watch/START_HERE.md`). They did not collapse, and learned little. That is a hint for R5c.

**Expected limit.** A new rule gives a few real lines per week (one correction is 2 to 3 lines), not the dozens of
open-book cases. One pass at learning rate 2e-5 on 40 to 70 lines (the dry run) moves the weights little. So R5c
may stay close to R1 (day 0). That is a result too: real decisions alone are too few, as stream-watch found.

**Verdict: RUN WITH CHANGES** (R3c added; GC3 and GC4 read with R3c next to R3).

## Design

- R5c: system F-R5, `configs/ablation_r5c_look.yaml` (and `_exam`): `real_only: true`, `replay_per_new: 0`,
  `practice_per_new: 0`. Same start adapter, thresholds, learning rate, one pass, key filing, seed as R5 (all
  from `fresh_look.yaml` and `chosen.json`, unchanged).
- R3c: system F-R3, `configs/ablation_r3c_look.yaml` (and `_exam`): the same, with `replay_per_new: 1.0`.
- The training set of a week (`real_cases` with `all_decisions`): every stream decision of the week. Accepted:
  question 2 "yes" for the ship, question 1 "yes", question 2 "no" for each ship turned down before it.
  Corrected: as in R5 (the ship offered "no", the right ship "yes", question 1 "no" when no ship is right and
  the rule is on a customer or port card), plus question 2 "no" for the ships turned down before both answers.
  The system asks the ships in the calculator's order and offers the first "yes", so the ships before its
  answer were turned down. Labels come only from the operator's replies. A question with no card on the table
  is never asked, so it gives no line. Every week with a decision is trained.
- Tests: `tests/test_fresh_weekly.py` (one week has "yes" and "no" lines from accepted and corrected decisions;
  `turned_down` by hand; a week with only accepted answers is trained; R5 without the key is unchanged).
- Dry run with the fake model: `runs/dry-r5c-ext1-1` (every week trained, 34 to 72 lines, both answers).

## The guesses (before any real run)

- **GC1.** R5c breaks clearly fewer safe emails than R5 (at most 20 of 231).
- **GC2.** R5c's question 1 never falls to 0 "yes" in any week.
- **GC3.** R5c is within 3 points of R3 on "right" (if it holds: replay adds little beyond balanced real data).
- **GC4.** R5c keeps fewer old rules than R3 (if it holds: replay protects old knowledge).
- **GC5** (Claude's own). R5c gets fewer hard emails right than R3 (65 of 91): real decisions alone are too few.

## Runs

1. R5c and R3c on the look world ext-1 (run ids `ablation-r5c-ext1-1`, `ablation-r3c-ext1-1`).
2. If both finish cleanly: the same on the exam world (`ablation-r5c-exam-1`, `ablation-r3c-exam-1`). Every
   opening goes to `runs/exam_opens.log`.

`scripts/r5c_run.sh`, the same commands as the exam (guard.py, run.py --final, fresh_scores.py --final with
`FRESH_RESULTS=results/ablations`). It stops at the first failed job or below 20% battery.
Report: `results/ablations/R5C.md` (`scripts/r5c_summary.py`).

## Checks before the start

`tests/test_fresh_weekly.py`, `test_fresh_system.py`, `test_wall.py`, `test_fresh_scores.py`: 148 passed.
`tests/test_fresh_night.py` fails (3 failed, 26 errors) with and without this change: its dry night stops at the
pre-flight because the exam world has been opened (`runs/exam_opens.log` is not empty since the exam).
