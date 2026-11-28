# Fresh start: the plan for the night run

Written 27 Nov 2026 by Claude with Ammar. **Approved by Ammar on 27 Nov. Nothing is built yet.**
Branch: `fresh/model-first` (from `d/overnight-3b` at 2ea3ba6). The old branch stays untouched as the record.
The map of this plan for people: the team board "Argo System Map" (Ammar has the link).

This file is the single source for the build and the run. Whoever builds (a person, Claude, or a workflow of
agents) follows it top to bottom. If something here is unclear or turns out wrong, stop and ask Ammar. Do not guess
around it.

## 1. Read this first

- **The one question:** can a small language model learn the office rules that the calculator does not know, from
  the operator's corrections, and stay reliable?
- **Why a fresh start:** in the old runs the model was asked the calculator's own question ("which ship is best?").
  It learned to copy the calculator and learned nothing about the emails where the calculator is wrong.
- **The new idea:** the calculator does the money, hidden from the model. The model answers small yes/no questions
  about one request or one ship, with the notes that belong to that request or ship. Corrections become notes at
  once (memory in context) and habits after each week (memory in the weights).
- **What the night must give:** a model that works on the look world, shown with six proofs of learning, or a clear
  list of what still fails. About 8 to 9 hours of laptop time after the build.
- **What is out:** the code solution (rules applied by code), the old one-letter question, all old adapters, the
  silent operator, the EU carbon emails, the exam world (sealed).

## 2. Words

- **Calculator:** picks the ship that earns the most money. System B3. It never learns. It is the only baseline.
- **Operator (the boss):** the simulated person who accepts an answer or corrects it.
- **Delta email:** an email where the calculator's ship is wrong. **Safe email:** one where it is right.
- **Broken:** the model turns a safe email into a wrong answer.
- **Card:** one page of the notebook. One per customer, per port, per ship, plus one for house rules.
- **Week:** one of 8 chunks of test emails. One run plays all 8 chunks in about an hour. Nothing waits a real week.
- **Look world** `data/worlds/ext-1`: where we build. **Check world** `ext-seed2`: same company, new emails.
  **Exam world** `ext-seed3`: sealed, opened 0 times, not part of this night.

## 3. Why the old runs did not learn

| | Should be in the weights | What the old runs put there |
|---|---|---|
| Before work starts | The skill to read a note and apply it | "Take the calculator's ship" (right in 591 of 727 training emails) |
| During work, every week | The office's rules that became habits | Almost nothing: in one week, 9 corrections among 99 examples |

Three wrong turns, and the fix for each:

1. **Wrong thing in the weights.** Practice now trains the reading skill, on a question where copying is impossible.
2. **Notes for a model that could not read them, and corrections without a reason.** Now every correction carries
   its reason, and notes are filed on cards so the wrong note cannot reach an email.
3. **Weekly training was watered down.** Now it is only about the cards, and one note gives dozens of cases.

## 4. Decisions (all approved by Ammar, 27 Nov)

| # | Decision |
|---|---|
| 1 | Fresh start on a new branch. The old work stays as a record. Nothing is deleted on the old branch. |
| 2 | The model answers two yes/no questions. The calculator is hidden: the model never sees money or the order. |
| 3 | We keep the small model, Qwen2.5-3B-Instruct-4bit. The untrained model is tested first. |
| 4 | The code solution is out of the project: not run, not reported, not shown. On this branch it is removed. |
| 5 | The operator always gives a reason and says what the rule is about. The silent operator is out. The paper states this as an assumption. |
| 6 | The notebook is a set of cards. A card is shown only for its own customer, port or ship. No artificial size limit. |
| 7 | Numbers are handed to the model as words ("older than 15 years"). The model reads, it does not count. |
| 8 | The model is asked only when a card has a note for this email. If not, the calculator's ship goes through. |
| 9 | EU carbon emails are not counted. The number needed for that rule is not in the public data. |
| 10 | The first email of a rule that only the operator can teach stays wrong. It is the "before" in before and after. |
| 11 | Weekly training is "open book, then closed book". We do not depend on how many corrections there are. |
| 12 | Every course concept gets a run, a number and a chart. Forgetting is tested where a rule lives only in the weights. |
| 13 | Both solutions side by side, lean: solution 2 gets its own practice and the same test with given rules. |
| 14 | At most 3 practice rounds. If the test with given rules still fails, only runs R4 and R1 happen, with a report. |
| 15 | Not run: the four queued old-model runs and Paul's two runs in the old form. His notes and pairs go into the new system when his branch is pushed. |
| 16 | The world stays as it is tonight. A bigger world (more rules) is the next step only if both memories together do not beat the notebook alone. |

