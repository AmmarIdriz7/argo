# Workstream A: simulator and data

> **Status 21 Nov.** This brief is from 19 Nov. **Replaced** by Paul's simulator in `argo-sim/` (we do not build our own world, oracle or `configs/world.yaml`). Our side is now only the data door `src/argo/sim/course.py` and the operator wrapper `src/argo/sim/operator.py`.
> All code was built in the night run of 20 to 21 Nov by one builder (Ammar with Claude), see `docs/NIGHT_RUN.md` and `docs/DECISIONS.md`. Results: `docs/STATUS.md`.
>
> Nothing below is deleted. It is the history of how we planned.

**Owner:** Paul. **Folder:** `src/argo/sim/`, `configs/`. **Branch prefix:** `a/`.

## Mission

Build the simulated shipping company: a world, an oracle that knows the right ship, six months of history, an eight-week stream with seven changes, and an operator who accepts or overrules. Everything reproducible from `configs/world.yaml` and a seed.

## Read first

1. [EXPERIMENT_DESIGN.md](../EXPERIMENT_DESIGN.md), sections 3 to 6 and 9
2. [DATA_STRATEGY.md](../DATA_STRATEGY.md)
3. `src/argo/schemas.py` and `src/argo/interfaces.py`

## What you hand to the others

A class that satisfies the `Environment` protocol, and a command that writes a world to disk:

```
python -m argo.sim.build --config configs/world.yaml --tier dev --seed 0 --out data/worlds/dev-0
```

```
data/worlds/dev-0/
  world.json                    World
  handbook.md                   the written rules on day one
  public/history.jsonl          HistoryRecord per line
  public/stream/days.jsonl      Day per line
  hidden/knowledge.jsonl        KnowledgeItem per line
  hidden/labels.jsonl           OracleLabel per line, history and stream
  hidden/probes/week_XX.jsonl   probe scenarios frozen at each week boundary
  MANIFEST.json                 config hash, seed, git commit, counts
```

`Environment.feedback()` is live, not a file: the operator's answer depends on what the system suggested. It also appends a `FeedbackTruth` line to the run folder for workstream B.

The oracle must be callable by B as a function: given a request, a fleet snapshot and a knowledge state, return an `OracleLabel`. B uses it to relabel probes.

## Tasks

| ID | Task | Check |
|---|---|---|
| A0 | Ask the expert. Send the [interview guide](../EXPERT_INTERVIEW_GUIDE.md). | A date, or a clear no, by 23 Nov |
| A1 | `configs/world.yaml` with every number from the design. World generator. `docs/domain-notes.md` with sources. | Same seed, same `world.json`, byte for byte |
| A2 | Voyage maths and oracle | Unit tests with hand-computed cases: too small, misses laycan, draft, cranes, closed port, blacklisted, a clear winner, DECLINE |
| A3 | Request generator, candidates from public information only, templated emails | Candidate order is random. Every request has a label with margin above the minimum. |
| A4 | History and stream, events in the right weeks, knowledge items, `best_without_event` for each event | Each event has at least 30 affected requests in `dev` |
| A5 | Operator | Accepts exactly when top pick equals the oracle's. Reason clarity follows the configured rate. |
| A6 | Calibration report in `results/calibration.md` | All targets in the design, section 9. If not, retune and say what changed. |
| A7 | Paraphrases in `configs/phrasings/`, a fifth held back for the stream | Simulator runs with no network |
| A8 | Expert revision and the 20-request agreement check | Agreement rate and reasons for disagreement written down |
| A9 | Datasheet | One page |

## Rules

- You may import hidden types. Nothing you write to `public/` may contain them.
- Candidate lists, emails and news must not leak the answer. If in doubt, ask B to run the leakage classifier.
- Every number that an expert might correct lives in the config, not in code.
- No real company, ship owner or customer names. Real port names are fine.
- Do not edit `src/argo/eval`, `context` or `models`. Contract changes go through a PR labelled `contract`.

## Done when

`python -m argo.sim.build` produces a `dev` world in under five minutes, the calibration report is green, and the smoke tier runs in CI.
