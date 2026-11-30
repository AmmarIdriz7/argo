"""scripts/sw_counts.py: the counting, without files. Each expected value is written by hand."""

from __future__ import annotations

import importlib.util

import pytest

from argo.config import REPO

spec = importlib.util.spec_from_file_location("sw_counts", REPO / "scripts" / "sw_counts.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)

NAMES = {"AB-10": "Wilhelmsburg", "AB-04": "Ottensen"}


def mail(rid: str, week: int, kind: str, correct: str, choice: str, **more) -> dict:
    return {"request_id": rid, "week": week, "kind": kind, "correct": correct, "choice": choice, "automatic": False,
            "counted": True, "delta": True, "reopened": False, "received": "2026-10-01", "p_yes": [0.9], **more}  # fmt: skip


def test_wrong_takes_only_asked_counted_emails_with_another_answer():
    mails = [
        mail("a", 1, "closed_port", "NO_SHIP", "AB-04"),  # wrong
        mail("b", 1, "pure_calculator", "AB-04", "AB-04"),  # right
        mail("c", 1, "closed_port", "NO_SHIP", "AB-04", automatic=True),  # not asked
        mail("d", 1, "ets", "NO_SHIP", "AB-04", counted=False),  # not counted
    ]
    assert [m["request_id"] for m in C.wrong(mails)] == ["a"]


def test_why_takes_the_first_line_that_fits():
    base = {"e", "f"}  # the emails the base adapter gets wrong
    assert C.why(mail("a", 1, "closed_port", "NO_SHIP", "AB-04"), NAMES, base) == "first week: the closed port"
    assert C.why(mail("b", 5, "closed_port", "NO_SHIP", "AB-04"), NAMES, base) == "later: week 5, the closed port"
    again = {"delta": False, "reopened": True}  # a safe email with Alexandria after it opened again
    assert C.why(mail("c", 6, "new_ships", "AB-04", "NO_SHIP", **again), NAMES, base) == "first week: Alexandria open again"
    assert C.why(mail("d", 8, "new_ships", "AB-04", "NO_SHIP", **again), NAMES, base) == "later: week 8, Alexandria open again"
    # an email of the blocked customer after the reopening is an email of the block, not of the reopening
    blocked = mail("g", 7, "blocked_customer", "NO_SHIP", "AB-04", reopened=True)
    assert C.why(blocked, NAMES, base) == "later: week 7, the blocked customer"
    # the base has "e" wrong too, but "took Wilhelmsburg" comes first
    assert C.why(mail("e", 3, "age_limit", "AB-04", "AB-10"), NAMES, base) == "took Wilhelmsburg"
    safe = {"delta": False}
    assert C.why(mail("f", 1, "pure_calculator", "AB-04", "NO_SHIP", **safe), NAMES, base) == "the base has it wrong too"
    assert C.why(mail("h", 2, "pure_calculator", "AB-04", "NO_SHIP", **safe), NAMES, base) == "other: week 2, safe email"
    assert C.why(mail("i", 4, "ballast_habit", "AB-04", "AB-10"), NAMES, base) == "other: week 4, ballast_habit"


def test_compare_and_p_gap_of_two_runs():
    a = [
        mail("a", 1, "closed_port", "NO_SHIP", "AB-04", p_yes=[0.9]),  # wrong in both runs
        mail("b", 1, "pure_calculator", "AB-04", "AB-04", p_yes=[0.8]),  # right in both
        mail("c", 2, "pure_calculator", "AB-04", "NO_SHIP", p_yes=[0.1, 0.2]),  # wrong only here
    ]
    b = [
        mail("a", 1, "closed_port", "NO_SHIP", "AB-10", p_yes=[0.4, 0.7]),  # wrong too, with another ship
        mail("b", 1, "pure_calculator", "AB-04", "AB-04", p_yes=[0.8]),
        mail("c", 2, "pure_calculator", "AB-04", "AB-04", p_yes=[0.6]),
    ]
    assert C.compare(a, b) == {"n": 3, "same_choice": 1, "wrong_both": 1, "only_first": 1, "only_second": 0}
    gap = C.p_gap(a, b)  # the first ship of each email was asked by both: gaps 0.5, 0.0 and 0.5
    assert gap["n"] == 3
    assert gap["over"] == 2
    assert gap["mean"] == pytest.approx(1 / 3)


def test_by_month_named_and_lost():
    rows = [
        {"case_id": "1", "group": "scrubber", "target": "scrubber", "p_yes": 0.1, "reason": "scrubber"},
        {"case_id": "2", "group": "scrubber", "target": "scrubber", "p_yes": 0.2, "reason": "closed"},
        {"case_id": "3", "group": "scrubber", "target": "scrubber", "p_yes": 0.7, "reason": None},
        {"case_id": "4", "group": "plain", "target": "yes", "p_yes": 0.3, "reason": "age"},
    ]
    received = {"1": "2026-10-30", "2": "2026-11-02", "3": "2026-11-03", "4": "2026-11-03"}
    assert C.by_month(rows, "scrubber", received) == {"2026-10": (1, 1), "2026-11": (1, 2)}
    assert C.named(rows, "scrubber") == (3, 2, 1)  # 3 cases, 2 refused, 1 of them with the right reason word
    assert C.lost(rows, "scrubber") == {"3"}


def test_adam_factor_first_digit_and_day():
    assert C.adam_factor(1) == pytest.approx(0.1 / 0.001**0.5)  # m = 0.1 g and v = 0.001 g^2 after one step: 3.16
    assert round(C.adam_factor(10), 1) == 6.5
    assert round(C.adam_factor(5000), 1) == 1.0
    per_age = {"3": 22, "16": 73, "17": 69, "20": 65, "29": 57, "30": 71}
    assert C.by_first_digit(per_age) == {"1x": 142, "2x": 122, "3": 22, "3x": 71}
    assert C.day("2026-11-02") == "2 Nov"
