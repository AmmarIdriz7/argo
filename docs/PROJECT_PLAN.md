# Argo project plan

> **Status 21 Nov.** This plan is from 19 Nov. The night run of 20 to 21 Nov changed a lot.
> - **Replaced:** workstream A (our own simulator) by Paul's simulator in `argo-sim/`. The split into five builders (A to E) by one builder: Ammar with Claude built all code in one night run (`docs/NIGHT_RUN.md`). The milestones M1 to M3 (23 to 29 Nov) are mostly reached early: almost all systems are built (see `docs/STATUS.md`); finished model runs are in `runs/`, some were still running on the morning of 21 Nov.
> - **Still true:** the dates (studio Tue 24 Nov, presentation 1 or 3 Dec, writeup 10 Dec), the main question, and the deck and writeup work (E), which is for everyone.
> - Decisions of the kickoff and of the night: `docs/DECISIONS.md`. Results: `docs/STATUS.md`.
>
> Nothing below is deleted. It is the history of how we planned.

As of Thursday 19 November 2026. Tech lead: Ammar. Team: Paul Zeller, Anton Gasenzer, Ammar Idriz.

## 1. Where we stand

- The proposal is presented. Nothing is built yet: no simulator, no data, no model runs.
- **12 days** to the presentation (Tue 1 or Thu 3 Dec). **22 days** to the writeup (Fri 11 Dec).
- The project studio on Tue 24 Nov is our one chance for feedback before we present.
- HW3 is due Fri 4 Dec for all three of us. Plan around it.
- The final project is 40 % of the grade.

The proposal's 5 Nov checkpoint (simulator, simple rule, V1 and V2 scored) is now milestone M1, due Mon 23 Nov.

## 2. What we deliver

| | Deliverable | Due |
|---|---|---|
| 1 | Simulated shipping company and dataset, reproducible from config and seed | M1, 23 Nov |
| 2 | Nine systems on one harness: random, simple rule, public oracle, V1, V2, V3, V4a, V4b, V4c | M3, 29 Nov |
| 3 | Evaluation: figures F1 to F6 and table T1 from [EXPERIMENT_DESIGN.md](EXPERIMENT_DESIGN.md) | M3, then M4 |
| 4 | Presentation deck with a live or recorded replay of one correction being learned | 30 Nov |
| 5 | Writeup with contribution statement and AI-use disclosure | 10 Dec, one day early |

**The claim we want to be able to make:** facts and stated rules belong in context, patterns belong in weights, a simple router can tell them apart, and here is the evidence, including where it fails.

## 3. Scope

**In.** One simulated company. Eight-week stream with seven changes. One small local model with LoRA. Context memory with fleet table, news, rules and lexicon. Weekly retraining with replay. A heuristic router.

**Out.** Real email ingestion. A user interface beyond a terminal replay. Multiple companies. Any model that needs a paid API at run time. Human participants.

**Three levels of done**

| Level | Contains | If we only get here |
|---|---|---|
| **Minimum** | Simple rule, V1, V2, V3, V4a on `dev`, one seed. V4b retrained at least twice. F1, F2, F3. | Still a complete prototype with a no-adaptation comparison, which is what the assignment asks for |
| **Target** | All nine systems, all figures, replay and router ablations, three seeds | The plan |
| **Stretch** | Consolidation from context into weights. Expert check of the oracle. Reason-quality ablation. | Only after target is safe |

## 4. How the pieces fit

```
                 configs/world.yaml  (numbers an expert can change)
                          |
                 +------------------+
                 |    SIMULATOR     |  world, oracle, timeline, operator      workstream A
                 +------------------+
                    |            ^
        Day (fleet, news,        | Decision
        requests), Feedback      |
                    v            |
                 +------------------+
                 |      RUNNER      |  test-then-train loop, probes, metrics  workstream B
                 +------------------+
                    |            ^
                    v            |
                 +------------------+        Prompt       +----------------+
                 |     SYSTEM       | ------------------> |     RANKER     |
                 |  context memory, |                     |  base / LoRA / |
                 |  router          | <------------------ |  retrained     |
                 +------------------+       ranking       +----------------+
                    workstream C                             workstream D
```

The seams are three Python protocols in `src/argo/interfaces.py` and the types in `src/argo/schemas.py`. They are already in the repo with tests. Anything that satisfies a protocol plugs into the rest.

One wall matters more than any other: **context and model code never see ground truth.** Hidden types stay in the simulator and the evaluation. A test enforces it.

## 5. Team and workstreams

| | Workstream | Owner | Brief |
|---|---|---|---|
| A | Simulator and data, expert input | Paul | [A-simulator-data.md](workstreams/A-simulator-data.md) |
| B | Evaluation harness, baselines, figures | Paul | [B-evaluation.md](workstreams/B-evaluation.md) |
| C | Context, memory, router | Ammar | [C-context-memory.md](workstreams/C-context-memory.md) |
| D | Models, fine-tuning, retraining with replay | Anton | [D-models-training.md](workstreams/D-models-training.md) |
| E | Deck and writeup | Ammar, all contribute | [E-deck-writeup.md](workstreams/E-deck-writeup.md) |
| I | Integration, contracts, daily run | Ammar | this document |

