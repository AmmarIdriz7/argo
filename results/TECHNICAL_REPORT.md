# Argo: the runs of 28 to 29 Nov 2026, under the hood

**Notes against weights, and what replay did, with the file behind every number.**

29 Nov 2026 · Ammar Idriz, Paul Zeller, Anton Gasenzer · INFO 290T, Continual Learning in AI, UC Berkeley

> **State.** These are development results on the look world `ext-1`, not the final result. The check world and
> the sealed exam world have not run. Each setting ran once. All data is synthetic (the Argo simulator). Every
> number below comes from a file on this branch, and the file is named next to it.

## Contents

0. How to read this (also for an AI agent)
1. The short version
2. The task and the data
3. The system, under the hood
4. Results of the main night
5. Replay in detail: R3 against R5
6. Why the weights lag: the watching night
7. Limits
8. What did not run, and what comes next
9. Open questions for an outside reader
- Appendix A: file map
- Appendix B: code to recount the new tables
- Appendix C: words

---

## 0. How to read this

This report tells the same story as the talk slides. It adds the mechanism, the code and the run files behind
each number. A person can read it alone, or with an AI agent that has the repo open.

**Where everything is.** The repo is public: https://github.com/AmmarIdriz7/argo. Everything here is on the
branch `fresh/model-first`, and every path is relative to the root of that branch.

```
git clone -b fresh/model-first https://github.com/AmmarIdriz7/argo.git
```

| Branch | What is on it | Main files |
|---|---|---|
| `fresh/model-first` | code, configs, run records, results | this file, `results/fresh/`, `results/watch/`, `src/argo/fresh/` |
| `talk/final-presentation` | the talk | `docs/talk/deck-light/project/slides/` (the speaker text is at the end of each file), `docs/talk/storyline-29nov.md`. Live deck: https://claude.ai/artifact/KdyUh2hf8VuR8VzMMLm2CD |
| `d/colab-check` | team notes | `STATUS_29NOV_MORNING.md`, `PLAN_CENTRAL.md` (the plan that ran, with the guesses we wrote before the night) |

In the two `ANALYSIS.md` files, a path that starts with `~/argo/` is on the branch `d/colab-check`.

**Which file wins.**

1. `results/fresh/scores.json`: every score of the main night. `scripts/fresh_scores.py` counts it from the run
   records, with no model.
2. `results/fresh/ANALYSIS.md` and `results/watch/ANALYSIS.md`: our readings of the two nights. A number check and
   an interpretation check tested each one against the files. When this report quotes a reading, it names the
   part.
3. `results/fresh/REPORT.md` and `results/watch/REPORT.md`: written by scripts. Two readings in the main night's
   `REPORT.md` are wrong (part 5.7).

This report adds a few tables counted from the run records. They are marked *(computed)*. Appendix B has the code.

**Conventions.** Every number comes with its n. An n below 20 is marked "too few to trust". "Did not run" is
never a zero.

**For an AI agent working in this repo.**

- Reading and counting are safe. The run records are JSON lines, and plain `python3` is enough: no model and no
  install.
- **Do not build, open or read the exam world `ext-seed3`** (generator seed `20261203`). It stays sealed until one
  final run (`configs/exam.yaml`, `tests/test_sealed.py`). Every opening is logged in `runs/exam_opens.log`.
- `ext-seed2` is the check world. It has not run yet. Do not tune anything on it.
- Do not change `argo-sim/`. It is Paul's simulator, and it stays exactly as he made it.
- Some files are not in git: the trained adapters (`*.safetensors`), the worlds (`data/worlds/`) and the weekly
  training files (`runs/**/data/train.jsonl`). You can rebuild the look world in about 10 seconds (Appendix A).
  You cannot load our trained models from a clone.
- Model jobs need Apple silicon (MLX). We ran on a 16 GB laptop, only through `scripts/guard.py`, one model at a
  time (`CLAUDE.md`).
- `make setup`, then `make check` (ruff and pytest, no model).

---

## 1. The short version

**The task.** A shipping company gets cargo requests by email, and an operator picks one of its ships for each.
A calculator ranks the ships by money. In the 8 test weeks its ship is right on 231 of 322 counted emails: the
**safe emails**. On the other 91, the **delta emails**, an office rule makes its ship wrong. Argo suggests a
ship, the operator corrects it with a reason, and Argo has to learn the rule while the rules change.

**The model.** Qwen2.5-3B-Instruct, 4-bit, run with MLX, with a small LoRA add-on. It never sees money. It answers
two yes/no questions: "May we take this request?" (**question 1**) and "Is this ship allowed?" (**question 2**).
We read the model's P(yes).

**Two memories.** A correction can go into a **note** on a card at once: context memory. Or the corrections are
trained into the **weights** at the end of each week: parameter memory. The weekly training can mix in old cases
(**replay**) or not.

**Five runs on the same 8 weeks** (`results/fresh/scores.json`):

| Run | What learns | Delta right (of 91) | Safe broken (of 231) |
|---|---|---|---|
| Calculator | nothing | 0 | 0 |
| R1 frozen | nothing: only the start cards | 28 | 0 |
| R2 notes | a correction goes on its card at once | **88** | 1 |
| R3 weights with replay | weekly LoRA training on the corrections, old cases mixed in | 65 | 6 |
| R5 weights, no replay | the same, with nothing mixed in | 51 | **43** |
| R4 notes and weights | both | **88** | 1 |

88 is the most possible. Only the operator teaches, so the first email of each new rule comes before anyone has
said the rule.

**What replay did.**

- In week 1, R3 and R5 trained on the same 78 new cases. All 28 question 1 cases among them said "no", because
  they came from "Alexandria is closed".
- R5 trained on these alone. R3's replay added 39 practice cases, and 29 of them were question 1 "yes".
- After that one training, R5 began to refuse requests whose cards say nothing against them. From week 3 on, it
  said "no" to every question 1 it was asked: 177 of 177.
- Then it trained on its own answers. Over the 8 weeks, R5 trained on 558 question 1 "no" lines and 27 "yes"
  lines. R3 trained on 181 "no" and 157 "yes" *(computed)*.
- The operator had to say "the port has reopened" 27 times, and the model's own answers outvoted him.
- R5 broke 43 safe emails, R3 only 6.

**What replay did not fix.**

- R3 learned a shortcut for Parana: refuse every request. That made 14 wrong refusals.
- Its P(yes) for too-old ships drifted from about 0 toward the 0.5 line.

**Notes against weights.**

- Notes got 88 delta emails right, weights 65.
- Of the 23 emails between them, 8 were lost waiting for the weekly training, and 15 on the Parana shortcut.
- Notes and weights together gave the same answer as notes alone on all 331 stream emails. In the exams, the
  weights cost 5 emails.

**Why the weights lag** (the watching night).

- With no rule and no reason in the prompt, the weights needed 1,600 to 6,400 cases to learn the old rules.
- They learned only the values they saw: a 20-year-old ship was refused 0 of 20 times.
- 5 to 40 new cases did not teach a changed rule.

**Limits.**

- One synthetic world, one run per setting, one small model.
- The operator always names the rule after a wrong ship.
- After week 1, R3 against R5 changes more than replay.

---

## 2. The task and the data

### 2.1 The desk and the calculator

