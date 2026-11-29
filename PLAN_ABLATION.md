# Plan: one clear comparison (untrained or trained, with or without notes)

28 Nov 2026, evening. Written by Claude (Opus 5.5) for Ammar and the team. It is based on two things: the team talk
of 28 Nov (`DISCUSSION_28NOV.md`, plus the last part Ammar pasted at 19:00), and the fresh build on branch
`fresh/model-first` (commit `30d2dfe`, "Fresh build: dry night green", 28 Nov 18:56).

**This is a proposal. None of it is built yet.** Every number names its file.

Words used here:

- **Calculator:** code that picks the ship that earns the most money. It is the bar to beat.
- **Delta email:** an email where the calculator is wrong, because an office rule applies.
  **Safe email:** an email where the calculator is right.
- **Card:** one page of notes about one customer, one port or one ship, plus one page of house rules.
  **Note:** one line on a card.
- **Looking up (retrieval, the "RAG" part):** before each question, the code takes only the cards of this email's
  customer, its ports and the ship, and puts them into the prompt.
- **Weights:** the numbers inside the model. **Training** changes them. We train with LoRA, a small add-on of about
  13 MB.
- **Open book:** a training case with the card in the prompt. **Closed book:** the same case without the card, so the
  answer has to come from the weights.
- **Replay:** when training on new cases, old cases are mixed in, so the model does not forget them.

> **Decision 28 Nov (Ammar): two rules are out.** (1) The EU carbon rule (EU ETS memo, week 5) and (2) Maghreb
> Milling refusing Elbe Trader (the "named ship" rule). Why: they help no one in the story, and each decides very few
> emails (look world ext-1: the named-ship rule decides 7 test-week emails, EU carbon 2; in Paul's first world 1 and
> 2). What it means: no notes, cards, training cases or charts for them. Emails where one of the two decides are not
> counted, the same way the EU carbon emails were already left out. Paul's files stay as they are; only our counting
> skips them. The numbers below are cut by the 7 named-ship emails. Recounted on 28 Nov with the eval code
> (`src/argo/eval/fresh_eval.py`, `rule_kind` and `carbon_decides`): 322 counted test emails, 231 safe and 91 delta.

## 1. In five sentences

1. We compare four runs: a plain model, the same model with notes, a trained model without notes, and a trained
   model with notes. The calculator is the bar.
2. The model is trained once, before the 8 test weeks. It learns how to read a note, and the rules that do not
   change.
3. During the weeks nothing is trained. Each new rule (a correction, a memo, a news item) goes on its card the same
   day. That is the continual part.
4. The old emails now carry the operator's reason too, so no rule is hidden anywhere.
5. Most of this already exists in the fresh build. Eight changes are needed (section 9).

## 2. The question and the story

**Question:** where should an assistant keep what it learns at work: in its notes or in its weights?

The story for the talk:

| Step | What we show | What we expect (guess) |
|---|---|---|
| 1 | The calculator is right on 7 of 10 emails. The rest needs office knowledge, and that knowledge changes. | 231 of 322 right |
| 2 | A plain small model knows none of it. | no better than the calculator |
| 3 | Give it the right notes. | better, but a small model follows notes badly |
| 4 | Train it once, without notes. | it knows the old rules and misses every rule that came later (Parana, the closed port, the blocked customer) |
| 5 | Both: train the skill and what stays, look up what changes. | best, and better week by week |

Takeaway: **train the skill and what stays the same. Keep what is specific and what changes in the notes.**

## 3. What goes where

| Knowledge | Example | In the weights | In the notes |
|---|---|---|---|
| How to read a note and apply it to one ship | "no ships older than 15 years" and a ship of 18 years: not allowed | yes | – |
| Rules the old emails show, that stay the same | the ballast limit of 4,500 nm (ballast = sailing empty to the load port); Anatolia Steel's age limit | yes | yes |
| Rules that come during the test weeks | Parana Grains: no scrubber ships (week 3). Delta Fert: blocked (week 4) | no | yes |
| Facts with an end date | Iskenderun closed in June (old emails); Alexandria closed 2 Oct to 5 Nov | no | yes, with dates |
| Money | freight, costs, the ranking | no: the calculator does it, hidden from the model | – |

In the old training emails, the ballast limit is part of the reason in 117 of the 136 delta emails, and the age limit
in 26 (`data/worlds/ext-1/history/train_labels.jsonl`, counted 28 Nov). The week in which each new rule first decides
an email is counted from `data/worlds/ext-1/stream/stream_labels.jsonl`.

## 4. The runs

