# Stream-watch: what the runs show

Written on 29 Nov 2026, evening, by Claude (Fable 5.2) for Ammar, who started this experiment and was away
while it ran, on a second Mac. Last changed on 30 Nov, after 3 in the morning, when the last run had ended.
Everything ran on his Mac, on a local branch (`adam/stream-watch`); nothing is committed or pushed. The plan,
with the guesses written before the runs: `docs/plans/stream-watch.md`. All numbers:
`results/stream-watch/REPORT.md` (made by `scripts/sw_report.py` from `runs/stream-watch/`) and
`results/stream-watch/COUNTS.md` (made by `scripts/sw_counts.py`).

**Seven lines for Ammar, Paul and Anton**

1. **With enough decisions, the weights learned every new rule from decisions alone, week by week.** No note and
   no rule sentence. 40 desks, weekly training on all decisions, no replay: 81 of the look world's 91 delta
   emails right, 5 of 231 safe emails broken, 15 corrections in 268 asked emails. Each of the 15 is a first week
   of a change (10), the held-out 18-year-old ship (4) or a miss the base already made (1). The notes run of the
   main night had 88, 1 and 4. With yes/no answers only (no reason word) the same run had 75, 6 and 22, and
   Parana's rule was again right 28 of 28 times (section 2j). A second seed of the weekly part gave the same
   answer for all 331 emails (section 2k).
2. **A new rule needed about 100 refused cases, which was one week.** In all three 40-desk runs without replay
   (two seeds, and one with yes/no answers), the closed port, Parana's scrubber rule and the blocked customer
   were each caught 80 of 80 times after the first week that showed them.
3. **Replay protected the past and cost something on the present.** Old emails' test after week 8: 93.3% to
   97.5% in the four runs with replay and 10 or 40 desks, 82.0% to 89.0% in the three without. Corrections on
   the running emails, with the reason word: 26 and 21 with replay (two seeds), 15 and 15 without. With yes/no
   answers: 23 with replay, 22 without. The size moves with the seed: the June closure of Iskenderun was kept
   100 of 100 in three of the four runs with replay and 65 of 100 in one.
   **The cost has a shape: with replay the model tied a new rule to the month it had seen.** After two weeks of
   Parana cases, all with October dates, the four runs with replay refused 37 or 38 of the 38 test cases with
   an October date, but only 6, 28, 28 and 37 of the 42 with a November date. After the first week with
   November dates all four refused 42 of 42. The runs without replay refused all 80 from the first week on
   (section 2m).
4. **One desk is too little.** The weights learn parts of the new rules (closed port 15 of 20) but damage old
   ones. 54 to 58 corrections, against 66 with no training at all.
5. **Training only on the mistakes swings.** A rule that is learned gives no more cases, and falls away again
   some weeks later. 37 corrections with replay, 46 without. Training on all decisions of the week is what made
   it stable.
6. **Two side findings.** Every weekly training starts a new optimizer whose first steps are up to 6.5 times
   larger than the learning rate says (section 2g). And more cases teach a rule, but which rule depends on the
   cases: with Parana cases only, the model learned "no scrubber ships since October", for every customer
   (section 2h).
7. **The weights learned the values they saw, not the limit.** The fleet has no ship older than 17, so the age
   rule was only ever seen at 16 and 17. With ships of every age from 3 to 30 in the old emails, the model was
   right at every age it had seen: it refused Anatolia's ships from 16 to 30 (20 of 20 each) and none up to 15.
   At ages that no training case showed it was wrong: it allowed ships of 31, 32, 35, 40 and 50 years (0 of 20
   refused each) and refused a 2-year-old ship (20 of 20). So the watching night's line holds, also with much
   wider data (section 2l).

Each setting ran once; only A-norep and A-replay ran twice (section 2k). Every queued run is done. All data is
synthetic (the Argo simulator).

## About this file

