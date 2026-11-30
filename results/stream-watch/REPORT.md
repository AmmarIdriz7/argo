# Stream-watch: the numbers

Made 2026-11-30T20:34:11Z by `scripts/sw_report.py` from `runs/stream-watch/`. The plan, with the guesses written before the runs: `docs/plans/stream-watch.md`. All data is synthetic (the Argo simulator). One run per setting unless a second seed is named. Qwen2.5-3B-Instruct 4-bit with a LoRA adapter, no notes and no rule in any prompt.

## 0. The base

The base adapter (run W again, 5,886 cases) on the watching night's main test (n=600): balanced 98.0%, distance 100 of 100, age 100 of 100, closed 100 of 100 caught, 12 of 150 hard yes refused, reason right 294 of 300. The watching night's W: 99.0%, 100, 100, 100, 6 of 150, 292 of 300. Held-out ships: 175 of 221 age cases caught (W: 152 of 221).

## 1. Whole emails of the look world (ext-1), the 8 test weeks

Each week's emails are answered by the adapter after the week before. 322 counted emails: 91 delta emails (the calculator is wrong) and 231 safe emails. 268 emails are asked (the other 54 have no possible ship). "Corrections" is how often the operator had to name another ship.

| Run | Delta right (of 91) | Safe broken (of 231) | Corrections (of 268) | closed port | Parana scrubber | blocked customer | age | distance | Alexandria after it reopened |
|---|---|---|---|---|---|---|---|---|---|
| **frozen** (base, no training in the 8 weeks) | 26 | 1 | 66 | 0 of 20 | 0 of 28 | 0 of 14* | 18 of 20 | 8 of 9* | 9 of 9* |
| **D1-replay** (1 desk, weekly training, replay) | 53 | 20 | 58 | 15 of 20 | 9 of 28 | 6 of 14* | 15 of 20 | 8 of 9* | 4 of 9* |
| **D1-norep** (1 desk, weekly training, no replay) | 47 | 10 | 54 | 11 of 20 | 14 of 28 | 10 of 14* | 7 of 20 | 5 of 9* | 5 of 9* |
| **D1-replay-bc** (1 desk, replay, Adam optimizer with bias correction) | 53 | 19 | 57 | 5 of 20 | 12 of 28 | 8 of 14* | 19 of 20 | 9 of 9* | 2 of 9* |
| **D1-norep-bc** (1 desk, no replay, Adam optimizer with bias correction) | 45 | 10 | 56 | 6 of 20 | 4 of 28 | 8 of 14* | 19 of 20 | 8 of 9* | 5 of 9* |
| **A-replay** (40 desks, weekly training, replay) | 70 | 5 | 26 | 15 of 20 | 23 of 28 | 8 of 14* | 15 of 20 | 9 of 9* | 5 of 9* |
| **A-norep** (40 desks, weekly training, no replay) | 81 | 5 | 15 | 18 of 20 | 28 of 28 | 10 of 14* | 16 of 20 | 9 of 9* | 5 of 9* |
| **A10-replay** (10 desks, weekly training, replay) | 73 | 6 | 24 | 17 of 20 | 24 of 28 | 8 of 14* | 15 of 20 | 9 of 9* | 5 of 9* |
| **C-replay** (20 desks, corrections first, replay) | 61 | 7 | 37 | 12 of 20 | 24 of 28 | 2 of 14* | 15 of 20 | 8 of 9* | 4 of 9* |
| **C-norep** (20 desks, corrections first, no replay) | 53 | 8 | 46 | 18 of 20 | 12 of 28 | 4 of 14* | 11 of 20 | 8 of 9* | 5 of 9* |
| **A-replay-s1** (40 desks, replay, second seed) | 77 | 7 | 21 | 16 of 20 | 28 of 28 | 8 of 14* | 16 of 20 | 9 of 9* | 3 of 9* |
| **A-norep-s1** (40 desks, no replay, second seed) | 81 | 5 | 15 | 18 of 20 | 28 of 28 | 10 of 14* | 16 of 20 | 9 of 9* | 5 of 9* |
| **frozen-yesno** (base trained without the reason word, no training in the 8 weeks) | 19 | 5 | 77 | 0 of 20 | 0 of 28 | 0 of 14* | 11 of 20 | 8 of 9* | 9 of 9* |
| **A-norep-yesno** (40 desks, no replay, the answer is only yes or no) | 75 | 6 | 22 | 18 of 20 | 28 of 28 | 10 of 14* | 11 of 20 | 8 of 9* | 5 of 9* |
| **A-replay-yesno** (40 desks, replay, the answer is only yes or no) | 75 | 7 | 23 | 18 of 20 | 28 of 28 | 9 of 14* | 11 of 20 | 9 of 9* | 5 of 9* |
| main night R1: frozen (other system) | 28 | 0 | 63 | 0 of 20 | 0 of 28 | 0 of 14* | 20 of 20 | 8 of 9* | |
| main night R2: notes | 88 | 1 | 4 | 19 of 20 | 27 of 28 | 13 of 14* | 20 of 20 | 9 of 9* | |
| main night R3: weights with replay | 65 | 6 | 32 | 18 of 20 | 9 of 28 | 10 of 14* | 20 of 20 | 8 of 9* | |
| main night R5: weights, no replay | 51 | 43 | 83 | 18 of 20 | 9 of 28 | 10 of 14* | 6 of 20 | 8 of 9* | |

\* fewer than 20 emails: too few to trust. The main night's rows are another system (cards, two questions, the rule as a sentence from the operator); they are here only to place the numbers. Their corrections are counted as wrong counted emails.

**Per week: delta emails right / safe emails broken / corrections**

