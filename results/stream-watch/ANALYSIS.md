# Stream-watch: what the runs show

Written on 29 Nov 2026, evening, by Claude (Fable 5.2) for Ammar, who started this experiment and was away
while it ran. Everything ran on a second Mac, on a local branch; nothing is committed or pushed. The plan, with the guesses written before the runs: `docs/plans/stream-watch.md`.
All numbers: `results/stream-watch/REPORT.md` (made by `scripts/sw_report.py` from `runs/stream-watch/`).

**Six lines for Ammar, Paul and Anton**

1. **With enough decisions, the weights learned every new rule from decisions alone, week by week.** No note and
   no rule sentence. 40 desks, weekly training on all decisions, no replay: 81 of the look world's 91 delta
   emails right, 5 of 231 safe emails broken, 15 corrections in 268 asked emails. Each of the 15 is a first week
   of a change (10), the held-out 18-year-old ship (4) or a miss the base already made (1). The notes run of the
   main night had 88, 1 and 4. With yes/no answers only (no reason word) the same run had 75, 6 and 22, and
   Parana's rule was again right 28 of 28 times (section 2j). A second seed of the weekly part gave the same
   answer for all 331 emails (section 2k).
2. **A new rule needed about 100 refused cases, which was one week.** Without replay, the closed port, Parana's
   scrubber rule and the blocked customer were each caught 80 of 80 times after the first week that showed them.
   With replay the same took up to four weeks (400 cases). With replay, 10 desks did as well as 40 desks (24 and
   26 corrections): there the weeks counted, not the number of cases (section 2k).
3. **Replay protected the past and slowed the present.** With replay the old emails' test stayed at 97.3% and
   the model kept the dates of what had changed. Without replay it fell to 88.8%: the rules that go on (age,
   distance) stayed at 100 of 100, but the June closure of Iskenderun fell to 65 of 100. On the running emails
   the run without replay was better (15 corrections against 26).
4. **One desk is too little.** The weights learn parts of the new rules (closed port 15 of 20) but damage old
   ones. 54 to 58 corrections, against 66 with no training at all.
5. **Training only on the mistakes swings.** A rule that is learned gives no more cases, and falls away again
   some weeks later. 37 corrections with replay, 46 without. Training on all decisions of the week is what made
   it stable.
6. **Two side findings.** Every weekly training starts a new optimizer whose first steps are up to 6.5 times
   larger than the learning rate says (section 2g). And more cases teach a rule, but which rule depends on the
   cases: with Parana cases only, the model learned "no scrubber ships since October", for every customer
   (section 2h).

Each setting ran once; only A-norep ran twice (section 2k; more is queued, section 6). All data is synthetic (the
Argo simulator).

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
  `REPORT.md`; I counted them with short read-only Python from the answer files in `runs/stream-watch/<run>/eval/`.
- **Runs on the test weeks** (the project rule: every one is named): frozen, D1-replay, D1-norep, D1-replay-bc,
  D1-norep-bc, A-replay, A-norep, C-replay, C-norep, frozen-yesno, A-norep-yesno, A-norep-s1, A10-replay (and the
  runs of section 6 when they are done). They all answered the look world's 331 test emails. Only
  the four D1 runs also trained on the look world's own decisions, week by week, after each week was answered.
  The check world and the sealed exam world were never touched.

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
| the `-bc` runs | 1 | as D1, with the optimizer's bias correction on (section 2g) | the same |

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
  not known to 80 of 80 in the first week that showed it.
- **With replay: one to four weeks** (100 to 400 refused cases). But see (d): the adapter with replay often had
  the rule for the dates it had seen, and not yet for later dates.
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
  38 of the 80 closed-period test cases (October dates), and named "closed" for none of them *(computed)*. It
  also refused all 25 Delta Fert cases dated before the block. That costs nothing on new emails.
- **With replay the model keeps a timeline.** A-replay's last adapter still refused 73 of the 80 October cases of
  Alexandria, and allowed 24 of the 25 Delta Fert cases dated before the block.
- **The cost of the timeline: a new rule is first learned for the dates seen.** A-replay's adapter after week 3
  refused Parana's scrubber ships dated in weeks 2 to 4 (36 of 36), but only 8 of 44 dated in weeks 5 to 8
  *(computed)*. The replayed old emails say that Parana took scrubber ships, so the model must place a date
  limit, and it is unsure about dates it has not seen. Without replay there is no such conflict.