- **Words.** A *case* is one question, "Is this ship allowed for this request?", with its right answer. A *desk*
  is one simulated world: the same company, ships and rules, other emails. *Replay* means old cases are mixed
  into a training. The *base* is the model after the old emails (the watching night's run W, trained again here).
  A *delta email* is one where the calculator's first ship is wrong; a *safe email* is one where it is right. A
  *correction* is an asked email that Argo answered wrong, so the operator had to name the right answer.
- **The look world's numbers are counted as in the main night** (`argo.eval.fresh_eval`): 322 counted emails, 91
  delta, 231 safe, 268 asked. My email tables and right answers match the main night's run log for all 331
  emails (`runs/fresh-r1-ext1-1/log.jsonl`).
- **Every number has its n.** An n below 20 is "too few to trust". Numbers marked *(computed)* are not in
  `REPORT.md`. They are in `COUNTS.md`: `scripts/sw_counts.py` counts them from the answer files in
  `runs/stream-watch/<run>/eval/`. The first draft counted them with Python typed into the shell. The script
  gave the same numbers, with one exception: of A-norep-yesno's 22 corrections, two were said to be misses of
  the base and are not (2j). In 2d the words "October cases" were wrong for the closed port's 80 test cases, of
  which 14 have a November date. Both are corrected.
- **Runs on the test weeks** (the project rule: every one is named): frozen, D1-replay, D1-norep, D1-replay-bc,
  D1-norep-bc, A-replay, A-norep, C-replay, C-norep, frozen-yesno, A-norep-yesno, A-norep-s1, A10-replay,
  A-replay-s1, A-replay-yesno. That is 15 runs: 2 that did not train in the 8 weeks and 13 that did. They all
  answered the look world's 331 test emails. Only the four D1 runs also trained on the look world's own
  decisions, week by week, after each week was answered. The check world and the sealed exam world were never
  touched.

## 1. The setup in short

Model, training recipe and prompt are the watching night's: Qwen2.5-3B-Instruct 4-bit, LoRA rank 8 on the last
8 layers, learning rate 2e-5, batch 1, one pass; a prompt shows one request line and one ship line, with no ship
name, no rule and no note. The answer is "yes", or "no" and one reason word.

The base saw the old emails (5,886 cases). Then come the 8 test weeks. In every world Alexandria closes on 2 Oct,
Parana refuses scrubber ships from 8 Oct, Delta Fert is blocked from 22 Oct, and Alexandria opens again on 5 Nov.
After each week the model trains one pass, starting from last week's adapter. The emails of week N are always
answered by the adapter after week N−1.

| Run | Desks | What a week's training cases are | Replay |
|---|---|---|---|
| frozen | – | no training in the 8 weeks | – |
| A-replay, A-norep | 40 | all decisions of the week: at most 100 refused cases per reason, and as many allowed cases | 1 old case per new case, or none |
| D1-replay, D1-norep | 1 (the look world) | all decisions of the week at that one desk | the same |
| C-replay, C-norep | 20 | the emails last week's adapter got wrong come first; the rest fills to half yes, half no | the same |
| the `-bc` runs | 1 | as D1, with the Adam optimizer's bias correction on (section 2g) | the same |

## 2. Findings

### (a) With 40 desks the weights learned every new rule, and by week 7 made no mistake

**Evidence** (look world, `REPORT.md` section 1).

| Run | Delta right (of 91) | Safe broken (of 231) | Corrections (of 268) |
|---|---|---|---|
| frozen | 26 | 1 | 66 |
| A-replay | 70 | 5 | 26 |
| A-norep | 81 | 5 | 15 |
| main night, notes (R2) | 88 | 1 | 4 |
| main night, weights with replay (R3) | 65 | 6 | 32 |

Corrections per week (asked emails: 30, 30, 33, 47, 28, 30, 33, 37):

| Run | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| frozen | 3 | 7 | 8 | 18 | 8 | 2 | 10 | 10 |
| A-replay | 3 | 0 | 8 | 7 | 4 | 4 | 0 | 0 |
| A-norep | 3 | 0 | 1 | 7 | 0 | 4 | 0 | 0 |
| main night, notes (R2) | 1 | 0 | 1 | 1 | 0 | 1 | 0 | 0 |

- **A-norep's 15 corrections, one by one** *(computed)*: week 1, the closed port's first week (2) and a safe
  email the base already breaks (1). Week 3, an Anatolia email whose first ship is Wilhelmsburg (1). Week 4,
  three more Wilhelmsburg emails and the blocked customer's first week (4). Week 6, the first week after
  Alexandria reopened (4). So no rule was missed again after the first week that showed it.
- **A-replay's 26** are the same 15, one more Wilhelmsburg email, and 10 late ones: Parana one week late (5 in
  week 3), the blocked customer one week late (2 in week 5), and the closed port again (1 in week 3, 2 in week 5).
- **Parana:** A-norep got 28 of 28, A-replay 23 of 28. The main night's weights got 9 of 28 (they learned
  "Parana means no"), the notes 27 of 28.
- **The main night's rows are another system** (cards, two questions, the operator's rule sentence, one desk).
  They only place the numbers. The notes still win: a note acts on the next email, a weekly training on next
  week's emails. That is the whole difference between 15 and 4 corrections here.

### (b) How many cases, how many weeks

**Evidence** (10 test worlds, 80 refused test cases per new rule; `REPORT.md` sections 2 and 6). Refused test
cases caught by the adapter after each week, of 80:

| Rule (first week with training cases) | Run | W0 | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|---|---|
| Alexandria closed (week 1) | A-norep | 25 | 80 | 80 | 80 | 80 | 80 | 38 | 38 | 38 |
| | A-replay | 25 | 76 | 58 | 77 | 73 | 80 | 72 | 71 | 73 |
| Parana, scrubber (week 2) | A-norep | 1 | 5 | 80 | 80 | 80 | 80 | 80 | 80 | 80 |
| | A-replay | 1 | 4 | 28 | 44 | 43 | 80 | 80 | 80 | 80 |
| Delta Fert blocked (week 4) | A-norep | 9 | 27 | 27 | 27 | 80 | 80 | 80 | 80 | 80 |
| | A-replay | 9 | 16 | 13 | 9 | 48 | 80 | 80 | 59 | 60 |

- **Without replay: one week and 100 refused cases per rule** (plus as many allowed cases). Each rule went from
  not known to 80 of 80 in the first week that showed it. The second seed and the yes/no run did the same (m).
- **With replay: one to four weeks** (100 to 400 refused cases) in this first run. The other three runs with
  replay were faster, and (m) shows what was missing: the adapter had the rule for October dates, and not yet
  for November dates.
- **The rule, not a tilt.** Allowed ships that a lazy rule would refuse stayed allowed, in both runs and at every
  week: an allowed Parana ship was refused 0 to 3 times of 80, a scrubber ship of another customer 0 to 6 times
  of 50, a plain allowed ship 0 to 2 times of 100.
- **It also named the reason.** At the last adapter the reason word was right for 80 of 80 caught scrubber cases
  in both runs, and for 80 of 80 (A-norep) and 60 of 60 (A-replay) caught blocked cases *(computed)*.
- **Fewer than 100?** In F-big (h), 50 refused and 50 allowed Parana cases gave 47 of 50. With 10 and 20 refused
  cases the model only swung.

### (c) How many rules at the same time

After week 5 five kinds of "no" are alive at once: distance, age, the closed port, Parana's scrubber rule and the
blocked customer. A-norep's adapter after week 5 caught 80, 80 and 80 of 80 for the three new ones, 60 of 60 for
age and 58 of 60 for distance. A-replay's caught 80, 80, 80, 60 and 60. After week 6 both let the closed port go
(Alexandria after it reopened: refused 0 of 60) and kept the other four. In weeks 7 and 8 both runs answered all
70 asked emails of the look world right (27 delta emails among them).

