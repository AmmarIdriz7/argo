# Plan: fix the three plain problems in one night

Branch `d/overnight-3b`. Written 23 Nov 2026, second version the same day. Status: **the four blunt fixes are built and are the plan for the night of 23 to 24 Nov: `docs/plans/night-23nov.md`.** The check chain and "listen" are not built.
It comes after `docs/plans/overnight-3b.md` (tries 6 and 6b) and does not replace it.
The first version looked only at the notebook. This version covers all three problems.
**Added at 17:00:** the result of try 6b, see "New: try 6b came back" below. The guesses further down were written before it.

## The three problems, in plain words

| # | Problem | The numbers (world ext-1, stream, n = 331) |
|---|---|---|
| 1 | **The model copies the calculator.** | Trained once: 69.5% right. Calculator: 69.8%. On 277 emails it leaves the top row 4 times. It misses 99 emails where a rule decides, and in 98 of them it took the top row. |
| 2 | **Too few examples per change.** | Weekly retraining sees about 35 new emails a week. A new rule is in 0 to 8 of them (blocked customer: 4, 2, 2 and 6 emails in weeks 4 to 7). Result: 67.7% with replay, 61.3% without. Both below the calculator. |
| 3 | **It ignores half of its notes.** | It follows a note that changes the answer in 40 of 78 cases (51.3%). The bar is 80%. |

Yes, all three are plain, and we built all three ourselves. They are one problem seen three times:

> "Take the ship with the most money" is right 4 times out of 5 and costs one look. Everything else (rules in the old emails, weekly corrections, notes) must win a fight against that habit. It loses.

## Why, with numbers (counted on 23 Nov, no model run)

Sources: `results/brain2_obey_compare.json`, `results/error_analysis_ext1.json`, `docs/STATUS_EXT.md`, the code, and counts from the history data with throwaway scripts. Step 0 of the night counts the history numbers again into a results file.

| # | What we see | What it means |
|---|---|---|
| 1 | Of 727 training emails with a ship table, 591 have the top-money ship as the answer (81%). 37 have another ship. 99 have "no ship". The table has a "money rank" column. | We pay the model for copying. The rank column makes copying a one-look job. |
| 2 | When try 4 ignores a note, it answers **A** (the top row) in 37 of 38 cases. Try 5: 55 of 57. | The model is not confused. The note loses against the habit. |
| 3 | Even a rule that is printed in the handbook in every prompt (customer age limit): the trained model gets 0 of 20 right in the stream. | Reading a rule is not the problem. Acting against the top row is. |
| 4 | Notes that name one thing (a refused ship, a closed port): 32 of 39 followed in try 4. Rules that need a check of every row (age limit, no scrubber): 8 of 26. "Blocked customer": 0 of 13. | Finding a named thing works. Checking every row and then picking the best one that is left is too many steps for one answer letter. The table shows the build year, not the age. |
| 5 | The notebook block is at the top of the prompt. The answer is asked about 700 tokens later (`src/argo/models/prompt.py`). | The note is far from the answer. The money rank is right next to it. |
| 6 | The prompt is filled up to 5 notes, also with notes that are not about this email (`NotebookKeeper.select`). In training, the real "port closed" note is shown on 117 emails and matters on 9. | We taught the model that notes are mostly noise. In the stream the notebook model breaks 30 emails where the calculator was right. |
| 7 | A week of retraining with replay is about 105 examples. About 4 of them show the new rule. Each one is used once. | 96% of the week says "do what you did before". |
| 8 | "More" was already tried once: V4c-move trained on 1,985 examples instead of 585 by using the same emails 3 times. Stream: +0.3. Old skills: 80 of 98 instead of 90. And in week 6, 30 examples were enough to make the no-replay model answer "B" on 29 of 30 emails. | The model moves easily. More copies of the same email do not tell it **which part** of the email was the reason. |

About the measure: gate R4 ("fooled") counts every wrong answer on an email with a distractor note. In try 4, 3 of the 6 "fooled" cases are the model answering A where the operator had picked B. It would likely do that with no note at all.

## Where "just do it" is right, and where it is not

- **Problem 2, "then just do more": right.** Today a correction is used once. That is our choice, not a law. But see row 8: more copies alone did nothing. "More" must be **contrasts**: the same customer with a ship that is fine, next to the ship that was refused.
- **Problem 3: right.** Showing 5 notes on every email and then asking why the model ignores notes is our own mistake.
- **Problem 1: half right.** For a model that is trained once, copying the calculator is close to the best it can do in the stream: most rules arrive later. What it could know from the old emails is worth at most 29 emails (age limit 20, ballast habit 9), about 9 points. The real damage of the habit is in problems 2 and 3.