These match the roles on the proposal deck, with Ammar taking the row that said "Both".

## 6. How we work with agents

Each workstream brief is written so that a person can hand it to a Claude Code session: open the repo, say *"Read docs/workstreams/B-evaluation.md and do the next open task."* `CLAUDE.md` at the repo root gives every session the same rules.

- **One workstream, one branch, one folder.** A owns `src/argo/sim`, B owns `src/argo/eval`, C owns `src/argo/context`, D owns `src/argo/models`. Nobody edits another workstream's folder. Ask the owner or open an issue.
- **Contracts change by PR only.** `schemas.py` and `interfaces.py` need the label `contract` and the tech lead's OK.
- **Small PRs into `main`.** CI runs lint and tests. A PR says what it does, how it was checked and what is still missing.
- **Daily integration.** Every evening the tech lead runs the `smoke` tier end to end on `main`. If it breaks, fixing it comes before new work.
- **Agents can run in parallel from day one** because of stand-ins: B builds the runner against a dummy system, C builds prompts against a dummy ranker, D builds rankers against hand-written prompts. A's simulator replaces the fixtures when it lands.
- **Every person can explain their part.** The syllabus requires it. Read what your agent wrote before you merge it.
- **Log AI use as you go** in [AI_USE_LOG.md](AI_USE_LOG.md). The writeup's disclosure is built from it.

## 7. Timeline

| Date | Milestone | Done when |
|---|---|---|
| Thu 19 Nov | **M0** Repo, contracts, plan | In the repo |
| Fri 20 Nov | Kickoff call | Decisions D1 to D8 in [DECISIONS.md](DECISIONS.md) confirmed. Everyone has cloned, `make check` passes. Expert asked. |
| Mon 23 Nov | **M1** Vertical slice | Simulator v0 makes a `dev` world. Runner scores random, simple rule, public oracle and V1. Validity checks pass or the world is retuned. |
| Tue 24 Nov | Project studio | We show F1 with the baselines and V1, the design, and our two open questions. |
| Thu 26 Nov | Thanksgiving | No deadline on this day |
| Fri 27 Nov | **M2** Context and fine-tune | V2, V3 and V4a scored on `dev`. Recovery, retention and unlearning metrics work. |
| Sun 29 Nov | **M3** Full Argo | V4b and V4c scored on `dev`, one seed. All six figures render. |
| Mon 30 Nov, 12:00 | **Results freeze for the deck** | No new numbers after this. Deck done by evening, one rehearsal. |
| Tue 1 or Thu 3 Dec | **Presentation** | |
| Fri 4 Dec | HW3 due | No project work planned |
| Mon 7 Dec | **M4** Writeup results | Three seeds, replay and router ablations, error analysis |
| Tue 8 Dec | Writeup draft | Complete, every figure in place |
| Wed 9 Dec | Team review | Contribution statement and AI disclosure agreed |
| Thu 10 Dec | **Submit** | One day before the deadline |

We plan for presenting on **1 Dec**. If we get 3 Dec, the two days go to a second seed.

## 8. Tasks

Dates are when the task must be merged. Tasks in the same block can run in parallel.

### Integration (Ammar)

| ID | Task | Due | Needs |
|---|---|---|---|
| I1 | Repo, contracts, plan | 19 Nov | done |
| I2 | Kickoff call, confirm decisions, invite team to the repo | 20 Nov | |
| I3 | Daily smoke run on `main` | from 21 Nov | B1 |
| I4 | Results freeze, tag `deck-results` | 30 Nov | M3 |
| I5 | Final runs, tag `writeup-results` | 7 Dec | M4 |

### A. Simulator and data (Paul)

| ID | Task | Due | Needs |
|---|---|---|---|
| A0 | Ask the expert for an interview or data, using [EXPERT_INTERVIEW_GUIDE.md](EXPERT_INTERVIEW_GUIDE.md) | ask 20 Nov, hold by 25 Nov | |
| A1 | World generator: ports, fleet, customers from `configs/world.yaml` | 21 Nov | |
| A2 | Voyage maths and oracle: hard constraints, value, DECLINE, margin filter | 22 Nov | A1 |
| A3 | Request generator and templated emails | 22 Nov | A1 |
| A4 | Timeline: history, 8-week stream, events, knowledge items, counterfactual labels | 23 Nov | A2, A3 |
| A5 | Operator: accept or overrule with a reason | 23 Nov | A4 |
| A6 | Calibration report: validity checks from the design, section 9 | 23 Nov | A5, B1 |
| A7 | Paraphrased emails and reasons, held-out phrasings for the stream | 27 Nov | A3, A5 |
| A8 | Revise `world.yaml` from expert input. Expert looks at 20 sampled requests. | 30 Nov, or 5 Dec for the writeup | A0 |
| A9 | Datasheet for the dataset | 7 Dec | |

### B. Evaluation (Paul)

