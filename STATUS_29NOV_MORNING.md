# Argo: status on the morning of 29 Nov 2026

Written by Claude (Opus 5.5) at the end of the night, for Ammar, Paul and Anton. It follows
`STATUS_28NOV_EVENING.md`. Every number names its file. **All data is synthetic** (the Argo simulator).
Updated 29 Nov, 10:30: a start section for Paul and Anton, the rebuilt deck, and links to every file on GitHub.

Words: the **calculator** picks the ship that earns the most. A **delta email** is one where the calculator is wrong,
because an office rule applies; a **safe email** is one where it is right. A **card** holds the notes about one
customer, port or ship. **Weights** are the numbers inside the model; we train a small add-on (LoRA). **Replay**
means mixing old cases into new training.

## Paul and Anton: start here (about 20 minutes)

You have not seen the two nights yet. Read in this order:

1. Sections 1 to 3 of this file (5 minutes): what ran and what came out.
2. **The slides:** https://claude.ai/artifact/KdyUh2hf8VuR8VzMMLm2CD (open to anyone with the link). Since 29 Nov
   the deck follows
   [`storyline-29nov.md`](https://github.com/AmmarIdriz7/argo/blob/talk/final-presentation/docs/talk/storyline-29nov.md):
   5 main slides, 657 spoken words, 4:23 at 150 words per minute. Your text is in the speaker notes of each slide.
   That is the version to learn.
3. **The questions we may get,** with the answer and its file: section 6 of the storyline.
4. **The details, if you want them:** the main night,
   [`results/fresh/ANALYSIS.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/fresh/ANALYSIS.md),
   and the watching night,
   [`results/watch/ANALYSIS.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/watch/ANALYSIS.md).

Who says what in the talk (words counted in the deck on 29 Nov, seconds from the storyline):

| Who | Main slides | Spoken words | About | In the questions |
|---|---|---|---|---|
| Paul | 1 cover, 2 the question | 127 | 55 s | the data and the simulated company |
| Ammar | 3 approach, 5 why the weights lag | 283 | 115 s | the system and the training |
| Anton | 4 notes against weights, 6 takeaway and limits | 239 | 110 s | the numbers |

What each of you does before the talk on Tue 1 Dec:

- **Paul:** look at the deck and say yes or change it. Say whether the industry experts checked the emails: the
  slides say "built from calls with people in the industry", not "validated". Send
  [`OPERATOR_CHECK.md`](OPERATOR_CHECK.md) to the operator from the interviews (about 20 minutes for them).
- **Anton:** look at the deck and say yes or change it. Read the questions about numbers in section 6 of the
  storyline: you answer those.
- **Ammar:** sign up for the slot in bCourses by Mon 30 Nov, 12:00. Put the slides link (PDF or Google Slides) in
  the sign-up row by Tue 1 Dec, 8:00, open to the class and nsalehi@berkeley.edu.
- **All three:** rehearse once with a timer. Confirm the twelve "to confirm" points in
  [`REPORT_PARTS.md`](REPORT_PARTS.md).

## 1. In five lines

1. Two nights ran with the real model (Qwen2.5-3B-Instruct, 4-bit, MLX, LoRA): the **watching night**
   (22:49 to 04:54) and the **main night** (05:00 to 06:46). No crash, no memory-guard kill.
2. **Main night, "never the same mistake twice"** (`PLAN_CENTRAL.md`; only the operator teaches during the 8 weeks):
   with notes, Argo gets **88 of 91** delta emails right and breaks **1 of 231** safe emails. That is the ceiling
   when only the operator teaches: only the first email of each change stays wrong. The calculator gets 0 of 91 (`results/fresh/REPORT.md`).
3. **Weights learn part of it, and replay matters:** weekly training with replay gets 65 of 91 and breaks 6;
   without replay 51 of 91 and breaks **43**: from week 3 on it said no to every "May we take this request?" it
   was asked (177 of 177, counted in `results/fresh/ANALYSIS.md`).
4. **Watching night** (Ammar's idea: no reason, more data): the weights do learn the old rules from past choices
   alone, but they need thousands of cases, they learn the values they saw (no run refuses a 20-year-old ship),
   and 5 to 40 new cases do not teach a changed rule (`results/watch/ANALYSIS.md`).
5. **The answer to "notes or weights?":** notes for what is new and what changes (one sentence, from the first
   correction on); weights only with replay and with much data, for stable habits.

## 2. The main night (branch `fresh/model-first`, commit `7a2bea7`)

Look world ext-1, 8 test weeks, 322 counted emails: 231 safe, 91 delta (EU carbon and the named-ship rule are out).
One practice round before the weeks (6,000 made-up cases, 22 minutes). Source: `results/fresh/REPORT.md`,
`results/fresh/scores.json`, run folders `runs/fresh-r*-ext1-1/`.

| Check or run | Result |
|---|---|
| Untrained model, gate C (rules given) | 62 of 91 delta right, **30 of 231 safe broken**: not passed |
| Gate A after practice (reading made-up notes, n=600) | 98.7% of "no" caught, 0.7% wrong "no": passed |
| Gate C after practice (rules given) | 72 of 91 delta right, 3 of 231 safe broken: passed |
| **R1 frozen** (a correction goes nowhere) | 28 of 91 delta right, 0 safe broken |
| **R2 notes** (a correction goes on its card at once) | **88 of 91**, 1 broken |
| **R3 weights** (weekly training with replay, no note kept) | 65 of 91, 6 broken |
| **R5 weights, no replay** | 51 of 91, **43 broken** |
| **R4 both** | 88 of 91, 1 broken |

What else the files show (the grid: the same exam emails asked after every week, n of 12 to 15 per cell, too few to
trust one by one):

- **Without replay the first question breaks:** in R5 the age rule's exam emails fall to 0 of 12 at the end (best
  earlier 7 of 12); with replay (R3) they stay at 12 of 12. The checked analysis shows why: from week 3 on R5 said
  no to every first question (177 of 177), so the age was never even asked. So this is damage from training without
  replay, but not proof that the age rule itself was forgotten.
- **The weights learn one answer per card:** in R3 and R5, Parana's allowed ships are 0 of 15 right at the end;
  with notes (R2) 15 of 15. R3 refused every Parana request at the first question from week 4 on (34 of 34): right
  where no ship was allowed, wrong on the rest.
- **The weights hurt an old rule:** the ballast rule is 5 of 15 in R3 and R5, 15 of 15 in R2.
- **Before and after the first correction** (R2 and R4): closed port 0 of 1, then 19 of 19; Parana 0 of 1, then 27 of
  27. One repeat mistake in R4 (ballast, week 3).
- **Letting go:** the one broken safe email of R2 and R4 is REQ-01811 (5 Nov, Alexandria to Onne), the first
  Alexandria email after it reopened. The operator said so; a second note ("the port has reopened") went on the
  card next to the "closed" note, and the later Alexandria emails were right. R3 breaks 6 safe emails, among them
  two Alexandria emails after the reopening and one Parana email (counted from `runs/fresh-r*-ext1-1/log.jsonl`).

The full analysis, checked by two adversarial agents: `results/fresh/ANALYSIS.md`. If that file is missing, the
morning workflow did not finish; `results/fresh/REPORT.md` has every number.

## 3. The watching night (same branch, commits `da5f0af` and `d86b860`)

Question: can the weights learn the three old rules from the operator's past choices alone, with no rule and no
reason in the prompt? 50 new worlds of the same generator (40 for training, 10 for testing); the look, check and
exam worlds were not touched. Source: `results/watch/ANALYSIS.md` (checked by two adversarial agents) and
`results/watch/REPORT.md`.

- **Yes, slowly.** W (5,886 balanced cases) passes the plan's four main bars only after 1,600 to 3,200 cases. After
  200 cases it catches 4 to 23% per rule, and a new rule gets only 14 to 28 emails in the 8 weeks.
- **It learns the values it saw, not the rule.** Training only refused ships of 16 and 17 years. No run refused a
  20-year-old ship for Anatolia (0 of 20 in each of six runs). With about four times the data (W-big, 22,452
  cases) it reaches 18 and 19 years and the exact closure window, but not 20 and 22.
- **Being told helps early:** T (the rules written in the prompt) 85.7% against W 69.8% after 800 cases (n=600).
- **A changed rule:** 5 to 40 new Parana cases on top of W did not teach "no scrubber ships"; the model moved toward
  "no" for every Parana ship.
- **Noise:** W again with another order (W-rep) differs by several points at the same number of cases, so small
  differences between runs are not findings.

## 4. The open points of 28 Nov, closed

| Open point (where) | Closed how |
|---|---|
| One central thing (`STATUS_28NOV_EVENING.md`, section 8) | "Never the same mistake twice", `PLAN_CENTRAL.md`: built and run (section 2 above) |
| The critique: no continual learning (same file, section 6) | The weights change during the 8 weeks; forgetting and replay are in the main runs; three rules and one reopening are taught by corrections |
| Cards only, or both memories (`DISCUSSION_28NOV.md`, 5.1) | The data: R4 = R2 (88 of 91 each). The notes carry the result; the weights are the comparison |
| A raw 7-day buffer, or cards (5.2) | Cards, as built. A raw buffer was not tested; next step only if there is time |
| Which generic benchmark (5.3) | The calculator (the only baseline), R1 frozen (the version without adaptation the rubric asks for), the untrained model (gates B0 and C0) |
| More synthetic data (5.4) | Only for the watching test: more worlds of the same generator. The test worlds stayed as they were |
| Anton was not in the talk (5.5) | This file and the talk proposal `docs/talk/storyline-29nov.md` (branch `talk/final-presentation`) |
| No reason, more data (Ammar, 28 Nov night) | Tested in the watching night (section 3) |
| The defaults of `PLAN_CENTRAL.md`, section 8 | All ran as written: only the operator teaches, weekly training as built, replay as built, one gate B, R4 last |
| `PLAN_ABLATION.md`, section 12 | 1 (ask about every ship): not run. 2 and 3 (rules only in the weights): answered by the watching night. 4 (no feedback on left-out emails): built (`operator.rules_out`) |

## 5. Course check (29 Nov, morning)

**Verdict: on course.** The headline comes from the model, it learns after deployment, and the three course
memories are compared with results.

| Check | Status | Evidence |
|---|---|---|
| 1 The model does the work | met | every answer is the model's yes or no; R1 to R5 in `results/fresh/REPORT.md` |
| 2 It learns after deployment | met | R2: 0 of 1 then 27 of 27 (Parana), closed port 0 of 1 then 19 of 19 |
| 3 Notes, weights and replay compared | met | R2, R3, R5, R4: 88, 65, 51, 88 of 91; 1, 6, 43, 1 broken |
| 4 All on the delta, the delta explained | partly | per rule and the funnel in `REPORT.md`; the watching analysis; the paper text is not written yet (F10) |
| 5 The test is clean | partly | look world only; the check world (ext-seed2) and the sealed exam world did not run yet |
| 6 Reliable, controllable, useful | partly | 1 of 231 safe broken; a person outside the team has not looked yet (`OPERATOR_CHECK.md` is ready) |
| 7 The team can explain it | open | Paul and Anton have not seen the night yet; the start section at the top of this file says what to read and who says what |
| 8 Deliverables and dates | partly | talk Tue 1 Dec (2 days), report Fri 11 Dec (12 days); the deck has the numbers and 5 main slides (4:23 of speech); the sign-up and the shared link are still open |

## 6. To do, in order

1. **Sign up for the talk slot by Mon 30 Nov, 12:00** (a person, in bCourses).
2. **Slides:** done on 29 Nov. The live deck has the numbers and follows `docs/talk/storyline-29nov.md` (5 main
   slides, 4:23 of speech; branch `talk/final-presentation`, commit `d55a7ee`). Paul and Anton say yes or change
   it. Share the link with the class and nsalehi@berkeley.edu by Tue 8:00.
3. **Paul:** send `OPERATOR_CHECK.md` to the operator from the interviews (about 20 minutes for them).
4. **All:** confirm `REPORT_PARTS.md` (changes from the proposal, contributions, AI use). Twelve points say "to
   confirm".
5. **Before 11 Dec:** R1 to R5 on the check world ext-seed2; the sealed exam world once, with the guess written
   first; the paper (`RELATED_WORK.md`: every source opened and then checked by a second agent; the professor's
   company of point F12 was not found).

## 7. Files

Each file is on GitHub; the branch is in brackets. Locally, `fresh/model-first` is in `~/argo-brain2` and
`talk/final-presentation` in `~/argo-talk`.

| File | What |
|---|---|
| [`PLAN_CENTRAL.md`](PLAN_CENTRAL.md) (this branch) | the plan that ran |
| [`RELATED_WORK.md`](RELATED_WORK.md) (this branch) | prior work, every source opened and checked |
| [`OPERATOR_CHECK.md`](OPERATOR_CHECK.md) (this branch) | 15 emails for a real operator to check |
| [`REPORT_PARTS.md`](REPORT_PARTS.md) (this branch) | drafts: changes from the proposal, contributions, AI use |
| [`results/fresh/REPORT.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/fresh/REPORT.md), [`ANALYSIS.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/fresh/ANALYSIS.md) (`fresh/model-first`) | the main night |
| [`results/watch/REPORT.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/watch/REPORT.md), [`ANALYSIS.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/watch/ANALYSIS.md) (`fresh/model-first`) | the watching night |
| [`results/TECHNICAL_REPORT.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/TECHNICAL_REPORT.md) (`fresh/model-first`) | both nights under the hood, for a reader outside the team and their AI agent: the code, replay in R3 against R5 week by week, the file behind every number |
| [`docs/plans/night-28nov-watching.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/docs/plans/night-28nov-watching.md) (`fresh/model-first`) | the watching plan |
| [`docs/talk/storyline-29nov.md`](https://github.com/AmmarIdriz7/argo/blob/talk/final-presentation/docs/talk/storyline-29nov.md) (`talk/final-presentation`) | the talk as built in the deck: who says what, the questions |
| [`docs/talk/README.md`](https://github.com/AmmarIdriz7/argo/blob/talk/final-presentation/docs/talk/README.md) (`talk/final-presentation`) | the talk's start page: every link, how to change a slide |