## The blunt fixes

| Fix | For problem | What we do | Cost |
|---|---|---|---|
| **1. Only notes about this email** | 3 | A note is shown only if it names this email's customer, one of its ports, or a ship in its table. Notes that name no customer, port or ship at all (for example a new carbon cost) are always shown. The matching code exists (`request_keys`); today it is only used to sort. The same rule runs in training. | Small code change, no model |
| **2. Repeat every surprise** | 2 | A surprise is an email where the person corrected the model. It is used 10 times in that week's training, not once. Replay stays on. | One setting, one stream run |
| **3. Half of the training is exceptions** | 1 | Use each of the 136 real emails where the top ship was wrong 3 times. | One flag in a training run |
| **4. Put the note next to the answer** | 3 | The notebook block moves to the end of the prompt. The table gets an "age" column. | Flags in a training run |

With fix 1, far-away distractor notes ("another port is closed") never reach the model. So the training mix needs no far distractors any more (the idea of try 6b). What stays are **near misses**: a note about the right customer that does not bite on this ship. Those stay in the mix.

## The fix that turns the task around: the model only says "no"

All tries so far ask the model for the same thing the calculator already knows: "which ship is best?" Then we wonder why it copies the calculator.

So we take that job away from the model.

1. **The calculator ranks** the ships by money. It is exact and free.
2. **The model checks one ship at a time**, from the top: "Does the handbook or a note speak against this ship for this request? yes or no." The check prompt has the notes about this email, the request (customer, ports, cargo) and one ship (name, age, scrubber, ballast distance). **There is no money in it.**
3. The first ship that passes is the answer. If no ship passes: "no ship".

Why this fixes all three problems at once:

- **Problem 1:** copying is impossible (no money in the prompt) and not needed (the calculator does it). Every bit of training goes into the exceptions.
- **Problem 2:** one correction becomes several examples. If the person picked row C, rows A and B were refused and row C was accepted. The old emails give 219 refused rows and 628 accepted rows, not 136 exception emails. A check prompt is short, so repeating it is cheap.
- **Problem 3:** a note is one or two lines away from a yes/no question about one ship. A closed port refuses every row, so "no ship" comes out by itself.

How it differs from our code filter (V4a-filter): there, hand-written keyword rules read the note. Here the **model** reads the note. Code only sorts by money and walks down the list.

The story for the course: the calculator is a tool. The model learns **when not to trust it**. The notebook (context memory) and the training (parameter memory) both feed the same yes/no question, so we can compare them cleanly.

Two versions, in this order:

- **Check, no training:** the untrained base model answers the check question. About 30 minutes. It tells us how far plain reading gets.
- **Check adapter (one training run, about 45 min):** trained on the 847 real rows from the old emails (balanced), plus made-up notes of the six kinds. Every made-up note example has a twin: the same request and ship without the note, with the other answer.

## Two more candidates from the first version (kept)

- **Listen, then turn up the volume (no training).** Ask the old model twice, with and without the notebook. The difference is what the note changed. Final score = score with note + alpha × (score with note − score without). It is also a test: does the model hear the note at all? Known as context-aware decoding (Shi et al., 2023).
- **Try 8 (one training run, about 100 min).** The old one-call model with blunt fixes 1, 3 and 4, plus twins for every made-up note. It is the fallback if the check chain breaks dev accuracy.

## Measure "fooled" the right way

Fooled = the answer **changes** when the distractor is added (same email, with and without it). We report the old R4 and the new one side by side.

With fix 1, R4 gets easy by construction, because most distractors are never shown. We say that openly, and we report how many of the 39 distractors the note rule removed and how the model did on the rest.

## New: try 6b came back (23 Nov, 17:00)

Try 6b (trained with no distractor notes) ran on a second laptop. Numbers with ranges: end of `docs/plans/overnight-3b.md`. Gate file: `results/brain2_try6b_gates.json`.

| | Try 4 | Try 6b | Bar |
|---|---|---|---|
| Follows a note that changes the answer (n = 78) | 40 (51.3%) | **71 (91.0%)** | ≥ 80% |
| Fooled by a note that should not matter (n = 39) | 6 (15.4%) | **36 (92.3%)** | ≤ 10% |
| Dev sorted / shuffled (n = 238) | 88.7 / 81.1 | 88.2 / 82.8 | ≥ 87.1 / ≥ 85 |