## 5. The numbers we count

Look world, 8 test weeks:

| | Emails |
|---|---|
| Test emails | 331 |
| Not counted (EU carbon decides) | 2 |
| Counted | 329 |
| Safe emails | 231 |
| Delta emails | 98 |

| Kind of rule | Where the model gets it | Delta emails | Best possible |
|---|---|---|---|
| Closed port | news | 20 | 20 |
| Age limit | handbook | 20 | 20 |
| Blocked customer | memo | 14 | 14 |
| Parana (no scrubber ships) | the operator, after the first mistake | 28 | 27 |
| Ballast (ship too far away) | the operator, after the first mistake | 9 | 8 |
| Named ship | the operator, after the first mistake | 7 | 6 |
| **Total** | | **98** | **95** |

The 600 "right after a change" exam emails: 56 are not counted (EU carbon decides), 544 are counted, 187 of them are
delta emails. They get no feedback.

**"It works" means** (look world, main system R4): at least 49 of the 98 delta emails right, at most 6 of the 231
safe emails broken, and at least 22 of the 44 emails that only the operator can teach. The calculator gets 0 of 98.

## 6. The system

### 6.1 One email, step by step

1. **Calculator (hidden).** The request comes with its ship table, best money first (`Request.table`). The model
   never sees `money`, `result_after_hire_usd`, `tce_usd_day`, `break_even_usd_t`, the row order or the row labels.
2. **Cards for this email.** See 6.3.
3. **Question 1, once:** "May we take this request?" yes or no. Shown: the customer's card and the cards of the
   load and discharge ports. Skipped (answer yes) if those cards are empty.
4. **Question 2, per ship, from the top of the calculator's order:** "Is this ship allowed for this request?" yes or
   no. Shown: the customer's card, this ship's card, the house rules card, and the ship's plain facts (6.4).
   Skipped (answer yes) if those three cards are empty. The first ship with a yes is the answer.
5. **No ship** only when question 1 says no, or every ship gets a no, or the table is empty.
6. **Operator.** Accepts or corrects. A correction with a rule goes on a card at once (6.3).

The answer is read from the model's next-word scores for "yes" and "no" (as in `src/argo/models/llm_ask.py`), not
from written text. The model says "no" only when it is sure enough. That line is chosen on the old dev emails
(gate B), one line per question, and then frozen.

Example of question 2 (made-up details):

```
Customer card, Anatolia Steel:
- Handbook: Anatolia Steel takes only ships of 15 years or younger.

Request: Anatolia Steel, scrap, Rotterdam to Aliaga
Ship: Nordic Crest. Age 16 years: older than 5, 10 and 15. No scrubber. 1,200 nm away: not more than 1,500.

Is this ship allowed for this request?
```

### 6.2 The operator gives reasons (our fork only)

Change `sim-ext/operator_sim.py`. **Never edit `argo-sim/`.** Add an option `explain` (default off, so old worlds
still give the same bytes; the fresh configs turn it on). The emails and the right answers do not change. Only the
operator's sentences change.

With `explain` on, every correction that carries a rule starts with what the rule is about:

