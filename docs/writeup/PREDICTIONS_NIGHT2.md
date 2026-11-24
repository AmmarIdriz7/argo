# Guesses for the night of 23 to 24 Nov, written before the runs

**Written at 2026-11-23 21:48:40 PST, before any of these runs started.** (Time from the `date` command. This file is committed right away, so git holds the time.) Plan: `docs/plans/night-23nov.md`.

These are guesses by Claude, not results. A "range" here is where I expect the number to land, not a statistical range. "Clear" means: the paired bootstrap range against the calculator on the same emails does not include 0.

What I knew when I wrote this: every result in `docs/STATUS_EXT.md`, the try 6b gate file (`results/brain2_try6b_gates.json`), and the notebook entries that the old "+ notebook" run wrote on ext-1 (`runs/ext1-v4a-r-full/log.jsonl`). I had not seen any number of the runs below.

## Checks on old emails

| What | Guess |
|---|---|
| Try 6b with the note rule: follows a changing note (n = 78) | 85 to 92% |
| Try 6b with the note rule: fooled, old count (n = 39) | 8 to 20% |
| Try 6b with the note rule: fooled, paired count (n = 39) | 0%: the rule hides all 39 far distractors |
| Try 6b: fooled by a near miss, paired count (n = 39) | 60 to 90%. It follows every note it sees. |
| Try 6b with the note rule: table test, sorted / shuffled | 87 to 89 / 81 to 84 (shuffled stays under the bar of 85) |
| Try 8: table test, sorted (bar 87.1) | 86 to 90. Passes: about 2 in 3. |
| Try 8: follows a changing note (n = 78) | 70 to 88%. Passes 80%: about 1 in 2. |
| Try 8: fooled by a near miss, paired count (n = 39) | 15 to 45%. Lower than try 6b: about 4 in 5. |
| Try 8 passes the table test and the note test, so it runs on the test weeks | about 2 in 5 |

## Test weeks, world ext-1

Calculator: 69.8 on all test emails (n = 331), 59.5 just after a change (n = 600). Limit: 87.0 and 87.2.

| Run | All test emails: point (range) | Just after a change: point (range) | Clear gain over the calculator, just after a change | Main risk |
|---|---|---|---|---|
| `ext1-v4a-n6b-full`: + notebook, try 6b with the note rule (before: 64.4 / 58.5) | 66 (58 to 74) | 61 (52 to 69) | about 1 in 4 | Notes from corrections name the customer and are shown on all of that customer's emails. "A port on this voyage is closed" then makes the model decline good emails on other routes, also after the port is open again. Try 6b follows every note. |
| `ext1-v4b-replay-s10-full`: + weekly retraining, every surprise 10 times (before: 67.7 / 57.7) | 67 (61 to 72) | 59 (54 to 64) | about 1 in 5 | It learns "this customer: no ship" a week late, or it tips over as the no-replay model did in week 6. |
| `ext1-v4a-t8-full`: + notebook, try 8 with the note rule (only if it passes) | 70 (62 to 78) | 63 (55 to 71) | about 1 in 3 | Try 8 was trained on made-up near misses in our own words. Real notes are worded differently. |
| `ext1-v4c-n-s10-full`: both together | 66 (58 to 74) | 61 (53 to 69) | about 1 in 4 | The risks of both. Weekly retraining on prompts with notes may teach it the notes of last week. |

Single changes, run `ext1-v4a-n6b-full`, emails where the change decides the answer (n = 50 each, round own):

| Change | Before (try 4, no rule) | Guess |
|---|---|---|
| Alexandria closes | 24% | 50% (25 to 80) |
| Delta Fert blocked | 10% | 60% (30 to 90) |
| Clean controls of these two changes | 72% (Alexandria) | lower than the calculator's 88%: 65 to 85% |

Where I expect to be wrong: the size of the damage from notes that do not apply. If it is small, the "+ notebook" run could be well above the calculator. If it is large, it could fall below today's 58.5.

## Test weeks, world ext-seed2

Calculator: 76.6 on all test emails (n = 308), 59.8 just after a change (n = 600).

| Run | All test emails | Just after a change | Clear gain over the calculator |
|---|---|---|---|
| + notebook with the better notebook model (before: 72.4 / 56.7) | 72 (64 to 80) | 58 (50 to 66) | about 1 in 5 |
| `seed2-v4b-replay-s10-full` (before: 76.6 / 59.0) | 75 (70 to 79) | 59 (54 to 63) | about 1 in 6 |

## One sentence

I expect the fixes to move both bars by a few points, more likely up than down, and I do not expect a clear win over the calculator in both worlds tonight.

## Added at 2026-11-24 02:52:17 PST, before the run: try 8 on the test weeks as an extra

Try 8 passed the table tests (88.2 sorted, 85.3 shuffled) and the far "fooled" test, and it was fooled by 6 of 39 near misses (try 6b: 31 of 39). It failed the note test: 56 of 78 followed (71.8%, range 61.0 to 80.6; bar 80%). By the plan it does not run on the test weeks (step 5 skipped).

What I had seen when I wrote this: step 2 (try 6b with the note rule) collapsed on the test weeks (25.8 just after a change, it said "no ship" on 236 of 277 stream emails), and step 3 (surprises x 10) was not clearly different from before. Because of step 2, I add `ext1-v4a-t8-full` (try 8 with the note rule, configs/ext_t8.yaml) after the planned steps, as an **extra**. It is not the pick of the plan, so it does not feed the slide bar by the rule written before the night; it is reported next to it, marked as extra.

My guess for it is the one above (all test emails 70, range 62 to 78; just after a change 63, range 55 to 71). After seeing step 2 I would now lower the point to 60 just after a change (range 45 to 70): try 8 never saw the general notes (acquisition, carbon cost) or the notes Argo writes from its own corrections in training either.
