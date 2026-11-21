# Night run plan

**Night of Fri 20 Nov to Sat 21 Nov 2026. Status: plan only. Nothing in this file is built yet.**
The run starts when Ammar gives the start sentence in A8.

Sources, in this order when they disagree:
1. What Ammar wrote after the meeting ("everything done in that run", check-in with the professor on Tue 24 Nov).
2. The kickoff transcript (Wispr Flow, 20 Nov, 58 minutes).
3. The answers on the kickoff sheet.
4. Paul's two messages after the meeting (20 Nov): the calculator numbers are already in his data, and a new data version is in the Drive folder.

---

## Part A. For the team (simple words)

### A1. What this is

One long run in the night. Claude builds all of Argo on Ammar's laptop, from Paul's data.
In the morning we can press **play** and watch 8 pretend weeks: emails come in, Argo suggests a ship, the person corrects it, Argo learns.
We see the numbers before and after. Then we know what works, what does not, and what to ask the professor on Tuesday.

Anton said in the meeting: tonight is first about building everything around the model, so it all stands and we can run the script again. The plan follows this. The order is:

1. **First everything around the model** (must be done by morning).
2. **Then the model runs** (as far as the night gets us).
3. **When Paul sends new data, one command runs it all again.**

### A2. What we decided at the kickoff

| Topic | Decision | Said by |
|---|---|---|
| How much we build | Big. All versions from our proposal, plus the extras. We aim for A+. | all |
| The extras (a note moves from notebook to brain after some time) | Simple version only. It must be there as an idea and run once. It does not have to work well. | Anton, sheet note |
| Who builds | Ammar builds with Claude in the night. Ammar puts it on GitHub. Anton reads it and can branch. Slides, paper and presenting: everyone. | all |
| Does Argo sort by itself (notebook or brain)? | Yes. "If we can do this, it is great." | all |
| What is a habit? | Not the fuel price. A habit is a preference of the person: "I trust this company", "I like these ships". It shows only in corrections. Paul's new data has one: the scrubber rule is now silent. The person only says "No, take X." | Anton, Paul |
| Maths | Argo does not calculate. A calculator gives the numbers for each ship, like in the real tool Paul showed. Nothing new has to be calculated: Paul's new data has the numbers in every email (`voyage_estimates`). | Paul, Anton |
| Hidden rules | 2 of 10 emails, as in Paul's data. Realistic. We do not push it higher. | Paul |
| Emails per week | Keep what we have (43). Add later only if needed. | Paul |
| Exam emails per change | Done. Paul's new data has 500 change exam emails: for each change 50 emails where the change decides the answer, plus control emails. | Paul |
| Final test | One company for now. We ask the professor on Tuesday. | Anton |
| Forgetting | Run the brain two times: with replay and without. | Ammar |
| Wrong corrections, undo | A limit of our project. We write about it. We do not build it. | Anton, Ammar |
| Alarm | Only one number: how often the person accepts Argo's suggestion. If it drops, something changed. No dashboard. | Anton |
| Model | Small open model on the laptop (Qwen). Cloud only if the laptop is too slow. | Anton, Ammar |
| What matters most | "We start and it is bad. With our changes it gets better." | Anton |
| Experts | Paul asks for 2 or 3 calls next week to check the pretend data. The professor said: pretend data is fine, expert interviews would be great. | Paul |
| Tuesday | 1 or 2 slides: what the project is, where we are, what is next, our questions. No video. | Anton, Ammar |

How the team wants Claude to work (from the meeting): fewer questions, decide the small things, build it in one go, do not make the project bigger with many side features.

### A3. What you find in the morning

1. **A play page.** One file you open in the browser. Press play: week 1 to week 8. You see each email, the ships, Argo's choice, the correction, what Argo wrote in its notebook, and the score per week. You can put two versions side by side (before and after).
2. **The numbers.** One table: every version of Argo, how often it was right, per week and in total.
3. **A short morning report** in simple words: what ran, what did not, what surprised us, what to decide.
4. **A page for Tuesday:** text for 1 or 2 slides and our questions for the professor.
5. **A page for Paul:** which numbers Argo uses, what we hide, what we still need.
6. **One command** that runs everything again when Paul sends new data.

### A4. What can go wrong (honest)

- **We do not know how fast the laptop is.** The run measures it first. If it is slow, some brain runs will be small or missing. The report will say exactly which.
- **The silent habit has very few examples.** In the 8 weeks the person corrects the scrubber rule only 7 times. The brain will probably not learn it from 7. Paul asks if he should add more Parana emails. Our answer is yes (A5).
- **Numbers per change are safer now.** With 50 exam emails per change a number can be wrong by about ±14 points, not ±30 as before.
- **In the stream itself only one change has many emails:** the 8 new ships in week 3 (116 emails where a new ship is the right answer). This is our best test for the brain.
- **A small model may not read its notebook.** After training on old emails it may ignore new notes. The run tests this early and has a fix (B4.6).
- **Claude's subscription has a limit.** If it is reached, the building stops for some hours. Jobs that already run on the laptop continue. In the morning Ammar says "continue".
- **Every number in the report comes from a real run.** If something did not run, the report says so. Nothing is made up, also not for the extras.

