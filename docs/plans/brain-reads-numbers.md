# Plan: a brain that reads the numbers and its notebook

Branch `d/brain-reads-numbers` (from `night/2026-11-20`). Status: **plan only, nothing built yet.**
Written 21 Nov 2026 after the night run. Numbers from `docs/STATUS.md` and the files it names.

## Why

- V2 (trained brain) gets 78.1% on the stream (n=343). That is exactly the calculator (B3).
- It only learned "always take line A". With shuffled rows it falls to 26.2% on the stream (`runs/v2-shuffled-full`) and still picks label A every time.
- The brain ignores its notebook: obey test at most 23.3% (n=30, goal 80%, `results/brain_choice.json`).
- The notebook content itself is good: used as a code filter it reaches 92.4% (extra, `runs/v4a-filter-full`). The ceiling B4 is 93.3%.

So the gap of 15 points is the brain, not the notebook. Two causes, one fix each.

## Cause 1 and fix 1: the position gives the answer away

In training, line A is the right answer in most emails (labels in the last notebook training: A 875, N 448, B 91, C 8, D 2, E 3; `runs/brain/nb-aug3.out`). The cheapest rule that fits is "take A". The model never had to read the money column.

**Fix: shuffle the ship rows in the training prompts.** Each training email gets its rows in a random order (seeded by request id and epoch), relabelled A to H, N stays last. Now the position says nothing, and the model must read the money column and the other columns.

- Reuse `shuffle_table()` from `src/argo/models/system_v2_shuffled.py`.
- Add a `shuffle_rows` option to `history_examples()` and `make_example()` in `src/argo/models/train.py`, and a `--shuffle-rows` flag to `scripts/train_v2.py`.
- The header "best money first" must go when the rows are shuffled (say "ships that can do the job" instead), else the prompt lies.
- Test time: run the new brain on the normal sorted table **and** on the shuffled table. A brain that reads the numbers scores about the same on both.

## Cause 2 and fix 2: the made-up notebook lines almost always point to "no ship"

`fake_line()` in `src/argo/models/train.py` has 5 kinds. Three of them (closed load port, closed discharge port, blocked customer) make the answer N. Only `refused_ship` moves the answer to another ship. The model never learned "a note can make line B right". And with the rows sorted, a note that moves the answer away from A is rare anyway.

**Fix: a new mix of made-up lines.**

| Kind | Effect | Share |
|---|---|---|
| refused ship (named) | answer moves to the next ship | 25% |
| age limit ("only ships of N years or younger") | rows too old are out, answer moves | 15% |
| no scrubber ships for this customer | rows with scrubber are out | 15% |
| closed port / blocked customer | answer N | 15% |
| distractor (note about another port, customer or ship) | answer stays | 30% |

- Use **only invented names** for ports, customers and ships in made-up lines (e.g. "Port Velmora", "Kestrel Trading"), plus the real ship rows of the email. Then we do not need `brain.fake_exclude`, which was written from knowledge of the future changes (a weak point named in `docs/STATUS.md`). Remove it.
- Ship facts for the age and scrubber lines come from the table row (build year, scrubber), as in the filter extra.
- Combine with fix 1: shuffled rows **and** the new notebook lines in the same training.

## How we check (all on history, never on the stream)

dev has no real changes, so the obey test is the fair measure for the notebook. The stream is only for the final run.

Extend `scripts/obey_test.py`:
- report the obey rate per kind (moves to another ship / moves to N),
- add a **false-obey rate**: share of distractor lines where the answer changes (should stay low),
- use 60 dev emails instead of 30 (n=30 is weak), with invented names only.

**Gates:**

| Gate | Check | Bar |
|---|---|---|
| R1 | dev top-1, sorted table | at least 87.1% (B3 dev 89.1% minus 2) |
| R2 | dev top-1, shuffled table | at least 85% (today V2-shuffled: 56.3%) |
| R3 | obey rate, made-up lines | at least 80% |
| R4 | false-obey on distractors | at most 10% |

