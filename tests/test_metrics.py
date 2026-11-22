"""argo.eval.metrics: small logs with hand-computed answers, plus one check against Paul's B3 number."""

from __future__ import annotations

import importlib.util
import json

import pytest

from argo.eval import metrics as m
from argo.eval.metrics import Key
from argo.schemas import NO_SHIP


def dec(rid, choice, ranking=None, split="stream", week=1, automatic=False, seconds=1.0, nb=()):
    return {"kind": "decision", "split": split, "request_id": rid, "received_at": "2026-10-01T00:00:00Z", "week": week,
            "choice": choice, "ranking": ranking or [choice], "table": [], "automatic": automatic, "seconds": seconds,
            "notebook_ids": list(nb)}  # fmt: skip


def fb(rid, ok):
    return {"kind": "feedback", "request_id": rid, "accepted": ok, "final": "X", "message": ""}


SHIPS = {
    "S1": {"feasible": True, "excluded_by": None, "money": 100.0},
    "S2": {"feasible": True, "excluded_by": None, "money": 60.0},
    "S3": {"feasible": True, "excluded_by": "customer_no_scrubber", "money": 150.0},
    "S4": {"feasible": False, "excluded_by": None, "money": None},
    "S5": {"feasible": True, "excluded_by": "house_max_ballast", "money": 120.0},
}
KEY = {
    "r1": Key(correct="S1", freight=True, ships=SHIPS),
    "r2": Key(correct="S1", freight=True, ships=SHIPS, changes=["no_scrubber"]),
    "r3": Key(correct=NO_SHIP, decline_reason="port_closed", ships=SHIPS, changes=["port_closure"]),
    "r4": Key(correct=NO_SHIP, decline_reason="charterer_blacklisted", ships=SHIPS, changes=["blacklist"]),
    "r5": Key(correct="S2", freight=False, ships=SHIPS),
}


def test_accuracy_top1_top3():
    rows = [dec("r1", "S1"), dec("r2", "S3", ["S3", "S2", "S1"]), dec("r3", "S1", ["S1", "S2", "S3", NO_SHIP]),
            dec("r4", NO_SHIP)]  # fmt: skip
    a = m.accuracy(rows, KEY)
    # right first: r1, r4 -> 2 of 4; in best three: r1, r2, r4 -> 3 of 4
    assert (a["n"], a["right"], a["top1"], a["top3"], a["too_few"]) == (4, 2, 50.0, 75.0, True)
    assert m.accuracy([], KEY)["top1"] is None


def test_by_week_groups_and_keeps_n():
    rows = [dec("r1", "S1", week=1), dec("r2", "S2", week=2), dec("r1", "S1", week=2)]
    bw = m.by_week(rows, KEY)
    assert bw["1"]["n"] == 1 and bw["1"]["top1"] == 100.0
    assert bw["2"]["n"] == 2 and bw["2"]["top1"] == 50.0


def test_rule_mistakes():
    rows = [
        dec("r3", "S1"),  # offer into a closed port
        dec("r4", "S2"),  # offer to a blocked customer
        dec("r2", "S3"),  # a ship the customer refuses
        dec("r1", "S4"),  # a ship that cannot do it
        dec("r1", "S5"),  # breaks the ballast habit
        dec("r1", NO_SHIP),  # declined a job a ship should take
        dec("r1", "S1"),  # fine
    ]
    rm = m.rule_mistakes(rows, KEY)
    assert rm == {"n": 7, "closed_port": 1, "blocked_customer": 1, "refused_ship": 1, "house_ballast": 1,
                  "cannot_do": 1, "missed_offer": 1, "total": 4}  # fmt: skip


def test_money_lost_only_freight_and_both_feasible():
    rows = [
        dec("r1", "S2"),  # 100 - 60 = 40 lost
        dec("r1", "S5"),  # chosen earns more (120): counted, nothing lost
        dec("r1", "S4"),  # chosen cannot do it: left out
        dec("r1", "S1"),  # right: counted, 0
        dec("r5", "S1"),  # no freight stated: left out
        dec("r3", "S1"),  # right answer is no ship: left out
    ]
    ml = m.money_lost(rows, KEY)
    assert (ml["n"], ml["wrong"], ml["usd_lost"], ml["usd_per_email"]) == (3, 2, 40.0, 13.33)


def test_change_scores_by_weeks_since():
    rows = [dec("r2", "S1", week=2), dec("r2", "S3", week=3), dec("r2", "S1", week=4), dec("r3", NO_SHIP, week=1)]
    cs = m.change_scores(rows, KEY, {"no_scrubber": 2, "port_closure": 1})
    ns = cs["no_scrubber"]
    assert ns["all"]["n"] == 3 and ns["all"]["right"] == 2
    assert {k: v["top1"] for k, v in ns["by_weeks_since"].items()} == {"0": 100.0, "1": 0.0, "2": 100.0}
    assert cs["port_closure"]["by_weeks_since"]["0"]["n"] == 1
    assert "blacklist" not in cs  # no email of that change in the rows


def test_binom_cdf_by_hand():
    # P(X <= 8 | 10, 0.9) = 1 - 0.9^10 - 10 * 0.9^9 * 0.1 = 1 - 0.3487 - 0.3874 = 0.2639
    assert m.binom_cdf(8, 10, 0.9) == pytest.approx(0.2639, abs=1e-4)
    assert m.binom_cdf(10, 10, 0.5) == pytest.approx(1.0)


