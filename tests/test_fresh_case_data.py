"""The fictional pairs must be usable as fresh yes/no training examples."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from argo.models.fresh_case_data import case_report, load_fresh_cases

DATA = Path(__file__).resolve().parents[1] / "data/augmentation/fresh_paul_cases.jsonl"


def test_committed_cases_load_and_export():
    cases = load_fresh_cases(DATA)
    report = case_report(cases)
    assert report["pairs"] == 210
    assert report["answers"] == {"no": 210, "yes": 210}
    assert all(report["shapes"][shape] == 30 for shape in (
        "age_limit", "customer_blocked", "distance_limit", "named_ship",
        "port_closed", "port_reopened", "scrubber",
    ))
    assert all(case.example().chat()["messages"][-1]["content"] == f"Answer: {case.answer}" for case in cases)


def test_rejects_incomplete_pair(tmp_path):
    cases = load_fresh_cases(DATA)
    path = tmp_path / "broken.jsonl"
    path.write_text("".join(json.dumps(case.__dict__) + "\n" for case in cases[1:]))
    with pytest.raises(ValueError, match="pair must contain"):
        load_fresh_cases(path)


def test_rejects_wrong_question_prompt(tmp_path):
    cases = load_fresh_cases(DATA)
    broken = replace(cases[0], question="q1" if cases[0].question == "q2" else "q2")
    path = tmp_path / "broken.jsonl"
    path.write_text(json.dumps(broken.__dict__) + "\n")
    with pytest.raises(ValueError, match="prompt does not match"):
        load_fresh_cases(path)
