# Argo

**An assistant that learns which ship to send.**
INFO 290T, Continual Learning in AI, Fall 2026. Paul Zeller, Anton Gasenzer, Ammar Idriz.

Every cargo request raises one question: which of our ships should take it? The answer depends on the fleet and on company knowledge that is partly unwritten and keeps changing. Argo suggests a ship, the operator accepts or overrules with a reason, and Argo learns: new facts and stated rules go into its context, patterns across many corrections go into its weights through weekly retraining with replay.

We test it in a simulated shipping company where we know the right ship for every request: six months of history, then eight weeks in which a port closes and reopens, ships are bought, emission costs shift the trade-offs and a customer is blacklisted.

## Status (23 Nov)

All versions are built and have run in two test worlds. No planned version beats the calculator yet. Since 23 Nov the model can follow its notes, but it follows the wrong ones too. Full report: [docs/STATUS_EXT.md](docs/STATUS_EXT.md).

**The 8 test weeks, world ext-1** (right ships per 100 emails; `docs/STATUS_EXT.md`, section 2):

| Version | All test emails (n=331) | Just after a change (n=600) |
|---|---|---|
| Calculator, the bar to beat (B3) | 69.8 | 59.5 |
| Untrained model (V1) | 32.6 | 20.7 |
| Trained model (V2-r) | 69.5 | 59.5 |
| + notebook (V4a-r) | 64.4 | 58.5 |
| + weekly retraining, with replay (V4b-r) | 67.7 | 57.7 |
| + weekly retraining, no replay (V4b-r) | 61.3 | 50.7 |
| Notebook + weekly retraining (V4c-r) | 67.4 | 60.2 |
| Extra, not planned: notebook applied by simple code (V4a-filter-r) | 81.3 | 75.3 |
| Limit: calculator with every written rule (B4) | 87.0 | 87.2 |

In the second world (ext-seed2) the picture is the same, and the extra gains less (+3.9 points on all emails, not clear). The bad no-replay week of ext-1 did not repeat there.

**The model's own tests on past emails** (238 dev emails for the table, 117 dev emails with one made-up note each; `docs/STATUS_EXT.md`, section 7):

| Test | Bar | Try 4 (the "+ notebook" model in the runs) | Try 5 (the plain model in the runs) | Try 6b (new on 23 Nov, in no run yet) |
|---|---|---|---|---|
| Right ship, sorted table | at least 87.1 | 88.7 | 89.5 | 88.2 |
| Right ship, shuffled table | at least 85 | 81.1 | 88.2 | 82.8 |
| Follows a note that changes the answer | at least 80% | 51.3% (40 of 78) | 26.9% (21 of 78) | **91.0% (71 of 78)** |
| Fooled by a note that should not matter | at most 10% | 15.4% (6 of 39) | 10.3% (4 of 39) | **92.3% (36 of 39)** |

Try 6b was trained with no notes to ignore. It shows that the small model is able to follow notes. It cannot go into a test-week run as it is, because it fails two of the four tests. The plan for the next step is [docs/plans/overnight-obey-fix.md](docs/plans/overnight-obey-fix.md); nothing of it is built or run yet.

A bigger model was not better in the one try we ran: a 7B model on free Colab got 68.9 right of 100 dev emails, our 3B model 71.0 with the same settings (`docs/COLAB_CHECK.md` on branch `d/colab-check`). That try did not test notes.

## Start here

| If you want to | Read |
|---|---|
| See the newest numbers (two test worlds, 22 to 23 Nov) | [docs/STATUS_EXT.md](docs/STATUS_EXT.md) |
| See the first night run on Paul's data (21 Nov) | [docs/STATUS.md](docs/STATUS.md) |
| See the training tries and the plan for the next one | [docs/plans/overnight-3b.md](docs/plans/overnight-3b.md), [docs/plans/overnight-obey-fix.md](docs/plans/overnight-obey-fix.md) |
| Read the paper draft | [docs/writeup/PAPER_DRAFT.md](docs/writeup/PAPER_DRAFT.md) |
| See Tuesday's slides and questions | [docs/tuesday/](docs/tuesday/) |
| Know what we found in Paul's data | [docs/FOR_PAUL.md](docs/FOR_PAUL.md) |
| Know who does what by when (19 Nov, partly old) | [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md) |
| Understand the experiment | [docs/EXPERIMENT_DESIGN.md](docs/EXPERIMENT_DESIGN.md) |
| Know where the data comes from | [docs/DATA_STRATEGY.md](docs/DATA_STRATEGY.md) |
| Talk to an expert | [docs/EXPERT_INTERVIEW_GUIDE.md](docs/EXPERT_INTERVIEW_GUIDE.md) |
| Read the old workstream briefs (19 Nov, partly replaced) | [docs/workstreams/](docs/workstreams/) |
| See what was decided and what is open | [docs/DECISIONS.md](docs/DECISIONS.md) |
| See what we proposed | [docs/proposal/](docs/proposal/) |

