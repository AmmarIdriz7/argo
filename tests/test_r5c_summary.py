"""scripts/r5c_summary.py (docs/plans/r5c-30nov.md): the guesses by hand, and a missing run."""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import r5c_summary as s  # noqa: E402


def row(right, hard, broken, old, n=322):
    return {"right": right, "n": n, "hard_right": hard, "safe_broken": broken, "old_right": old, "old_n": 29}


def test_guesses_by_hand():
    look = {"R3": row(290, 65, 6, 28), "R5": row(239, 51, 43, 14), "R3c": row(285, 60, 5, 29),
            "R5c": row(282, 55, 10, 25)}  # fmt: skip
    q1 = {1: (8, 8), 2: (0, 0), 3: (2, 8)}  # week 2: never asked, so it does not count as 0 "yes"
    v = [v for _, v in s.guesses(look, q1)]
    # 87.6% against 90.1% (2.5 points), 25 < 28 old rules, 55 < 65 hard; with R3c: 88.5%, 25 < 29
    assert v == ["held", "held", "held", "held", "held", "held", "held"]
    q1[3] = (0, 8)
    assert s.guesses(look, q1)[1][1] == "did not hold"


def test_r5c_missing(tmp_path):
    look = {n: {"state": "did not run"} for n in ("R3", "R5", "R3c", "R5c")}
    assert all(v.startswith("cannot check") for _, v in s.guesses(look, {}))