This world has no more rules than these, so the limit was not reached.

### (d) What is forgotten, with and without replay

**Evidence** (the old emails' test of the watching night, 600 cases from April to September; `REPORT.md` section 3).

| Run | After week | Balanced | Distance caught (of 100) | Age caught (of 100) | June closure caught (of 100) |
|---|---|---|---|---|---|
| base | 0 | 98.0% | 100 | 100 | 100 |
| A-replay | 4 | 97.2% | 100 | 100 | 100 |
| A-replay | 8 | 97.3% | 100 | 100 | 100 |
| A-norep | 4 | 78.5% | 82 | 100 | 46 |
| A-norep | 8 | 88.8% | 100 | 100 | 65 |
| D1-replay | 8 | 95.0% | 100 | 94 | 100 |
| D1-norep | 8 | 71.2% | 60 | 78 | 45 |

- **Without replay the model forgot what the weeks no longer showed.** The June closure of Iskenderun is in no
  test week, and it fell from 100 to 46 (week 4) and 65 (week 8) of 100. Age and distance are in every week's
  decisions, and they stayed (age 100 of 100; distance dipped to 82 after week 4 and was back at 100).
- **Without replay the model keeps the present, not the dates.** After Alexandria reopened, A-norep refused only
  38 of the 80 test cases from the time the port was closed (31 of the 66 with an October date), and named
  "closed" for none of them *(computed)*. It also refused all 25 Delta Fert cases dated before the block. That
  costs nothing on new emails.
- **With replay the model keeps a timeline.** A-replay's last adapter still refused 73 of these 80 cases (all 66
  with an October date), and allowed 24 of the 25 Delta Fert cases dated before the block.
- **The cost of the timeline: a new rule is first learned for the dates seen.** A-replay's adapter after week 3
  refused all 38 of Parana's scrubber ships with an October date, but only 6 of the 42 with a November date
  *(computed)*. The replayed old emails say that Parana took scrubber ships, so the model must place a date
  limit, and it is unsure about dates it has not seen. Without replay there is no such conflict.
- **At one desk, no replay forgot much more** (71.2%). A large part of that is the optimizer (g).
- **Read this section with the other runs (k, m).** The table above is the first seed. In the second seed of
  A-replay the June closure fell to 65 of 100, as without replay. The timeline reading held: the test on the
  cases per rule has now run for all four runs with replay, and all four show the gap between October and
  November dates (m).

### (e) One desk: too few cases

D1 trains on the look world's own decisions: 24 to 110 new cases a week (464 in all; 98 closed, 91 blocked, 41
scrubber, 17 age).

| Run | Delta right (of 91) | Safe broken (of 231) | Corrections (of 268) | Old emails' test after week 8 |
|---|---|---|---|---|
| frozen | 26 | 1 | 66 | 98.0% |
| D1-replay | 53 | 20 | 58 | 95.0% |
| D1-norep | 47 | 10 | 54 | 71.2% |

The weights did pick up parts of the new rules from one desk's decisions (closed port 15 and 11 of 20; Parana 9
and 14 of 28; blocked customer 6 and 10 of 14, too few to trust). But they broke safe emails and old rules (age
15 and 7 of 20, against 18 for the frozen base). The corrections fell only from 66 to 58 and 54. This is the
case the team named: one desk sees too few cases of a new rule.

### (f) "Only when Argo was wrong": the corrections-first runs swing

In the C runs the training cases of a week are the emails last week's adapter got wrong at 20 desks, filled up to
half yes and half no. Share of asked emails that needed a correction at the training desks (551 to 695 asked
emails a week; `REPORT.md` section 7):

| Run | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| C-replay | 12% | 16% | 6% | 16% | 11% | 14% | 11% | 11% |
| C-norep | 12% | 17% | 10% | 23% | 5% | 25% | 11% | 28% |

- **A learned rule falls away again.** With replay: Parana's rule was missed 36 times in week 2, 7 in week 3 and
  46 in week 4; the closed port 0 times in week 3 and 29 in week 5; the blocked customer 0 times in week 6 and
  52 in week 7. Without replay, week 8 had 126 missed scrubber ships and 25 missed distance cases, after a week
  with none of either, and 35 missed age cases, after 4 the week before.
- **The test worlds show the same swing** (`REPORT.md` section 2; adapters after weeks 4, 6 and 8, of 80 blocked
  test cases): C-norep caught 80, then 12, then 80. C-replay caught 66, then 33, then 75. In the A runs the
  blocked customer stayed at 80 of 80 without replay, and at 80, 80, 59 and 60 with replay.
- **Why (a reading, not tested alone):** a rule the model has learned makes no more mistakes, so it gives no
  more training cases. The next training is made of other mistakes, often "refused an allowed ship", and pushes
  the model back. In the A runs every live rule is in every week's training.
- **Look world:** C-replay 61 delta right, 7 safe broken, 37 corrections. C-norep 53, 8, 46. Both are better
  than no training (66 corrections) and worse than the A runs (26 and 15).
- The main night's weekly training (R3, R5) was of this kind too: it trained only when a correction changed a
  card.

### (g) The optimizer's first steps are several times too large in every weekly training

Thought of after the first D1 result; the runs below are extra, not planned.

- **The fact** (from the code of `mlx.optimizers.Adam` and `mlx_lm/lora.py`, mlx 0.32.4 and mlx-lm 0.32.2): MLX's
  Adam has no bias correction by default, and mlx-lm uses the default. `--resume-adapter-file` loads only the
  weights, so every weekly training starts a new optimizer. For a steady gradient the step is then about 3.2
  times the learning rate at step 1, 6.5 times at step 10, 3.2 times at step 100, 1.6 times at step 500 and 1.0
  only after a few thousand steps *(computed from the update rule)*.