| Hidden reason | Sentence |
|---|---|
| Port closed | `Port rule for {port name}: the port is closed, we do not quote there.` |
| Customer blocked | `Customer rule for {customer}: we do not quote their cargoes.` |
| Age limit | `Customer rule for {customer}: they only take ships of 15 years or younger. Take {good}.` |
| Named ship | `Customer rule for {customer}: they do not take {bad}. Take {good}.` |
| Scrubber | `Customer rule for {customer}: they do not accept ships with a scrubber. Take {good}.` |
| Ballast | `House rule: we do not ballast more than 4,500 nm. Take {good}.` |
| No ship allowed by customer rules | The rule sentence of every refused ship, each once, then `No ship for this one.` |

Corrections without a rule keep a plain sentence ("We can do this one with {good}.", "{good} earns more. Go with
{good}."). The hidden reason code still never leaves the eval side.

### 6.3 The cards

Four kinds: customer, port, ship, house rules. What goes where:

- **Operator corrections:** by their first words. "Customer rule for X" goes on X's card. "Port rule for X" on that
  port's card. "House rule" on the house card. A correction without a rule goes on no card.
- **Documents and news:** split into sentences. A sentence that names a customer goes on that customer's card. One
  that names a port goes on the port's card. One that names a ship and no customer goes on the ship's card. A
  sentence that names none of them is not filed.
- **Old operator notes from the history:** not filed. They are practice material only. So the three operator rules
  are all taught during the test weeks.
- **Hand-written notes** (`configs/notes/look_claude_a.yaml`, without its EU carbon note): filed by their `scope`
  field. Used only in the test with given rules (gate C) and the untrained test.

Every note keeps its date. A card lists its notes oldest first, so "closed" and later "reopens" can both be read.
The same rule sentence is stored once. Cards are also written as small text files into the run folder
(`runs/<id>/cards/...`), so a person can open one, read it and remove a wrong note.

### 6.4 The ship's plain facts

Name, size class, scrubber yes or no, age in years, distance to the load port in nm. Numbers come with a ruler in
words:

- Age marks every 5 years: "Age 16 years: older than 5, 10 and 15."
- Distance marks every 1,500 nm: "5,200 nm away: more than 1,500, 3,000 and 4,500."

No money, no rank, no row label.

### 6.5 The five memory settings (one system, switches in the config)

| Run | Which memory is on | Course name |
|---|---|---|
| R1 | Cards from documents and news only. No correction is used. | context memory, no experience |
| R2 | R1 + corrections go on cards at once. | context memory |
| R3 | R1 + weekly training on the corrections, old cases mixed in. Corrections are not kept on cards. | parameter memory, replay |
| R4 | Both: corrections on cards and weekly training. **The main system.** | both memories |
| R5 | Like R3, but no old cases mixed in. | no replay: catastrophic forgetting |

## 7. Training

All LoRA training goes through `scripts/mlx_lora.py`, under `scripts/guard.py`, one model job at a time. Settings as
in the config (`rank 8, 8 layers, lr 2e-5, batch 1, max_seq 1024`). Model weights are never committed.

### 7.1 Practice, before the test weeks: the reading skill

A practice maker builds small yes/no cases from **made-up** customers, ports, ships and rules. It knows each answer
because it made the rule up.

- Shapes of rule: a port is closed, a port closed and later reopened, a customer is blocked, an age limit, a
  scrubber rule, a distance limit, a named ship. Limits vary (not only 15 years and 4,500 nm).
- Both questions. Question 1 cases include customer rules that are about ships (then the answer is yes).
- **Half yes, half no.** In half of the cases a note is on the table and the answer is still yes: a note about
  another ship, a rule the ship passes, a rule that ended.
- **Pairs:** the same request and ship once with the rule and once with a near miss.
- **Every "no" has a reason the model can see.** No exceptions.
- Real old cases from `history/train` go in too, but a "no" only when its reason is on a card. Otherwise only the
  "yes" for the chosen ship is used.
- Paul's 35 pairs go in, turned into this form, if his branch is on the laptop. If not, the night runs without.

**The wall.** The practice maker reads nothing from `stream`, `probes` or any label file of the test weeks. Made-up
names are different from all real names. No practice case states one of the three operator rules for its real
customer (Parana and scrubbers, Maghreb Milling and Elbe Trader) or the Delta Fert block. A test proves all of this.

Round 1 is about 6,000 cases. If a gate fails, round 2 and 3 add cases of the shape that failed.

### 7.2 Weekly training, during the test weeks: open book, then closed book

After each week, for every card that changed in that week:

1. **Open book.** Ask the model many questions about that card with the card on the table: the card's customer with
   every ship of the fleet (for a port card: requests that use the port). Use real public requests of the week as
   the frame.
2. Keep only answers the model is very sure about (score 0.9 or more), plus the real cases of the week that the
   operator confirmed or corrected.
3. **Closed book.** Train the model to give the same answers with that card's notes taken away.

Mixed in: the same questions for two other customers, so yes and no stay in balance.

**Replay** (R3 and R4): a sample of the closed-book cases of all earlier weeks, plus a slice of the practice cases.
**No replay** (R5): only this week's cases.

In R3 and R5 the week's corrections are put on cards only to make these cases. Then those cards are dropped. So in
these runs an operator rule lives only in the weights.

### 7.3 Solution 2, side by side

Same job, different packaging: one prompt with the cards and **all** ships (plain facts, random order). The model
writes one short line per ship: `<ship>: allowed` or `<ship>: not allowed`. Code then takes the best-money ship
among the allowed ones. Question 1 is shared with solution 1. It gets its own practice set (the same made-up cases,
grouped per request) and its own adapter. Tonight it only does the test with given rules (gate C).

## 8. The night, in order

One script, `scripts/fresh_night.sh`, runs the steps one after the other. It can be started again and skips what is
done (like `scripts/queue.py`: a step is done when its `done.json` exists). Every model step runs under the guard
with the laptop's shared lock `/Users/ammaridriz/argo/runs/night/model.lock`. The script waits until 5 GB of memory
are free before a model step (as `scripts/night3.sh` does).

| # | Step | What happens | It passes when | If not |
|---|---|---|---|---|
| 0 | Fresh start | Remove the code solution on this branch (12.3). | All remaining tests pass. | Fix first. |
| 1 | Build | Everything in section 12, with a test for every part. | Tests pass, also the wall test (7.1). | Fix. No model time before this. |
| 2 | Untrained test | The untrained model does the test with given rules (step 6). About 30 min. | Same bar as step 6. Then practice is skipped. | Go on to practice. |
| 3 | Practice | Round 1 of 7.1. About 45 min. | Training ends, the guard did not stop it. | Fewer cases, new run id, once. |
| 4 | Gate A: the skill | 600 new made-up cases the model never saw. | Catches at least 9 of 10 rule cases, refuses at most 3 of 100 allowed ships, no shape under 8 of 10. | More practice of the weak shape, train again. At most 3 rounds. |
| 5 | Gate B: old emails | The whole chain on the 238 dev emails. Pick the "sure enough" lines, then freeze them. | At least 97 of 100 safe emails stay right, at least half of the delta emails right. | Same loop. |
| 6 | Gate C: rules given | The 8 test weeks of the look world with the hand-written notes on the cards, no learning. The old model got 24 of 100 here. | At least 59 of the 98 delta emails right, at most 6 of 231 safe emails broken. | Same loop. After round 3: only R4 and R1 run, then the report. |
| 7 | Learning runs | R4, R1, R3, R5, R2, in this order, each over the 8 test weeks with the exam emails and the grid (9.2). About 5 hours. | R4 reaches "it works" (section 5). | The report says so, per rule. |
| 8 | Solution 2 | Its own practice, then gate C. About 2 hours. | Reported next to solution 1. | Reported as it is. |
| 9 | Bonus, if time is left | Take the note away (R4's last adapter, cards of operator rules removed). A wrong note in, then out. R4 on the check world. | Reported as they are. | |
| 10 | Morning report | Scores, charts, one page (section 13). Commit and push, no weights. | | |

Run ids: `fresh-<step>-<world>-<n>`, for example `fresh-r4-ext1-1`. A new id for every try. After a guard kill, never
run the same settings again: change them once (fewer cases or shorter prompts), else skip the step and write it in
the report.

## 9. What we measure

### 9.1 Scores

All from the run logs, eval side only. EU carbon emails are left out everywhere (the test is `carbon_decides` in
`scripts/funnel.py`: move it into `src/argo/eval/`).

- Delta right and safe right, with n, per run, per week, per kind of rule.
- Per rule: right before the first correction, right after it.
- How often the model was asked at all, and how often a question was skipped.

### 9.2 The grid (forgetting)

After every week's training, a fixed small set of exam emails per kind of rule is asked again (up to 15 delta and 15
control emails per kind, from the change exams, never with feedback). This gives a grid: rows are "after week 1 to
8", columns are the kinds of rule. A rule's column starts when the rule starts and stops when the rule ends (the
closed port reopens in week 6). From the grid: the final score per rule, and **forgetting = best earlier score minus
final score**. This needs one new exam round in `src/argo/eval/harness.py`.

