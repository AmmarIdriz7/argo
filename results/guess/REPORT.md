# F-R6 "guessed notes": learning from what the operator sent, not from what he said

29 Nov 2026. Branch `e/guess-notes`. Two runs on the stream of world ext-1. Every number below comes from a file named next to it. "n" is how many emails a number counts. A number with n below 20 is marked *too few to trust*.

## 1. The question

In run R2 the operator's reply always says the rule in words ("Port rule for Alexandria: the port is closed"). Argo puts that sentence on a card and gets 98.8% right. That is close to obvious: the operator does the hard part. A real operator often just sends a different answer and says nothing useful.

**F-R6 asks: can Argo learn from WHAT the operator sent, without ever reading what he SAID?**

Some words first:
- A **card** is one page of Argo's notebook: one card per customer, per port, per ship, and one card with the house rules.
- A **note** is one line on a card. The model reads the cards before it answers.
- A **correction** is a reply where the operator did not take Argo's answer and sent another ship, or "no ship".
- A **candidate** is a possible reason for a correction, written as a rule sentence.
- A **guessed note** is a candidate that Argo put on a card.

## 2. The design (src/argo/fresh/guess.py)

F-R6 is R2 with one change: `learn()` never reads the operator's message. It uses only: was the answer taken, which ship the operator sent (or "no ship"), the request (customer, ports), the plain facts of the ships (scrubber, age, distance to the load port, called "ballast"), and Argo's own answer. A test proves it. A reply whose message raises an error when read goes through `learn()` without error. A word that is only in the message appears in no note, no log file and no prompt (`tests/test_fresh_guess.py`).

1. **Candidates.** On a correction the code writes candidates from facts that differ. There are five kinds:
   - Argo offered a ship with a scrubber, the operator sent one without: "they do not accept ships with a scrubber" (customer card).
   - Argo offered an older ship: "they only take ships of N years or younger", N = age of Argo's ship minus 1 (customer card).
   - Argo offered a ship further away: "we do not ballast more than L nm", L = 100 nm below Argo's ship (house card).
   - The operator sent no ship: "the port is closed" for the load port and each discharge port (port cards), and "we do not quote their cargoes" (customer card), plus the three ship rules when they rule out every ship in the table.
   - Argo said "no ship" but the operator sent a ship (a **reopening**): no new candidate.

   **These five kinds are our assumption.** They are the kinds of rules the industry calls told us about, and they are also exactly the kinds of rules in this world. That is a strong hint we gave Argo.
2. **The model picks.** For each candidate the model gets one yes/no question: "Argo offered X, the operator sent Y instead (the facts of both). Could this rule be the reason?" We read P(yes), the model's probability of "yes". The best candidate goes on its card (`fresh.guess.keep: 1` in `configs/fresh_guess.yaml`). Every candidate and its P(yes) is written to `guesses.jsonl` in the run folder.
3. **The model reads a guessed note like any operator note.** No "maybe".
4. **Confirm or drop.** Every correction is kept as evidence on each card it gave a candidate for. When an answer that had a guessed note in view is corrected again, the guess is dropped. Argo then guesses that card again. It adds up the model's log P(yes) over all corrections kept for that card, and keeps the best candidate that the new reply does not break. On a reopening the guessed blocks on that customer and those ports are dropped and nothing new is added. A taken answer leaves every guess as it is (logged as a "confirm").

Everything else is the same as R2: the same model (Qwen2.5-3B-Instruct-4bit with the practice adapter of `results/fresh/chosen.json`), the same thresholds, the same world, tier, grid and splits, and the same start cards.

**Note on the start cards:** every system, R6 too, starts with the "old notes". These are the rules the operator wrote in the old emails before the 8 weeks: the age rule of Anatolia Steel and the house ballast limit of 4,500 nm. So R6 had to learn from the replies alone only the three new rules of the 8 weeks (Alexandria closed, Parana Grains no scrubber, Delta Fert blocked) and the reopening of Alexandria.

## 3. The runs (both named, none hidden)

