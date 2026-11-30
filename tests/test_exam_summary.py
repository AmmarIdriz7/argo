"""scripts/exam_summary.py and the --final switches of the exam (docs/plans/exam-30nov.md)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import exam_summary as es  # noqa: E402
import fresh_scores as fs  # noqa: E402

from argo.sim.course import FINAL_ENV, SEALED  # noqa: E402


def row(right, n=10, corr=0):
    return {"right": right, "n": n, "hard_right": 0, "hard_n": 0, "safe_broken": 0, "safe_n": n, "corrections": corr}


@pytest.mark.skipif(not (REPO / "runs/final-check-r2-1/fresh_scores.json").exists(), reason="check runs not here")
def test_check_world_rows_match_the_final_night_summary():
    # results/final-night/SUMMARY.md: R1 252/306, 54 corr.; R2 302/306, 4; R7 287/306, 19; R8 296/306, 10
    t = es.table(REPO, "check")
    assert (t["R1"]["right"], t["R1"]["n"], t["R1"]["corrections"]) == (252, 306, 54)
    assert (t["R2"]["right"], t["R2"]["corrections"], t["R2"]["safe_broken"]) == (302, 4, 1)
    assert (t["R7"]["right"], t["R7"]["n"], t["R7"]["corrections"]) == (287, 306, 19)
    assert (t["R8"]["right"], t["R8"]["corrections"]) == (296, 10)


def test_a_missing_run_is_did_not_run(tmp_path):
    t = es.table(tmp_path, "exam")
    assert t["R2"] == {"state": "did not run"} and t["R7"] == {"state": "did not run"}
    assert es.cell(t["R2"]) == ("did not run", "")


def test_corrections_count_only_refused_feedback(tmp_path):
    log = tmp_path / "log.jsonl"
    rows = [{"kind": "feedback", "accepted": True}, {"kind": "feedback", "accepted": False},
            {"kind": "decision"}, {"kind": "feedback", "accepted": False}]  # fmt: skip
    log.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    assert es.corrections(log) == 2


def test_guesses_by_hand():
    # right in %: R1 50, R2 97, R3 80, R4 96, R5 40, R7 85, R8 95. Corrections: R3 30, R7 20, R2 4, R8 9
    rows = {"R1": row(50, 100), "R2": row(97, 100, 4), "R3": row(80, 100, 30), "R4": row(96, 100),
            "R5": row(40, 100), "R7": row(85, 100, 20), "R8": row(95, 100, 9)}  # fmt: skip
    assert [v for _, v in es.guesses(rows)] == ["held"] * 6
    rows["R2"] = row(95, 100, 4)  # now R4 (96) beats R2, and R2 is under 96%
    v = [v for _, v in es.guesses(rows)]
    assert v[0] == "did not hold" and v[1] == "did not hold"


def test_a_guess_on_a_missing_run_cannot_be_checked():
    rows = {k: {"state": "did not run"} for k in ["R1", "R2", "R3", "R4", "R5", "R7", "R8"]}
    assert all(v.startswith("cannot check") for _, v in es.guesses(rows))


def test_scores_open_the_exam_world_only_with_the_final_switch(monkeypatch):
    cfg = {"data_version": next(iter(SEALED))}
    monkeypatch.delenv(FINAL_ENV, raising=False)
    assert fs.sealed(cfg) is True
    monkeypatch.setenv(FINAL_ENV, "1")
    assert fs.sealed(cfg) is False
    assert fs.sealed({"data_version": "argo-ext-1.0"}) is False


def test_final_mails_refuses_the_exam_world_without_the_switch(monkeypatch, tmp_path):
    import final_mails

    monkeypatch.delenv(FINAL_ENV, raising=False)
    assert final_mails.main(["--world", "ext-seed3", "--out", str(tmp_path)]) == 2
    assert not list(tmp_path.iterdir())
