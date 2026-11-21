# Workstream B: evaluation

> **Status 21 Nov.** This brief is from 19 Nov. **Built** in a different form: `src/argo/eval/` (harness, baselines B0 to B5, metrics, report), `results/`, and the play page `viewer/index.html`. Exam sets are Paul's probe files, not our own.
> All code was built in the night run of 20 to 21 Nov by one builder (Ammar with Claude), see `docs/NIGHT_RUN.md` and `docs/DECISIONS.md`. Results: `docs/STATUS.md`.
>
> Nothing below is deleted. It is the history of how we planned.

**Owner:** Paul. **Folder:** `src/argo/eval/`, `results/`. **Branch prefix:** `b/`.

## Mission

One harness that runs any system through the stream, scores it honestly, and turns runs into the figures and the table the deck and the writeup need.

## Read first

1. [EXPERIMENT_DESIGN.md](../EXPERIMENT_DESIGN.md), sections 7 to 11
2. `src/argo/interfaces.py`

## What you hand to the others

```
python -m argo.eval.run --world data/worlds/dev-0 --system v4a --out runs/dev-0/v4a
python -m argo.eval.report --runs runs/dev-0 --out results/dev-0
```

A run folder holds one line per decision (request id, ranking, feedback, oracle label), probe scores per checkpoint, timing, the git commit and the config. The report reads run folders only, so figures can be rebuilt without rerunning models.

## The loop

```
system.start(world, handbook, history)
for day in env.days():
    system.begin_day(day)
    for request in day.requests:
        decision = system.decide(request, day.fleet)     # scored here
        feedback = env.feedback(decision)
        system.learn(request, day.fleet, feedback)
    system.end_day(day.date)
    if last day of week:
        system.end_week(day.week)
        score probes (decide only, no learn)
```

## Tasks

| ID | Task | Check |
|---|---|---|
| B1 | Runner. A tiny hand-written fixture world in `tests/fixtures/` so you do not wait for A. Dummy system, random baseline, simple rule (nearest free ship that fits). | Smoke run in CI in under a minute |
| B2 | Top-1, top-3, lost earnings, hard mistakes by type, per week and overall | Unit tests on a run with known answers |
| B3 | Public oracle (calls A's oracle with hidden knowledge switched off). Leakage classifier on public features. | Both appear in the calibration report |
| B4 | Affected sets from `best_without_event`. Requests to recover. Over-avoidance after reopening. | Test with a scripted system that recovers after exactly n requests |
| B5 | Probes: re-date, relabel with A's oracle, split into still valid and should change. Retention and backward transfer. | Test with a system that forgets on purpose |
| B6 | F1 to F6 and T1, one command | Figures render from the smoke run, with event markers and readable labels |
| B7 | Seeds and bootstrap intervals over requests | Intervals on T1 |
| B8 | Error analysis: remaining mistakes per system by knowledge kind, with ten examples each | Table and examples in `results/` |

## Rules

- Score before feedback. A request never counts after the system learned from it.
- `decide` on probes must not change the system. Add a test that runs probes twice and compares.
- You may import hidden types. Never pass them to a system.
- Every figure and table file names the commit and the world that produced it.
- Do not tune anything on the stream. If a system needs tuning, it happens on the history.

## Done when

One command per system and one command for the report produce every figure in the design from a `dev` world.