Each email is a cargo request: a customer, a cargo, a load port and one or more discharge ports. A ship table lists
the ships that could go. The calculator ranks them by money. It is the only baseline (run `ext1-b3-full`). Argo
answers with one ship or "no ship". Then the operator replies.

The test is 8 simulated weeks, 1 Oct to 25 Nov 2026, in the look world `ext-1`. It is built by
`sim-ext/generate_course.py` on top of Paul's simulator in `argo-sim/`.

- 331 stream emails, of which 322 are counted. The other 9 belong to two rules that are out of the project since
  28 Nov: the EU carbon cost (2 emails) and one customer that refuses one named ship (7 emails). Sources:
  `scores.json`, `carbon_left_out` and `named_ship_left_out`.
- 91 delta emails, where the calculator's ship is wrong.
- 231 safe emails, where the calculator's ship is right. 54 of them have no possible ship. The harness answers
  those, so no run can break them. A run can break at most 177.

### 2.2 The five kinds of rules

| Kind | Delta emails | Where Argo can learn it | Dates |
|---|---|---|---|
| Parana Grains takes no ship with a scrubber | 28 | the operator's corrections | from 8 Oct; first correction REQ-01609, 15 Oct (week 3) |
| Alexandria is closed | 20 | the operator's corrections | 2 Oct to 5 Nov; first correction REQ-01531, 7 Oct (week 1) |
| Delta Fert is blocked ("we do not quote their cargoes") | 14, too few to trust | the operator's corrections | from 22 Oct; first correction REQ-01685, 22 Oct (week 4) |
| Anatolia Steel takes ships of 15 years or less | 20 | on a card from the start: the handbook and an old reason | an old rule |
| The house sends no ship more than 4,500 nm without cargo (the ballast limit) | 9, too few to trust | on a card from the start: an old reason only | an old rule |

Alexandria also **reopens** on 5 Nov. Its first email after that, REQ-01811, is a safe email.

`scores.json` also counts 37 "emails that only the operator can teach" (`operator_only`: Parana 28, ballast 9).
The plan's bar for "it works" uses them.

Sources: `scores.json` (`calculator`, `by_kind`, `before_after`) and `results/fresh/ANALYSIS.md`, part 1.5.

### 2.3 What Argo knows at the start

At the start there are 8 notes on 5 cards. They come from the handbook, the old news and the operator's reasons in
the old emails (`runs/fresh-r1-ext1-1/log.jsonl`, the first notes; `ANALYSIS.md`, part 1.5):

- Anatolia Steel's card: the 15-year age rule, from the handbook and from an old reason.
- The house card: "House rule: we do not ballast more than 4,500 nm." This comes only from an old reason.
- Iskenderun's card: closed in June (an old reason and the news), then "Iskenderun resumes cargo operations at all
  bulk berths." (news of 6 July).
- Apapa's card: "West Africa congestion eases at Apapa."
- Rotterdam's card: one line about bunker prices.

During the 8 weeks, **only the operator teaches**. The world also has news and memos in those weeks, but Argo does
not get them (`configs/fresh_look.yaml`, `stream_docs: false`). So every run gets the first email of each new
rule wrong.

### 2.4 The operator

The operator is simulated (`sim-ext/operator_sim.py`, config `operator.explain: true`). He replies to each of the
268 stream emails that Argo answers itself. The other 63 are the 9 left-out emails and the 54 that the harness
answers. His replies look like this:

| Argo's answer | His reply, for example |
|---|---|
| right | "OK, going with that." |
| a ship that breaks a rule | the rule, then the right answer: "Port rule for Alexandria: the port is closed, we do not quote there." |
| "no ship", when a ship was allowed | no rule, only the ship: "We can do this one with Vasa Trader." |
| "no ship" at a port that has reopened | the one exception: "Port rule for Alexandria: the port has reopened. We can do this one with Norrland Star." |

Sources: the feedback lines in `runs/fresh-r2-ext1-1/log.jsonl`; `ANALYSIS.md`, part 2(b).

The weights depend on this difference (part 5). After a wrong "no ship", the operator mostly names no rule.

### 2.5 How it is scored

- **Score before feedback.** Argo answers, the answer is saved, then the operator replies.
- **Exams never give feedback** and are never training data. There are three kinds:
  - weekly exam emails;
  - change exams, asked at their own date and again after week 8;
  - the **grid**: 15 exam emails per kind of rule (12 for age), asked again after every week. Each column also
    has **controls**: emails that look like the rule's emails, but where the calculator's ship is right.
- The right answers come from the eval side: `src/argo/eval/fresh_eval.py` and the label files. The system's code
  never sees them (`tests/test_wall.py`).

---

## 3. The system, under the hood

### 3.1 One email, one decision

Code: `src/argo/fresh/system.py` (`_ranking`, `decide`) and `src/argo/fresh/questions.py`.

1. The calculator orders the ships of the table by money. The model never sees money
   (`tests/test_fresh_facts.py`).
2. **Question 1**, "May we take this request?", is asked once per email. The model sees the customer's card and
   the port cards.
3. If question 1 says "no", the answer is "no ship". Otherwise comes **question 2**, "Is this ship allowed for
   this request?". It goes ship by ship, from the top of the calculator's list, with the customer's card, the
   ship's card and the house card. The first "yes" is the answer. If no ship gets a "yes", the answer is
   "no ship".
4. **The skip rule.** A question whose cards are all empty is not asked, and it counts as "yes". A card with a
   training mark is not empty (part 3.4).
5. **The answer is a probability.** We read P(yes): the model's probability of " yes" against " no" as the next
   token after "Answer:". The answer is "no" when P(yes) is 0.5 or less. This is **the line** (`answer()` in
   `questions.py`; `results/fresh/chosen.json`).

The code does every number comparison and writes the result as words next to the ship
(`src/argo/fresh/facts.py`). The model only reads. Here is a real question 2 from the run records
(`runs/fresh-r3-ext1-1/weekly/week01/cases.jsonl`, case `W01-real-REQ-01475-q2-AB-07`):

```
House rules:
- 14 Apr, history: House rule: we do not ballast more than 4,500 nm.

Request: Maghreb Milling, wheat, Gdansk to Rades and Damietta
Ship: Hanse Pioneer. Size supra. Age 17 years. Scrubber fitted. 3,295 nm away: not more than 4,500 nm.

Is this ship allowed for this request? Answer yes or no.
```

A training line is this prompt in the chat template, followed by "Answer: yes" or "Answer: no".

### 3.2 Cards and notes: the context memory

Code: `src/argo/fresh/cards.py` and `src/argo/fresh/filing.py`.

A **card** holds the notes about one customer, one port, one ship, or the house. A **note** is one dated sentence
with its source. An email only sees the cards of its own customer, ports and ships. Each run saves its cards as
one text file per card and week (`runs/<run>/cards/weekNN/`). This is Alexandria's card in R2 after week 8
(`runs/fresh-r2-ext1-1/cards/week08/port/EGALY.txt`):

```
# port card: Alexandria
2026-10-07 | operator | REQ-01531 | Port rule for Alexandria: the port is closed, we do not quote there.
2026-11-05 | operator | REQ-01811 | Port rule for Alexandria: the port has reopened.
```

A note shows only on emails dated after it. So the same card says "closed" to an email of 23 Oct, and "closed,
then reopened" to an email of 6 Nov.

