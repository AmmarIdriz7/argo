# Workstream D: models and training

> **Status 21 Nov.** This brief is from 19 Nov. **Built** in a different form: `src/argo/models/` (ranker, LoRA training, weekly retrain with and without replay). Model: Qwen2.5 3B, 4-bit, MLX. All model jobs go through `scripts/guard.py` (see `docs/MEMORY_INCIDENT.md`).
> All code was built in the night run of 20 to 21 Nov by one builder (Ammar with Claude), see `docs/NIGHT_RUN.md` and `docs/DECISIONS.md`. Results: `docs/STATUS.md`.
>
> Nothing below is deleted. It is the history of how we planned.

**Owner:** Anton. **Folder:** `src/argo/models/`. **Branch prefix:** `d/`.

## Mission

The weights side of Argo: a small local model that ranks candidate ships, a LoRA fine-tune on six months of history, and weekly retraining on corrections with replay that learns the new without losing the old.

## Read first

1. [EXPERIMENT_DESIGN.md](../EXPERIMENT_DESIGN.md), sections 2, 7, 8 and 11
2. `src/argo/interfaces.py`: you implement `Ranker`, and with C the systems `v1`, `v2`, `v4b`

## What you hand to the others

- `Ranker` implementations: base model, model plus adapter. `rank(prompt)` returns the option labels best first, from log-probabilities of each label as the next token.
- `train_adapter(examples, init=None, out=...)` where an example is a `Prompt` plus the correct label.
- The systems `v1`, `v2` and `v4b`.
- Model weights and adapters stay out of git (`.models/`, `runs/`). Record the model id and revision in the run folder.

## Tasks

| ID | Task | Check |
|---|---|---|
| D0 | Pick the model. On a 16 GB Apple Silicon laptop measure: requests per minute at a 1,200-token prompt, and minutes per LoRA run on 500 examples. Write the numbers into `docs/DECISIONS.md`. | At least 20 requests per minute, at most 30 minutes per retraining, or a plan B |
| D1 | Ranker by label log-probability. Batch where possible. Cache by prompt hash. | Returns every label exactly once. Deterministic. |
| D2 | V1 on `dev` | A number above random. If not, tell the team the same day. |
| D3 | Training examples from the history through C's prompt builder. Fine-tune. V2. A second adapter in the context format for V3 and later. | V2 beats V1 and the simple rule on the last history weeks held out for validation |
| D4 | V4b: replay buffer, weekly retraining in `end_week`, validity tags on buffered corrections | Learns the emission-cost pattern within two retrainings. Retention with replay above retention without. |
| D5 | Ablations: no replay, replay ratio 0.25, 0.5, 1.0, stale corrections kept or dropped | Numbers in `results/` |
| D6 | Terminal replay for the presentation | Runs offline in under two minutes |

## Design notes

- **Candidates for the model:** try in this order and stop when one clears D0: a 3 to 4 billion parameter instruct model at 4-bit, then a 1.5 billion one. Use MLX (`mlx-lm`) for both inference and LoRA. A GPU or Colab is fine for the three-seed runs if a laptop is too slow, but everything must also run locally once.
- **Validation is the end of the history,** never the stream. Hold out the last two history weeks for early stopping and hyperparameters.
- **Weekly retraining:** continue from last week's adapter. Train on this week's corrections and accepted decisions plus a sample from the buffer. The buffer starts as a sample of the history.
- **Stale items:** a buffered correction can be marked expired by the context side (the port reopened, a rule was replaced). Dropping expired items from replay is one of the ablations.
- **Option labels are shuffled** per request by the prompt builder, so the model cannot learn a position.

## Rules

- Public types only. A test fails the build if this folder imports hidden types or anything from `argo.sim`.
- No training or tuning on stream requests before they were scored.
- Fixed seeds. Record model id, revision, adapter config, steps and learning rate in every run folder.
- Do not edit `src/argo/sim`, `eval` or `context`.

## Done when

V1, V2 and V4b run through the harness on `dev`, the replay ablation is in `results/`, and the terminal replay works offline.
