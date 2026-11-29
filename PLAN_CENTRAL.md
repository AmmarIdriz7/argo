# The one thing: Argo should never make the same mistake twice

28 Nov 2026, 21:45. Written by Claude (Opus 5.5) for Ammar. It answers the open question in
`STATUS_28NOV_EVENING.md`, section 8. It was a proposal on 28 Nov; it was built and ran in the night.

> **Results, 29 Nov 05:00 to 06:46 (the real model; all data synthetic).** Look world ext-1, 91 delta and 231 safe
> emails, only the operator teaches. R1 frozen 28 of 91 delta right, 0 of 231 safe broken; **R2 notes 88 of 91,
> 1 broken** (the ceiling of section 4: only the first email of each new rule is wrong); R3 weights with replay
> 65 of 91, 6 broken; R5 without replay 51 of 91, 43 broken, and the age rule forgotten (0 of 12 at the end);
> R4 both 88 of 91, 1 broken. Source: `~/argo-brain2/results/fresh/REPORT.md`; the checked analysis:
> `~/argo-brain2/results/fresh/ANALYSIS.md`. The test of section 11 ran as the watching night:
> `~/argo-brain2/results/watch/ANALYSIS.md`. The morning status: `STATUS_29NOV_MORNING.md`.

Words: the **calculator** picks the ship that earns the most money. A **delta email** is one where the calculator is
wrong, because an office rule applies. A **safe email** is one where the calculator is right. A **card** holds the
notes about one customer, one port or one ship; one more card holds the house rules. The **weights** are the numbers
inside the model; we train a small add-on to them (LoRA). **Replay** means: when we train on new cases, we mix old
cases in, so the model does not forget. A **repeat mistake** is an email that Argo gets wrong although the operator
has already explained that rule once.

## 1. The one thing

Argo makes a mistake. The operator corrects it and says why. Does Argo make the same mistake again?

We keep the lesson in one place and compare: nowhere, a note on a card (at once), or the weights (trained at the
weekend, with or without replay). Everything else stays the same.

**The question:** where should a deployed assistant keep what its operator teaches it: in notes or in its weights?
This is the question of our proposal, so there is no change of question to explain.

## 2. Why this one

- **It is continual learning in the course's sense.** The system learns after deployment, from feedback. The weights
  change during the 8 weeks, and forgetting and replay are part of the main test. This answers the critique of
  28 Nov (`STATUS_28NOV_EVENING.md`, section 6).
- **One teacher.** During the 8 weeks Argo learns only from the operator. News and memos of those weeks are not
  given to Argo. So three new rules and one reopening are learned from corrections, not only Parana.
- **Simple.** "Does it make the same mistake twice?" needs no slide to explain.
- **Mostly built.** Runs R1, R2, R3 and R5 of the plan of 27 Nov are in the code and ran in the dry run with a fake
  model (`results/fresh-dry/`, commit `30d2dfe`). The scores already count repeat mistakes and "right before and
  after the first correction" (`scripts/fresh_scores.py`, `before_after` and `repeat_counts`).
- **A negative result is still clean.** If the weights learn nothing, we can show it and explain why. The assignment
  says such results are welcome when they are analysed.

## 3. The four runs

| Run | Where a correction goes | Course word |
|---|---|---|
| R1 Frozen | nowhere | a version without adaptation |
| R2 Notes | on its card, at once | context memory |
| R3 Weights | into the weights at the weekend, old cases mixed in; not kept on a card | parameter memory, replay |
| R5 Weights, no replay | the same, without old cases | catastrophic forgetting |
| R4 Both (only if there is time) | on the card and into the weights | both memories |

The calculator is the bar. The same for every run: the look world ext-1, one adapter (trained once, before the
weeks, on made-up practice and old emails), the same cards at the start (the old rules, from the operator's reasons
in the old emails), the same thresholds (one gate B), the same operator.

## 4. What we measure

Look world ext-1, 8 test weeks, 322 counted emails: 231 safe, 91 delta. EU carbon and the named-ship rule are out.

| Question | Emails | n | Best possible |
|---|---|---|---|
| Does it learn? Repeat mistakes on the 3 new rules: Alexandria closed (from week 1), Parana takes no scrubber ships (first email in week 3), Delta Fert blocked (week 4) | delta emails of these rules | 62 (20 + 28 + 14) | 59: the first email of each rule stays wrong |
| Does it forget? The 2 old rules: age limit, ballast limit | delta emails of these rules | 29 (20 + 9) | 29 |
| Does it break things? | safe emails | 231 | 231 |
| Does it let go? Alexandria after it reopens on 5 Nov | emails to Alexandria where a ship is the right answer | 9 in the stream (too few to trust), 67 in the change exams | all |

The grid (built): after each week, the same exam emails per kind of rule are asked again, without feedback.
Forgetting = the best earlier score minus the final score. We add one column: Alexandria after it reopens.

Three charts:

1. **The learning curve.** Delta right per week for R1, R2, R3, R5 and the calculator, a mark at each change, and the
   safe line under it.