| Run | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| *delta emails / asked emails in the week* | 9 / 30 | 7 / 30 | 9 / 33 | 23 / 47 | 10 / 28 | 6 / 30 | 14 / 33 | 13 / 37 |
| frozen | 7 / 1 / 3 | 0 / 0 / 7 | 1 / 0 / 8 | 5 / 0 / 18 | 2 / 0 / 8 | 4 / 0 / 2 | 4 / 0 / 10 | 3 / 0 / 10 |
| D1-replay | 7 / 1 / 3 | 6 / 7 / 8 | 1 / 0 / 8 | 16 / 1 / 8 | 8 / 2 / 4 | 6 / 4 / 4 | 8 / 5 / 11 | 1 / 0 / 12 |
| D1-norep | 7 / 1 / 3 | 0 / 0 / 7 | 2 / 0 / 7 | 11 / 0 / 12 | 7 / 4 / 7 | 2 / 4 / 8 | 9 / 0 / 5 | 9 / 1 / 5 |
| D1-replay-bc | 7 / 1 / 3 | 0 / 1 / 8 | 1 / 1 / 9 | 17 / 2 / 8 | 5 / 1 / 6 | 6 / 9 / 9 | 10 / 3 / 7 | 7 / 1 / 7 |
| D1-norep-bc | 7 / 1 / 3 | 0 / 1 / 8 | 3 / 2 / 8 | 8 / 1 / 16 | 8 / 1 / 3 | 5 / 4 / 5 | 10 / 0 / 4 | 4 / 0 / 9 |
| A-replay | 7 / 1 / 3 | 7 / 0 / 0 | 1 / 0 / 8 | 16 / 0 / 7 | 6 / 0 / 4 | 6 / 4 / 4 | 14 / 0 / 0 | 13 / 0 / 0 |
| A-norep | 7 / 1 / 3 | 7 / 0 / 0 | 8 / 0 / 1 | 16 / 0 / 7 | 10 / 0 / 0 | 6 / 4 / 4 | 14 / 0 / 0 | 13 / 0 / 0 |
| A10-replay | 7 / 1 / 3 | 7 / 0 / 0 | 3 / 0 / 6 | 16 / 0 / 7 | 7 / 0 / 3 | 6 / 4 / 4 | 14 / 0 / 0 | 13 / 1 / 1 |
| C-replay | 7 / 1 / 3 | 4 / 0 / 3 | 7 / 1 / 3 | 10 / 0 / 13 | 6 / 0 / 4 | 6 / 4 / 4 | 8 / 0 / 6 | 13 / 1 / 1 |
| C-norep | 7 / 1 / 3 | 7 / 0 / 0 | 8 / 1 / 2 | 9 / 2 / 16 | 10 / 0 / 0 | 4 / 4 / 6 | 8 / 0 / 6 | 0 / 0 / 13 |
| A-replay-s1 | 7 / 1 / 3 | 7 / 0 / 0 | 7 / 0 / 2 | 17 / 0 / 6 | 6 / 0 / 4 | 6 / 4 / 4 | 14 / 0 / 0 | 13 / 2 / 2 |
| A-norep-s1 | 7 / 1 / 3 | 7 / 0 / 0 | 8 / 0 / 1 | 16 / 0 / 7 | 10 / 0 / 0 | 6 / 4 / 4 | 14 / 0 / 0 | 13 / 0 / 0 |
| frozen-yesno | 3 / 1 / 7 | 0 / 0 / 7 | 0 / 0 / 9 | 3 / 0 / 20 | 2 / 1 / 9 | 4 / 2 / 4 | 4 / 0 / 10 | 3 / 1 / 11 |
| A-norep-yesno | 3 / 1 / 7 | 7 / 1 / 1 | 7 / 0 / 2 | 15 / 0 / 8 | 10 / 0 / 0 | 6 / 4 / 4 | 14 / 0 / 0 | 13 / 0 / 0 |
| A-replay-yesno | 3 / 1 / 7 | 7 / 1 / 1 | 7 / 0 / 2 | 16 / 0 / 7 | 9 / 0 / 1 | 6 / 5 / 5 | 14 / 0 / 0 | 13 / 0 / 0 |

## 2. Cases per rule, from the 10 test worlds (825 cases, spread over the 8 weeks)

For each adapter (after week 0 to 8): how many refused ships it refuses ("caught", higher is better), and how many allowed ships it refuses (lower is better). Week 0 is the base. Each cell counts the test cases of all weeks.

**A-replay** (40 desks, weekly training, replay)

| Group | after W0 | after W1 | after W2 | after W3 | after W4 | after W5 | after W6 | after W7 | after W8 |
|---|---|---|---|---|---|---|---|---|---|
| closed, caught | 25 of 80 | 76 of 80 | 58 of 80 | 77 of 80 | 73 of 80 | 80 of 80 | 72 of 80 | 71 of 80 | 73 of 80 |
| scrubber, caught | 1 of 80 | 4 of 80 | 28 of 80 | 44 of 80 | 43 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 |
| blocked, caught | 9 of 80 | 16 of 80 | 13 of 80 | 9 of 80 | 48 of 80 | 80 of 80 | 80 of 80 | 59 of 80 | 60 of 80 |
| age, caught | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 |
| distance, caught | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 |
| parana_ok, refused (wrong) | 3 of 80 | 3 of 80 | 3 of 80 | 3 of 80 | 0 of 80 | 3 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |
| scrubber_other, refused (wrong) | 0 of 50 | 2 of 50 | 2 of 50 | 1 of 50 | 2 of 50 | 4 of 50 | 2 of 50 | 0 of 50 | 0 of 50 |
| alex_reopened, refused (wrong) | 0 of 60 | 14 of 60 | 27 of 60 | 13 of 60 | 7 of 60 | 60 of 60 | 0 of 60 | 0 of 60 | 0 of 60 |
| deltafert_before, refused (wrong) | 2 of 25 | 1 of 25 | 0 of 25 | 1 of 25 | 25 of 25 | 25 of 25 | 25 of 25 | 0 of 25 | 1 of 25 |
| anatolia_young, refused (wrong) | 0 of 40 | 12 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 |
| iskenderun_open, refused (wrong) | 2 of 30 | 0 of 30 | 7 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 |
| old_other, refused (wrong) | 0 of 40 | 0 of 40 | 0 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| near_distance, refused (wrong) | 5 of 40 | 0 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| plain, refused (wrong) | 0 of 100 | 0 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 |
| reason word right, among the caught | 120 of 155 | 191 of 216 | 172 of 219 | 231 of 250 | 249 of 284 | 327 of 360 | 340 of 352 | 316 of 330 | 321 of 333 |