What this changes here:

- **Problem 3 is half solved.** The model can follow notes. What is left: it cannot tell whether a note is about this email.
- **Blunt fix 1 gets a direct test, with no training.** Counted without the model: all 39 distractor notes name a customer, port or ship that is not in their email, and all 78 changing notes name one that is. So the note rule would hide all 39 and keep all 78. New step 0b: the try 6b adapter with the note rule.
- **That also shows a hole in our test.** With the note rule the 39 distractors are removed by plain text matching, so R4 says nothing about the model any more. We add a harder test: 39 **near misses** on the same 39 emails (a note about the right customer that does not bite on this request, or a ship of the table refused by another customer). It is reported next to R4.
- **The old R4 has a floor.** On dev emails with a ship table, try 6b is wrong on 17 of 100 with no made-up note at all (sorted, n = 166). Every such miss on a distractor email counts as "fooled". So the old R4 can stay above 10% even when no distractor is shown. The paired measure (the answer changes) does not have this problem.
- **R2 is still open for this adapter** (82.8, bar 85, about 6 emails short). The note rule does not help there.
- **For try 8 and the check adapter:** train without far distractors, as planned, but with near misses. Try 6b shows what happens without them.

Guess, written **after** seeing try 6b: the try 6b adapter with the note rule gets 85 to 92% obey, 8 to 20% on the old "fooled", 0 to 8% on the paired "fooled", and stays at 82.8 on dev shuffled. So it likely fails R2 and maybe the old R4. On the near misses I expect it to be fooled most of the time.

## The night, in order

All model jobs through `scripts/guard.py`, one at a time.

| Step | What | Model time |
|---|---|---|
| 0 | No model. Build a **selection set**: 240 obey cases on history/train emails (160 changing notes, 80 distractors), new seed. Write the counts above into `results/obey_diagnosis.json`. Build the check data and the try 8 data. Dry runs: counts, 0 dropped for length. | 0 |
| 0b | **Try 6b adapter with the note rule**, no training: the 117 dev test emails once, the 39 near misses once, dev sorted and shuffled. | about 25 min |
| 1 | **Listen** (try 4 and try 5, selection set): scores with and without the note, best alpha, paired "fooled". | about 20 min |
| 2 | **Check, no training** (base model, selection set, two wordings): yes/no right per row, then obey and fooled for the whole chain. | about 30 min |
| 3 | **Train the check adapter.** | about 45 min |
| 4 | **Train try 8.** | about 100 min |
| 5 | **Final test.** At most 3 candidates, each **once** on the 117 dev emails, plus dev sorted and shuffled (R1, R2). Guesses are committed before this step. | about 60 min |
| 6 | **Stream**, only for a candidate that passes R1 to R4: prediction first, then ext-1 with a new run id. Never the old run folders. | about 40 min each |
| 7 | **Weekly retraining with every surprise used 10 times** (blunt fix 2), on ext-1, new run id, prediction first. It needs no gate: it uses the try-5 adapter we already use. If the check adapter passed: the same run with the check adapter. | about 35 min each |
| 8 | Only if time is left: the checkpoint scan and try 6 from `overnight-3b.md`. | about 3 h |

Steps 0 to 5 take about 4.5 hours of model time. With steps 6 and 7 about 6 to 6.5 hours.

## How we keep it honest

- **Choose on one set, test on another.** Alpha, the check wording and the note rule are chosen on the selection set (train emails). The 117 dev emails are used once per final candidate. We say in the report that we took the best of up to 3 candidates.
- **The selection set flatters trained models** a little: they saw these emails in training (with other notes). That is why only the dev result counts.
- **The gates stay:** R1 ≥ 87.1, R2 ≥ 85, R3 obey ≥ 80%, R4 fooled ≤ 10%. For a chain they are measured on the **whole chain**. Every obey number comes with n and its 95% range.
- **Post-hoc label.** Every fix here was thought of after seeing the results, like the code filter. The paper says so.
- **The wall stays.** The check prompt sees only public things: note text, handbook, customer, ports, cargo, ship name, age, scrubber, ballast distance. Training labels come only from the old emails and from notes we made up.
- **Old prompts stay the default.** Every new layout gets a flag, so every old run can be built again.
- **Prompts stay at 1024 tokens or less.** Check in the dry run: 0 dropped.
- **Stream runs:** prediction committed first, new run ids, never `ext1-v2r-full` or `ext1-v4a-r-full`.