- **What it means.** The base (5,886 steps in one go) hardly feels it. A weekly training of 50 to 600 steps is
  made of such steps only. The watching night found the learning rate 1e-4 (5 times 2e-5) unstable (run W-fast).
- **The test** (one desk, the Adam optimizer's bias correction switched on, nothing else changed):

| Run | Corrections (of 268) | Old emails' test after week 8 |
|---|---|---|
| D1-replay | 58 | 95.0% |
| D1-replay-bc | 57 | 97.8% |
| D1-norep | 54 | 71.2% |
| D1-norep-bc | 56 | 93.0% |

  With bias correction the run without replay forgot much less (93.0% against 71.2%; distance 100 against 60 of
  100, age 100 against 78). The corrections on the look world did not change (the steps are smaller, so the new
  rules also come more slowly: closed port 5 and 6 of 20, against 15 and 11).
- **A reading, not shown:** this also fits run F's swings at 20 and 40 new cases (40 and 80 steps), in the
  watching night and here, and the main night's weekly trainings of 54 to 600 cases.

### (h) F-big: more cases teach a rule, but which rule depends on the cases

The watching night's run F again, from this base, with k up to 800 new Parana cases (half refused scrubber ships,
half allowed ships) and k replay cases (`REPORT.md` section 5). Of 50 each:

| k | Parana scrubber ships refused (right) | Allowed Parana ships refused (wrong) | Other customers' scrubber ships refused (wrong) |
|---|---|---|---|
| 0 | 2 | 0 | 1 |
| 20 | 34 | 27 | 39 |
| 40 | 2 | 0 | 11 |
| 100 | 47 | 0 | 29 |
| 200 | 50 | 0 | 43 |
| 400 | 50 | 0 | 35 |
| 800 | 50 | 0 | 41 |

- **At k = 20 and 40 it swings**, as in the watching night (there: 43, 35, 37 at k = 20 and 0, 0, 8 at k = 40).
- **From k = 100 on, the scrubber is the reason:** Parana's scrubber ships are refused and its other ships are
  not. So 50 refused and 50 allowed cases were enough for that.
- **But the model learned a wider rule:** it also refused 29 to 43 of 50 scrubber ships of other customers. On
  the old emails (April to September) it did not: at k = 800 it refused 1 of 84 allowed scrubber ships there
  *(computed)*. So what it learned is "no scrubber ships since October". F's new cases are Parana cases only,
  so they cannot tell that rule from Parana's rule.
- **In the A runs they can:** every week has allowed scrubber ships of other customers (52 to 107 cases a week).
  There the model refused 0 to 6 of 50 of them.

### (i) All age misses are one ship

Every wrong age email of the frozen base (2), A-norep (4) and A-replay (5) is an Anatolia email whose first ship
is Wilhelmsburg *(computed)*. Wilhelmsburg is 18 years old and is one of the watching night's two held-out ships,
so it is in no training. All training refusals for age are ships of 16 and 17. This is the watching night's
finding again: the model learned the ages it saw. The side test on ship ages (l) is about this.

### (j) Yes or no only: it also works without the reason word

Added after the main runs (plan, section 8). In the runs above a refused ship's training answer is "no" and one
reason word from the answer key ("no, scrubber"). That word names the fact that matters. Here the base and the
40-desk run without replay were trained again with "yes" or "no" only, and later the 40-desk run with replay
too. The prompt ends with "Answer yes or no." This is the strictest wording: the operator says "right", or
names the other ship, and nothing else.

| Run | Delta right (of 91) | Safe broken (of 231) | Corrections (of 268) | Parana | Closed port | Blocked customer | Age | Old emails' test after week 8 |
|---|---|---|---|---|---|---|---|---|
| frozen-yesno (the yes/no base, no training in the 8 weeks) | 19 | 5 | 77 | 0 of 28 | 0 of 20 | 0 of 14* | 11 of 20 | 94.5% (week 0) |
| A-norep-yesno | 75 | 6 | 22 | 28 of 28 | 18 of 20 | 10 of 14* | 11 of 20 | 82.0% |
| A-replay-yesno | 75 | 7 | 23 | 28 of 28 | 18 of 20 | 9 of 14* | 11 of 20 | 97.5% |
| A-norep (with the reason word) | 81 | 5 | 15 | 28 of 28 | 18 of 20 | 10 of 14* | 16 of 20 | 88.8% |

\* fewer than 20 emails: too few to trust.

- **The new rules came just as fast.** Parana 28 of 28, the closed port 18 of 20, the blocked customer 10 of 14:
  the same counts as with the reason word. Corrections per week: 7, 1, 2, 8, 0, 4, 0, 0.
- **The 22 corrections, one by one** *(computed)*: the first week of a change (10: closed port 2, blocked
  customer 4, reopening 4), an age email where Argo took Wilhelmsburg (9), a safe email that the yes/no base
  also breaks (1), and two others (a safe email in week 2 and a distance email in week 4; the base has both
  right). The first draft counted these two as misses of the base. That was wrong. It also counted 7
  Wilhelmsburg emails: in 7 the ship is the calculator's first ship, in 2 more Argo refused a 17-year-old ship
  and then took Wilhelmsburg.
- **The yes/no base is the weaker start.** On the old emails' test it has 94.5% (the base with the reason word:
  98.0%), and it refuses 22 of 150 hard yes cases (12). That fits the watching night's run without the reason
  word. It takes Wilhelmsburg in 9 age emails with no weekly training at all (the base with the reason word:
  2). 5 of the 7 corrections between 15 and 22 are these Wilhelmsburg emails. None is an email of a new rule
  after its first week.
- **Without the reason word more of the old emails was forgotten:** 82.0% on the old emails' test after week 8
  (distance 70 of 100, the June closure 53 of 100), against 88.8% with the reason word. One run each.
