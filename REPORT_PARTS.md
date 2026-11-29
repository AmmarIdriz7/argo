# Report parts: three drafts for the final report

29 Nov 2026, about 01:45. Written by Claude (Opus 5.5), a helper agent in the night workflow, for Ammar, Paul and
Anton. Read only in `~/argo-brain2`. No code changed, no model loaded, nothing committed.

> **All three parts are DRAFTS for the team to confirm.** Nothing here is final text. Each draft has the text for
> the report, then its sources, then a list "To confirm". Where the records do not show a claim, the draft says
> "to confirm".

Why these three parts: the assignment asks us to "explain material changes from your proposal" (Method), and to
"briefly state each person's contribution and disclose substantive AI assistance, including how you checked its
output" (the last report point, 3 of the 30 points)
(`~/.claude/skills/argo-course-check/references/final-project-assignment.md`).

**How to read the sources.** A tag like [C3] in a draft points to the source list under that draft. In the report,
take the tags out or turn them into footnotes. Where a file lives:

- `b2:` the build folder `~/argo-brain2` (branch `fresh/model-first`). Some files there are not committed yet.
- `a:` this folder, `~/argo` (branch `d/colab-check`).
- `talk:` branch `talk/final-presentation` (folder `~/argo-talk`).
- `paul:` Paul's branch `origin/paul/fresh-notes-pairs` (read it with `git show origin/paul/fresh-notes-pairs:<file>`).

All folders share one git history, so `git log --all` gives the same list in each.

**Words used here.**

- **Calculator:** code that ranks our free ships by the money each one would earn on the voyage. Its top ship is its
  answer. It never learns. It is the bar to beat.
- **Delta email:** an email where the calculator's ship is wrong, because an office rule applies. **Safe email:** an
  email where the calculator is right.
- **Card:** one page of notes about one customer, one port or one ship, plus one page of house rules. Only the cards
  of an email go into the model's prompt.
- **Weights:** the numbers inside the model. **LoRA:** a small add-on to the weights (about 13 MB) that we train
  instead of the whole model.
- **Replay:** when we train on new cases, we mix old cases in, so the model does not forget them.
- **Look, check and exam world:** three simulated worlds of the same company. We build on the look world (`ext-1`),
  check on the check world (`ext-seed2`), and run the sealed exam world (`ext-seed3`) once, at the end.

---

## Draft 1. Changes from the proposal (DRAFT, for the team to confirm)

For the Method section. The long version is about two thirds of a page. A short table version follows it.

### Text for the report

**What we proposed.** Argo suggests a ship for each cargo email. The operator accepts it, or picks another ship and
gives a reason. A clear rule goes into the context the same day. Patterns across many corrections go into the
weights, through weekly retraining with replay. We planned to compare a simple rule ("nearest free ship that fits"),
the untrained model, the fine-tuned model, the model with context, and learning in the context, in the weights, and
in both, with tests for retention and unlearning [C1].

**What stayed.** The question stayed: where should a working assistant keep what its operator teaches it, in notes in
its prompt or in its weights, and does replay protect it from forgetting? So did the setting: Paul's simulated
shipping company, with six months of old emails and then eight test weeks in which the world changes [C2]; a small
open model on one laptop (Qwen2.5-3B-Instruct, 4-bit, trained with LoRA) [C3]; and the tests for retention and
unlearning. We kept the 3B model. One try with a 7B model on free Colab was not better (68.9% against 71.0% of 238
check emails) [C4].

**What changed, in order.**

1. **The calculator became the bar (from 20 Nov).** Paul's simulator ranks the free ships by money. This calculator
   replaced our simple rule as the bar to beat [C5]. In the eight test weeks of the look world it is right on 231 of
   331 emails [C6].
2. **The first training copied the calculator (21 to 26 Nov).** We trained the model to pick one line of the
   calculator's ranked table, or "no ship". In the old emails the top line was the right answer 591 times out of
   727 [C7]. So the model learned to take the top line: it did so on 99.4% of the check emails where it had to choose
   (n = 166) [C8]. In the test weeks it got 230 of 331 emails right (the calculator 231), and 1 of 100 delta emails.
   Weekly retraining with replay got 0 of 100 [C6]. Our proposal had named this risk: a task "only learnable by
   copying our rule" [C1]. On 24 Nov the professor told us to put all our work into the delta emails [C9].
   Hand-written notes in the prompt then lifted the delta to 24 of 100. Training on delta emails alone made the model
   decline good ships: it kept only 54 of 231 safe emails right [C6].
3. **The model must make the decision (27 Nov).** A version where plain code applied the notebook's rules was tried
   and taken out. Ammar decided that it is not our system: the course is about what a model learns, so the model must
   make the decision [C10]. It was removed from the build on 28 Nov [C11]. (Decision 4 of 27 Nov: it is not run,
   not reported and not shown, so this draft gives no number for it.)
