"""scripts/look.py without a model: notebook lines from a run log, percent, and the option table."""

from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

import pytest

from argo.models.prompt import build_prompt
from test_prompt import request

SPEC = importlib.util.spec_from_file_location("look", Path(__file__).parents[1] / "scripts" / "look.py")
look = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(look)


def entry(eid: str, text: str, kind: str = "rule") -> dict:
    return {"id": eid, "type": kind, "text": text, "source": "x", "created": "2026-10-01T00:00:00Z",
            "status": "active", "replaces": None, "uses": 0}  # fmt: skip


def write_log(path: Path, records: list[dict]) -> Path:
    path.write_text("".join(json.dumps(r) + "\n" for r in records))
    return path


def test_lines_and_answer_from_the_run_log(tmp_path):
    log = write_log(tmp_path / "log.jsonl", [
        {"kind": "notebook", "op": "add", "entry": entry("e1", "Atlas Cement only  accepts ships of 7 years."), "at": None},
        {"kind": "notebook", "op": "add", "entry": entry("e2", "Rades closed.", "fact"), "at": None},
        {"kind": "decision", "request_id": "REQ-00001", "choice": "AB-01", "notebook_ids": []},
        {"kind": "decision", "request_id": "REQ-01475", "choice": "NO_SHIP", "notebook_ids": ["e1", "e2"]},
    ])  # fmt: skip
    lines, choice = look.notebook_from_run(log, "REQ-01475")
    assert lines == ["[rule] Atlas Cement only accepts ships of 7 years.", "[fact] Rades closed."]  # spaces collapsed
    assert choice == "NO_SHIP"
    assert look.notebook_from_run(log, "REQ-00001") == ([], "AB-01")


def test_long_lines_are_cut_like_in_the_run(tmp_path):
    log = write_log(tmp_path / "log.jsonl", [
        {"kind": "notebook", "op": "add", "entry": entry("e1", "x" * 300), "at": None},
        {"kind": "decision", "request_id": "REQ-1", "choice": "AB-01", "notebook_ids": ["e1"]},
    ])  # fmt: skip
    (line,), _ = look.notebook_from_run(log, "REQ-1", line_chars=20)
    assert line == "[rule] xxxxxxxxxx..." and len(line) <= 20


def test_missing_request_stops(tmp_path):
    log = write_log(tmp_path / "log.jsonl", [{"kind": "end_week", "week": 1}])
    with pytest.raises(SystemExit):
        look.notebook_from_run(log, "REQ-9")


def test_percent_adds_up_to_100():
    p = look.percent({"A": math.log(0.6), "B": math.log(0.2), "N": math.log(0.2)})
    assert p == pytest.approx({"A": 60.0, "B": 20.0, "N": 20.0})


def test_option_table_marks_the_right_answer():
    req = request()  # A = AB-07 (money 127k, rank 1), B = AB-09 (rank 2)
    prompt = build_prompt(req, "Handbook text.")
    out = look.rows(req, prompt, {"A": 70.0, "B": 10.0, "N": 20.0}, {"A": 90.0, "B": 5.0, "N": 5.0}, "AB-09")
    assert out[0].split() == ["label", "ship", "money", "rank", "with", "notes", "without"]
    assert out[1].split() == ["A", "Hanse", "Pioneer", "1", "70.0%", "90.0%"]
    assert out[2].split() == [">", "B", "Elbe", "Trader", "2", "10.0%", "5.0%"]
    assert out[3].split() == ["N", "no", "ship", "(decline)", "20.0%", "5.0%"]
    assert "without" not in look.rows(req, prompt, {"A": 1.0, "B": 1.0, "N": 98.0}, None, "NO_SHIP")[0]