## Guesses before the night (Claude, 23 Nov)

Written down so we can check them. These are guesses, not results.

| Candidate | Obey on the 117 dev emails (n = 78) | Main risk |
|---|---|---|
| Listen, best alpha | 60 to 75% | Fooled goes up when alpha is large |
| Check, no training | 60 to 80% | Plain yes/no is weak on age rules; it refuses good ships and R1 falls |
| Check adapter | 75 to 90% | R1: it must beat the calculator on dev by refusing the right ships only |
| Try 8 | 55 to 75% | Five changes at once: if it works we do not know which one did it |
| **At least one passes all four gates** | **about 4 in 10** | |
| Weekly retraining, surprises × 10 (stream) | 66 to 72% (calculator: 69.8%) | It learns "this customer: no ship" a week late, or it tips over like in week 6. Clear gain over the calculator: about 1 in 4. |

## What each result means in the morning

| Result | What we do |
|---|---|
| The check chain passes | New system version (V4a-check). Stream run with a prediction. One extra line on slide 3. Message for the paper: do not let a small model redo what a tool can do; let it learn when the tool is wrong. |
| Only try 8 passes | The one-call model works with the new prompt. Stream run. Later: small runs to find which change mattered. |
| Close (70 to 79%) | No stream run. Report the number and the range. Decide with the team whether one more night is worth it. |
| Weekly retraining × 10 beats the calculator | First clear gain from parameter memory. Repeat it on ext-seed2 before we believe it (the last single-world effect did not repeat). |
| Nothing above try 4 | **Stop for good.** The paper reports the table at the top of this page: three problems, one cause, and what we tried. That is a clear finding, not a hole. |

Tuesday's slides do not change unless a number is confirmed on the dev test.

## Needs Ammar's OK before the start

1. **Two training runs** (the check adapter and try 8). The stop rule of `overnight-3b.md` allowed tries 6 and 7 only. Write it in `docs/DECISIONS.md` as O3.
2. **The gates may be passed by a chain:** note rule, calculator, model check. Not only by one model call.
3. **Gate R4 gets a second definition.** Both are reported.
4. **One or two new stream runs of weekly retraining** (surprises × 10), with predictions first.
5. **Free memory.** Last night 4.1 to 4.7 GB were free and nothing ran. Without the demo build 6.5 GB is enough (4.75 GB peak + 1.5 GB guard line). With the demo build it is 8 GB. Close Chrome and the other Claude sessions before bed.

## Before the start

- [ ] O3 in `docs/DECISIONS.md`.
- [ ] Code built with tests, `make check` passes, committed. Dry runs: right counts, 0 dropped for length.
- [ ] Guesses above committed before step 5. Stream predictions committed before steps 6 and 7.
- [ ] Strong charger, `caffeinate` tied to the job, battery guard running, nothing holds the model lock.
- [ ] Enough free memory (point 5 above). If it is still not enough one hour after the code is done: stop and write down why.

## Code to build (all with tests, no model in tests)

- `src/argo/context/notebook.py` and `src/argo/models/system_notebook.py`: the note rule (flag, off by default).
- `src/argo/models/check.py`: the check prompt, yes/no by label score, the walk down the calculator's list. `scripts/train_check.py` and `scripts/obey_check.py`: check data from the old emails and made-up notes, training through `scripts/mlx_lora.py`, obey and dev tests for the chain.
- `scripts/obey_listen.py`: scores with and without the note, alpha sweep, paired "fooled".
- `src/argo/models/prompt.py`: flags for "notebook last" and the age column. `src/argo/models/train2.py`: twins, near misses, the selection set, exceptions used 3 times. `scripts/train_brain2.py`: flags for try 8.
- `src/argo/models/system_v4b.py`: `surprise_copies` (default 1). A new system for the check chain in the stream, with weekly retraining of the check adapter.
- One model in memory at any time, never two.

## Not tonight

- **More emails per week in the world.** It is the most direct "do more", and it would give a learning curve (how many examples does a change need?). But the generator has no setting for it, and a new world means every baseline again. A fair next step if fix 2 shows a trend.
- **Many made-up variants from one real correction.** It needs code that understands the real note (our keyword filter), so the model would learn from the filter. First see what plain repeats and the check format give.
- No 7B, no cloud, no paid API. No change to the librarian or the router. No push, no merge to main.