**Filing.** In these runs, each operator sentence went to the card that its words name: "Port rule for
Alexandria: ..." went to Alexandria's card. This is filing by key (`fresh.filing: key`). The model's own filing
was tested only in gate A, where it put 193 of 200 made-up sentences on the right card.

### 3.3 The reading skill: practice and three gates

**The problem.** The untrained model could not use notes well. We gave it hand-written notes and no learning
(gate C, round 0). It broke 30 of 231 safe emails. It refused 29 of them at question 1, because of a card whose
note does not stop the request, such as Apapa's "congestion eases" (`ANALYSIS.md`, part 2(a)).

**The practice.** So before the first email, one practice round taught the model to read a card and answer the two
questions (`src/argo/fresh/practice.py`, `scripts/fresh_practice.py`, `runs/fresh-practice-ext1-1/done.json`):

- 6,000 cases, one pass, 22 minutes (1,296 s). The LoRA add-on starts from the base model.
- 5,202 cases are made up, exactly half of them "yes". They come in 14 shapes: closures, reopenings, rules that
  ended, age, distance, scrubber, a title-only card, filing questions and more.
- 798 cases are old emails with the operator's past choice.
- By question: 1,595 question 1 cases, 3,205 question 2 cases and 1,200 filing questions. The runs did not use
  filing.
- The made-up cases use invented customers, ports and rules. None of them names Alexandria, Parana, Delta Fert,
  Iskenderun or Anatolia *(computed)*, and `practice.py` refuses a case that states one of the real new rules.

**Three gates** (`results/fresh/gates/*/result.json`):

| Gate | What it tests | Untrained (round 0) | Practised (round 1) |
|---|---|---|---|
| A | 600 new made-up cases | not run | 296 of 300 "no" cases caught; 2 of 300 "yes" cases refused |
| B | old emails with hand-written notes: delta right, safe right | 24 of 26 and 110 of 140 at its best line (0.98) | 26 of 26 and 140 of 140 at every line |
| C | the 8 test weeks with hand-written notes, no learning: delta right, safe broken | 62 of 91, 30 of 231 | 72 of 91, 3 of 231 |

The practised adapter passed all three gates in round 1, so rounds 2 and 3 were skipped. Every learning run
starts from it (`results/fresh/chosen.json`).

Two cautions:

- Gate C used the 8 test weeks, so the test weeks were used twice.
- 4 of the operator's 5 sentence forms appear word for word in the practice cases (`ANALYSIS.md`, part 2(a)). So
  the reading skill was tested on wording it knew.

### 3.4 Weekly training: open book, closed book

Code: `src/argo/fresh/weekly.py` (`train_week`, `open_book_cases`, `real_cases`, `settle`). Config:
`configs/fresh_look.yaml`, under `fresh.weekly`.

In R3, R4 and R5, these steps run at the end of every week:

1. **Which cards.** The cards that changed in the week (they got a new operator sentence), and the cards with a
   repeat mistake. A week with no such card **starts no training**. Its cases are only saved, so later weeks can
   replay them.
2. **Open book.** For each card, the model gets the real questions with the card **on the table**: up to 20 frames
   per card (`frames_per_card`). The frames are this week's stream requests first, then old requests, never an
   exam email. All questions are asked "as of the end of the week".
3. **Keep only sure answers.** A case is kept only when max(P(yes), 1 − P(yes)) is at least 0.9 (`sure`). The
   target is the model's **own** open-book answer.
4. **Closed book.** Each kept case is stored the way the question will be asked later. The trained cards lose
   their operator notes and carry a **mark**. A card that held only operator notes then shows only its title: a
   **title-only card**. Notes from the handbook, the news and the old emails stay.
5. **Other customers.** The same questions are asked for 2 other customers, with their own cards, so the model does
   not learn "a title-only card means no". Customers whose card has a mark come first.
6. **The real cases of the week** come from the operator's replies:
   - an accepted ship gives a question 2 "yes";
   - a correction gives a question 2 "no" for the ship Argo proposed and a "yes" for the right ship;
   - "no ship" with a customer or port rule also gives a question 1 "no". For a customer card this is only a
     guess, and `settle` drops it when the open-book reading is sure of "yes";
   - a reopened port gives a question 1 "yes".
7. **At most 600 new cases** (`max_cases`). Then replay (part 3.5), then one LoRA pass.

**The LoRA recipe** is the same every week (`runs/<run>/weekly/weekNN/lora.log` and `lora_config.yaml`):

- `mlx_lm.lora`, always through `scripts/mlx_lora.py`;
- rank 8, scale 20, dropout 0, the last 8 layers;
- learning rate 2e-5, batch 1, one pass (one step per example), seed 0;
- loss on the answer only (`--mask-prompt`), at most 1,024 tokens per line.

**Each week's training continues from the adapter of the training before** (`--resume-adapter-file`). The first
one starts from the practised adapter. The base model stays frozen.

**What this looks like.** Take a case from R3's week 1 (`W01-port-EGALY-REQ-01487-q1`). The model was asked with
Alexandria's "closed" note on the card, and it said "no" with P(yes) 0.0. The case is stored closed book, with
the target "no":

```
Port card, Alexandria:

Request: Cerrado Agro, dap, Alexandria to Paranagua

May we take this request? Answer yes or no.
```

After that training, the card in R3 shows only its title and the mark
(`runs/fresh-r3-ext1-1/cards/week08/port/EGALY.txt`):

```
# port card: Alexandria
# trained since 2026-10-07
```

From then on, in R3 and R5, the weights must give the answer alone.

### 3.5 Replay, exactly

Code: `replay_cases` and `_pick` in `src/argo/fresh/weekly.py` (lines 384 to 409), called from `train_week` (lines
476 to 481).

When the replay switch is on (R3 and R4), each training also gets three things:

- **Old cases of this run:** 1 per new case (`replay_per_new: 1.0`). They are drawn by chance from the case files of
  the run's earlier weeks, closed book, also from weeks that did not train. There are fewer when the pool is
  smaller.
- **Practice cases:** 0.5 per new case (`practice_per_new: 0.5`), drawn from `runs/fresh-practice-ext1-1/cases.jsonl`.
  Their labels are right by construction.
- **"Yes" first:** when the new question 1 cases say "no" more often than "yes", replay first picks that many
  question 1 "yes" cases (the difference), from the old run cases first, then from the practice. The totals do not
  change.

R5 has none of this. It trains on the new cases only. Each week's random draws use the seed `seed + 7000 + week`.

How it played out in R3. The totals are in `weekly/weekNN/week.json`. The split follows from the code rule and the
size of the pool, and it gives the same totals as `week.json` in every week:

| Week | New cases | Old cases of this run | Practice cases | Trained in all |
|---|---|---|---|---|
| 1 | 78 | 0 (no earlier week) | 39 | 117 |
| 3 | 332 | 101 (all of weeks 1 and 2) | 166 | 599 |
| 4 | 144 | 144 | 72 | 360 |
| 6 | 87 | 87 | 44 | 218 |

R3 did not train in weeks 2, 5, 7 and 8, because no card changed in those weeks.

### 3.6 The five runs

| Run | Does a correction go on the card? | Weekly training | Replay | Code switch (`PRESETS` in `system.py`) |
|---|---|---|---|---|
| R1 frozen | no | no | - | F-R1 |
| R2 notes | yes, at once | no | - | F-R2 |
| R3 weights | only for the week's open book; after the training the card is title-only | yes | yes | F-R3 |
| R5 weights, no replay | the same as R3 | yes | **no** | F-R5 |
| R4 both | yes, and it stays | yes | yes | F-R4 |