- **With replay, yes/no kept the old emails and cost one correction** (A-replay-yesno; no guess was written for
  it). Old emails' test after week 8: 97.5% (distance 99 of 100, the June closure 100 of 100). Corrections: 23
  against 22. 20 wrong emails are the same in both runs, 3 are wrong only with replay, 2 only without
  *(computed)*. The one late email with replay is a blocked customer's email of 4 November. One run each, and
  two seeds of one setting differed by 5 corrections (k), so 23 against 22 is no difference.

### (k) A second seed, and 10 desks instead of 40

Added after the main runs (plan, section 8).

**A second seed gave the same answers.** A-norep-s1 is A-norep again with another seed for the weekly part:
another draw of the cases and another training order. The base adapter is the same. Only about half of a week's
training cases are the same in the two runs (243 of 462 in week 1, 372 of 736 in week 8) *(computed)*.

| Run | Delta right (of 91) | Safe broken (of 231) | Corrections (of 268) | Old emails' test after week 8 |
|---|---|---|---|---|
| A-norep | 81 | 5 | 15 | 88.8% |
| A-norep-s1 | 81 | 5 | 15 | 89.0% |

- The two runs chose the same ship for all 331 emails, so the 15 corrections are the same 15 emails. P(yes)
  differed by 0.005 on average over the 518 ship questions, and by more than 0.1 for 7 of them *(computed)*.
- So on the look world this result does not hang on the draw of the cases. It says nothing about another base:
  the base adapter was trained once.

**10 desks with replay did as well as 40 desks with replay.**

| Run | Delta right (of 91) | Safe broken (of 231) | Corrections (of 268) | Parana | Old emails' test after week 8 |
|---|---|---|---|---|---|
| A10-replay (10 desks) | 73 | 6 | 24 | 24 of 28 | 96.8% |
| A-replay (40 desks) | 70 | 5 | 26 | 23 of 28 | 97.3% |

- 23 wrong emails are the same in both runs; 3 are wrong only with 40 desks, 1 only with 10 *(computed)*.
- Both runs missed Parana's rule in week 3 (1 of 5 and 0 of 5 emails right; too few to trust) and had it in
  week 4 (7 of 7, too few to trust). By then the 10-desk run had trained on 62 refused scrubber cases, the
  40-desk run on 200. The blocked customer: both missed it in week 5 (0 of 2) and had it from week 6 on (8 of
  8), after 168 and 200 refused cases.
- **A reading that did not hold.** The first version of this section said: "with replay the weeks counted, not
  the number of cases". The second seed of A-replay (below) had Parana's rule right in week 3 (5 of 5). So the
  week-3 miss is not a fixed cost of replay. What is left: 10 desks with replay (24 corrections) lie between
  the two seeds of 40 desks with replay (26 and 21).
- The closed port was right in week 2 in both runs (7 of 7), after 67 refused cases at 10 desks and 100 at 40.
- 10 desks without replay did not run. The 10-desk run's test on the cases per rule is in (m).

**A second seed of the run with replay gave other numbers.** A-replay-s1 is A-replay again with another seed
for the weekly part (the draw of the new cases, the draw of the replay cases, the training order).

| Run | Delta right (of 91) | Safe broken (of 231) | Corrections (of 268) | Parana | Old emails' test after week 8 | June closure caught (of 100) |
|---|---|---|---|---|---|---|
| A-replay | 70 | 5 | 26 | 23 of 28 | 97.3% | 100 |
| A-replay-s1 | 77 | 7 | 21 | 28 of 28 | 93.3% | 65 |
| A-norep | 81 | 5 | 15 | 28 of 28 | 88.8% | 65 |
| A-norep-s1 | 81 | 5 | 15 | 28 of 28 | 89.0% | 65 |

- The two replay seeds chose the same ship for 320 of the 331 emails. 19 wrong emails are the same, 7 are wrong
  only in the first seed, 2 only in the second *(computed)*.
- **What differs.** The first seed missed Parana's rule in week 3 (0 of 5); the second had it (5 of 5). The
  second seed broke 2 safe emails in week 8; the first broke none there.
- **What is the same in both seeds, and in the 10-desk run:** the blocked customer one week late (0 of 2 in
  week 5, too few to trust) and the closed port missed again in week 5 (1 or 2 of 3 emails). The two runs
  without replay had neither. These emails are the first with a November date; (m) is about them.
- **The old emails.** The second seed lost the June closure (65 of 100) although 895 "closed" cases were
  replayed in its 8 weeks. The 35 lost cases are the same 35 in A-norep, A-norep-s1, A-replay-s1 and C-norep
  *(computed)*. They are not spread evenly: 31 of the 69 cases without a scrubber are lost and 4 of the 31 with
  one; 32 of the 62 with a ship of 11 years or younger and 3 of the 38 with an older one (`COUNTS.md`, part 4).
  Why these was not looked for. The second seed still had all 100 after week 4, so it lost them in the weeks 5
  to 8.
- **So:** with replay the result moves with the seed, by about 5 corrections and 4 points on the old emails'
  test. Without replay the two seeds gave the same answers. In these five runs with the reason word and 10 or
  40 desks, no replay was better on the running emails (15 against 21 to 26 corrections) and worse on the old
  emails (89% against 93% to 97%). What the extra corrections with replay are is in (m).

### (l) Ship ages: the model learned the ages it saw, not the limit

A side test on the old emails only, not on the 8 weeks (`scripts/sw_ages.py`). No guess was written before the
first probe. The guess for the second probe was wrong (section 3). The first draft of this section had only the
first probe and said: "only the values it saw" came from the data. The second probe takes that back.