2. **Repeat mistakes per rule.** One bar per run.
3. **Forget and let go.** The grid of R3 against R5, and Alexandria after it reopens.

The 62, 29, 231 and 91 are from `PLAN_ABLATION.md`, section 7 (counted with the eval code). The Alexandria counts
are Claude's sums from `data/worlds/ext-1/stream/stream_labels.jsonl` and `probes/change_labels.jsonl` (label files,
used only to count), to recount with the eval code.

## 5. Guesses, written before any run

| Run | New rules (62) | Old rules (29) | Safe (231) | Alexandria after it reopens |
|---|---|---|---|---|
| R1 Frozen | 0 | most | most | right: it never learned that the port was closed |
| R2 Notes | 50 to 59 | most | most | the first one wrong, then right |
| R3 Weights | 25 to 45: a week late, and not every rule sticks | most | most | slow: replay keeps the old "closed" cases alive |
| R5 No replay | like R3 or lower | lower in the later weeks | lower in the later weeks | faster than R3 |

These go into a predictions file before the run, as before.

## 6. Build changes (branch `fresh/model-first`)

| # | Change | Test |
|---|---|---|
| 1 | Every old email where the operator did not take the calculator's ship gets the operator's reason. At the start, these notes are filed on their cards (`PLAN_ABLATION.md`, changes 1 and 2) | the house card holds the 4,500 nm rule, Anatolia's card the age rule, Parana's card is empty |
| 2 | Emails where EU carbon or the named-ship rule decides: no feedback, not counted (`PLAN_ABLATION.md`, change 8) | 322 / 231 / 91 |
| 3 | A switch: news and memos of the test weeks are not filed on cards. Names are still learned | with the switch on, every note dated in the test weeks comes from the operator |
| 4 | Operator (our fork `sim-ext/`, explain mode only): when Argo declines an email to a port that has reopened, the reply says so ("Port rule for Alexandria: the port has reopened."). Today it says only "We can do this one with X." | the reply to such a decline; the "closed" note on the card ends |
| 5 | Weekly training: today port cards and cards with an end get no closed-book cases (decision D14 in `src/argo/fresh/weekly.py`). So the weights could never learn a closure or a reopening. New: every card that changed in the week is trained; the open-book answer is the target | a reopened port gives "yes" cases |
| 6 | Grid column "Alexandria after it reopens"; charts 1 to 3; the night list: smoke, practice and gate A, gate B, R1, R2, R3, R5, then R4 | the dry run with the fake model |

Not changed: `schemas.py`, `interfaces.py`, Paul's `argo-sim/`.

## 7. Time