| Run | What it is | Minutes | File |
|---|---|---|---|
| `fresh-r6-ext1-1` | First run. It had a bug: after a reopening it guessed the card again (against the design). | 10.1 | `runs/fresh-r6-ext1-1/done.json` |
| `fresh-r6-ext1-2` | The design as written (fix in commit 6bf9578, test `test_a_reopening_guesses_nothing_again`). **The main run.** | 9.8 | `runs/fresh-r6-ext1-2/done.json` |

Both ran through `scripts/fresh_step.py` and `scripts/guard.py` with the laptop's model lock. Peak memory was 3.5 and 3.57 GB (`runs/guess-night/guard.log`). There was no guard kill and no third run (see section 7).

## 4. The numbers

Right = delta emails right + safe emails not broken, as in `results/fresh/REPORT.md`. A **delta email** is one where the calculator's first ship is wrong. A **safe email** is one where it is right; "safe broken" means Argo changed a right answer into a wrong one. R6 was scored by `scripts/fresh_scores.py`, the same code that scored R2, into `results/guess/scores.json`. The other rows are from `results/fresh/scores.json`.

| System | Right of 322 | % | Delta right of 91 | Safe broken of 231 | Corrections in 8 weeks |
|---|---|---|---|---|---|
| Calculator | 231 | 71.7 | 0 | 0 | - |
| R1 (no learning) | 259 | 80.4 | 28 | 0 | 63 |
| R3 (weekly training) | 290 | 90.1 | 65 | 6 | 32 |
| **R6 run 2 (guessed notes, design as written)** | **298** | **92.5** | **76** | **9** | **24** |
| R6 run 1 (with the reopening bug) | 308 | 95.7 | 83 | 6 | 14 |
| R2 (operator states the rule) | 318 | 98.8 | 88 | 1 | 4 |

Corrections are counted from each run's `log.jsonl` (feedback rows with accepted = false); the counts are in `results/guess/summary.json`.

**Per week** (right of n, the same formula per week; every week has n of 33 or more):

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| n | 43 | 39 | 40 | 49 | 33 | 36 | 43 | 39 |
| Calculator | 34 | 32 | 31 | 26 | 23 | 30 | 29 | 26 |
| R1 | 41 | 32 | 33 | 32 | 25 | 34 | 33 | 29 |
| R3 | 41 | 39 | 35 | 38 | 28 | 32 | 39 | 38 |
| **R6 run 2** | **40** | **28** | **33** | **47** | **33** | **35** | **43** | **39** |
| R6 run 1 | 40 | 32 | 38 | 48 | 33 | 35 | 43 | 39 |
| R2 | 42 | 39 | 39 | 48 | 33 | 35 | 43 | 39 |

From week 4 on, R6 run 2 is as good as R2: it misses 3 of 200 emails in weeks 4 to 8, and R2 misses 2. Weeks 2 and 3 are where guessing costs: 18 emails wrong, against 1 in R2.

**By kind of rule** (delta emails right; file `results/guess/scores.json`, "by_kind"):

| Rule | n | R6 run 2 | R6 run 1 | R2 | R1 |
|---|---|---|---|---|---|
| Alexandria closed | 20 | 10 | 15 | 19 | 0 |
| Anatolia Steel age (old note) | 20 | 20 | 20 | 20 | 20 |
| Delta Fert blocked | 14, too few to trust | 14 | 13 | 13 | 0 |
| Parana Grains no scrubber | 28 | 24 | 26 | 27 | 0 |
| House ballast (old note) | 9, too few to trust | 8 | 9 | 9 | 8 |

**Before and after the first correction** of each rule (R6 run 2, "before_after"):
- Alexandria closed: 10 of 19 right after it (R2: 19 of 19), too few to trust.
- Parana Grains: 24 of 27 after it (R2: 27 of 27).
- Delta Fert: no correction on a Delta Fert delta email was needed at all, 14 of 14 (see example 5.3 for why), too few to trust.
- The reopening of Alexandria: 8 of 8 right after the first correction, too few to trust. At the end, all 67 change exams of Alexandria after the reopening are right ("let_go" change@end 67 of 67; R2 64 of 67).

