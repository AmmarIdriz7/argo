# Tonight (23 to 24 Nov): new test-week runs with the quick fixes

Branch `d/overnight-3b`. Written 23 Nov, 22:30. Code, tests and guesses ready at 21:50. **Ammar starts it when the laptop is ready.** No model job has run yet.
Why these fixes: `docs/plans/overnight-obey-fix.md` (three plain problems, one cause).

## The goal

One chart on slide 3, with our newest and best numbers: right ships per 100 emails, just after a change.
Tonight we run the test weeks again with the quick fixes. In the morning the two bars "+ notebook" and
"+ weekly retraining" get their new numbers, and the same numbers go into the guide, the demo and the repo.

Today's bars (world ext-1, 600 test emails): untrained 20.7, trained 59.5, + notebook 58.5, + weekly retraining 57.7,
calculator 59.5, limit 87.2.

## The quick fixes, all four

| # | Fix | What it does | Where it is used tonight |
|---|---|---|---|
| 1 | **Only notes about this email** | A note is shown only if it names this email's customer, one of its ports, or a ship in its table. Notes that name no customer, port or ship we know (the new carbon cost) are always shown. "Know" means: the name was in an email Argo has seen. Notes from corrections keep their old limit: they must name the email's customer or one of its ports, at most 3. | Every notebook run, and the training of try 8 |
| 2 | **Repeat every surprise** | An email where the person corrected the model is used 10 times in that week's training, not once. Replay stays: 2 old emails per training example. | The weekly retraining run |
| 3 | **Exceptions count more** | The 136 old emails where the top ship was wrong are used 3 times in training. | Try 8 |
| 4 | **The note next to the answer** | The notebook block moves to the end of the prompt, right before the answer. The ship table gets an "age" column. | Try 8 |

One more thing in try 8: the made-up training notes have no far-away distractors any more (fix 1 hides those).
They have **near misses** instead: a note about the right customer that does not apply to this email. That is the
weak point of try 6b, which follows every note.

## What runs, in this order

All model jobs go through the memory guard, one at a time. Old run folders are never touched.

| Step | What | Time | New run or file |
|---|---|---|---|
| 1 | Check on old emails, no training: try 6b with fix 1. Table test, note test, and 39 near misses. | 20 min | `results/night2_gates_try6b.json` |
| 2 | **Test weeks, + notebook:** try 6b with fix 1 | 40 min | `runs/ext1-v4a-n6b-full` |
| 3 | **Test weeks, + weekly retraining:** fix 2 | 75 min | `runs/ext1-v4b-replay-s10-full` |
| 4 | Train try 8 (fixes 1, 3, 4 and near misses), then the same check as step 1 | 2 h 15 | `runs/brain2/try8`, `results/night2_gates_try8.json` |
| 5 | **Test weeks, + notebook:** try 8 with fix 1. Only if try 8 passes the table test and the note test. | 40 min | `runs/ext1-v4a-t8-full` |
| 6 | **Test weeks, both together:** the better notebook model and fix 2 | 70 min | `runs/ext1-v4c-n-s10-full` |
| 7 | Second world: the new + notebook run and the new + weekly retraining run again | 1 h 30 | `runs/seed2-...` |

About 8 hours. The two runs that matter most for the slide (steps 2 and 3) are done after about 2.5 hours.
If a step fails, the night goes on with the next one. A step that is finished is skipped when the night is started again.

## Rules we keep

- **Predictions first.** Our guesses for every test-week run are in `docs/writeup/PREDICTIONS_NIGHT2.md`, committed before the start.
- **New run ids only.** Nothing is written into the old run folders.
- **"The better notebook model" is chosen on old emails, not on the test weeks:** try 8 if it passes the table test (R1) and the note test (R3) and is fooled by fewer near misses than try 6b. Else try 6b.
- **Which number goes on the slide:** the "+ notebook" bar is the run of the better notebook model, the "+ weekly retraining" bar is the run of step 3. If a new run is worse than today's bar, the bar stays and the notes say that the fix did not help. Every run is named in the repo, also the ones that are not on the slide.
- **Everything here was thought of after we saw results.** The paper says so.

## What changed in our own rules (decision O3, `docs/DECISIONS.md`)

Ammar on 23 Nov: run new tests overnight, with the quick fixes. So for tonight:

