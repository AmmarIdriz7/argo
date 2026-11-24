# Morning report: extended run, 21 to 22 Nov 2026

Written Sun 22 Nov. Brought up to date on 24 Nov: the runs of the night of 23 to 24 Nov (four quick fixes on the test weeks) are in point 6 of the box below, section 7, the new section 7b and section 13; the old numbers did not change. Worktree `/Users/ammaridriz/argo-brain2`, branch `a/ext-data` (the night runs of section 7b: branch `d/overnight-3b`). Same spirit as `docs/STATUS.md` (the night run). Data: our own extended worlds ext-1 and ext-seed2 (`docs/DATA_EXT.md`), not Paul's version 2. Model: Qwen2.5 3B Instruct, 4-bit, MLX, on the laptop. No model was loaded to write this page; every number comes from a file named next to it.

> **Read this first**
>
> 1. **What ran:** all 24 jobs, all exit 0, 0 killed by the memory guard, highest memory 4.75 GB. One stop: the laptop hibernated at 1% battery from 22:54 to 23:23 and then went on. Nothing was lost. **Later on 22 Nov:** 2 more jobs, the forgetting replication on ext-seed2 (V4b replay and no replay, 05:32 to 06:11, both exit 0, peaks 4.60 and 4.52 GB; `runs/ext/queue_seed2_v4b.log`, `runs/ext-guard.log`).
> 2. **Main number:** the notebook used as a filter (extra, but **predicted before it ran**) gets **81.3%** on ext-1 against **69.8%** for the calculator: +11.5 points (range 6.3 to 16.6, n=331). On the replication world ext-seed2 it is only +3.9 (range −0.6 to 8.4): **not clear**.
> 3. **The planned systems still do not beat the calculator.** The new brain no longer just takes the first row: with shuffled rows it still picks the calculator's best ship 90.3% of the time. It does this by reading the money rank column (1 = best), which the shuffled rows still carry, so this does not show that it compares the money numbers itself. And V2-r = calculator (−0.3 points). The planned notebook version V4a-r is worse (−5.4).
> 4. **Forgetting: it did NOT replicate.** On ext-1, retraining without replay cost 6.3 points on the stream against replay (range 3.3 to 9.7, n=331). It all came from one week: in week 6 the no-replay brain took line B on 29 of 30 emails. **On ext-seed2 the same pair gives +0.6 (range −1.3 to 2.3, n=308): no clear difference**, and the no-replay brain had **no collapse week** (week 6: 31/36, the same as replay; line B on 0 of 29). So the ext-1 result is **one collapse in one world**. Replay is cheap insurance, not a measured stable effect (section 4, "Forgetting replication"). Note: the seed2 V4b runs had **no registered prediction** (added after the ext-1 result).
> 5. **Predictions:** 21 of 23 predicted numbers and 39 of 48 change-exam cells landed inside their range (41 of 48 if the results are first rounded to whole points), but only 15 of 34 "clear / not clear" verdicts were right (section 9). **To decide:** section 12. **Where to click:** `results/paper/ext1_F1_stream_top1.png`, `results/paper/F8_replication.png`, `results/paper/ext1_F7_forgetting.png`, `results/paper/seed2_F7_forgetting.png`, `results/table.md`.
> 6. **A brain trained to follow notes follows every note, and weekly retraining repaired it (four quick fixes, thought of after the results, run in the night of 23 to 24 Nov; section 7b).** Try 6b with the note rule (only notes about this email) said "no ship" on **236 of 277** stream emails and fell to **40.8** on the stream (n=331) and **25.8** on the change exams, round own (n=600), against 69.8 and 59.5 for the calculator; the same in ext-seed2 (41.6 / 23.5). Try 8, trained with near misses, failed the note test (56 of 78) and as an extra got 61.3 / 48.7, and using every correction 10 times in the weekly retraining changed nothing clearly (70.7 / 57.2). Both together (try 6b + note rule + every correction 10 times) was back after the first retraining: **72.5** on the stream, +2.7 against the calculator (range −1.8 to 7.6, **not clear**) and +5.1 against the old V4c-r (0.6 to 9.7, clear), but 58.8 on the change exams, so no gain just after a change.

