# Paul's delta review assets for the fresh run

This branch adds the seven dated, scoped review notes and 35 matched training pairs (70 rows) requested for the fresh start. They were prepared after inspecting labelled `ext-1` cases. Treat them as development material, not an independent evaluation or evidence that a model improved.

## Files

- `configs/notes/look_paul_review.yaml`: seven notes, including the post-hoc Parana and ballast hypotheses. The file preserves dates, scope, sources, and the distinction between a stated rule and an inference.
- `data/augmentation/customer_pairs/`: 35 two-arm pairs from `history/train` only, with request/label JSONL and a manifest recording source IDs, pair IDs, counts, and file hashes. Both arms must stay together in training.
- `scripts/build_training_pairs.py`: reproduces the pairs from the source world. The committed JSONL is sufficient to review them; rebuilding is optional.
- `data/augmentation/fresh_paul_cases.jsonl`: an additional 210 fictional Q1/Q2 pairs (420 cases), with 30 no/yes pairs for each of the seven fresh rule shapes. `scripts/build_fresh_practice_pairs.py --check` verifies deterministic generation and the manifest hash. It reads no world files.
- `docs/PAUL_DELTA_REVIEW.md` and `docs/PAUL_DELTA_EXPERIMENT.md`: case review and limits of the earlier checks.

## Fit with `docs/plans/fresh-build-design.md`

The committed pairs are **not** `src/argo/fresh/practice.py` `Case` records. They are raw shipping requests and labels for the old ranker format. Setting `fresh.practice.paul_pairs` to either JSONL file without converting it to Q1/Q2 prompts would be wrong. D9 currently leaves the path null; the fresh run should keep it null unless WP2 builds and checks a conversion that uses only `history/train`, retains both pair arms, and produces the same prompt format as the fresh system. The 35 pairs are concentrated in age (30), with four past port-closure pairs and one named-ship pair; they do not cover all seven fresh practice shapes.

The new `fresh_paul_cases.jsonl` file follows the planned `Case.to_dict` fields and covers all seven shapes with paired no/yes controls. It includes allowed ships exactly on age and ballast limits and Q1 cases where a customer restricts a ship but the request itself may still be taken. WP2 should validate it against the implemented `Case.from_dict` or `read_cases` before setting `fresh.practice.paul_pairs` to this path. It is a supplement to the planned 6,000 made-up practice cases, not a replacement. Its names and rules are fictional, so it teaches rule application without pre-teaching future real customer rules. Keep Gate A's 600 cases separate and unseen.

An independent loader in `src/argo/models/fresh_case_data.py` already validates the cases, pairs, prompt endings, and fictional names. Run `PYTHONPATH=src python3 scripts/prepare_fresh_paul_cases.py` to export the 420 cases as mlx-lm chat rows under `runs/paul-fresh-practice/`; this prepares data without loading or training a model. WP2 can reuse the loader or compare its own `read_cases` against it.

The independent probe in `scripts/fresh_paul_probe.py` holds out six whole pairs per rule shape (84 cases total), scores the base model's next-token yes/no probability, trains one LoRA pass on the other 336 cases, then scores the held-out cases again. Run `PYTHONPATH=src python3 scripts/fresh_paul_probe.py --fake` to test the file path without a model. A real `--train` invocation must run under `scripts/guard.py` on an Apple Silicon machine with the base model available. Its before/after score is only a synthetic template holdout, not evidence of Argo stream delta or safe accuracy; those require the fresh harness and a separate world.

The local model run and an additional new-wording transfer check are documented in `results/paul_fresh_probe/REPORT.md`. The transfer set was never used in training and is now a development set. It shows a meaningful tradeoff: LoRA improves allowed-case acceptance while losing some rule catches. Use a different untouched set for the next training iteration's final check.

The seven-note file is also **not** a drop-in replacement for the fresh `F-GIVEN` notes. The fresh plan excludes EU carbon emails, while `ets-review` is an EU carbon note. `parana-scrubber-hypothesis-review` is an inference from silent corrections, so it cannot be counted as information available before that feedback. For gate B, keep the design's three always-held rules and its `hand_notes_always` IDs (`anatolia-age`, `maghreb-elbe-trader`, `ballast-limit`); Paul's file uses different IDs and was prepared after looking at labelled cases.

If these assets are used, record the exact note IDs and converted pair IDs in the run config/report. Evaluate on the untouched check world, and report delta gains alongside safe errors. No model was trained or evaluated by this patch.
