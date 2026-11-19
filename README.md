# Argo

**An assistant that learns which ship to send.**
INFO 290T, Continual Learning in AI, Fall 2026. Paul Zeller, Anton Gasenzer, Ammar Idriz.

Every cargo request raises one question: which of our ships should take it? The answer depends on the fleet and on company knowledge that is partly unwritten and keeps changing. Argo suggests a ship, the operator accepts or overrules with a reason, and Argo learns: new facts and stated rules go into its context, patterns across many corrections go into its weights through weekly retraining with replay.

We test it in a simulated shipping company where we know the right ship for every request: six months of history, then eight weeks in which a port closes and reopens, ships are bought, emission costs shift the trade-offs and a customer is blacklisted.

## Status

**19 Nov:** plan, experiment design and data contracts are in. No simulator or model code yet. Next milestone is M1 on 23 Nov: simulator v0 and the first baselines scored.

## Start here

| If you want to | Read |
|---|---|
| Know who does what by when | [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md) |
| Understand the experiment | [docs/EXPERIMENT_DESIGN.md](docs/EXPERIMENT_DESIGN.md) |
| Know where the data comes from | [docs/DATA_STRATEGY.md](docs/DATA_STRATEGY.md) |
| Talk to an expert | [docs/EXPERT_INTERVIEW_GUIDE.md](docs/EXPERT_INTERVIEW_GUIDE.md) |
| Start on your part | [docs/workstreams/](docs/workstreams/) |
| See what was decided and what is open | [docs/DECISIONS.md](docs/DECISIONS.md) |
| See what we proposed | [docs/proposal/](docs/proposal/) |

## Setup

Needs Python 3.11.

```
git clone git@github.com:AmmarIdriz7/argo.git
cd argo
make setup
make check
```

## Working with Claude Code

Open the repo in Claude Code and say, for example:

> Read docs/workstreams/B-evaluation.md and do task B1.

`CLAUDE.md` gives every session the same rules: stay in your workstream's folder, do not change the contracts, work on a branch, tests with every change.

## Layout

```
src/argo/
  schemas.py       data contracts, public and hidden
  interfaces.py    Environment, System, Ranker
  sim/             A  simulated company, oracle, operator
  eval/            B  runner, baselines, metrics, figures
  context/         C  prompt, fleet table, news, rules, lexicon, router
  models/          D  rankers, LoRA fine-tune, retraining with replay
configs/           world config and cached phrasings
data/              generated worlds and expert material, not committed
runs/              raw run output, not committed
results/           figures and tables the deck and writeup cite
docs/              plan, design, briefs, decisions, AI-use log
```

## Dates

| | |
|---|---|
| Tue 24 Nov | Project studio |
| Tue 1 or Thu 3 Dec | Presentation |
| Fri 11 Dec | Writeup due, we submit on 10 Dec |
