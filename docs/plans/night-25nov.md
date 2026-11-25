# Tonight (24 to 25 Nov): first night on the delta

Branch `d/overnight-3b`. Written 25 Nov, 01:00. It acts on `docs/plans/delta-plan.md`, which acts on the
professor's feedback (`docs/tuesday/professor-feedback.md`). Ammar said go and asked Claude to start the night
itself (decision Q1 in `docs/DECISIONS.md`). Claude started part 1 at 00:19 and part 2 at about 01:05.

## What happened (stopped early, 01:13)

Ammar needed the laptop, so Claude stopped the night at 01:12, after step 1 and the first run of step 2. The run
that was going finished at 01:13; nothing else started. Morning table: `runs/night3/report.txt`. Delta and safe
score of every run: `results/delta_scores_ext1.md`.

| Run | Stream all | Stream delta (n = 100) | Stream safe (n = 231) | After a change, all | After a change, delta (n = 243) |
|---|---:|---:|---:|---:|---:|
| Calculator | 69.8 | 0 | 100 | 59.5 | 0 |
| Trained model (try 5) | 69.5 | 1 | 99.1 | 59.5 | 0.8 |
| Try 6b, no notes | 66.2 | 3 | 93.5 | 56.3 | 4.9 |
| Try 8, no notes | 71.3 | 6 | 99.6 | 58.2 | 0.4 |
| **Hand notes (a) + try 5** | **76.1** | **24** | **98.7** | **63.3** | **12.8** |

- **The hand notes help.** Against the trained model on the same emails: delta +23 points on the stream (range +15
  to +32) and +11.9 just after a change (+7.8 to +16.0). The safe emails stay almost the same: −0.4 (−1.3 to 0)
  and −1.7 (−3.1 to −0.6). On all test emails it is 76.1, the calculator 69.8.
- **Which rules it uses** (stream, right / n): Parana 13/28, the named-ship refusal 4/7, ballast 3/9. But the closed
  port 2/20, the blocked customer 0/14 and the age limit 2/20. Most of those need the answer "no ship", so the model
  follows a note that says "take another ship" much more often than a note that says "decline".
- Guesses (`docs/writeup/PREDICTIONS_NIGHT3.md`): the hand-notes run did better than my range on the stream (76.1
  against 70 to 74; delta 24 against 5 to 20) and inside it just after a change. Part 1 landed inside the ranges,
  except try 8 on the stream (71.3, just above 66 to 71).
- **Not run:** steps 2b to 7 (shape (b), T1 and T2, try 6b and try 8 with notes, both together, weekly retraining
  on the delta). Start them again with `bash scripts/night3.sh`: finished steps are skipped.
- The helpers that were building the delta list (step 1), the weekly retraining on the delta and the exam world
  (step 0) were stopped. What they wrote is on branch `wip/night-25nov-unreviewed`, not reviewed.

## The goal

Get a first answer to her two main questions, on the look world ext-1, by the morning:

1. **Can the model use rules at all, if the notebook holds good ones?** (F3, step 2 of the delta plan.) We give a fixed
   notebook of hand-written notes, in two shapes, to the three brains we have.
2. **Does training on the delta help?** (F7, step 4.) Two new tries: T1 trains on the 136 delta emails plus 136
   line-A emails (1 to 1 instead of 1 to 4). T2 trains only on the 136 delta emails, starting from try 5.

The new numbers are the **delta score** (right answers where the calculator is wrong; calculator = 0) and the
**safe score** (right answers where the calculator is right; calculator = 100). A version must raise the first
without breaking the second. `scripts/delta_scores.py` writes them for every run.

## Where we start (numbers that existed before tonight, `results/delta_scores_ext1.md`)

World ext-1, stream: 331 emails, 100 of them delta. Just after a change: 600 emails, 243 delta.

| System | Stream all | Stream delta | Stream safe | After a change, delta |
|---|---:|---:|---:|---:|
| Calculator (B3) | 69.8 | 0 | 100 | 0 |
| Trained model (try 5, V2) | 69.5 | 1 | 99.1 | 0.8 |
| + notebook (try 4, V4a) | 64.4 | 12 | 87.0 | 14.8 |
| + notebook, try 6b (23 Nov) | 40.8 | 52 | 35.9 | 50.2 |
| The "filter" extra (V4a-filter, code, not the model) | 81.3 | 59 | 90.9 | 50.2 |
| Limit: every written rule known (B4) | 87.0 | 57 | 100 | 68.7 |

