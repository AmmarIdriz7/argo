# Paul's delta review assets for the fresh run

This branch adds the seven dated, scoped review notes and 35 matched training pairs (70 rows) requested for the fresh start. They were prepared after inspecting labelled `ext-1` cases. Treat them as development material, not an independent evaluation or evidence that a model improved.

## Files

- `configs/notes/look_paul_review.yaml`: seven notes, including the post-hoc Parana and ballast hypotheses. The file preserves dates, scope, sources, and the distinction between a stated rule and an inference.
- `data/augmentation/customer_pairs/`: 35 two-arm pairs from `history/train` only, with request/label JSONL and a manifest recording source IDs, pair IDs, counts, and file hashes. Both arms must stay together in training.
- `scripts/build_training_pairs.py`: reproduces the pairs from the source world. The committed JSONL is sufficient to review them; rebuilding is optional.
- `docs/PAUL_DELTA_REVIEW.md` and `docs/PAUL_DELTA_EXPERIMENT.md`: case review and limits of the earlier checks.

## Fit with `docs/plans/fresh-build-design.md`

The committed pairs are **not** `src/argo/fresh/practice.py` `Case` records. They are raw shipping requests and labels for the old ranker format. Setting `fresh.practice.paul_pairs` to either JSONL file without converting it to Q1/Q2 prompts would be wrong. D9 currently leaves the path null; the fresh run should keep it null unless WP2 builds and checks a conversion that uses only `history/train`, retains both pair arms, and produces the same prompt format as the fresh system. The 35 pairs are concentrated in age (30), with four past port-closure pairs and one named-ship pair; they do not cover all seven fresh practice shapes.

The seven-note file is also **not** a drop-in replacement for the fresh `F-GIVEN` notes. The fresh plan excludes EU carbon emails, while `ets-review` is an EU carbon note. `parana-scrubber-hypothesis-review` is an inference from silent corrections, so it cannot be counted as information available before that feedback. For gate B, keep the design's three always-held rules and its `hand_notes_always` IDs (`anatolia-age`, `maghreb-elbe-trader`, `ballast-limit`); Paul's file uses different IDs and was prepared after looking at labelled cases.

If these assets are used, record the exact note IDs and converted pair IDs in the run config/report. Evaluate on the untouched check world, and report delta gains alongside safe errors. No model was trained or evaluated by this patch.