|  | No notes | Notes (cards, looked up) |
|---|---|---|
| **Untrained model** | **Plain** | **Notes** |
| **Trained once** | **Trained** | **Both** (the main system) |

| Run | Weights | Notes in the prompt | Learns during the weeks | Preset |
|---|---|---|---|---|
| Calculator | – | – | no | B3 (exists) |
| Plain | untrained | none | no | F-PLAIN (new) |
| Notes | untrained | cards | yes, into the notes | F-NOTES: F-R2 without an adapter |
| Trained | trained once | none | no | F-TRAINED (new) |
| Both | trained once | cards | yes, into the notes | F-BOTH: F-R2 with the adapter |
| Extra: Weekly | trained once, then every week on the corrections, with replay | cards, but the corrections are not kept on them | yes, into the weights | F-R3 (exists) |
| Extra: Weekly, no replay | the same, without replay | the same | yes, into the weights | F-R5 (exists) |

The two extras are the other way to be continual: put the operator's corrections into the weights instead of onto
the cards. They run only after the main four.

The same for every run:

- The same emails and the same two questions: "May we take this request?" and "Is this ship allowed?". The ships are
  asked in the calculator's order, and the first allowed ship wins.
- Each run sets its two thresholds on the old dev emails, with the rule that is built (gate B). A threshold is how
  sure the model must be before it says no. Nothing is tuned on the test weeks.