def test_alarm_flags_a_clear_drop_only():
    rows = []
    for i in range(10):  # week 1: 9 of 10 accepted
        rows += [dec(f"a{i}", "S1", week=1), fb(f"a{i}", i < 9)]
    for i in range(10):  # week 2: 8 of 10 against p0 = 0.9: p = 0.2639, no flag
        rows += [dec(f"b{i}", "S1", week=2), fb(f"b{i}", i < 8)]
    for i in range(10):  # week 3: 4 of 10 against 17/20 = 0.85 before: P(X <= 4 | 10, 0.85) = 0.0014
        rows += [dec(f"c{i}", "S1", week=3), fb(f"c{i}", i < 4)]
    al = m.alarm(rows)
    assert al["1"] == {"accepted": 9, "n": 10, "share": 90.0, "p": None, "flag": False}
    assert al["2"]["p"] == pytest.approx(0.2639, abs=1e-4) and not al["2"]["flag"]
    assert al["3"]["flag"] and al["3"]["p"] == pytest.approx(0.0014, abs=1e-4)


def test_costs_and_notebook_sizes():
    entry = {"id": "n1", "type": "fact", "text": "t", "source": "x", "created": "", "status": "active", "replaces": None, "uses": 0}
    rows = [
        dec("r1", "S1", seconds=2.0), fb("r1", False),
        {"kind": "notebook", "op": "add", "entry": entry, "at": ""},
        {"kind": "notebook", "op": "add", "entry": entry | {"id": "n2"}, "at": ""},
        {"kind": "end_week", "week": 1, "at": ""},
        {"kind": "notebook", "op": "retire", "entry": entry | {"status": "retired"}, "at": ""},
        dec("r2", "S1", seconds=4.0), fb("r2", True),
        dec("r3", NO_SHIP, automatic=True, seconds=0.0),
        {"kind": "train", "week": 1, "examples": 10, "seconds": 90.0, "adapter": "a"},
        {"kind": "end_week", "week": 2, "at": ""},
    ]  # fmt: skip
    c = m.costs(rows)
    assert c["corrections_used"] == 1 and c["feedback_n"] == 2
    assert c["training_minutes"] == 1.5 and c["training_examples"] == 10
    assert c["seconds_per_email"] == 3.0 and c["seconds_n"] == 2  # the automatic email is not counted
    assert m.notebook_sizes(rows) == {"1": 2, "2": 1, "final": 1}


def test_bootstrap_is_seeded_and_brackets_the_mean():
    hits = [True] * 30 + [False] * 10
    r1, r2 = m.bootstrap_range(hits, seed=1), m.bootstrap_range(hits, seed=1)
    assert r1 == r2 and r1[0] < 75.0 < r1[1]
    assert m.bootstrap_range([True] * 5) == [100.0, 100.0]


def test_paired_bootstrap_uses_only_common_emails():
    a = [dec("r1", "S1"), dec("r2", "S1"), dec("r5", "S2", week=3)]
    b = [dec("r1", "S2"), dec("r2", "S1")]  # r5 only in a
    p = m.paired_bootstrap(a, b, KEY, seed=1)
    # common: r1 (a right, b wrong), r2 (both right): mean difference 50 points
    assert p["n"] == 2 and p["diff"] == 50.0 and p["too_few"]
    assert m.paired_bootstrap(a, [], KEY)["n"] == 0


def test_decided_changes():
    lab = {"naive_best": "S1", "decline_reason": None, "rules_applied": ["customer_no_scrubber", "house_max_ballast"],
           "cargo": {"load_port": "AAAAA", "discharge_ports": ["EGALY"]}, "received_at": "2026-11-06T00:00:00Z"}  # fmt: skip
    reopen = ("2026-11-05T00:00:00Z", "EGALY")
    assert m.decided_changes(lab, "S2", {"LQ-1"}, reopen) == ["no_scrubber", "old_ballast", "port_reopen"]
    assert m.decided_changes(lab, "S1", {"LQ-1"}, reopen) == ["port_reopen"]  # calculator already right
    closed = lab | {"decline_reason": "port_closed", "received_at": "2026-10-03T00:00:00Z"}
    assert m.decided_changes(closed, NO_SHIP, set(), reopen) == ["port_closure"]
    assert m.decided_changes(lab | {"rules_applied": []}, "LQ-1", {"LQ-1"}, None) == ["new_ships"]


# ---------------------------------------------------------------- against the real data


def _fake_run_module():
    from argo.config import REPO

    spec = importlib.util.spec_from_file_location("fake_run", REPO / "scripts/fake_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_first_line_run_scores_pauls_b3_number(tmp_path):
    """A run that always takes the first line is B3: 78.1% on the stream (validation-report.json, gate G1)."""
    fake = _fake_run_module()
    fake.main(["--out", str(tmp_path), "--weeks", "8"])
    s = m.score_run(tmp_path / "fake-calc")
    assert s["splits"]["stream"]["all"]["n"] == 343
    assert s["splits"]["stream"]["all"]["top1"] == 78.1
    assert json.loads((tmp_path / "fake-calc/scores.json").read_text())["run_id"] == "fake-calc"
    learner = m.score_run(tmp_path / "fake-learner")
    assert learner["splits"]["retention"]["all"]["n"] == 98 * 3
    assert learner["costs"]["notebook_final"] > 0
    assert set(learner["alarm"]) == {str(w) for w in range(1, 9)}


def test_compare_runs_uses_change_rounds(monkeypatch):
    """compare_runs must select change-exam rounds through rows_of (it returned n=0 for change@own before)."""
    from argo.eval import metrics as m

    rows = [{"kind": "decision", "split": "change", "round": "own", "request_id": "X1", "choice": "A"},
            {"kind": "decision", "split": "change", "round": "end", "request_id": "X1", "choice": "A"},
            {"kind": "decision", "split": "stream", "request_id": "S1", "choice": "A"}]  # fmt: skip
    got = m.rows_of(m.decisions(rows), "change@own")
    assert [r["round"] for r in got] == ["own"]