### A5. For Paul

Thank you for the new data version. This is settled now:

| Point | Status |
|---|---|
| Calculator numbers | We take `voyage_estimates` from the request files, as you say. If we ever have to use `ship_evals`, we leave out `hidden_exclusion`, `score` and `ets_cost_usd`. |
| Label files | Used only for the target answer in training and for scoring. Plus `cargo` and `charterer`, which you allowed. |
| Email already read correctly | OK from you. We name it as a simplification in the paper. |
| At most 8 ships, sorted by money | OK from you. The right ship is always in the best 8 (once at place 6). |
| Exam emails per change | Done: 500 change exam emails. |
| A habit that nobody says | Done: the scrubber rule is silent. |
| What each field means | Done: `DATA.md`. The run reads it first. Where it differs from this plan, `DATA.md` wins. |

**Your open question: more Parana emails in the stream? Our answer: yes.**

- With 7 corrections the brain cannot learn the habit. Then the one thing the brain could do better than the notebook is missing, and "Argo sorts by itself" has nothing to show.
- Aim for about 30 stream emails where the scrubber rule decides the answer. That is 4 to 5 per week from week 2. In the version we have here it decides 11 and is corrected 7 times.
- Keep everything else the same. Hidden rules should stay under about 3 of 10 emails.
- If the new version is not ready when the night run starts, the run uses the version it has. When yours comes, one command runs everything again.

### A6. Questions for the professor on Tuesday (first draft)

1. We test on one pretend company. Is that enough, or do you want a second one as a final test that we open only once?
2. For each change we have 50 extra exam emails plus control emails, like an eval set. Is this a good way to measure?
3. Wrong corrections and undo: is it fine to describe this as a limit, or should we show it?
4. Our data is pretend data. We plan 2 or 3 expert calls to check it. What would convince you?
5. The model does not do the voyage maths. A calculator gives the numbers. Is that fine for this course?
6. Which day do we present, 1 or 3 December? Is there a wanted format or length for the paper?

The run adds questions that come from the real results.

### A7. Before you go to sleep (Ammar)

1. **Laptop:** power cable in, lid open. The run keeps the laptop awake by itself. A closed lid would put it to sleep.
2. **Close heavy apps.** The model needs the memory (16 GB). Close Chrome, Teams, Spotify, Preview, Figma and extra Terminal windows. Keep only the one Claude window. (On 20 Nov the first try froze the whole laptop after 8 minutes because the memory was full. See B1a. The run now has a memory limit and a guard, so this should not happen again.)
3. **Folder:** the run copies the project to `~/argo` and works there. Reason: your Desktop is managed by iCloud, and today macOS blocked Claude from reading the Desktop for some minutes. In a night run this would stop everything. The Desktop copy is not deleted.
4. **Get Paul's new data.** Download `argo-sim.zip`, `README.md` and `DATA.md` from the Drive folder "Argo course simulator" and put them in the project folder (`argo/`). Claude cannot open the Drive. The run checks the new version with Paul's own checker and then uses it. Without this step the run uses the older version from 19 Nov.
5. **By starting you say yes to:** installing Python packages, downloading 1 or 2 open models (about 1 to 2.5 GB each), and saving the work as local commits on a branch. Nothing is pushed to GitHub. Nothing is paid.

### A8. How to start

Write this to Claude:

> Run the night plan in docs/NIGHT_RUN.md. Go. Morning is 08:00. Use parallel agents only where the plan allows it, and follow the memory rules in B1a.

Change the time if you get up later. The plan limits helpers to 2 at a time while a model runs (B1a), so the laptop does not run out of memory.

---

## Part B. For Claude (the run)

### B1. Rules that always hold