| ID | Task | Due | Needs |
|---|---|---|---|
| B1 | Runner with the test-then-train loop, a tiny fixture world, a dummy system, random and simple-rule baselines | 21 Nov | |
| B2 | Core metrics: top-1, top-3, lost earnings, hard mistakes, per week | 22 Nov | B1 |
| B3 | Public oracle and the leakage classifier | 23 Nov | A2 |
| B4 | Event metrics: affected sets, requests to recover, unlearning | 25 Nov | A4 |
| B5 | Probe sets, retention, backward transfer | 26 Nov | A4 |
| B6 | Figures F1 to F6 and table T1 straight from `runs/` | 27 Nov | B2, B4, B5 |
| B7 | Seeds, bootstrap intervals | 5 Dec | |
| B8 | Error analysis tables: what each system still gets wrong, by knowledge kind | 7 Dec | |

### C. Context and memory (Ammar)

| ID | Task | Due | Needs |
|---|---|---|---|
| C1 | Prompt builder: request, candidates table, option labels. Used by V1 and V2. | 22 Nov | |
| C2 | Lexicon and news store: retrieval by entity, news that reverses news | 24 Nov | C1 |
| C3 | V3: handbook, news and lexicon in the prompt | 25 Nov | C2, D1 |
| C4 | Rule memory: extract from a correction, add, supersede, expire, keep the source | 26 Nov | C1 |
| C5 | V4a: the same-day context loop | 27 Nov | C3, C4 |
| C6 | Router and V4c, with D | 29 Nov | C5, D4 |
| C7 | Router ablation and context-budget ablation | 6 Dec | C6 |

### D. Models and training (Anton)

| ID | Task | Due | Needs |
|---|---|---|---|
| D0 | Pick the model. Measure requests per minute and LoRA minutes per retraining on our laptops. | 21 Nov | |
| D1 | Ranker: score option labels by log-probability, return an ordering | 22 Nov | D0 |
| D2 | V1 scored on `dev` | 23 Nov | D1, C1, A5 |
| D3 | Training set from the history, LoRA fine-tune, V2 scored. Second adapter in context format for V3. | 25 Nov | D2 |
| D4 | V4b: weekly retraining with a replay buffer and validity tags | 28 Nov | D3 |
| D5 | Replay ablations | 5 Dec | D4 |
| D6 | Terminal replay for the presentation: one request, one correction, the next request | 30 Nov | C5 |

### E. Deck and writeup (Ammar, everyone contributes)

| ID | Task | Due |
|---|---|---|
| E1 | One-pager for the studio | 23 Nov |
| E2 | Writeup skeleton with figure slots | 24 Nov |
| E3 | Final deck, in the proposal's style | 30 Nov |
| E4 | Rehearsal, timed | 30 Nov |
| E5 | Writeup draft | 8 Dec |
| E6 | Review, contribution statement, AI disclosure | 9 Dec |
| E7 | Submit | 10 Dec |

## 9. Risks

| Risk | Sign | Response |
|---|---|---|
| The task is too easy or only learnable by copying the oracle | Simple rule or public oracle outside the targets, or the leakage classifier beats the public oracle | Retune `world.yaml` before any model work. This is why A6 gates M1. |
| The small model cannot do the task at all | V1 near random and V2 below the simple rule | Fewer candidates, simpler table, a larger model, or precomputed features in the prompt (days to load port). Decide by 25 Nov. |
| Weekly retraining is too slow on a 16 GB laptop | D0 shows more than 30 minutes per retraining | Smaller model, fewer steps, retrain at three checkpoints instead of eight |
| No expert in time | No date fixed by 23 Nov | Go with desk research. Expert input becomes a validity check in the writeup instead of a design input. |
| Agents produce code nobody on the team understands | Someone cannot explain their PR | Smaller PRs. The owner reads and runs it before merge. |
| Integration slips to the last weekend | Smoke run red for more than a day | Tech lead stops feature work and fixes `main` |
| Thanksgiving and HW3 take more time than planned | | Two buffer days are already in: 26 Nov and 4 Dec |

**If we fall behind, cut in this order:** three seeds to one, paraphrased text to templates, router to a fixed rule, eight retrainings to three, the second pattern in week 4. Never cut the validity checks or the no-adaptation comparison.

## 10. Course concepts the project uses

| Session | Reading | Where it shows up |
|---|---|---|
| Why static models are not enough | Parisi et al. 2019 | V2 decaying over the stream. Fast and slow stores. |
| Deployment shift | Quiñonero-Candela et al. | The seven changes are different kinds of shift |
| Replay and rehearsal | Rolnick et al. 2019 | V4b's replay buffer and its ablation |
| Evaluation of continual learning | De Lange et al. | Retention, backward transfer, test-then-train |
| External memory and retrieval | Lewis et al. 2020 | Rule and news retrieval into the prompt |
| Learning from feedback | Christiano et al. 2017 | Accept and overrule as preference feedback |
| Self-improving agents | Shinn et al. 2023, Reflexion | Turning a correction into a written rule |
| Human-centered memory | Weidinger et al. | Rules in context are visible and easy to undo. Weights are neither. |

Proposal references stay: Ovadia et al. 2024, Gao et al. 2024, Biderman et al. 2024, Lopez-Paz and Ranzato 2017.
