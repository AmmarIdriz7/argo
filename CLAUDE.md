# Argo

Course project for INFO 290T (Continual Learning in AI, UC Berkeley, Fall 2026). An assistant suggests which ship should take a cargo request, an operator corrects it, and it learns: facts and stated rules in its context, patterns in its weights. Evaluated in a simulated shipping company.

## Read before you write code

1. `docs/PROJECT_PLAN.md`: who does what by when
2. `docs/EXPERIMENT_DESIGN.md`: the spec
3. The brief for your workstream in `docs/workstreams/`
4. `src/argo/schemas.py` and `src/argo/interfaces.py`: the contracts

If the user names a workstream or a task ID (A2, C4, ...), do that task and nothing else.

## Commands

```
make setup     # venv with Python 3.11, editable install
make check     # ruff + pytest, must pass before every commit
```

## Rules

- **Stay in your folder.** A: `src/argo/sim`, `configs`. B: `src/argo/eval`, `results`. C: `src/argo/context`. D: `src/argo/models`. E: `docs/writeup`. Tests go in `tests/` named after your module.
- **Do not change `schemas.py` or `interfaces.py`** as part of other work. If a contract is wrong, stop and say so. The change is its own PR, labelled `contract`.
- **Context and model code never see ground truth.** Nothing under `src/argo/context` or `src/argo/models` imports hidden types or `argo.sim`. No simulator names, rules or thresholds hard-coded there.
- **Score before feedback.** Never train or tune on a stream request before it was scored. Tune on the history only.
- **Reproducible.** Fixed seeds. Every run folder and every file in `results/` records the git commit and config.
- **Numbers an expert might correct go in `configs/world.yaml`,** not in code.
- **No paid API at run time.** Models run locally.
- **Never commit** `data/expert/`, model weights, or `.env`.
- **Work on a branch** (`a/…`, `b/…`, `c/…`, `d/…`, `e/…`) and open a PR. Do not push to `main`.
- **Tests with every change.** Prefer a small test with a hand-computed answer over a large one.
- **Plain, small code.** Three people have to be able to explain it in a writeup.

## When you finish a task

Say what you built, how you checked it, and what is still open. Add a line to `docs/AI_USE_LOG.md`.
