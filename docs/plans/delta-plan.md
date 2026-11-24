# Plan: everything on the delta

Branch `d/overnight-3b`. Written Tue 24 Nov 2026, after the studio critique with the professor.
Her feedback is frozen in `docs/tuesday/professor-feedback.md`. F1 to F12 below point to it.
**Status: plan only. Nothing here is built or run yet.** Ammar says go. Open decisions are at the end.
Where this plan and the older plans in `docs/plans/` disagree, this plan wins.

## The idea in one minute

- The **calculator** picks the ship that earns the most money. Just after a change, it is right on about 60 of 100 emails.
- The **delta** is the rest: the emails where the calculator's ship is wrong. Only there can learning show. The professor: "both on the training and the notebook, I would put all of my focus on that delta space" (F9).
- Our trained model copies the calculator. In world ext-1 it missed 99 emails where a rule decides the answer, and in 98 of them it took the calculator's ship (line A).
- The **limit (87)** is the calculator plus every rule that is written down somewhere (system B4). So the delta has two parts:
  - **Part 1, written but not used:** the rule is in a news item, a memo or the handbook. Argo could read it. This is the notebook's job.
  - **Part 2, never written:** only the operator's corrections show the rule, sometimes with no reason. This is the weights' job.
- Her order of work: a clean test (step 0), look at the delta by hand (step 1), give the notebook the rules by hand and see if it helps (step 2), then aim the notebook, the training and the data at the delta (steps 3 to 5).

## The delta today (world ext-1, numbers that exist, no new run)

Stream, n = 331, from `results/error_analysis_ext1.json`. ⚠ = fewer than 20 emails, too few to trust alone.

| Kind of delta | Where the rule is written | Emails | Trained model (V2-r) wrong | Limit (B4) wrong |
|---|---|---:|---:|---:|
| Closed port (Alexandria) | news item | 25 | 20 | 0 |
| Customer age limit (15 years) | handbook | 20 | 20 | 0 |
| Blocked customer (Delta Fert) | memo | 14 ⚠ | 14 | 0 |
| EU carbon cost | memo | 2 ⚠ | 2 | 0 |
| **Part 1, written** | | **61** | **56** | **0** |
| Parana: no scrubber ships | nowhere (silent correction) | 28 | 27 | 28 |
| Ballast habit (no ballast over 4,500 nm) | nowhere | 9 ⚠ | 9 | 9 |
| Customer refuses a named ship | nowhere | 7 ⚠ | 7 | 6 |
| **Part 2, never written** | | **44** | **43** | **43** |

More delta in the change exams (ext-1, round own, 50 "decides" emails each, `docs/STATUS_EXT.md` section 5): the calculator gets 0 of 50 on Alexandria closes, Parana, Delta Fert and EU carbon. The trained model gets 0, 4, 0 and 0 per 100.

In the training data (history, 727 emails with a ship table): the top-money ship is right on 591 (81%), another ship on 37, "no ship" on 99. So the model has only **136 delta examples** to learn from (`docs/plans/overnight-obey-fix.md`).

What we already think makes the delta hard (step 1 checks each one):

1. The model is paid for copying: 4 of 5 training answers are line A.
2. Rules that name one thing are followed much more often than rules that need a check of every row: 32 of 39 against 8 of 26 (try 4). "Blocked customer": 0 of 13.
3. A new rule shows up in only about 4 of the 35 new emails a week.
4. Part 2 rules are never written down, and the Parana correction gives no reason at all ("No. Take {ship}.").

Good news for part 1: Argo's own notebook already holds the right notes for the closed port and the blocked customer. The code filter extra used them and got all 50 "decides" emails right on both of those change exams. So for part 1 the weak point is the model that reads the notes, not the notes. Step 2 tests exactly that.

## Two new numbers we report from now on

