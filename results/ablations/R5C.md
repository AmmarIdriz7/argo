# R5c: weights on the week's real decisions, without and with replay

Made 30 Nov 2026, 19:54 by `scripts/r5c_summary.py`. Plan, challenge and guesses, committed before the runs:
`docs/plans/r5c-30nov.md`. Log: `runs/r5c/PROGRESS.md`. All data synthetic, one run each, the same start
adapter for every run (`runs/fresh-practice-ext1-1/work/adapter`).

"Right" = hard requests right + safe requests not broken, of all counted requests. "Corr." = how often
the operator had to name another ship. "Old rules kept" = stream emails of the age and ballast rules right.
"Open-book cases" = the model's own answers on a changed card, the main part of R3's and R5's training.

## The look world ext-1

| System | What | Right | Hard right | Safe broken | Corr. | Old rules kept |
|---|---|---|---|---|---|---|
| R3 | weights, open-book + old cases + practice | 290/322 = 90.1% | 65/91 | 6/231 | 32 | 28/29 |
| R5 | weights, open-book cases, no replay | 239/322 = 74.2% | 51/91 | 43/231 | 83 | 14/29 |
| R5b | weights, open-book + practice cases only | 295/322 = 91.6% | 72/91 | 8/231 | 27 | 29/29 |
| R3c | weights, real decisions + old real cases | 268/322 = 83.2% | 49/91 | 12/231 | 54 | 24/29 |
| R5c | weights, real decisions only | 275/322 = 85.4% | 46/91 | 2/231 | 47 | 25/29 |

## The exam world ext-seed3

| System | What | Right | Hard right | Safe broken | Corr. | Old rules kept |
|---|---|---|---|---|---|---|
| R3 | weights, open-book + old cases + practice | 266/293 = 90.8% | 65/84 | 8/209 | 27 | 27/28 |
| R5 | weights, open-book cases, no replay | 221/293 = 75.4% | 50/84 | 38/209 | 72 | 26/28 |
| R3c | weights, real decisions + old real cases | 242/293 = 82.6% | 40/84 | 7/209 | 51 | 20/28 |
| R5c | weights, real decisions only | 225/293 = 76.8% | 28/84 | 12/209 | 68 | 11/28 |

## Question 1 in the stream (ext-1): "yes" answers out of the times it was asked

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| R3 | 8 of 8 | 4 of 11 | 6 of 8 | 10 of 24 | 4 of 14 | 7 of 15 | 10 of 23 | 14 of 24 |
| R5 | 8 of 8 | 2 of 11 | 0 of 8 | 0 of 24 | 0 of 14 | 0 of 15 | 0 of 23 | 0 of 24 |
| R3c | 8 of 8 | 11 of 11 | 6 of 8 | 10 of 24 | 14 of 14 | 8 of 15 | 17 of 23 | 4 of 24 |
| R5c | 8 of 8 | 11 of 11 | 6 of 8 | 24 of 24 | 4 of 14 | 15 of 15 | 18 of 23 | 24 of 24 |

## Question 1 lines really trained (ext-1), "no" / "yes" (`data/train.jsonl`, not in git)

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| R5 | 28 / 0 | 18 / 1 | 71 / 2 | 76 / 5 | 46 / 1 | 101 / 7 | 114 / 4 | 104 / 7 |
| R3c | 2 / 7 | 8 / 10 | 7 / 14 | 11 / 20 | 8 / 11 | 6 / 16 | 3 / 12 | 5 / 14 |
| R5c | 2 / 7 | 7 / 4 | 2 / 7 | 10 / 10 | 0 / 3 | 2 / 11 | 2 / 10 | 0 / 13 |

## The guesses, checked

- GC1. R5c breaks clearly fewer safe emails than R5 (at most 20 of 231). **held**
- GC2. R5c's question 1 never falls to 0 "yes" in any week (weeks where it was asked). **held**
- GC3. R5c is within 3 points of R3 on "right" (85.4% against 90.1%). **did not hold**
- GC4. R5c keeps fewer old rules than R3 (25 against 28 of 29). **held**
- GC5. R5c gets fewer hard emails right than R3 (46 against 65). **held**
- GC3 with R3c (the clean comparison): R5c within 3 points of R3c (85.4% against 83.2%). **held**
- GC4 with R3c: R5c keeps fewer old rules than R3c (25 against 24). **did not hold**
