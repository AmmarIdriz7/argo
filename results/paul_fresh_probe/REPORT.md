# Independent fresh yes/no probe, 28 Nov 2026

This is a local development probe of whether a Qwen model can learn to read fictional office rules. It is **not** a result on Argo shipping emails, the calculator delta, the fresh eight-week harness, or the sealed exam.

## Method

- Model: `mlx-community/Qwen2.5-3B-Instruct-4bit` (public base model, downloaded locally).
- Question: next-token `P(yes)` against `P(no)` after `Answer:`; fixed decision threshold 0.5. Both answers are single tokens in this tokenizer.
- Practice: 210 fictional matched pairs / 420 cases, 30 pairs per rule type. Whole pairs were split by rule type: 168 pairs / 336 cases for training, 42 pairs / 84 cases held out. No held-out case was used for LoRA training or validation. The [split](template_split.json) records every pair ID.
- Training: one LoRA pass, 336 steps, batch 1, rank 8, 8 layers, learning rate 2e-5, max sequence length 1024. Longest scored training line was 162 tokens. The [training metadata](train_meta.json) records the completed run. Adapter weights remain local under `runs/paul-fresh-probe/train/adapter` and are not committed.
- Transfer check: 140 additional fictional pairs / 280 cases with different names and rule wording, generated in `data/augmentation/fresh_transfer_gate.jsonl`. None was used in training. This check was created after seeing the first held-out result, so it is a development check, not a preregistered final exam.
- All model jobs ran under `scripts/guard.py`; the training run exited 0 and peaked at 3.19 GB by the guard log.

## Results

| Check | Model | No cases right | Yes controls right | Both arms right | Overall |
| --- | --- | ---: | ---: | ---: | ---: |
| Same-template pair holdout | Base | 42/42 | 7/42 | 7/42 | 49/84 |
| Same-template pair holdout | LoRA | 42/42 | 42/42 | 42/42 | 84/84 |
| New-wording transfer | Base | 140/140 | 22/140 | 22/140 | 162/280 |
| New-wording transfer | LoRA | 113/140 | 113/140 | 86/140 | 226/280 |

The base model nearly always refused. LoRA substantially improved acceptance of allowed cases, including under new wording. On the transfer check it also missed 27 previously caught no cases. Therefore the perfect same-template holdout score does not establish reliable rule application.

The transfer failures are concentrated in port reopening (7/20 no cases right), distance limits (11/20 no cases right), Q1 with a ship-only restriction (10/20 yes cases right), and named-ship controls (11/20 yes cases right). See [base](transfer_base.json) and [trained](transfer_trained.json) summaries and the corresponding `*_cases.jsonl` files for each prediction.

## Next experiment

Use the transfer failures to design new *training* cases with different fictional names and phrasings, including yes/no near misses for reopened ports and exact distance boundaries. Keep the transfer cases themselves out of training. Then test on another fresh, separately generated wording set and finally on the Argo fresh harness, reporting both calculator-delta gains and safe errors. The current transfer set is now a development set.