- **Delta score:** right answers on the delta emails (where the calculator's first ship is wrong). Calculator = 0 by definition.
- **Safe score:** right answers on the emails where the calculator is right. Calculator = 100 by definition. A system that "learns" the delta by breaking these emails is not better.

Both come from the harness (label files and the calculator's answer), never from code the model side can see. Paired bootstrap ranges as in every report. "Clearly better" = the whole range is above 0.

## Step 0. A clean test: look world and exam world (F1)

She said: split into training and test, so we can look at the data without spoiling the eval.

- **Look world = ext-1.** We have looked at it many times already. From now on it is our workbench: hand analysis, hand notes, training choices, all here.
- **Exam world = a new world `ext-seed3`** (same company and rules, new emails, seed 20261203). Made once with our generator (one command, no model). Nobody opens its emails or its per-email answers. Each final system runs on it once, after its guess is committed.
- ext-seed2 keeps its old numbers. No new tuning there.
- Same company and same rules in both worlds is on purpose: rules learned in the look world should carry over, as in a real company from one month to the next. The paper says so.

Build: generate `data/worlds/ext-seed3/`, run the validator, add a `SEALED` file; the run script refuses that world unless `--final` is given. A test checks the refusal.
Who: Claude builds, Ammar checks. When: Wed 25 Nov. No model.

## Step 1. Look at the delta by hand (F2, F10)

She said: look into the cases the calculator misses, even by hand. In the paper, explain what makes them hard, maybe with clustering or analytics.

Build (no model, from the run logs we already have for ext-1):

1. **Delta list:** every look-world email where the calculator's first ship is wrong (stream and change exams). For each: the email, the ship table, the right answer, the kind of delta, and what each system answered. Files `results/delta_look.jsonl` and a readable page `docs/DELTA_LOOK.md` with 3 to 5 example emails per kind.
2. **Cluster table:** five tags per delta email: kind of rule; where it is written (news, memo, handbook, only in corrections, nowhere); shape (names one thing, needs a check of every row, or a habit); how often it was seen before (in history, and in corrections before this email); whether the operator gives a reason. One table and one figure for the paper.
3. **Plain clustering** of the delta email texts (word counts and k-means, no model): does it find the same groups as the tags? If yes, one figure.
4. **People read it:** Paul and Anton each read 10 delta emails and write down in a few lines why the calculator was wrong. This is also the team's own goal from today: understand the model ourselves.

Done when one paragraph, with n for every number, answers "what is in the delta and why is it hard".
Who: Claude builds 1 to 3; Paul and Anton do 4. When: Wed 25 Nov to the session on Fri 27 Nov.

## Step 2. Hand notes in the notebook: the key test (F3, F4)

She said: find the basic rules in the delta by hand, put them into the notebook, see if it gets better. If it does, you have a direction.

- **Paul and Anton write the notes by hand**, one per rule they find in the look world, in plain words, as an operator would write them. Example: "Alexandria is closed from 2 Oct. Do not offer voyages to Alexandria." About 6 to 8 notes. They write them from the look world's emails, news, memos and corrections, not from the hidden answer files.
- **Two shapes of the same notes:**
  - (a) the rule as written;
  - (b) the rule turned into names: "Delta Fert: decline", "Parana Grains: do not offer <each scrubber ship, by name>". This tests finding 2 above: notes that name one thing are followed more often.
- Each email sees only the notes about its own customer, port or ship (the note rule from 23 Nov).
- **Runs, look world, notebook fixed** (no new notes, no retraining): the three brains we have (V2-r = try 5, try 6b, try 8) times the two shapes = **6 model runs**. The V2-r run without notes exists (`runs/ext1-v2r-full`); try 6b and try 8 need one run each without notes for a fair comparison, so **8 runs** in all.

How we read the result:

| Result | What it means | Next |
|---|---|---|
| Delta score clearly up, safe score about the same | The model can use rules. The weak part is what Argo writes into its notebook. | Step 3 |
| Delta score up, safe score clearly down | The model follows notes that do not apply (what try 6b did on 23 Nov). | Step 4, training type T3 |
| Delta score about 0 | The model cannot use even perfect notes. | Step 4 first, then step 3 |

Who: Paul and Anton write the notes by Wed 25 Nov night (the same deadline as the team's feedback); Claude builds the fixed-notebook runner; Ammar starts the night. When: night of Wed 25 to Thu 26 Nov. For scale: the night of 23 Nov ran 6 test-week runs and one training in about 5 hours.

## Step 3. The notebook takes notes on the delta itself (F4, F5)

She said: the notebook should take notes on the cases that make the difference. And she asked how the system knows it hit such a case. Our answer: the operator overrules.

- **An overrule marks a delta case.** If the operator's ship is not the calculator's first ship, this email is in the delta. Argo can see this at run time (the calculator's answer and the operator's reply are both public).
- At that moment Argo writes a note, in the shape that won in step 2.
- For part 1 rules, the note is written when the news item or memo appears (the librarian already does this), also in the shape that won.
- Run on the look world: the best brain of step 2 with the notebook it writes itself. Compare with the hand notebook of step 2. The gap between the two is a clean number for the paper: "how close Argo's own notes come to notes written by people".

Who: Claude builds, Ammar starts. When: Fri 27 to Sun 29 Nov. Only if step 2 shows a gain.

## Step 4. Train the weights on the delta (F6, F7, F9)

She said: the cheapest ship is not the best one in the delta; you might train your model just on the delta.

All training uses history only (our old rule). Checked on history/dev first, with delta score and safe score.

| Try | Training data | Why |
|---|---|---|
| T1 delta-heavy | the 136 delta examples plus 136 line-A examples (1 to 1 instead of today's 1 to 4) | Stop paying the model for copying, keep it able to copy when that is right. |
| T2 delta-only | only the 136 delta examples, starting from the V2-r brain | Her exact idea. The safe score shows if it now avoids line A also when line A is right. |
| T3 delta with notes | delta examples with the right note in the prompt, plus the same kind of emails with a note that does not apply and line A as answer, using notes in the style of the hand notes | Teaches "which notes apply", the open problem from 23 Nov, now with real-looking notes. |

- **Weekly retraining on the delta:** each week, train only on that week's overrules, plus a few accepted emails of the same customer as contrast, plus replay of the history delta. Today a week is about 105 examples with about 4 showing the new rule.
- Run the best one or two on the look world's test weeks.
- This reopens training of the 3B brain after the stop rule of decision O1. It needs Ammar's OK (D2), at most 4 tries.

Who: Claude builds, Ammar starts; Paul and Anton can run tries on their own laptops through the guard (decision O2). When: Fri 27 to Sun 29 Nov.

## Step 5. Harder data: make the delta bigger (F8)

She said: synthetic data is often not hard enough. Build a loop: take the delta examples, let the generator make more and more of them.

- Our generator `sim-ext/` is our own code (not Paul's `argo-sim/`, which stays untouched). It already has `--parana-boost`. We add two switches, for a **training world** only:
  1. more past emails where an always-on rule decides (age limit, ballast habit, named ship);
  2. **past changes of the same kind with other names**: another port closed in July with its news item, another customer blocked in August with its memo, another customer that refuses scrubber ships. The model then learns "read the news or memo and act on it" without ever seeing the test changes.
- **The loop:** train (step 4) → delta list on the look world (step 1 script) → which kinds are still missed → generate more of those kinds → train again. At most 2 rounds before 1 Dec.
- Honesty: the generator knows the hidden rules, so this is a choice about our training data, and the paper says so. The exam world keeps the normal mix (kickoff decision: hidden rules at about 2 of 10 emails), so the main number stays realistic. A harder exam world can be an extra, clearly marked.

Who: Claude builds; Paul checks that the new past events look like the real business. When: Sat 28 Nov to Sun 29 Nov, round 2 after the talk if useful.

## Step 6. Final runs, talk and paper (F10, F11, F12)

- **Guesses first:** for every final run, write the guess and commit it before the run, as always.
- **Exam world, once each, one night (Sun 29 Nov):** calculator (B3), limit (B4), trained model (V2-r), best notebook version (steps 2 and 3), best weights version (steps 4 and 5), and both together. About 6 runs.
- **Talk, Tue 1 Dec, about 5 minutes:** one chart, delta score (with the safe score) per version on the exam world. Story: what is in the delta, why it is hard, what moved it. No "simple code" version on the slides (Ammar's decision of 23 Nov).
- **Paper, due Fri 11 Dec:** a new section "The delta": the cluster table (step 1), the hand-notes test (step 2), Argo's own notes against hand notes (step 3), training on the delta (steps 4 and 5). Plus a clear answer to "how did you train?" (the feedback page and `docs/TRAINING_EXPLAINED.md`).
- **F12:** Anton finds the "self-improvement loop over data, harness and model" work she mentioned. The name in the transcript ("CanaryStack") may be wrong, so ask her for the link. If it fits, one paragraph in related work. Not a build item.

## Calendar

| When | What | Who |
|---|---|---|
| Tue 24 Nov | Feedback frozen, this plan | Claude, Ammar |
| Wed 25 Nov | Step 0 (exam world), step 1 (delta list, cluster table), no model | Claude builds, Ammar checks |
| Wed 25 Nov, night | Hand notes for step 2; everyone's feedback on the agent in the group | Paul and Anton (notes); everyone |
| Night Wed 25 to Thu 26 Nov | Step 2: 8 runs on the look world (may need a second night) | Ammar starts |
| Thu 26 Nov | Thanksgiving | |
| Fri 27 Nov, 10:30 to 12:00 | Working session 1: delta table and step 2 result; pick the next step from the table in step 2 | everyone |
| Fri 27 to Sun 29 Nov | Steps 3 and 4, then step 5 round 1 (runs at night) | Claude builds, Ammar starts, Paul and Anton can run tries |
| Sun 29 Nov, night | Guesses committed; final runs on the exam world | Ammar |
| Mon 30 Nov, 9:00 to 12:00 | Working session 2: talk chart and text from the exam results | everyone |
| Tue 1 Dec | Talk (sign up when her spreadsheet arrives) | everyone |
| Wed 2 to Fri 11 Dec | Paper; step 5 round 2 if useful; more seeds | everyone; Ammar flies on 5 Dec |

## What waits

- More quick fixes on the old note-following tries, unless the delta numbers ask for them.
- Interface and demo work: the team agreed today that accuracy comes first. After Mon 30 Nov the demo only gets the new numbers.

## From the team meeting today

- **"Push the whole model to GitHub":** handled by decision P1 (24 Nov, `docs/DECISIONS.md`). The four trained adapters (13 MB each) go into git, the 90 weekly adapters onto the GitHub release `weights-2026-11-24`, and the base model downloads by name. How the training works, for Paul and Anton: `docs/TRAINING_EXPLAINED.md`.
- **Anton's plan:** a teammate backed it today, but it is not written down here. Anton, please add it or link it, so this plan can take it in (D4).

## Decisions for Ammar (suggestion first, so you can just say yes)

| # | Suggestion | Who confirms |
|---|---|---|
| D1 | Look world = ext-1. New sealed exam world `ext-seed3`, touched once per final system. | Ammar |
| D2 | Reopen training of the 3B brain for step 4 (beyond the stop rule O1), at most 4 tries. | Ammar |
| D3 | Harder data only in the training world; the exam world keeps the normal mix; a harder exam world only as a marked extra. | Ammar, Paul |
| D4 | Paul and Anton write the hand notes by Wed night. If that does not happen, Claude writes a set from the look world and the paper says who wrote them. Anton links his plan. | Paul, Anton |
| D5 | Sign up for Tue 1 Dec as soon as the spreadsheet arrives. | Anton |
