# Run records (first night)

Every run and every training writes a folder here. Since 24 Nov the records are in git, so the whole team can read them.

This branch has the runs of the first night (20 to 21 Nov, Paul's data version 1) and the Colab check of a 7B model (`colab/`). The night is described in `runs/night/STATE.md` and `docs/STATUS.md`.

**The newer runs are on branch `d/overnight-3b`**, in `runs/`: all runs on our extended test worlds (21 to 24 Nov), with their own `runs/README.md`. Start there.

A stream run folder has `config.json` (settings, git commit, config hash), `log.jsonl` (one line per email: Argo's answer, the right answer, the operator's reply), `scores.json` and `done.json`.

Not in git: model weights (`*.safetensors`) and optimizer states, the model lock, and the training-data copies that every training builds again. Ask Ammar if you need a weight file.
