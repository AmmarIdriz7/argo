# Two ablations after the exam

Made 30 Nov 2026, 18:39 by `scripts/ablation_summary.py`. Plan, verdicts and guesses, committed before the runs:
`docs/plans/ablations-30nov.md`. Log: `runs/ablations/PROGRESS.md`. All data synthetic, one run each.

"Right" = hard requests right + safe requests not broken, of all counted requests. "Corr." = how often
the operator had to name another ship. "Old rules kept" = stream emails of the age and ballast rules right.

## The look world ext-1

| System | What | Right | Hard right | Safe broken | Corr. | Old rules kept |
|---|---|---|---|---|---|---|
| R2 | stated notes, key filing | 318/322 = 98.8% | 88/91 | 1/231 | 4 | 29/29 |
| R2-file | stated notes, plain words, the model files | 301/322 = 93.5% | 85/91 | 15/231 | 21 | 27/29 |
| R3 | weights, old cases + practice (replay) | 290/322 = 90.1% | 65/91 | 6/231 | 32 | 28/29 |
| R5 | weights, no replay | 239/322 = 74.2% | 51/91 | 43/231 | 83 | 14/29 |
| R5b | weights, practice cases only, question 1 balanced | 295/322 = 91.6% | 72/91 | 8/231 | 27 | 29/29 |

## The exam world ext-seed3

| System | What | Right | Hard right | Safe broken | Corr. | Old rules kept |
|---|---|---|---|---|---|---|
| R2 | stated notes, key filing | 289/293 = 98.6% | 81/84 | 1/209 | 4 | 28/28 |
| R2-file | stated notes, plain words, the model files | 288/293 = 98.3% | 80/84 | 1/209 | 5 | 27/28 |

## Filing by the model: rule sentences on the right card

| Run | Customer | Port | House | Wrong card | No card |
|---|---|---|---|---|---|
| R2-file, ext-1 | 2/2 | 2/3 | 2/2 | 1 | 0 |
| R2-file, exam | 2/2 | 2/2 | 1/1 | 0 | 0 |

## Question 1 in the stream: "yes" answers out of the times it was asked

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| R2 | 8 of 9 | 4 of 11 | 11 of 13 | 18 of 27 | 9 of 14 | 12 of 15 | 18 of 23 | 24 of 24 |
| R3 | 8 of 8 | 4 of 11 | 6 of 8 | 10 of 24 | 4 of 14 | 7 of 15 | 10 of 23 | 14 of 24 |
| R5 | 8 of 8 | 2 of 11 | 0 of 8 | 0 of 24 | 0 of 14 | 0 of 15 | 0 of 23 | 0 of 24 |
| R5b | 8 of 8 | 4 of 11 | 6 of 8 | 19 of 24 | 9 of 14 | 9 of 15 | 13 of 23 | 24 of 24 |

## Question 1 lines really trained, "no" / "yes" (from `data/train.jsonl`, not in git)

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| R3 | 30 / 29 | - | 57 / 36 | 54 / 49 | - | 40 / 43 | - | - |
| R5 | 28 / 0 | 18 / 1 | 71 / 2 | 76 / 5 | 46 / 1 | 101 / 7 | 114 / 4 | 104 / 7 |
| R5b | 40 / 41 | - | 67 / 99 | 102 / 113 | - | 69 / 70 | 84 / 112 | 97 / 126 |

## The guesses, checked

- GA1. R2-file on ext-1 gets at least 95% right. **did not hold**
- GA2. Most filing mistakes, if any, are port sentences. **held**
- GB1. R5b breaks clearly fewer safe requests than R5 (at most 30 of 231). **held**
- GB2. R5b still breaks more safe requests than R3. **held**
