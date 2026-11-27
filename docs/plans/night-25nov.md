# The first night on the delta (24 to 25 Nov, finished 26 to 27 Nov)

Branch `d/overnight-3b`. Written 25 Nov, 01:00. It acts on `docs/plans/delta-plan.md`, which acts on the
professor's feedback (`docs/tuesday/professor-feedback.md`). Ammar said go and asked Claude to start the night
itself (decision Q1 in `docs/DECISIONS.md`). Claude started part 1 at 00:19 and part 2 at about 01:05.

## What happened

The night ran in two parts. On 25 Nov Ammar needed the laptop at 01:12, so only step 1 and the first run of step 2
ran. On 27 Nov from 00:54 to 03:15 steps 2b to 6 ran. Step 7 was skipped: the weekly retraining on the delta is not
built on this branch. Then Claude added step 8 (03:19 to 03:45), a test chosen after looking at the night's numbers,
with its guesses committed first. On 27 Nov at 07:30 the fix for points 2 and 4 below was built and measured
without a model (point 6); its two model runs (step 9) are ready but not run yet. Morning table: `runs/night3/report.txt`. Delta and safe score of every run, also
by rule: `results/delta_scores_ext1.md`.

| Run | Stream all | Stream delta (n = 100) | Stream safe (n = 231) | After a change, all | After a change, delta (n = 243) |
|---|---:|---:|---:|---:|---:|
| Calculator | 69.8 | 0 | 100 | 59.5 | 0 |
| Trained model (try 5) | 69.5 | 1 | 99.1 | 59.5 | 0.8 |
| Try 6b, no notes | 66.2 | 3 | 93.5 | 56.3 | 4.9 |
| Try 8, no notes | 71.3 | 6 | 99.6 | 58.2 | 0.4 |
| Hand notes (a) + try 5 | 76.1 | 24 | 98.7 | 63.3 | 12.8 |
| Hand notes (b) + try 5 | 74.3 | 20 | 97.8 | 61.3 | 8.6 |
| Hand notes (a) + try 6b | 36.9 | 61 | 26.4 | 27.7 | 58.0 |
| Hand notes (b) + try 6b | 52.3 | 47 | 54.5 | 39.8 | 39.9 |
| Hand notes (a) + try 8 | 51.4 | 44 | 54.5 | 35.8 | 44.4 |
| Hand notes (b) + try 8 | 63.4 | 20 | 82.3 | 49.7 | 17.7 |
| Hand notes (c) + try 6b (step 8) | 71.9 | 46 | 83.1 | 59.0 | 31.3 |
| **Hand notes (c) + try 8 (step 8)** | **76.7** | **48** | **89.2** | **67.7** | **48.6** |
| T1 (1 delta to 1 normal), no notes | 50.8 | 5 | 70.6 | 41.3 | 11.1 |
| T2 (delta only), no notes | 33.2 | 56 | 23.4 | 24.3 | 60.1 |
| Hand notes (a) + T1 (step 6) | 53.2 | 13 | 70.6 | 44.8 | 14.0 |
| Limit: every written rule known (B4) | 87.0 | 57 | 100 | 87.2 | 68.7 |
| **Hand rules in code, no model (point 6)** | **98.5** | **95** | **100** | **89.8** | **74.9** |

Shape (c) is shape (a) without its two wide notes (`configs/notes/look_claude_c.yaml`, see point 2).

### What we learned

1. **The model can use rules if the notebook holds good ones, but only partly.** Hand notes (a) + try 5 lift the
   delta from 1 to 24 of 100 and keep the safe emails (98.7). Hand notes (c) + try 8 get 48 of 100, but lose 10
   points on the safe emails (89.2). On all test emails the two are the same: +0.6 points (range −4.8 to +5.7).
   Just after a change (c) + try 8 is 4.3 points higher (range −0.2 to +8.8): probably better, not sure yet.