4. **A fresh start: two yes/no questions and cards (27 to 28 Nov).** The model no longer sees money or rank, so it
   cannot copy the calculator. It answers two yes/no questions: "May we take this request?" and, for each ship from
   the top of the calculator's list, "Is this ship allowed for this request?". It sees only the cards of this email.
   The first ship with a "yes" is the answer. The operator always gives a reason, as in our proposal; the report
   states this as an assumption. Before the test weeks, the model practises reading notes on made-up rules [C12]. A
   team critique on 28 Nov found that, with every rule in the prompt, little is left to learn during the eight weeks
   [C13]. So in the main test only the operator teaches during the eight weeks. Each lesson goes nowhere, onto a card
   at once, or into the weights at the weekend, with or without replay. We count repeat mistakes: emails that Argo
   gets wrong although the operator has already explained that rule. This is still the comparison of our proposal
   [C14].
5. **Two rules went out (28 Nov).** The EU carbon rule needs the fuel each ship burns, and that number is not in the
   public data, so no system can apply it [C15]. The rule that one customer refuses one named ship decides only 7
   test-week emails, and the carbon rule 2 [C16]. Ammar took both out. Emails that one of them decides are not
   counted, and no note, card, training case or chart is made for them. 322 test emails remain: 231 safe and 91 delta
   [C16].
6. **A watching test (night of 28 to 29 Nov).** Can the weights learn the three old office rules from the operator's
   past choices alone, with no rule and no reason in the prompt? Our proposal assumed that patterns go into the
   weights in this way. We made 50 new worlds with the same generator: 40 for training (5,886 cases, half "yes" and
   half "no") and 10 for the test. Two ships never appear in training, to see if the model learns the rule or the
   ship names [C17]. First numbers, while the night is still running: on emails of the test worlds the model reached
   99% balanced accuracy (n = 600), but slowly: 70% after 800 cases, where the same model told the rules in its
   prompt had 86%. It caught only 69% of the age cases of the two held-out ships (n = 221). And 40 new cases did not
   teach it a rule that changed [C18]. By the bar we wrote before the run, the idea holds only partly, so no run
   "weights, no reason given" is added to the eight weeks [C17, C18].

**Also changed.** We extended Paul's simulator to make more worlds of the same company. We build on one, check on a
second, and keep a third sealed for one final run, as the professor asked [C19]. Top-1 accuracy became two numbers,
delta right and safe right, so that a gain on the delta cannot hide broken safe emails [C20].

### Short version (if space is tight)

| | Proposal (8 Oct) | Now | Why |
|---|---|---|---|
| The bar | nearest free ship that fits | the calculator, which ranks ships by money (231 of 331 right) | it comes with Paul's simulator [C5, C6] |
| The model's task | pick one ship | yes or no for each ship; it never sees money | trained to pick from the ranked table, it copied the top line (99.4%, n = 166) [C8] |
| Rules applied by plain code | not planned | built, then taken out (27 Nov) | the course is about what the model learns [C10] |
| Where notes live | company rules in the context | cards per customer, port and ship | a note reaches only its own email [C12] |
| Rules we count | all | EU carbon and the named-ship rule out (28 Nov) | data not public; too few emails [C15, C16] |
| The weights | weekly retraining with replay | the same, against notes, with and without replay; plus a watching test | can the weights learn a rule without a reason? [C14, C17] |

### Sources

- [C1] `a: docs/proposal/argo-proposal-deck.pdf` (the date, 8 Oct, is in `docs/proposal/slide-content.md`). Slide 02,
  system design (page 3): the operator "accepts, or picks another with a reason"; "Correction with a clear rule:
  company rules in context, same day"; "Pattern across many corrections: model weights, weekly, with replay". Slide
  03, evaluation (page 4): the simple rule ("nearest free ship that fits"), V1, V2, V3, V4 a, b and c; retention and
  unlearning. Slide 04, plan and feedback (page 5), "Biggest risk": "the task could be too easy or only learnable by
  copying our rule".
- [C2] `a: argo-sim/README.md` (the company; old emails April to September; eight stream weeks from 1 Oct);
  `a: CLAUDE.md` ("Paul's simulated shipping company in `argo-sim/`").
- [C3] `b2: docs/DECISIONS.md`, N7 (21 Nov); LoRA settings in `a: TRAINING_STATUS.md`, section 2.
- [C4] `a: docs/COLAB_CHECK.md`, sections 1 and 5: the 7B try 1 got 68.9% on all 238 check emails (sorted table);
  the laptop 3B with the same settings 71.0% (`results/brain2_try1_gates.json` on branch `a/ext-data`). Keeping the
  small model: `b2: docs/plans/fresh-start-27nov.md`, decision 3.
- [C5] `a: docs/STATUS.md`: the baselines B0 to B5; B3 is the calculator, "the bar to beat"; none of them is
  "nearest free ship". `b2: docs/DECISIONS.md`, note after the kickoff: Paul's simulator replaces our own.