- Plain and Trained have nothing to look up, so they are asked about every ship. They see the plain facts ("age 18
  years", "ballast 5,629 nm"). With notes, the code adds the comparison for each number that a shown note names
  ("more than 15 years"), as built.
- Once the old notes are filed, the house card holds the ballast rule from the first day. So in Notes and Both the
  model is asked about almost every ship as well.

## 5. Continual, week by week, without training

1. A correction comes with its reason ("Parana Grains does not take scrubber ships. Take Vasa Trader."). It goes on
   Parana's card at once, with its date.
2. A memo or a news item goes on its card on the day it appears. "Alexandria reopened" ends "Alexandria closed".
3. Before each question, the code shows only the cards of this email, with the notes that are valid on that day.
4. Nothing is reset and nothing is trained. The cards are the index: they grow, and a new note can replace an old one.

So the first Parana email is wrong, because nobody has told Argo yet. The next 27 can be right.

**Considered and not chosen:** putting all cases of the last 7 days into the prompt, with older cases in an index (an
idea from the talk). There are three reasons against it:

- In the old runs, one wide note (ballast) sat on 250 of the 331 emails and made the models decline good ships
  (`docs/plans/night-25nov.md`, point 2).
- Cases are long, and the prompt is limited to 1,024 tokens.
- A card can replace an old note. A list of cases cannot.

## 6. The one training

We train one adapter, once, before the test weeks, through `scripts/mlx_lora.py` (built). It has three parts:

1. **Made-up practice, open book** (built, about 6,000 cases). The customers, ports, ships and rules are all made up.
   Half the answers are yes, half are no, and every case has a twin where the rule does not apply. Paul's 420
   made-up cases join if they load (`data/augmentation/fresh_paul_cases.jsonl` on branch `paul/fresh-notes-pairs`).
2. **Old emails with their cards, open book.** These are the real rules in real wording.
3. **The same old emails without cards, closed book.** Only cases about the ballast and age limits. Emails whose note
   is about a closed port stay out, because a closure ends.

The answers for old emails come only from the operator's choice. The ships that the calculator ranked above the chosen
ship were not allowed, and the chosen ship was allowed. No hidden reason is used.

Checks before the runs:

- **Reading check (gate A, built):** 600 new made-up cases. The model must catch at least 90% of the "no" cases, say
  no to at most 3% of the "yes" cases, and get at least 80% on every kind of rule.
- **Second check in new wording:** Paul's 280 transfer cases (`data/augmentation/fresh_transfer_gate.jsonl`). His
  report says they are now a development set, so they are a check, not a final test.
- **If the check fails:** one more practice round on the weak kinds of rule, at most 3 rounds (built). If it still
  fails, the four runs happen anyway, and the report says so.

## 7. What we measure

Look world ext-1, 8 test weeks. Counted on 28 Nov with the eval code (`src/argo/eval/fresh_eval.py`). The counts
match `docs/plans/fresh-start-27nov.md`, section 5, without the 7 named-ship emails. "Known before the weeks" means
that the old emails or the handbook show the rule.

| Emails | n |
|---|---|
| Counted (EU carbon and named ship left out) | 322 |
| Safe | 231 |
| Delta | 91 |
| Delta, rule known before the weeks (age 20, ballast 9) | 29 |
| Delta, rule that came during the weeks (closed port 20, blocked customer 14, Parana 28) | 62 |
| Delta that only the operator can teach (Parana 28) | 28 |

The change exams (600 emails right after a change, with no feedback) count 538 by the same code: 357 safe and 181
delta. Left out there: 56 EU carbon emails and 6 named-ship emails.

The best possible score for Notes and Both is 90 of 91, because the first Parana email stays wrong.

**"It works" (Both):** at least 46 of the 91 delta emails right, at most 6 of the 231 safe emails broken, and at least
14 of the 28 operator emails right. The first bar is half of the delta emails, as in the plan; the second is as in
the plan. The third is half of the 28.

Charts, one per file:

1. **Right per 100 counted emails, per run,** split into delta right and safe kept.
2. **Old rules against new rules:** delta right on the 29 and on the 62, per run. This chart shows where training
   alone works and where it does not.
3. **Week by week:** after every week, the same fixed emails per kind of rule (the grid, built) are asked again,
   without feedback. Notes and Both should step up each time a new note arrives. Trained should stay flat.
4. **The operator rule (Parana), before and after the first correction:** Both against Weekly.

Every number in the report has its n and its file. Any n below 20 is marked "too few to trust".

| Course concept | Shown by |
|---|---|
| Context memory and retrieval | Notes against Plain; Both against Trained |
| Parameter memory (fine-tuning) | Trained against Plain; Both against Notes |
| Both memories together | Both against Notes and against Trained |
| Learning from feedback, continual learning | charts 3 and 4 |
| Distribution shift (the test brings rules that training never saw) | chart 2: Trained on the new rules |
| Catastrophic forgetting and replay | Weekly against Weekly without replay (extras) |
| Fair evaluation | the calculator as the bar, the delta and safe scores, the check world, the sealed exam world |

## 8. What Claude expects (guesses, written before any run)

| Run | Old rules (29) | New rules (62) | Safe (231) |
|---|---|---|---|
| Calculator | 0 | 0 | all |
| Plain | about 0 | about 0 | most, because its thresholds are set to stay safe |
| Notes | some | some | some broken: the untrained model leans to "no" (in Paul's probe it got 22 of 140 yes cases right) |
| Trained | some to most, if it learned the two numbers | about 0 | most |
| Both | most | most, except the first Parana email | most |
| Weekly (extra) | most | the news and memo rules mostly; the Parana rule only after the weekend's training, and fewer | most |
| Weekly, no replay (extra) | may drop in the later weeks | like Weekly or lower | – |

Paul's probe: `results/paul_fresh_probe/REPORT.md` on branch `paul/fresh-notes-pairs`. Number ranges for these
guesses go into a predictions file before the night, as before.

**The main risk:** Both may not be clearly better than Notes. Then the honest finding is "training helped reading less
than we hoped", and chart 2 still shows where the weights alone fail.

## 9. What changes in the build (branch `fresh/model-first`)

Already there: cards, the two questions, the operator who gives reasons, practice, the gates, the grid, the scores and
the night script. No contract change is needed (`schemas.py` and `interfaces.py` stay as they are).

| # | Change | Files | Test |
|---|---|---|---|
| 1 | Every old email where the operator did not take the calculator's ship gets the operator's reason, in the same words as in the test weeks (136 emails in `history/train`). Done on the eval side only. | `src/argo/sim/course.py`, with the reply text from `sim-ext/operator_sim.py` | 136 notes; the house-rule sentence with 4,500 nm is among them; no note contains a label field name |
| 2 | At the start, the system files each old note on its card, dated like a correction. | `src/argo/fresh/system.py` (`start`) | the house card holds the ballast rule, Anatolia's card holds the age rule, Parana's card is empty |
| 3 | Two switches: `fresh.cards.off` (no cards at all) and `fresh.ask_always` (the skip rule is off). Presets F-PLAIN, F-NOTES, F-TRAINED, F-BOTH. | `system.py`, `src/argo/eval/systems.py`, `configs/` | with a fake model, Plain and Trained ask about every ship and file nothing; F-NOTES answers like F-R2 |
| 4 | Training: the old emails go in open book and closed book, as in section 6. | `src/argo/fresh/practice.py`, `scripts/fresh_practice.py` | the counts; no closed-book case comes from a closed-port email; the wall test passes |
| 5 | Thresholds (gate B) for each of the four runs, with its own cards. No hand-written notes anywhere. | `scripts/fresh_gate.py`, `configs/fresh_gateb.yaml` | gate B on a fake model for all four presets |
| 6 | A new run list in the night script. | `scripts/fresh_night.sh` | plan-only mode prints the new list |
| 7 | Scores and charts: the old/new split and the four charts. | `scripts/fresh_scores.py`, `fresh_figures.py`, `fresh_report.py` | hand-checked counts on a fake run |
| 8 | The decision of 28 Nov. Emails where EU carbon or the named-ship rule decides get no feedback, like the exam emails, so no note about them reaches a card. The EU ETS memo is not handed to Argo. The grid, the scores and the practice drop the named-ship kind. | `src/argo/eval/harness.py`, `src/argo/eval/fresh_eval.py`, `src/argo/sim/course.py`, `src/argo/fresh/practice.py` | 322 / 231 / 91 in the stream and 538 / 357 / 181 in the change exams; no feedback on the 9 left-out stream emails; the memo never reaches the system; no made-up named-ship case |

Taken out of the night (the code stays): R4, R1, R4file, solution 2, the noteout and wrongnote tests, gate C with
given notes, and the hand notes.

The build session committed its last change at 19:25 (`c4fbe37`, the smoke step). The build still follows the plan
of 27 Nov: nothing of this plan is in the code yet.

## 10. Changes to the decisions of 27 Nov

Decisions 1 to 4, 6, 7 and 16 stay as they are (`docs/plans/fresh-start-27nov.md`, section 4, and the decision
table on the System Map board).

| # | Was | Now | From |
|---|---|---|---|
| 5 | The operator always gives a reason (test weeks) | also for the old emails | team talk, 28 Nov |
| 8 | Ask only when a card has a note | stays for Notes and Both; Plain and Trained have no cards, so they are always asked | Claude's default |
| 9 | EU carbon emails are not counted | EU carbon and the named-ship rule are both out: not counted, no feedback, no notes, no training cases, no charts | Ammar, 28 Nov |
| 10 | The first email of an operator rule stays wrong; top score 95 of 98 | stays; the top score is 90 of 91, because ballast is known from the old emails and the named-ship rule is out | follows from 5 and the decision of 28 Nov |
| 11 | Weekly training, open book then closed book | not in the main system; only in the extras | team talk, 28 Nov |
| 12 | Forgetting: R3 against R5 | Weekly against Weekly without replay (extras) | follows from 11 |
| 13 | Solution 2 side by side | paused | Claude's default (keep it simple) |
| 14 | At most 3 practice rounds; if the test with given notes fails, only R4 and R1 run | at most 3 rounds; the four runs happen anyway | Claude's default |
| 15 | Paul's notes and pairs go into the new system | his 420 made-up cases go into training if they load; no hand notes, no pairs in the old format | Claude's default |
| new | – | the main table: Calculator, Plain, Notes, Trained, Both | team talk, 28 Nov |
| new | – | train once before the weeks; during the weeks the main system learns only through notes | team talk, 28 Nov |
| new | – | no hand-written notes anywhere | Claude's default |

## 11. Order and time

Deadlines: talk sign-up by Mon 30 Nov, 12:00. Talk on Tue 1 Dec or Thu 3 Dec. Report due Fri 11 Dec.

| Step | What | Time (guess) |
|---|---|---|
| 1 | Build changes 1 to 8 with tests, then the dry run with the fake model | 2 to 3 hours |
| 2 | Smoke step (built) | about 15 min |
| 3 | Training and the reading check, up to 3 rounds | 1 to 2 hours (the smoke step measures it) |
| 4 | Thresholds for the four runs on the old dev emails | about 30 min |
| 5 | Plain, Trained, Notes and Both on the look world | about 3 hours |
| 6 | Both on the check world ext-seed2 | about 45 min |
| 7 | If there is time: Weekly, and Weekly without replay | 2 to 5 hours |
| later | The sealed exam world, once, for the final table | – |

Step 7 is the best fit for Adam's GPU, after one control run there gives the same answers as the laptop.

## 12. Open points (defaults taken; change them if you disagree)

1. Notes and Both could also be asked about every ship, to show how much the skip rule does. Default: no. One check
   run if there is time.
2. Trained sees plain numbers, so it must hold 15 years and 4,500 nm in its weights. Default: yes, that is the test.
3. Closed book only for the ballast and age limits. Default: yes.
4. The left-out emails get no feedback, so the named-ship rule never reaches a card. Default: yes. The other way, a
   filter inside Argo that throws such notes away, would be a special case in the system.