## How to run

Needs Python 3.11 and a Mac with Apple silicon (the model runs with MLX). The Qwen models must be in `~/.cache/huggingface` already: the Makefile sets `HF_HUB_OFFLINE=1`, so nothing is downloaded.

```
git clone git@github.com:AmmarIdriz7/argo.git
cd argo
make setup      # makes .venv and installs Argo
make check      # ruff + all tests. Must pass before every commit.
make data       # gate G1: our baselines must give the numbers in Paul's validation-report.json
make smoke      # gate G3: two stream weeks with B3 and V1 (V1 through the memory guard)
make queue      # runs every job in configs/jobs.yaml, one after another, each through the guard
make report     # builds results/table.md and viewer/data.js from the run folders in runs/
make night      # = make data, then make queue, then make report
```

One run by hand: `make run SYSTEM=V1 TIER=dev`.
A finished job is skipped the next time, so a restart costs nothing.
When Paul sends new data: put it in `argo-sim/`, then `make data && make queue && make report`.

**Watch it:** open `viewer/index.html` in the browser (it works offline). Press play to see 8 pretend weeks: each email, the ship table, Argo's choice, the person's reply, what went into the notebook, and the score per week. `make report` must run first, it writes `viewer/data.js`.

### The memory guard, and why

On 20 Nov at 23:44 a model test filled all 16 GB of the laptop and it froze (see [docs/MEMORY_INCIDENT.md](docs/MEMORY_INCIDENT.md)). So now:

- Every model job runs as a child of `scripts/guard.py`. The guard measures the job every 2 seconds and kills it above 8 GB, or when free memory falls below 1.5 GB, or when macOS says memory pressure is critical. It writes everything to `runs/night/guard.log`.
- The guard holds a lock file (`runs/night/model.lock`), so only one model runs at a time.
- LoRA training goes only through `scripts/mlx_lora.py`. It refuses batch size above 1, sequence length above 1024 and more than 8 layers.
- Inside the job, `src/argo/models/mlx_safe.py` sets MLX memory limits before the model loads.

Never start a model script directly. Use `make run`, `make smoke` or `make queue`.

## Layout

```
argo-sim/          Paul's simulator and data. Never edit it.
src/argo/
  schemas.py       data contracts, public and hidden
  interfaces.py    the interfaces every system follows
  sim/             data door (course.py) and operator wrapper: Paul's files in, public views and hidden truth out
  eval/            harness (the stream loop), baselines, metrics, report
  context/         notebook, librarian, router
  models/          ranker, prompts, LoRA training, weekly retrain, MLX memory limits
scripts/           guard, queue, runs, checks, speed test
configs/           night.yaml (all settings), jobs.yaml (the job list)
data/              paraphrases.json (80 operator wordings written by Claude)
runs/              raw run output, not committed; runs/night/STATE.md is the night log
results/           tables and figures the deck and writeup cite
viewer/            the play page
docs/              plan, decisions, status, notes for Paul, AI-use log
```

## Dates

| | |
|---|---|
| Tue 24 Nov | Project studio |
| Tue 1 or Thu 3 Dec | Presentation |
| Fri 11 Dec | Writeup due, we submit on 10 Dec |

## What happened, by date

Newest at the bottom. Details are in the files named.

**Earlier**

- **19 Nov:** plan, experiment design and data contracts.
- **20 Nov:** kickoff with the team. The decisions are in `docs/DECISIONS.md`.
- **20 Nov, 23:44:** a model test filled the 16 GB laptop and it froze. Since then every model job runs through the memory guard (see above).
- **20 to 21 Nov:** night run. Argo was built on Paul's data and the first versions ran (`docs/STATUS.md`).
- **21 to 22 Nov:** five tries to teach the model ("the brain") two skills: to read the ship table, and to follow a note in its notebook (`docs/plans/brain-reads-numbers.md`). The table part works. The note part does not: the best try follows a note 51.3% of the time (40 of 78), and the goal is 80%.
- **22 Nov:** extended test data and the status report (`docs/STATUS_EXT.md`), slides for Tuesday (`docs/tuesday/`). All branches pushed to GitHub. The newest work is on branch `a/ext-data`.
- **22 Nov, evening:** plan for one more night on the brain (`docs/plans/overnight-3b.md`, branch `d/overnight-3b`).