- [C6] `b2: results/delta_scores_ext1.md`, table "all test emails (stream)": `ext1-b3-full` (calculator) 231/331,
  delta 0/100; `ext1-v2r-full` (trained model, try 5) 230/331, delta 1/100; `ext1-v4b-replay-r-full` (weekly
  retraining with replay) delta 0/100; `ext1-hand-a-r-full` (hand notes and try 5) delta 24/100, safe 228/231;
  `ext1-v2-t2-full` (trained on the 136 delta emails only) safe 54/231; `ext1-v4a-rules-calc-full` (the code
  solution, no model) delta 95/100, safe 231/231.
- [C7] `b2: docs/plans/overnight-obey-fix.md`, table row 1 (591 of 727, 81%); also `b2: docs/TRAINING_EXPLAINED.md`,
  section 6.
- [C8] `b2: results/brain2_try5_gates.json`, field `label_A_pct_sorted`: 99.4. The n of 166 is from
  `b2: docs/TRAINING_EXPLAINED.md`, section 6.
- [C9] `b2: docs/tuesday/professor-feedback.md`, point F9 ("both on the training and the notebook, I would put all of
  my focus on that delta space"), and F6.
- [C10] `b2: docs/plans/harness-27nov.md`, decision H1 (Ammar, 27 Nov). Earlier, on 23 Nov, Ammar had decided that
  simple code is not shown in the talk (`a: docs/AI_USE_LOG.md`, 23 Nov 16:40).
- [C11] `b2: docs/plans/fresh-start-27nov.md`, decision 4; `b2: docs/AI_USE_LOG.md`, 28 Nov, wave 1, WP3; the list
  of removed files is `b2: results/fresh/removed.json`.
- [C12] `b2: docs/plans/fresh-start-27nov.md`, sections 1 and 4 (decisions 2, 5 and 6), 6.1 and 7.1.
- [C13] `a: STATUS_28NOV_EVENING.md`, section 6.
- [C14] `a: PLAN_CENTRAL.md`, sections 1, 3 and 4. It is marked as a proposal (28 Nov, 21:45). Section 1 says: "This
  is the question of our proposal". Its first build change was made in the night (`b2: docs/AI_USE_LOG.md`, 29 Nov
  00:45).
- [C15] `b2: docs/plans/harness-27nov.md`: "the ship table has no fuel column", decision H4;
  `b2: docs/plans/fresh-start-27nov.md`, decision 9 (EU carbon emails not counted, 27 Nov).
- [C16] `a: PLAN_ABLATION.md`, decision box of 28 Nov (7 named-ship emails, 2 EU carbon emails in the look world) and
  section 7 (322 = 231 + 91, recounted with `src/argo/eval/fresh_eval.py`).
