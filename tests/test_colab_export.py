"""scripts/colab/export_prompts.py: shuffled training rows and the header without 'best money first'. No model."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

from argo import schemas as s
from argo.models.prompt import build_prompt
from test_system_shuffled import big_request

_spec = importlib.util.spec_from_file_location("export_prompts", Path(__file__).parents[1] / "scripts/colab/export_prompts.py")
ex = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ex)
sys.path[:] = [p for p in sys.path if p]  # the script trims sys.path; keep the test path usable


class Rec:
    def __init__(self, request, chosen):
        self.request, self.chosen = request, chosen


def test_unsorted_text_drops_the_sorted_words_only():
    text = "x\nShips that can do it, best money first (money = result, thousand USD, highest first):\ny"
    assert ex.unsorted_text(text) == "x\nShips that can do it (money = result, thousand USD):\ny"
    with pytest.raises(ValueError):
        ex.unsorted_text("no header here")


def test_unsorted_text_on_a_real_prompt():
    text = build_prompt(big_request(), "handbook").text
    out = ex.unsorted_text(text)
    assert "best money first" not in out and "highest first" not in out and "lowest first" not in out
    assert out.count("\n") == text.count("\n")


def test_shuffled_example_keeps_the_chosen_ship():
    r = big_request()
    chosen = r.table[2].vessel_id  # label C in the sorted table
    e = ex.shuffled_example(Rec(r, chosen), "handbook", seed=5)
    shuffled = ex.shuffle_table(r, 5)
    assert next(q.label for q in shuffled.table if q.vessel_id == chosen) == e.label
    row = next(line for line in e.text.splitlines() if line.startswith(e.label + " |"))
    assert r.table[2].name in row


def test_no_ship_stays_n_and_automatic_is_skipped():
    r = big_request()
    assert ex.shuffled_example(Rec(r, s.NO_SHIP), "h", seed=1).label == "N"
    auto = r.model_copy(update={"automatic": True})
    assert ex.shuffled_example(Rec(auto, s.NO_SHIP), "h", seed=1) is None
    rows = ex.dev_rows([Rec(auto, s.NO_SHIP), Rec(r, r.table[0].vessel_id)], "h", shuffle_seed=None)
    assert rows[0] == {"id": r.request_id, "automatic": True, "auto_right": True}
    assert rows[1]["target"] == "A" and rows[1]["labels"][-1] == "N"
