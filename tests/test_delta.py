"""Delta score and safe score (argo.eval.delta), with hand-computed answers."""

from argo.eval.delta import calculator_choice, delta_safe, in_delta, paired
from argo.eval.metrics import Key


def row(rid, choice, table, split="stream"):
    return {"kind": "decision", "split": split, "request_id": rid, "week": 1, "choice": choice, "table": table}


KEY = {"R1": Key(correct="S1"), "R2": Key(correct="S2"), "R3": Key(correct="NO_SHIP"), "R4": Key(correct="NO_SHIP")}


def test_calculator_choice_is_the_first_row_or_no_ship():
    assert calculator_choice(row("R1", "S1", ["S1", "S2"])) == "S1"
    assert calculator_choice(row("R4", "NO_SHIP", [])) == "NO_SHIP"


def test_delta_and_safe_by_hand():
    # R1: calculator right (S1 first). R2: calculator wrong (S1 first, S2 right). R3: wrong (no ship is right).
    # R4: empty table, no ship is right: the calculator is right (safe).
    rows = [row("R1", "S1", ["S1", "S2"]), row("R2", "S2", ["S1", "S2"]), row("R3", "S1", ["S1"]), row("R4", "NO_SHIP", [])]
    assert [in_delta(r, KEY) for r in rows] == [False, True, True, False]
    res = delta_safe(rows, KEY)
    assert (res["delta"]["n"], res["delta"]["right"], res["delta"]["pct"]) == (2, 1, 50.0)
    assert (res["safe"]["n"], res["safe"]["right"], res["safe"]["pct"]) == (2, 2, 100.0)
    assert res["all"]["right"] == 3 and res["delta"]["too_few"]


def test_the_calculator_scores_0_on_delta_and_100_on_safe():
    rows = [row(r, t[0] if t else "NO_SHIP", t) for r, t in (("R1", ["S1"]), ("R2", ["S1", "S2"]), ("R3", ["S1"]), ("R4", []))]
    res = delta_safe(rows, KEY)
    assert res["delta"]["pct"] == 0.0 and res["safe"]["pct"] == 100.0


def test_paired_difference_on_delta_and_safe():
    a = [row("R1", "S2", ["S1", "S2"]), row("R2", "S2", ["S1", "S2"])]  # breaks R1, wins R2
    b = [row("R1", "S1", ["S1", "S2"]), row("R2", "S1", ["S1", "S2"])]  # the calculator
    res = paired(a, b, KEY)
    assert res["delta"]["n"] == 1 and res["delta"]["diff"] == 100.0
    assert res["safe"]["n"] == 1 and res["safe"]["diff"] == -100.0