### 9.3 Course concept, run, number, chart

| Course word | What we do | What we measure | Chart |
|---|---|---|---|
| Distribution shift | The world changes in the test weeks: a port closes, a new rule comes | Right answers just after a change, against the calculator | Line per week, a mark at each change |
| Learning from feedback | A correction becomes a note at once | Per rule: right before the first correction, and after | Two bars per rule |
| Context memory, with retrieval | The cards | R2 against R1 | Ladder of bars: calculator, R1, R2, R3, R4 |
| Parameter memory | Weekly training, open book then closed book | R3. The same emails with the note taken away | The same ladder |
| Catastrophic forgetting | New training can wipe out old habits | The grid: forgetting per rule | Grid, weeks by rules |
| Replay | Old cases are mixed into every training | R3 against R5: forgetting, safe emails broken | Two grids side by side |
| Isolation | The base model is frozen, learning goes into a small add-on (LoRA) | Add-on taken out: back at day 0 | One sentence |
| External tool | The calculator | Calculator alone: 0 of 98 delta, 231 of 231 safe | The baseline in every chart |
| Learning to learn | Practice on made-up rules | Gate A per shape. Untrained against practised model | Bars per shape |
| Reliable and controllable | Safe emails stay right, a wrong note can be removed | Safe broken per week. Score with a wrong note in, and out | Safe line in the weekly chart |
| Fair evaluation | One named baseline, delta against safe, look world against sealed exam world | Every number with its n | - |

