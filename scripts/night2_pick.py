"""Which notebook model is the better one? Chosen on old emails only, never on the test weeks
(docs/plans/night-23nov.md, "Rules we keep"). Reads results/night2_gates_try6b.json and ..._try8.json.

    try 8 may run on the test weeks  if it passes the table test (R1) and the note test (R3)
    try 8 is the better one          if it may run and is fooled by fewer near misses than try 6b (paired count)
    else                             try 6b

    PYTHONPATH=src .venv/bin/python scripts/night2_pick.py                 # the choice with its reasons, as JSON
    PYTHONPATH=src .venv/bin/python scripts/night2_pick.py --field better  # try6b or try8
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def pick(g6: dict | None, g8: dict | None) -> dict:
    ok8 = bool(g8) and bool(g8["pass"]["R1"]) and bool(g8["pass"]["R3"])
    n6 = g6["near_fooled_paired"]["pct"] if g6 else None
    n8 = g8["near_fooled_paired"]["pct"] if g8 else None
    better = "try8" if ok8 and n6 is not None and n8 < n6 else "try6b"
    if not g8:
        why = "try 8 has no check file (not trained, or its check did not finish)"
    elif not g6:
        why = "there is no try 6b check, so the near misses cannot be compared: try 6b stays (rule of the plan)"
    elif not ok8:
        why = f"try 8 fails the table test or the note test (R1 {g8['R1_dev_sorted']}, obey {g8['obey']['pct']}%)"
    elif better == "try8":
        why = f"try 8 passes R1 and R3 and is fooled by fewer near misses ({n8}% against {n6}%)"
    else:
        why = f"try 8 passes R1 and R3 but is not fooled by fewer near misses ({n8}% against {n6}%)"
    return {"better": better, "try8_stream": "yes" if ok8 else "no", "why": why,
            "near_fooled_paired_pct": {"try6b": n6, "try8": n8}}  # fmt: skip


def read(name: str) -> dict | None:
    p = REPO / "results" / f"night2_gates_{name}.json"
    return json.loads(p.read_text()) if p.exists() else None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--field", choices=("better", "try8_stream"))
    a = ap.parse_args()
    out = pick(read("try6b"), read("try8"))
    print(out[a.field] if a.field else json.dumps(out))


if __name__ == "__main__":
    main()
