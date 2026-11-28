# The structure around the model (27 Nov)

Branch `d/overnight-3b`. Written 27 Nov by Claude, for the working session at 10:30. It puts two lists together:
the team's five points of 26 Nov and the professor's feedback (`docs/tuesday/professor-feedback.md`, F1 to F12).
The plan they belong to is `docs/plans/delta-plan.md`. The night before is in `docs/plans/night-25nov.md`.

## In short

- The night showed: the model follows a note only sometimes, and it cannot check a number in a note. So the work
  of today is not on the model. It is on what stands around it: the data split, the notebook, what reaches the
  decision, and the reports that say where an email is lost.
- **Read this first (27 Nov, afternoon):** Ammar decided that the runs below, where code applies the notes, are
  not our main system. They are a reference line: what a model that used its notes perfectly would get. The main
  system must use the model and continual-learning methods (decision H1).
- **The notebook now learns rules by itself, and plain code applies them.** New system `V4a-rules`. Without a model
  it gets 98.5 of 100 on all test emails of the look world (calculator 69.8) and 99.4 on a world it has never seen
  (calculator 76.6). No hand notes. It needed 5 corrections in 8 weeks; the calculator gets 100.
- **It is at the limit of what the public data allows.** Public data is enough for 96 of the 100 delta emails: 2
  show a rule for the first time, and 2 need the EU carbon cost, a number that is not in the ship table. `V4a-rules`
  gets 95 of the 96. Just after a change it gets 183 of 184. Every other miss there is the EU carbon cost (56 emails).
- **The exam world exists and is sealed.** Nobody has opened it.
- **A new report, the funnel,** says for every delta email where it is lost: could Argo know, does the table have
  the numbers, was the rule in the notebook, did it reach the decision, was the answer right.
- **The delta list is ready for reading by hand:** `docs/DELTA_LOOK.md`, with 10 emails each for Paul and Anton.

The delta = the emails where the calculator picks the wrong ship. Safe = the other emails.

## The picture

```
email + ship table
      |
the notebook  <-- written by: news and memos (librarian), the handbook's rule sentences,
      |                       and the rule learner (the operator's choices)
code checks every note it can   (closed port, blocked customer -> no ship;
      |                          scrubber, age, ballast limit, a named ship -> row out)
the cleaned table + the notes code cannot check
      |
the model ranks        (in today's runs: no model, the first row that is left)
      |
the operator answers  --> evidence for the rule learner --> the notebook
```

How the rule learner works (`src/argo/context/rule_learner.py`): the table is sorted by money. When the operator
takes ship C, he has refused every row above C. A refused row that no note explains means a rule is missing. The
learner keeps simple candidate rules, each a test on one column of the table (scrubber, the ship, the build year
per customer; the ballast distance for everyone). After 2 emails that agree it writes the rule into the notebook
as a sentence, for example "Parana Grains takes no scrubber ships". If the operator gives a reason, it is used
("Not the Trader for ..." makes the rule after 1 email). When the operator takes a ship that a rule would remove,
that rule is dropped again.

## The team's five points and the professor's points

| Team's point | Professor | What exists now | The number |
|---|---|---|---|
| 1. A clear split of train, dev and test | F1 | History train = training. History dev = picking the model. ext-1 = the look world, where we build. ext-seed2 = a check on a world we did not build on. **ext-seed3 = the exam, sealed** (`configs/exam.yaml`; loading it fails without `scripts/run.py --final`; every opening is logged in `runs/exam_opens.log`). | Validator passed, 181,310 checks. Opened 0 times. |
| 2. Retrieval from the notebook | F4 | The funnel report (`scripts/funnel.py`, `results/funnel_ext1.md`). Notes that code has checked are no longer shown to the model. | Old notebook with the trained model (try 4), stream: could know 98, the table has the numbers 96, in the notebook 59, reached the decision 57, right 12. So retrieval loses 2 emails; the writer loses 37 and the model 45. |
| 3. Train and dev are not like the test | F7, F8 | The same report has the splits side by side. | Delta share: train 19% (136 of 727), dev 16% (26 of 166), test 36% (100 of 277 emails with a table). Train has only 3 kinds of delta (ballast 104, age 23, closed port 9). Parana, blocked customer, the named ship and EU carbon are 0 in train. |
| 4. The prompt and the cut at 240 characters | | The funnel counts cut lines per run. In `V4a-rules` only two documents are longer than 240 characters and get cut: the EU carbon memo (298) and the note about the Lindqvist ships (315). Learned rules are short (about 100 characters). New 27 Nov: a note code has dealt with does not reach the prompt at all: a rule about another customer, news of a port that is not on this voyage, the examples behind a learned rule. Before, "Maghreb Milling: do not offer Elbe Trader" stood in the prompt of 596 emails of other customers. | Old notebook with the trained model (try 4): 78 of 1,030 prompt lines cut (stream). `V4a-rules`: 3,089 notebook lines reach the prompt where 5,546 did (all 1,718 emails of a run); the answers without a model are the same. The limit is `LINE_CHARS = 240` in `src/argo/models/system_notebook.py`. |
| 5a. A new rule shows for the first time | F5 | The funnel marks "could not know": the rule is written nowhere and no earlier email shows it. | 2 of 100 delta emails (stream), 3 of 243 just after a change. Nobody can get these. |
| 5b. Feedback that gives no reason | F4, F5 | The rule learner. | The Parana replies give no reason in 28 of 28 cases. The learner writes the rule after 2 of them and then gets 26 of 28. |
| (not on the list) The rule is known, but its number is not public | F10 | The funnel stage "the table has the numbers". The EU carbon memo gives a formula on the fuel a ship burns; the ship table has no fuel column. | The EU carbon cost decides 2 of 100 delta emails (stream) and 56 of 243 just after a change. No system can work these out; B4 reads the hidden cost. |
| (not on the list) Look at the delta, explain why it is hard | F2, F10 | The funnel and its table per kind of rule. The delta list: `docs/DELTA_LOOK.md` (every delta email with its five tags, which run gets which kind right, 3 to 5 example emails per kind). `scripts/delta_look.py --show <id>` prints one email without the reason, for reading by hand. Reviewed 27 Nov and taken over from the branch `wip/night-25nov-unreviewed`. | Its counts match the funnel (100 and 243 delta emails, the same 7 kinds). Paul and Anton have 10 emails each on the list. |
| (not on the list) Train on the delta | F6, F7, F9 | Done in the night: T1 and T2. | Did not help: 50.8 and 33.2 on all test emails. |

