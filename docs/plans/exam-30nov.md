# The exam: every final system once on the sealed exam world (30 Nov 2026)

Written by Claude for Ammar, before the exam world was opened. This file holds the guesses. It is committed before
the run starts, and `scripts/exam_run.sh` refuses to start if it is not.

## 1. What and why

- **The exam world** `ext-seed3` is the third world: the same company and rules as the look world `ext-1` and the
  check world `ext-seed2`, but new emails. Nobody has looked at it. It was sealed on 25 Nov (decision Q1 in
  `docs/DECISIONS.md`). `runs/exam_opens.log` is empty before this run.
- **Why:** the look world was used to build the systems, and the check world to test them once. The exam world is
  the clean test for the report: a number on emails that nobody saw while building.
- **Nothing changes in the systems.** Every system runs exactly as on the check world. The only change is the
  world (`configs/final_exam.yaml` = `configs/fresh_check.yaml` with the exam world's data section;
  `configs/final_company_exam.yaml` = `configs/final_company_check.yaml` the same way).

## 2. The systems, in this order (most important first)

| Order | System | What | Time on the check world |
|---|---|---|---|
| 1 | R2 | stated notes (context memory) | 9 min |
| 2 | R1 | day 0, no learning (baseline) | 7 min |
| 3 | R3 | weights on corrections, with replay | 21 min |
| 4 | R5 | weights on corrections, no replay | 12 min |
| 5 | R7 | company weights (40 desks, decisions only), the adapters of the final night | 1 min |
| 6 | R4 | stated notes + R3's weights | 19 min |
| 7 | R8 | stated notes + company weights | 37 min |

About 2 hours in all, plus about 5 minutes of checks. Left out: R6 and R9 (guessed notes), because the method is
not sound (`results/final-night/SUMMARY.md`).

**Once per system.** A system that fails is written down and not started again by the script. A rerun is a
decision for Ammar, and the report must name it.

## 3. The guesses (written before the exam world was opened)

From the check world (`results/final-night/SUMMARY.md`). "Right" = hard requests right + safe requests not broken,
of all counted requests. `scripts/exam_summary.py` checks each guess by itself and writes "held" or "did not hold".

- **G1.** R2 has the most right of all systems (ties count as held).
- **G2.** R2 gets at least 96.0% right (check world: 98.7%).
- **G3.** R5 has the fewest right.
- **G4.** R7 needs fewer corrections than R3 (check world: 19 against 23).
- **G5.** R8 needs more corrections than R2 (check world: 10 against 4).
- **G6.** R3 and R7 each have more right than R1.

If a guess does not hold, it stays in the report as it is.

## 4. It runs alone, and pushes every result

Ammar is not at the laptop. So the script does everything itself:

1. **Checks:** not on `main`; this plan is committed; the pre-flight passes (power, memory, disk, model files, no
   other model job, the exam world untouched, all tests). If the pre-flight fails, it tries again every 10
   minutes, up to 6 times. If it still fails, nothing starts, the exam world stays sealed, and that is pushed.
2. **The exam world's emails for R7** (`scripts/final_mails.py --final`, no model).
3. **Each system** through `scripts/guard.py`, one at a time (memory rules of `CLAUDE.md`).
4. **After every system:** scores (`scripts/fresh_scores.py --final`), the table
   (`results/exam/SUMMARY.md`), then `git commit` and `git push` to this branch. A failed push is logged and tried
   again at the next step. Model weights never go to git (`*.safetensors` is in `.gitignore`).

Where to look from a phone: the branch `final/exam-30nov` on GitHub,
`results/exam/SUMMARY.md` (the table) and `runs/exam-night/PROGRESS.md` (every step with its time).

## 5. How to start it

The laptop should be plugged in, with the lid open. Added at 13:45, before the exam world was opened: the laptop
was away from the charger, so the pre-flight now also passes on battery from 40% (env `ARGO_MIN_BATTERY`), and no
new system starts below 20% on battery (the script logs it, pushes, and can be started again on the charger). Close Chrome and other big apps (the pre-flight needs 5 GB free).

    cd ~/argo-brain2 && mkdir -p runs/exam-night
    caffeinate -dimsu scripts/exam_run.sh > runs/exam-night/queue.out 2>&1 &

`caffeinate` keeps the Mac awake while the script runs. If the script stops in the middle, the same command goes on
where it stopped: finished systems are skipped, failed ones are not started again.

## 6. What is tested before the start

- `tests/test_exam_run.py`: the commit and push on a throwaway repo with a local remote. The records are pushed,
  weights are not, and a failed push is logged while the commit stays.
- `tests/test_exam_summary.py`: the table on the check world gives the numbers of `results/final-night/SUMMARY.md`
  (R1 252/306 and 54 corrections, R2 302/306 and 4, R7 287/306 and 19, R8 296/306 and 10); the guesses by hand; the
  exam world opens only with `--final`.
- `make check` passes.

## 7. Limits

One run per system, one small model (Qwen2.5-3B, 4-bit), synthetic data, one company. All three worlds share the
rule dates. The exam world is the same company with new emails, not a new company.
