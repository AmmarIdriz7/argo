# The structure around the model (27 Nov)

Branch `d/overnight-3b`. Written 27 Nov by Claude, for the working session at 10:30. It puts two lists together:
the team's five points of 26 Nov and the professor's feedback (`docs/tuesday/professor-feedback.md`, F1 to F12).
The plan they belong to is `docs/plans/delta-plan.md`. The night before is in `docs/plans/night-25nov.md`.

## In short

- The night showed: the model follows a note only sometimes, and it cannot check a number in a note. So the work
  of today is not on the model. It is on what stands around it: the data split, the notebook, what reaches the
  decision, and the reports that say where an email is lost.
- **The notebook now learns rules by itself, and plain code applies them.** New system `V4a-rules`. Without a model
  it gets 98.5 of 100 on all test emails of the look world (calculator 69.8) and 99.4 on a world it has never seen
  (calculator 76.6). No hand notes. It needed 5 corrections in 8 weeks; the calculator gets 100.
- **The exam world exists and is sealed.** Nobody has opened it.
- **A new report, the funnel,** says for every delta email where it is lost: could Argo know, was the rule in the
  notebook, did it reach the decision, was the answer right.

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
| 2. Retrieval from the notebook | F4 | The funnel report (`scripts/funnel.py`, `results/funnel_ext1.md`). Notes that code has checked are no longer shown to the model. | Old notebook with the trained model (try 4), stream: could know 98, in the notebook 59, reached the decision 57, right 12. So retrieval loses 2 emails; the writer loses 39 and the model 45. |
| 3. Train and dev are not like the test | F7, F8 | The same report has the splits side by side. | Delta share: train 19% (136 of 727), dev 16% (26 of 166), test 36% (100 of 277 emails with a table). Train has only 3 kinds of delta (ballast 104, age 23, closed port 9). Parana, blocked customer, the named ship and EU carbon are 0 in train. |
| 4. The prompt and the cut at 240 characters | | The funnel counts cut lines per run. Learned rules are short sentences (about 100 characters). | Old notebook with the trained model (try 4): 78 of 1,030 prompt lines cut (stream). The limit is `LINE_CHARS = 240` in `src/argo/models/system_notebook.py`. |
| 5a. A new rule shows for the first time | F5 | The funnel marks "could not know": the rule is written nowhere and no earlier email shows it. | 2 of 100 delta emails (stream), 3 of 243 just after a change. Nobody can get these. |
| 5b. Feedback that gives no reason | F4, F5 | The rule learner. | The Parana replies give no reason in 28 of 28 cases. The learner writes the rule after 2 of them and then gets 26 of 28. |
| (not on the list) Look at the delta, explain why it is hard | F2, F10 | The funnel and its table per kind of rule. The delta list for reading by hand is still on the branch `wip/night-25nov-unreviewed`, not reviewed. | |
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
- Old filter without a model has safe 100; with the trained model (try 4) 90.9. So the safe emails that broke before were
  broken by the model reading notes, not by the code.
- Guesses (`docs/writeup/PREDICTIONS_NIGHT3.md`, parts 4 to 6): each written before its run. On the look world the
  hand notes in code and the learned rules came in above my ranges (98.5 against 84 to 93 and 88 to 96); the old
  filter without a model inside. On ext-seed2: safe and both "just after a change" numbers inside; all test emails
  and the delta just above (99.4 against 95 to 99; 97 per 100 against 85 to 96).

## What we must say honestly

- **There is no model in these runs.** The first row of the cleaned table is the answer. What the model adds or
  breaks on top is not measured yet (4 runs, about 55 minutes, see below).
- **The kinds of rule the learner can find were chosen after looking at ext-1:** a test on the scrubber column, the
  ship, the build year or the ballast distance. ext-seed2 and the exam world have the same company and the same
  rules. So they test new emails, not new kinds of rules. A rule of another kind (for example "this customer only
  takes a ship that is open in Europe") would not be found.
- The EU carbon cost is not solved: 0 of 2 on the stream, 0 of 49 just after a change. It changes the money, so it
  belongs in the calculator, or the model must do it.
- The first email of a new rule cannot be known (5a). We report those apart.
- All of this is on worlds we generated. The same author wrote the generator and the learner.

## Decisions for the session (suggestion first)

| # | Question | Suggestion |
|---|---|---|
| H1 | Is "the notebook learns rules, code applies them" our main system? On 23 Nov we said the talk shows no "simple code" version, because the course is about context and weights. | Yes, with this framing: the learning is in the notebook (context). Code only applies notes, like a calculator. Show the old notebook, the hand notes and the learned rules side by side. Ammar decides. |
| H2 | What is the model's job now? | Measure first: `V4a-rules` and the hand notes in code, each with try 5 and try 8 as the ranker (4 runs). If the model breaks nothing, it stays as the ranker and reads the notes code cannot check. If it breaks safe emails, the paper says so. |
| H3 | A harder test for the learner: a world with rules of a kind it has not seen. | Build it with the generator (step 5 of the delta plan): another customer with a scrubber rule, another port closed, and one rule of a new kind. Claude builds, Paul checks that it looks like real business. |
| H4 | EU carbon cost. | Put it into the calculator from the memo's formula, as its own marked version. Or leave it as the one thing the model must do. |
| H5 | Which systems run on the exam world (Sun 29 Nov)? | Calculator, B4, trained model, old notebook + model, `V4a-rules` without a model, `V4a-rules` with the model. One run each, guesses first. |

## How to run it (no model, about 1 second each)

```bash
PYTHONPATH=src .venv/bin/python scripts/no_model_run.py --system V4a-rules --config configs/ext_r.yaml --run-id <new id>
PYTHONPATH=src .venv/bin/python scripts/delta_scores.py                 # results/delta_scores_ext1.md
PYTHONPATH=src .venv/bin/python scripts/funnel.py                       # results/funnel_ext1.md
PYTHONPATH=src .venv/bin/python scripts/funnel.py --prefix seed2        # results/funnel_seed2.md
```

Code: `src/argo/context/rule_learner.py`, `src/argo/models/system_rules.py`, `src/argo/models/system_filter.py`,
`src/argo/eval/funnel.py`, `src/argo/sim/course.py` (the seal). Tests: `make check`, 445 pass.
