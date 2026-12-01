"""scripts/ablation_summary.py (docs/plans/ablations-30nov.md): the numbers of the published runs, by hand."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import ablation_summary as a  # noqa: E402

HAVE = (REPO / "runs/fresh-r5-ext1-1/fresh_scores.json").exists()


@pytest.mark.skipif(not HAVE, reason="the runs of 29 Nov are not here")
def test_published_rows():
    # results/fresh/ANALYSIS.md: R2 318/322, 4 corrections, old rules 29; R5 43 safe broken, old rules 14
    r2, r5 = a.score_row(REPO / "runs/fresh-r2-ext1-1"), a.score_row(REPO / "runs/fresh-r5-ext1-1")
    assert (r2["right"], r2["n"], r2["corrections"], r2["old_right"], r2["old_n"]) == (318, 322, 4, 29, 29)
    assert (r5["safe_broken"], r5["old_right"]) == (43, 14)


@pytest.mark.skipif(not HAVE, reason="the runs of 29 Nov are not here")
def test_question_1_per_week_as_in_the_technical_report():
    # TECHNICAL_REPORT.md 5.3: R5 8 of 8, 2 of 11, then 0 of 8, 24, 14, 15, 23, 24
    q = a.q1_yes_per_week(REPO / "runs/fresh-r5-ext1-1")
    assert [q[w] for w in range(1, 9)] == [(8, 8), (2, 11), (0, 8), (0, 24), (0, 14), (0, 15), (0, 23), (0, 24)]


def test_filing_split_and_missing_run(tmp_path):
    f = {"by_kind": {"closed_port": {"n": 2, "right": 1}, "reopened_port": {"n": 1, "right": 1},
                     "parana_scrubber": {"n": 1, "right": 1}, "ballast_habit": {"n": 1, "right": 0}}}  # fmt: skip
    assert a.filing_split(f) == {"port": {"n": 3, "right": 2}, "customer": {"n": 1, "right": 1},
                                 "house": {"n": 1, "right": 0}}  # fmt: skip
    assert a.score_row(tmp_path / "none") == {"state": "did not run"}


def test_guesses_by_hand():
    def row(right, n, broken, filing=None):
        return {"right": right, "n": n, "safe_broken": broken, "filing": filing}

    look = {"R2-file": row(310, 322, 1, {"by_kind": {"closed_port": {"n": 2, "right": 1}}}),
            "R5": row(239, 322, 43), "R5b": row(280, 322, 20), "R3": row(290, 322, 6)}  # fmt: skip
    assert [v for _, v in a.guesses(look)] == ["held", "held", "held", "held"]  # 96.3%, the one miss is a port
    look["R5b"] = row(250, 322, 35)
    assert [v for _, v in a.guesses(look)][2:] == ["did not hold", "held"]