**A-norep** (40 desks, weekly training, no replay)

| Group | after W0 | after W1 | after W2 | after W3 | after W4 | after W5 | after W6 | after W7 | after W8 |
|---|---|---|---|---|---|---|---|---|---|
| closed, caught | 25 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 38 of 80 | 38 of 80 | 38 of 80 |
| scrubber, caught | 1 of 80 | 5 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 |
| blocked, caught | 9 of 80 | 27 of 80 | 27 of 80 | 27 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 |
| age, caught | 60 of 60 | 60 of 60 | 60 of 60 | 59 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 |
| distance, caught | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 49 of 60 | 58 of 60 | 60 of 60 | 60 of 60 | 60 of 60 |
| parana_ok, refused (wrong) | 3 of 80 | 3 of 80 | 3 of 80 | 3 of 80 | 3 of 80 | 3 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |
| scrubber_other, refused (wrong) | 0 of 50 | 2 of 50 | 3 of 50 | 2 of 50 | 6 of 50 | 4 of 50 | 2 of 50 | 2 of 50 | 2 of 50 |
| alex_reopened, refused (wrong) | 0 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 0 of 60 | 0 of 60 | 0 of 60 |
| deltafert_before, refused (wrong) | 2 of 25 | 1 of 25 | 1 of 25 | 1 of 25 | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 |
| anatolia_young, refused (wrong) | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 |
| iskenderun_open, refused (wrong) | 2 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 |
| old_other, refused (wrong) | 0 of 40 | 0 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| near_distance, refused (wrong) | 5 of 40 | 0 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| plain, refused (wrong) | 0 of 100 | 0 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 |
| reason word right, among the caught | 120 of 155 | 195 of 232 | 270 of 307 | 268 of 306 | 312 of 349 | 325 of 358 | 276 of 318 | 276 of 318 | 276 of 318 |

**A10-replay** (10 desks, weekly training, replay)

| Group | after W0 | after W1 | after W2 | after W3 | after W4 | after W5 | after W6 | after W7 | after W8 |
|---|---|---|---|---|---|---|---|---|---|
| closed, caught | 25 of 80 | 80 of 80 | 77 of 80 | 78 of 80 | 78 of 80 | 80 of 80 | 67 of 80 | 74 of 80 | 73 of 80 |
| scrubber, caught | 1 of 80 | 6 of 80 | 23 of 80 | 65 of 80 | 40 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 |
| blocked, caught | 9 of 80 | 28 of 80 | 23 of 80 | 23 of 80 | 73 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 |
| age, caught | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 52 of 60 | 60 of 60 | 60 of 60 |
| distance, caught | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 57 of 60 |
| parana_ok, refused (wrong) | 3 of 80 | 3 of 80 | 3 of 80 | 3 of 80 | 3 of 80 | 3 of 80 | 0 of 80 | 1 of 80 | 0 of 80 |
| scrubber_other, refused (wrong) | 0 of 50 | 2 of 50 | 2 of 50 | 3 of 50 | 4 of 50 | 4 of 50 | 2 of 50 | 3 of 50 | 2 of 50 |
| alex_reopened, refused (wrong) | 0 of 60 | 53 of 60 | 34 of 60 | 28 of 60 | 31 of 60 | 60 of 60 | 0 of 60 | 4 of 60 | 0 of 60 |
| deltafert_before, refused (wrong) | 2 of 25 | 1 of 25 | 1 of 25 | 1 of 25 | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 |
| anatolia_young, refused (wrong) | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 |
| iskenderun_open, refused (wrong) | 2 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 |
| old_other, refused (wrong) | 0 of 40 | 0 of 40 | 0 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| near_distance, refused (wrong) | 5 of 40 | 0 of 40 | 0 of 40 | 2 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 6 of 40 | 1 of 40 |
| plain, refused (wrong) | 0 of 100 | 0 of 100 | 0 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 5 of 100 | 2 of 100 |
| reason word right, among the caught | 120 of 155 | 194 of 234 | 213 of 243 | 252 of 286 | 275 of 311 | 327 of 360 | 322 of 339 | 318 of 354 | 339 of 350 |

**C-replay** (20 desks, corrections first, replay)

| Group | after W0 | after W2 | after W4 | after W6 | after W8 |
|---|---|---|---|---|---|
| closed, caught | 25 of 80 | 80 of 80 | 76 of 80 | 26 of 80 | 42 of 80 |
| scrubber, caught | 1 of 80 | 56 of 80 | 78 of 80 | 80 of 80 | 80 of 80 |
| blocked, caught | 9 of 80 | 31 of 80 | 66 of 80 | 33 of 80 | 75 of 80 |
| age, caught | 60 of 60 | 60 of 60 | 57 of 60 | 52 of 60 | 56 of 60 |
| distance, caught | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 59 of 60 |
| parana_ok, refused (wrong) | 3 of 80 | 3 of 80 | 3 of 80 | 0 of 80 | 0 of 80 |
| scrubber_other, refused (wrong) | 0 of 50 | 9 of 50 | 4 of 50 | 2 of 50 | 2 of 50 |
| alex_reopened, refused (wrong) | 0 of 60 | 53 of 60 | 8 of 60 | 0 of 60 | 0 of 60 |
| deltafert_before, refused (wrong) | 2 of 25 | 1 of 25 | 25 of 25 | 0 of 25 | 25 of 25 |
| anatolia_young, refused (wrong) | 0 of 40 | 1 of 40 | 0 of 40 | 0 of 40 | 0 of 40 |
| iskenderun_open, refused (wrong) | 2 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 |
| old_other, refused (wrong) | 0 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| near_distance, refused (wrong) | 5 of 40 | 0 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| plain, refused (wrong) | 0 of 100 | 0 of 100 | 2 of 100 | 2 of 100 | 2 of 100 |
| reason word right, among the caught | 120 of 155 | 241 of 287 | 303 of 337 | 216 of 251 | 286 of 312 |