**The guesses** (`results/guess/summary.json`, from `runs/fresh-r6-ext1-2/guesses.jsonl`):
- 24 corrections, 62 candidates, 13 first guesses, 1 re-guess, 12 drops, 57 confirms.
- First guesses by kind: "customer blocked" 10, "no scrubber" 2, "port closed" 1.
- A first guess is **right for its own email** when the operator's message of that same email states that rule (we read the messages here, in the analysis only): 3 of 13 (too few to trust).
- At the end of week 8 the cards hold 2 guessed notes, both right: "Delta Fert: we do not quote their cargoes" and "Parana Grains: they do not accept ships with a scrubber". The Alexandria closure was guessed and then dropped at the reopening, which is also right.
- Run 1: 14 corrections, 7 first guesses (6 "blocked", 1 "closed"), 2 right for their own email. At the end it held 3 guessed notes: 2 right and one wrong ("Atlas Cement only takes ships of 17 years or younger", put back by the bug).

## 5. Three worked examples (run 2, as it happened)

All from `runs/fresh-r6-ext1-2/guesses.jsonl`. The operator's real words are from the same run's `log.jsonl`. They were read here for the analysis; the system never saw them.

### 5.1 Parana Grains, no scrubber
1. **REQ-01609, week 3.** Argo offered AB-12. The operator sent no ship (every ship in the table had a scrubber). There were six candidates. P(yes): "we do not quote their cargoes" 1.0, "no scrubber" 0.999999, age 0.998812, the two ports about 0.9995, ballast 0.94. **Guess: blocked (wrong).**
2. **REQ-01616.** Argo said no ship, the operator sent LQ-05. This is a reopening: the block is dropped and nothing is added.
3. **REQ-01630.** Argo offered AB-12 (scrubber), the operator sent LQ-05 (no scrubber). Candidates: no scrubber 1.0, age 0.999256, ballast 0.78. **Guess: no scrubber (right).**
4. **REQ-01644.** A Parana email to Alexandria. The scrubber note was in view, and the operator sent no ship (because of Alexandria). So the right scrubber note was **dropped**. Guessing the card again gave "blocked" and "no scrubber" both a sum of log P(yes) of about -0.0000. "Blocked" won by a hair (wrong).
5. **REQ-01668.** A reopening drops the block. **REQ-01677, week 4:** "no scrubber" is guessed again (P 1.0) and stays to the end. 24 of 28 Parana emails were right; R2 got 27 of 28 with 1 correction.

### 5.2 Alexandria, closed, then reopened
1. **REQ-01531, week 1.** Cerrado Agro, Santos to Alexandria. Argo offered AB-07, the operator sent no ship. P(yes): "Cerrado Agro blocked" 0.999999, "Santos closed" 0.9998, "Alexandria closed" 0.999481, age 0.998793, ballast 0.42. **Guess: Cerrado Agro blocked (wrong).** Cerrado's next email (REQ-01540) was a safe email: Argo said no ship, the operator sent a ship, and the block was dropped.
2. The same thing happened 8 more times (REQ-01536, 01550, 01567, 01573, 01577, 01579, 01597, 01638). Each time the operator sent no ship because of Alexandria, and each time the model liked "this customer is blocked" a little more than "Alexandria is closed".
3. **REQ-01644, week 3, the 10th Alexandria correction.** The customer card was being guessed again in the same step, so it was left out of the new guess. The best remaining candidate was "Alexandria closed". **Right, by exclusion.**
4. **REQ-01811, week 6.** Argo said no ship, the operator sent LQ-04 (the port had reopened). The closure was dropped. After that, 8 of 8 Alexandria emails were right (too few to trust), and all 67 change exams were right at the end.

R2 needed 1 correction for the closure (REQ-01531) and 1 for the reopening (REQ-01811). R6 run 2 needed 10 and 1.

