# Argo

**An assistant that learns which ship to send.**
INFO 290T, Continual Learning in AI, Fall 2026. Paul Zeller, Anton Gasenzer, Ammar Idriz.

Every cargo request raises one question: which of our ships should take it? The answer depends on the fleet and on company knowledge that is partly unwritten and keeps changing. Argo suggests a ship, the operator accepts or overrules with a reason, and Argo learns: new facts and stated rules go into its context, patterns across many corrections go into its weights through weekly retraining with replay.

We test it in a simulated shipping company where we know the right ship for every request: six months of history, then eight weeks in which a port closes and reopens, ships are bought, emission costs shift the trade-offs and a customer is blacklisted.

## Status

**21 Nov:** the night run of 20 to 21 Nov built Argo on Paul's data (version 1, in `argo-sim/`): data door, baselines B0 to B5, the model versions V1 to V4c (which ones finished: see STATUS), the notebook, librarian and router, the report and a play page. What ran and the numbers: [docs/STATUS.md](docs/STATUS.md). How the night was planned: [docs/NIGHT_RUN.md](docs/NIGHT_RUN.md).

**19 Nov:** plan, experiment design and data contracts. (The plan expected our own simulator. Paul's simulator replaced it.)

## Start here

| If you want to | Read |
|---|---|
| See what ran and the numbers | [docs/STATUS.md](docs/STATUS.md) |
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

**The story as a clickable map:** open `viewer/demo/index.html` ("Argo Harbor", works offline, no model runs). It replays our finished runs of world ext-1 in 7 short chapters, then lets you open every email. How to present and rebuild it: `docs/DEMO.md`.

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