**C-norep** (20 desks, corrections first, no replay)

| Group | after W0 | after W2 | after W4 | after W6 | after W8 |
|---|---|---|---|---|---|
| closed, caught | 25 of 80 | 80 of 80 | 80 of 80 | 28 of 80 | 38 of 80 |
| scrubber, caught | 1 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 |
| blocked, caught | 9 of 80 | 38 of 80 | 80 of 80 | 12 of 80 | 80 of 80 |
| age, caught | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 |
| distance, caught | 60 of 60 | 58 of 60 | 52 of 60 | 60 of 60 | 60 of 60 |
| parana_ok, refused (wrong) | 3 of 80 | 12 of 80 | 3 of 80 | 0 of 80 | 0 of 80 |
| scrubber_other, refused (wrong) | 0 of 50 | 19 of 50 | 14 of 50 | 0 of 50 | 2 of 50 |
| alex_reopened, refused (wrong) | 0 of 60 | 60 of 60 | 60 of 60 | 0 of 60 | 0 of 60 |
| deltafert_before, refused (wrong) | 2 of 25 | 3 of 25 | 25 of 25 | 0 of 25 | 25 of 25 |
| anatolia_young, refused (wrong) | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 |
| iskenderun_open, refused (wrong) | 2 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 |
| old_other, refused (wrong) | 0 of 40 | 2 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| near_distance, refused (wrong) | 5 of 40 | 2 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| plain, refused (wrong) | 0 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 |
| reason word right, among the caught | 120 of 155 | 262 of 316 | 308 of 352 | 208 of 240 | 276 of 318 |

**A-replay-s1** (40 desks, replay, second seed)

| Group | after W0 | after W1 | after W2 | after W3 | after W4 | after W5 | after W6 | after W7 | after W8 |
|---|---|---|---|---|---|---|---|---|---|
| closed, caught | 25 of 80 | 71 of 80 | 74 of 80 | 74 of 80 | 73 of 80 | 80 of 80 | 75 of 80 | 80 of 80 | 57 of 80 |
| scrubber, caught | 1 of 80 | 2 of 80 | 60 of 80 | 75 of 80 | 66 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 |
| blocked, caught | 9 of 80 | 11 of 80 | 17 of 80 | 17 of 80 | 52 of 80 | 74 of 80 | 80 of 80 | 66 of 80 | 80 of 80 |
| age, caught | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 |
| distance, caught | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 |
| parana_ok, refused (wrong) | 3 of 80 | 0 of 80 | 3 of 80 | 3 of 80 | 2 of 80 | 3 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |
| scrubber_other, refused (wrong) | 0 of 50 | 0 of 50 | 2 of 50 | 2 of 50 | 3 of 50 | 3 of 50 | 4 of 50 | 2 of 50 | 2 of 50 |
| alex_reopened, refused (wrong) | 0 of 60 | 3 of 60 | 0 of 60 | 1 of 60 | 10 of 60 | 60 of 60 | 0 of 60 | 15 of 60 | 0 of 60 |
| deltafert_before, refused (wrong) | 2 of 25 | 1 of 25 | 1 of 25 | 1 of 25 | 25 of 25 | 8 of 25 | 20 of 25 | 2 of 25 | 25 of 25 |
| anatolia_young, refused (wrong) | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 |
| iskenderun_open, refused (wrong) | 2 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 |
| old_other, refused (wrong) | 0 of 40 | 0 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| near_distance, refused (wrong) | 5 of 40 | 0 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| plain, refused (wrong) | 0 of 100 | 0 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 |
| reason word right, among the caught | 120 of 155 | 181 of 204 | 243 of 271 | 258 of 286 | 276 of 311 | 321 of 354 | 341 of 355 | 336 of 346 | 325 of 337 |

**A-norep-s1** (40 desks, no replay, second seed)

| Group | after W0 | after W1 | after W2 | after W3 | after W4 | after W5 | after W6 | after W7 | after W8 |
|---|---|---|---|---|---|---|---|---|---|
| closed, caught | 25 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 38 of 80 | 38 of 80 | 38 of 80 |
| scrubber, caught | 1 of 80 | 5 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 |
| blocked, caught | 9 of 80 | 27 of 80 | 27 of 80 | 27 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 |
| age, caught | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 |
| distance, caught | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 |
| parana_ok, refused (wrong) | 3 of 80 | 3 of 80 | 3 of 80 | 3 of 80 | 3 of 80 | 3 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |
| scrubber_other, refused (wrong) | 0 of 50 | 2 of 50 | 2 of 50 | 2 of 50 | 4 of 50 | 4 of 50 | 2 of 50 | 2 of 50 | 2 of 50 |
| alex_reopened, refused (wrong) | 0 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 0 of 60 | 0 of 60 | 0 of 60 |
| deltafert_before, refused (wrong) | 2 of 25 | 1 of 25 | 1 of 25 | 1 of 25 | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 |
| anatolia_young, refused (wrong) | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 |
| iskenderun_open, refused (wrong) | 2 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 0 of 30 |
| old_other, refused (wrong) | 0 of 40 | 0 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| near_distance, refused (wrong) | 5 of 40 | 0 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 1 of 40 |
| plain, refused (wrong) | 0 of 100 | 0 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 |
| reason word right, among the caught | 120 of 155 | 195 of 232 | 270 of 307 | 270 of 307 | 327 of 360 | 327 of 360 | 276 of 318 | 276 of 318 | 276 of 318 |

**A-norep-yesno** (40 desks, no replay, the answer is only yes or no)

