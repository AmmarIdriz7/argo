# results

Final figures and tables that the deck and the writeup cite. Each file names the commit and config that produced it.

- `extra_analyses.json`: the extra numbers the paper and `docs/STATUS_EXT.md` cite (Table C5 backward transfer, Parana decline/ship split, the week-6 line-B counts, alarm weeks, V4c-move moves and training examples, old-skills same choices, change-round and old-skills-round paired comparisons). Each number has its n, source files, a definition, the cited value and whether it matches. Made by `PYTHONPATH=src .venv/bin/python scripts/extra_analyses.py` (no model; skips runs without `done.json`).
