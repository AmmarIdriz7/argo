"""Pair-safe split and scoring counts for the synthetic fresh probe."""

from pathlib import Path

from argo.models.fresh_case_data import load_fresh_cases
from argo.models.fresh_probe import evaluate, split_pairs

DATA = Path(__file__).resolve().parents[1] / "data/augmentation/fresh_paul_cases.jsonl"
TRANSFER = Path(__file__).resolve().parents[1] / "data/augmentation/fresh_transfer_gate.jsonl"


def test_split_keeps_pairs_and_shapes():
    train, test = split_pairs(load_fresh_cases(DATA))
    assert len(train) == 336 and len(test) == 84
    assert {case.pair_id for case in train}.isdisjoint({case.pair_id for case in test})
    assert {case.shape for case in test if case.answer == "no"} == {
        "port_closed", "port_reopened", "customer_blocked", "age_limit",
        "scrubber", "distance_limit", "named_ship",
    }


def test_score_counts_pair_success():
    _, test = split_pairs(load_fresh_cases(DATA))
    truth = {case.prompt: case.answer for case in test}
    result, rows = evaluate(test, lambda prompt: 0.9 if truth[prompt] == "yes" else 0.1)
    assert result["overall"] == {"right": 84, "n": 84}
    assert result["pairs_both_right"] == result["pairs_n"] == 42
    assert len(rows) == 84


def test_transfer_gate_is_separate_and_balanced():
    practice = load_fresh_cases(DATA)
    transfer = load_fresh_cases(TRANSFER)
    assert len(transfer) == 280
    assert {case.pair_id for case in practice}.isdisjoint({case.pair_id for case in transfer})
    assert all("Qadara Trading" in case.prompt and "Zavora Works" not in case.prompt for case in transfer)
    assert sum(case.answer == "no" for case in transfer) == sum(case.answer == "yes" for case in transfer) == 140