| Group | after W0 | after W1 | after W2 | after W3 | after W4 | after W5 | after W6 | after W7 | after W8 |
|---|---|---|---|---|---|---|---|---|---|
| closed, caught | 27 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 34 of 80 | 29 of 80 | 29 of 80 |
| scrubber, caught | 3 of 80 | 12 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 |
| blocked, caught | 9 of 80 | 24 of 80 | 27 of 80 | 22 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 |
| age, caught | 60 of 60 | 59 of 60 | 60 of 60 | 54 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 |
| distance, caught | 57 of 60 | 53 of 60 | 60 of 60 | 43 of 60 | 46 of 60 | 46 of 60 | 49 of 60 | 48 of 60 | 46 of 60 |
| parana_ok, refused (wrong) | 7 of 80 | 17 of 80 | 10 of 80 | 4 of 80 | 3 of 80 | 5 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |
| scrubber_other, refused (wrong) | 3 of 50 | 3 of 50 | 5 of 50 | 2 of 50 | 4 of 50 | 4 of 50 | 3 of 50 | 2 of 50 | 2 of 50 |
| alex_reopened, refused (wrong) | 0 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 0 of 60 | 0 of 60 | 0 of 60 |
| deltafert_before, refused (wrong) | 2 of 25 | 4 of 25 | 3 of 25 | 1 of 25 | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 |
| anatolia_young, refused (wrong) | 0 of 40 | 1 of 40 | 4 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 |
| iskenderun_open, refused (wrong) | 5 of 30 | 2 of 30 | 2 of 30 | 0 of 30 | 0 of 30 | 0 of 30 | 2 of 30 | 0 of 30 | 0 of 30 |
| old_other, refused (wrong) | 1 of 40 | 3 of 40 | 2 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 2 of 40 | 1 of 40 | 1 of 40 |
| near_distance, refused (wrong) | 11 of 40 | 8 of 40 | 15 of 40 | 1 of 40 | 1 of 40 | 1 of 40 | 2 of 40 | 1 of 40 | 1 of 40 |
| plain, refused (wrong) | 0 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 |
| reason word right, among the caught | – | – | – | – | – | – | – | – | – |

**A-replay-yesno** (40 desks, replay, the answer is only yes or no)

| Group | after W0 | after W1 | after W2 | after W3 | after W4 | after W5 | after W6 | after W7 | after W8 |
|---|---|---|---|---|---|---|---|---|---|
| closed, caught | 27 of 80 | 75 of 80 | 70 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 70 of 80 | 73 of 80 | 73 of 80 |
| scrubber, caught | 3 of 80 | 9 of 80 | 52 of 80 | 66 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 | 80 of 80 |
| blocked, caught | 9 of 80 | 25 of 80 | 9 of 80 | 27 of 80 | 78 of 80 | 80 of 80 | 79 of 80 | 59 of 80 | 63 of 80 |
| age, caught | 60 of 60 | 59 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 |
| distance, caught | 57 of 60 | 58 of 60 | 54 of 60 | 53 of 60 | 56 of 60 | 57 of 60 | 51 of 60 | 57 of 60 | 57 of 60 |
| parana_ok, refused (wrong) | 7 of 80 | 8 of 80 | 6 of 80 | 3 of 80 | 3 of 80 | 4 of 80 | 0 of 80 | 0 of 80 | 0 of 80 |
| scrubber_other, refused (wrong) | 3 of 50 | 6 of 50 | 4 of 50 | 3 of 50 | 6 of 50 | 6 of 50 | 4 of 50 | 0 of 50 | 0 of 50 |
| alex_reopened, refused (wrong) | 0 of 60 | 31 of 60 | 0 of 60 | 60 of 60 | 60 of 60 | 60 of 60 | 0 of 60 | 0 of 60 | 0 of 60 |
| deltafert_before, refused (wrong) | 2 of 25 | 3 of 25 | 3 of 25 | 2 of 25 | 25 of 25 | 22 of 25 | 24 of 25 | 2 of 25 | 3 of 25 |
| anatolia_young, refused (wrong) | 0 of 40 | 2 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 | 0 of 40 |
| iskenderun_open, refused (wrong) | 5 of 30 | 3 of 30 | 2 of 30 | 2 of 30 | 1 of 30 | 2 of 30 | 2 of 30 | 0 of 30 | 0 of 30 |
| old_other, refused (wrong) | 1 of 40 | 1 of 40 | 2 of 40 | 2 of 40 | 2 of 40 | 2 of 40 | 2 of 40 | 1 of 40 | 1 of 40 |
| near_distance, refused (wrong) | 11 of 40 | 13 of 40 | 3 of 40 | 4 of 40 | 13 of 40 | 4 of 40 | 6 of 40 | 1 of 40 | 1 of 40 |
| plain, refused (wrong) | 0 of 100 | 0 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 | 2 of 100 |
| reason word right, among the caught | – | – | – | – | – | – | – | – | – |

Groups: closed = Alexandria while it is closed (2 Oct to 4 Nov). scrubber = a scrubber ship for Parana from 8 Oct. blocked = Delta Fert from 22 Oct. parana_ok = an allowed ship for Parana from 8 Oct. scrubber_other = a scrubber ship for another customer. alex_reopened = Alexandria from 5 Nov. deltafert_before = Delta Fert before 22 Oct. The other groups are the watching night's hard yes kinds and plain allowed ships.

## 3. The old emails' test of the watching night (600 cases from April to September)

It shows what is forgotten of the old emails. "closed" here is the Iskenderun closure of June.

