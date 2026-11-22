# Predictions for the ext runs, written before their results

**Written at 2026-11-21 23:48:10 PST, before results.** (Time from the `date` command. The lead commits this file right away, so git holds the time.)

**Jobs finished at that time** (from `runs/ext/queue.log`, `"event": "end"`, all exit 0): `ext1-b0-full`, `ext1-b1-full`, `ext1-b2-full`, `ext1-b3-full`, `ext1-b4-full`, `ext1-b5-full`, `ext1-v1-full`. Running at that time: `ext1-v2r-full` (started 23:36:58). I did not open the `scores.json` or `log.jsonl` of any job in `configs/jobs_ext.yaml`, finished or not. The jobs below are the ones that had not finished.

Why this page exists: critique item 1 (`docs/writeup/INSTRUCTOR_CRITIQUE.md`, Section 2). The brain2 design and the filters came after we saw Paul's stream. Predictions written down before the ext results answer "you tuned on the test set", and they give the paper a confirmatory part.

## Words used here

- **Point:** our best guess. **Range:** where we expect the number to land. This is a guess, not a statistical range.
- **Clear:** the paired bootstrap range (`python -m argo.eval.metrics --compare`, same emails) does not include 0. "Not clear" = the range includes or touches 0.
- **Decides / clean control:** see `docs/DATA_EXT.md`. Change exams are read in round `own` (`change_exams.changes.<name>.rounds.own.decides.top1` and `.control_clean.top1`).
- **Line A:** the first table row, the calculator's best ship (B3).

## The evidence the predictions use

| # | Evidence | Number | Source |
|---|---|---|---|
| E1 | Validator baselines ext-1: B3, B4 (stream) | 69.8, 87.0 (n=331) | `docs/DATA_EXT.md` |
| E2 | Validator baselines ext-seed2: B3, B4 | 76.6, 86.7 (n=308) | `docs/DATA_EXT.md` |
| E3 | Change exams ext-1, B3 decides / all controls | closes 0/86, Parana 0/86, Lindqvist 84/90, Delta Fert 0/92, ETS 0/88, reopens 96/92 | `docs/DATA_EXT.md` |
| E4 | Change exams ext-1, B4 decides | closes 100, Parana 0, Lindqvist 92, Delta Fert 100, ETS 98, reopens 98 | `docs/DATA_EXT.md` |
| E5 | Smoke runs ext-1 (stream weeks 1-2, n=85): B3, B4, V2-r, V4a-r | 77.6, 95.3, 75.3, 68.2 | `runs/ext1-*-smoke/scores.json` (smoke runs, not queue jobs) |
| E6 | Same smoke logs, 63 non-automatic stream emails: V2-r takes line A 60 times (3 "no ship"), V4a-r 50 times (7 "no ship"). Same first choice as B3: V2-r 82/85, V4a-r 72/85 | so V2-r's 3 changes from B3 lose 2 right answers net, V4a-r's 13 changes lose 8 net | `runs/ext1-*-smoke/log.jsonl`, counted 23:47 |
| E7 | try-5 brain (V2-r, V4b-r): dev sorted 89.5, shuffled 88.2, label A on shuffled tables 48.8%, obey 26.9% (n=78), fooled 10.3% (n=39) | | `results/brain2_try5_gates.json` |
| E8 | try-4 brain (V3-r, V4a-r, filters, V4c-r): dev sorted 88.7, shuffled 81.1, obey 54.8% (n=42); closed discharge 6/7, closed load 4/7, refused ship 6/7, age 7/12, blocked customer 0/7, no scrubber 0/2; fooled 16.7% (n=18) | | `results/brain2_try4_gates.json` |
| E9 | Night run on Paul v1: every V2-brain version = B3 (78.1); weekly retrains changed no first choice; retention 87/98 in weeks 0, 4, 8 for replay and no replay; V4a-filter 92.4 vs B4 93.3; V3-filter 88.9 | | `docs/STATUS.md`, sections 2, 3, 5 |
| E10 | Night shuffle test: V2 78.1 vs V2-shuffled 26.2, paired −51.9 | | `docs/STATUS.md`, section 3 |
| E11 | Night: no system learned the silent Parana rule (0 of 9 for V2, V4c, V4a-filter) | | `docs/STATUS.md`, section 4 |
| E12 | Parana decides in ext-1: 24 of 50 are "no ship" answers | | `docs/DATA_EXT.md`, "Limits" |