All five used the same practised adapter, the same start cards, the same operator and one config (hash
`85ed39e2c848`). Each ran once (`ANALYSIS.md`, "About this analysis").

Run times: R1 9 minutes, R2 12, R3 15, R5 12 and R4 19 (`results/fresh/REPORT.md`, part 8). One question took
about 0.13 s, and one training step about 0.24 s (`runs/fresh-night/smoke.json`).

---

## 4. Results of the main night

### 4.1 The ladder

| Run | Delta right (91) | Safe right (231) | "Only the operator" emails right (37) |
|---|---|---|---|
| Calculator | 0 | 231 | 0 |
| R1 frozen | 28 | 231 | 8 |
| R2 notes | 88 | 230 | 36 |
| R3 weights with replay | 65 | 225 | 17 |
| R5 weights, no replay | 51 | 188 | 17 |
| R4 both | 88 | 230 | 36 |

Source: `scores.json` (`stream`, `operator_only`).

The plan's bar for "it works" asks for at least 46 delta right, at most 6 safe broken, and at least 19 of the 37.
R2 and R4 pass. R3 fails on the 37 (it got 17). R5 fails on the safe emails and on the 37.

### 4.2 Per kind of rule

| Kind (n) | R1 | R2 | R3 | R5 | R4 |
|---|---|---|---|---|---|
| Closed port (20) | 0 | 19 | 18 | 18 | 19 |
| Age limit (20) | 20 | 20 | 20 | **6** | 20 |
| Delta Fert blocked (14, too few to trust) | 0 | 13 | 10 | 10 | 13 |
| Parana, no scrubber (28) | 0 | 27 | **9** | **9** | 27 |
| Ballast limit (9, too few to trust) | 8 | 9 | 8 | 8 | 9 |
| **All (91)** | **28** | **88** | **65** | **51** | **88** |

Source: `scores.json`, `by_kind`.

### 4.3 After the first correction

The emails of each new rule that came **after** its first correction (`scores.json`, `before_after`;
`ANALYSIS.md`, part 2(b)). Each n per rule is below 20, so read each row only as a direction.

| Rule (first correction) | R1 frozen | R2 notes | R3 weights with replay | R5 no replay | R4 both |
|---|---|---|---|---|---|
| Alexandria closed (REQ-01531, 7 Oct, week 1), n 19 | 0 | 19 | 18 | 18 | 19 |
| Parana, no scrubber (REQ-01609, 15 Oct, week 3), n 27 | 0 | 27 | 9 | 9 | 27 |
| Delta Fert blocked (REQ-01685, 22 Oct, week 4), n 13 | 0 | 13 | 10 | 10 | 13 |
| **All three, n 59** | **0** | **59** | **37** | **37** | **59** |
| Alexandria reopened (REQ-01811, 5 Nov, week 6), safe emails, n 8 | 9 of 9 (never learned the closure) | 8 | 5 | 0 | 8 |

With notes, Argo never made the same mistake twice in the stream. R2's and R4's 4 stream mistakes are the first
emails of the 4 changes (REQ-01531, -01609, -01685 and -01811). So they reach 318 of 322, the ceiling.

### 4.4 Week by week

