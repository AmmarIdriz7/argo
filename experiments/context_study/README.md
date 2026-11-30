# Paul: three context experiments

Separate branch: `paul/context-experiments`, based on `b6eb029`.
Ammar's model, training loop and presentation files are unchanged.

## Status

The real local inference run is complete. Start with [findings](../../results/paul-context-study/FINDINGS.md) and [validation status](../../results/paul-context-study/VALIDATION.md). Full-repository tests are not fully green. Raw predictions, queries and call traces are included in that results folder.

## Questions

1. **Which context should we show?** Compare all notes, matching entity cards, and matching cards with old versions removed. Same facts, notes and model.
2. **Can previous replies teach a rule?** Compare no memory with earlier draft/sent decisions. Test new requests after zero, one and two observations.
3. **Does asking help?** Let the model choose a candidate explanation and ask a simulated operator to confirm or reject it. At most two questions per episode.

The explicit operator-rule condition is a reference for B and C. It tells us whether this checkpoint can use the rule when it is stated clearly.

## Data and limits

`PLAN.md` was written before scoring. `data.json` contains 160 context cases (80 contrast pairs) and 48 feedback episodes. `manifest.json` fixes their seed and hash. These are synthetic diagnostics, not expert-validated shipping emails or a sealed final exam.

The model receives structured facts and structured prior replies. We do not test parsing raw emails, extracting entities, searching a large email archive, or the full ship-profit pipeline. Exact entity lookup is the retrieval method in A. B receives the relevant past events directly.

C uses a supplied menu of four hypotheses and perfect simulated yes/no answers. It is not autonomous discovery of arbitrary business rules. Repeated names are varied; there are only four rule families. Per-family samples are too few to trust alone.

**Checkpoint:** Qwen2.5-3B-Instruct, MLX 4-bit, with Paul's earlier adapter trained on 336 synthetic examples. Ammar's current adapter weights were not available locally. Reproducing his 6,000-example practice run was stopped by the memory guard. These scores must not be compared directly with his stream result. `provenance.json` records hashes and the limitation.

## Reproduce

Use an Apple Silicon environment with the project's dependencies, a local model and the same adapter. No paid API is needed. Model weights are not included here. Replace MODEL, ADAPTER and PYTHON with local paths. Keep the shared model lock when other Argo work is running on the same machine.

```bash
# Set PYTHON, MODEL and ADAPTER to your local paths before these commands.
PYTHONPATH=src "$PYTHON" scripts/paul_context_study.py --build
PYTHONPATH=src HF_HUB_OFFLINE=1 "$PYTHON" scripts/guard.py --name context-study --lock runs/night/model.lock --max-gb 5 --min-free-gb 1.5 -- "$PYTHON" scripts/paul_context_study.py --model "$MODEL" --adapter "$ADAPTER" --out results/paul-context-study
"$PYTHON" scripts/paul_context_report.py results/paul-context-study
```

The runner resumes saved calls in the same output folder. A different checkpoint needs a new output folder. The manifest must match. No training uses these evaluation cases. The guarded 6,000-example reproduction script is retained for provenance; do not retry the failed training with unchanged memory settings.

Checks: `tests/test_paul_context_study.py` covers scope, version handling, contrast labels and feedback consistency. Repository-wide checks are recorded with the completed report.