Main reasoning in three lines:
1. The try-5 brain reads the table (E7) and so mostly stays on line A on a sorted table; when it leaves line A it is usually wrong (E6). So V2-r is at B3 or slightly below.
2. The try-4 brain obeys some notes (E8) but leaves line A much more often, and in the smoke run this cost 8 right answers out of 85 (E6). So the planned notebook versions on it are below B3, unless the notes it obeys are worth more than its misreads. In weeks 1-2 (Alexandria closes in week 1) they were not.
3. The filter does in code what the try-4 brain cannot (E9), so it should beat B3 clearly, but the try-4 brain's misreads (E6) pull it further below B4 than in the night run.

## 1. Stream top-1, ext-1 (n=331)

| Job | System | Point | Range | vs B3 (69.8): direction, clear? | Main evidence |
|---|---|---:|---|---|---|
| ext1-v2r-full | V2-r (try 5) | 68.0 | 65 to 70.5 | at or below B3, not clear (−2, range about −4 to 0) | E1, E5, E6, E7 |
| ext1-v3r-full | V3-r (try 4, news + documents) | 65.0 | 59 to 70 | below B3, clear | E5, E6, E8 |
| ext1-v4a-r-full | V4a-r (try 4, + corrections) | 63.5 | 57 to 69 | below B3, clear (about −6) | E5, E6, E8 |
| ext1-v4a-filter-r-full | V4a-filter-r (extra) | 79.0 | 73 to 85 | above B3, clear (about +9); below B4 (87.0), clear | E1, E6, E9 |
| ext1-v3-filter-r-full | V3-filter-r (extra) | 76.0 | 70 to 82 | above B3, clear; below V4a-filter-r by about 3 | E9 (night gap 3.5) |
| ext1-v4b-replay-r-full | V4b-replay-r | 68.0 | 64 to 71 | at or below B3, not clear; = V2-r within ±2 | E7, E9 |
| ext1-v4b-noreplay-r-full | V4b-no-replay-r | 68.0 | 64 to 71 | at or below B3, not clear; = V4b-replay-r within ±2 | E7, E9 |
| ext1-v4c-r-full | V4c-r | 64.0 | 58 to 70 | below B3, clear | E5, E6, E8 |
| ext1-v4c-move-r-full | V4c-move-r | 64.0 | 58 to 70 | below B3; = V4c-r within ±3 | E8, E9 (night move +0.9) |

Key comparisons (critique item 1):
- **V2-r vs B3:** no clear win. Point −2.
- **V4a-r vs V2-r:** V4a-r worse, clear. Point −4.5. The notebook does not pay on the try-4 brain.
- **V4b-replay-r vs V4b-no-replay-r:** no clear difference on the stream, on retention (both within 2 emails of their week-0 value at weeks 4 and 8; week 0 about 86 to 89 of 98, E7, E9), or on change-exam backward transfer (`end` minus `own` within ±6 points on every change).
- **V4a-filter-r vs B3:** better, clear, on both worlds (below).
- **V2-r leaves line A** on 3 to 8% of non-automatic stream emails (smoke: 3 of 63, E6).

## 2. Change exams, ext-1, round `own` (top-1 %, n=50 decides; clean controls n = 50 minus the controls another change decides)

Each cell: decides point (range) / clean control point (range).

| Change | V2-r | V4a-r | V4c-r | V4a-filter-r |
|---|---|---|---|---|
| Alexandria closes | 2 (0-8) / 94 (85-100) | 45 (20-75) / 84 (72-95) | 40 (15-70) / 84 (72-95) | 94 (84-100) / 85 (72-95) |
| Parana no scrubber (silent) | 4 (0-12) / 95 (86-100) | 10 (0-25) / 84 (72-95) | 12 (0-30) / 84 (72-95) | 8 (0-20) / 85 (72-95) |
| Lindqvist ships | 80 (70-90) / 94 (80-100) | 74 (60-88) / 85 (65-100) | 74 (60-88) / 85 (65-100) | 76 (62-88) / 86 (65-100) |
| Delta Fert blocked | 2 (0-8) / 94 (85-100) | 12 (0-35) / 84 (70-95) | 12 (0-35) / 84 (70-95) | 94 (84-100) / 85 (70-95) |
| EU carbon cost | 2 (0-8) / 94 (85-100) | 4 (0-15) / 84 (70-95) | 4 (0-15) / 84 (70-95) | 4 (0-15) / 85 (70-95) |
| Alexandria reopens | 90 (80-98) / 93 (82-100) | 76 (55-92) / 84 (70-95) | 76 (55-92) / 84 (70-95) | 82 (65-95) / 85 (70-95) |