### 5.3 Delta Fert, blocked
1. **REQ-01536, week 1.** Delta Fert to Alexandria. The operator sent no ship because of **Alexandria**. P(yes): "Delta Fert blocked" 1.0, the ports 0.9999. **Guess: Delta Fert blocked (the wrong reason at that time).**
2. **REQ-01554, week 2.** Argo said no ship, the operator sent AB-01. The guess was dropped, and one safe email was broken.
3. **REQ-01579, week 2.** Again Alexandria, and again "Delta Fert blocked" is guessed. This time no Delta Fert email broke it before week 4, when Delta Fert really becomes blocked (R2's first Delta Fert correction is REQ-01685).
4. From then on the note is right: 14 of 14 Delta Fert emails right (too few to trust). **That is luck**: the guess was a wrong reason in week 2 that became true in week 4.

## 6. What failed
1. **The model cannot tell the candidates apart.** In the "no ship" cases, 41 of the 46 candidates that are not ballast rules got P(yes) of 0.99 or more (run 2, `guesses.jsonl`). The question "could this rule be the reason?" is true for every rule that leads to "no ship", and the model says yes to all of them. Choosing between 0.9995 and 0.999999 is noise. "This customer is blocked" won 10 of the 13 first guesses. The guess question was never in the practice training: the adapter learned only Q1, Q2 and the filing question.
2. **One rule that explains many corrections does not win.** Alexandria was a candidate in 10 corrections in a row. The first guess looks only at the one correction in hand. A sum of log P(yes) cannot reward repeated support when every P(yes) is close to 1.
3. **"In view" is too wide.** A guessed note that was shown but did not cause the wrong answer is dropped too (the right Parana scrubber note at REQ-01644).
4. **Cost.** 24 corrections against R2's 4, and 9 safe emails broken against 1. Each wrong "blocked" guess costs at least one safe email of that customer before it is dropped.
5. **Run 1 had a bug** (it guessed the card again after a reopening). The bug happened to break the "blocked" loop at Alexandria earlier (REQ-01573 instead of REQ-01644). So run 1 scored higher (95.7%) than the design as written (92.5%). Run 2 is the main number because it is the design; run 1's higher number is luck from a bug.

What worked: dropping. Every wrong block was dropped at the next email of that customer or port. At the end of the 8 weeks the cards hold only right guessed notes. The reopening was handled at the first chance, as in R2.

## 7. Why there was no third run
A third run would have had to change how the pick works (for example: prefer the rule that explains the most stored corrections). That is a new design, chosen after looking at the stream. It would be tuning on the stream, so we did not run it. See section 9.

## 8. Limits
- **The candidate vocabulary is ours.** The five kinds are exactly the kinds of rules in this world. A real operator has more kinds, and with an open vocabulary the guessing would be harder.
- **The old rules came from the operator's words.** The age and ballast rules were on the cards from the start (the old notes, the same in every system). R6 learned only the three new rules and the reopening from replies.
- **One run per setting, one synthetic world, one 3B model.** The model was never trained on the guess question.
- Ties among P(yes) values near 1 decide a lot. A different model or adapter could order them differently.

## 9. To decide (for a person)
1. Is R6 worth more work? Any option must be tuned on history only, never on the stream. Options: train the guess question in the practice round (made-up corrections with a known reason); ask one question with all candidates and let the model choose one; or let the same reason seen in several corrections count more.
2. Should "in view" mean only the guessed notes that could have caused the wrong answer?
3. Which R6 number goes on a slide? We suggest run 2, 92.5%, with the sentence: "learns from replies alone, between weekly training (90.1%) and stated rules (98.8%), but needs 6 times as many corrections as R2".

## Files
- Code: `src/argo/fresh/guess.py`; the F-R6 switch in `src/argo/fresh/system.py`; config `configs/fresh_guess.yaml`.
- Tests: `tests/test_fresh_guess.py` (15 tests, hand-computed).
- Plan: `docs/plans/guess-notes-29nov.md`.
- Runs: `runs/fresh-r6-ext1-1/`, `runs/fresh-r6-ext1-2/` (log.jsonl, guesses.jsonl, questions.jsonl, cards/).
- Scores: `results/guess/scores.json` (scripts/fresh_scores.py). Summary: `results/guess/summary.json` (scripts/guess_analysis.py).
