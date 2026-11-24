# Argo

Course project for INFO 290T (Continual Learning in AI, UC Berkeley, Fall 2026). An assistant suggests which ship should take a cargo request, an operator corrects it, and it learns: facts and stated rules in its context (the notebook), patterns in its weights (the brain). Evaluated on Paul's simulated shipping company in `argo-sim/`.

## Read before you write code

0. `docs/plans/delta-plan.md`: **the current plan** (24 Nov), built on the professor's feedback, frozen in `docs/tuesday/professor-feedback.md`. All work aims at the delta (emails where the calculator is wrong). Where it disagrees with older plans, it wins. Never open the sealed exam world (step 0) except for final runs.
1. `docs/STATUS.md`: what ran and what is open (after the night run of 20 to 21 Nov)
2. `docs/NIGHT_RUN.md`: the design that was built (Part B), and the memory rules (B1a)
3. `docs/DECISIONS.md`: what was decided, with dates
4. `src/argo/schemas.py` and `src/argo/interfaces.py`: the contracts

`docs/PROJECT_PLAN.md`, `docs/EXPERIMENT_DESIGN.md`, `docs/DATA_STRATEGY.md` and `docs/workstreams/` are from 19 Nov and partly replaced. Most have a "Status 21 Nov" box at the top.

## Who builds

Since 20 Nov there is **one builder**: Ammar, working with Claude. The workstream folders A to E no longer have separate owners. Anton reads the code and can branch. Inside one Claude session the main session is the lead: it changes the contracts, integrates and commits. Helper agents stay in their own folder and do not touch the contracts.

## Commands

```
make setup     # venv with Python 3.11, editable install
make check     # ruff + pytest, must pass before every commit
make data      # gate G1 against Paul's validation-report.json
make smoke     # two stream weeks with B3 and V1
make run SYSTEM=V1 TIER=dev
make queue     # every job in configs/jobs.yaml, through the guard
make report    # results/table.md and viewer/data.js
```

The Makefile sets `PYTHONPATH=src` (macOS can hide the editable-install `.pth`) and `HF_HUB_OFFLINE=1` (never download models).

## Memory rules (16 GB Mac, after the crash on 20 Nov, see `docs/MEMORY_INCIDENT.md`)

- **Model jobs only through `scripts/guard.py`.** Never start a script that loads a model directly. Use `make run`, `make smoke` or `make queue`, or `scripts/guard.py --name <id> -- <command>`.
- **One model at a time.** The guard holds `runs/night/model.lock`. Do not bypass it (`--no-lock` is for tests only).
- **LoRA only via `scripts/mlx_lora.py`.** It refuses batch size above 1, sequence length above 1024 and more than 8 layers. Do not call `mlx_lm.lora` yourself.
- Every script that loads a model calls `argo.models.mlx_safe.apply_limits()` first (MLX memory, wired and cache limits; it also stops mlx-lm from raising the wired limit again).
- Few agents while a model runs: at most 2 helpers besides the main session, 3 without a model job.
- Scripts live in `scripts/` or `src/`, never in `/tmp`.
- After a guard kill, do not rerun the same job with the same settings. Halve the batch or sequence, or use the smaller model.

## Rules

- **Paul's folder `argo-sim/` stays byte-identical.** Never edit it. Read it through `src/argo/sim/course.py`. Problems go into `docs/FOR_PAUL.md`.
- **The wall stays.** Code in `src/argo/context` and `src/argo/models` never sees hidden things: label files, `events.json`, reason codes, `structured` fields, `hidden_exclusion`, `score`. Only the harness joins public and hidden. `tests/test_wall.py` checks it. Label files are used only for the target answer in training and for scoring (exception allowed by Paul: `cargo` and `charterer`).
- **Do not change `schemas.py` or `interfaces.py`** as part of other work. A contract change is its own commit, named `contract`.
- **Score before feedback.** Argo answers, the answer is saved, then the operator replies. Exam emails never give feedback and are never training data.
- **Tune only on history** (`history/dev`). Every run on the stream is counted and named in the report.
- **Honest numbers.** Every number in a report comes from a file in `runs/` or `results/`. Show n. Mark n below 20 as "too few to trust".
- **Reproducible.** Fixed seeds. Every run folder records the git commit and the config hash.
- **No paid API, no cloud sign-up.** Models run locally.
- **Never commit** `data/expert/`, model weights, or `.env`. One exception (decision P1, 24 Nov, Ammar): the four trained adapters in `runs/brain2/{try4,try5,try6b,try8}/best/`, listed in `.gitignore`. Other weights go on a GitHub release, never into git.
- **Git:** work on a branch, do not push to `main`, no force push.
- **Tests with every change.** Prefer a small test with a hand-computed answer over a large one.
- **Plain, small code.** Three people have to be able to explain it in a writeup.
- **Team docs in very simple English.** Short sentences, explain every term the first time.

## When you finish a task

Say what you built, how you checked it, and what is still open. Add a line to `docs/AI_USE_LOG.md`.