Reasons:
- **V2-r** has no notebook, so it can only be right on "decides" when line A is right or by a rare "no ship" (E6). So it copies B3 (E3): about 0 on closures, block, ETS and Parana; near B3 on Lindqvist and reopens. Clean controls near 100 (B3 gets 100% of the 34 clean Parana controls, `docs/DATA_EXT.md`).
- **V4a-r / V4c-r** (try 4): it follows closed-port notes (10 of 14 on dev) but not blocked-customer notes (0 of 7) (E8). So Alexandria closes is partly right and Delta Fert mostly wrong. Its misreads (E6) pull the clean controls and Lindqvist down by about 10. The Parana corrections give no reason, so the notebook gets no rule. Without a reason the try-4 brain has nothing to follow (E11). Its Parana right answers come mostly from "no ship" on the 24 decline cases (E12). V4c-r's retrains add at most a few points on Parana.
- **V4a-filter-r**: the code filter does closures and blocks without the model (E9: 20/20 and 17/17 in the night stream). It cannot see ETS (no keyword rule) or the silent Parana rule (no reason given). The try-4 brain's misreads still cost about 10 points on clean controls.
- **Unlearning:** reopens stays near B3 for V2-r. For the notebook versions it is lower, but not near 0, because the librarian retires the closure on the reopen news (`docs/STATUS.md`, section 6). If a notebook version gets below 50 on reopens, the retirement failed.
- **Parana decides for V4b/V4c vs B3** (critique item 1): no clear difference. Every system below 15% on the 26 ship answers.

## 3. Replication world ext-seed2 (n=308)

| Job | System | Point | Range | vs B3 (76.6) |
|---|---|---:|---|---|
| seed2-b3-full | B3 | 76.6 | exactly 76.6 (deterministic, = validator) | – |
| seed2-b4-full | B4 | 86.7 | exactly 86.7 (= validator) | above, clear |
| seed2-v2r-full | V2-r | 74.5 | 71 to 77.5 | at or below, not clear |
| seed2-v4a-r-full | V4a-r | 70.0 | 64 to 76 | below, clear |
| seed2-v4a-filter-r-full | V4a-filter-r (extra) | 83.0 | 78 to 87 | above, clear; below B4 |
| seed2-v4c-r-full | V4c-r | 70.5 | 64 to 76 | below, clear |

**Replication prediction:** the order on ext-seed2 is the same as on ext-1: V4a-filter-r > B3 ≥ V2-r > V4a-r ≈ V4c-r, and each vs-B3 comparison has the same "clear / not clear" verdict as on ext-1. Change exams on ext-seed2: every cell within 10 points of its ext-1 prediction above, except Parana decides for the notebook versions, which can be up to 10 points lower: only 14 (not 24) of its 50 are "no ship" answers (`docs/DATA_EXT.md`), so a system that is right on Parana mainly by declining gets fewer free points. We predict below 15% for every system.

## 4. Jobs added for critique item 5 (also not run yet)

| Job | Prediction | Evidence |
|---|---|---|
| ext1-v2r-shuffled-full (V2-r with shuffled rows and the rank column) | stream 65 (60 to 70); paired vs ext1-v2r-full −3 (range about −7 to 0), far from the night −51.9. Picks the calculator's best on at least 85% of non-automatic emails; label A about 20 to 35% | E7 (shuffled dev 88.2 vs sorted 89.5), E10 |
| brain2-obey-compare (try 4 and try 5 on the same 117 dev emails) | try 5: 26.9% obey (21/78) and 10.3% fooled (4/39), the same as its gate file, because it is the same emails and adapter. try 4: obey 45% (35 to 56), fooled 15% (5 to 28). Difference try 4 − try 5 about +18 points; the Wilson ranges barely overlap or do not overlap | E7, E8 |

## How we will check

When the queue ends: fill a column "result" next to each point, and mark each line **hit** (inside the range), **miss**, or **direction right, range wrong**. We will report all of them in the paper (Section 6.5 and 6.6), also the misses. We will not change this page after the commit, except to add that column.