1. **Paul's folder `argo-sim/` stays byte-identical.** Never edit it. Read it through our own code. Problems go into `docs/FOR_PAUL.md`.
2. **The wall.** Code in `src/argo/context` and `src/argo/models` never sees hidden things: label files, `events.json`, reason codes, `structured` fields, `hidden_exclusion`, `score`. Only the harness joins public and hidden. A test enforces this (extend `tests/test_contracts.py`). Paul's rule: label files are used only for the target answer in training and for scoring. The one exception he allowed is `cargo` and `charterer`.
3. **Score first, then feedback.** Argo answers, the answer is saved, then the operator replies. Exam emails never give feedback and are never training data.
4. **Tune only on history.** Prompt, model and training settings are chosen on `history/dev`. Freeze the config (write its hash) before the first stream run. Every later run on the stream is counted and named in the report.
5. **No paid API, no cloud sign-up, no purchase.** The experiment runs only on the laptop.
6. **Git:** work on branch `night/2026-11-20`, local commits after each phase. No push, no merge to `main`, no force.
7. **Honest numbers.** Every number in a report comes from a file in `runs/`. Show n next to it. Mark n below 20 as "too few to trust". Mark the tier (smoke, dev, full). If a system did not run, say so.
8. **Stuck three times on the same thing:** write it in `runs/night/STATE.md`, cut by B7, move on.
9. **Language:** files for the team (`STATUS.md`, `tuesday/`, `FOR_PAUL.md`, the play page) are in very simple English. Code and comments are normal.
10. **One model process at a time** (16 GB). All model jobs go through the queue (B6).
11. **Memory rules in B1a always hold.** No model code runs outside the guard. If a rule in B1a and any other part of this plan disagree, B1a wins.

### B1a. Memory guardrails (added after the crash on 20 Nov)

**What happened.** On 20 Nov at 23:44, 8 minutes into P2, one Python process with MLX grew to 11.4 GB. About 6.5 GB more was wired for the GPU, and about 8 Claude agents used another 3 GB. The laptop has 16 GB, shared by CPU and GPU. macOS ran out of memory, the laptop froze and needed a hard restart. A Qwen 1.5B or 3B model in 4-bit needs only about 1 to 3 GB, so the cause was the test setup (too much input at once, no limit) and not the laptop. The test script was in `/tmp` and was lost.

**Budget for 16 GB:**

| Part | Max |
|---|---|
| Model process (MLX, CPU and GPU together) | 7 GB |
| Claude sessions and agents | 3 GB |
| macOS and the rest | 6 GB |

**Rules:**

