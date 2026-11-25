# Guesses for the night of 24 to 25 Nov, written before the runs

Plan: `docs/plans/night-25nov.md` (it acts on `docs/plans/delta-plan.md`). These are guesses by Claude, not results.
A "range" here is where I expect the number to land, not a statistical range. Every part below has its own time
stamp and is committed before the runs it names start, so git holds the order.

New number from tonight on: the **delta score**, right answers on the emails where the calculator's first ship is
wrong (calculator = 0 by definition), and the **safe score**, right answers where the calculator is right
(calculator = 100). Known before tonight, world ext-1 stream (`results/error_analysis_ext1.json`): 105 delta
emails; the trained model (try 5, `ext1-v2r-full`) gets about 6 of them.

## Part 1. Try 6b and try 8 as plain brains, no notebook (written 2026-11-25 00:19:08 PST)

Calculator on ext-1: 69.8 on all test emails (n = 331), 59.5 just after a change (n = 600).

| Run | All test emails | Just after a change | Delta score, stream | Why |
|---|---|---|---|---|
| `ext1-v2-n6b-full`: try 6b, no notes | 66 to 70 | 56 to 60 | 2 to 10% | Without notes it has nothing to follow, so it copies line A like try 5. It reads the table a bit worse (dev 88.2 against 89.5). |
| `ext1-v2-t8-full`: try 8, no notes | 66 to 71 | 57 to 61 | 4 to 15% | Same, but it saw the 136 exceptions 3 times and has an age column, so it may catch some of the 20 age-limit emails. |