So the trained model gets 1 of 100 delta emails. Try 6b gets half of them, but it breaks two thirds of the safe
emails: it follows every note, also the ones that do not apply.

## The hand notes

Two files, written tonight by Claude from the public material of ext-1 (news, memos, the handbook, the ship
tables, the operator's replies). Claude had seen the error analysis that names the kinds of delta, so these are
close to the best notes a person could write. Paul and Anton write their own set for step 2 of the plan.

- `configs/notes/look_claude_a.yaml`, shape (a): 7 notes, each rule in plain words.
- `configs/notes/look_claude_b.yaml`, shape (b): the same rules turned into names (8 notes), for example
  "Parana Grains: do not offer <these ships>".

Each note has a start date (the day the rule became visible: the news item, the memo, or the first reply that shows
it) and a scope: it is shown only on emails of its customer, its port or its ship. The system is new:
`V3-hand` (`src/argo/models/system_hand.py`), a fixed notebook that never learns. Check without a model:
`scripts/hand_notes_check.py` (no prompt over 1,024 tokens; the customer and port notes are never dropped).

## What runs, in this order

All model jobs go through the memory guard, one at a time (`scripts/night3.sh`). Old run folders are never
touched. A step that is done is skipped when the night is started again.

| Step | What | Time | New run |
|---|---|---|---|
| 1 | Try 6b and try 8 as plain brains, no notes: the fair "before" numbers (done at 00:53) | 35 min | `ext1-v2-n6b-full`, `ext1-v2-t8-full` |
| 2 | Hand notes (a) and (b) with try 5 | 35 min | `ext1-hand-a-r-full`, `ext1-hand-b-r-full` |
| 3 | Train T1 and T2 on history, check on history/dev | 40 min | `runs/brain2/t1`, `runs/brain2/t2` |
| 4 | Hand notes (a) and (b) with try 6b and with try 8 | 70 min | `ext1-hand-{a,b}-{n6b,t8}-full` |
| 5 | T1 and T2 on the test weeks, no notes | 35 min | `ext1-v2-t1-full`, `ext1-v2-t2-full` |
| 6 | Both together: the better of T1 and T2 with the better note shape | 17 min | `ext1-hand-<a or b>-<t1 or t2>-full` |
| 7 | Weekly retraining on the delta, only if it is built and committed in time | 55 min | `ext1-v4b-delta-full` |
| | The morning table (no model) | 1 min | `runs/night3/report.txt` |

About 5 hours. Watch it: `tail -f runs/night3/night.log`.

## Rules we keep

- **Guesses first.** `docs/writeup/PREDICTIONS_NIGHT3.md`, each part committed before its runs.
- **The two choices of the night are written down before** (`scripts/night3_pick.py`). The delta brain for step 6
  is chosen on old emails (history/dev): the higher overall dev top-1, then more delta emails right. The note
  shape is chosen on the look world: the higher top-1 just after a change of the two try 5 runs.
- **Training uses history only.** T1 and T2 never see the test weeks.
- **The exam world stays closed.** Nothing tonight runs on it. It is built while the night runs (step 0 of the delta
  plan), and only the final runs on Sun 29 Nov open it.
- **Everything here was decided after we had looked at ext-1 many times.** That is why ext-1 is now the look world,
  and why the numbers that count come from the exam world later.

## What is built (all with tests, `make check`: 412 pass, no model in tests)

| What | Code | How to use it |
|---|---|---|
| Delta and safe score | `src/argo/eval/delta.py`, `scripts/delta_scores.py` | `results/delta_scores_ext1.md` |
| Fixed notebook of hand notes | `src/argo/models/system_hand.py`, system `V3-hand` | `brain.hand_notes: <file>` |
| Training on the delta | `scripts/train_brain2.py`: `--delta-mix K`, `--delta-only`, `--start-from`, `--pick all`, `--reference`; dev delta and safe numbers | commands in its docstring |
| The night | `scripts/night3.sh`, `scripts/night3_pick.py`, `scripts/night3_report.py` | configs `configs/ext_v2_*.yaml`, `configs/ext_hand_*.yaml` |

## What tonight does not do

- Paul and Anton's own hand notes (step 2 of the plan). Their files go next to ours in `configs/notes/`, and the
  same six runs can be started with their file.
- T3 (training with notes that do and do not apply), the notebook that writes its own delta notes (step 3), and
  harder training data from the generator (step 5). These wait for the result of tonight.
- Any run on the exam world.
