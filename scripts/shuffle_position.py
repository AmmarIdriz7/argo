"""Does a system read the numbers or only the position? (docs/NIGHT_RUN.md B6 job 9.) No model loads here.

    PYTHONPATH=src .venv/bin/python scripts/shuffle_position.py runs/v2-shuffled-dev runs/v2-dev [--split dev]

For each run, on the non-automatic decisions of the split:
  - top-1 (argo.eval.metrics.accuracy, with and without automatic emails)
  - label_A: the choice is the first row shown to the model (for "-shuffled" systems the seeded shown order of
    argo.models.system_v2_shuffled.shown_order; for others the table order)
  - calc_best: the choice is the calculator's best ship = logged table[0], wherever it was shown
  - no_ship: the choice is NO_SHIP
  - chance_A_is_best: how often the shown first row is also the calculator's best (1.0 for unshuffled runs)
  - shown_position: how often the choice sat at shown position 1, 2, ... (N = no ship)
Writes position.json in each run folder and prints one JSON line per run.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from argo.config import DEFAULT_CONFIG, load_config
from argo.eval.metrics import accuracy, answer_key, decisions, pct, read_run
from argo.models.system_v2_shuffled import shown_order
from argo.schemas import NO_SHIP


def position_scores(cfg: dict, rows: list[dict], key: dict, seed: int) -> dict:
    shuffled = str(cfg.get("system", "")).endswith("-shuffled")
    manual = [r for r in rows if not r["automatic"]]
    n = len(manual)
    a = best = no = a_is_best = 0
    pos: Counter = Counter()
    for r in manual:
        shown = shown_order(r["request_id"], r["table"], seed) if shuffled else list(r["table"])
        c = r["choice"]
        a += c == shown[0]
        best += c == r["table"][0]
        no += c == NO_SHIP
        a_is_best += shown[0] == r["table"][0]
        pos["N" if c == NO_SHIP else str(shown.index(c) + 1)] += 1
    return {
        "run_id": cfg.get("run_id"), "system": cfg.get("system"), "shuffled": shuffled, "seed": seed,
        "top1_all": accuracy(rows, key), "top1_without_automatic": accuracy(manual, key),
        "n_non_automatic": n, "label_A": pct(a, n), "calc_best": pct(best, n), "no_ship": pct(no, n),
        "chance_A_is_best": pct(a_is_best, n), "shown_position": dict(sorted(pos.items())),
        "too_few": n < 20,
    }  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--split", default="dev")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    a = ap.parse_args()
    seed = load_config(a.config)["seeds"]["global"]
    from argo.sim.course import Course

    course = Course()
    for run in a.runs:
        cfg, rows = read_run(run)
        rows = decisions(rows, a.split)
        key = answer_key(course, [r["request_id"] for r in rows])
        out = position_scores(cfg, rows, key, seed) | {"split": a.split}
        (Path(run) / "position.json").write_text(json.dumps(out, indent=1))
        print(json.dumps(out))


if __name__ == "__main__":
    main()