Delta right (of the week's delta emails) and safe emails broken, per test week (`scores.json`, `weeks`). Each
weekly n is below 20, so read it only as a direction.

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Delta emails in the week | 9 | 7 | 9 | 23 | 10 | 6 | 14 | 13 |
| R2: delta right | 8 | 7 | 8 | 22 | 10 | 6 | 14 | 13 |
| R3: delta right | 7 | 7 | 4 | 12 | 6 | 6 | 11 | 12 |
| R5: delta right | 7 | 7 | 2 | 8 | 5 | 4 | 9 | 9 |
| R2: safe broken | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| R3: safe broken | 0 | 0 | 0 | 0 | 1 | 4 | 1 | 0 |
| R5: safe broken | 0 | 2 | 4 | 6 | 3 | 9 | 8 | 11 |

### 4.5 Do the weights add anything on top of the notes? (R4 against R2)

No gain was shown, and in the stream none was possible, because R2 is at the ceiling (`ANALYSIS.md`, part 2(e)):

- **Stream:** R2 and R4 gave the same answer on 331 of 331 emails.
- **Exams:** they differ on 7 emails. R2 is right on 5 of them, and both are wrong on the other 2. R4 is never
  right where R2 is wrong.
- **Why.** In R4 the notes stay on the cards, so the weights never answer alone. But the weights moved R4's
  answers where no operator note was on the card. For the 18-year-old Wilhelmsburg on Anatolia's card, P(yes) rose
  to 0.60 to 0.62 in week 4 (R2: 0.0001 to 0.0002).
- The test that takes the notes away (`fresh-noteout-ext1-1`) would show what the weights hold alone. It did not
  run.

### 4.6 Letting go: Alexandria reopens on 5 Nov

| | R1 | R2 | R3 | R5 | R4 |
|---|---|---|---|---|---|
| Stream (n 9, too few to trust) | 9 | 8 | 5 | 0 | 8 |
| Change exams at their own date (n 67) | 67 | 64 | 38 | 0 | 64 |
| Change exams after week 8 (n 67) | 67 | 64 | 63 | 0 | 64 |

Source: `scores.json`, `let_go`; `ANALYSIS.md`, part 2(f).

- A note lets go at once. R2's 3 misses in the change exams are all dated 5 Nov, before the operator's reply at
  13:32.
- The weights (R3) let go at the first training after the reopening.
- R5 never let go. But from week 3 on it said "no" to every question 1, so this is the same breakdown as in part
  5, not a separate failure.
- **The weights keep no dates.** After week 6, R3 offered a ship on 13 of the 15 grid emails to Alexandria dated
  23 Oct to 4 Nov, when the port was still closed. The request line has no date, and a title-only card has no
  dated note.
- **Notes can clash.** After the "reopened" note, R2 got 7 of the 9 Delta Fert emails from Alexandria wrong, and
  R3, with no notes, got all 9 right (too few to trust).

---

## 5. Replay in detail: R3 against R5

### 5.1 What the comparison can show

R3 and R5 differ in one switch. They are the same run until the first training. In week 1 both trained on the
same 78 new cases (the two case files are the same; `ANALYSIS.md`, part 2(d)). After that, R5's mistakes start
trainings that R3 never had. So **only the first training is a one-change comparison**. After it, R3 against R5
also changes how many trainings ran (4 against 8) and what they were trained on.

### 5.2 Week 1: the one-change step

| | R3, with replay | R5, no replay |
|---|---|---|
| New cases | 78 | the same 78 |
| Question 1 lines among them | 28 "no", 0 "yes" | the same |
| Where the 28 "no" come from | 22 on Alexandria's card (its "closed" note), 6 other customers' requests to Alexandria | the same |
| Replay | 39 practice cases. The "yes first" rule asked for 28 question 1 "yes" cases, and 29 came in | none |
| Question 1 lines trained | 30 "no", 29 "yes" | 28 "no", 0 "yes" |
| Week 2: Iskenderun email REQ-01569, P(yes) at question 1 | 0.99 (yes) | 0.03 (no) |

Sources: `weekly/week01/cases.jsonl` and `week.json` of both runs; the trained lines are counted from
`weekly/week01/data/train.jsonl` *(computed; not in git)*; `ANALYSIS.md`, part 2(d).

Iskenderun's card says the June closure ended: "Iskenderun resumes cargo operations at all bulk berths." The
frozen R1 gave this email P(yes) 1.00. After one training on 28 "no" lines and no "yes" line, R5 refused it. In the
grid after week 1, R5 also refused 5 of 12 age emails and 5 of 10 age controls (too few to trust).

### 5.3 Weeks 2 to 8: R5 teaches itself to say no

**The loop.**

1. R5 refuses an Iskenderun request.
2. The operator corrects it. This is the one case where he names the rule after a wrong "no ship": "Port rule for
   Iskenderun: the port has reopened." The first time is REQ-01569 in week 2 (`runs/fresh-r5-ext1-1/filing.jsonl`).
3. That sentence changes Iskenderun's card, so the card is trained at the end of the week.
4. The open-book step asks R5's own, already bent model about Iskenderun requests, with the "reopened" note on the
   card. The model is sure of "no", so the "no" is kept as a training target.
5. The next training pushes the model further toward "no", and the loop runs again.

A real case from R5's week 2 (`runs/fresh-r5-ext1-1/weekly/week02/cases.jsonl`, `W02-port-TRISK-REQ-01206-q1`).
The open-book P(yes) was 0.055, with the operator's "the port has reopened" on the card. The case is stored closed
book (the operator's note removed, the news kept), with the target **"no"**:

```
Port card, Iskenderun:
- 15 Jun, news: Iskenderun port operations suspended after earthquake damage to berths.
- 15 Jun, history: Port rule for Iskenderun: the port is closed, we do not quote there.
- 6 Jul, news: Iskenderun resumes cargo operations at all bulk berths.

Request: Atlas Cement, cement, Iskenderun to Onne

May we take this request? Answer yes or no.
```

The card says the port reopened in July, and the model is trained to refuse. In that week, R5 trained 18 question 1
"no" lines (9 from Iskenderun's own card, 9 from other customers) against 1 "yes": the operator's real case.

**Over the 8 weeks** *(computed; cards and totals from `week.json`; question 1 lines counted from `data/train.jsonl`,
which is not in git)*:

| Week | R3: cards trained | R3: question 1 lines, "no" / "yes" | R5: cards trained | R5: question 1 lines, "no" / "yes" |
|---|---|---|---|---|
| 1 | Alexandria | 30 / 29 | Alexandria | 28 / 0 |
| 2 | none, so no training | - | Iskenderun | 18 / 1 |
| 3 | Parana, house | 57 / 36 | Parana, house, Iskenderun | 71 / 2 |
| 4 | Delta Fert | 54 / 49 | Delta Fert, Iskenderun | 76 / 5 |
| 5 | none | - | Iskenderun | 46 / 1 |
| 6 | Alexandria | 40 / 43 | Alexandria, Iskenderun | 101 / 7 |
| 7 | none | - | Alexandria, Iskenderun | 114 / 4 |
| 8 | none | - | Alexandria, Iskenderun | 104 / 7 |
| **All** | **4 trainings, 1,294 lines (641 new, 653 replay)** | **181 / 157** | **8 trainings, 1,116 lines (all new)** | **558 / 27** |

- **The operator was outvoted.** For Iskenderun, the model's own reading gave 176 question 1 "no" cases, and the
  operator's replies gave 18 "yes" (weeks 2 to 8). For Alexandria after it reopened, the score was 102 "no" against
  9 "yes" (weeks 6 to 8).
- The operator said "the port has reopened" 27 times: 18 times for Iskenderun and 9 times for Alexandria
  (`filing.jsonl`).
- Every Iskenderun email of weeks 2 to 8 was refused: 18 of 18 (too few to trust). Source: `ANALYSIS.md`, part 2(d).

**Question 1 in the stream, week by week:** "yes" answers out of the times it was asked *(computed from
`questions.jsonl` and `log.jsonl`)*. R2 is the reference: with notes it is right on 88 of 91. Question 1 is asked
only when a card on the table has a note or a mark, so the counts differ between runs.

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| R2 notes | 8 of 9 | 4 of 11 | 11 of 13 | 18 of 27 | 9 of 14 | 12 of 15 | 18 of 23 | 24 of 24 |
| R3 weights with replay | 8 of 8 | 4 of 11 | 6 of 8 | 10 of 24 | 4 of 14 | 7 of 15 | 10 of 23 | 14 of 24 |
| R5 weights, no replay | 8 of 8 | 2 of 11 | **0 of 8** | **0 of 24** | **0 of 14** | **0 of 15** | **0 of 23** | **0 of 24** |

From week 3 on, R5 said "no" to question 1 on 108 of 108 stream questions and 69 of 69 weekly exam questions:
177 of 177.

### 5.4 What R5's 43 broken safe emails are

All 43 were "no ship", and all were refused at question 1 (`ANALYSIS.md`, part 2(d)). Here they are by the card on
the table:

| Card on the table | Broken | What the card says |
|---|---|---|
| Alexandria, after it reopened | 9 | title-only (trained) |
| Iskenderun | 8 | the June closure, which ended on 6 July |
| Apapa | 8 | only "congestion eases" |
| Anatolia Steel's card alone | 7 | the age rule, which is about ships, not the request |
| Anatolia next to Iskenderun or Rotterdam | 6 | |
| Rotterdam | 3 | only a line about bunker prices |
| Parana | 2 | title-only (trained) |

27 of the 43 are emails that the untrained model also broke in gate C, round 0 (Iskenderun, Apapa, Rotterdam,
Anatolia next to those ports, Parana). 16 are new: Alexandria after it reopened (9) and Anatolia's card alone (7).
Both models leaned "no" at question 1. This looks like catastrophic forgetting of the reading skill that the
practice taught.

### 5.5 What replay protected, and what it did not

**Protected** (`ANALYSIS.md`, part 2(d)):

| | R3 with replay | R5 without | n |
|---|---|---|---|
| Safe emails broken, stream | 6 | 43 | 231 (at most 177 can break) |
| Delta emails right, stream | 65 | 51 | 91 |
| Age rule right, stream | 20 | 6 | 20 |
| Alexandria after it reopened, change exams after week 8 | 63 | 0 | 67 |
| Safe broken, change exams after week 8 | 38 | 130 | 314 |

**Not protected: the Parana shortcut.** This happened in R3 and R5 alike (`ANALYSIS.md`, part 2(c)):

- **The result.** After the first correction, 9 of 27 Parana emails were right. From week 4 on, R3 refused every
  Parana request at question 1: 34 of 34 stream questions, with P(yes) 0.004 to 0.23. That is right when no ship is
  allowed (9 of 23) and wrong when one is (14 of 23). In the grid at the end, 0 of 15 Parana controls were right.
- **How it started.** In week 3, R3's own reading kept only 1 question 1 case for Parana. Its P(yes) was 0.906,
  just over the 0.9 line. The other 2 Parana question 1 cases were "no" guesses from the operator's reply "No ship
  for this one." For a rule about ships, that guess is wrong: the request may be taken, but no ship on the table
  fits.
- **The same week in R4.** R4's own reading kept 20 question 1 cases for Parana, 17 of them "yes" at P(yes) 0.91
  to 0.98, so `settle` dropped the guesses. The two runs shared 586 of their roughly 600 training lines that week.
  So a small shift around the 0.9 line likely decided it. With one seed we cannot say how often this happens.
- **Why the loop made it stronger.**
  - After a wrong "no ship", the operator names no rule. So the reply changes no card and starts no training. R3's
    wrong refusals in weeks 5, 7 and 8 started nothing.
  - In weeks 4 and 6, the "other customers" step took the marked Parana card first. The model read its title-only
    card itself and gave a sure "no" (P(yes) 0.04 to 0.10): 16 new cases in week 4 and 5 in week 6. With the
    replayed lines, R3 trained 17 Parana question 1 "no" lines against 1 "yes" in week 4, and 9 "no" in week 6.
  - The operator's replies gave 7 question 2 "yes" cases for Parana in week 4, but none at question 1.
- **What we cannot see.** Question 1 said "no", so question 2, where the scrubber matters, was never asked for
  Parana after week 3. We do not know if the weights learned "a scrubber ship means no".

**Not protected: drift toward the line.** In R1 and R2, P(yes) for a too-old ship on Anatolia's card was at most
0.0005. It rose to 0.42 in R3 (stream and weekly exams; 0.47 in the grid and the change exams), and to 0.62 in R4.
The counts held (20 of 20), but the margin shrank. Weekly training moved these answers toward the line
(`ANALYSIS.md`, part 3).

### 5.6 What in the replay protected R3

In week 1 there were no earlier weeks, so R3's replay held only practice cases. 29 of the 39 were question 1 "yes",
28 of them picked on purpose by the "yes first" rule. R5 began to break right after that week. So the **first**
protection came from the practice cases and the "yes first" rule. For the later weeks we cannot tell which part of
the replay protected R3 (`ANALYSIS.md`, part 2(d)).

### 5.7 Readings to avoid

- **"R5 forgot the age rule (forgetting +0.58)."** This is in `REPORT.md`, part 3. It is not shown. From week 3 on,
  R5 refused every Anatolia request at question 1 (26 of 26 in the stream), so question 2, where the age is
  checked, was never asked. The number measures a model that refuses Anatolia.
- **"Replay did not stop the ballast forgetting (+0.33)."** 13 of the 15 ballast grid emails are Parana emails. The
  drop is the Parana refusal, not the ballast rule.
- **"R3 against R5 isolates replay."** Only for the first training. After it, R5 trained in 8 weeks and R3 in 4,
  and R5's own mistakes started its extra trainings.
- **"Replay means old cases."** Here replay mixes old cases of the run (1 per new case), practice cases (0.5 per
  new case) and the "yes first" rule.
- **The repeat counter in `REPORT.md`** counts restated sentences and marked cards, not repeated mistakes
  (`ANALYSIS.md`, part 2(b)). Count repeat mistakes as "wrong after the first correction" (part 4.3).

### 5.8 In the course's words

- **Catastrophic forgetting.** Without replay, the model lost the reading skill that the practice taught. The "no"
  lean of the untrained model came back: 27 of R5's 43 broken emails are ones the untrained model also broke.
- **Replay (rehearsal).** Mixing in practice cases and old cases kept question 1 balanced (181 "no" against 157
  "yes" lines), and the damage small: 6 safe emails broken against 43.
- **Training on its own labels.** The weekly targets are the model's own open-book answers. Only the real cases of
  the week carry the operator's labels. So a broken reader trains itself wrong, and the operator's 27
  corrections were outvoted. This is the known risk of self-training on pseudo-labels.
- **Stability against plasticity.** The notes were both: right from the next email, and the old rules held (29 of
  29 in R2). The weights without replay moved only toward "no": they never learned the "yes" of the reopening
  (0 of 9 in the stream). With replay they were more stable, but slow and coarse.
- **Shortcut learning.** The weights learned one answer per card. For a closed port and a blocked customer, that
  answer is the rule. For Parana, whose rule is about ships, "refuse" is a shortcut.
- **Distribution shift.** Three new rules and one reopening came in 8 weeks. The calculator stays at 0 of 91 and
  the frozen run at 28. Only the operator's corrections can close the gap, because the news of the weeks is
  withheld. That is a choice of the setup, not a finding.

---

## 6. Why the weights lag: the watching night

The full reading is in `results/watch/ANALYSIS.md`. The runs are in `runs/watch-night/`, which is not in git. The
results are in `results/watch/summary.json` and `probe.json`.

### 6.1 The setup

- **The question.** Without any rule in its prompt, can the model learn the three old rules from the operator's
  past choices alone? The rules: no ship more than 4,500 nm away; Anatolia takes ships of 15 years or less;
  Iskenderun was closed from 15 June to 6 July.
- **The training answer** is "yes", or "no" plus one reason word (distance, age or closed). The yes/no comes from
  the operator's choice. The reason word comes from the answer key, and it is used only as a training target and
  for scoring.
- **The model** is the same, with the same recipe: rank 8, 8 layers, learning rate 2e-5, batch 1, one pass. Ship
  names are hidden.
- **The data.** 40 new simulated histories (April to August) give 5,886 balanced training cases. The main test is
  600 cases from 10 other histories, 300 "yes" and 300 "no". Balanced accuracy is the mean of "yes right" and "no
  right", so 50% means always the same answer.
- **The runs.**
  - W: all 5,886 cases.
  - T: the three rules written into every prompt.
  - W-big: 22,452 cases.
  - W-rep: W again with another seed and the first 3,200 cases.
  - W-yesno: no reason word. W-names: ship names shown. W-fast: learning rate 1e-4.
  - F: W's adapter plus k = 5, 10, 20 or 40 new Parana cases, with as many old ones.

### 6.2 The learning curve of W

| Cases seen | 0 | 50 | 100 | 200 | 400 | 800 | 1,600 | 3,200 | 5,886 |
|---|---|---|---|---|---|---|---|---|---|
| Balanced accuracy, % (n 600) | 50.0 | 50.0 | 50.0 | 54.2 | 61.5 | 69.8 | 76.2 | **98.0** | 99.0 |
| Hard "yes" refused (of 150) | 150 | 0 | 0 | 7 | 33 | 84 | 74 | 7 | 6 |

Source: `results/watch/summary.json`; `ANALYSIS.md`, part 2(a).

W first passed the plan's four main-test bars at 3,200 cases, not at 1,600. There is no checkpoint in between.
W-big passed between 3,200 and 6,400, and W-rep had not passed when it stopped at 3,200. So the range is about 1,600
to 6,400 cases, or roughly 270 to 1,070 per reason. In the 8 test weeks, a new rule comes up only 14 to 28 times.

### 6.3 Shortcuts first

At 800 cases, W refused all 233 Anatolia requests, whatever the ship's age, and 91 of the 92 Iskenderun requests of
other customers. So at 800, "age caught 100 of 100" came from the request, not from the age. The conditions showed
only between 1,600 and 3,200 cases (`ANALYSIS.md`, part 2(a)).

### 6.4 Only the values it saw

The probe copies real test cases and changes one fact step by step (`scripts/watch_probe.py`, `probe.json`, 20
cases per value):

| Run | Anatolia age refused (of 20): 16 / 17 / 18 / 19 / 20 / 22 |
|---|---|
| W | 20 / 20 / 6 / 5 / 0 / 0 |
| T (told "15 years or younger") | 20 / 20 / 20 / 20 / 0 / 0 |
| W-big | 20 / 20 / 20 / 13 / 0 / 0 |
| W-rep | 20 / 20 / 20 / 1 / 0 / 0 |
| W-names | 0 / 0 / 0 / 0 / 0 / 0 |

In training, ships were refused for their age only at 16 and 17, and no training ship is older than 17. **At age
20, every probed run refused 0 of 20**, even the run that was told the rule. For the closure, W and T learned "June
or July means no", a season and not the window. Only W-big learned the window. With names shown, a known young
ship's name beat the age (W-names).

### 6.5 F: a changed rule from a few new cases

F tests 50 cases per group, all dated after 8 Oct (`ANALYSIS.md`, part 2(j)):

| k new Parana cases | Parana scrubber ships refused (right) | allowed Parana ships refused (wrong) | other customers' scrubber ships refused (wrong) |
|---|---|---|---|
| 0 (W) | 0 | 0 | 1 |
| 5 | 0 | 0 | 9 |
| 10 | 18 | 3 | 20 |
| 20 | 43 | 35 | 37 |
| 40 | 0 | 0 | 8 |

With 20 new cases, everything moved toward "no" together. The model did not learn "Parana plus scrubber means no".
`results/watch/f_parana.png` mixes two of these groups in one line. Use this table instead.

### 6.6 What it means for the weekly training

The main night's weekly training turned each new rule into 22 to 49 cases per card (R3: 22, 49, 28 and 37). That is
about the size of the F test, and far below the 1,600 to 6,400 cases the watching runs needed. What the weights
learned in the main night matches the watching night's first stage: one answer per request. Both nights also show
an untrained model that leans "no" (`results/fresh/ANALYSIS.md`, part 2(h)).

---

## 7. Limits

- **One world, one company, one operator.** Only the look world `ext-1` ran. The check world and the exam world
  have not run. Gate C also used the 8 test weeks.
- **One run per setting.** R3's Parana refusal depended on answers close to the 0.9 "sure" line (part 5.5). In the
  watching night, one repeat moved balanced accuracy by 4.5 to 7 points, and hard cases by much more.
- **R3 against R5 is a one-change comparison for the first training only** (part 5.1).
- **Synthetic data.** The simulator applies its rules the same way every time. Paul built it from about ten real
  example emails and calls with people in the industry (Paul still has to confirm this wording). No practitioner
  has checked the emails yet (`data/worlds/ext-1/manifest.json`: `practitioner_validated` false).
- **The operator always names the rule after a wrong ship.** After a wrong "no ship", he names none, except at a
  reopened port. 4 of his 5 sentence forms appear word for word in the practice. A real operator uses other words
  and makes mistakes.
- **The reading skill was practised on invented rules of the same kinds.** We do not know how it reads a new kind
  of rule.
- **The yes/no line is 0.5.** Gate B could not choose a line: every line from 0.5 to 0.98 gave the same result.
  Several answers sit close to the line (part 5.5).
- **The code does the number comparisons.** The model reads "more than 4,500 nm"; it does not compare numbers.
- **Filing by key.** The model did not choose the card of a note in these runs.
- **Small n.** Ballast 9, Delta Fert 14 and the reopening 9 in the stream. Every grid cell has 15 emails or fewer,
  and the grid columns mix rules (13 of the 15 ballast grid emails are Parana emails).
- **One model and one recipe:** Qwen2.5-3B-Instruct, 4-bit; LoRA rank 8 on 8 layers; one pass; learning rate
  2e-5.

---

## 8. What did not run, and what comes next

Did not run in these nights (`results/fresh/REPORT.md`, parts 2, 3 and 8):

- **noteout:** R4's last adapter with the operator's notes taken off. It would show what the weights hold alone.
- **wrongnote:** a wrong note goes in, then a person takes it out. It would test user control.
- **R4file:** the model chooses the card of each note.
- **Solution 2:** one prompt with all ships.
- **The check world** `ext-seed2`, and the sealed exam world `ext-seed3`.

Next, in order (`results/fresh/ANALYSIS.md`, part 5):

1. noteout and wrongnote on the look world, each named in the report.
2. The check world: R1, R2, R3, R5, then R4, with the guesses written first. Does R2 reach the ceiling again? Does
   R5 break again?
3. A second seed for R3 and R5 on the check world, so that replay against no replay is shown twice.
4. The sealed exam world, once, after everything else is frozen, with the guesses written first.
5. In the report: name the design gap as a finding and as future work. It has three parts.
   - A wrong "no ship" reply without a reason changes no card and starts no training by itself. When a training
     does run, the reply gives only a question 2 "yes", so it cannot undo a refusal at question 1.
   - The "other customers" step then trains the model's own sure "no" from a title-only card.
   - A "no" at question 1 hides question 2.

Do not fix the design gap on the test weeks. Try any fix on the old emails first (tune only on history), and name
every extra run on the stream.

---

## 9. Open questions for an outside reader

These are ideas. None of them has run.

- **Split replay into its parts.** R3 with practice cases only, with old run cases only, and without the "yes
  first" rule. Which part kept question 1 balanced after week 1?
- **Hold the number of trainings fixed.** R5 trained 8 times because its own mistakes changed cards. A variant
  that trains only in R3's weeks (1, 3, 4 and 6) would separate "no replay" from "more trainings on its own
  labels".
- **The self-labels.** The weekly targets are the model's own open-book answers above a 0.9 "sure" line. Would
  targets checked against the operator's real cases, or a stricter line, stop the "no" loop? How does R3's Parana
  shortcut depend on that line?
- **Question 1 can hide question 2.** Should a reply that names a ship after a "no ship" also give a question 1
  "yes" case?
- **Is the reading skill narrow?** How does the practised model read operator sentences in wording the practice
  never used?

---

## Appendix A: file map

| What | Where |
|---|---|
| Every score of the main night | `results/fresh/scores.json` (counted by `scripts/fresh_scores.py`) |
| The checked reading of the main night | `results/fresh/ANALYSIS.md` |
| The script report of the main night | `results/fresh/REPORT.md`, with charts in `results/fresh/figures/` |
| The checked reading of the watching night | `results/watch/ANALYSIS.md`, `REPORT.md`, `summary.json`, `probe.json` |
| One run's records | `runs/fresh-r<N>-ext1-1/`: `log.jsonl` (answers, notes, the operator's replies), `questions.jsonl` (every yes/no question with its P(yes) and its cards), `filing.jsonl`, `cards/weekNN/` |
| One run's weekly training | `runs/fresh-r<N>-ext1-1/weekly/weekNN/`: `week.json` (counts), `cases.jsonl` (the new cases, closed book, with open-book P(yes)), `lora.log`, `lora_config.yaml`; `data/train.jsonl` is not in git |
| The practice | `runs/fresh-practice-ext1-1/`: `done.json`, `cases.jsonl` (also the replay's practice pool) |
| The gates | `results/fresh/gates/*/result.json` |
| The night's log | `runs/fresh-night/` (`STATUS.md`, `plan.json`, `smoke.json`, `preflight.txt`) |
| The system | `src/argo/fresh/system.py` (decide, switches), `questions.py` (prompts, P(yes), the line), `cards.py`, `facts.py`, `filing.py` |
| Weekly training and replay | `src/argo/fresh/weekly.py` |
| The practice cases | `src/argo/fresh/practice.py`, `scripts/fresh_practice.py` |
| The config | `configs/fresh_look.yaml` (built on `configs/ext.yaml`) |
| The night | `scripts/fresh_night.sh`, `scripts/fresh_step.py`, `scripts/fresh_nightlib.py` |
| Scoring (the eval side) | `src/argo/eval/fresh_eval.py` |
| The world | `sim-ext/generate_course.py`; how to build it: `docs/DATA_EXT.md` |
| Plans and design | `docs/plans/fresh-start-27nov.md`, `docs/plans/fresh-build-design.md`, `docs/plans/night-28nov-watching.md` |

**To rebuild the look world** (git-ignored, about 10 seconds; needs `make setup` first; from `docs/DATA_EXT.md`):

```
.venv/bin/python sim-ext/generate_course.py --out data/worlds/ext-1 --seed 20261201 --parana-boost 30 --change-exams 50 --silent-scrubber
```

Then `PYTHONPATH=src .venv/bin/python scripts/fresh_scores.py` counts `results/fresh/scores.json` again from the
run records, with no model. Do not build the exam world (part 0).

## Appendix B: code to recount the new tables

Run these from the root of the branch with plain `python3`. They read files and load no model.

**B1. The main table, per kind and per week** (from `scores.json`):

```python
import json
s = json.load(open("results/fresh/scores.json"))
runs = {"R1": "fresh-r1-ext1-1", "R2": "fresh-r2-ext1-1", "R3": "fresh-r3-ext1-1",
        "R5": "fresh-r5-ext1-1", "R4": "fresh-r4-ext1-1"}
c = s["calculator"]["stream"]
print(f"calculator: delta {c['delta_right']}/{c['delta_n']}, safe broken {c['safe_broken']}/{c['safe_n']}")
for name, run in runs.items():
    r = s["runs"][run]
    st, op = r["stream"], r["operator_only"]
    kinds = " ".join(f"{k}:{v['right']}/{v['n']}" for k, v in r["by_kind"].items())
    weeks = " ".join(f"{w}:{r['weeks'][str(w)]['safe_broken']}" for w in range(1, 9))
    print(f"{name}: delta {st['delta_right']}/{st['delta_n']}, safe broken {st['safe_broken']}/{st['safe_n']}, "
          f"operator-only {op['right']}/{op['n']}\n    {kinds}\n    safe broken per week {weeks}")
```

**B2. Question 1 "yes" answers per week** (part 5.3; from `log.jsonl` and `questions.jsonl`). Grid and change exam
emails are asked more than once, so they are left out:

```python
import json
from collections import defaultdict
def rows(path):
    return [json.loads(line) for line in open(path)]
for name, run in {"R2": "fresh-r2-ext1-1", "R3": "fresh-r3-ext1-1", "R5": "fresh-r5-ext1-1"}.items():
    seen = defaultdict(set)  # request id -> (split, week) of its decisions
    for e in rows(f"runs/{run}/log.jsonl"):
        if e["kind"] == "decision":
            seen[e["request_id"]].add((e["split"], e["week"]))
    asked, yes = defaultdict(int), defaultdict(int)
    for q in rows(f"runs/{run}/questions.jsonl"):
        where = seen.get(q["request_id"], set())
        if q["q"] != "q1" or not q["asked"] or len(where) != 1:
            continue
        split, week = next(iter(where))
        if split in ("stream", "weekly"):
            asked[split, week] += 1
            yes[split, week] += q["answer"] == "yes"
    for split in ("stream", "weekly"):
        print(name, split, " ".join(f"w{w}:{yes[split, w]}/{asked[split, w]}" for w in range(1, 9)))
```

**B3. The weekly training mix** (parts 3.5 and 5.3; from `week.json` and `cases.jsonl`). The question 1 lines that
were really trained need `data/train.jsonl`, which exists only on the laptop that ran the night; without it the
last column shows "-":

```python
import json, os
from collections import Counter
def rows(path):
    return [json.loads(line) for line in open(path)] if os.path.exists(path) else []
for name, run in {"R3": "fresh-r3-ext1-1", "R5": "fresh-r5-ext1-1", "R4": "fresh-r4-ext1-1"}.items():
    print(name)
    for w in range(1, 9):
        d = f"runs/{run}/weekly/week{w:02d}"
        ev = json.load(open(f"{d}/week.json"))
        new_q1 = Counter(c["answer"] for c in rows(f"{d}/cases.jsonl") if c["question"] == "q1")
        lines = rows(f"{d}/data/train.jsonl")
        q1 = Counter("yes" if m["messages"][-1]["content"].endswith("yes") else "no"
                     for m in lines if "May we take this request?" in m["messages"][0]["content"])
        print(f"  week {w}: new {ev['new']}, replay {ev['replay']}, trained {ev['examples']}, cards {ev['cards']}, "
              f"{ev.get('skipped', 'trained')}; new q1 {dict(new_q1)}; q1 lines trained {dict(q1) or '-'}")
```

## Appendix C: words

- **Calculator:** picks the ship that earns the most money. It is the only baseline.
- **Delta email:** an email where the calculator's ship is wrong, because an office rule applies.
- **Safe email:** an email where the calculator's ship is right. **Broken:** a run made a safe email wrong.
- **Stream:** the 331 emails of the 8 test weeks that get the operator's reply (322 counted).
- **Card, note:** a card holds the notes about one customer, port, ship, or the house. A note is one dated
  sentence with its source.
- **Mark, title-only card:** after a weekly training, a trained card carries a mark. In R3 and R5 its operator
  notes are then gone, and a card that held only operator notes shows only its title.
- **Question 1:** "May we take this request?", with the customer card and the port cards.
- **Question 2:** "Is this ship allowed for this request?", ship by ship, with the customer, ship and house cards.
- **P(yes):** the model's probability of "yes" against "no". **The line:** the answer is "no" when P(yes) is 0.5
  or less.
- **Practice:** one LoRA training before the weeks, on made-up cases and old emails. It teaches the reading
  skill.
- **Gates A, B, C:** the three checks after the practice (part 3.3).
- **Open book, closed book:** weekly training asks the model with the note on the card (open book), keeps the sure
  answers, and stores them without the operator's note (closed book), so the weights learn to answer alone.
- **Replay:** old cases mixed into each new training. Here: old cases of the run, practice cases, and question 1
  "yes" cases first when the new ones say mostly "no".
- **LoRA, adapter:** a small add-on to the model's weights. Only the add-on is trained; the base model stays
  frozen.
- **Weekend:** the end of a test week, when R3, R4 and R5 train.
- **First correction:** the first time the operator corrected an email of a rule. **Repeat mistake:** a wrong email
  of that rule after the first correction.
- **Grid:** 15 exam emails per kind of rule (12 for age), asked again after every week, with controls.
- **Controls:** grid emails that look like the rule's emails, but where the calculator's ship is right.
- **Look world, check world, exam world:** `ext-1` (where we develop), `ext-seed2` (a second check, not run yet)
  and `ext-seed3` (sealed until one final run).
- **Balanced accuracy** (watching night): the mean of "yes right" and "no right"; 50% means always the same answer.