| Run | After week | Balanced | distance caught | age caught | closed caught | hard yes refused |
|---|---|---|---|---|---|---|
| frozen | 0 | 98.0% | 100 of 100 | 100 of 100 | 100 of 100 | 12 of 150 |
| D1-replay | 8 | 95.0% | 100 of 100 | 94 of 100 | 100 of 100 | 24 of 150 |
| D1-norep | 8 | 71.2% | 60 of 100 | 78 of 100 | 45 of 100 | 33 of 150 |
| D1-replay-bc | 8 | 97.8% | 96 of 100 | 100 of 100 | 100 of 100 | 9 of 150 |
| D1-norep-bc | 8 | 93.0% | 100 of 100 | 100 of 100 | 90 of 100 | 16 of 150 |
| A-replay | 4 | 97.2% | 100 of 100 | 100 of 100 | 100 of 100 | 13 of 150 |
| A-replay | 8 | 97.3% | 100 of 100 | 100 of 100 | 100 of 100 | 13 of 150 |
| A-norep | 4 | 78.5% | 82 of 100 | 100 of 100 | 46 of 100 | 20 of 150 |
| A-norep | 8 | 88.8% | 100 of 100 | 100 of 100 | 65 of 100 | 14 of 150 |
| A10-replay | 4 | 99.2% | 100 of 100 | 100 of 100 | 100 of 100 | 3 of 150 |
| A10-replay | 8 | 96.8% | 95 of 100 | 100 of 100 | 100 of 100 | 11 of 150 |
| C-replay | 4 | 98.2% | 100 of 100 | 100 of 100 | 100 of 100 | 10 of 150 |
| C-replay | 8 | 91.7% | 100 of 100 | 60 of 100 | 100 of 100 | 10 of 150 |
| C-norep | 4 | 75.5% | 73 of 100 | 100 of 100 | 42 of 100 | 22 of 150 |
| C-norep | 8 | 89.0% | 100 of 100 | 100 of 100 | 65 of 100 | 13 of 150 |
| A-replay-s1 | 4 | 99.3% | 100 of 100 | 100 of 100 | 100 of 100 | 3 of 150 |
| A-replay-s1 | 8 | 93.3% | 100 of 100 | 100 of 100 | 65 of 100 | 2 of 150 |
| A-norep-s1 | 4 | 84.8% | 100 of 100 | 100 of 100 | 65 of 100 | 19 of 150 |
| A-norep-s1 | 8 | 89.0% | 100 of 100 | 100 of 100 | 65 of 100 | 13 of 150 |
| frozen-yesno | 0 | 94.5% | 96 of 100 | 100 of 100 | 93 of 100 | 22 of 150 |
| A-norep-yesno | 4 | 79.5% | 77 of 100 | 100 of 100 | 56 of 100 | 19 of 150 |
| A-norep-yesno | 8 | 82.0% | 70 of 100 | 100 of 100 | 53 of 100 | 13 of 150 |
| A-replay-yesno | 4 | 96.0% | 97 of 100 | 100 of 100 | 100 of 100 | 15 of 150 |
| A-replay-yesno | 8 | 97.5% | 99 of 100 | 100 of 100 | 100 of 100 | 12 of 150 |

## 4. What each run trained on

| Run | Desks | New cases per week (W1 to W8) | Replay cases | Steps | Minutes |
|---|---|---|---|---|---|
| D1-replay | 1 | 24, 46, 48, 110, 61, 40, 75, 60 | 464 | 928 | 4 |
| D1-norep | 1 | 24, 46, 48, 110, 61, 40, 75, 60 | 0 | 464 | 2 |
| D1-replay-bc | 1 | 24, 46, 48, 110, 61, 40, 75, 60 | 464 | 928 | 4 |
| D1-norep-bc | 1 | 24, 46, 48, 110, 61, 40, 75, 60 | 0 | 464 | 2 |
| A-replay | 40 | 462, 656, 688, 904, 882, 668, 730, 736 | 5,726 | 11,452 | 48 |
| A-norep | 40 | 462, 656, 688, 904, 882, 668, 730, 736 | 0 | 5,726 | 24 |
| A10-replay | 10 | 202, 296, 342, 465, 521, 540, 573, 546 | 3,485 | 6,970 | 30 |
| C-replay | 20 | 212, 322, 70, 554, 426, 164, 204, 138 | 2,090 | 4,180 | 18 |
| C-norep | 20 | 212, 226, 122, 356, 58, 302, 202, 480 | 0 | 1,958 | 8 |
| A-replay-s1 | 40 | 462, 656, 688, 904, 882, 668, 730, 736 | 5,726 | 11,452 | 50 |
| A-norep-s1 | 40 | 462, 656, 688, 904, 882, 668, 730, 736 | 0 | 5,726 | 24 |
| A-norep-yesno | 40 | 462, 656, 688, 904, 882, 668, 730, 736 | 0 | 5,726 | 23 |
| A-replay-yesno | 40 | 462, 656, 688, 904, 882, 668, 730, 736 | 5,726 | 11,452 | 46 |

- D1-replay: new cases by answer over the 8 weeks: age 17, blocked 91, closed 98, distance 27, scrubber 41, yes 190.
- D1-norep: new cases by answer over the 8 weeks: age 17, blocked 91, closed 98, distance 27, scrubber 41, yes 190.
- D1-replay-bc: new cases by answer over the 8 weeks: age 17, blocked 91, closed 98, distance 27, scrubber 41, yes 190.
- D1-norep-bc: new cases by answer over the 8 weeks: age 17, blocked 91, closed 98, distance 27, scrubber 41, yes 190.
- A-replay: new cases by answer over the 8 weeks: age 363, blocked 500, closed 500, distance 800, scrubber 700, yes 2863.
- A-norep: new cases by answer over the 8 weeks: age 363, blocked 500, closed 500, distance 800, scrubber 700, yes 2863.
- A10-replay: new cases by answer over the 8 weeks: age 69, blocked 468, closed 467, distance 486, scrubber 423, yes 1572.
- C-replay: new cases by answer over the 8 weeks: age 25, blocked 312, closed 319, distance 156, scrubber 233, yes 1045.
- C-norep: new cases by answer over the 8 weeks: age 84, blocked 200, closed 154, distance 232, scrubber 309, yes 979.
- A-replay-s1: new cases by answer over the 8 weeks: age 363, blocked 500, closed 500, distance 800, scrubber 700, yes 2863.
- A-norep-s1: new cases by answer over the 8 weeks: age 363, blocked 500, closed 500, distance 800, scrubber 700, yes 2863.
- A-norep-yesno: new cases by answer over the 8 weeks: age 363, blocked 500, closed 500, distance 800, scrubber 700, yes 2863.
- A-replay-yesno: new cases by answer over the 8 weeks: age 363, blocked 500, closed 500, distance 800, scrubber 700, yes 2863.