- [C17] `b2: docs/plans/night-28nov-watching.md`, sections 1, 3, 4 and 7 (the pass bars and "the bridge to the 8
  weeks"). Committed at 22:49 on 28 Nov (commit `0ffaea7`), before the first step of the night.
- [C18] `b2: results/watch/REPORT.md` (not committed; the version of 00:51 on 29 Nov; no step of the night starts
  after 08:29, `b2: runs/watch-night/PROGRESS.md`). Run W: 99% balanced after 5,886 cases and 70% after 800
  (n = 600); held-out ships, age cases caught 69% (n = 221); verdict "partly"; the bridge "not met". Run T (told):
  86% after 800 cases. Run F (Parana after 8 Oct): after 20 new cases it refused 86% of Parana's scrubber ships but
  also 74% of other customers' scrubber ships (n = 50 each); after 40 new cases it refused none of Parana's scrubber
  ships (n = 50).
- [C19] Commit `3d9749b` (21 Nov, "Extended synthetic data (fork of Paul's v1 generator)"), folder `sim-ext/`;
  `b2: docs/plans/delta-plan.md`, step 0; professor point F1; `b2: docs/plans/harness-27nov.md` (the exam world is
  sealed and was opened 0 times).
- [C20] `b2: docs/plans/delta-plan.md`, "Two new numbers we report from now on".

### To confirm

1. **The code version (item 3).** Decision 4 of 27 Nov says it is "not run, not reported, not shown". The lead
   session took its number out of item 3 (29 Nov). Keep the one neutral sentence, or cut item 3 completely?
2. **The main plan (item 4).** "Only the operator teaches during the eight weeks" and the four runs come from
   `a: PLAN_CENTRAL.md`, which is marked "a proposal". "Only the operator teaches" is a default that Claude took
   (section 8, default 1). Is this the plan we report?
3. **The watching numbers (item 6) are from a night that is still running.** Check them against the final
   `b2: results/watch/REPORT.md` in the morning, and add the other runs (W-names, W-fast) if they ran.
4. For the Evaluation section, not for this part: in the watching runs the training data refused only ships of 16
   and 17 years for the age rule. The held-out ship of 18 years (Wilhelmsburg) was caught 45 of 114 times
   (`b2: results/watch/REPORT.md`).
5. The order: the records date the code-solution decision (H1, 27 Nov, afternoon) before the fresh-start plan
   (approved 27 Nov, 23:30), so it comes first here.

---

## Draft 2. Contributions (DRAFT, for the team to confirm)

For the part "Contributions, AI use, and references". About a quarter of a page.

### Text for the report

- **Paul Zeller** built the simulated shipping company that all our data comes from (the course simulator in
  `argo-sim/`) [P1]. He built it from calls with people in the industry and about ten real example emails (to
  confirm: how many calls, and whether the experts also checked the generated emails) [P2]. At the kickoff he set
  how the data looks, for example that about 2 in 10 emails have a hidden rule [P3]. On his own branch (28 Nov) he
  added 420 made-up practice cases in yes/no pairs, a check of 280 cases in new wording, a loader that validates the
  cases, and his own small training test of the yes/no reading skill with our model (to confirm: which parts were
  drafted with Codex) [P4].
- **Anton Gasenzer** presented our results at the studio critique on 24 Nov [P5]. At the kickoff he named what
  matters most: "We start and it is bad. With our changes it gets better." [P3]. His questions on the results chart
  (24 Nov) and on the design (28 Nov) led to changes in both [P6]. (To confirm: his other parts.)
- **Ammar Idriz** was the technical lead [P7]. He built the main system with Claude and ran the main experiments,
  including the Colab check of a 7B model (21 to 22 Nov) [P8]. He answered the training questions at the studio
  critique [P5] and took the design decisions, for example to take the code solution out (27 Nov) and to drop two
  rules (28 Nov) [P9]. The watching test came from an idea in the team talk of 28 Nov, and Ammar stated it as the
  hypothesis we tested [P10].
- **All three** set the scope at the kickoff on 20 Nov. We agreed that Ammar builds with Claude, that Anton reads the
  code and can branch, and that slides, paper and talk are for everyone [P3].
- **The talk** (1 Dec, as planned on 28 Nov): Paul presents the business case, the demo and the data; Ammar the
  system and the training; Anton the results [P11].
- Most of the code was written by Claude, an AI assistant. See "AI use" [P12].

### What the records show, person by person

Git (`git log --all`, 145 commits from 19 to 28 Nov): 135 are under Ammar's name, and the code in them is mostly
Claude's work in Ammar's sessions; 10 are by Paul, all on 28 Nov; none are by Anton or Adam [P13].

| Person | What the records show | Where |
|---|---|---|
| Paul Zeller | On the proposal deck (8 Oct). His role there: simulated company, data generation, scoring rule, evaluation | `a: docs/proposal/argo-proposal-deck.pdf`, slide 04 (page 5) |
| | Built the course simulator `argo-sim/`, added to the repo on 20 Nov as "Paul's course simulator (version 1)" | commit `a7edc26` (committed by Ammar); `a: CLAUDE.md` |
| | Expert calls: "Paul asks for 2 or 3 calls next week to check the pretend data"; later "Paul's interviews and e-mail screenshots" | `b2: docs/DECISIONS.md`, K16; `a: PLAN_CENTRAL.md`, sections 10 and 12 |
| | Kickoff choices on the data: K7, K8, K9, K16; with Anton K5 and K6 | `b2: docs/DECISIONS.md` |
| | 10 commits on 28 Nov (12:07 to 14:10), branch `paul/fresh-notes-pairs`, not merged: 35 matched pairs from the old emails, 420 made-up yes/no cases (210 pairs, 30 per kind of rule), 280 cases in new wording, an independent loader, an independent training probe, two fixes for the tests on GitHub (CI), one bug fix | `git log --all`; `paul: docs/PAUL_FRESH_HANDOFF.md` |
| | Probe result, untrained against trained: same wording 49 and 84 of 84; new wording 162 and 226 of 280; the trained model missed 27 of 140 "no" cases that the untrained one caught | `paul: results/paul_fresh_probe/REPORT.md` |
| | A review of 14 delta cases (dated 26 Nov) and seven notes from it. The notes file says: "They were prepared by Codex for Paul, not personally written by Paul or Anton." | `paul: docs/PAUL_DELTA_REVIEW.md`; `paul: configs/notes/look_paul_review.yaml`, line 2 |
| | In the team talk of 28 Nov | `a: DISCUSSION_28NOV.md` |
| | Talk of 1 Dec (planned): slides 2 and 3, backup slide B1 | `talk: docs/talk/storyline.md` |
| Anton Gasenzer | On the proposal deck. His role there: fine-tuning, weekly retraining with replay, local deployment | proposal deck, slide 04 (page 5) |
| | Kickoff choices: K2, K10, K13, K15; with others K5, K6, K12, K14, K17 | `b2: docs/DECISIONS.md` |
| | Presented the results slide at the studio critique, 24 Nov | `b2: docs/tuesday/professor-feedback.md` |
| | His questions on slide 3 led to a corrected chart label (24 Nov) | `a: docs/AI_USE_LOG.md`, entry of 24 Nov |
| | His questions led to the design changes of 28 Nov, afternoon (memory in three steps: file, find, apply; filing by the model) | `b2: docs/plans/fresh-build-design.md`, section 7; `b2: docs/AI_USE_LOG.md`, 28 Nov 15:45 |
| | No commits. A branch `Anton_25Nov` is on GitHub, with no commits of its own | `git log --all` |
| | Not in the team talk of 28 Nov, afternoon | `a: DISCUSSION_28NOV.md` |
| | Talk of 1 Dec (planned): slides 7 and 8 | `talk: docs/talk/storyline.md` |
| Ammar Idriz | Not on the proposal deck. Named in the repo from 19 Nov, as tech lead for integration | `a: README.md`; `b2: docs/DECISIONS.md`, log of 19 Nov |
| | The one builder since 20 Nov, working with Claude | `a: CLAUDE.md`; `b2: docs/DECISIONS.md`, K3 |
| | Ran the Colab check with Claude (21 to 22 Nov) and logged in to Colab himself | `a: docs/COLAB_CHECK.md`, line 3 and section 8 |
| | Answered the training questions at the studio critique, 24 Nov | `b2: docs/tuesday/professor-feedback.md` |
| | Decisions: K11 (forgetting, with and without replay), O1 to O3, P1, Q1, H1, the fresh-start decisions (27 Nov), D0 and D1 (28 Nov), two rules out (28 Nov), the go for the watching night (28 Nov, 22:50) | `b2: docs/DECISIONS.md`; `b2: docs/plans/harness-27nov.md`; `b2: docs/plans/fresh-start-27nov.md`; `b2: docs/plans/fresh-build-design.md`, 6.1; `a: PLAN_ABLATION.md`; `b2: docs/plans/night-28nov-watching.md` |
| | The watching hypothesis ("Ammar's hypothesis") | `b2: docs/plans/night-28nov-watching.md`, section 1 |
| | Talk of 1 Dec (planned): slides 4 to 6, backup slide B2 | `talk: docs/talk/storyline.md` |
| Adam (surname not in the records) | In the team talk of 28 Nov. Raised a doubt about the data (27 Nov). Offered a GPU with no session limit | `a: DISCUSSION_28NOV.md`; `b2: docs/AI_USE_LOG.md`, 27 Nov 19:15; `a: TRAINING_STATUS.md`, section 5 |

### The claims this draft was asked to check

| Claim | What the records show | Status |
|---|---|---|
| Paul built the simulator | `argo-sim/` is "Paul's course simulator (version 1)" [P1] | shown |
| Paul did the interviews | Paul was to ask for 2 or 3 expert calls (K16). "Paul's interviews and e-mail screenshots" (`a: PLAN_CENTRAL.md`, written by Claude after a team talk). On 24 Nov a presenter said "we did several calls with people that are working in this industry" (`b2: docs/tuesday/professor-transcript.md`; the speaker is not clear) | partly shown: to confirm |
| Ammar is the tech lead and the builder with Claude | `b2: docs/DECISIONS.md`, log of 19 Nov and K3; `a: CLAUDE.md` | shown |
| Anton presented on 24 Nov | "Anton presented the results slide, Ammar answered the training questions" | shown for the results slide |
| Adam ran the Colab check | `a: docs/COLAB_CHECK.md` says "One builder (Ammar) with Claude", and the Colab login was "done by Ammar, not by Claude". Adam is not named there | **not shown: to confirm** |

### Sources

- [P1] `a: CLAUDE.md` ("Paul's simulated shipping company in `argo-sim/`"; "Paul's folder `argo-sim/` stays
  byte-identical"); commit `a7edc26` (20 Nov, "Add Paul's course simulator (version 1)"); `b2: docs/DECISIONS.md`,
  log of 20 Nov.
- [P2] `a: PLAN_CENTRAL.md`, section 10 (appendix: "Paul's interviews and e-mail screenshots, then Paul's
  simulator") and section 12 ("Paul's contact from the interviews"); `b2: docs/tuesday/professor-feedback.md`, the
  professor's questions ("from about 10 real example emails"; how the expert helped); `talk: docs/talk/storyline.md`
  ("built from about ten real example emails and calls with people in the industry"); open point 1 in
  `talk: docs/talk/README.md` and in GitHub issue #1 (no answer there yet).
- [P3] `b2: docs/DECISIONS.md`, "Decided at the kickoff on 20 Nov", K1 to K17 (K3: "Ammar builds with Claude in the
  night and puts it on GitHub. Anton reads it and can branch. Slides, paper and presenting: everyone."; K7: hidden
  rules in "about 2 of 10 emails"; K15: Anton).
- [P4] Branch `origin/paul/fresh-notes-pairs`, commits `b678f26` to `a58b9a2` (28 Nov); `paul: docs/PAUL_FRESH_HANDOFF.md`;
  `paul: results/paul_fresh_probe/REPORT.md`; `paul: src/argo/models/fresh_case_data.py`.
- [P5] `b2: docs/tuesday/professor-feedback.md`, line "Who".
- [P6] `a: docs/AI_USE_LOG.md`, entry of 24 Nov ("after Anton's questions on slide 3, the chart label ... was
  corrected"); `b2: docs/AI_USE_LOG.md`, 28 Nov 15:45; `b2: docs/plans/fresh-build-design.md`, section 7 ("decided by
  Ammar after Anton's questions and a course check").
- [P7] `b2: docs/DECISIONS.md`, log of 19 Nov ("with Ammar as tech lead for integration"); `a: CLAUDE.md`, "Who builds".
- [P8] `a: docs/COLAB_CHECK.md`, line 3 ("One builder (Ammar) with Claude") and section 8.
- [P9] `b2: docs/plans/harness-27nov.md`, H1; `b2: docs/plans/fresh-start-27nov.md`, section 4 ("all approved by
  Ammar, 27 Nov"); `a: PLAN_ABLATION.md`, decision box ("Decision 28 Nov (Ammar): two rules are out").
- [P10] `b2: docs/plans/night-28nov-watching.md`, section 1 ("Ammar's hypothesis"); `a: docs/AI_USE_LOG.md`, 28 Nov
  22:30 ("a teammate's idea: no reasons, more data") and 22:50; `a: PLAN_CENTRAL.md`, section 11.
- [P11] `talk: docs/talk/storyline.md` (the slide table and "Questions: who answers what") and
  `talk: docs/talk/README.md` ("Presenters: Ammar, Paul, Anton").
- [P12] `a: docs/AI_USE_LOG.md`, "What a person must check", point 6: "The code is from Claude".
- [P13] `git log --all --format='%an %ad %s' --date=short` (run 29 Nov, 01:30).

### To confirm

1. **Adam.** Is he on the team? The talk names three presenters (Ammar, Paul, Anton), and the cover slide has "all
   three names". The records show him in the team talk of 28 Nov, with a doubt about the data (27 Nov), and offering
   a GPU. They do not show him running the Colab check. If he is not on the team, a line of thanks could fit, for
   example: "We thank Adam for his questions about the data and the offer of a GPU."
2. **Paul's expert calls.** How many, with whom (the role only, no names), and did the experts check generated
   emails, or only explain how the work is done? (Open point 1 of the talk README; no answer in issue #1 yet.)
3. **Paul's branch.** Which parts were drafted with Codex? Who did the 14-case review? Will his cases be used in a
   run? The build reads them only if `fresh.practice.paul_pairs` names the file; on 29 Nov, 01:30 it is `null` in
   `b2: configs/fresh_look.yaml`.
4. **Anton.** What else did he do? A teammate liked "Anton's plan" on 24 Nov (`b2: docs/tuesday/professor-feedback.md`,
   team meeting), but the plan is not in the records. Did he use the branch `Anton_25Nov`?
5. **Try 6b** ran on "a second laptop" (M1 Max, 23 Nov, 14:15 to 16:27; `b2: README.md`, `b2: docs/RUN_TRY6.md`).
   Whose laptop, and who ran it? If it was a teammate, add it to their line.
6. **24 Nov.** Who presented the other slides? The guide of 23 Nov was a "presenter guide for Paul and Anton"
   (`a: docs/AI_USE_LOG.md`, 23 Nov 15:10).
7. **Reading the delta by hand.** Paul and Anton were each given 10 delta emails to read (`b2: docs/DELTA_LOOK.md`,
   27 Nov). The answers there are still empty. Was it done somewhere else?
8. **The proposal's roles.** The proposal gave Anton the fine-tuning and the weekly retraining. Since the kickoff,
   Ammar built them with Claude (K3). Should the report say so?
9. **The talk roles** are a plan of 28 Nov. Update them after the talk on 1 Dec.
10. **Outside check.** If Paul's contact checks the 15 cases of `a: OPERATOR_CHECK.md` (a draft of 29 Nov), add it
    to Paul's line and to the evaluation.

---

## Draft 3. AI use, and how we checked its output (DRAFT, for the team to confirm)

For the part "Contributions, AI use, and references". About half a page.

### Text for the report

We used Claude (Anthropic) through Claude Code, mostly the models Claude Opus 5.5 and Claude Fable 5.2 [A1]. At
Ammar's request, Claude wrote nearly all of our code, tests and team documents. It drafted the plans, counted and
analysed the data, and planned, built and reported six night runs of model jobs on the laptop (20 to 29 Nov). It
turned meeting transcripts (automatic, from Wispr Flow) into lists of feedback, and drafted the slides and the two
demo pages [A1, A2, A4]. Paul used Codex to draft seven review notes on his branch [A3]. Each AI task is logged
with its date in `docs/AI_USE_LOG.md` [A1].

How we checked the output:

- **Tests.** The linter and all tests must pass before every commit: 1,022 tests on 28 Nov [A5]. Many tests use
  small cases whose answers we worked out by hand [A6].
- **The wall.** The model may never see the hidden answers of the simulator. A test reads the code of the model side
  and fails if that code can reach them [A7].
- **Honest numbers.** Every number names its file and its n. An n below 20 is marked "too few to trust" [A8]. The
  exam world is sealed: it has been opened 0 times [A9].
- **Guesses first.** From 21 Nov on, Claude committed its guesses and pass bars before it saw any result, so git
  holds the time [A10]. Several guesses were wrong. For example, it guessed that the model told the rules would
  reach 85% after 100 to 200 cases; it reached 86% only after 800 [A11].
- **Separate reviewers.** Claude agents that had not written the code reviewed it before runs, and audited the
  numbers in our reports. They found real bugs. For example, the rule that picks the notes for an email matched the
  port name "Onne" inside the word "tonnes", and would have hidden a memo on about 93% of emails [A12].
- **People decide.** Ammar took the big decisions, each logged with its date, for example that the model, not plain
  code, must make the decision (27 Nov). Claude took small defaults and wrote each one down for review [A13].
- **The team reads the code.** Anton's questions led to two changes. Paul checked the practice cases with his own
  loader and his own training test [A14].

AI help also went wrong. On 20 Nov a training speed test in Claude's night run filled the laptop's 16 GB of memory
and froze it. Since then, every model job runs under a memory guard [A15]. We remain responsible for all of this
work, and each of us can explain the parts we present.

### Sources

- [A1] `a: docs/AI_USE_LOG.md` and `b2: docs/AI_USE_LOG.md`: one line per AI task, with the model ("Claude Opus 5.5",
  "Claude Fable 5.2"; early lines say only "Claude" or "Claude Code"). The demo pages: `~/argo-demo/docs/AI_USE_LOG.md`
  (23 Nov: Claude built the map demo and published it on Vercel at Ammar's request) and `talk: docs/AI_USE_LOG.md`
  (28 Nov 15:50: the mail demo). Nearly all code: `a: docs/AI_USE_LOG.md`, "What a person must check", point 6.
- [A2] The six nights with model jobs: 20 to 21 Nov (`a: docs/AI_USE_LOG.md`, the night-run row); 21 to 22 Nov (the
  ext runs: `b2: docs/writeup/PREDICTIONS_EXT.md`, commit `04d8efb` "Ext run finished: 24 jobs, 0 guard kills");
  23 to 24 Nov (`b2: docs/AI_USE_LOG.md`, 24 Nov 05:33); 24 to 25 Nov (25 Nov 01:20, stopped early); 26 to 27 Nov
  (27 Nov 03:50, 9 model jobs); 28 to 29 Nov (`b2: runs/watch-night/PROGRESS.md`). Not counted: 22 to 23 Nov, when
  no model job ran (commit `6c97a35`), and 27 to 28 Nov, when the night did not happen (`b2: docs/AI_USE_LOG.md`,
  28 Nov 10:00).
- [A3] `paul: configs/notes/look_paul_review.yaml`, line 2 ("They were prepared by Codex for Paul, not personally
  written by Paul or Anton"); `paul: docs/PAUL_DELTA_EXPERIMENT.md`, section 2 ("drafted by Codex").
- [A4] `b2: docs/tuesday/professor-transcript.md` (Wispr Flow, "Automatic transcript, copied as it came") and
  `b2: docs/tuesday/professor-feedback.md`; `b2: docs/AI_USE_LOG.md`, 24 Nov 10:15 (Claude pulled the two meetings
  from Wispr Flow and extracted every piece of feedback). The team talk of 28 Nov came as "a voice transcript that
  Ammar pasted" (`a: DISCUSSION_28NOV.md`; the tool is not named).
- [A5] `b2: docs/AI_USE_LOG.md`, 28 Nov 23:30: "make check (1,022 tests pass)". On 21 Nov there were 144 tests (gate
  G3, `a: docs/AI_USE_LOG.md`). The rule: `a: CLAUDE.md`, "`make check` ... must pass before every commit".
- [A6] For example `b2: tests/test_delta.py` ("with hand-computed answers"), `b2: tests/test_metrics.py`,
  `b2: tests/test_fresh_cards.py` ("Every expected value is worked out by hand"), `b2: tests/test_watch.py` ("every
  expected number is counted by hand").
- [A7] `b2: tests/test_wall.py`: it reads the syntax tree of every file in `src/argo/context`, `src/argo/models` and
  `src/argo/fresh`, and fails on an import of `argo.sim` or `argo.eval` or on a hidden type. `b2: tests/test_course.py`
  adds a text scan for hidden field names. The first wall review, by a separate agent, asked for stronger tests
  (`a: docs/AI_USE_LOG.md`, the night run).
- [A8] `a: CLAUDE.md`, rule "Honest numbers"; for example `b2: results/delta_scores_ext1.md` (right/n, paired 95%
  ranges, a mark for n below 20).
- [A9] `b2: docs/plans/harness-27nov.md` (sealed, "Opened 0 times"). `b2: src/argo/sim/course.py` writes each
  opening to `runs/exam_opens.log`, and that file does not exist (checked 29 Nov, 01:30).
- [A10] `b2: docs/writeup/PREDICTIONS_EXT.md` ("Written at 2026-11-21 23:48:10 PST, before results"),
  `PREDICTIONS_NIGHT2.md` (23 Nov 21:48), `PREDICTIONS_NIGHT3.md` (parts from 25 to 27 Nov, each with its time);
  `b2: docs/plans/night-28nov-watching.md`, section 7 (commit `0ffaea7` at 22:49:29 on 28 Nov; the night started at
  22:49). The first night (20 to 21 Nov) had no guess file.
- [A11] The guess: `b2: docs/plans/night-28nov-watching.md`, section 7 ("T is above 85% after about 100 to 200
  cases"). The result: `b2: results/watch/REPORT.md`, run T: 68% after 100 cases, 73% after 200, 86% after 800
  (n = 600). Other misses: `b2: docs/plans/harness-27nov.md` ("came in above my ranges"), `b2: docs/plans/night-25nov.md`,
  point 5 ("came in below my range").
- [A12] `b2: docs/AI_USE_LOG.md`, 24 Nov 00:16 (5 reviewers and 5 skeptics; the "Onne" in "tonnes" blocker), commit
  `43684ed`. Other reviews: 21 Nov, a separate agent checked the wall, and a second agent checked `docs/STATUS.md`
  number by number (8 fixes) (`a: docs/AI_USE_LOG.md`); 22 Nov, a 31-agent review of the Colab code and an audit of
  `docs/COLAB_CHECK.md` (27 confirmed findings, all fixed except splitting a few long sentences;
  `a: docs/AI_USE_LOG.md`); 24 Nov, a second agent found 22 problems in `docs/TRAINING_EXPLAINED.md`, all fixed
  (`b2: docs/AI_USE_LOG.md`, 24 Nov 10:40); 28 Nov, two design critics found 22 problems, each with its fix
  (`b2: docs/plans/fresh-build-design.md`, section 6.4), and the dry night found that a killed step ran twice, fixed
  with tests (`b2: docs/AI_USE_LOG.md`); 29 Nov, a review agent found that old notes were filed out of time order, so
  one rule was stored twice, fixed with a test (`b2: docs/AI_USE_LOG.md`, 29 Nov).
- [A13] Ammar's decisions: `b2: docs/plans/harness-27nov.md`, H1; `b2: docs/DECISIONS.md` (O1 to O3, P1, Q1);
  `a: PLAN_ABLATION.md`, decision box. Claude's small defaults, each written down: `b2: docs/plans/fresh-build-design.md`,
  section 6.2 ("Decided by default"); `a: PLAN_CENTRAL.md`, section 8.
- [A14] Anton: `a: docs/AI_USE_LOG.md`, 24 Nov; `b2: docs/plans/fresh-build-design.md`, section 7. Paul: commits
  `73aac3d` ("Validate and export fresh practice cases independently") and `00c1d0f` ("Add independent yes-no model
  training probe"); `paul: results/paul_fresh_probe/REPORT.md`. The agreement: K3 (Anton reads the code and can
  branch); the team meeting of 24 Nov ("everyone talks with Claude on their own to understand the model, and looks
  for parts that are right but not understood, or where Claude made things too easy",
  `b2: docs/tuesday/professor-feedback.md`).
- [A15] `a: docs/MEMORY_INCIDENT.md` (20 Nov, 23:44, 8 minutes into the speed test of the night run);
  `a: docs/AI_USE_LOG.md`, "What went wrong" (after the guard: 0 kills, highest job peak 4.54 GB).

### To confirm

1. **Model names.** The logs say "Claude Opus 5.5" and "Claude Fable 5.2". Use these names in the report?
2. **Paul and Codex.** Which product is "Codex", and which files on Paul's branch did it draft?
3. **Paul and Anton.** Did you use AI tools for your own parts? The team meeting of 24 Nov asked everyone to talk
   with Claude to understand the model. If you did, the report needs one line on it.
4. **Reading the code.** The records show the plan "each of us reads the code of the part we present"
   (`a: docs/AI_USE_LOG.md`, "What a person must check", point 6), but not that it was done. Do it before 11 Dec, or
   say in the report what was read.
5. **The test count** changes with every build. Take it from the last `make check` before the report.
6. **"Six nights"** and "several guesses were wrong": check the lists in [A2] and [A11].

---

## Notes for the lead session

- This text is not on disk yet: the harness blocks report files from helper agents. Save it as
  `/Users/ammaridriz/argo/REPORT_PARTS.md`.
- No line was added to `docs/AI_USE_LOG.md`. A line to add: "29 Nov 01:45 (Claude Opus 5.5, helper agent of the
  night workflow, branch d/colab-check): drafted `REPORT_PARTS.md` for the repo root, three drafts for the report
  (changes from the proposal, contributions, AI use and how we checked it), each with sources and a list to confirm.
  Read only in `~/argo-brain2`; no code changed, no model loaded. Not committed."
- The watching numbers in Draft 1 (item 6) and Draft 3 ([A11]) are from `b2: results/watch/REPORT.md` of 00:51. Runs
  W, T, F and W-yesno had ended by then; later runs may still change the report.