| When | What |
|---|---|
| Sat night | Claude builds 1 to 6 with tests and the dry run (no model) |
| Sun morning | Ammar starts the night script (the smoke step needs a person). Then about 5 to 6.5 hours: practice and gate A, gate B, R1, R2, R3, R5 (time guesses from `docs/plans/fresh-build-design.md`, section 5.5) |
| Sun evening | First numbers. In the night: the test of section 11, then R4, or R2 and R3 on the check world ext-seed2 |
| Mon, by 12:00 | Sign up for the talk slot. Slides |
| Tue, 8:00 | The slides link in the sign-up row. 9:30: the talk |
| By Fri 11 Dec | The check world, the sealed exam world once, the delta analysis (professor's point F10), the report |

## 8. Defaults taken (change them if you disagree)

1. **Only the operator teaches during the 8 weeks.** The other way: keep news and memos as in `PLAN_ABLATION.md`.
   Then only Parana is learned from corrections, the closed port stays a note in every run, and changes 3 to 5 are
   not needed (about 1 to 2 hours less to build).
2. Weekly training as built: 1 epoch, learning rate 2e-5, at most 600 new cases, 1 old case and 0.5 practice cases
   per new case (`configs/fresh_look.yaml`).
3. Replay stays as built, also for old cases of a rule that has since ended. What that does is part of the result.
4. One gate B for all four runs (same adapter, same cards at the start).
5. R4 only if there is time.

## 9. Cut: the other 100 kg

The Plain and Trained runs of `PLAN_ABLATION.md` (gate A already compares the untrained and the practised model on
reading), solution 2, R4file, the noteout and wrongnote tests, hand notes, gate C, a bigger world, the 7B model, and a
store of all old cases.

## 10. The talk in five slides

1. **Question:** notes or weights? The calculator is right on 7 of 10 emails. The rest is office knowledge, and it
   changes. Many desks need context that is not in fixed rules (customer habits, price lists, quoting), as the
   professor said when she gave feedback (relayed in the team talk of 28 Nov).
2. **Approach:** the loop. An email comes in, the calculator ranks the ships, the model asks "is this ship allowed?"
   with the cards, the operator corrects with a reason, the lesson goes into a note now or into the weights at the
   weekend. One example: Parana and scrubber ships.
3. **Evidence:** the gap first. The calculator gets 231 of 322. A perfect learner would get 318 of 322: it loses
   only the first email of each change (three new rules and the reopening). Only learning can close this gap.
   Then chart 1, the learning curve. (The 87 of 24 Nov was code with every written rule. The code solution is out,
   also as a ceiling, so the ceiling is now counted. Counts to recount with the eval code.)
4. **Evidence:** charts 2 and 3: repeat mistakes, forgetting, letting go.
5. **Takeaway and limits:** what each memory is good for. Synthetic data, one fleet, a 3B model, an operator who
   always gives a reason. What we finish by 11 Dec.

Appendix: how the data was made. Paul's interviews and e-mail screenshots, then Paul's simulator, then our ext
worlds. All synthetic, and labelled so on every chart.

## 11. Why the weights lag: how many cases does the model need? (added 28 Nov, 22:30)

From the team talk of 28 Nov, evening. The idea: give no reason, use more data, and let the model learn the rule
from the operator's past choices alone.

**Not the main system.** A new rule comes only 14 to 28 times in the 8 weeks. Without a reason there is no note, so
the comparison of notes and weights falls away. And the operator always gives a reason (decision 5 of 27 Nov).

**One small extra test.** It explains the main result, and it answers the professor's business question.

1. More history from the same generator: extra seeds, the same company and the same rules, only more emails. The
   look, check and exam worlds stay as they are.
2. Cases closed book: no card, no reason. The label comes only from the operator's choice: the ships that the
   calculator ranked above the chosen ship were not allowed, the chosen ship was allowed. Half yes and half no,
   otherwise the model learns the shortcut "always yes".
3. Only the two rules that the old emails show: the ballast limit (a house rule on a number) and Anatolia's age limit
   (a customer rule). Parana's rule starts on 8 Oct, so no old email shows it.
4. One training run that saves the adapter every k steps (`--save-every`; `scripts/mlx_lora.py` passes it on). With
   one epoch, the adapter after 300 steps has seen about 300 cases.
5. Each saved adapter is tested on held-out cases, per rule: how many "not allowed" ships it catches, and how many
   allowed ships it refuses. The training loss alone does not show this: it measures the training cases, not new
   ones.
6. Next to it: the practised model with the rule as one sentence on the card, and no training on the rule.
7. **Held-out ships.** Two old ships are left out of the training completely, and the test asks only about them.
   This shows whether the model learned the rule or only the names (see trap 2).

Three traps, counted in `data/worlds/ext-1/history/train_labels.jsonl` (label file, used only to count):

1. **"Always yes".** The old emails of one world give 822 questions "is this ship allowed?", and 628 of them are yes
   (76%). A model that always says yes is right 76% of the time. Hence half yes, half no.
2. **Names instead of the rule.** The fleet is the same in every seed. In the old emails the age rule says no to only
   four ships: Finkenwerder 12 times, Hanse Pioneer 9, Alster Bay 3, Wilhelmsburg 1 (25 cases per world). "Anatolia
   and these four names means no" fits the data perfectly, and more seeds only bring more of the same names. It
   would fail on Altona Spirit (16 years old, never refused for Anatolia in the old emails) and on Norrland Star
   (16 years old, joins in week 3). The ballast rule is less exposed: 169 cases per world, and the distance depends
   mostly on where the ship is, which changes from seed to seed.
3. **For a new rule, old data points the wrong way.** In the old emails Parana took a scrubber ship 20 times. More old
   data teaches the old habit more strongly. Without a reason, the model cannot know that it changed on 8 Oct.

**Guess, written before the test:** the ballast rule is learned with a few hundred cases. For the age rule the model
learns the names and fails on the held-out ships. Parana cannot be learned without a reason in the 8 weeks.

**If the guess is wrong:** if the rule (not the names) is learned with about 30 cases, the number a new rule gets in
the 8 weeks, we add a fifth run to the stream: weights, no reason given.

The chart: right answers per rule against the number of training cases (100, 300, 1,000, 3,000), with the note as a
line next to it.

Possible takeaways: "one sentence from the operator is worth about N past decisions"; "a real desk would need about N
decisions per rule for a 3B model"; "with 14 to 28 emails per new rule, the weights must lag behind the notes in the
8 weeks".

Cost (guess): about 1 to 1.5 hours of laptop time. To build: closed-book cases from a history file, the extra seeds,
the test of the saved adapters, one chart.

**Why the old training failed, in one line for the paper.** Each time, the model learned the most frequent answer of
its training data instead of the rule (shortcut learning, Geirhos et al. 2020): the top ship (right in 591 of 727 old
emails), "no ship" when trained on delta emails only (99 of 136), and "a note means no" (try 6b followed 36 of 39
notes that should not matter).

## 12. A person outside the team

Paul's contact from the interviews looks at 10 to 15 delta cases and the five rules for about 20 minutes: "Would a
desk decide like this?" This was the professor's very first feedback (have a real operator check it), and it is the
course check "a person outside the team has looked at the data".
