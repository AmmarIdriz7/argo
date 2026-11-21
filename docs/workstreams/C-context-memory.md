# Workstream C: context, memory and router

> **Status 21 Nov.** This brief is from 19 Nov. **Built** in a different form: `src/argo/context/` (notebook, librarian, router, each with a keyword and a model version).
> All code was built in the night run of 20 to 21 Nov by one builder (Ammar with Claude), see `docs/NIGHT_RUN.md` and `docs/DECISIONS.md`. Results: `docs/STATUS.md`.
>
> Nothing below is deleted. It is the history of how we planned.

**Owner:** Ammar. **Folder:** `src/argo/context/`. **Branch prefix:** `c/`.

## Mission

Everything Argo knows that is not in its weights: the fleet table, the news, the company rules, the lexicon. Build the prompt, learn rules from corrections the same day, forget them when they stop being true, and decide which corrections go to the weights instead.

## Read first

1. [EXPERIMENT_DESIGN.md](../EXPERIMENT_DESIGN.md), sections 2, 7 and 12
2. `src/argo/interfaces.py`: you implement `System` and consume `Ranker`

## What you hand to the others

- `build_prompt(request, fleet, memory) -> Prompt` for D. The bare version (no memory) is what V1 and V2 use.
- The systems `v3`, `v4a` and, with D, `v4c`, each satisfying `System`.
- A memory that can be printed: every rule with its text, subject, start date, the correction it came from, and whether it is active. This is the "visible and easy to undo" claim, and it is what the demo shows.

## Modules

```
context/
  prompt.py     request + candidates table + option labels -> Prompt
  fleet.py      fleet snapshot -> compact rows: name, class, size, age, cranes, where and when free
  lexicon.py    nicknames -> canonical ships, ports, customers. Grows when ships are bought.
  news.py       store news, retrieve by entity, expire news that later news reverses
  rules.py      rule memory: add, supersede, expire, retrieve within a budget
  extract.py    correction reason -> rule, using the local model with a fixed output schema
  router.py     correction -> context now, weight buffer, or both
  systems.py    V3, V4a, V4c
```

## Tasks

| ID | Task | Check |
|---|---|---|
| C1 | Prompt builder with shuffled option labels and DECLINE. Stable format, under 1,200 tokens. | Snapshot test. Same request, same prompt. |
| C2 | Lexicon and news store | "RBCT" finds Richards Bay. A reopening item expires the closure item. |
| C3 | V3 | Beats V2 on requests affected by the port closure and the ship purchase |
| C4 | Rule memory and extraction | On scripted corrections: adds a rule, replaces a 15-year limit with a 20-year one, keeps the source |
| C5 | V4a: rules extracted in `learn`, activated in `end_day` | On the week 2 rule: right on the next affected request after the first clear correction |
| C6 | Router and V4c. Agree the weight-buffer format with D. | Placement accuracy reported by B against hidden kinds |
| C7 | Ablations: router variants, rule expiry on and off, context budget | Numbers in `results/` |

## Design notes

- **Retrieval, not everything.** Only rules and news that mention this request's customer, ports or candidate ships go into the prompt, newest first, within a fixed budget.
- **A rule has a life.** Start date, optional end date, source correction, and a link to the rule it replaced.
- **Extraction uses the model, not a regex.** The operator's wording is paraphrased on purpose. If extraction is unsure, the correction goes to the weight buffer.
- **Dates in probes are shifted to the present** by the runner. Do not expire anything by comparing against wall-clock time.
- **`decide` has no side effects.** All learning happens in `learn`, `end_day` and `end_week`.

## Rules

- Public types only. A test fails the build if this folder imports hidden types or anything from `argo.sim`.
- No entity names, rules or thresholds hard-coded from the simulator. Everything Argo knows comes through the handbook, the news, the fleet table or a correction.
- Do not edit `src/argo/sim`, `eval` or `models`.

## Done when

V3, V4a and V4c run through the harness on `dev`, the memory can be printed after any day, and the router ablation is in `results/`.