2. **A brain that follows notes cannot check the condition inside a note.** The ballast note ("no ship with more
   than 4,500 nm ballast") has no scope, so it is on 250 of the 331 stream emails. Try 6b and try 8 then decline
   good ships: hand notes (a) + try 6b answered "no ship" on 161 of its 170 wrong safe emails, each time with the
   ballast note in the prompt. Without the two wide notes (ballast, EU carbon cost: shape (c)) the safe score went
   from 26.4 to 83.1 (try 6b) and from 54.5 to 89.2 (try 8). So a rule that needs a number from the table belongs in
   code (a filter, like the V4a-filter extra), and the notes stay narrow.
3. **Try 8 hears "decline" in every note.** 22 of its 25 wrong safe emails with notes (c) are Maghreb Milling
   emails: the note says "not Elbe Trader, take the next ship", and try 8 says "no ship". Try 5 is the opposite: it
   follows "take another ship" (Parana 13 of 28) but almost never "decline" (blocked customer 0 of 14, closed port 2
   of 20). Try 8 gets blocked customer 14 of 14 and closed port 20 of 20.
4. **Training on more delta emails did not help.** T1 gets 79.8 on old emails (bar 87.1, try 5 89.1) and 50.8 on the
   test weeks. T2 learned to decline: 0 of 140 safe on old emails, 23.4 safe on the test weeks. Both learned "line A
   is often wrong", but not when. Without the reason in the prompt (the news, the memo, a note), a delta email looks
   like any other email, so more copies of the same 136 delta emails cannot fix it. The next training needs the
   reason in the prompt: T3 of the delta plan (training with notes that do and do not apply), with more such
   examples from the generator (step 5). T1 and T2 stay on this laptop (`runs/brain2/t1/best`, `t2/best`), not in git.
5. **Guesses** (`docs/writeup/PREDICTIONS_NIGHT3.md`): part 2 was too hopeful about the safe emails. Every run with
   try 6b, try 8, T1 or T2 came in below my range on all and safe emails; I did not expect one note with no scope to
   make them decline almost everywhere. T1 and T2 were also below on old emails (79.8 and 37.4 against 84 to 89 and
   70 to 88). Hand notes (b) + try 5 landed inside on all test emails and just below just after a change. Part 3 (step 8): 8 of the 10 numbers
   inside the ranges; try 6b just after a change was below (59.0 against 60 to 72; delta 31.3 against 45 to 60).
   Part 4 (rules in code): far above my range on the stream (98.5 against 84 to 93; delta 95 against 70 to 92).
6. **The fix, measured: the rules in code.** New system `V3-hand-filter` (`src/argo/models/system_hand.py`): code
   applies every hand note it can check, and the model never sees those notes. Closed port and blocked customer
   give "no ship". Scrubber ships, ships over the age or ballast limit and a ship named after "not" go out of the
   table. Without a model (the first line of the cleaned table, `scripts/no_model_run.py`): 98.5 on all test emails,
   95 of 100 delta, 231 of 231 safe; just after a change 89.8 (delta 74.9, safe 100). That is +22.4 points over hand
   notes (a) + try 5 (range +17.8 to +26.9) and +11.5 over B4 (+8.1 to +15.1). The 5 misses are 3 Parana emails
   before its note starts (17 Oct) and the 2 EU carbon emails. **The big catch:** Claude wrote these notes after
   seeing which rules make the delta, so this is the ceiling for "the notebook holds the right rules", not a fair
   score. It shows where the open problem is: not in using the rules, but in writing them into the notebook from
   the news, memos and corrections. The learned notebook with the old filter (V4a-filter) gets 81.3 / 59 / 90.9.

### What next

- **Build the exam world** (step 0 of the delta plan). There Paul and Anton write the hand notes from its public
  material, without seeing the error analysis, and `V3-hand-filter` runs on them. That is the fair test of point 6.
- **The notebook writer** (step 3 of the plan): turn news, memos and corrections into notes that code can check.
  Score it by how many of the 7 hand rules it finds, and how soon after they become visible.
- The EU carbon cost can go to code too (it needs the fuel per day, which is public). Then the model only ranks.
- T3 (training with notes) only for rules code cannot check.
- Step 9 (rules in code + try 5, + try 8) is ready with its guesses: `bash scripts/night3.sh`, 26 minutes.
- The helpers' work of 25 Nov (the delta list, the weekly retraining on the delta) is still on branch
  `wip/night-25nov-unreviewed`, not reviewed.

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
| 7 | Weekly retraining on the delta, only if it is built and committed in time (skipped: not built here) | 55 min | `ext1-v4b-delta-full` |
| 8 | Added 27 Nov after the night: hand notes (c) with try 6b and with try 8 | 26 min | `ext1-hand-c-{n6b,t8}-full` |
| 9 | Added 27 Nov 07:30: rules in code (`V3-hand-filter`) with try 5 and with try 8 (not run yet) | 26 min | `ext1-handfilter-a-{r,t8}-full` |
| | The morning table (no model) | 1 min | `runs/night3/report.txt` |

It took about 3.5 hours. Watch it: `tail -f runs/night3/night.log`.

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