- **The question.** In the watching night the model refused no 20-year-old ship for Anatolia (rule: 15 years or
  younger). Its training showed age refusals only at 16 (401 cases) and 17 (580 cases): no ship of the fleet is
  older. Is that a limit of the weights, or of the data?
- **The change.** The same 5,886 training cases, with other ages, as if the company had ships from 3 to 30
  years. Anatolia's age refusals get an age from 16 to 30 (53 to 83 cases per age). Anatolia's other cases get 3
  to 15. Every other customer gets 3 to 30. The answers stay what the office's rule says. Then the base recipe
  again (run `base-ages`).
- **The probe** (the watching night's: 20 real test cases per age, the ship 2,500 nm away, 12 August). Refused
  of 20, for Anatolia (`results/stream-watch/ages_probe.json`):

| Adapter | 10 | 12 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 22 | 25 | 28 | 30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base (refusals at 16 and 17) | 0 | 0 | 0 | 0 | 20 | 20 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| base-ages (ages 3 to 30, refusals at 16 to 30) | 0 | 0 | 0 | 0 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 |

- **The second probe: ages that no training case shows** (the same 20 cases per age;
  `results/stream-watch/ages_probe_far.json`). The office's rule allows the ages 1 and 2 and refuses 31 to 50.
  Refused of 20, for Anatolia:

| Adapter | 1 | 2 | 31 | 32 | 35 | 40 | 50 |
|---|---|---|---|---|---|---|---|
| base (refusals at 16 and 17) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| base-ages (ages 3 to 30, refusals at 16 to 30) | 0 | 20 | 0 | 0 | 0 | 0 | 0 |

- **Other customers:** refused 0 of 260 and 0 of 140 by both adapters, at every age. The age did not become a
  reason for them.
- **Nothing else got worse.** `base-ages` on the watching night's main test: 98.5% balanced (base: 98.0%), age,
  distance and closed each 100 of 100 caught, 9 of 150 hard yes refused (base: 12). On the two held-out ships,
  one of them 18 years old: 221 of 221 age cases caught (base: 175 of 221)
  (`runs/stream-watch/base-ages/eval/final/`).
- **What it shows:** the model with ships of every age from 3 to 30 in its data was right at every age it had
  seen (13 of 13 probed ages). At the ages it had not seen it was right once (age 1) and wrong six times: it
  allowed every ship of 31 to 50 years, and it refused every 2-year-old ship. So it did not learn "older than
  15". It learned which of the ages it saw mean no. More ages in the data made that list longer. They did not
  make a limit. This is the watching night's finding again, with 15 refused ages in place of 2.
- **A reading of the age 2 (not tested):** the model's tokenizer (the part that cuts a text into the pieces the
  model reads) splits an age into its digits: "Age 20 years" is "2" and "0" (looked up in the tokenizer file;
  no model was loaded). For Anatolia every training age that
  starts with "2" was refused (20 to 29: 651 cases), and the age 2 alone was never shown. The ages 31 to 50
  start with "3", "4" or "5". Alone, these digits were always allowed (22, 29 and 28 cases), and of the ages
  that start with "3" only 30 was shown (71 cases, refused). So the model may go by the digits it has seen
  with a yes or a no, and not by how large the number is (`COUNTS.md`, part 6).
- **What it does not show:** what another way to write the age would do (words, or one token per number), or a
  larger model, or more training. One run, one seed. The ages are made up; no simulated world has such ships.

### (m) The long test for the extra runs: with replay a new rule is tied to the month it was seen in

Added on 30 Nov, after the last queue (plan, section 8). The test on the cases per rule (b) has now run for
every weekly adapter of the two second seeds, the 10-desk run and the two yes/no runs. So it covers four runs
with replay and three without, all with 10 or 40 desks (`REPORT.md`, section 2).

**Evidence.** Parana's scrubber rule: refused test cases caught by the adapter after each week, of 80. The first
week with training cases is week 2.

| Run | W0 | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|---|
| A-norep | 1 | 5 | 80 | 80 | 80 | 80 | 80 | 80 | 80 |
| A-norep-s1 | 1 | 5 | 80 | 80 | 80 | 80 | 80 | 80 | 80 |
| A-norep-yesno | 3 | 12 | 80 | 80 | 80 | 80 | 80 | 80 | 80 |
| A-replay | 1 | 4 | 28 | 44 | 43 | 80 | 80 | 80 | 80 |
| A-replay-s1 | 1 | 2 | 60 | 75 | 66 | 80 | 80 | 80 | 80 |
| A10-replay | 1 | 6 | 23 | 65 | 40 | 80 | 80 | 80 | 80 |
| A-replay-yesno | 3 | 9 | 52 | 66 | 80 | 80 | 80 | 80 | 80 |

The same cases, split by the month of the case's date *(computed; `COUNTS.md`, part 3)*. 38 of the 80 have a
date in October, 42 in November. The training cases of weeks 2, 3 and 4 all have October dates (8 to 28 Oct).
Week 5 (29 Oct to 4 Nov) is the first week with November dates. A prompt shows the date as "Received 2 November
2026".

| Run | Dates of the test cases | after W2 | after W3 | after W4 | after W5 |
|---|---|---|---|---|---|
| A-replay | October (38) | 13 | 38 | 38 | 38 |
| | November (42) | 15 | 6 | 5 | 42 |
| A-replay-s1 | October (38) | 38 | 38 | 38 | 38 |
| | November (42) | 22 | 37 | 28 | 42 |
| A10-replay | October (38) | 17 | 37 | 34 | 38 |
| | November (42) | 6 | 28 | 6 | 42 |
| A-replay-yesno | October (38) | 38 | 38 | 38 | 38 |
| | November (42) | 14 | 28 | 42 | 42 |
| each of the three runs without replay | October (38) | 38 | 38 | 38 | 38 |
| | November (42) | 42 | 42 | 42 | 42 |