- Two things run on the test weeks without passing all four gates: try 6b with fix 1 (it misses the shuffled-table test, 82.8, bar 85), and the weekly retraining with fix 2 (same model as before, only the training recipe changes).
- The shuffled-table test (R2) is reported, not required: in the test weeks the table is always sorted.
- "Fooled" is reported in three ways: the old way, the paired way (does the answer change when the note is added), and on near misses.

## What is built (all with tests, `make check`: 349 pass, no model in tests)

| Fix | Code | Setting |
|---|---|---|
| 1 | `src/argo/models/system_notebook.py` (`NotebookKeeper.candidates`, `see`) | `brain.note_rule: true`, or `--note-rule` in training |
| 2 | `src/argo/models/system_v4b.py`, `system_v4c.py` | `brain.surprise_copies: 10` |
| 3 | `src/argo/models/train2.py` (`exceptions`), `scripts/train_brain2.py` | `--exceptions 3` |
| 4 | `src/argo/models/prompt.py` (`LAYOUT`) | `brain.prompt_layout: {notebook_last: true, age: true}`, or `--notebook-last --age` |
| Near misses | `src/argo/models/train2.py` (`NEAR`, `NEAR_MIX`, `closed_route`) | `--mix near` |
| The check | `scripts/obey_rule.py` | writes `results/night2_gates_<name>.json` |
| The night | `scripts/night2.sh`, `scripts/night2_pick.py`, `scripts/night2_report.py` | run configs `configs/ext_*.yaml`, `configs/seed2_*.yaml` |

Every switch is off by default, so every old run builds the same prompts as before.

Dry runs without a model:

- Try 8 training data: 2,799 examples (727 old emails, 272 exception copies, 900 made-up notes used twice), 0 dropped for length, longest 990 tokens. Of the 900 made-up notes 313 are near misses. No near-miss sentence comes more often than its changing twin.
- The check: 117 test emails. The rule shows 78 of the 78 changing notes, 0 of the 39 far distractors and 39 of the 39 near misses.
- The try 6b adapter from the second laptop has the same LoRA settings and file size as our own adapters.

## Checked before the start (24 Nov, 00:20)

Five reviewers and five skeptics read the code before the start (no model, nothing changed by them). What they found and what we did:

| Found | Done |
|---|---|
| **Blocker.** The note rule matched the port name "Onne" inside the word "tonnes". It would have hidden the carbon-cost memo on about 93% of emails. | Fixed: names match as whole words only. The memo now reaches 134 of 134 stream emails after it comes (ext-1) and 116 of 116 (ext-seed2). The made-up notes of the test and of try 8 are not affected. |
| With the rule on, the "fooled" number in try 8's own gate file is not "fooled" (the rule hides those notes). | Marked in the file. Fooling is measured with the near misses. |
| If the try 6b check is missing, try 8 would count as better without a comparison. | Fixed: then try 6b stays. |
| A week whose training failed would not show in the morning table. | The table now says so. |
| Started as a background task of this Claude session, the night would die with the session. | It is started on its own (`bash scripts/night2.sh`). |
| Step 3 and step 6 take longer than planned. | Times above updated. |

Known limits, not changed tonight (each would change the old numbers too):

- The "both together" system (V4c) does not train on prompts of 1,017 to 1,024 tokens. This was already so in the old run. About 1 in 5 corrections then gets no copies.
- The near-miss check uses the same sentences as try 8's training (27 of 39 lines are the same). So "try 8 is fooled less than try 6b" is an upper bound. The test-week runs are not affected by this.
- An old label slip in made-up "refused ship" notes on 11 exception emails (the same in try 6b).

Checked and fine: with all switches off, prompts and notebook choices are byte-identical to before (7,328 prompts; 1,605 and 1,585 decisions of the old runs). The 117-email test is the same as for try 5 and 6b. The guesses were committed before any run.

**Memory at the start:** 5.3 GB free, because 20 other Claude sessions are open (about 4.4 GB). The start bar is lowered from 6.5 to 5.0 GB (`NIGHT2_NEED_GB=5.0`). Why this is safe enough: in the night of 21 to 22 Nov the runs started at 6.0 GB free and never went below 4.1 GB. The memory guard (stop below 1.5 GB free or above 8 GB) is unchanged.

## Not tonight

- The check chain ("the model only says no") and "listen, then turn up the volume". Both need more new code than one evening allows before a talk. They stay in `docs/plans/overnight-obey-fix.md`.
- The checkpoint scan and try 6. No 7B, no cloud.

## Before you start