Words (same as `docs/STATUS.md`, plus a few new ones):
- **Stream:** the 8 pretend weeks of emails. Argo answers, then the person corrects it. ext-1 has 331 stream emails, ext-seed2 has 308.
- **Top-1:** how often Argo's first choice is the right ship (or "no ship" when that is right).
- **n:** how many emails a number is based on. **n below 20 = too few to trust** (marked ⚠).
- **Range:** 95% bootstrap range over emails (from `scores.json`), unless the line says "Wilson range" (for a count like 87/98).
- **Paired bootstrap:** compare two systems on the *same* emails. "Points better" with a range. **Clear** = the range does not include 0. If the range touches 0 (like 0.0 to 12.0), it is not clear.
- **Calculator (B3):** always take line A, the ship with the best money. **The bar to beat.** **Ceiling (B4):** calculator plus the written rules, taken from the hidden truth.
- **Weekly exam:** extra emails asked each week, no feedback (ext-1 n=189, ext-seed2 n=214).
- **Old-skills exam (retention):** old emails from before the stream (ext-1 n=98, ext-seed2 n=89), asked in week 0, and for systems whose brain changes also after week 4 and week 8.
- **Change exams:** for each of 6 changes, 50 emails where the change **decides** the answer and 50 **control** emails where it does not. **Clean control** = a control that no change decides. **Round `own`** = asked at the date of the change. **Round `end`** = asked again after week 8. Alexandria closes has no `end` round (the port is open again by then). So change@own n=600, change@end n=500.
- **Brain2 / "-r":** every brain system with "-r" uses the new adapters from `docs/plans/brain-reads-numbers.md` and a money rank column in the table (1 = best money). Plain brain (V2-r, V4b-r) = try 5 (`runs/brain2/try5/best`). Notebook brain (V3-r, V4a-r, the filters, V4c-r) = try 4 (`runs/brain2/try4/best`). Source: `configs/jobs_ext.yaml`, `configs/ext_r.yaml`.
- **Post-hoc (extra):** built after we saw the night results. This is true for **V3-filter-r, V4a-filter-r, the brain2 adapters and the rank column** (so for every "-r" system), for the control test, for the four quick fixes, try 6b, try 8 and every run of section 7b (the guesses for the night's checks and runs were committed before they ran, `docs/writeup/PREDICTIONS_NIGHT2.md`), and for the extended worlds themselves. **But** the ext results of the "-r" systems, the filters included, were **predicted before they ran** (`docs/writeup/PREDICTIONS_EXT.md`, written 23:48, committed in `666a7ad` at 00:09:37). **One exception:** ext1-v2r-full had already started at 23:36:58 when the predictions were written, and it finished at 23:54:07, before the commit (`runs/ext/queue.log`). So the V2-r ext-1 prediction is not a clean prediction: git cannot show that its result was not seen. ext1-v3r-full was running at commit time (ended 00:11:43). Every other model job started after the commit. The control test was not predicted.

---

## 1. What ran

Source: `runs/ext/queue.log` (times, exit codes), `runs/ext-guard.log` (memory peaks), `runs/ext/queue.out`, `runs/ext-mem.log` (free memory every 30 s).

**Queue:** started Sat 21 Nov 22:54:03, ended Sun 22 Nov 04:55:53 (6 h 2 min). `"queue_end", "ran": 24`. Every job exit 0, `killed_by_guard: false` for all 24.

| # | Job | What | Minutes | Memory peak (GB) |
|---:|---|---|---:|---:|
| 1-6 | ext1-b0 ... ext1-b5 | baselines B0 to B5 (no model) | 0.1 each | 0.01 |
| 7 | ext1-v1-full | V1, base model | 42.5 (of which about 29 asleep, see below) | 3.83 |
| 8 | ext1-v2r-full | V2-r, plain brain (try 5) | 17.1 | 3.97 |
| 9 | ext1-v3r-full | V3-r, notebook with news + documents (try 4) | 17.6 | 4.00 |
| 10 | ext1-v4a-r-full | V4a-r, notebook + corrections (try 4) | 19.6 | 3.96 |
| 11 | ext1-v4a-filter-r-full | V4a-filter-r (extra) | 17.0 | 3.98 |
| 12 | ext1-v3-filter-r-full | V3-filter-r (extra) | 14.3 | 3.97 |
| 13 | ext1-v4b-replay-r-full | V4b-r, weekly retrain with replay (2 old per new) | 29.7 | 4.58 |
| 14 | ext1-v4b-noreplay-r-full | V4b-r, weekly retrain, no replay | 21.8 | 4.47 |
| 15 | ext1-v4c-r-full | V4c-r, retrain + notebook + router | 27.3 | 4.63 |
| 16 | ext1-v4c-move-r-full | V4c-move-r, notes move to the brain | 58.7 | **4.75** (highest) |
| 17-18 | seed2-b3, seed2-b4 | baselines on ext-seed2 | 0.1 each | 0.00 / 0.01 |
| 19 | seed2-v2r-full | V2-r | 16.2 | 3.98 |
| 20 | seed2-v4a-r-full | V4a-r | 18.9 | 3.98 |
| 21 | seed2-v4a-filter-r-full | V4a-filter-r (extra) | 14.4 | 3.98 |
| 22 | seed2-v4c-r-full | V4c-r | 28.4 | 4.68 |
| 23 | ext1-v2r-shuffled-full | V2-r with shuffled rows (shuffle test) | 15.5 | 3.96 |
| 24 | brain2-obey-compare | obey test, try 4 and try 5 on the same 117 emails | 2.0 | 3.83 |

- Sum of job times: 361.8 minutes (`runs/ext/queue.log`, field `seconds`).
- Every run has all its emails: 1,718 decisions for ext-1 runs without retrain, 1,914 with retrain (the old-skills exam is asked 3 times); 1,711 / 1,889 on ext-seed2 (`n_decisions` in each `runs/<id>/scores.json`).
- Free memory: lowest 4.49 GB (22:54:40), memory pressure normal in all 666 checks from 22:54 to 04:56 (`runs/ext-mem.log`).
- Jobs 23 and 24 were added to the job list while the queue ran (critique item 5; in git they first appear in `666a7ad`, 00:09). Their predictions were written before they ran (they started at 04:38 and 04:53).
- Not queue jobs, but in the guard log: training of brain try 5 (20:35 to 22:22, peak 4.27 GB) and two smoke runs (22:43 to 22:47). They are not used for any claim here.

### The battery incident (22:54 to 23:23) and the battery guard

- At 22:54:50 macOS put the laptop into "Low Power Sleep" with the battery at **1%** and the power log saying "Using Batt". It woke from hibernation at 23:23:42 ("Using AC", 8%). Source: the macOS power log (`pmset -g log`, read 22 Nov). Our memory log has the same hole: no line between 22:54:40 and 23:23:45 (`runs/ext-mem.log`).
- The charger is weak (27 W). Under GPU load the battery drained even with the cable in (commit `83d2b08`).
- What it cost: about 29 minutes of time inside job 7 (V1). V1 then finished normally (exit 0, all 1,718 decisions in `runs/ext1-v1-full/scores.json`). The 6 baseline jobs had finished at 22:54:28, before the sleep.
- **The battery guard** (`scripts/battery_pause.py`, committed 01:10 in `83d2b08`): every 60 s it reads the battery. At 3% or less it pauses the running model job (SIGSTOP) so the laptop can charge; at 12% it lets it go on (SIGCONT). A paused job loses nothing. It writes to `runs/ext/battery.log`.
- **That file does not exist.** So the guard never paused a job. (From the files alone we cannot tell if the guard was running all night or not. It is not running now.)

---

## 2. Main table, ext-1

Source: `runs/ext1-<id>-full/scores.json` (`splits.<split>.all`, `splits.retention.by_week`). Top-1 % with range. Retention: right / n per round, Wilson range in the next table.

| System | Planned? | Stream (n=331) | Weekly (n=189) | Change, round own (n=600) | Change, round end (n=500) | Old skills w0 / w4 / w8 (n=98 each) |
|---|---|---|---|---|---|---|
| B0 random | planned | 31.1 (26.0-36.3) | 27.0 (20.6-33.3) | 14.0 (11.3-17.0) | 13.6 (10.8-16.6) | 57 |
| B1 always "no ship" | planned | 32.3 (27.2-37.5) | 32.8 (26.5-39.7) | 20.7 (17.7-24.0) | 14.8 (11.8-18.0) | 44 |
| B2 cheapest ship | planned | 42.0 (36.9-47.1) | 36.0 (29.1-42.3) | 30.7 (27.0-34.5) | 33.2 (29.2-37.4) | 70 |
| **B3 calculator** | planned | **69.8** (64.7-74.6) | **68.8** (61.9-75.1) | **59.5** (55.5-63.5) | **62.8** (58.2-67.0) | 87 |
| **B4 ceiling** | planned | **87.0** (83.4-90.6) | **85.2** (79.9-89.9) | **87.2** (84.3-89.8) | **86.2** (83.0-89.0) | 91 |
| B5 right answer | planned | 100.0 | 100.0 | 100.0 | 100.0 | 98 |
| V1 base model | planned | 32.6 (27.5-37.8) | 32.3 (25.9-38.6) | 20.7 (17.5-24.0) | 14.8 (11.8-18.0) | 52 |
| V2-r plain brain | planned system, post-hoc brain | 69.5 (64.4-74.6) | 68.8 (61.9-75.1) | 59.5 (55.5-63.5) | 63.0 (58.4-67.2) | 87 |
| V2-r, shuffled rows | shuffle test | 65.6 (60.4-70.4) | 65.6 (58.7-72.0) | 55.7 (51.7-59.8) | 58.6 (54.2-62.8) | 83 |
| V3-r notebook: news + docs | planned system, post-hoc brain | 66.5 (61.3-71.3) | 68.3 (61.4-74.1) | 58.5 (54.5-62.5) | 63.6 (59.0-67.6) | 86 |
| V4a-r notebook + corrections | planned system, post-hoc brain | 64.4 (59.2-69.8) | 64.6 (57.1-71.4) | 58.5 (54.3-62.2) | 60.8 (56.2-65.2) | 86 |
| V4b-r retrain + replay | planned system, post-hoc brain | 67.7 (62.5-72.5) | 67.2 (60.3-73.5) | 57.7 (53.7-61.7) | 62.8 (58.2-67.0) | 87 / 87 / 87 |
| V4b-r retrain, no replay | planned system, post-hoc brain | 61.3 (55.9-66.5) | 60.8 (53.4-67.7) | 50.7 (46.8-54.7) | 62.8 (58.2-67.0) | 87 / 87 / 87 |
| V4c-r retrain + notebook | planned system, post-hoc brain | 67.4 (62.2-72.5) | 68.3 (61.9-74.6) | 60.2 (56.3-64.0) | 61.4 (57.0-65.6) | 86 / 86 / 90 |
| V4c-move-r | planned (first version), post-hoc brain | 67.7 (62.5-72.5) | 68.8 (62.4-75.1) | 61.2 (57.2-65.2) | 61.2 (56.6-65.4) | 86 / 85 / 80 |
| *V3-filter-r* | *extra, post-hoc, predicted* | *75.8 (71.3-80.4)* | *76.2 (70.4-82.0)* | *72.5 (69.0-76.0)* | *73.6 (69.6-77.4)* | *86* |
| *V4a-filter-r* | *extra, post-hoc, predicted* | ***81.3** (77.0-85.2)* | ***83.1** (77.8-88.4)* | ***75.3** (72.0-78.8)* | ***73.0** (69.0-77.0)* | *86* |

Old-skills exam with Wilson ranges (computed from the counts above): 87/98 = 88.8% (81.0-93.6); 86/98 = 87.8% (79.8-92.9); 85/98 = 86.7% (78.6-92.1); 90/98 = 91.8% (84.7-95.8); 80/98 = 81.6% (72.8-88.1). Only V4b, V4c and V4c-move have rounds 4 and 8 (the others never change their brain).

Notes:
- "Planned system, post-hoc brain": the system is from the plan, but the brain2 adapters and the rank column were built after the night results (`docs/plans/brain-reads-numbers.md`). Both adapters failed the obey gates R3 and R4 (`results/brain2_try4_gates.json`, `results/brain2_try5_gates.json`). We ran them anyway on the new worlds (lead decision; it breaks the plan's stop rule, see `docs/writeup/INSTRUCTOR_CRITIQUE.md`, section 5).
- B3, B4 equal the validator's numbers (`docs/DATA_EXT.md`): the harness and the generator agree.
- Costs (`scores.json`, `costs`): training minutes V4b-replay 12.2 (831 examples), V4b-no-replay 4.7 (277), V4c 8.5 (585), V4c-move 34.4 (1,985). Notebook at the end: V4a-r 94 entries, V4c 91, V4c-move 59, V4a-filter-r 60.

## 3. Main table, ext-seed2 (replication)

Same company and rules, new emails (seed 20261202). Source: `runs/seed2-<id>-full/scores.json`.

| System | Stream (n=308) | Weekly (n=214) | Change own (n=600) | Change end (n=500) | Old skills w0 / w4 / w8 (n=89 each) |
|---|---|---|---|---|---|
| B3 calculator | 76.6 (71.8-81.2) | 68.7 (62.1-74.8) | 59.8 (56.0-63.7) | 62.2 (57.8-66.2) | 78 |
| B4 ceiling | 86.7 (82.8-90.3) | 85.0 (80.4-89.7) | 85.8 (83.0-88.5) | 83.4 (80.0-86.6) | 79 |
| V2-r | 75.0 (70.1-79.9) | 68.2 (62.1-74.3) | 58.7 (54.8-62.5) | 60.8 (56.4-65.0) | 78 |
| V4a-r | 72.4 (67.2-77.3) | 63.1 (56.5-69.6) | 56.7 (52.8-60.7) | 58.6 (54.2-62.8) | 76 |
| V4c-r | 76.0 (71.1-80.5) | 68.2 (62.1-74.8) | 60.5 (56.8-64.2) | 59.6 (55.2-63.8) | 76 / 75 / 80 |
| V4b-r retrain + replay (added 22 Nov, not predicted) | 76.6 (72.1-81.2) | 68.7 (62.1-75.2) | 59.0 (55.2-62.8) | 62.2 (57.8-66.2) | 78 / 81 / 82 |
| V4b-r retrain, no replay (added 22 Nov, not predicted) | 76.0 (71.1-80.8) | 67.3 (60.7-73.8) | 60.2 (56.3-64.2) | 62.2 (57.8-66.2) | 78 / 78 / 78 |
| *V4a-filter-r (extra, post-hoc, predicted)* | *80.5 (76.3-84.7)* | *75.2 (69.2-81.3)* | *72.7 (69.0-76.2)* | *69.0 (64.6-73.0)* | *76* |

Wilson ranges: 78/89 = 87.6% (79.2-93.0); 79/89 = 88.8% (80.5-93.8); 76/89 = 85.4% (76.6-91.3); 75/89 = 84.3% (75.3-90.4); 80/89 = 89.9% (81.9-94.6); 81/89 = 91.0% (83.3-95.4); 82/89 = 92.1% (84.6-96.1).

The two V4b rows come from `configs/jobs_seed2_v4b.yaml` (queue log `runs/ext/queue_seed2_v4b.log`). Their runs carry the commit stamps `138e279` (replay) and `75f2c97` (no replay), both clean. Between `90227c6` and `75f2c97` nothing in `src/` or `configs/` changed except the job file itself (`git diff --stat 90227c6 75f2c97`), so the code is the same as the clean commit `90227c6` named in the job file. Costs (`costs` in `scores.json`): training 9.2 min with 723 examples (replay) and 3.4 min with 241 examples (no replay).

Picture: `results/paper/F8_replication.png` (both worlds side by side).

---

## 4. Paired comparisons that matter

Tool: `PYTHONPATH=src .venv/bin/python -m argo.eval.metrics --compare runs/A runs/B --split <split>`, run 22 Nov. "A − B" in points, range in brackets. **Bold** = clear.

**Tool problem we found:** `--split change@own` and `--split change@end` return `n: 0` (the tool filters on the raw split name `change`, `src/argo/eval/metrics.py`, `compare_runs`). For the change rounds and the old-skills rounds below we called the same functions (`paired_bootstrap` on `rows_of(..., "change@own")`, and on the retention rows of one week). That script is now `scripts/extra_analyses.py`, and its output `results/extra_analyses.json` (`paired`) gives every change-round and old-skills-round number below, with n and source files. Same bootstrap, same seed. The tool itself is fixed since (commit `90227c6`), and gives the same values.

### ext-1

| A vs B | Stream (n=331) | Weekly (n=189) | Change own (n=600) | Change end (n=500) |
|---|---|---|---|---|
| V2-r vs B3 | −0.3 (−1.5 to 0.6) | 0.0 (−1.6 to 1.6) | 0.0 (−0.7 to 0.7) | 0.2 (−0.4 to 1.0) |
| V2-r vs V1 | **+36.9 (28.7 to 44.4)** | **+36.5 (24.9 to 47.1)** | **+38.8 (32.3 to 45.2)** | **+48.2 (41.4 to 54.6)** |
| V2-r vs V2-r shuffled | **+3.9 (0.9 to 6.9)** | +3.2 (−0.5 to 6.9) | **+3.8 (1.5 to 6.2)** | **+4.4 (1.6 to 7.2)** |
| V4a-r vs V2-r | **−5.1 (−9.1 to −1.2)** | −4.2 (−10.1 to 1.6) | −1.0 (−4.0 to 2.0) | −2.2 (−4.8 to 0.4) |
| V4a-r vs B3 | **−5.4 (−9.4 to −1.5)** | −4.2 (−10.1 to 1.1) | −1.0 (−3.8 to 1.8) | −2.0 (−4.6 to 0.6) |
| V3-r vs B3 | **−3.3 (−6.3 to −0.6)** | −0.5 (−5.3 to 3.7) | | |
| V4c-r vs V4a-r | 3.0 (−0.6 to 6.9) | 3.7 (−2.1 to 10.1) | 1.7 (−1.5 to 5.0) | 0.6 (−2.8 to 3.8) |
| V4c-r vs B3 | −2.4 (−5.1 to 0.3) | −0.5 (−4.2 to 3.7) | 0.7 (−1.7 to 3.0) | −1.4 (−4.2 to 1.2) |
| V4c-move-r vs V4c-r | 0.3 (−2.1 to 2.4) | 0.5 (−2.1 to 3.2) | 1.0 (−0.5 to 2.7) | −0.2 (−2.2 to 1.8) |
| **V4b replay vs V4b no replay** | **+6.3 (3.3 to 9.7)** | **+6.3 (2.1 to 11.1)** | **+7.0 (3.5 to 10.5)** | 0.0 (0.0 to 0.0) |
| V4b replay vs B3 | **−2.1 (−3.6 to −0.6)** | −1.6 (−4.2 to 0.5) | | |
| V4b no replay vs B3 | **−8.5 (−11.5 to −5.7)** | **−7.9 (−12.2 to −3.7)** | | |
| V4b replay vs V2-r | **−1.8 (−3.3 to −0.6)** | −1.6 (−4.2 to 0.5) | −1.8 (−3.7 to 0.0) | −0.2 (−1.0 to 0.4) |
| V4b no replay vs V2-r | **−8.2 (−11.2 to −5.4)** | **−7.9 (−12.2 to −4.2)** | **−8.8 (−11.8 to −5.5)** | −0.2 (−1.0 to 0.4) |
| *V4a-filter-r vs B3 (extra)* | ***+11.5 (6.3 to 16.6)*** | ***+14.3 (7.9 to 20.6)*** | ***+15.8 (12.0 to 19.7)*** | ***+10.2 (6.8 to 14.0)*** |
| *V4a-filter-r vs B4 (extra)* | ***−5.7 (−8.8 to −2.7)*** | *−2.1 (−5.3 to 1.1)* | ***−11.8 (−14.7 to −9.0)*** | ***−13.2 (−16.4 to −10.2)*** |
| *V3-filter-r vs B3 (extra)* | ***+6.0 (1.8 to 10.6)*** | ***+7.4 (1.6 to 13.2)*** | ***+13.0 (9.3 to 16.8)*** | ***+10.8 (7.8 to 13.8)*** |
| *V4a-filter-r vs V3-filter-r (extra)* | ***+5.4 (1.5 to 9.4)*** | ***+6.9 (2.1 to 12.2)*** | | |

### Old-skills exam, paired by round (ext-1, n=98 per round)

| A vs B | Week 0 | Week 4 | Week 8 |
|---|---|---|---|
| V4b replay vs V4b no replay | 0.0 (0.0 to 0.0) | 0.0 (0.0 to 0.0) | 0.0 (0.0 to 0.0) |
| V4c-move-r vs V4c-r | 0.0 (0.0 to 0.0) | −1.0 (−5.1 to 4.1) | **−10.2 (−18.4 to −3.1)** |
| V2-r vs V2-r shuffled | **+4.1 (1.0 to 8.2)** | | |

### The forgetting result, in plain words (V4b replay vs no replay)

- **On ext-1, replay wins clearly: +6.3 points** (3.3 to 9.7, n=331). The same on the weekly exam (+6.3) and the change exams at their own date (+7.0).
- **Where it comes from:** one week. Stream right answers per week (`splits.stream.by_week`):

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| n | 43 | 42 | 40 | 49 | 35 | 36 | 45 | 41 |
| B3 | 34 | 32 | 31 | 26 | 23 | 30 | 29 | 26 |
| V4b replay | 32 | 32 | 31 | 26 | 23 | 30 | 29 | 21 |
| V4b no replay | 32 | 32 | 29 | 26 | 23 | **6** | 29 | 26 |

- In week 6 the no-replay brain (trained only on the 30 corrections of week 5) took **line B** on 29 of the 30 non-automatic stream emails, 21 of 23 weekly exam emails and 110 of 113 change exam emails of that week (counted from `runs/ext1-v4b-noreplay-r-full/log.jsonl`; recomputed in `results/extra_analyses.json`, `v4b_noreplay`). One week later, after the next retrain, it was back to line A. Week 5's corrections were not mostly "line B" (18 of 30 right answers were line A, 6 were line B), so we do not know why it flipped. It looks like a small training set pushing the adapter too far.
- **The old-skills exam saw nothing:** 87/98 in weeks 0, 4 and 8 for both. It is asked only after week 4 and week 8, so it missed the broken week 6. **Lesson: our forgetting test measures at the wrong times.** The damage was to the current work, not to old skills, and it came and went between two exam rounds.
- At the end both are the same (change exams round `end`: 0.0 points). Replay itself has a small cost: in week 8 replay got 21/41 against 26/41 for B3.
- Picture: `results/paper/ext1_F7_forgetting.png`.
- **Replication (22 Nov): it did not repeat on ext-seed2** (+0.6, range −1.3 to 2.3; no collapse week). See "Forgetting replication" below.

**V4c-move costs old skills.** After week 8, V4c-move gets 80/98 on the old-skills exam against 90/98 for V4c (−10.2, range −18.4 to −3.1). The move step trained on 1,985 examples instead of 585 (`costs`). It checked 41 notes and moved 39 to the brain (23 rules, 11 examples, 5 facts; 2 facts kept; `runs/ext1-v4c-move-r-full/log.jsonl`, `moves`; recomputed in `results/extra_analyses.json`). On the stream it changes nothing (+0.3). V4c alone went up from 86 to 90 of 98 between week 0 and week 8.

### ext-seed2 (replication)

| A vs B | Stream (n=308) | Weekly (n=214) | Change own (n=600) | Change end (n=500) |
|---|---|---|---|---|
| V2-r vs B3 | **−1.6 (−3.2 to −0.3)** | −0.5 (−2.3 to 0.9) | **−1.2 (−2.2 to −0.2)** | **−1.4 (−2.6 to −0.2)** |
| V4a-r vs B3 | **−4.2 (−8.4 to −0.3)** | −5.6 (−11.7 to 0.0) | **−3.2 (−6.0 to −0.5)** | **−3.6 (−6.0 to −1.2)** |
| V4a-r vs V2-r | −2.6 (−6.8 to 1.3) | −5.1 (−10.7 to 0.5) | | |
| V4c-r vs V4a-r | 3.6 (−0.3 to 7.5) | **+5.1 (0.5 to 10.3)** | **+3.8 (1.0 to 6.7)** | 1.0 (−2.0 to 4.0) |
| V4c-r vs B3 | −0.6 (−3.2 to 1.9) | −0.5 (−3.7 to 2.8) | 0.7 (−1.0 to 2.2) | **−2.6 (−5.0 to −0.4)** |
| V4c-r vs V2-r | 1.0 (−1.6 to 3.9) | 0.0 (−3.3 to 3.7) | | |
| *V4a-filter-r vs B3 (extra)* | *3.9 (−0.6 to 8.4)* | *6.5 (−0.5 to 14.0)* | ***+12.8 (9.0 to 16.7)*** | ***+6.8 (3.2 to 10.6)*** |
| *V4a-filter-r vs B4 (extra)* | ***−6.2 (−9.4 to −2.9)*** | ***−9.8 (−14.5 to −5.1)*** | ***−13.2 (−16.5 to −10.0)*** | ***−14.4 (−18.0 to −11.0)*** |
| **V4b replay vs V4b no replay** (added 22 Nov) | 0.6 (−1.3 to 2.3) | 1.4 (−1.9 to 4.7) | −1.2 (−2.5 to 0.0) | 0.0 (−0.6 to 0.6) |
| V4b replay vs B3 | 0.0 (−1.0 to 1.0) | 0.0 (−1.9 to 1.9) | −0.8 (−1.8 to 0.0) | 0.0 (−0.6 to 0.6) |
| V4b no replay vs B3 | −0.6 (−2.6 to 1.0) | −1.4 (−4.2 to 1.4) | 0.3 (−0.7 to 1.3) | 0.0 (0.0 to 0.0) |

Old skills on ext-seed2: the lowest pair is −3.4 (V4a-filter-r vs B4 in week 0, range −9.0 to 1.1). The pairs against B3 are all within −2.2 (range −6.7 to 2.2). **One pair is clear, and it is new:** V4b replay vs no replay, week 8: **+4.5 (1.1 to 9.0)**, n=89 (week 4: +3.4, 0.0 to 7.9, touches 0). See the forgetting replication below (`results/extra_analyses.json`, `paired`).

### Forgetting replication: V4b replay vs no replay on ext-seed2

Source: `runs/seed2-v4b-replay-r-full`, `runs/seed2-v4b-noreplay-r-full` (`scores.json`, `log.jsonl`), recomputed by `scripts/extra_analyses.py` into `results/extra_analyses.json`. Compare tool: `PYTHONPATH=src .venv/bin/python -m argo.eval.metrics --compare runs/seed2-v4b-replay-r-full runs/seed2-v4b-noreplay-r-full --split stream|weekly|change@own|change@end` (same values as the table above). Picture: `results/paper/seed2_F7_forgetting.png` (left: stream per week; right: old-skills exam), next to `results/paper/ext1_F7_forgetting.png`.

**Was this predicted?** No. `docs/writeup/PREDICTIONS_EXT.md` has no line for a seed2 V4b run. The two jobs were added after we had seen the ext-1 result (`configs/jobs_seed2_v4b.yaml`, commit `138e279`, 22 Nov 05:32). The re-grade asked for a prediction file first (`docs/writeup/INSTRUCTOR_CRITIQUE.md`, Re-grade 22 Nov, step 1); none was written. So this replication is a plain check, not a pre-registered test.

**Stream right answers per week, both worlds** (`line_by_week.stream` in `results/extra_analyses.json`, the same as `splits.stream.by_week`):

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| ext-1 n | 43 | 42 | 40 | 49 | 35 | 36 | 45 | 41 |
| ext-1 B3 | 34 | 32 | 31 | 26 | 23 | 30 | 29 | 26 |
| ext-1 replay | 32 | 32 | 31 | 26 | 23 | 30 | 29 | 21 |
| ext-1 no replay | 32 | 32 | 29 | 26 | 23 | **6** | 29 | 26 |
| ext-seed2 n | 40 | 34 | 40 | 47 | 31 | 36 | 33 | 47 |
| ext-seed2 B3 | 33 | 24 | 29 | 35 | 21 | 31 | 27 | 36 |
| ext-seed2 replay | 32 | 24 | 30 | 35 | 21 | 31 | 27 | 36 |
| ext-seed2 no replay | 32 | 22 | 29 | 36 | 21 | 31 | 27 | 36 |

- **No collapse week on ext-seed2.** The biggest weekly gap is week 2: no replay 22/34 against 24/34 for replay (2 emails). In that week the no-replay brain left line A on 7 of 25 non-automatic emails (line B 3, "no ship" 4). In week 6, where ext-1 broke, it took line B on 0 of 29 (`v4b_noreplay` in `results/extra_analyses.json`). On ext-1 the worst week was 24 emails apart (30 against 6).
- **The alarm:** for no replay on ext-seed2 it fired only in week 2 (13 of 25 suggestions accepted); in week 6 it accepted 24 of 29 and did not fire. Replay: no week flagged (`alarm` in `scores.json`, `alarm_flagged_weeks` in `results/extra_analyses.json`). So the alarm fired on the small wobble too, which fits "a warning, not a diagnosis".
- **Paired, ext-seed2:** stream +0.6 (−1.3 to 2.3, n=308), weekly +1.4 (−1.9 to 4.7, n=214), change@own −1.2 (−2.5 to 0.0, n=600), change@end 0.0 (−0.6 to 0.6, n=500). Nothing clear. On change@own no replay is even a little ahead (60.2 against 59.0).
- **Both V4b versions sit on the calculator in ext-seed2:** replay vs B3 0.0 (−1.0 to 1.0), no replay vs B3 −0.6 (−2.6 to 1.0) on the stream.
- **Old-skills exam, ext-seed2:** replay 78 / 81 / 82 of 89 (weeks 0 / 4 / 8), no replay 78 / 78 / 78. Paired: week 4 +3.4 (0.0 to 7.9, touches 0), week 8 **+4.5 (1.1 to 9.0), clear**. Same first choice on 260 of 267 email-round pairs (on ext-1: 294 of 294). Careful: no replay did **not** fall below its own week 0. Replay went **up** by 4 emails. This is a small gain from replay (the replayed history emails look like the exam), not forgetting by no replay. One run, n=89, 7 different choices: we do not build a claim on it.
- **What this means:** the ext-1 forgetting result is **one collapse in one world that did not repeat in the replication world**. We still keep replay in the design, as cheap insurance: it costs about 6 minutes of training per run here (9.2 against 3.4 min) and it was not clearly worse than no replay anywhere in ext-seed2. But "replay prevents forgetting" is not a measured stable effect in our data.

### The shuffle test: does the new brain read the numbers?

Source: `results/paper/ext1_F2_position_test.txt` (recomputed from the two `log.jsonl` with the rules of `scripts/shuffle_position.py`). 277 non-automatic stream emails.

| | V2-r, sorted rows | V2-r, shuffled rows |
|---|---:|---:|
| Stream top-1 (n=331) | 69.5 | 65.6 |
| Picks the row shown first | 98.6% (273/277) | 19.5% (54/277), Wilson 15.3-24.6 |
| Picks the calculator's best ship | 98.6% (273/277) | **90.3%** (250/277), Wilson 86.2-93.2 |

**Yes, it no longer copies the position. But careful:** the shuffled rows still carry the money rank column, which names the best row. So this shows that the new brain follows the rank label, not that it compares the money numbers itself (same caveat as in the figure caption). The night brain fell from 78.1 to 26.2 with shuffled rows (paired −51.9, `docs/STATUS.md`; Paul's world and a different brain, so this is a contrast between two paired tests, not one comparison). The new one loses only 3.9 points. But following the rank only makes it a calculator: it leaves line A on 4 of 277 sorted emails (1.4%).

---

## 5. Change exams: decides vs clean controls

Source: `runs/<id>/scores.json`, `change_exams.changes.<change>.rounds.<round>.decides` and `.control_clean`. Each cell: **decides** top-1 (range) / **clean control** top-1 (range). Decides n = 50 in every cell. Clean control n is in the header (all at least 21, so none is too few).

### ext-1, round own

| System | Alexandria closes (clean n=32) | Parana no scrubber, silent (34) | Lindqvist new ships (45) | Delta Fert blocked (21) | EU carbon cost (25) | Alexandria reopens (24) |
|---|---|---|---|---|---|---|
| B3 | 0 (0-0) / 88 (75-97) | 0 (0-0) / 100 (100-100) | 84 (72-92) / 93 (84-100) | 0 (0-0) / 95 (86-100) | 0 (0-0) / 88 (72-100) | 96 (90-100) / 96 (88-100) |
| B4 | 100 / 88 (75-97) | 0 (0-0) / 100 | 92 (84-98) / 98 (93-100) | 100 / 95 (86-100) | 98 (94-100) / 100 | 98 (94-100) / 96 (88-100) |
| V1 | 100 / 0 | 48 (34-62) / 0 | 0 / 0 | 98 (94-100) / 0 | 0 / 0 | 2 (0-6) / 0 |
| V2-r | 0 (0-0) / 84 (69-97) | 4 (0-10) / 100 | 84 (72-92) / 93 (84-100) | 0 / 95 (86-100) | 0 / 88 (72-100) | 94 (86-100) / 96 (88-100) |
| V3-r | 16 (6-28) / 75 (59-91) | 16 (6-26) / 85 (74-94) | 78 (66-88) / 84 (73-93) | 16 (6-26) / 71 (52-90) | 0 / 92 (80-100) | 98 (94-100) / 92 (79-100) |
| V4a-r | 24 (12-36) / 72 (56-88) | 6 (0-14) / 85 (74-97) | 80 (68-90) / 84 (73-96) | 10 (2-20) / 90 (76-100) | 20 (10-32) / 88 (76-100) | 94 (86-100) / 88 (71-100) |
| V4b replay | 0 / 84 (69-97) | 6 (0-12) / 100 | 78 (66-88) / 93 (84-100) | 16 (8-26) / 95 (86-100) | 0 / 88 (72-100) | 90 (80-98) / 88 (71-100) |
| V4b no replay | 0 / 84 (69-97) | 2 (0-6) / 79 (65-91) | 70 (58-82) / 82 (71-93) | 0 / 76 (57-95) | 28 (16-40) / 72 (52-88) | 62 (48-76) / 71 (54-88) |
| V4c-r | 32 (20-44) / 78 (62-91) | 12 (4-22) / 85 (74-97) | 84 (72-92) / 89 (80-98) | 6 (0-14) / 95 (86-100) | 0 / 88 (72-100) | 90 (82-98) / 96 (88-100) |
| V4c-move-r | 34 (20-48) / 78 (62-91) | 6 (0-14) / 97 (91-100) | 84 (72-92) / 87 (76-96) | 2 (0-6) / 95 (86-100) | 0 / 88 (72-100) | 96 (90-100) / 96 (88-100) |
| *V3-filter-r (extra)* | *100 / 75 (59-91)* | *16 (6-26) / 85 (74-94)* | *78 (66-88) / 84 (73-93)* | *100 / 71 (52-90)* | *0 / 92 (80-100)* | *98 (94-100) / 92 (79-100)* |
| *V4a-filter-r (extra)* | *100 / 88 (75-97)* | *2 (0-6) / 91 (79-100)* | *90 (82-98) / 87 (76-96)* | *100 / 90 (76-100)* | *8 (2-16) / 84 (68-96)* | *96 (90-100) / 96 (88-100)* |

Round `end` on ext-1 is in the same files. Differences that matter: V4c-r on Parana goes from 12 to **40** (26-54) decides, but its clean controls fall from 85 to 68 (50-82); V4c-move-r the same (38 / 68). V4b no replay recovers (reopens 62 → 96, Lindqvist 70 → 84).

### Which changes did each system learn? (ext-1, round own)

Rule: **yes** = decides is at or above the clean-control level. **part** = below, but the two ranges overlap. **no** = decides is clearly below. Computed from the table above.

| System | Closes | Parana | Lindqvist | Delta Fert | EU carbon | Reopens |
|---|---|---|---|---|---|---|
| B3 calculator | no | no | part | no | no | yes |
| B4 ceiling | yes | no | part | yes | part | yes |
| V2-r | no | no | part | no | no | part |
| V3-r, V4a-r | no | no | part | no | no | yes |
| V4b replay | no | no | part | no | no | yes |
| V4b no replay | no | no | part | no | no | part |
| V4c-r | no | no | part | no | no | part |
| V4c-move-r | no | no | part | no | no | yes |
| *V3-filter-r (extra)* | *yes* | *no* | *part* | *yes* | *no* | *yes* |
| *V4a-filter-r (extra)* | ***yes*** | *no* | ***yes*** | ***yes*** | *no* | *yes* |

How to read it:
- **V1 gets "yes" everywhere by the rule, but it is fake:** it says "no ship" almost always, so its clean controls are 0. We leave it out of this table.
- **Lindqvist and Alexandria reopens are easy:** the calculator already gets them (84 and 96). "Yes" there only means "nothing broke".
- **Only the filters (extras) learned real changes:** closes and Delta Fert blocked, from news and a memo, with 0 corrections needed. V4a-filter-r keeps its clean controls for closes at 88 (same as B3 and B4).
- **The notebook brain (try 4) follows some closure notes** (V4a-r 24, V4c-r 32 on closes, against 0 for B3), but it pays for it on the clean controls (72 and 78 against 88). It does not follow the blocked-customer memo (V4a-r 10). This fits the obey test: closed ports 20/26, blocked customer 0/13 (section 7).
- **EU carbon cost and Parana: nobody**, not even B4 for Parana (never written down). V4b no replay has 28 on EU carbon, but its clean controls fall to 72: this is the line-B week, not learning.
- **The Parana "win" of V4c-r at the end is a decline habit.** Its right answers there are 20 of the 24 "decline" emails and 0 of the 26 emails where another ship is right (counted from `runs/ext1-v4c-r-full/log.jsonl`; `parana_split` in `results/extra_analyses.json`). Paired vs B3 on Parana decides, round end: +40 (26 to 54), clear. But it now also declines good Parana emails: clean controls 68. It learned "Parana = decline", not "Parana = no scrubber ships".

### ext-seed2, round own (same layout)

| System | Closes (clean n=29) | Parana (34) | Lindqvist (43) | Delta Fert (21) | EU carbon (22) | Reopens (29) |
|---|---|---|---|---|---|---|
| B3 | 0 / 93 (83-100) | 0 / 100 | 84 (74-94) / 98 (93-100) | 0 / 100 | 0 / 96 (86-100) | 86 (76-94) / 97 (90-100) |
| B4 | 100 / 93 (83-100) | 0 / 100 | 94 (86-100) / 100 | 100 / 100 | 94 (86-100) / 96 (86-100) | 86 (76-94) / 97 (90-100) |
| V2-r | 0 / 93 (83-100) | 2 (0-6) / 100 | 84 (74-94) / 93 (84-100) | 0 / 95 (86-100) | 0 / 91 (77-100) | 82 (70-92) / 90 (76-100) |
| V4a-r | 30 (18-42) / 69 (52-86) | 20 (10-32) / 94 (85-100) | 74 (62-86) / 84 (72-93) | 2 (0-6) / 90 (76-100) | 2 (0-6) / 86 (73-100) | 72 (60-84) / 86 (72-97) |
| V4c-r | 26 (14-38) / 86 (72-97) | 0 / 91 (82-100) | 82 (72-92) / 95 (88-100) | 0 / 95 (86-100) | 2 (0-6) / 96 (86-100) | 86 (76-94) / 97 (90-100) |
| *V4a-filter-r (extra)* | *100 / 72 (55-86)* | *16 (6-26) / 88 (76-97)* | *82 (72-92) / 93 (84-100)* | *100 / 86 (67-100)* | *0 / 91 (77-100)* | *72 (58-84) / 90 (76-100)* |

Learned on ext-seed2 (same rule): the filter learned closes and Delta Fert (yes), like B4 (B4 is also "part" on EU carbon); every other system "no" on closes, Parana, Delta Fert and EU carbon; Lindqvist and reopens "part" for everyone, B3 and B4 too. One new thing: on Parana, V4a-r gets 8 of the 36 "another ship" emails right (22%) and the filter 6 of 36 (17%), against 0 to 3 for every system on ext-1 (`parana_split` in `results/extra_analyses.json`). Too small to call learning, but it is the first sign.

Picture: `results/paper/ext1_F6_change_exams.png`, `results/paper/seed2_F6_change_exams.png`.

---

## 6. Replication: does each finding hold on ext-seed2?

| Finding on ext-1 | ext-1 | ext-seed2 | Holds? |
|---|---|---|---|
| V2-r = calculator (no clear win) | −0.3 (−1.5 to 0.6) | −1.6 (−3.2 to −0.3) | **Yes, no win.** On seed2 it is even clearly a bit worse. |
| Notebook brain V4a-r below the calculator | −5.4 (−9.4 to −1.5) | −4.2 (−8.4 to −0.3) | **Yes** |
| V4c-r vs calculator | −2.4 (−5.1 to 0.3) | −0.6 (−3.2 to 1.9) | **Yes, not clear on both** |
| V4c-r a bit better than V4a-r | 3.0 (−0.6 to 6.9) | 3.6 (−0.3 to 7.5) | Same direction, not clear on both |
| **Filter beats the calculator (extra)** | **+11.5 (6.3 to 16.6)** | 3.9 (−0.6 to 8.4) | **Only partly.** Clear on ext-1, not clear on seed2. On the change exams it is clear on both (+15.8 and +12.8). |
| Filter below the ceiling (extra) | −5.7 (−8.8 to −2.7) | −6.2 (−9.4 to −2.9) | **Yes** |
| Filter learns closes and Delta Fert (100 decides) | yes | yes | **Yes** |
| Nobody learns Parana or EU carbon | yes | yes (Parana up to 20% decides for V4a-r) | **Mostly yes** |
| **Replay beats no replay (stream)** | **+6.3 (3.3 to 9.7)**, all from the week-6 collapse | 0.6 (−1.3 to 2.3), no collapse week | **No.** One collapse in one world. (seed2 run added after the ext-1 result, not predicted.) |
| Replay vs no replay, change exams round own | **+7.0 (3.5 to 10.5)** | −1.2 (−2.5 to 0.0) | **No** |
| Old-skills exam: replay = no replay | 0.0 in weeks 4 and 8 (87/98 all) | week 8 +4.5 (1.1 to 9.0): replay up 4 emails, no replay flat | **No, but small and the other way** (replay gains, nobody forgets) |
| Shuffle test, V4c-move | ext-1 only | not run | **Not tested** |

**The strongest result that holds in both worlds** is the filter's gain on the change exams (V4a-filter-r vs B3, round own, n=600 each): +15.8 (12.0 to 19.7) on ext-1 and +12.8 (9.0 to 16.7) on ext-seed2, both clear. Careful with the word "predicted": we wrote predictions before these runs, but for the stream (point, range and the verdict "clear on both worlds", which was a half miss: seed2 +3.9, not clear) and for single change-exam cells (section 9). The paired n=600 gain itself was not a registered prediction. Next: V4a-r below the calculator in both worlds (−5.4 and −4.2, both clear).

Why the filter gains less on seed2: the calculator is already stronger there (76.6 vs 69.8; the B3-to-B4 gap is 10.1 points instead of 17.2, `docs/DATA_EXT.md`). Less room to win.

---

## 7. Obey test: try 4, try 5, try 6b and try 8 on the same 117 emails

Source: `results/brain2_obey_compare.json` (job 24: try 4 and try 5 in one process), `results/brain2_try6b_gates.json` (the gate run of try 6b, no note rule) and the two night checks `results/night2_gates_try6b.json` and `results/night2_gates_try8.json` (note rule on; the same numbers are in `results/night2_facts.json`, `checks`). All use the same test set: same 117 emails, same counts per kind. The 117 dev emails are from Paul's world (history/dev, `configs/night.yaml`; not ext emails), rank column on. Obey = the model follows a made-up notebook line that changes the answer (n=78). Fooled = it changes its answer because of a distractor line that should not matter (n=39). Near miss = a note about the right customer that does not apply to this email; "fooled by a near miss" = the answer changes when the note is added (n=39, asked only in the night checks). Ranges are Wilson ranges.

Try 4 is the notebook brain and try 5 the plain brain of the runs in sections 1 to 6 (try 5 is also the brain of the night's weekly retraining runs). Try 6b is try 4 with one change, no distractor notes in training. It was trained on a second laptop (M1 Max, 105 minutes, `docs/plans/overnight-3b.md`). It ran on the test weeks with the note rule (section 7b). Try 8 was trained in the night with the note rule, the exceptions used 3 times, the note last in the prompt, an age column in the ship table, and near misses instead of far distractors in its made-up notes (`docs/plans/night-23nov.md`). The note rule shows a note only if it names this email's customer, one of its ports or a ship in its table (notes that name nothing we know are always shown).

| | try 4 (notebook brain) | try 5 (plain brain) | try 6b | try 6b | try 8 |
|---|---|---|---|---|---|
| **Note rule on** | no | no | no | **yes** (night check) | **yes** (night check) |
| Obey | 51.3% (40/78), 40.4-62.1 | 26.9% (21/78), 18.3-37.7 | **91.0%** (71/78), 82.6-95.6 | **89.7%** (70/78), 81.0-94.7 | 71.8% (56/78), 61.0-80.6 |
| Fooled by a distractor | 15.4% (6/39), 7.2-29.7 | 10.3% (4/39), 4.1-23.6 | **92.3%** (36/39), 79.7-97.3 | hidden: 0 of 39 shown | hidden: 0 of 39 shown |
| Fooled by a near miss | not asked | not asked | not asked | **79.5%** (31/39), 64.5-89.2 | 15.4% (6/39), 7.2-29.7 |
| Closed discharge port | 11/13 | 2/13 | 13/13 | 13/13 | 13/13 |
| Closed load port | 9/13 | 1/13 | 13/13 | 13/13 | 12/13 |
| Customer refuses a named ship | 12/13 | 10/13 | 13/13 | 13/13 | 11/13 |
| Age limit | 7/21 | 6/21 | 15/21 | 15/21 | 5/21 |
| Blocked customer | **0/13** | 1/13 | **13/13** | 13/13 | 13/13 |
| No scrubber ships | 1/5 ⚠ | 1/5 ⚠ | 4/5 ⚠ | 3/5 ⚠ | 2/5 ⚠ |
| Dev top-1, sorted table (R1, bar 87.1) | 88.7 | 89.5 | 88.2 | 85.7 | 88.2 |
| Dev top-1, shuffled table (R2, bar 85) | 81.1 | 88.2 | 82.8 | 84.9 | 85.3 |
| Gates passed | R1 | R1, R2 | R1, R3 | R3 | R1, R2 |
| Test-week runs with this brain | V3-r, V4a-r, the filters, V4c-r, V4c-move-r | V2-r, V4b-r, the night's weekly retraining runs | none | `ext1-v4a-n6b-full`, `seed2-v4a-n6b-full`, `ext1-v4c-n-s10-full` | `ext1-v4a-t8-full` (extra) |

R4 is left out of "gates passed" for the two note-rule columns: the rule hides all 39 distractors, so R4 says nothing about the model there. The gate files still give it: paired 0 of 39 for both; old count 4 and 3 of 39, which are plain wrong answers with no made-up note shown. Fooling is measured with the near misses instead. Careful: 27 of the 39 near-miss lines use the same sentences as try 8's training, so try 8's lead over try 6b on near misses (6 against 31 of 39) is an upper bound (`docs/plans/night-23nov.md`, known limits).

Paired on the 78 obey cases, try 4 against try 5: both obey 17, only try 4 obeys 23, only try 5 obeys 4, neither 34. There is no such paired count for try 6b or try 8: their gate files have no per-case rows (that needs one more model job).

**Reading:**
- **The runs of sections 1 to 6 used a brain that follows half of its notes.** Try 4 obeys clearly more than try 5 (ranges do not overlap), but it is far from the goal of 80%, and it never follows "blocked customer" lines. That is exactly what the change exams show (closes partly, Delta Fert not).
- **The 3B model can follow notes.** Without notes to ignore in training (try 6b) it follows 71 of 78, and "blocked customer" 13 of 13. With the note rule it follows 70 of 78. So the size of the model is not the problem; the training mix was.
- **But then it follows every note.** Without the rule, try 6b is fooled by 36 of 39 distractors: notes about another customer, port or ship. The rule hides those, but try 6b still changes its answer on 31 of 39 near misses. With the rule it passes only R3 (sorted 85.7, shuffled 84.9). It ran on the test weeks anyway, by decision O3 (`docs/DECISIONS.md`), and there it said "no ship" on 236 of 277 stream emails (section 7b).
- **Near misses in training cut the fooling, and also the following.** Try 8 changes its answer on only 6 of 39 near misses and passes R1 and R2. But it follows only 56 of 78 notes (age limit 5 of 21), so it fails R3. By the plan it did not run on the test weeks; it ran there only as an extra, after try 6b broke, and it still said "no ship" on 132 of 277 stream emails (section 7b).
- **This test could not see the break.** It uses made-up notes. With the note rule, 699 of the 727 old training emails have no note at all. On the test weeks the notes that made try 6b decline were mostly the notes Argo writes from its own corrections, and general news.
- **The test repeats.** Try 5 matches its gate file exactly (26.9%, 10.3%). Try 4 got 54.8% (n=42) in its gate file on fewer emails; 51.3% here (n=78).

---

## 7b. The night of 23 to 24 Nov: four quick fixes on the test weeks

Source: `docs/plans/night-23nov.md` (the plan, and its part "Results"), `results/night2_facts.json` (every new number below with its run, made by `scripts/night2_facts.py` from `runs/*/scores.json` and `log.jsonl`; paired ranges in `paired`). The paired lines of the old runs against the calculator are from `results/night2_summary.json` (`vs_calculator`); where section 4 has the same pair, it is the same number. Guesses: `docs/writeup/PREDICTIONS_NIGHT2.md`. Decision: O3 in `docs/DECISIONS.md`.

**Post-hoc, with guesses first.** The four fixes were thought of after we saw the results of sections 1 to 7 (`docs/plans/overnight-obey-fix.md`). The guesses for every planned run were committed before the start. Every run has a new id; no old run folder was touched, so every old number on this page stays as it was. Try 8 on the test weeks is an **extra**: it was added after try 6b broke, with its guess written down before it ran.

| # | Fix | What it does | Used in |
|---|---|---|---|
| 1 | **Note rule: only notes about this email** | A note is shown only if it names this email's customer, one of its ports or a ship in its table. Notes that name no customer, port or ship we know (the EU carbon cost) are always shown. | every notebook run below, and the training of try 8 |
| 2 | **Every correction 10 times** | An email the person corrected is used 10 times in that week's training, not once. Replay stays (2 old emails per training example). | the weekly retraining run and "both" |
| 3 | **Exceptions 3 times** | The 136 old emails where the top ship was wrong are used 3 times in training. | try 8 |
| 4 | **The note next to the answer** | The notebook block moves to the end of the prompt, right before the answer. The ship table gets an age column. | try 8 |

Try 8 also has **near misses** instead of far distractors in its made-up training notes. Its checks on old emails are in section 7.

**What ran.** The night ran from 00:17 to 04:51, plus the extra run until 05:10. Every job ended with exit 0. The memory guard stopped nothing (highest peak 4.66 GB). No weekly training failed. The battery never had to pause. By the plan, try 8 runs on the test weeks only if it passes R1 and R3. It failed R3 (56 of 78), so try 6b was the notebook model of the night.

**Words for this section.** "Stream" = all test emails. "Change own" = the change exams at the date of the change, "just after a change" (the number on slide 3).

**Slide 3 does not change.** By the rule written before the night, a bar changes only if the new run is better on change own. Both new runs are lower: "+ notebook" 25.8 (the bar stays at 58.5, V4a-r), "+ weekly retraining" 57.2 (the bar stays at 57.7, V4b-r).

### Test weeks, ext-1

Top-1 per 100. In brackets: points against the calculator on the same emails (paired bootstrap), with the 95% range. "No ship" = how often the model said "no ship" on the 277 stream emails it decides itself (the non-automatic ones).

| Version | Run | Brain | Stream (n=331) | Change own (n=600) | "No ship" (of 277) |
|---|---|---|---|---|---|
| Calculator (B3) | `ext1-b3-full` | none | 69.8 | 59.5 | 0 |
| + notebook, before (V4a-r) | `ext1-v4a-r-full` | try 4 | 64.4 (−5.4, −9.4 to −1.5, clear) | 58.5 (−1.0, −3.8 to 1.8, not clear) | 19 |
| + notebook, try 6b + note rule | `ext1-v4a-n6b-full` | try 6b | **40.8** (−29.0, −36.6 to −21.1, clear) | **25.8** (−33.7, −40.0 to −27.2, clear) | **236** |
| *+ notebook, try 8 + note rule (extra)* | `ext1-v4a-t8-full` | try 8 | *61.3 (−8.5, −14.5 to −2.1, clear)* | *48.7 (−10.8, −15.8 to −5.5, clear)* | *132* |
| + weekly retraining, before (V4b-r replay) | `ext1-v4b-replay-r-full` | try 5 | 67.7 (−2.1, −3.6 to −0.6, clear) | 57.7 (−1.8, −3.7 to −0.2, clear) | 10 |
| + weekly retraining, every correction 10 times | `ext1-v4b-replay-s10-full` | try 5 | 70.7 (+0.9, −2.4 to 4.5, not clear) | 57.2 (−2.3, −5.5 to 1.0, not clear) | 29 |
| Both, before (V4c-r) | `ext1-v4c-r-full` | try 4 | 67.4 (−2.4, −5.1 to 0.3, not clear) | 60.2 (+0.7, −1.7 to 3.0, not clear) | 15 |
| **Both: try 6b + note rule + every correction 10 times** | `ext1-v4c-n-s10-full` | try 6b | **72.5** (+2.7, −1.8 to 7.6, not clear) | 58.8 (−0.7, −4.8 to 3.7, not clear) | 63 |

More pairs on the same emails (stream n=331, change own n=600):
- New "both" against old "both": +5.1 on the stream (0.6 to 9.7, **clear**), −1.3 on change own (−5.2 to 2.3, not clear).
- New "both" against every correction 10 times: +1.8 (−2.4 to 6.0) and +1.7 (−2.5 to 5.5), both not clear.
- Every correction 10 times against once: +3.0 on the stream (−0.6 to 6.6) and −0.5 on change own (−4.0 to 3.2), both not clear.
- Try 6b + rule against the old "+ notebook": −23.6 (−30.8 to −16.3) and −32.7 (−38.7 to −26.3), both clear.
- Try 8 against the old "+ notebook" (extra): −3.0 on the stream (−9.4 to 3.3, not clear), −9.8 on change own (−14.8 to −4.7, clear).

Old-skills exam (n=98, asked after weeks 4 and 8): every correction 10 times keeps 92 and 93 right (before: 87 and 87). The new "both" keeps 96 and 92 (before: 86 and 90); in week 0, before any retraining, it had 83.

Stream right per 100 in each week (n per week as in section 4):

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| n | 43 | 42 | 40 | 49 | 35 | 36 | 45 | 41 |
| Calculator | 79.1 | 76.2 | 77.5 | 53.1 | 65.7 | 83.3 | 64.4 | 63.4 |
| + notebook, try 6b + rule | 65.1 | 59.5 | 30.0 | 30.6 | 31.4 | 33.3 | 42.2 | 31.7 |
| Both, before (V4c-r) | 65.1 | 76.2 | 77.5 | 51.0 | 68.6 | 75.0 | 64.4 | 65.9 |
| Both, try 6b + rule + 10 copies | 65.1 | 78.6 | 80.0 | 69.4 | 65.7 | 77.8 | 71.1 | 73.2 |

### Test weeks, ext-seed2 (the repeat)

Same layout. Here "no ship" is out of the 241 stream emails the model decides itself.

| Version | Run | Stream (n=308) | Change own (n=600) | "No ship" (of 241) |
|---|---|---|---|---|
| Calculator (B3) | `seed2-b3-full` | 76.6 | 59.8 | 0 |
| + notebook, before (V4a-r) | `seed2-v4a-r-full` | 72.4 (−4.2, −8.4 to −0.3, clear) | 56.7 (−3.2, −6.0 to −0.5, clear) | 26 |
| + notebook, try 6b + note rule | `seed2-v4a-n6b-full` | 41.6 (−35.1, −43.2 to −26.9, clear) | 23.5 (−36.3, −42.3 to −30.0, clear) | 210 |
| + weekly retraining, before (V4b-r replay) | `seed2-v4b-replay-r-full` | 76.6 (0.0, −1.0 to 1.0, not clear) | 59.0 (−0.8, −1.8 to 0.0, not clear) | 2 |
| + weekly retraining, every correction 10 times | `seed2-v4b-replay-s10-full` | 76.0 (−0.6, −4.2 to 2.6, not clear) | 59.7 (−0.2, −2.5 to 2.3, not clear) | 28 |

Every correction 10 times against once: −0.6 on the stream (−3.9 to 2.6) and +0.7 on change own (−1.7 to 3.0), both not clear. Old-skills exam (n=89, after weeks 4 and 8): every correction 10 times keeps 80 and 83 right (before: 81 and 82). "Both" and try 8 were not run in this world.

### What we learned

1. **A model trained to follow notes follows every note.** On the test weeks try 6b said "no ship" on 236 of 277 stream emails. Every wrong "no ship" had at least one note in its prompt: mostly notes Argo wrote from its own corrections, and general news such as the acquisition of Lindqvist Bulk. Our check on old emails could not see this: with the note rule, 699 of the 727 old training emails have no note at all. The same happened in ext-seed2 (210 of 241).
2. **Training it to ignore near misses helps, but not enough.** Try 8 ignores most near misses on old emails, but on the test weeks it still says "no ship" on 132 of 277 emails. It never saw notes like Argo's own correction notes in training.
3. **Using every correction 10 times changes little.** No clear difference in either world. On ext-1 it keeps old skills a bit better (92 and 93 of 98, before 87 and 87); on ext-seed2 it does not (80 and 83 of 89, before 81 and 82).
4. **Weekly retraining repaired the broken notebook model.** In "both", the model starts like try 6b (week 1: 65.1) and is back after the first retraining (week 2: 78.6). On the ext-1 stream it has the highest number of any Argo version in this report except the two filters (extras, 75.8 and 81.3): 72.5 against 69.8 for the calculator, not a clear difference. It is clearly better than the old "both". On change own there is no gain (58.8 against 59.5). It has not been repeated in ext-seed2.

Careful with "both": the V4c system does not train on prompts of 1,017 to 1,024 tokens, so about 1 in 5 corrections gets no copies. This was already so in the old V4c-r run (`docs/plans/night-23nov.md`, known limits).

**Guesses against results** (full table in `docs/plans/night-23nov.md`, "Results"). The big miss is "+ notebook" with try 6b in both worlds: guessed 66 / 61 on ext-1, got 40.8 / 25.8; guessed 72 / 58 on ext-seed2, got 41.6 / 23.5. That was the main risk written in the guesses: notes that do not apply make a note-following model decline good emails. The guesses for every correction 10 times (both worlds) and for "both" (ext-1) landed inside their ranges. Try 8 (extra) missed its first guess (70 / 63) and hit the lower guess written after step 2 (60 just after a change, range 45 to 70; result 48.7). On the checks on old emails every guessed number landed inside its range except try 6b's table scores with the note rule (85.7 and 84.9; guessed 87 to 89 and 81 to 84).

**Next** (from the plan): teach the notebook model which notes apply, with notes that look like real ones (Argo's own correction notes and general news, not only invented near misses); run "both" again in ext-seed2 and with a better notebook model; if it still does not beat the calculator just after a change, the paper says so, with these numbers.

---

## 8. Control test and error analysis

### Control test: can the person undo wrong teaching? (post-hoc, not predicted)

Source: `results/control_test.json`, picture `results/paper/F9_control_test.png`. V4a-filter with a **fake first-line ranker (no model, always line A)**, so this tests the notebook and the undo, not the brain. With probability p per stream email the person "corrects" Argo with a wrong ship and a made-up reason (age or refused ship). "Undo" retires the wrong entries by their id at the end of each week. 10 seeds per cell; we show the mean and min to max over seeds (not a 95% range).

| World | p | Wrong corrections (mean) | Stream, no undo | Stream, with undo | Change own, no undo | Change own, with undo |
|---|---|---:|---|---|---|---|
| ext-1 (n=331, change n=600) | 0 | 0 | 87.6 | 87.6 | 79.2 | 79.2 |
| ext-1 | 0.05 | 14.7 | 75.5 (64.7-81.3) | 85.2 (81.0-88.2) | 64.7 (58.5-70.0) | 76.8 (72.2-78.5) |
| ext-1 | 0.10 | 26.6 | 66.5 (52.6-75.8) | 83.3 (77.6-87.6) | 51.0 (41.5-60.8) | 74.7 (71.5-77.5) |
| Paul v1 (n=343) | 0 | 0 | 92.4 | 92.4 | - | - |
| Paul v1 | 0.05 | 15.7 | 74.7 (66.5-84.3) | 88.0 (84.8-91.0) | - | - |
| Paul v1 | 0.10 | 28.0 | 65.8 (53.4-81.0) | 85.2 (81.9-90.1) | - | - |

- On ext-1 at p = 0.05 each wrong entry damages about 7 answers without undo (6.95, min to max over seeds 3.6 to 10.8) and about 1 with undo (1.01). At p = 0.10: 9.0 and 1.06. `damaged_per_wrong_entry`.
- Undo does not bring it all back: at p = 0.10 the stream is still 4.3 points below clean (mean; −10.0 to 0.0 over seeds), because the wrong entry acts for the rest of its week.
- Check: on Paul's data with p = 0, the fake ranker gives the same first choice as the real night V4a-filter run on 638 of 638 emails (`checks` in the file).
- **Side result:** on ext-1, the filter on top of "always line A" gets **87.6** on the stream. The real V4a-filter-r with the try-4 brain gets 81.3. These are different runs (not a paired test), but it means the try-4 brain's own mistakes cost about 6 points. See section 10.

### Error analysis: what the remaining misses are made of

Night run (Paul v1, n=343): `results/error_analysis.json`. V2 missed 75: every one of them is an email where a rule moves the answer away from line A. V4a-filter (extra) missed 26: 13 ballast habit, 9 Parana, 2 age limit, 1 named ship, 1 EU carbon. B4 missed 23, all from unwritten rules.

**New for ext-1** (written today by `scripts/error_analysis.py --runs runs/ext1-v2r-full runs/ext1-v4a-r-full runs/ext1-v4a-filter-r-full runs/ext1-b4-full --out results/error_analysis_ext1.json`; no model). Stream, n=331. One cause per email.

| Cause of the right answer | Written down? | Stream emails | V2-r misses | V4a-r misses | V4a-filter-r misses (extra) | B4 misses |
|---|---|---:|---:|---:|---:|---:|
| Closed port (Alexandria) | news | 25 | 20 | 13 | 0 | 0 |
| Blocked customer (Delta Fert) | memo | 14 ⚠ | 14 | 14 | 0 | 0 |
| Customer age limit (15 years) | handbook | 20 | 20 | 18 | 3 | 0 |
| Ballast habit | no | 9 ⚠ | 9 | 9 | 8 | 9 |
| Customer refuses a named ship | no | 7 ⚠ | 7 | 6 | 2 | 6 |
| Parana: no scrubber ships | no (silent) | 28 | 27 | 26 | 27 | 28 |
| EU carbon cost | memo | 2 ⚠ | 2 | 2 | 1 | 0 |
| New ship is right, no rule | fleet packet | 63 | 0 | 14 | 5 | 0 |
| Pure calculator (line A is right) | table | 114 | 2 | 16 | 16 | 0 |
| Automatic (no ship can do it) | - | 49 | 0 | 0 | 0 | 0 |
| **All** | | 331 | **101** | **118** | **62** | **43** |

(The script also writes a Markdown section; its text is written for the night run and gave wrong sentences for these runs, so we deleted that file and kept only the JSON.)

**Reading:**
- V2-r misses the rule emails, like the night V2: 99 of its 101 misses. The other 2 are pure-calculator emails where it said "no ship".
- V4a-r fixes 7 closed-port emails, but **breaks 30 emails the calculator gets right** (16 pure calculator + 14 new ships). That is the whole reason it is below B3.
- V4a-filter-r fixes all closed-port and blocked-customer emails and most age-limit emails, but it still breaks 21 emails the calculator gets right (16 pure calculator + 5 new ships). These come from the try-4 brain, not from the filter.
- Parana (28 emails) is now the biggest single miss for every system, B4 included.

---

## 9. Predictions vs results

Source: `docs/writeup/PREDICTIONS_EXT.md` (written 23:48 on 21 Nov, when only B0-B5 and V1 had finished; committed in `666a7ad` at 00:09:37). **Careful with V2-r on ext-1:** it was running at 23:48 and had finished at 23:54:07, before the commit (`runs/ext/queue.log`). Git cannot prove its result was not seen, so its two lines below count as weaker evidence. Every other job finished after the commit. **Hit** = inside the predicted range (or the predicted verdict is right). **Miss** = outside. **Direction right** = the sign is right, but no range was given, or the size is off. We did not change the predictions page.

### Stream, ext-1 (n=331)

| Job | Predicted point (range) | Result | Hit? | Predicted verdict vs B3 | Result | Hit? |
|---|---|---:|---|---|---|---|
| V2-r | 68.0 (65 to 70.5) | 69.5 | hit | at or below, not clear | −0.3 (−1.5 to 0.6) | hit |
| V3-r | 65.0 (59 to 70) | 66.5 | hit | below, clear | −3.3 (−6.3 to −0.6) | hit |
| V4a-r | 63.5 (57 to 69) | 64.4 | hit | below, clear, about −6 | −5.4 (−9.4 to −1.5) | hit |
| V4a-filter-r | 79.0 (73 to 85) | 81.3 | hit | above, clear, about +9; below B4, clear | +11.5 (6.3 to 16.6); −5.7 (−8.8 to −2.7) | hit, hit |
| V3-filter-r | 76.0 (70 to 82) | 75.8 | hit | above, clear; about 3 below V4a-filter-r | +6.0 (1.8 to 10.6); 5.4 below | hit; direction right |
| V4b replay | 68.0 (64 to 71) | 67.7 | hit | not clear; = V2-r within ±2 | −2.1 (−3.6 to −0.6) clear; −1.8 | **miss**; hit |
| V4b no replay | 68.0 (64 to 71) | **61.3** | **miss** | not clear; = replay within ±2 | −8.5 clear; 6.3 below replay | **miss**; **miss** |
| V4c-r | 64.0 (58 to 70) | 67.4 | hit | below, clear | −2.4 (−5.1 to 0.3), not clear | **miss** |
| V4c-move-r | 64.0 (58 to 70) | 67.7 | hit | below; = V4c-r within ±3 | −2.1 (−4.8 to 0.6); +0.3 | direction right; hit |

### Key comparisons

| Prediction | Result | Hit? |
|---|---|---|
| V4a-r worse than V2-r, clear, about −4.5 | −5.1 (−9.1 to −1.2) | hit |
| Replay vs no replay: no clear difference on the stream | +6.3 (3.3 to 9.7) | **miss** |
| ... on retention: both within 2 emails of week 0 at weeks 4 and 8, week 0 about 86-89 of 98 | 87, 87, 87 for both | hit |
| ... on backward transfer: `end` minus `own` within ±6 on every change | replay: Delta Fert 16 → 0 (−16). No replay: EU carbon −28, Lindqvist +14, reopens +34 | **miss** |
| Filter beats B3 clearly on both worlds | ext-1 clear; seed2 3.9 (−0.6 to 8.4) not clear | **miss** (half) |
| V2-r leaves line A on 3 to 8% of non-automatic stream emails | 1.4% (4/277) | **miss** |

### Change exams, ext-1, round own (24 decides cells + 24 clean-control cells)

**39 of 48 cells inside the predicted range** (computed from the unrounded values in `scores.json`). If each result is first rounded to whole points, as in the table of section 5, it is 41 of 48: two cells miss by only 0.1 and 0.2 points (marked "edge" below). The 9 misses:

| Cell | Predicted | Result |
|---|---|---|
| V2-r, Alexandria closes, clean control | 94 (85-100) | 84 |
| V4a-r, EU carbon, decides | 4 (0-15) | 20 |
| V4a-r, Alexandria reopens, decides | 76 (55-92) | 94 |
| V4c-r, Alexandria reopens, clean control | 84 (70-95) | 96 |
| V4a-filter-r, Lindqvist, decides | 76 (62-88) | 90 |
| V4a-filter-r, Alexandria reopens, decides | 82 (65-95) | 96 |
| V4a-filter-r, Alexandria reopens, clean control | 85 (70-95) | 96 |
| V4a-r, Alexandria closes, clean control (edge) | 84 (72-95) | 71.9 (23/32) |
| V4c-r, Delta Fert blocked, clean control (edge) | 84 (70-95) | 95.2 (20/21) |

7 of the 9 misses are **better** than predicted: we expected the notebook brain to break the reopen and new-ship emails more than it did.

Other change-exam predictions:
- No notebook version below 50 on reopens (else the retirement failed): lowest notebook version 90 (V4c-r). **Hit.**
- Every system below 15% on the 26 Parana "another ship" emails: highest 3/26 (V4c-r, and V2-r shuffled, round own; `results/extra_analyses.json`). **Hit.**
- Parana decides, V4b and V4c vs B3: no clear difference. V4b replay +6 (0 to 12, touches 0), V4b no replay +2 (0 to 6): not clear. **V4c-r +12 (4 to 22) and +40 at the end (26 to 54): clear.** **Miss** for V4c (but the gain is declines, section 5).

### ext-seed2 (n=308)

| Prediction | Result | Hit? |
|---|---|---|
| B3 exactly 76.6, B4 exactly 86.7 | 76.6, 86.7 | hit, hit |
| V2-r 74.5 (71 to 77.5); not clear vs B3 | 75.0; −1.6 (−3.2 to −0.3) clear | hit; **miss** |
| V4a-r 70.0 (64 to 76); below, clear | 72.4; −4.2 (−8.4 to −0.3) | hit; hit |
| V4a-filter-r 83.0 (78 to 87); above B3 clear; below B4 | 80.5; 3.9 (−0.6 to 8.4) not clear; −6.2 clear | hit; **miss**; hit |
| V4c-r 70.5 (64 to 76); below, clear | 76.0 (on the edge); −0.6 not clear | hit; **miss** |
| Same order as ext-1: V4a-filter-r > B3 ≥ V2-r > V4a-r ≈ V4c-r | 80.5 > 76.6 > V4c-r 76.0 > V2-r 75.0 > V4a-r 72.4 | **miss** on the points (V4c-r is above V2-r, not next to V4a-r). Paired, V4c-r vs V4a-r is +3.6 (−0.3 to 7.5) and V4c-r vs V2-r +1.0 (−1.6 to 3.9), both not clear |
| Every vs-B3 verdict the same as on ext-1 | same for V4a-r and V4c-r; different for V2-r and the filter | **miss** (2 of 4) |
| Every change-exam cell within 10 points of its ext-1 prediction (Parana decides of notebook versions may be up to 10 more points lower) | 38 of 48 cells (unrounded values) | **miss** |
| Parana decides below 15% for every system | V4a-r 20, V4a-filter-r 16 | **miss** |

### Added jobs

| Prediction | Result | Hit? |
|---|---|---|
| V2-r shuffled: stream 65 (60 to 70) | 65.6 | hit |
| ... paired vs V2-r about −3 (−7 to 0) | −3.9 (−6.9 to −0.9) | hit |
| ... picks the calculator's best on at least 85% | 90.3% | hit |
| ... label A about 20 to 35% | 19.5% | **miss** (just below) |
| try 5: obey 26.9% (21/78), fooled 10.3% (4/39) | 26.9%, 10.3% | hit, hit |
| try 4: obey 45% (35 to 56), fooled 15% (5 to 28) | 51.3%, 15.4% | hit, hit |
| try 4 − try 5 about +18 points; Wilson ranges barely overlap or not | +24.4; no overlap | direction right; hit |

### Not in the predictions: the seed2 V4b pair

`docs/writeup/PREDICTIONS_EXT.md` has no line for `seed2-v4b-replay-r-full` or `seed2-v4b-noreplay-r-full`. These two jobs were added on 22 Nov after the ext-1 forgetting result was known (`configs/jobs_seed2_v4b.yaml`, commit `138e279`). They are not counted in any hit/miss number below. If we had written the prediction the re-grade suggested ("no replay below replay, clear"), it would have been a **miss** (+0.6, range −1.3 to 2.3).

### Summary, honestly

- **Points (single numbers with a range): 21 of 23 hit** (ext-1 stream 8 of 9, seed2 6 of 6, added jobs 7 of 8). The 2 misses: V4b no replay (61.3, predicted 64 to 71) and the label-A share of V2-r shuffled (19.5%, predicted 20 to 35%).
- **Change-exam cells: 39 of 48 hit** on ext-1 (41 of 48 at whole-point rounding). On seed2, 38 of 48 within 10 points (predicted: all).
- **Verdicts and comparisons (clear / not clear, order, within ±): 15 hit, 16 miss, 3 direction right** (34 lines, counting every verdict line of the tables above; ext-1 stream verdicts 8 / 4 / 2, key comparisons 2 / 4 / 0, other change-exam lines 2 / 1 / 0, seed2 2 / 7 / 0, added jobs 1 / 0 / 1).
- **What we got wrong, in one line each:** (1) we expected replay and no replay to be the same, but no replay broke for one week; (2) we under-estimated how close V4c-r and the replay version stay to the calculator (V4c-r is not clearly below, V4b replay is clearly but only a little below); (3) we over-estimated the filter on seed2; (4) the new brain sticks to line A even more than we thought (1.4%, not 3 to 8%).
- Picture for the paper: `results/paper/F8_replication.png` shows the predicted order in its caption.

---

## 10. What surprised us

1. **No replay broke for exactly one week, and only in one world.** On ext-1: 6 of 36 right in week 6, line B on 29 of 30 emails, then back to normal, and our forgetting exam did not see it (asked only after weeks 4 and 8). On ext-seed2 the same pair never broke (worst week: 2 emails apart; +0.6 overall, not clear). So our "best planned-system result" was one event. Forgetting can be short and current, and it can also just not happen.
2. **The new brain follows the rank column, and then copies the calculator anyway.** With shuffled rows it still finds the best ship 90.3% of the time (the rank column tells it which row is best). But on the sorted table it leaves line A only 4 times in 277. Reading the numbers is not the same as learning the rules.
3. **The notebook brain is a cost, not a help, even inside the filter.** The filter on "always line A" gets 87.6 on ext-1 (control test), above B4 (87.0). With the try-4 brain under it, 81.3. The brain's own mistakes (16 pure-calculator emails and 5 new-ship emails broken, `results/error_analysis_ext1.json`) eat about 6 points.
4. **V4c-r learned "Parana = decline".** Its Parana score at the end went from 12 to 40, but only by declining, and it now refuses good Parana emails too (clean controls 85 → 68). A real "learned a habit" result, but the wrong habit.
5. **The move step forgets old skills.** V4c-move: 80/98 after week 8 against 90/98 for V4c (−10.2). Three times more training examples for no gain on the stream.
6. **The planned notebook brain did better on the change exams than we predicted** (7 of 9 cell misses were on the good side), but worse on the stream (it breaks 30 calculator emails).

---

## 11. Laptop

- 24 jobs in 6 h 2 min, highest peak 4.75 GB, 0 kills, lowest free memory 4.49 GB (section 1). The laptop is still enough for the 3B model.
- **New risk: battery.** With the 27 W charger the battery drains under load. One hibernation already. The battery guard is ready but untested in a real low-battery case (`runs/ext/battery.log` is empty because it does not exist). Use a stronger charger for the next long run.

---

## 12. To decide (max 5, each with a suggestion)

1. **What is the main claim of the paper now?**
   Suggestion (updated 22 Nov): "the notebook content is right and the small brain cannot use it". Main evidence: filter vs B3 on the change exams, clear in both worlds (+15.8 and +12.8, n=600 each; extra; predictions existed for the stream and the single change cells, not for this paired number), V4a-r below B3 in both worlds (−5.4 and −4.2). Say clearly that the filter's stream gain does not replicate clearly on seed2 (+3.9, range −0.6 to 8.4). **Drop "weekly retraining needs replay" from the main claim:** the +6.3 did not replicate (+0.6 on ext-seed2).
2. **How to report the predictions.**
   Suggestion: one table in the paper (Section 6.5/6.6) with every line of section 9, misses included. Say "points mostly right, verdicts often wrong". Do not change `docs/writeup/PREDICTIONS_EXT.md`, only add the "result" column (the page allows this).
3. **Fix the forgetting test?**
   **Update 22 Nov:** the ext-seed2 replication found no collapse (+0.6, range −1.3 to 2.3). New suggestion: in the paper, describe the week-6 break as "a collapse in one world that did not repeat in the replication world"; keep replay as cheap insurance; do not call it a stable effect. Still say the old-skills rounds (weeks 0, 4, 8) were too few to see a one-week break. Old suggestion, kept for the record: describe the week-6 break as the forgetting result. For a rerun, ask the old-skills exam every week. That is a code change in the harness plus one V4b no-replay run (about 22 min), ideally with 2 more seeds to see if the break happens again. Only if we have time before 1 Dec.
4. **Run more on ext-seed2?**
   **Done 22 Nov** (39 min together, `runs/ext/queue_seed2_v4b.log`), but without a prediction committed first. Result: no replication (section 4). Next suggestion: **stop here for forgetting**, unless the team wants 2 more ext-1 no-replay seeds (17 to 22 min each: 16.7 min on ext-seed2, 21.8 min on ext-1, section 1) to see how often a collapse happens. Decide before the talk; do not let it delay the writeup.
5. **Fix the compare tool for change rounds?**
   Suggestion: yes, small fix: `compare_runs` should use `rows_of(rows, split)` so that `--split change@own` works. Add a test. **Done** (commit `90227c6`); the change-round numbers are also in `results/extra_analyses.json` (section 4).

---

## 13. What is weak and we know it

- **Everything "-r" is post-hoc.** The brain2 adapters, the rank column, the filters and the extended worlds were all made after we saw the night results. What saves us: their ext results were predicted before they ran (`666a7ad`), except V2-r on ext-1, which was running when the predictions were written and had finished before the commit (section 9). The control test was not predicted. The four quick fixes of section 7b are post-hoc too, with guesses committed before they ran (`docs/writeup/PREDICTIONS_NIGHT2.md`).
- **Both brain2 adapters failed their gates** (obey 54.8% and 26.9%, goal 80%). We ran them anyway, against our own stop rule. In the night of 23 to 24 Nov try 6b also ran on the test weeks without passing its gates (with the note rule it passes only R3), by decision O3. Try 8 failed R3, so by O3 it should not have run there; it ran anyway, as an extra after try 6b broke (sections 7 and 7b).
- **One seed per world, one run per system.** Seed2 has 10 systems (6 planned, the V4b pair added later, and the two night runs of section 7b); there is no seed2 run for the shuffle test, V4c-move, the new "both" or try 8.
- **The week-6 break is one event.** It did not happen again on ext-seed2 (section 4). We do not know how often it happens; two worlds cannot tell us that.
- **The seed2 V4b pair was not predicted** (added after the ext-1 result, section 9).
- **Our own data.** ext-1 and ext-seed2 come from our fork of Paul's version 1 code. Paul has not reviewed it. The same team wrote the generator and the validator.
- **The ext worlds were designed knowing the night results** (Parana boost, change exams). Not tuned on any system, but not blind.
- **Small cells.** On the stream, blocked customer (14), EU carbon (2), ballast (9) and named ship (7) are below 20. The change exams fix this for the 6 changes (50 + 50 each).
- **Code changed while the queue ran.** Runs carry 5 different commit stamps (`git_commit` in `scores.json`: `f1eebb8` for B0-B5 and V1, `f1eebb8+dirty` for V2-r, `86410a3+dirty` for V3-r, `666a7ad` for V4a-r, the two filters and V4b replay, `83d2b08` for the rest). Between `f1eebb8` and `83d2b08` the only code changes are in `src/argo/eval/systems.py` and `src/argo/models/system_v2_shuffled.py` (for the shuffle job) plus the job list. "+dirty" means there were uncommitted changes at that moment, which we cannot see any more. We did not check line by line that no job was affected.
- **The compare tool returns n=0 for change rounds** (section 4).
- **Checked again on 22 Nov by a second pass:** every table number on this page was recomputed from `scores.json`, every paired line with `paired_bootstrap` (all matched), and the counts from `log.jsonl`. The fixes from that pass are: the V2-r prediction timing, the rank-column caveat of the shuffle test, the change-exam cell count (39 of 48 unrounded), the seed2 "learned" line for B4, and three wording fixes in sections 7, 8 and 10. Our change-round comparisons use the same functions; since 22 Nov they, the backward-transfer table, the Parana split, the week-6 counts, the alarm weeks, the moves and the old-skills same-choice count are recomputed by `scripts/extra_analyses.py` into `results/extra_analyses.json`, which also checks each one against the number cited here and in the paper (112 checked, 0 differ, after the seed2 V4b runs were added). That pass corrected four small claims: the ext-seed2 old-skills range (−3.4, not −2.2, when B4 is counted), the tie for the highest Parana ship count (V2-r shuffled also 3/26), the Parana split of V3-r, V3-filter-r and V2-r shuffled (paper Appendix C5), and the alarm systems of ext-1 week 4 (paper 7.5).
- **The control test uses a fake ranker** (always line A), so it says nothing about the brain under wrong teaching.
- **Laptop battery** (section 11).

### Numbers checked
Every number on this page was read from the file named next to it, or counted from `runs/*/log.jsonl` with the eval code (`argo.eval.metrics`). Paired tests: `python -m argo.eval.metrics --compare` and, for change rounds and old-skills rounds, the same `paired_bootstrap` function in `scripts/extra_analyses.py` (`results/extra_analyses.json`); the night pairs of section 7b use the same compare function (`compare_runs`), called by `scripts/night2_facts.py` and `scripts/night2_report.py`. No number is estimated by hand.