- **Without replay the seed and the answer format changed nothing.** A-norep-s1 has the same three curves as
  A-norep, number for number. A-norep-yesno has 80 of 80 from the first week of each rule on, as A-norep.
- **With replay every run was slower on this rule than every run without, and the missing part was November.**
  After two weeks of Parana cases (after W3) the four runs with replay refused 37 or 38 of the 38 October cases, and 6,
  37, 28 and 28 of the 42 November cases. After the first week that showed November dates all four refused 42
  of 42. How much of an unseen month a run guesses right moves with the seed: 6 and 37 of 42 in the two seeds.
- **The other two rules show the same gap** *(computed)*. The blocked customer, after its first week (W4, cases
  of 22 to 28 Oct): all four runs with replay refused all 26 October cases, and 22, 26, 47 and 52 of the 54
  November cases. After W5: 54, 50, 54 and 54. The closed port: the adapters with replay after weeks 1 to 4
  refused 5 to 14 of the 14 cases dated 2 and 3 November, and all four refused 14 of 14 after W5. Without
  replay: all of them from the first week on.
- **The look world's emails show it too** *(computed; `COUNTS.md`, part 1)*. Week 5 is the first week with
  November emails, and the adapter after week 4 answers it. It has 8 asked emails of a new rule. The 3 dated 29
  and 30 October (Parana) were right in every run with 10 or 40 desks. Of the 5 dated 2 to 4 November (the
  closed port and the blocked customer), the runs with replay got 4, 4, 3 and 1 wrong, and the runs without
  replay none. 5 emails are too few to trust alone; the test cases above are the evidence.
- **So the extra corrections with replay are of three kinds** *(computed)*. (1) The first November emails: 4,
  4, 3 and 1. (2) Parana's rule one week late in two of the four runs: 5 and 4 emails in week 3 (A-replay and
  A10-replay, whose adapters after W2 refused only 13 and 17 of the 38 October cases; the other two refused 38
  of 38). (3) In the second seed, two Alexandria emails refused in week 8, after the port had opened again.
  One more is a closed-port email in week 3 of the first seed. That is all of them: 10, 6, 7 and 1. The three
  A runs without replay have no wrong email of a new rule after its first week.
- **After week 7, runs with replay moved the block of Delta Fert to November** *(computed)*. After W4 every run
  refused Delta Fert at every October date: the 26 test cases from 22 October on (right) and the 25 before 22
  October (wrong). In the A runs without replay it stayed so. With replay, the adapters after W7 of A-replay and
  A-replay-yesno allowed the cases before the block again (0 and 2 of 25 refused), and with them most October
  cases after the block (5 and 5 of 26 refused). The second seed did the same after W7 (2 of 25, 12 of 26) and
  was back at 25 and 26 after W8. The 10-desk run stayed at 25 and 26. One adapter put the limit inside
  October: the second seed after W5 (8 of 25 refused before the block, 24 of 26 after it). No email of the look
  world asks for this: all emails of weeks 7 and 8 have November dates.
- **A reading (the split by month is counted; the cause is not tested alone):** replay shows the model old cases
  in which the same customer or port got a yes at an earlier date. So with replay the answer has to hang on the
  date, and the model learns it for the dates it sees, mostly as the month. A month it has not seen with the
  rule is a guess. Without replay nothing in the training says that the rule was ever different. The model
  then learns "Parana and scrubber: no" for any date. That is faster and right for every new email, and wrong
  about the past (d).
- **What it does not show:** whether another way to write the date (a number, or days since the start) closes
  the gap, and what happens at the next change of month. The stream has one change of month.
- **How this was found.** The split by month was made after the long test's numbers were there, to see why the
  runs with replay differ. No guess was written for it. It is the same split for every run and every adapter
  that has the test (`COUNTS.md`, part 3; the two C runs are in there too). A test that could check the cause
  is in section 6.

## 3. Guesses written before the runs, checked

