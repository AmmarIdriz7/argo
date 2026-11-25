# Decisions

Short log of choices that affect more than one workstream. New entries at the bottom. Change a decision by adding a new entry, not by editing an old one.

## Proposed on 19 Nov, to confirm at the kickoff on 20 Nov

| ID | Decision | Proposed default | Why | Owner |
|---|---|---|---|---|
| D1 | What every system sees | The request and the candidate ships with live position and free date. The fleet table is input, not learned memory. | Without it the task is impossible, and it would turn V1 into a memory test instead of a decision test | Ammar |
| D2 | What V3 adds | Handbook rules, current news, lexicon. Facts update at once. No learning from corrections. | Separates "has the facts" from "learns from feedback" | Ammar |
| D3 | The world follows the operator | The ship that goes is always the oracle's pick | Every system then answers the same requests on the same fleet | Paul |
| D4 | Right means exactly the oracle's pick | No "close enough" set. Near-ties are filtered out when requests are generated. | Keeps the metric simple and the world identical across systems | Paul |
| D5 | How the model answers | Log-probability over option labels, not free text | Top-1 and top-3 without parsing. The reason is generated separately, for the demo only. | Anton |
| D6 | Model | A 1.5 to 4 billion parameter open instruct model, 4-bit, run and fine-tuned with MLX on our laptops. Exact model after the speed test (D0). | Free, local, fits 16 GB | Anton |
| D7 | Blacklisting in week 7 | Learned only through corrections, not announced | Gives a second stated rule and matches how it happens in practice | Paul |
| D8 | News is free text | No structured payload on news items | The system has to read, as a real one would | Paul |

## Open

| ID | Question | Needed by | Who decides |
|---|---|---|---|
| O1 | Which day do we present, 1 or 3 Dec? | 24 Nov | whoever hears first |
| O2 | The second pattern in week 4: what is it? | 23 Nov, or drop it | Paul, with the expert if possible |
| O3 | Does the instructor expect a particular writeup format or length? | 24 Nov, ask at the studio | Ammar |
| O4 | Is the `full` tier affordable, or do we report `dev` with three seeds? | 25 Nov, after D0 and D3 | Anton |
| O5 | Who presents which slide? | 29 Nov | all |

## Log

- **19 Nov.** Repo, contracts and plan created. Roles as on the proposal deck, with Ammar as tech lead for integration.
- **20 Nov, kickoff (Paul, Anton, Ammar).** The decisions below replace the 19 Nov proposals where they differ. Source: `docs/NIGHT_RUN.md`, A2.

## Decided at the kickoff on 20 Nov

| ID | Topic | Decision | Said by |
|---|---|---|---|
| K1 | How much we build | Big. All versions from the proposal, plus the extras. We aim for A+. | all |
| K2 | The extra (a note moves from notebook to brain) | Simple version only. It must exist and run once. It does not have to work well. | Anton |
| K3 | Who builds | Ammar builds with Claude in the night and puts it on GitHub. Anton reads it and can branch. Slides, paper and presenting: everyone. | all |
| K4 | Does Argo sort by itself (notebook or brain)? | Yes. | all |
| K5 | What a habit is | A preference of the person ("I trust this company"), not a price. It shows only in corrections. The scrubber rule is our silent habit. | Anton, Paul |
| K6 | Maths | Argo does not calculate. A calculator gives the numbers per ship. | Paul, Anton |
| K7 | Hidden rules | About 2 of 10 emails, as in Paul's data. Not higher. | Paul |
| K8 | Emails per week | Keep 43. Add more later only if needed. | Paul |
| K9 | Exam emails per change | Paul's version 2 has 500 (50 per change plus controls). | Paul |
| K10 | Final test | One company for now. Ask the professor on Tuesday. | Anton |
| K11 | Forgetting | Run the brain two times: with replay and without. | Ammar |
| K12 | Wrong corrections, undo | A limit of the project. We write about it, we do not build it. | Anton, Ammar |
| K13 | Alarm | One number only: how often the person accepts Argo's suggestion. No dashboard. | Anton |
| K14 | Model | Small open model on the laptop (Qwen). Cloud only if the laptop is too slow. | Anton, Ammar |
| K15 | What matters most | "We start and it is bad. With our changes it gets better." | Anton |
| K16 | Experts | Paul asks for 2 or 3 calls next week to check the pretend data. | Paul |
| K17 | Tuesday 24 Nov | 1 or 2 slides: what, where we are, next, questions. No video. | Anton, Ammar |

What this changes from 19 Nov: Paul's simulator in `argo-sim/` replaces our own simulator (D3, D4, D7, D8 no longer apply as written; for example the blacklisting is a memo in week 4, and news has a hidden `structured` part). D5 (answer by log-probability over labels) and D6 (small local model with MLX) stay.

## Decided by the lead during the night run, 20 to 21 Nov

Source: `runs/night/STATE.md`. "Lead" means the main Claude session that ran the night.

