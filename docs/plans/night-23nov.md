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
| 3 | **Test weeks, + weekly retraining:** fix 2 | 50 min | `runs/ext1-v4b-replay-s10-full` |
| 4 | Train try 8 (fixes 1, 3, 4 and near misses), then the same check as step 1 | 2 h 15 | `runs/brain2/try8`, `results/night2_gates_try8.json` |
| 5 | **Test weeks, + notebook:** try 8 with fix 1. Only if try 8 passes the table test and the note test. | 40 min | `runs/ext1-v4a-t8-full` |
| 6 | **Test weeks, both together:** the better notebook model and fix 2 | 55 min | `runs/ext1-v4c-n-s10-full` |
| 7 | Second world: the new + notebook run and the new + weekly retraining run again | 1 h 30 | `runs/seed2-...` |

About 7 hours. The two runs that matter most for the slide (steps 2 and 3) are done after about 2 hours.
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

## Results

(Filled in after the night.)