## The numbers

No model in the three runs marked "code". Right answers per 100. In brackets: delta emails right of all delta emails.

| | Look world: all test emails | Delta | Safe | Just after a change | Unseen world ext-seed2: all | Delta | Safe | Just after a change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Calculator | 69.8 | 0 of 100 | 100 | 59.5 | 76.6 | 0 of 72 | 100 | 59.8 |
| Trained model (try 5) | 69.5 | 1 | 99.1 | 59.5 | 75.0 | 0 | 97.9 | 58.7 |
| Old notebook + trained model (try 4) | 64.4 | 12 | 87.0 | 58.5 | 72.4 | 15 | 88.1 | 56.7 |
| Old notebook + old filter + trained model (try 4) | 81.3 | 59 | 90.9 | 75.3 | 80.5 | 33 | 91.1 | 72.7 |
| Hand notes + trained model (try 5, night) | 76.1 | 24 | 98.7 | 63.3 | | | | |
| Limit: every written rule in code (B4) | 87.0 | 57 | 100 | 87.2 | 86.7 | 31 | 100 | 85.8 |
| Hand notes, code applies them (code) | 98.5 | 95 | 100 | 89.8 | | | | |
| Old notebook + old filter (code) | 87.6 | 59 | 100 | 79.2 | | | | |
| **Learned rules, `V4a-rules` (code)** | **98.5** | **95** | **100** | **90.0** | **99.4** | **70 of 72** | **100** | **90.3** |

- Against B4 the learned rules are +11.5 points on the look world (95% range +7.9 to +15.4) and +12.7 on ext-seed2
  (+9.1 to +16.6). Just after a change: +2.8 (−0.7 to +6.5) and +4.5 (+0.7 to +8.2).
- Against the hand notes in code: the same (0.0, range −0.9 to +0.9). So Argo's own notes are as good as the notes
  Claude wrote by hand after seeing the error analysis.
- What it learned on the look world, all by itself: the ballast limit (4,519 nm, from the old emails; the true rule
  is 4,500), "Maghreb Milling: do not offer Elbe Trader" (after 1 reply with a reason), "Parana Grains takes no
  scrubber ships" (after 2 replies with no reason). The age limit comes from the handbook, the closed port and the
  blocked customer from the news and the memo, as before.
- The 5 stream emails it misses: the first Maghreb email, the first 2 Parana emails, and the 2 EU carbon emails.
- Against what public data allows (`results/funnel_ext1.md`, `results/funnel_seed2.md`): the delta on the stream 95 of
  96, just after a change 183 of 184; on ext-seed2 70 of 71 and 183 of 185. The misses in reach are the second
  Parana email: its reply gives no reason, and the learner waits for 2 emails that agree.
- Old filter without a model has safe 100; with the trained model (try 4) 90.9. So the safe emails that broke before were
  broken by the model reading notes, not by the code.
- Guesses (`docs/writeup/PREDICTIONS_NIGHT3.md`, parts 4 to 6): each written before its run. On the look world the
  hand notes in code and the learned rules came in above my ranges (98.5 against 84 to 93 and 88 to 96); the old
  filter without a model inside. On ext-seed2: safe and both "just after a change" numbers inside; all test emails
  and the delta just above (99.4 against 95 to 99; 97 per 100 against 85 to 96).

