"""The two choices of the night of 24 to 25 Nov (docs/plans/night-25nov.md), written down before the night.

    PYTHONPATH=src .venv/bin/python scripts/night3_pick.py                     # both choices, with reasons
    PYTHONPATH=src .venv/bin/python scripts/night3_pick.py --field brain       # t1, t2 or none
    PYTHONPATH=src .venv/bin/python scripts/night3_pick.py --field shape       # a or b

brain: the better brain trained on the delta, chosen on old emails only (history/dev, never the test weeks):
the higher overall dev top-1 on the sorted table (R1), then more delta emails right on dev. A try that did not
finish is left out.
shape: the better shape of the hand notes, chosen on the look world (ext-1, decision Q1): the higher top-1 just
after a change (change exams, round own) of the two try 5 runs, then the higher top-1 on all test emails.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def brain() -> tuple[str, str]:
    rows = []
    for name in ("t1", "t2"):
        g = REPO / "runs" / "brain2" / name / "gates.json"
        if g.exists():
            d = json.loads(g.read_text())
            rows.append((d["R1_dev_sorted"], d["delta_sorted"]["right"], name, d))
    if not rows:
        return "none", "neither t1 nor t2 finished"
    rows.sort(reverse=True)
    why = "; ".join(f"{n}: dev {r1}, delta {d['delta_sorted']['right']}/{d['delta_sorted']['n']}, "
                    f"safe {d['safe_sorted']['right']}/{d['safe_sorted']['n']}" for r1, _, n, d in rows)  # fmt: skip
    return rows[0][2], why


def quick(run_id: str) -> dict | None:
    p = REPO / "runs" / run_id / "done.json"
    return json.loads(p.read_text())["quick_top1"] if p.exists() else None


def shape() -> tuple[str, str]:
    rows = []
    for s in ("a", "b"):
        q = quick(f"ext1-hand-{s}-r-full")
        if q:
            rows.append((q["change@own"]["pct"], q["stream"]["pct"], s))
    if not rows:
        return "a", "no hand-notes run with try 5 finished: shape (a), the rule as written"
    rows.sort(reverse=True)
    return rows[0][2], "; ".join(f"shape ({s}): just after a change {c}, all {a}" for c, a, s in rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--field", choices=("brain", "shape"), default=None)
    a = ap.parse_args(argv)
    b, bw = brain()
    s, sw = shape()
    if a.field == "brain":
        print(b)
    elif a.field == "shape":
        print(s)
    else:
        print(f"delta brain: {b} ({bw})")
        print(f"note shape: {s} ({sw})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