| ID | Time | Decision | Why |
|---|---|---|---|
| N1 | 20 Nov 23:40 | Run on Paul's version 1. | The Drive download was byte-identical to version 1 and had no `DATA.md`. |
| N2 | 23:40 | Ship table numbers from `ship_evals`, only through a fixed list of allowed fields. | Version 1 has no `voyage_estimates`. |
| N3 | 23:40 | Our operator wrapper makes the scrubber correction silent: "No. Take {ship}." | Same behaviour as Paul's planned version 2. |
| N4 | 23:40 | Change exams do not exist in version 1. Use the weekly exam emails split by `rules_applied`, and report n. | |
| N5 | 23:40 | History `operator_note` is passed to Argo as text. | Paul's README names it as the place where the ballast habit can be found. |
| N6 | 21 Nov 00:00 | Memory guardrails after the crash (see `docs/MEMORY_INCIDENT.md`). | The laptop froze at 23:44. |
| N7 | 00:17 | Model: Qwen2.5 3B, 4-bit. Fallback to 1.5B if needed. | It fits time and memory (`results/speed.json`). Licence: qwen-research, named in the report. |
| N8 | 00:17 | No nickname column in the ship table. | It equals the hidden lexicon and would give the nickname exam away. |
| N9 | 00:17 | No EU carbon cost column. | `ets_cost_usd` is 0 before the memo, so it gives the date away. |
| N10 | 00:17 | News and documents are visible when `available_at` is not later than the email's `received_at`. | Same rule for every system. |
| N11 | 00:17 | Training prompts stay at 1024 tokens or less. Count dropped examples. | Memory rule B1a. |
| N12 | 01:24 | The guard holds one lock file: only one model job at a time on the laptop. | One model at a time (16 GB). |
| N13 | 04:45 | V2 adapter = step 364, learning rate 2e-5. | Best on `history/dev` (`runs/brain/CHOICE.json`). |
| N14 | 04:45 | V3 and V4a run on the base model. Also a second variant on the V2 adapter. | The notebook adapters did not follow notebook lines (obey test under 80%, `runs/brain/CHOICE.json`). The variant keeps V4a vs V4c fair. |

## Decided on 23 Nov 2026 (overnight run of the 3B brain)

| ID | Date | Decision | Who |
|---|---|---|---|
| O1 | 23 Nov 2026 | Ammar approves tries 6 and 7 for the 3B brain, beyond the stop rule of 4 tries (`docs/plans/overnight-3b.md`). After try 7 the stop rule of that plan holds: no 80% obey, no more tuning of the 3B brain. | Ammar |
| O2 | 23 Nov 2026 | Try 6b (no distractor notes) as a test run, beside try 6. Tries 6 and 6b may run on other team laptops (Apple silicon, 16 GB), through the guard. | Ammar |
| O3 | 23 Nov 2026 | New test-week runs in the night of 23 to 24 Nov with the four quick fixes (`docs/plans/night-23nov.md`). Ammar: "can you just do fully new test and run them overnight", "I want whatever quick fixes we have discussed before also in the plan for tonight", and he starts the night himself. What this changes in our own rules, as Claude read the instruction (Ammar can undo it; the runs have new ids and replace nothing): (a) one more training run, try 8, beyond the stop rule of O1; (b) try 6b with the note rule and the weekly retraining with every surprise 10 times run on the test weeks without passing all four gates; (c) the shuffled-table gate R2 is reported, not required, because the table is always sorted in the test weeks; (d) "fooled" is reported in three ways: the old way, paired (the answer changes when the note is added), and on near misses; (e) try 8 runs on the test weeks only if it passes R1 and R3; the better notebook model is chosen on old emails, never on the test weeks. Guesses for every run are committed before the start (`docs/writeup/PREDICTIONS_NIGHT2.md`). | Ammar; details by Claude |

## Decided on 24 Nov 2026 (sharing runs and weights with the team)

| ID | Date | Decision | Who |
|---|---|---|---|
| P1 | 24 Nov 2026 | The run records in `runs/` are in git (configs, logs, answers, scores, gates; `runs/README.md`). The four trained adapters that the configs and slides use are in git too: `runs/brain2/{try4,try5,try6b,try8}/best/adapters.safetensors`, 13 MB each, listed as exceptions in `.gitignore`, and the training data of try 4, 5 and 8 (`runs/brain2/<try>/work/data/train.jsonl`, about 5 MB each). The 90 weekly adapters (1.1 GB) are on the GitHub release `weights-2026-11-24`, not in git: git keeps every version of a file forever, so every clone would grow by 1.1 GB. Still not shared: the checkpoints between the best ones, the first-night weights, and the base model (it downloads from Hugging Face). Ammar: "can we build it so that Paul and Anton also can look at the model weights and, if necessary, also understand how the training works". Guide: `docs/TRAINING_EXPLAINED.md`. This is an exception to "never commit model weights" in `CLAUDE.md`, written there too. | Ammar |

## Decided on 25 Nov 2026 (the delta plan starts tonight)

| ID | Date | Decision | Who |
|---|---|---|---|
| Q1 | 25 Nov 2026, 00:15 | Ammar says go on `docs/plans/delta-plan.md` and asks Claude to start a night itself: "you can start tonight as we just need to have some improvements. Consider also the improvement plan and feedback, all of it detailed, and complete something overnight [...] Don't ask for permissions, just do it." Claude reads this as yes to the plan's suggestions: D1 (look world = ext-1, a sealed exam world `ext-seed3` that only final runs open) and D2 (training of the 3B brain is open again for step 4, at most 4 tries; tonight uses 2, T1 and T2). For D4 Claude writes one set of hand notes tonight, as an extra, from the public material of the look world, and the files say who wrote them. Paul and Anton's own notes still run as step 2 of the plan, after Wednesday night. Plan of the night: `docs/plans/night-25nov.md`. | Ammar; details by Claude |