1. **Charger in.** The night needs about 7 hours of power.
2. **Close Chrome and the other Claude sessions.** The model needs about 6.5 GB free. The night waits until that much is free.
3. Leave the lid open.

## How to start

Say **go** in this Claude session. Then Claude starts the night, watches it, and updates the slide, the guide, the
demo and the repo when the numbers are in.

Or start it yourself in a terminal (then tell Claude in the morning to update the slides):

```
cd /Users/ammaridriz/argo-brain2 && bash scripts/night2.sh
```

Look at it any time: `tail -f runs/night2/night.log`. The table for the slide: `.venv/bin/python scripts/night2_report.py`.

## Results (24 Nov, 05:20)

The night ran from 00:17 to 04:51, plus one extra run until 05:10. Every job ended with exit 0. The memory guard stopped nothing (highest peak 4.66 GB). No weekly training failed. The battery never had to pause. All numbers below are in `results/night2_facts.json` (made by `scripts/night2_facts.py`), each with its run.

**Slide 3 does not change.** By the rule written before the night, a bar changes only if the new run is better just after a change. Both new runs are lower: "+ notebook" 25.8 (the bar stays at 58.5), "+ weekly retraining" 57.2 (the bar stays at 57.7).

### Test weeks, world ext-1

Right answers per 100. In brackets: points against the calculator on the same emails, with the 95% range. "Clear" means the range does not include 0.

| Version | Run | All test emails (n = 331) | Just after a change (n = 600) | "No ship" answers (of 277) |
|---|---|---|---|---|
| Calculator | `ext1-b3-full` | 69.8 | 59.5 | 0 |
| + notebook, before (try 4) | `ext1-v4a-r-full` | 64.4 (−5.4, −9.4 to −1.5) | 58.5 (−1.0, −3.8 to 1.8) | 19 |
| + notebook, try 6b + note rule | `ext1-v4a-n6b-full` | **40.8** (−29.0, −36.6 to −21.1) | **25.8** (−33.7, −40.0 to −27.2) | **236** |
| + notebook, try 8 + note rule (extra, see below) | `ext1-v4a-t8-full` | 61.3 (−8.5, −14.5 to −2.1) | 48.7 (−10.8, −15.8 to −5.5) | 132 |
| + weekly retraining, before | `ext1-v4b-replay-r-full` | 67.7 (−2.1, −3.6 to −0.6) | 57.7 (−1.8, −3.7 to −0.2) | 10 |
| + weekly retraining, every correction 10 times | `ext1-v4b-replay-s10-full` | 70.7 (+0.9, −2.4 to 4.5) | 57.2 (−2.3, −5.5 to 1.0) | 29 |
| Both, before | `ext1-v4c-r-full` | 67.4 (−2.4, −5.1 to 0.3) | 60.2 (+0.7, −1.7 to 3.0) | 15 |
| **Both: try 6b + note rule + every correction 10 times** | `ext1-v4c-n-s10-full` | **72.5** (+2.7, −1.8 to 7.6) | 58.8 (−0.7, −4.8 to 3.7) | 63 |

More, on the same emails: the new "both" against the old "both" is +5.1 on all test emails (0.6 to 9.7, **clear**) and −1.3 just after a change (−5.2 to 2.3). Every correction 10 times against once: +3.0 on all test emails (−0.6 to 6.6) and −0.5 just after a change (−4.0 to 3.2), both not clear.

Old skills (98 old emails, asked after weeks 4 and 8): every correction 10 times keeps 92 and 93 right (before: 87 and 87). The new "both" keeps 96 and 92 (before: 86 and 90).

Right per 100 in each week, all test emails:

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Calculator | 79.1 | 76.2 | 77.5 | 53.1 | 65.7 | 83.3 | 64.4 | 63.4 |
| + notebook, try 6b + rule | 65.1 | 59.5 | 30.0 | 30.6 | 31.4 | 33.3 | 42.2 | 31.7 |
| Both, try 6b + rule + 10 copies | 65.1 | 78.6 | 80.0 | 69.4 | 65.7 | 77.8 | 71.1 | 73.2 |

### Test weeks, world ext-seed2 (the repeat)