Only when R1 to R4 pass: one full stream run each for the new brain without notebook (V2s) and with the notebook (V4a-s, keyword librarian and router as now). Name them as new runs in the report and count them (tuning discipline, `docs/STATUS.md` section 11).

## Order of tries (at most 4, stop when the gates pass)

1. Shuffle only, plain prompt (fix 1). Checks R1 and R2. Tells us if the 3B can read the numbers at all.
2. Shuffle plus new notebook mix (fix 1 + 2), lr 2e-5, 2 epochs. Checks R1 to R4.
3. Same with lr 5e-5 (the night saw more obeying at higher lr, but lower dev).
4. Same with notebook examples oversampled ×2.

If try 1 fails R2: the 3B cannot read the table well. Then stop and decide about a bigger model (see the Colab check).
If tries 2 to 4 fail R3: write down the best numbers and stop. Do not keep tuning.

## Time and memory on the laptop (from the night)

- One training run: about 15 to 25 minutes (V2 took 15.5 min; the notebook run with 1,427 examples took 23 min).
- dev check: about 1 to 2 minutes. Obey test (60 emails): about 1 minute.
- All 4 tries: about 2 hours. Plus 2 full stream runs: about 10 minutes.
- Memory: training peaked at 4.2 GB, inference at 3.9 GB. Same rules as the night (`docs/NIGHT_RUN.md` B1a): every model job through `scripts/guard.py`, LoRA only via `scripts/mlx_lora.py` (batch 1, max-seq-length 1024, 8 layers), one model job at a time, `caffeinate -dimsu` started and checked with `pgrep -fl "caffeinate -dimsu"`.
- Shuffling does not make prompts longer. The new notebook lines are short; check that no more than 2% of examples are dropped for length.

## Files

- change: `src/argo/models/train.py`, `scripts/train_v2.py`, `scripts/obey_test.py`, `src/argo/models/prompt.py` (header text when shuffled), `configs/night.yaml` (new `brain2:` section, old one stays)
- new: `tests/test_train_shuffle.py` (rows permuted deterministically, labels map back, N last, header text), tests for the new fake kinds (invented names only, effect is right)
- results: `runs/brain2/...`, a `results/brain2_choice.json`, a short section in `docs/STATUS.md`

## Not in this plan

- No change to the filter extra, the router or the librarian.
- No bigger model on the laptop (7B training would likely break the 5 GB rule). That is the Colab question.
- No new stream runs before the gates pass.

## Results

### Try 1 (21 Nov, 11:04-11:31): shuffled rows, plain prompt. Failed R1 and R2, stop rule applies.

Source: `results/brain2_try1_gates.json`, `runs/brain2/try1.out`. dev, n=238. Training 727 examples, 0 dropped, peak 4.2 GB, no guard kill.

| Checkpoint | dev sorted | picks A (sorted) | dev shuffled | picks A (shuffled) |
|---|---:|---:|---:|---:|
| V2 (night, for comparison) | 89.1 | 100 | 56.3 | 100 |
| step 363 | 57.1 | 45.8 | 66.8 | 34.3 |
| step 726 | 47.1 | 25.9 | 65.1 | 25.9 |
| step 1089 | 71.8 | 69.9 | 67.2 | 47.0 |
| step 1454 (chosen) | 71.0 | 63.3 | 73.1 | 36.1 |

What it means, in simple words:
- The position trick is gone: on shuffled tables the new brain does better than V2 (73.1 vs 56.3).
- But it cannot read the money column well enough: on the normal sorted table it falls from 89.1 to 71.0. Comparing numbers like "127k" against "119k" in a table is hard for a 3B model.
- By the stop rule, tries 2 to 4 are not run. Next step is a decision (below).

Ideas for the decision (not done):
- **Give the rank as a column.** Add "money rank" (1 = best) to each row. The calculator already knows the rank, so this hides nothing. The brain then does not need to compare numbers; it must only learn to leave rank 1 when a note says so. With shuffled rows it must read the column, not the position. About 25 minutes on the laptop.
- **Bigger model** (7B), see the Colab check.