**Night of 22 to 23 Nov: the last tries for the brain (branch `d/overnight-3b`)**

The question for the night: can the brain learn to follow a note in its notebook? The bar is 80%.

- **01:56:** Ammar approved tries 6 and 7, beyond the limit of 4 tries. This is written in `docs/DECISIONS.md` (O1).
- **About 02:00:** the code for the night was built, tested and committed (`c9c26e5`). `make check` passed, with 321 tests. The code does three things:
  1. It scores every saved version of the brain from tries 4 and 5 again, on the full note test.
  2. It gives try 6 a fairer mix of training notes. Before, a fake note that should be ignored came up more often than the real note with the same sentence. So the brain learned to ignore that sentence.
  3. It makes the choice of the best saved version stricter.
- **About 02:00:** test runs without the model (dry runs) were all correct. Try 6 has 2,527 training examples, none are too long, and the note mix is fair. Try 4's training data, built again with the new code, is exactly the same as before, so nothing old broke.
- **02:00 to 03:00:** the model jobs needed 8 GB of free memory before the start, because a second session was building the demo at the same time. The laptop had only 4.1 to 4.7 GB free the whole hour (about 19 Claude sessions, Chrome and other apps open). The check ran every minute, 60 times, and never passed.
- **03:00:** the rule was "stop if it is still not ready after one hour". So we stopped. **No model job ran, and there are no new numbers.** The best is still try 4: it follows a note 51.3% of the time (40 of 78, range 40.4 to 62.1).
- **03:05:** results written at the end of `docs/plans/overnight-3b.md`, plus a line in `docs/AI_USE_LOG.md`. Nothing was pushed.

**23 Nov, day**

- **Try 6b ran on a second laptop** (M1 Max, 14:15 to 16:27), from a zip with the code and a short guide (`docs/RUN_TRY6.md`). Try 6b trains without any note that must be ignored. It was a test, not a version we planned to use.
- **Result: the model can follow notes.** It follows a note that changes the answer in 71 of 78 cases (91.0%, range 82.6 to 95.6). Try 4 had 40 of 78. The bar is 80%.
- **The catch:** it now follows every note, also notes about another customer, port or ship. It is fooled in 36 of 39 cases (bar: at most 10%). It also misses one of the two table checks (82.8, bar 85).
- **What we learn:** the model is not too small. Our training mix was the problem. The numbers are at the end of `docs/plans/overnight-3b.md`.
- **Plan for the next night:** `docs/plans/overnight-obey-fix.md`. Main ideas: show the model only the notes that are about this email, use every correction more than once, and let the model only check ships while the calculator ranks them. Nothing of it is built or run yet.
- All branches are on GitHub, also `d/overnight-3b` and the demo branch `e/demo-map`.
- **Evening: every place that names our results is brought up to date.** Slide 3 of the Tuesday deck is rebuilt (test weeks on the left, the note test on the right) and the presenter guide follows it. The demo page tells the new state in chapters 2 and 6, on its Scores page and in About (branch `e/demo-map`, published again). Here: the Status part at the top of this file, `docs/STATUS_EXT.md` (section 7), the paper draft (abstract, 6.2, 7.2, 9, Appendix B, title), the tries figure (`results/paper/F3_brain2_tries.png`) and `docs/tuesday/`. No stream number changed, because try 6b ran on no stream.

- **Late evening:** Ammar wants new test-week numbers for Tuesday, with the quick fixes. The four fixes are built with tests, and the night is one command: `bash scripts/night2.sh` (`docs/plans/night-23nov.md`, decision O3). Guesses for every run are in `docs/writeup/PREDICTIONS_NIGHT2.md`.

**Next:** Ammar starts the night when the laptop is ready (charger in, Chrome closed). In the morning: `scripts/night2_report.py` gives the table, and slide 3 gets the new bars. Try 6 (fair mix) can still run on a team laptop with `bash scripts/run_try.sh try6`.