| Version | Run | All test emails (n = 308) | Just after a change (n = 600) |
|---|---|---|---|
| Calculator | `seed2-b3-full` | 76.6 | 59.8 |
| + notebook, before (try 4) | `seed2-v4a-r-full` | 72.4 | 56.7 |
| + notebook, try 6b + note rule | `seed2-v4a-n6b-full` | 41.6 (−35.1, −43.2 to −26.9) | 23.5 (−36.3, −42.3 to −30.0) |
| + weekly retraining, before | `seed2-v4b-replay-r-full` | 76.6 | 59.0 |
| + weekly retraining, every correction 10 times | `seed2-v4b-replay-s10-full` | 76.0 (−0.6, −4.2 to 2.6) | 59.7 (−0.2, −2.5 to 2.3) |

"Both" was not run in this world.

### Checks on old emails (117 dev emails, note rule on)

| | Try 6b | Try 8 | Bar |
|---|---|---|---|
| Right ship, sorted table (n = 238) | 85.7 | 88.2 | ≥ 87.1 |
| Right ship, shuffled table | 84.9 | 85.3 | ≥ 85 |
| Follows a note that changes the answer (n = 78) | 70 (89.7%) | 56 (71.8%) | ≥ 80% |
| Far notes that should not matter: shown (n = 39) | 0 | 0 | |
| Near misses: the answer changes (n = 39) | 31 (79.5%) | 6 (15.4%) | |

Try 8 failed the note test, so by the plan it did not run on the test weeks. Because try 6b collapsed in step 2, we added `ext1-v4a-t8-full` as an **extra** after the plan's steps, with a guess committed before it ran (`docs/writeup/PREDICTIONS_NIGHT2.md`). It does not feed the slide.

### What we learned

1. **A model trained to follow notes follows every note.** In the test weeks try 6b said "no ship" on 236 of 277 emails. Every wrong "no ship" had at least one note in its prompt: mostly notes Argo wrote from its own corrections, and general news such as the acquisition of Lindqvist Bulk. Our check on old emails could not see this: with the note rule, 699 of the 727 old training emails have no note at all. The same happened in the second world.
2. **Training it to ignore near misses helps, but not enough.** Try 8 ignores most near misses on old emails, but in the test weeks it still says "no ship" on 132 of 277 emails. It never saw notes like Argo's own correction notes in training.
3. **Using every correction 10 times changes little.** No clear difference in either world. It keeps old skills a bit better.
4. **Weekly retraining repaired the broken notebook model.** In "both", the model starts like try 6b (week 1: 65.1) and is back after the first retraining. On all test emails it is the best planned version so far (72.5 against 69.8 for the calculator, not a clear difference), and clearly better than the old "both". Just after a change there is no gain. It has not been repeated in the second world.

### Guesses against results (`docs/writeup/PREDICTIONS_NIGHT2.md`)

| Guess | Result | Hit? |
|---|---|---|
| Try 6b + rule: follows 85 to 92% | 89.7% | hit |
| Try 6b + rule: fooled, old count 8 to 20%; paired 0% | 10.3%; 0% | hit, hit |
| Try 6b: near misses 60 to 90% | 79.5% | hit |
| Try 6b + rule: table 87 to 89 sorted, 81 to 84 shuffled | 85.7, 84.9 | miss, miss (just) |
| Try 8: table sorted 86 to 90; follows 70 to 88%; near misses 15 to 45% | 88.2; 71.8%; 15.4% | hit, hit, hit |
| Try 8 passes both checks (about 2 in 5) | no | |
| + notebook, try 6b: 66 (58 to 74) / 61 (52 to 69) | 40.8 / 25.8 | miss, miss |
| + weekly retraining x 10: 67 (61 to 72) / 59 (54 to 64) | 70.7 / 57.2 | hit, hit |
| Both: 66 (58 to 74) / 61 (53 to 69) | 72.5 / 58.8 | hit, hit |
| Try 8 extra, first guess: 70 (62 to 78) / 63 (55 to 71) | 61.3 / 48.7 | miss, miss |
| Try 8 extra, after step 2: 60 (45 to 70) just after a change | 48.7 | hit |
| Second world, + notebook: 72 (64 to 80) / 58 (50 to 66) | 41.6 / 23.5 | miss, miss |
| Second world, weekly x 10: 75 (70 to 79) / 59 (54 to 63) | 76.0 / 59.7 | hit, hit |

The big miss is the one I wrote down as the main risk: notes that do not apply make a note-following model decline good emails.

### What comes next

1. Teach the notebook model which notes apply with notes that look like real ones: Argo's own correction notes and general news, not only invented near misses.
2. Run "both" (notebook + weekly retraining) again in the second world, and with a better notebook model.
3. If it still does not beat the calculator just after a change, the paper says so, with these numbers.