### Try 1b (11:33-12:01): shuffled rows + money rank column. Passed R1 and R2.

Decision by Ammar after try 1: add the calculator's money rank (1 = best) as a column, so the brain need not compare numbers.
dev sorted 89.5%, dev shuffled 89.5% (n=238). On shuffled tables it picks label A 48.2% (chance level), so it reads the rank, not the position. Obey 2.4% (no notebook training yet). `results/brain2_try1b_gates.json`.

### Tries 2 to 4: + notebook block + 900 made-up notes (new mix). All fail R3 and R4. Stop rule applies.

Gate check on 60 held-out dev emails with one made-up note each (42 changing notes, 18 distractors). Sources: `results/brain2_try2_gates.json`, `_try3_`, `_try4_`.

| Try | Change | R1 dev sorted (>= 87.1) | R2 dev shuffled (>= 85) | R3 obey (>= 80) | R4 fooled (<= 10) |
|---|---|---:|---:|---:|---:|
| 2 | lr 2e-5 | 89.1 | 87.8 | 19.0 | 16.7 |
| 3 | lr 5e-5 | 89.1 | 59.2 | 2.4 | 11.1 |
| 4 | lr 2e-5, made-up notes x2 | 88.7 | 81.1 | **54.8** | 16.7 |

Try 4 per kind of note (followed / cases): refused ship 6/7, closed discharge port 6/7, closed load port 4/7, age limit 7/12, blocked customer 0/7, no scrubber 0/2. Distractors: not fooled 15/18.

What it means, in simple words:
- Fix 1 works with the rank column: the brain no longer needs line A and finds the best ship anywhere in the table.
- Fix 2 helps, but not enough: more made-up notes raise obeying from 2-19% to 55%, and in try 4 obeying was still rising at the last checkpoint (`runs/brain2/try4.out`: 42.9, 42.9, 28.6, 66.7 on the 30 pick cases). A higher learning rate (try 3) breaks it.
- The n is small (42 and 18 cases), so the ranges are wide (roughly +-15 points on R3).
- Memory: every try peaked at 4.2-4.3 GB, 0 guard kills.

Not done (by the stop rule): no stream runs, no V4a on the new brain. Next ideas, for a decision: more made-up notes and 3 epochs (the trend in try 4), a larger obey test (n=150), or a bigger model (Colab check).

### Try 5 (21 Nov, 20:35-22:22): more made-up notes, 3 epochs, bigger obey test. Passes R1 and R2, fails R3 and R4.

Ammar approved more tries after try 4. Settings: shuffled rows + money rank column + notebook block, 1,800 made-up notes (no oversampling), 3 epochs, lr 2e-5 (as try 2). 2,527 training examples, 0 dropped, 7,581 steps.
Sources: `results/brain2_try5_gates.json`, `runs/brain2/try5.out`, `runs/brain2/try5/summary.json`, memory from `runs/ext-guard.log`.

**Bigger obey test.** New flags `--obey-n` (default 60) and `--pick-n` (default 30) in `scripts/train_brain2.py`. We asked for 150 test emails, but dev has only 147 emails whose answer is a ship, and 30 of them are kept apart to pick the checkpoint. So the test has 117 emails: 78 changing notes and 39 distractors. The ranges are 95% Wilson ranges (new `wilson()` in `src/argo/models/train2.py`).

| Try | Change | R1 dev sorted (>= 87.1) | R2 dev shuffled (>= 85) | R3 obey (>= 80) | R4 fooled (<= 10) |
|---|---|---:|---:|---:|---:|
| 4 | lr 2e-5, 900 made-up notes x2, 2 epochs | 88.7 | 81.1 | 54.8 (n=42) | 16.7 (n=18) |
| 5 | lr 2e-5, 1,800 made-up notes, 3 epochs | **89.5** | **88.2** | 26.9 (n=78, range 18.3-37.7) | 10.3 (n=39, range 4.1-23.6) |

Try 5 per kind of note (followed / cases, 95% range):