## The model on top

Four runs on the test weeks: `V4a-rules` and the hand notes in code, each with try 5 and try 8 as the ranker. The
model gets the cleaned table and the notes code cannot check. Guesses: `docs/writeup/PREDICTIONS_NIGHT3.md`, part 7
(and part 4 for the hand notes). Queued 27 Nov 11:56 with `bash scripts/night3.sh`; each needs 5 GB of free memory
and about 13 minutes.

Not run yet. From 11:56 to 12:56 on 27 Nov the laptop never had more than 4.2 GB of free memory, so the runner
started none of the four (no run was stopped by the guard, so all four may still be started). They belong in the
night run of 27 to 28 Nov. The numbers go here when the runs are done.

## What we must say honestly

- **There is no model in these runs.** The first row of the cleaned table is the answer. What the model adds or
  breaks on top: see "The model on top" below.
- **The kinds of rule the learner can find were chosen after looking at ext-1:** a test on the scrubber column, the
  ship, the build year or the ballast distance. ext-seed2 and the exam world have the same company and the same
  rules. So they test new emails, not new kinds of rules. A rule of another kind (for example "this customer only
  takes a ship that is open in Europe") would not be found.
- The EU carbon cost is not solved, and it cannot be solved from public data. The memo gives the formula, but the
  fuel a ship burns on the voyage is not in the ship table. It decides 2 of the 5 misses on the stream and 56 of the
  60 misses just after a change (49 counted as EU carbon, 6 where the age limit removes line A first, 1 with the
  named ship). B4 gets them because it reads the hidden cost. This is decision H4.
- The first email of a new rule cannot be known (5a). We report those apart.
- All of this is on worlds we generated. The same author wrote the generator and the learner.

## Decisions for the session (suggestion first)

| # | Question | Suggestion |
|---|---|---|
| H1 | Is "the notebook learns rules, code applies them" our main system? On 23 Nov we said the talk shows no "simple code" version, because the course is about context and weights. | **Decided by Ammar, 27 Nov: no.** The main system must use the model and continual-learning methods; that is the point of the course. The runs where code applies the notes stay as a reference line only: what a model that used its notes perfectly would get. The model-first design is the check chain of `docs/plans/overnight-obey-fix.md` (the model checks one ship at a time against the notes), not built yet. |
| H2 | What is the model's job now? | Measure first: `V4a-rules` and the hand notes in code, each with try 5 and try 8 as the ranker (4 runs, see "The model on top"). If the model breaks nothing, it stays as the ranker and reads the notes code cannot check. If it breaks safe emails, the paper says so. |
| H3 | A harder test for the learner: a world with rules of a kind it has not seen. | Build it with the generator (step 5 of the delta plan): another customer with a scrubber rule, another port closed, and one rule of a new kind. Claude builds, Paul checks that it looks like real business. |
| H4 | EU carbon cost: its number is not in the public table, so no system can get these emails (2 on the stream, 56 just after a change). | (b) for now. (a) Add the column "EU carbon cost" to the ship table, as the first plan had it (it was left out because it is 0 before the memo and so shows the date of the change). Code then sorts by money minus this column once the memo is in the notebook: just after a change about 99.3 (596 of 600) where it is 90.0, the stream 99.1. It changes the public data and every prompt, so Paul must agree and the model runs are done again. (b) Leave it out and say the limit: "public data is enough for 184 of 243, we get 183". |
| H5 | Which systems run on the exam world (Sun 29 Nov)? | Calculator, B4, trained model, old notebook + model, `V4a-rules` without a model, `V4a-rules` with the model. One run each, guesses first. |

## How to run it (no model, about 1 second each)

```bash
PYTHONPATH=src .venv/bin/python scripts/no_model_run.py --system V4a-rules --config configs/ext_r.yaml --run-id <new id>
PYTHONPATH=src .venv/bin/python scripts/delta_scores.py                 # results/delta_scores_ext1.md
PYTHONPATH=src .venv/bin/python scripts/funnel.py                       # results/funnel_ext1.md
PYTHONPATH=src .venv/bin/python scripts/funnel.py --prefix seed2        # results/funnel_seed2.md
PYTHONPATH=src .venv/bin/python scripts/delta_look.py                   # docs/DELTA_LOOK.md, results/delta_look.jsonl
PYTHONPATH=src .venv/bin/python scripts/delta_look.py --show REQ-01479  # one delta email, to read it by hand
```

Code: `src/argo/context/rule_learner.py`, `src/argo/models/system_rules.py`, `src/argo/models/system_filter.py`,
`src/argo/eval/funnel.py`, `src/argo/sim/course.py` (the seal). Tests: `make check`, 460 pass.
