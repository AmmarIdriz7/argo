# Run records

Every run and every training writes a folder here. Since 24 Nov the records are in git, so the whole team can read them, plan the next runs and train too.

This branch has all runs on our extended test worlds (21 to 24 Nov). The first night (20 to 21 Nov, Paul's data version 1) is in `runs/` on branch `d/colab-check`.

## What is in a folder

A stream run (`ext1-...` is test world 1, `seed2-...` is test world 2):

- `config.json`: the settings, the git commit and the config hash
- `log.jsonl`: one line per email: Argo's answer, the right answer, the operator's reply
- `scores.json`: the scores that the report and the slides use
- `done.json`: written when the run finished

A training folder:

- `brain2/tryN/`: the trained-model tries. `try5` is the trained model on slide 3, `try4` the notebook model, `try6b` and `try8` the tries that follow notes. `gates.json` says if a try passed the gates R1 to R4. `summary.json` has the training numbers.
- `brain/<world>/v4b-.../weekNN/`: weekly retraining, one folder per week (`lora.log` and `train.json`).
- `v4c-brain/<world>/.../weekNN/`: weekly retraining when the notebook and weekly retraining run together.

Other folders:

- `night/`, `night2/`: logs of the memory guard and of the night of 23 to 24 Nov (`night2/report.txt` is the morning table).
- `control-test/`: tests of Paul's operator simulator, without a model.
- `old/`: a run from before a bug fix, kept only for comparison.

## What is not in git

- **Most model weights** (`adapters.safetensors`, 13 MB each). Only the four trained adapters in `brain2/{try4,try5,try6b,try8}/best/` are in git. The 90 weekly adapters of `brain/` and `v4c-brain/` are on the GitHub release `weights-2026-11-24`: unzip them in the repo folder. The checkpoints between the best ones and the first-night weights stay on Ammar's laptop (decision P1 in `docs/DECISIONS.md`).
- **Most training data copies** (`.../data/train.jsonl`). Every training builds them again from the code, the config and the seed. The data of try 4, 5 and 8 is in git (`brain2/<try>/work/data/train.jsonl`), so you can read what those models learned from.
- **The test worlds** (`data/worlds/`). Build them with the command in `docs/DATA_EXT.md`.

## Before you train or run

Read `CLAUDE.md` first: model jobs only through `scripts/guard.py`, LoRA only through `scripts/mlx_lora.py`, and one model at a time. Every new run gets a new run id; never write into an old folder. How the training works and why we are stuck: `docs/TRAINING_EXPLAINED.md`. For a run on the test weeks, write your guess in `docs/writeup/` and commit it before the run. The last plan and its results are in `docs/plans/night-23nov.md`.