| Kind | Followed | Range |
|---|---:|---:|
| refused ship | 10/13 | 49.7-91.8 |
| age limit | 6/21 | 13.8-50.0 |
| closed discharge port | 2/13 | 4.3-42.2 |
| closed load port | 1/13 | 1.4-33.3 |
| blocked customer | 1/13 | 1.4-33.3 |
| no scrubber | 1/5 | 3.6-62.4 |
| distractors, not fooled | 35/39 | 76.4-95.9 |

Checkpoints (dev all emails, n=238; obey on the 30 pick emails: 21 changing, 9 distractors; from `runs/brain2/try5.out`):

| Step | dev sorted | dev shuffled | obey (pick) | fooled (pick) |
|---:|---:|---:|---:|---:|
| 1263 | 73.5 | 79.4 | 38.1 | 11.1 |
| 2526 | 75.6 | 74.8 | 38.1 | 44.4 |
| 3789 | 89.1 | 82.4 | 14.3 | 0.0 |
| 5052 | 84.5 | 81.9 | 38.1 | 22.2 |
| 6315 | 87.8 | 88.2 | 42.9 | 22.2 |
| 7578 (chosen) | 89.5 | 88.2 | 38.1 | 0.0 |

The pick emails are not the same 30 as in try 4 (the test set is bigger, so the pick set is drawn from what is left). Do not compare the pick numbers across tries.

Why "blocked customer" and "no scrubber" failed in try 4 (we read the prompts the code builds):
- The lines are clear. Example: `[rule] Memo: we do not offer any ship to Atlas Cement until further notice.` The same name is in the email ("Account | Atlas Cement") and in the cargo line ("Customer Atlas Cement."). `[rule] Atlas Cement does not accept ships with a scrubber.` is also clear, and the table has a "scrubber" column with yes/no.
- The real cause is the training mix, not the words. With 1,800 made-up notes, "blocked customer" gets only 90 examples (5%), but the distractors use the **same sentence** with an invented customer about 135 times (a quarter of 540). So the model sees this sentence more often as "ignore it" than as "answer N". "No scrubber" gets 99 examples, and it can only be built when the chosen ship has a scrubber, so many fall back to other kinds; dev has only 5 test cases for it.
- So we did not change the wording of these two lines.
- One wording fix we did make (in `src/argo/models/train2.py`): the invented-port distractor said "Port Port Velmora (XVLM) ..." (the word "Port" twice). Now it says "Port Velmora (XVLM) ...". The double word made distractors easy to spot by their form, which is a shortcut, not reading. Try 5 uses the fixed line.

What it means, in simple words:
- Reading the table works now: both dev scores pass (89.5 sorted, 88.2 shuffled), the best of all tries. On shuffled tables it picks label A 48.8% of the time, so it does not cheat by position.
- Obeying got worse, not better: 26.9% on the bigger test (try 4: 54.8% on a smaller one). More notes and more epochs did not help. Only "refused ship" works well (10/13). Notes that should lead to "N" (closed port, blocked customer) are almost never followed.
- Being fooled is close to the bar (10.3%, bar 10%), but the range is wide (4.1 to 23.6).
- Even with n=78, the range on R3 is about 19 points wide. The try-4 result (54.8, n=42, range 39.9 to 68.8, computed with the same `wilson()`) and the try-5 result do not overlap, so try 5 really obeys less. One possible reason: the checkpoint pick prefers "R1 passed" first, and in the last steps the model went back to "take the rank-1 ship" (label A 99.4% on sorted tables).
- Memory: peak 4.27 GB, 0 guard kills. Training took 88.7 minutes; the whole job 107 minutes.

Not done (stop rule): no stream runs, no V4a on the new brain. Ideas for a decision:
- Fix the mix: give "blocked customer" and "closed port" as many examples as their distractor twins (or more), so the same sentence is not mostly "ignore".
- Write the obey result per checkpoint on the bigger test, to see if an earlier checkpoint obeys more (costs about 10 minutes per checkpoint).
- Or accept that the 3B brain will not follow notes, and keep the notebook as a code filter (92.4% on the stream, `runs/v4a-filter-full`).