- **At one desk, no replay forgot much more** (71.2%). A large part of that is the optimizer (g).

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
- **The test** (one desk, the optimizer's bias correction switched on, nothing else changed):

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
finding again: the model learned the ages it saw. The side test on ship ages (section 6) is about this.

### (j) Yes or no only: it also works without the reason word

Added after the main runs (plan, section 8). In the runs above a refused ship's training answer is "no" and one
reason word from the answer key ("no, scrubber"). That word names the fact that matters. Here the base and the
40-desk run without replay were trained again with "yes" or "no" only, and the prompt ends with "Answer yes or
no." This is the strictest wording: the operator says "right", or names the other ship, and nothing else.

| Run | Delta right (of 91) | Safe broken (of 231) | Corrections (of 268) | Parana | Closed port | Blocked customer | Age |
|---|---|---|---|---|---|---|---|
| frozen-yesno (the yes/no base, no training in the 8 weeks) | 19 | 5 | 77 | 0 of 28 | 0 of 20 | 0 of 14* | 11 of 20 |
| A-norep-yesno | 75 | 6 | 22 | 28 of 28 | 18 of 20 | 10 of 14* | 11 of 20 |
| A-norep (with the reason word) | 81 | 5 | 15 | 28 of 28 | 18 of 20 | 10 of 14* | 16 of 20 |

\* fewer than 20 emails: too few to trust.

- **The new rules came just as fast.** Parana 28 of 28, the closed port 18 of 20, the blocked customer 10 of 14:
  the same counts as with the reason word. Corrections per week: 7, 1, 2, 8, 0, 4, 0, 0.
- **The 22 corrections, one by one** *(computed)*: the first week of a change (10: closed port 2, blocked
  customer 4, reopening 4), Wilhelmsburg (7), and 5 that the yes/no base already gets wrong without any weekly
  training (two age emails with a 17-year-old ship in week 1, two safe emails, one distance email).
- **The yes/no base is the weaker start.** On the old emails' test it has 94.5% (the base with the reason word:
  98.0%), and it refuses 22 of 150 hard yes cases (12). That fits the watching night's run without the reason
  word. The gap between 22 and 15 corrections comes from there, not from the new rules.
- **Without the reason word more of the old emails was forgotten:** 82.0% on the old emails' test after week 8
  (distance 70 of 100, the June closure 53 of 100), against 88.8% with the reason word. One run each.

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
- **The weeks counted, not the number of cases.** Both runs missed Parana's rule in week 3 (1 of 5 and 0 of 5
  emails right; too few to trust) and had it in week 4 (7 of 7, too few to trust). By then the 10-desk run had
  trained on 62 refused scrubber cases, the 40-desk run on 200. The blocked customer: both missed it in week 5
  (0 of 2) and had it from week 6 on (8 of 8), after 168 and 200 refused cases.
- **A reading, not tested alone:** this fits (d). With replay the model learns a new rule for the dates it has
  seen, and it needs a second week of dates. More cases from the same week did not help.
- The closed port was right in week 2 in both runs (7 of 7), after 67 refused cases at 10 desks and 100 at 40.
- 10 desks without replay did not run. The 10-desk run has no test on the cases per rule yet (section 6).

## 3. Guesses written before the runs, checked

| Guess (`docs/plans/stream-watch.md`, section 7) | What happened |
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
| The second seed stays within 6 delta emails of the first | Yes for A-norep: the same 81, and the same answer for all 331 emails. The second seed of A-replay is not done. |
| A10-replay lands between one desk and 40 desks, at 60 to 68 delta emails | No: 73. It did as well as 40 desks with replay (70). |

## 4. Limits

- **One run per setting, with one exception.** The watching night found that two runs of one recipe can differ
  by tens of points on some measures. A-norep ran twice and gave the same answers (k), but both runs start from
  the same base adapter. The second seed of A-replay is still running.
- **Many desks are not one desk.** 10 desks were enough with replay (k); one desk was not (e). One desk has 2 to
  9 emails of a new rule in a week. So this is "one model for many desks of one company", or a desk with much
  more mail. Nothing between 1 and 10 desks ran.
- **The reason word.** In most runs the training answer of a refused ship is "no" and one word from the answer
  key ("no, scrubber"). A real operator would have to give that word. The run with yes/no answers only (j)
  shows that the new rules do not need it; it ran once, without replay.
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
  training asked for at the start ("jede Woche ein Grundtraining") is the stable one.
- **Replay is a choice about the past.** Use it when old dates still matter or when the weeks do not show the
  old rules often enough (one desk). On a rich stream it slowed the new rules by up to three weeks.
- **A cheap fix to try in the team's own weekly training:** the Adam optimizer with bias correction, or a warm-up
  (`scripts/sw_train.py`, `recipe_runner`). One desk without replay then kept the old emails (93.0% against
  71.2%).
- **The notes are still ahead on speed**: next email against next week.

## 6. Still running, and next steps

Queued on this Mac when this was written (`scripts/sw_queue_extra.sh`; progress in
`runs/stream-watch/PROGRESS.md`; `REPORT.md` is rewritten after every step):

1. The ship-age test: the old cases with ships of every age from 3 to 30, then the age probe up to 30.
2. A second seed of A-replay.
3. The 40-desk run with replay and yes/no answers only (the run without replay is done, section 2j).
4. The long test (the cases per rule, for every weekly adapter) for the extra runs: the two second seeds,
   A10-replay and the two yes/no runs (`scripts/sw_queue_tail.sh`). It trains nothing.

Not done: the check world, a natural mix of cases, a run between 1 and 10 desks, 10 desks without replay, the A
runs with bias correction, a second base adapter.