| Guess (`docs/plans/stream-watch.md`, sections 7 and 8) | What happened |
|---|---|
| Base: at least 97% balanced on the watching night's main test | Yes: 98.0% (n=600). |
| F-big: k = 20 and 40 tilt; the rule shows from k = 200 to 400; at k = 800 at most 20% of other customers' scrubber ships refused | Half right. The swing at 20 and 40: yes. The rule showed earlier, at k = 100. But other customers' scrubber ships were refused 41 of 50 times at k = 800: wrong. |
| Frozen base: 25 to 29 delta emails, 3 to 10 safe broken | 26, yes. Safe broken 1: fewer than guessed. |
| A-replay: 57 to 77 delta, about 65; safe broken 5 to 20; a rule mostly right from the second week | 70 and 5: yes. Parana and the blocked customer were right from the second week: yes. |
| A-norep: within 5 delta emails of A-replay; with replay at least 95% on the old emails' test, without 85 to 95% | The first part is wrong: 81 against 70. The second is right: 97.3% and 88.8%. |
| The June closure mostly lost without replay | Partly: 65 of 100 kept at week 8 (46 at week 4). |
| D1-replay: 45 to 60 delta; Parana 3 to 10 of 28; safe broken 10 to 30 | 53, 9 and 20: yes. |
| D1-norep: 20 to 60 safe broken | No: 10. It forgot instead (old emails' test 71.2%). |
| After Alexandria opens again, A-norep says yes one week earlier than A-replay | No: both let go after week 6. |
| D1-replay-bc: under 10 safe broken, 35 to 50 delta | No: 19 and 53. What changed was the forgetting, not the look world's score. |
| C-replay: corrections at the desks fall from about 25% to under 10%; 55 to 75 delta | No: they stay at 11 to 16%. Delta 61: yes. |
| C-norep: it swings; 15 to 30% corrections; old emails' test under 85% | It swings: yes (5% to 28%). Old emails' test 89.0%: no. |
| A-norep-yesno: the rules are still learned, about one week later for Parana; 70 to 80 delta | 75: yes. But Parana was not later: 5 of 5 in week 3, as with the reason word. |
| The second seed stays within 6 delta emails of the first | Yes for A-norep: the same 81, and the same answer for all 331 emails. No for A-replay: 77 against 70. |
| A10-replay lands between one desk and 40 desks, at 60 to 68 delta emails | No: 73. It did as well as 40 desks with replay (70). |
| The long test: A-norep-s1 catches each new rule 80 of 80 times after its first week, like A-norep | Yes: the same curves, number for number. |
| The long test: A-replay-s1 is again slower for Parana's rule, under 60 of 80 after weeks 2 and 3 | Half right. Slower than without replay: yes (60 and 75, against 80). Under 60: no. |
| The long test: A10-replay's curve for Parana's rule is close to A-replay's (under 60 after weeks 2 and 3, 80 of 80 by week 6) | Half right. 23 after week 2 and 80 from week 5 on: yes. 65 after week 3: no. |
| The second age probe: the age run refuses at least 15 of 20 at each age from 31 to 50, and allows the ages 1 and 2 (at most 2 of 20 refused). The base refuses none | Wrong for the age run: 0 of 20 at every age from 31 to 50, and 20 of 20 at age 2. Age 1: 0 of 20. Right for the base: it refused none. |
| A-replay-yesno | No guess was written. |

## 4. Limits

- **One run per setting, with two exceptions.** The watching night found that two runs of one recipe can differ
  by tens of points on some measures. A-norep ran twice and gave the same answers (k). A-replay ran twice and
  did not: 26 and 21 corrections, 97.3% and 93.3% on the old emails' test. So a single run with replay can be
  off by that much, and the other single runs (10 desks, one desk, the C runs, yes/no) may be too. All runs
  start from the same base adapter.
- **Many desks are not one desk.** 10 desks were enough with replay (k); one desk was not (e). One desk has 2 to
  9 emails of a new rule in a week. So this is "one model for many desks of one company", or a desk with much
  more mail. Nothing between 1 and 10 desks ran.
- **The reason word.** In most runs the training answer of a refused ship is "no" and one word from the answer
  key ("no, scrubber"). A real operator would have to give that word. The two runs with yes/no answers only (j)
  show that the new rules do not need it. Each ran once, one with replay and one without.
- **Dates.** The stream has one change of month, and every date is written with the month's name. The gap
  between October and November dates (m) was seen at this one change, in four runs with replay.
- **A week of delay.** The weights act on next week's emails. The first week of every change is lost (10 of
  A-norep's 15 corrections).
- **The picked cases.** At most 100 refused cases per reason and week; for each refused ship an allowed ship of
  the same customer when the week has one. A natural mix was not tried.
- **One company, one fleet, synthetic data, one small model.** The simulator applies its rules the same way
  every time. The two held-out ships are in the look world's fleet but in no training.
- **The look world is the world the team looked at.** Nothing here was tuned on it, but it is not the sealed
  exam world, and the check world did not run.
- **The model never sees money.** It answers one ship at a time; the first ship of the calculator's order that
  it allows is its answer.

## 5. What it means

- **The watching night's line "weights, no reason given, cannot follow a new rule in the 8 weeks" holds for one
  desk, not in general.** With about 100 refused cases of a rule in a week, the same model and recipe learned
  the rule in that week, from decisions alone, and kept five rules at once.
- **For a rule that changes, "train every week on all decisions" beat "train on the corrections".** The base
  training Ammar asked for ("jede Woche ein Grundtraining") is the stable one.
- **Replay is a choice about the past.** Use it when old dates still matter or when the weeks do not show the
  old rules often enough (one desk). On a rich stream it cost 6 to 11 corrections in 268 asked emails with the
  reason word, and 1 with yes/no answers. It did not always keep the old emails: the June closure was lost in
  one of the four runs with replay and 10 or 40 desks.
- **What replay costs on new rules is a date problem, not slow learning.** With replay the model had a new rule
  for the month it had seen, in its first or second week. It did not carry the rule into the next month until
  that month was in the training. In an office this would show at every change of month, for every rule that
  started not long ago. That is a guess from one change of month (m).
- **A cheap fix to try in the team's own weekly training:** the Adam optimizer with bias correction, or a warm-up
  (`scripts/sw_train.py`, `recipe_runner`). One desk without replay then kept the old emails (93.0% against
  71.2%).
- **The watching night's line "the weights learn only the values they saw" holds, also with much wider data.**
  When the old emails showed ships of every age from 3 to 30, the model was right at every one of these ages
  and wrong at ages outside them, in both directions (l). More data made the list of values longer. It did not
  teach the limit. The same may be behind the months: the model had the rule for the month it saw (m).
- **The notes are still ahead on speed**: next email against next week. And a note can say "older than 15" or
  "from 22 October". In these runs the weights did not learn the age limit as a limit, and they mostly put a
  date limit at the month.

## 6. Done, and next steps

Every queued step is done (30 Nov, 02:55; `runs/stream-watch/PROGRESS.md` ends with "last queue end"). No model
job is running. 15 runs on the test weeks, the side test on ship ages with two probes, and run F.

Not done: the check world, a natural mix of cases, a run between 1 and 10 desks, 10 desks without replay, the A
runs with bias correction, a second base adapter, a second seed for the 10-desk run, the yes/no runs and the age
run.

Two small tests that the last results ask for (neither ran):

1. **The date written another way.** The same A-replay run with the date as a number of days, or as
   "2026-11-02". Does the gap between October and November go away (m)?
2. **The age written another way,** or an age limit with a few ages left out in the middle (train on 16 to 19
   and 24 to 30, probe 20 to 23). Does the model fill a hole between ages it has seen (l)?