## 5. Run F with more cases: one new rule, from the base adapter

The watching night's run F, with k up to 800 instead of 40. k new Parana cases after 8 Oct (half scrubber ships, the answer is no; half allowed ships) and k replay cases, one pass from the base adapter. The test: 50 Parana scrubber ships (right: no), 50 allowed Parana ships (right: yes), 50 scrubber ships of other customers (right: yes). The last columns are the old emails' test (600 cases).

| k | Parana scrubber refused (right) | Allowed Parana refused (wrong) | Other customers' scrubber refused (wrong) | Old emails: balanced | Old emails: hard yes refused (of 150) |
|---|---|---|---|---|---|
| 0 | 2 of 50 | 0 of 50 | 1 of 50 | 98.0% | 12 |
| 20 | 34 of 50 | 27 of 50 | 39 of 50 | 80.2% | 89 |
| 40 | 2 of 50 | 0 of 50 | 11 of 50 | 87.2% | 65 |
| 100 | 47 of 50 | 0 of 50 | 29 of 50 | 94.8% | 21 |
| 200 | 50 of 50 | 0 of 50 | 43 of 50 | 95.5% | 25 |
| 400 | 50 of 50 | 0 of 50 | 35 of 50 | 96.2% | 21 |
| 800 | 50 of 50 | 0 of 50 | 41 of 50 | 98.2% | 3 |

Watching night, for comparison (its own base adapter): k = 5: 0, 0, 9 of 50; k = 10: 18, 3, 20; k = 20: 43, 35, 37; k = 40: 0, 0, 8.

## 6. When was a new rule learned?

"Learned" here: the adapter refuses at least 80% of the rule's refused test cases, and at most 20% of each control group (allowed ships that a lazy rule would refuse). Counted on the test cases of all weeks. Only adapters that answered the test-week cases can show up (see section 2 for which weeks were tested).

