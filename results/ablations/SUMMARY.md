# Two ablations after the exam

Made 30 Nov 2026, 18:41 by `scripts/ablation_summary.py`. Plan, verdicts and guesses, committed before the runs:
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

## Verdicts of step -1 (before the runs)

- Run A, R2 with plain words and filing by the model: **RUN**.
- Run B, R5b: **RUN WITH CHANGES**. Run with system F-R3, `replay_per_new: 0`, `practice_per_new: 1.5`, because
  F-R5 never mixes practice cases in (`weekly.py`, `train_week`). It tests old cases against practice cases
  with question 1 balanced; it cannot split class balance from practicing the reading skill.

## The guesses, checked

- GA1. R2-file on ext-1 gets at least 95% right. **did not hold**
- GA2. Most filing mistakes, if any, are port sentences. **held**
- GB1. R5b breaks clearly fewer safe requests than R5 (at most 30 of 231). **held**
- GB2. R5b still breaks more safe requests than R3. **held**

## What each run shows (written by hand after the numbers came in)

**Run A.** When the operator speaks plainly and the model picks the card, the notes still work: 98.3% on the exam
world (288/293, every sentence on the right card). On the look world one sentence of seven went on the wrong card:
in week 1, "Alexandria is closed, we do not quote there." went on the customer card of Cerrado Agro (P(yes) 0.974)
instead of the port card (0.966) (`runs/ablation-r2file-ext1-1/filing.jsonl`, REQ-01531). Argo then refused
Cerrado Agro emails: all 16 emails that R2-file answered "no ship" and R2 did not are Cerrado Agro emails. That
one note cost 15 safe emails and 17 more corrections (93.5% against 98.8%). So filing by the model is mostly right,
but one wrong card is expensive, and the wrong note was still on the card after week 8 (`cards/week08/customer/cerrado-agro.txt`).

**Run B.** With no old cases of the run, only practice cases with question 1 balanced, the weights did as well as
with full replay: 295/322 = 91.6% against R3's 90.1% and R5's 74.2%; 8 safe emails broken against 6 and 43; the
old rules 29 of 29. Question 1 never fell to "no" (24 of 24 "yes" in week 8, R5: 0 of 24). So what protected R3
was not the old cases but the practice cases with the "yes first" rule. This run cannot say whether it is the
balance or the practice of reading notes: the practice cases carry both. R5b also trained in 6 weeks, R3 in 4
(a week with no trained card starts no training), so the two are not trained the same number of times.