Named in the paper, not tested: regularization (Kirkpatrick et al.), notes written by the model itself (Reflexion).

### 9.4 The six proofs of learning

| # | Proof | Comes from |
|---|---|---|
| 1 | Before and after a correction | R4 |
| 2 | The curve over 8 weeks, with the safe line | R4 |
| 3 | Switch-off test: calculator, R1, R2, R3, R4 | all five |
| 4 | Forgetting test | R3 against R5, the grids |
| 5 | Take the note away | bonus test after R4 |
| 6 | Control test: a wrong note in, then out | bonus test after R4 |

## 10. An honest view

### 10.1 Does this way of training make sense?

Yes. The practice teaches a skill that does not change (read a note, apply it). The weekly training teaches what
changed in the world (this office's rules). The notebook holds what is new, the weights hold habits. That is the
split the course teaches, and it is what we told the professor on 24 Nov.

### 10.2 What Claude expects (guesses, written before any run)

| Step | Guess |
|---|---|
| Untrained model, rules given | Fails the bar. Many safe emails broken. |
| Practised model, rules given | 55 to 80 of 98 delta right. Passes in round 1 or 2, more likely than not. |
| Main system R4 | 45 to 70 of 98 delta right. Beats the calculator clearly. The open risk is the safe emails: "at most 6 broken" is about a coin flip. |
| R2 (notes only) | Close to R4. |
| R3 (weights only) | Clearly lower, and a week late on every new rule. That is a result, not a failure. |
| R5 (no replay) | Loses old rules that R3 keeps. Not sure the difference is clear. |
| Solution 2 | Lower than solution 1, and much slower. |

Nobody has ever asked this model the easy question. These are guesses, not promises.

### 10.3 Where we overfit, and what guards against it

- Everything was designed after looking at the look world: the kinds of card match its six rules, the ruler has
  marks at 15 years and 4,500 nm, the operator's sentences are written by us, and the practice shapes mirror the
  test's shapes.
- The same people made the world and the system.
- The guards: the check world (new emails), the sealed exam world (once, at the end), Paul's hand-written quiz rules
  (new rules from a person), a person who decides 30 emails by hand, and every assumption stated in the paper.
- What no test of ours shows: a new kind of rule, for example one about the cargo. The paper says so.

### 10.4 Do we need more data?

- **Practice data:** made on the fly, as much as needed. The gate loop makes more of the weak kind. This is the
  professor's "loop that makes the data harder", for the practice only.
- **Weekly training data:** made on the fly from the cards.
- **Test data:** fixed tonight. Changing the test while we build would be moving the goalposts.
- **A bigger world:** only if R4 does not beat R2. It takes about a day and gives new numbers everywhere.

## 11. The stakeholders

| Who | What they need from this night | Where it is in the plan |
|---|---|---|
| The professor | All effort on the delta, a gain "through model training or through the memory improvement", an explanation of what is in the delta | Sections 5, 9.3, 9.4 |
| The course | A system that learns after deployment and stays reliable, with the course methods used and compared | Sections 6.5, 9.3 |
| The grade | The model does the work, a clean test, numbers anyone can check, a team that can explain it | Sections 4, 9.1, 14, 16 |
| Paul and Anton | A plan they can read and review, results they can check, parts they can explain | This file on GitHub, section 16 |
| Ammar | A working model by morning, and no excuses about too few examples | Sections 7.2, 8 |

## 12. Build list

New code lives in `src/argo/fresh/`. It implements `argo.interfaces.System`, so the existing harness
(`src/argo/eval/harness.py`), the worlds and the run tool (`scripts/run.py`) are reused. Use `PYTHONPATH=src` for
every command (the editable install is broken on this Mac).

### 12.1 New files

| File | What it does |
|---|---|
| `src/argo/fresh/cards.py` | The cards: filing (6.3), what is shown for a question, dates, text files in the run folder |
| `src/argo/fresh/facts.py` | The ship's plain facts with the ruler (6.4). A test proves no money field can pass |
| `src/argo/fresh/questions.py` | The two prompts, reading yes/no from the scores, the "sure enough" lines |
| `src/argo/fresh/system.py` | The system with the switches for R1 to R5 (6.5), the skip rule, `learn`, `end_week` |
| `src/argo/fresh/practice.py` | The practice maker and the wall (7.1) |
| `src/argo/fresh/weekly.py` | Open book, closed book, replay (7.2). Calls `scripts/mlx_lora.py` |
| `src/argo/fresh/solution2.py` | Solution 2 (7.3) |
| `scripts/fresh_practice.py` | Make practice data and train one round, under the guard |
| `scripts/fresh_gate.py` | Gates A, B and C, with a pass or fail file per gate |
| `scripts/fresh_scores.py` | All scores of 9.1 and 9.2 |
| `scripts/fresh_figures.py` | The charts of 9.3 |
| `scripts/fresh_report.py` | The morning report (13) |
| `scripts/fresh_night.sh` | The night (8) |
| `configs/fresh_look.yaml`, `configs/fresh_check.yaml` | Look world and check world. `extends` works one level only |
| `tests/test_fresh_*.py` | One test file per part |

### 12.2 Changed files

- `sim-ext/operator_sim.py`: the `explain` option (6.2). A test: with `explain` off the old replies are unchanged.
- `src/argo/eval/harness.py`: the grid round after every week (9.2).
- `src/argo/eval/systems.py`: register the new system names, remove the code solution names.
- `src/argo/eval/`: the "EU carbon decides" test, used by the scores.
- `docs/AI_USE_LOG.md`: one line per task.

### 12.3 Removed on this branch (the code solution)

`src/argo/models/system_filter.py`, `src/argo/models/system_rules.py`, `src/argo/context/rule_learner.py`,
the filter system in `src/argo/models/system_hand.py`, `scripts/no_model_run.py`, `scripts/filter_stats.py`, the
configs `ext_rules_*.yaml` and `ext_handfilter_*.yaml`, the system names `V3-filter`, `V4a-filter`, `V3-hand-filter`
and `V4a-rules`, and their tests. Baselines B4 and B5 are not run and not reported. If taking a file out breaks
unrelated tests, leave the file, take only the system name out, and write it in the report. Old result files stay as
they are. The new results go into `results/fresh/`.

## 13. The morning report

`results/fresh/REPORT.md`, one page, in simple English:

1. One line: does it work, by the bar of section 5?
2. The ladder: calculator, R1, R2, R3, R4 (delta right, safe right, each with n).
3. The six proofs, each with its number and chart.
4. Per kind of rule: right, wrong, and what the model did on the wrong ones.
5. Solution 1 against solution 2 on the test with given rules.
6. What still fails, and the next step for each.
7. One line per try: what changed, what came out. Guard kills and skipped steps.
8. What ran and what did not.

Charts go to `results/fresh/figures/`. Commit and push `results/fresh/`, the run logs' score files and this branch.
Never model weights, never `data/expert/`, never `.env`.

## 14. Rules for whoever builds and runs

- Never edit `argo-sim/`. Keep the wall between public and hidden data: a system sees only `argo.schemas` types.
- The exam world stays sealed. Nothing in this plan uses `scripts/run.py --final`.
- LoRA only through `scripts/mlx_lora.py`. Model jobs only through `scripts/guard.py`, one at a time.
- While a model job runs, at most 2 helper agents. Without one, at most 3.
- No paid API, no cloud sign-up. No merge to `main`. No force push.
- New run ids. No rerun with the same settings after a guard kill.
- The code solution stays out. If a result did not come from the model, it is not a result.
- All text in simple English. Latest numbers in place, no "update" boxes.
- Before the run and after the report, run the course check (`/argo-course-check`).
- The laptop needs the charger, closed apps and about 5 GB of free memory.

## 15. How to run this with a workflow

The build can be shared among agents. The night itself must be one script, so it runs alone for hours.

| Phase | What | Agents |
|---|---|---|
| A. Read | Read this file, `src/argo/interfaces.py`, `src/argo/eval/harness.py`, `src/argo/models/system_hand.py`, `src/argo/models/llm_ask.py`, `scripts/mlx_lora.py`, `scripts/guard.py`, `scripts/queue.py`, `sim-ext/operator_sim.py` | up to 3 |
| B. Build | Work packages with their own files: (1) cards, facts, questions, system; (2) practice and its training script; (3) operator `explain`, grid round, EU carbon test; (4) weekly training; (5) solution 2; (6) scores, figures, report; (7) remove the code solution, configs, night script | up to 3 at a time |
| C. Check | Other agents try to break it: the wall test, the money-field test, the old tests, a dry run of the whole night with the fake model (`scripts/fake_run.py`) | up to 3 |
| D. Run | Start `scripts/fresh_night.sh`. Agents only watch the log. Nobody edits system code while a job runs | at most 2 |
| E. Report | The report, the course check, commit and push | at most 2 |

Stop and ask Ammar when: a rule in section 14 would have to be broken, the wall test cannot pass, or the plan and
the code disagree.

## 16. People, while the laptop runs (proposal)

- **Paul and Anton:** read this file on GitHub and comment.
- **Paul:** push the patch with the 7 notes and the 35 pairs. Write 5 new rules by hand as a quiz for the model.
- **Adam or Anton:** decide 30 delta emails by hand with the rules. We compare with our answers.
- **All three:** say the two questions and the six proofs out loud, without notes.

## 17. Not in this run

The exam world. A bigger world. Learning a rule from a correction without a reason. EU carbon. The talk, the paper
and the README (after the result). The old runs.