1. **Hard limit inside every model process.** The first lines of every script that loads a model set an MLX memory limit of 7 GB and a wired (GPU) limit of 6 GB. Check the function names in the installed MLX version first (candidates: `mx.set_memory_limit`, `mx.set_wired_limit`, or the same under `mx.metal`). If no such limit exists in the installed version, stop and write it in `STATE.md`. Do not run models without a limit. Measured at the start of the run (21 Nov, 00:01): the MLX limit is soft. A single 1.5 GB array still gets allocated under a 0.5 GB limit. The limit only makes MLX free its cache earlier. So the guard (rule 2) is the real protection, and the MLX limit is the second line.
2. **Guard outside the process.** Every model job runs as a child process of `scripts/guard.py`. The guard checks memory every 2 seconds (`psutil`, or `vm_stat` and `memory_pressure`). It measures the job by macOS `phys_footprint` (plain RSS does not show MLX's GPU memory: a 1.5 GB MLX array showed 0.03 GB RSS). It kills the job when the job uses more than 8 GB, or when free memory falls below 1.5 GB, or when macOS memory pressure is "critical". It writes the reason, the peak memory and the last input to `runs/night/guard.log`. `scripts/queue.py` only starts jobs through the guard.
3. **Write the guard first and test it.** Before any model loads, run a fake job through the guard that grows a big list step by step. The guard must kill it at the limit. Only then go on. A unit test does the same with a small limit.
4. **Small inputs.** Batch size 1 for inference and training. LoRA: batch size 1, max sequence length 1024 tokens (check the real prompt length first, cut the prompt if it is longer, and log how many prompts were cut), at most 8 LoRA layers, gradient checkpointing on if the installed `mlx-lm` has it. Never put all emails into one call.
5. **Grow step by step.** Speed test order: 1 email, then 5, then 20, then the 50-step LoRA test. Log peak memory after each step. Go to the next step only if the peak is below 5 GB. The 3B model is tested only if the 1.5B peak in LoRA training is below 3.5 GB.
6. **Few agents while a model runs.** While any model job runs: at most 2 helper agents besides the main session. Without a model job: at most 3 (B8). No workflow with more agents.
7. **Scripts in the repo, not in `/tmp`.** Every script that runs goes into `scripts/` (or `src/`) and is committed, so a crash does not delete it.
8. **After a guard kill:** do not restart the same job with the same settings. Halve the batch or sequence length, or switch to the smaller model, and write the change in `STATE.md`. After 2 kills of the same job, cut it by B7 and move on.
9. **Memory in the report.** `runs/speed.json` and the morning report list peak memory per job and every guard kill.

### B2. What exists now

- Repo at `~/Desktop/bcourses/argo`, branch `main`, one commit, private on GitHub. Not committed: `argo-sim/` (Paul's delivery), a `.gitignore` line for the zip, a ruff exclude in `pyproject.toml`, this plan.
- Contracts in `src/argo/schemas.py` and `src/argo/interfaces.py`, written before Paul's data existed. They assume one discharge port, a freight on every request and a different world file. They must change (P1).
- Empty packages: `src/argo/sim`, `eval`, `context`, `models`. 7 contract tests pass.
- Docs from 19 Nov (`PROJECT_PLAN.md`, `EXPERIMENT_DESIGN.md`, `DATA_STRATEGY.md`, workstream briefs) describe a simulator we no longer build. They are partly out of date (P8 fixes them).
- A speed script from 19 Nov in the session scratchpad (`bench_speed.py`). Reuse the idea, check it first.
- Known Mac problem: Python skips the editable-install `.pth` in synced folders. Use `PYTHONPATH=src` (already in the Makefile).

**Paul's data. There are two versions.**

- **Version 1 (19 Nov)** is in `argo-sim/` now. We checked it on 20 Nov: his validator passes (129,791 checks), the rebuild is byte-identical. The numbers and tables below are from version 1.
- **Version 2 (20 Nov, evening)** is in the Drive folder "Argo course simulator": `argo-sim.zip`, `README.md`, `DATA.md`. It is not in the repo yet and we have not checked it. Ammar downloads it before the start (A7). P0 swaps it in. Paul says it has:
  - `voyage_estimates` in every request: cost, hire, break-even, result and ETS for each sensible ship, without `hidden_exclusion` and `score`
  - 500 change exam emails: for each change 50 emails where it decides the answer, plus mostly 50 similar control emails
  - a silent scrubber rule: the operator only says "No, take X."
  - 100 nickname questions (before 40)
  - `DATA.md`, which explains every field
  - in total 2,514 emails with the right answer: 1,138 training, 238 dev, 343 stream, 197 weekly exam, 98 old-skills exam, 500 change exam. Also 22 ships, 6 documents, 86 news.
  - one known weak point: the silent scrubber rule is corrected only 7 times in the stream

After the swap, P1 counts everything again from version 2 and writes the new tables into `docs/STATUS.md`. Do not trust the numbers below for version 2.

| Set | Emails | With at least one ship that can do it | Use |
|---|---:|---:|---|
| `history/train` (Apr to Aug) | 1,138 | about 730 | train the brain |
| `history/dev` (Sep) | 238 | about 165 | choose settings |
| `stream/stream` (8 weeks from 1 Oct) | 343 | about 290 | Argo answers, then gets feedback |
| `probes/weekly` | 197 | about 175 | exam during the stream, no feedback |
| `probes/retention` | 98 | about 60 | exam on old skills |
| `probes/lexicon_probes` | 40 (100 in version 2) | all | nickname exam |
| change exams (new in version 2) | 500 | count in P1 | exam for each change, with control emails, no feedback |

Stream emails per week: 43, 42, 41, 50, 50, 37, 43, 37.

Simple methods on the stream in version 1 (from Paul's report): always "no ship" 28.3%, cheapest ship 43.7%, best ship by calculator 78.1%, calculator plus written rules 93.3%. Our code must reproduce the numbers in the `validation-report.json` of the version in use.

The right ship is the calculator's first choice in 88% of stream offers. In version 1 it is always within the best 5. In version 2 it is always within the best 8 (Paul checked: once at place 6).

| Change | Week | Kind | Where Argo can learn it | Stream emails where it changes the answer | Exam emails |
|---|---|---|---|---:|---:|
| Alexandria closes | 1 | fact | news | 18 | 11 |
| Parana Grains takes no scrubber ships | 2 | habit, never written, silent in version 2 | corrections only, with no reason given | 11 (corrected 7 times) | 8 |
| 8 new ships (Lindqvist) | 3 | fact | fleet table, onboarding document | 116 (a new ship is right) | 56 |
| Delta Fert blocked | 4 | rule | memo | 15 | 11 |
| EU carbon cost | 5 | rule | memo | 1 | 2 |
| Alexandria reopens | 6 | fact, undo | news | 15 emails to Alexandria in weeks 6 to 8 | 8 |
| Alster Bay sold | 6 | fact | news, memo | 0 (the ship leaves the table) | 0 |
| Old: Anatolia Steel, ships up to 15 years | all | written rule | handbook | 14 | 6 |
| Old: no ballast over 4,500 nm | all | habit, number never said | 42 short notes in history, corrections | 15 | 7 |

EU carbon cost and "Maghreb refuses Elbe Trader" (1 email) are too rare. Do not make claims about them.

In version 2 every change also has its own 50 exam emails. Use those for "did Argo learn this change".

### B3. What gets built

```
argo-sim/                    Paul's delivery, untouched
configs/night.yaml           every setting of the run, hashed into each result
src/argo/schemas.py          contracts, changed in P1
src/argo/interfaces.py
src/argo/sim/course.py       the data door: Paul's files in, public views and hidden truth out
src/argo/sim/operator.py     wrapper around Paul's operator (hides reason codes)
src/argo/eval/harness.py     the stream loop
src/argo/eval/baselines.py   systems without a model
src/argo/eval/metrics.py     scores, noise ranges, alarm
src/argo/eval/report.py      tables, figures, play page data
src/argo/context/            notebook, librarian, router
src/argo/models/             prompt, ranker, LoRA training, weekly retrain
scripts/queue.py             runs model jobs one after another
viewer/index.html            the play page (one file, works offline)
runs/                        raw results (git-ignored), runs/night/STATE.md
results/                     tables and figures that go into git
docs/STATUS.md               morning report
docs/FOR_PAUL.md
docs/tuesday/slides.md, questions.md
Makefile                     data, smoke, run, report, viewer, night
```

`make night` does everything. `make data && make run && make report` is the path after a data update from Paul.

### B4. Design, fixed for tonight

#### B4.1 What Argo sees for one email

- The email: sender, subject, body.
- The email read correctly: customer, cargo, tonnes, load port, discharge ports, laycan, freight (or "owners to offer").
- A table with at most 8 ships that can do the job, **sorted by money, best first**, and one more line "no ship". Columns: label, name, size, build year, scrubber, free at (port, date), ballast distance, arrival and days before the laycan ends, tonnes it can load, voyage days, money (result after hire, or break-even freight when no freight is stated), EU carbon cost.
- The numbers come from `voyage_estimates` in the request file (version 2). Sort by the handbook's rule: result after hire when a freight is stated, else break-even freight, lowest first. Check once that no number in the table gives a change date away. Paul's example: in `ship_evals` the ETS cost is 0 before the memo. If a field does that, leave it out.
- Ships that cannot do the job are not listed. If no ship can, the harness answers "no ship" without asking the model, and counts the email as "automatic". Report scores with and without automatic emails.
- Ship facts come only from ships owned on that day. `vessels.json` lists future ships and the sale date, so never hand over the whole file.
- The answer is one label. The ranker reads the model's score for each label (no free text). This gives top-1 and top-3.

Because the table is sorted, "always take the first line" is the calculator baseline (78%). **This is the bar every model version must beat.** Learning shows where Argo leaves the first line for a good reason.

#### B4.2 Versions

Without a model:

| Name | What it does |
|---|---|
| B0 | random choice |
| B1 | always "no ship" |
| B2 | cheapest ship that can do it |
| B3 | first line of the table (calculator best) |
| B4 | calculator plus written rules (the top for a perfect notebook) |
| B5 | Paul's right answer (100%) |

With the model:

| Name | Brain | Notebook | Learns in the stream |
|---|---|---|---|
| V1 | base model | none | no |
| V2 | trained on history | none | no |
| V3 | trained on history | documents and news, as they come | no (facts only) |
| V4a | trained on history | documents, news and corrections | notebook |
| V4b-no-replay | retrained every week on the new week only | none | brain |
| V4b-replay | retrained every week on the new week plus old emails | none | brain |
| V4c | retrained with replay | all | both, the router sorts |
| V4c-move | as V4c, plus the move from notebook to brain | all | both |

#### B4.3 Memory

**Notebook entry** (the course's memory record): `id`, `type` (fact, rule, example), `text`, `source` (news id, document id, or request id of the correction), `created`, `status` (active, retired), `replaces` (id of an older entry), `uses`.
All active entries go into the prompt. If there are more than 30, pick by matching customer, ports and ship names.
Entries can be retired by id. That is all we build for "undo".

**Librarian** (writes news and documents into the notebook): for each news item or document decide keep or ignore, and whether it cancels an older entry (the port reopens). Build two: a keyword version and a version that asks the local model. Score both against the hidden `structured` fields on the history months (86 news items, includes one closure and one reopening). Use the better one in the runs.

**Router** (sorts each correction). Three bins:

| Bin | When | What happens |
|---|---|---|
| notebook rule | the person states a general reason ("this customer does not accept scrubber ships") | the sentence becomes a rule entry |
| example | no reason, or a vague one ("too far away") | the case is saved as an example entry and goes into the next brain training |
| nothing | the reason is the calculation (cheaper, too late, too small) | only counts as a normal training example |

In version 2 the scrubber rule is silent, so the example bin has one real case.

Build two: a keyword version and a version that asks the local model. Truth for scoring comes from the hidden reason codes. Paul's operator uses about 12 sentence templates, so a keyword router fitted to them proves nothing. Write 5 new wordings per reason at build time (saved in `data/paraphrases.json`, marked as written by Claude) and score the routers on those too. Report the placement score for both sets.

**Move from notebook to brain** (the extra, V4c-move): an entry that is at least 14 days old and was used in at least 3 correct answers is put into the next brain training with extra weight. After training, ask its emails again without the entry. If Argo is still right, retire the entry and log "moved to brain". If not, keep it. Run once. Report what happened, good or bad, under the heading "first version, not tuned".

#### B4.4 The operator

Use Paul's `operator_sim.py` through a wrapper. Argo gets `accepted`, the right ship, and the message. The reason code stays hidden and is used only for scoring.

**The silent habit.** In version 2 Paul's operator gives no reason for the scrubber rule ("No, take X."). This is our habit that nobody says. We do not build our own version of it.
Only if the run has to use version 1: the wrapper replaces the scrubber message by "No. Take {ship}.", so both versions behave the same.
Honest expectation: with 7 corrections in 8 weeks the brain will not learn it. Example entries in the notebook may still help. Report what happens. If Paul adds more Parana emails, run again.

#### B4.5 Brain training

- LoRA on the chosen model with `mlx-lm`. Read the installed version's help and docs before use. Do not trust remembered flags.
- Training example: the same prompt as at test time, the target is the right label.
- V2: train on `history/train`, pick the checkpoint by `history/dev`.
- Weekly retrain: at the end of each week, continue training the same adapter on that week's stream emails with the person's final answers. Replay adds a random sample of history emails, two for each new one. If one retrain takes more than 3 minutes, retrain every 2 weeks and say so.
- Stretch only: a separate small adapter for stream learning while the history adapter stays frozen (isolation, from the lecture).

#### B4.6 Does the brain read the notebook? (early test and fix)

Risk: a model trained on history, where the notebook rarely matters, learns to ignore it.

- **Obey test:** take 30 dev emails. Add one made-up notebook line that changes the answer (a made-up closed port, a blocked customer, a ship the customer refuses). Count how often the model follows it.
- Train the adapter for V3, V4a and V4c **with a notebook block in the training prompts**: the handbook, the lexicon and the news as of each email's date.
- If the obey rate is under 80%: add training examples with made-up notebook lines (random ports, customers and ships, never the real future rules). Say this openly in the report: "we teach the brain how to read its notebook with made-up rules".
- If it is still under 80%: use the base model for the notebook versions and say so.

#### B4.7 Protocol and scores

- Stream emails and weekly exam emails are played in time order. Exam emails: Argo answers with its state at that moment, no feedback, no learning.
- Old-skills exam (retention): ask at the start, after week 4 and after week 8, for versions whose brain changes. Leave out old emails that a stream change touches (Delta Fert, Alexandria, Parana Grains with scrubber ships, Alster Bay as the right ship). Report how many remain.
- Change exams (version 2): no feedback, no learning. Follow `DATA.md` for when to ask them. If it does not say: ask each email at its own date, and ask all of them once more at the end for the changes that still hold then. Report the emails the change decides and the control emails side by side. The control emails show if Argo uses a rule too often.
- Nickname exam (100 lookups in version 2): once per version at the end. Low priority.
- Scores: right answer (top-1), right answer in the best 3, rule mistakes (offer into a closed port, to a blocked customer, a ship the customer refuses, a ship that cannot do it), right answer on the emails a change decides, by weeks since the change.
- Money lost: only for emails with a stated freight where both ships can do the job. Mark it as rough.
- Noise: paired bootstrap between versions on the same emails. Always show n.
- Costs (the lecture asks for them): corrections used, minutes of training, notebook size, seconds per email.
- **Alarm:** share of accepted suggestions per week, with a flag when a week is clearly below the weeks before (binomial noise). One number per week, one line in the report, one line in the play page.

### B5. Phases

Times are from the start (T). "Morning" is the time Ammar gives. Build work can overlap. Model jobs run one at a time.

**P0. Get ready (T+0:00 to 0:20)**
- Copy the repo to `~/argo` (not under Desktop), leave a note file in the old folder, rebuild the venv, run `make check`.
- Start `caffeinate`. Check power, free disk (need 15 GB), free memory. Free memory must be at least 9 GB (`memory_pressure` or `vm_stat`). If it is less, list the biggest apps in `STATE.md` and wait 5 minutes once. If it is still less, run with the 1.5B model only.
- MLX in the venv was broken by the crash (`import mlx.core` fails). Reinstall `mlx` and `mlx-lm` in the new venv and check `import mlx.core` works. The models are already downloaded in `~/.cache/huggingface` (Qwen2.5 1.5B and 3B, 4-bit MLX). Do not download them again.
- Write `scripts/guard.py` and test it (B1a, rules 2 and 3) before P2 starts.
- Create the branch. Commit Paul's delivery and this plan as the first commit.
- Paul's version 2: look for `argo-sim.zip`, `README.md` and `DATA.md` in the repo folder. Unpack into an empty folder, read `DATA.md`, `README.md` and the code before running anything, then run his validator. If it passes, replace `argo-sim/` with it and keep the old folder outside the repo. If the files are missing or the validator fails, stay on version 1 and write the reason in `FOR_PAUL.md` and `STATUS.md`. List every point where `DATA.md` differs from this plan in `STATE.md` and follow `DATA.md`.
- Create `runs/night/STATE.md` (phase, done, next, blocked). Update it after every phase. After a pause or a context reset, read it first.

**P1. Data door and contracts (T+0:20 to 1:30)**
- Change the contracts to fit Paul's data: several discharge ports, freight can be missing, a ship quote row (the table line), documents with a date, feedback with a hidden reason code. One commit named `contract`.
- `sim/course.py`: load and check hashes against the manifest, build public views (B4.1) and hidden truth, history view for training (email, table, final choice, operator note).
- The table numbers come from `voyage_estimates` in the request file (version 2), with the fields `DATA.md` names. Fallback for version 1 only: take them from `ship_evals` in the label file through a fixed list of allowed fields (`vessel_id`, `status`, `reasons`, `arrival_load`, `intake_t`, `ballast_nm`, `voyage_days`, `completion`, `result_after_hire_usd`, `tce_usd_day`, `break_even_with_hire`) and never pass `hidden_exclusion`, `score` or `ets_cost_usd`. A test checks that no public view contains a field name from the hidden list.
- Tests: the wall (no hidden field can reach context or model code), no future ship in any view, every request has its label, views are deterministic.
- **Gate G1:** our B1, B2, B3 and B4 give exactly the numbers in the `validation-report.json` of the version in use (version 1: 28.3, 43.7, 78.1 and 93.3 on the stream). If not, the data door is wrong. Fix before anything else.

**P2. Model on the laptop (T+0:20 to 1:15, beside P1)**
- Use the Qwen2.5-1.5B-Instruct, 4-bit, MLX version already in the cache. Read its licence line.
- Every step runs through the guard, with the memory limit set (B1a).
- Measure with a real prompt from the data, in the order of B1a rule 5 (1, 5, 20 emails, then the 50-step LoRA test): seconds per email, peak memory, and seconds per training step.
- From this, compute how long the job list in B6 takes. Test the 3B model only under B1a rule 5, and choose the bigger one that fits both the time and the memory budget. Write `runs/speed.json` with peak memory per step.
- **Gate G2:** the labels are single tokens, the ranker returns a full ranking, 20 emails run without error.
- Write the answer to "laptop or cloud?" for the morning report: measured speed, time for a full run, and what a rented GPU would change.

**P3. The loop (T+1:30 to 2:30)**
- `eval/harness.py`: play the stream day by day, call the system, save the decision, call the operator, pass feedback, end of day, end of week. Log every step to `runs/<id>/log.jsonl`.
- Systems B0 to B5 and V1. Results per run: `scores.json`, `log.jsonl`, the config hash.
- **Gate G3:** `make smoke` plays two weeks with B3 and V1 in under 5 minutes, and `make report` builds a table from it. From here on, everything stays runnable. Commit.

**P4. Three builders in parallel (T+2:30 to 4:15)**
- *Notebook:* entries, librarian (both versions), V3, V4a. Unit tests with fake news: add, replace, retire.
- *Brain:* prompt builder for training, LoRA training, V2, weekly retrain, V4b with and without replay. Start V2 training in the queue as early as possible.
- *Report:* metrics, bootstrap, figures, and the play page fed with smoke data.
- **Gate G4:** V2 on `history/dev` is not worse than B3 on dev (89.1% in version 1) by more than 5 points. If it is, look at prompts and labels before running the stream. Run the obey test (B4.6).

**P5. Sorting and extras (T+4:15 to 5:30)**
- Router (both versions), paraphrase file, V4c, the alarm number.
- Then V4c-move.
- Nickname exam.

**P6. Model jobs (rolling, see B6). No new job starts later than 90 minutes before morning.**

**P7. Play page and figures (T+5:30 to 7:30)**
- Play page: choose two versions, play or step, week slider. Per email: text, table, Argo's choice, right ship, the person's reply, notebook changes. Charts: right answers per week per version with a mark at each change, accepted share with the alarm flag, notebook size. It replays finished runs. It does not run the model live.
- Figures for the paper: learning curve per version, bar chart of all versions with noise ranges, scores on the emails each change decides, old-skills exam with and without replay, router placement.

**P8. Reports (from 75 minutes before morning)**
- `docs/STATUS.md` by the template in B9.
- `docs/tuesday/slides.md` (slide 1: what Argo is, with one real email from the data. Slide 2: where we are, with the best real figure, next steps, questions) and `docs/tuesday/questions.md` (A6 plus questions from the results).
- `docs/FOR_PAUL.md` (A5 plus what the run found in the data).
- Bring the old docs in line: `DECISIONS.md` (kickoff decisions as new entries), `DATA_STRATEGY.md`, `PROJECT_PLAN.md`, workstream briefs (mark what is replaced), `README.md`, repo `CLAUDE.md` (one builder, the wall stays). Add the night to `docs/AI_USE_LOG.md`.
- `make check`, final commit, stop `caffeinate`, last update of `STATE.md`.
- Last message to Ammar: five lines. What works, the main number, what failed, what to decide, where to click.

### B6. Model jobs and time

Rough count of model calls for one version: about 290 stream emails, about 175 weekly exam emails and up to 500 change exam emails. Versions whose brain changes add about 60 old-skills emails three times. So about 1,000 to 1,150 calls per version, and 4 or 8 small trainings for each brain version. The change exams are the most important exam. Run them for V2, V4a, V4b-replay and V4c first.

Order of jobs. Each job is skipped if its result already exists, so a restart costs nothing:

1. V1 on dev (for prompt checks), then V1 on stream and exams
2. V2 training, V2 on dev, V2 on stream and exams
3. notebook adapter training (B4.6), obey test
4. V3, V4a
5. V4b-replay, V4b-no-replay
6. V4c
7. V4c-move
8. nickname exam for all versions
9. stretch: shuffled table for V2 (does it read the numbers or only the position?), isolation adapter

After P2, compare the measured time for this list with the hours left minus 2.5 hours for building reports. If it does not fit: first use the smaller model, then retrain every 2 weeks, then stop the list earlier. Do not shrink the stream below all 8 weeks for V1, V2 and V4a.

### B7. What to cut first when time is short

1. Stretch jobs (B6 number 11)
2. Model version of the librarian and router (keep the keyword versions, say so)
3. Nickname exam
4. V4c-move: write the design and why it did not run
5. Change exams with half of the emails (25 per change plus controls)
6. Weekly retrain becomes every 2 weeks
7. V4b-no-replay

Never cut: data door and wall tests, G1, the loop with one-command rerun, B0 to B5, V1, V2, V4a, the play page, the morning report.

### B8. How to work

- The main session is the lead: contracts, integration, commits, the queue, `STATE.md`.
- After G3, at most 3 builders at a time (only 2 while a model job runs, B1a rule 6), each in its own folder (`context`, `models`, `eval` and `viewer`). They do not touch the contracts. They get this file and the contracts as their brief. More helpers use the subscription limit faster, and a stop at the limit costs more than it saves.
- Long model jobs run through `scripts/queue.py` in the background, and the queue starts each job through `scripts/guard.py`. Wait for them to report. Do not poll.
- If Claude's limit stops the session: the queue keeps running. On "continue", read `STATE.md` and go on.
- Tests come with every module. `make check` is green before each commit.

### B9. Morning report template (`docs/STATUS.md`)

1. **In three sentences:** what works, the main result, the biggest problem.
2. **What ran:** table of versions with tier, emails, right answers, noise range. Missing versions with the reason.
3. **Before and after:** V1, V2, V4a, V4c on the same emails.
4. **Per change:** did Argo learn it, after how many corrections, n.
5. **Forgetting:** with and without replay.
6. **Sorting:** how often the router chose the right place. The move from notebook to brain: what happened.
7. **Alarm:** the weekly number and where it flagged.
8. **Laptop or cloud:** measured speed, time of a full run, advice.
9. **What surprised us.**
10. **To decide:** at most five points, each with a suggestion.
11. **What is weak and we know it:** few emails per change, one company, pretend data without expert check, operator sentences from templates, tuning discipline (number of stream runs).

### B10. Things this plan assumes (to confirm, none blocks the night)

Confirmed by Paul on 20 Nov: calculator numbers from `voyage_estimates`, the email is given already read correctly (named as a simplification in the paper), at most 8 ships sorted by money, label files only for the target answer and for scoring.

| Assumption | Who confirms |
|---|---|
| More Parana emails in the stream, about 30 where the scrubber rule decides (our answer to Paul: yes) | Ammar, Paul |
| News and documents are given as text only, the `structured` part is hidden (unless `DATA.md` says otherwise) | Paul |
| From history, the brain learns from the final choice. Operator notes are used only if `DATA.md` allows it | Paul |
| The move from notebook to brain uses "14 days old and used 3 times" | Anton |
| Working folder `~/argo` | Ammar |