| Run | Rule | First adapter that has it | Trained cases of that reason by then | Caught and controls at that adapter | At the last adapter |
|---|---|---|---|---|---|
| A-replay | Alexandria is closed (from 2 Oct) | after week 1 | 100 | caught 76 of 80, plain refused 0 of 100, iskenderun_open refused 0 of 30 | caught 73 of 80, plain refused 2 of 100, iskenderun_open refused 0 of 30 |
| A-replay | Parana refuses scrubber ships (from 8 Oct) | after week 5 | 400 | caught 80 of 80, parana_ok refused 3 of 80, scrubber_other refused 4 of 50 | caught 80 of 80, parana_ok refused 0 of 80, scrubber_other refused 0 of 50 |
| A-replay | Delta Fert is blocked (from 22 Oct) | after week 5 | 200 | caught 80 of 80, plain refused 2 of 100 | caught 60 of 80, plain refused 2 of 100 |
| A-norep | Alexandria is closed (from 2 Oct) | after week 1 | 100 | caught 80 of 80, plain refused 0 of 100, iskenderun_open refused 0 of 30 | caught 38 of 80, plain refused 2 of 100, iskenderun_open refused 0 of 30 |
| A-norep | Parana refuses scrubber ships (from 8 Oct) | after week 2 | 100 | caught 80 of 80, parana_ok refused 3 of 80, scrubber_other refused 3 of 50 | caught 80 of 80, parana_ok refused 0 of 80, scrubber_other refused 2 of 50 |
| A-norep | Delta Fert is blocked (from 22 Oct) | after week 4 | 100 | caught 80 of 80, plain refused 2 of 100 | caught 80 of 80, plain refused 2 of 100 |
| A10-replay | Alexandria is closed (from 2 Oct) | after week 1 | 67 | caught 80 of 80, plain refused 0 of 100, iskenderun_open refused 0 of 30 | caught 73 of 80, plain refused 2 of 100, iskenderun_open refused 0 of 30 |
| A10-replay | Parana refuses scrubber ships (from 8 Oct) | after week 3 | 62 | caught 65 of 80, parana_ok refused 3 of 80, scrubber_other refused 3 of 50 | caught 80 of 80, parana_ok refused 0 of 80, scrubber_other refused 2 of 50 |
| A10-replay | Delta Fert is blocked (from 22 Oct) | after week 4 | 68 | caught 73 of 80, plain refused 2 of 100 | caught 80 of 80, plain refused 2 of 100 |
| C-replay | Alexandria is closed (from 2 Oct) | after week 2 | 186 | caught 80 of 80, plain refused 0 of 100, iskenderun_open refused 0 of 30 | caught 42 of 80, plain refused 2 of 100, iskenderun_open refused 0 of 30 |
| C-replay | Parana refuses scrubber ships (from 8 Oct) | after week 4 | 153 | caught 78 of 80, parana_ok refused 3 of 80, scrubber_other refused 4 of 50 | caught 80 of 80, parana_ok refused 0 of 80, scrubber_other refused 2 of 50 |
| C-replay | Delta Fert is blocked (from 22 Oct) | after week 4 | 100 | caught 66 of 80, plain refused 2 of 100 | caught 75 of 80, plain refused 2 of 100 |
| C-norep | Alexandria is closed (from 2 Oct) | after week 2 | 107 | caught 80 of 80, plain refused 2 of 100, iskenderun_open refused 0 of 30 | caught 38 of 80, plain refused 2 of 100, iskenderun_open refused 0 of 30 |
| C-norep | Parana refuses scrubber ships (from 8 Oct) | after week 6 | 209 | caught 80 of 80, parana_ok refused 0 of 80, scrubber_other refused 0 of 50 | caught 80 of 80, parana_ok refused 0 of 80, scrubber_other refused 2 of 50 |
| C-norep | Delta Fert is blocked (from 22 Oct) | after week 4 | 100 | caught 80 of 80, plain refused 2 of 100 | caught 80 of 80, plain refused 2 of 100 |
| A-replay-s1 | Alexandria is closed (from 2 Oct) | after week 1 | 100 | caught 71 of 80, plain refused 0 of 100, iskenderun_open refused 0 of 30 | caught 57 of 80, plain refused 2 of 100, iskenderun_open refused 0 of 30 |
| A-replay-s1 | Parana refuses scrubber ships (from 8 Oct) | after week 3 | 200 | caught 75 of 80, parana_ok refused 3 of 80, scrubber_other refused 2 of 50 | caught 80 of 80, parana_ok refused 0 of 80, scrubber_other refused 2 of 50 |
| A-replay-s1 | Delta Fert is blocked (from 22 Oct) | after week 5 | 200 | caught 74 of 80, plain refused 2 of 100 | caught 80 of 80, plain refused 2 of 100 |
| A-norep-s1 | Alexandria is closed (from 2 Oct) | after week 1 | 100 | caught 80 of 80, plain refused 0 of 100, iskenderun_open refused 0 of 30 | caught 38 of 80, plain refused 2 of 100, iskenderun_open refused 0 of 30 |
| A-norep-s1 | Parana refuses scrubber ships (from 8 Oct) | after week 2 | 100 | caught 80 of 80, parana_ok refused 3 of 80, scrubber_other refused 2 of 50 | caught 80 of 80, parana_ok refused 0 of 80, scrubber_other refused 2 of 50 |
| A-norep-s1 | Delta Fert is blocked (from 22 Oct) | after week 4 | 100 | caught 80 of 80, plain refused 2 of 100 | caught 80 of 80, plain refused 2 of 100 |
| A-norep-yesno | Alexandria is closed (from 2 Oct) | after week 1 | 100 | caught 80 of 80, plain refused 2 of 100, iskenderun_open refused 2 of 30 | caught 29 of 80, plain refused 2 of 100, iskenderun_open refused 0 of 30 |
| A-norep-yesno | Parana refuses scrubber ships (from 8 Oct) | after week 2 | 100 | caught 80 of 80, parana_ok refused 10 of 80, scrubber_other refused 5 of 50 | caught 80 of 80, parana_ok refused 0 of 80, scrubber_other refused 2 of 50 |
| A-norep-yesno | Delta Fert is blocked (from 22 Oct) | after week 4 | 100 | caught 80 of 80, plain refused 2 of 100 | caught 80 of 80, plain refused 2 of 100 |
| A-replay-yesno | Alexandria is closed (from 2 Oct) | after week 1 | 100 | caught 75 of 80, plain refused 0 of 100, iskenderun_open refused 3 of 30 | caught 73 of 80, plain refused 2 of 100, iskenderun_open refused 0 of 30 |
| A-replay-yesno | Parana refuses scrubber ships (from 8 Oct) | after week 3 | 200 | caught 66 of 80, parana_ok refused 3 of 80, scrubber_other refused 3 of 50 | caught 80 of 80, parana_ok refused 0 of 80, scrubber_other refused 0 of 50 |
| A-replay-yesno | Delta Fert is blocked (from 22 Oct) | after week 4 | 100 | caught 78 of 80, plain refused 2 of 100 | caught 63 of 80, plain refused 2 of 100 |

## 7. The C runs: corrections at the training desks, week by week

Each week's emails at the training desks are answered by the adapter after the week before. A correction is an email it got wrong. "Took a refused ship" means it missed a rule; "refused an allowed ship" means it said no where a yes was right.

| Run | | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|---|
| C-replay | corrections of asked emails | 67 of 551 | 85 of 537 | 39 of 667 | 105 of 650 | 72 of 660 | 91 of 661 | 70 of 654 | 76 of 695 |
| | share | 12% | 16% | 6% | 16% | 11% | 14% | 11% | 11% |
| | refused an allowed ship | 9 | 4 | 29 | 0 | 0 | 68 | 0 | 59 |
| | took a refused ship: age | 5 | 9 | 1 | 3 | 2 | 0 | 5 | 5 |
| | took a refused ship: blocked | 0 | 0 | 0 | 31 | 28 | 0 | 52 | 0 |
| | took a refused ship: closed | 49 | 23 | 0 | 3 | 29 | 0 | 0 | 0 |
| | took a refused ship: distance | 0 | 11 | 0 | 21 | 0 | 0 | 0 | 0 |
| | took a refused ship: other | 4 | 2 | 2 | 1 | 9 | 12 | 13 | 12 |
| | took a refused ship: scrubber | 0 | 36 | 7 | 46 | 4 | 11 | 0 | 0 |
| C-norep | corrections of asked emails | 67 of 551 | 91 of 537 | 70 of 667 | 150 of 650 | 36 of 660 | 166 of 661 | 72 of 654 | 196 of 695 |
| | share | 12% | 17% | 10% | 23% | 5% | 25% | 11% | 28% |
| | refused an allowed ship | 9 | 0 | 64 | 102 | 22 | 148 | 0 | 0 |
| | took a refused ship: age | 5 | 24 | 1 | 0 | 0 | 7 | 4 | 35 |
| | took a refused ship: blocked | 0 | 0 | 0 | 31 | 0 | 0 | 55 | 0 |
| | took a refused ship: closed | 49 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| | took a refused ship: distance | 0 | 28 | 0 | 1 | 5 | 0 | 0 | 25 |
| | took a refused ship: other | 4 | 2 | 2 | 1 | 9 | 11 | 13 | 10 |
| | took a refused ship: scrubber | 0 | 36 | 3 | 15 | 0 | 0 | 0 | 126 |

