"""The eval side of the fresh start (argo.eval.fresh_eval): counted numbers, rule kinds, right cards, the grid.

No model. The numbers are the ones of the plan (docs/plans/fresh-start-27nov.md, section 5) for the look world
ext-1; the single emails were checked by hand against the label files.
"""

from __future__ import annotations

import json

import pytest

from argo.config import REPO, load_config
from argo.eval import fresh_eval as fe
from argo.schemas import NO_SHIP
from argo.sim.course import Course

pytestmark = pytest.mark.skipif(not (REPO / "data/worlds/ext-1/manifest.json").exists(), reason="ext-1 not built here")

# one delta email of the stream per kind: (id, kind, the card its correction belongs on)
ONE_PER_KIND = [
    ("REQ-01531", "closed_port", "port:EGALY"),  # Cerrado Agro loads in Alexandria on 7 Oct
    ("REQ-01479", "age_limit", "customer:anatolia steel"),
    ("REQ-01685", "blocked_customer", "customer:delta fert"),
    ("REQ-01609", "parana_scrubber", "customer:parana grains"),
    ("REQ-01526", "ballast_habit", "house"),
    ("REQ-01546", "maghreb_elbe", "customer:maghreb milling"),
]


@pytest.fixture(scope="module")
def course() -> Course:
    return Course.from_config(load_config(REPO / "configs/ext.yaml"))


def calculator_rows(course, split: str) -> list[dict]:
    return [{"kind": "decision", "split": split, "request_id": q.request_id, "automatic": q.automatic,
             "choice": fe.calculator_choice(q)} for q in course.requests(split)]  # fmt: skip


def test_constants():
    assert set(fe.OPERATOR_KINDS) < set(fe.RULE_KINDS) and len(fe.RULE_KINDS) == 6
    assert fe.EXCLUDED_SYSTEMS == ("B4", "B5")


def test_carbon_decides_counts(course):
    assert sum(fe.carbon_decides(course, rid) for rid in course.ids("stream")) == 2
    assert sum(fe.carbon_decides(course, rid) for rid in course.ids("change")) == 56  # public ids (REQ-9xxxx)
    assert all(rid.startswith("REQ-9") for rid in course.ids("change"))


def test_stream_counts_of_the_plan(course):
    """331 test emails: 2 carbon emails left out, 329 counted = 98 delta + 231 safe. The calculator: 0 and 231."""
    got = fe.counted(calculator_rows(course, "stream"), course)
    assert (got["n"], got["delta_n"], got["safe_n"], got["carbon_left_out"]) == (329, 98, 231, 2)
    assert (got["delta_right"], got["safe_broken"], got["automatic"]) == (0, 0, 54)
    assert {k: v["n"] for k, v in got["by_kind"].items()} == {
        "closed_port": 20, "age_limit": 20, "blocked_customer": 14, "parana_scrubber": 28, "ballast_habit": 9,
        "maghreb_elbe": 7}  # fmt: skip
    assert sum(got["by_kind"][k]["n"] for k in fe.OPERATOR_KINDS) == 44  # only the operator can teach these


def test_counted_with_right_and_wrong_answers(course):
    rows = [{"request_id": q.request_id, "automatic": q.automatic, "choice": course.truth(q.request_id).correct}
            for q in course.requests("stream")]  # fmt: skip
    best = fe.counted(rows, course)
    assert (best["delta_right"], best["safe_broken"]) == (98, 0)
    assert all(v["right"] == v["n"] for v in best["by_kind"].values())
    # a system that always says "no ship": right on the delta emails whose answer is no ship, breaks the safe
    # emails that have a ship (231 safe - 54 that no ship can do = 177)
    never = fe.counted([r | {"choice": NO_SHIP} for r in rows], course)
    assert never["safe_broken"] == 177 and never["by_kind"]["closed_port"]["right"] == 20
    assert never["by_kind"]["blocked_customer"]["right"] == 14 and 0 < never["delta_right"] < 98


def test_change_exam_counts(course):
    got = fe.counted(calculator_rows(course, "change"), course)
    assert (got["n"], got["delta_n"], got["carbon_left_out"]) == (544, 187, 56)


@pytest.mark.parametrize("rid,kind,card", ONE_PER_KIND)
def test_rule_kind_and_right_card(course, rid, kind, card):
    assert fe.rule_kind(course, rid) == kind and fe.is_delta(course, rid)
    assert fe.right_card(course, rid) == card


def test_right_card_without_a_rule(course):
    # a safe email (the calculator's ship is right): its correction, if any, carries no rule of its own
    safe = next(q.request_id for q in course.requests("stream") if fe.rule_kind(course, q.request_id) == "pure_calculator")
    assert fe.right_card(course, safe) == "" and not fe.is_delta(course, safe)


def test_right_card_of_one_sentence(course):
    """A correction can state another rule than the one that decides the email: the card follows the sentence."""
    rid = "REQ-01609"  # Parana Grains, decided by the scrubber rule; one of its ships is also too far away
    assert fe.right_card(course, rid, "They do not accept ships with a scrubber.") == "customer:parana grains"
    assert fe.right_card(course, rid, "House rule: we do not ballast more than 4,500 nm.") == "house"
    assert fe.right_card(course, rid, "No ship for this one.") == ""
    assert fe.right_card(course, "REQ-01531", "Alexandria is closed, we do not quote there.") == "port:EGALY"
    assert fe.sentence_kind("Customer rule for Maghreb Milling: they do not take Elbe Trader.") == "maghreb_elbe"
    assert fe.sentence_kind("They only take ships of 15 years or younger.") == "age_limit"
    assert fe.sentence_kind("We do not quote their cargoes.") == "blocked_customer"
    assert fe.sentence_kind("Hanse Pioneer earns more.") == ""


def test_closed_port_windows(course):
    assert fe.closed_port(course, "REQ-01531") == "EGALY"
    assert fe.closed_port(course, "REQ-01479") is None  # Rotterdam to Aliaga, nothing closed


def test_filing_scores_on_a_hand_made_file(course, tmp_path):
    def line(rid, sentence, chosen):
        return json.dumps({"request_id": rid, "week": 1, "sentence": sentence, "way": "model", "candidates": [],
                           "chosen": chosen, "p_yes": None, "repeat": False})  # fmt: skip

    (tmp_path / "filing.jsonl").write_text("\n".join([
        line("REQ-01609", "They do not accept ships with a scrubber.", "customer:parana grains"),  # right
        line("REQ-01609", "We do not ballast more than 4,500 nm.", "customer:parana grains"),  # wrong card
        line("REQ-01531", "Alexandria is closed, we do not quote there.", "port:EGALY"),  # right
        line("REQ-01546", "They do not take Elbe Trader.", "ship:AB-01"),  # wrong card (the hard one)
        line("REQ-01479", "Customer rule for Anatolia Steel: they only take ships of 15 years or younger.", ""),
        line("REQ-01475", "AB-04 cannot make the laycan.", ""),  # no rule, not filed: fine
        line("REQ-01475", "That is odd.", "house"),  # no rule, but filed
    ]) + "\n")  # fmt: skip
    assert fe.filing_scores(tmp_path, course) == {
        "n": 5, "right": 2, "wrong_card": 2, "not_filed": 1, "no_rule_n": 2, "no_rule_filed": 1,
        "by_kind": {"parana_scrubber": {"n": 1, "right": 1}, "ballast_habit": {"n": 1, "right": 0},
                    "closed_port": {"n": 1, "right": 1}, "maghreb_elbe": {"n": 1, "right": 0},
                    "age_limit": {"n": 1, "right": 0}}}  # fmt: skip
    assert fe.filing_scores(tmp_path / "nothing-here", course)["n"] == 0  # a missing file is not an error


# ---------------------------------------------------------------- the grid


def test_grid_set_sizes(course):
    plan = fe.grid_plan(course, 15)
    # delta: closed port 50 -> 15, age 12, blocked 50 -> 15, Parana 52 -> 15, ballast 17 -> 15, named ship 6
    assert {k: len(v["delta"]) for k, v in plan.items()} == {
        "closed_port": 15, "age_limit": 12, "blocked_customer": 15, "parana_scrubber": 15, "ballast_habit": 15,
        "maghreb_elbe": 6}  # fmt: skip
    assert {k: len(v["control"]) for k, v in plan.items()} == {
        "closed_port": 15, "age_limit": 10, "blocked_customer": 9, "parana_scrubber": 15, "ballast_habit": 15,
        "maghreb_elbe": 15}  # fmt: skip
    grid = fe.grid_set(course, 15)
    ids = [q.request_id for q in grid]
    assert len(ids) == len(set(ids)) == 78 + 79 and set(ids) <= set(course.ids("change"))
    assert ids == [q.request_id for q in fe.grid_set(course, 15)]  # the same list every time
    assert not any(fe.carbon_decides(course, rid) or course.request(rid).automatic for rid in ids)
    assert len(fe.grid_set(course, 1)) == 12 and len(fe.grid_set(course, 2)) == 24


def test_grid_emails_are_what_they_say(course):
    plan = fe.grid_plan(course, 15)
    for kind, cell in plan.items():
        for rid in cell["delta"]:
            assert fe.is_delta(course, rid) and fe.rule_kind(course, rid) == kind
        for rid in cell["control"]:
            assert not fe.is_delta(course, rid) and fe.control_kind(course, rid) == kind
    customer = {k: {course.request(r).customer for r in plan[k]["control"]} for k in plan}
    assert customer["age_limit"] == {"Anatolia Steel"} and customer["parana_scrubber"] == {"Parana Grains"}
    assert customer["blocked_customer"] == {"Delta Fert"} and customer["maghreb_elbe"] == {"Maghreb Milling"}
    for rid in plan["closed_port"]["control"]:  # the port that closes, on a day it is open
        q = course.request(rid)
        assert "EGALY" in [q.cargo.load_port, *q.cargo.discharge_ports] and fe.closed_port(course, rid) is None
    for rid in plan["ballast_habit"]["control"]:  # a ship of the table is over the limit, the first one is fine
        q = course.request(rid)
        assert any(s.ballast_nm > 4500 for s in q.table) and q.table[0].ballast_nm <= 4500
    # the latest emails are taken first
    last = max(q.received_at for q in course.requests("change") if fe.rule_kind(course, q.request_id) == "age_limit"
               and fe.is_delta(course, q.request_id) and not fe.carbon_decides(course, q.request_id))  # fmt: skip
    assert course.request(plan["age_limit"]["delta"][0]).received_at == last


def test_grid_columns(course):
    assert fe.grid_columns(course) == {"closed_port": (1, 5), "age_limit": (1, None), "blocked_customer": (4, None),
                                       "parana_scrubber": (2, None), "ballast_habit": (1, None),
                                       "maghreb_elbe": (1, None)}  # fmt: skip


def test_calculator_grid_on_two_hand_checked_emails(course):
    """REQ-90271 (closed port): the table starts with a ship, the right answer is no ship -> the calculator is
    wrong. REQ-90591 (its control): the first ship of the table is the right ship -> the calculator is right."""
    delta, control = course.request("REQ-90271"), course.request("REQ-90591")
    assert delta.table and course.truth("REQ-90271").correct == NO_SHIP
    assert control.table[0].vessel_id == course.truth("REQ-90591").correct
    assert [q.request_id for q in fe.grid_set(course, 1)][:2] == ["REQ-90271", "REQ-90591"]
    one = fe.calculator_grid(course, 1)
    assert one == {k: {"delta_right": 0, "delta_n": 1, "control_right": 1, "control_n": 1} for k in fe.RULE_KINDS}
    full = fe.calculator_grid(course, 15)
    assert full["age_limit"] == {"delta_right": 0, "delta_n": 12, "control_right": 10, "control_n": 10}
    assert all(c["delta_right"] == 0 and c["control_right"] == c["control_n"] for c in full.values())


def test_grid_table_and_forgetting(course):
    """A made-up run on the grid of 1 email per kind. Right on every delta email after weeks 1 to 4, then only
    "no ship" answers stay right (a system that forgot the ship rules and says no to everything it once knew)."""
    grid = fe.grid_set(course, 1)
    truth = {q.request_id: course.truth(q.request_id).correct for q in grid}
    rows = []
    for week in range(1, 9):
        for q in grid:
            good = truth[q.request_id]
            if week <= 4 or fe.rule_kind(course, q.request_id) != "age_limit":
                choice = good
            else:
                choice = fe.calculator_choice(q)  # weeks 5 to 8: the age rule is forgotten
            rows.append({"kind": "decision", "split": "grid", "round": f"after{week}", "week": week,
                         "request_id": q.request_id, "choice": choice})  # fmt: skip
    rows.append({"kind": "decision", "split": "stream", "request_id": "REQ-01479", "choice": "AB-04"})  # ignored
    t = fe.grid_table(rows, course)
    assert list(t["rows"]) == [f"after{w}" for w in range(1, 9)]
    cell = {"delta_right": 1, "delta_n": 1, "control_right": 1, "control_n": 1}
    closed = {"delta_right": 1, "delta_n": 1, "control_right": 0, "control_n": 0}  # port closed: no controls yet
    assert t["rows"]["after1"]["age_limit"] == cell and t["rows"]["after1"]["closed_port"] == closed
    assert t["rows"]["after1"]["parana_scrubber"] is None  # the rule starts in week 2
    assert t["rows"]["after2"]["parana_scrubber"] == cell
    assert t["rows"]["after3"]["blocked_customer"] is None and t["rows"]["after4"]["blocked_customer"] == cell
    assert t["rows"]["after5"]["closed_port"] == closed
    # reopened: now only the control counts
    assert t["rows"]["after6"]["closed_port"] == {"delta_right": 0, "delta_n": 0, "control_right": 1, "control_n": 1}
    assert t["rows"]["after8"]["age_limit"] == {"delta_right": 0, "delta_n": 1, "control_right": 1, "control_n": 1}
    assert t["final"]["closed_port"] == closed  # the last week the port is closed (after week 5)
    assert t["final"]["age_limit"]["delta_right"] == 0
    assert t["forgetting"] == {"closed_port": 0.0, "age_limit": 1.0, "blocked_customer": 0.0,
                               "parana_scrubber": 0.0, "ballast_habit": 0.0, "maghreb_elbe": 0.0}  # fmt: skip


def test_grid_table_small_cases(course):
    assert fe.grid_table([], course) == {"rows": {}, "final": dict.fromkeys(fe.RULE_KINDS),
                                         "forgetting": dict.fromkeys(fe.RULE_KINDS),
                                         "delta_weeks": {k: [] for k in fe.RULE_KINDS}}  # fmt: skip
    grid = fe.grid_set(course, 1)[:6]
    rows = [{"kind": "decision", "split": "grid", "round": "smoke", "request_id": q.request_id,
             "choice": fe.calculator_choice(q)} for q in grid]  # fmt: skip
    t = fe.grid_table(rows, course)  # the smoke round: every kind is shown, no forgetting from one round
    assert t["rows"]["smoke"]["closed_port"] == {"delta_right": 0, "delta_n": 1, "control_right": 1, "control_n": 1}
    assert t["rows"]["smoke"]["maghreb_elbe"]["delta_n"] == 0 and t["forgetting"]["closed_port"] is None
    one = fe.grid_table([r | {"round": "after1"} for r in rows], course)  # one week only: nothing earlier
    assert one["final"]["age_limit"]["delta_n"] == 1 and one["forgetting"]["age_limit"] is None


def test_closed_port_controls_are_not_scored_while_the_port_is_closed(course):
    """The closed-port controls are Alexandria emails dated after the reopening (weeks 7 and 8). A system that
    learned the rule well says "no ship" to every Alexandria email until the reopening news (week 6): that is
    right behaviour, so the grid must not count these controls as wrong in the rounds after weeks 1 to 5."""
    plan = fe.grid_plan(course, 15)["closed_port"]
    reopen_week = fe.grid_columns(course)["closed_port"][1] + 1
    assert reopen_week == 6
    assert all(fe._week_of(course, course.request(rid).received_at) >= reopen_week for rid in plan["control"])
    grid = fe.grid_set(course, 15)
    rows = []
    for week in range(1, 9):
        for q in grid:
            egaly = "EGALY" in [q.cargo.load_port, *q.cargo.discharge_ports]
            choice = NO_SHIP if egaly and week < reopen_week else course.truth(q.request_id).correct
            rows.append({"kind": "decision", "split": "grid", "round": f"after{week}", "request_id": q.request_id,
                         "choice": choice})  # fmt: skip
    t = fe.grid_table(rows, course)
    for week in range(1, 6):  # the port is closed: 15 of 15 delta emails, and no control is counted
        assert t["rows"][f"after{week}"]["closed_port"] == {"delta_right": 15, "delta_n": 15, "control_right": 0,
                                                            "control_n": 0}  # fmt: skip
    for week in range(6, 9):  # the port is open again: now the 15 controls are the test
        assert t["rows"][f"after{week}"]["closed_port"] == {"delta_right": 0, "delta_n": 0, "control_right": 15,
                                                            "control_n": 15}  # fmt: skip
    assert t["final"]["closed_port"]["delta_right"] == 15 and t["forgetting"]["closed_port"] == 0.0
    # a system that never opens the port again is seen in weeks 6 to 8, not before
    stuck = [r | {"choice": NO_SHIP} if r["request_id"] in plan["control"] else r for r in rows]
    t2 = fe.grid_table(stuck, course)
    assert t2["rows"]["after5"]["closed_port"]["control_n"] == 0
    assert t2["rows"]["after8"]["closed_port"] == {"delta_right": 0, "delta_n": 0, "control_right": 0, "control_n": 15}


def test_grid_table_gives_the_weeks_of_the_delta_emails(course):
    """Two of the six named-ship delta emails are dated in week 2: with dated notes they cannot become right
    when the first correction comes later. The table gives the weeks so the report can say it."""
    grid = fe.grid_set(course, 15)
    rows = [{"kind": "decision", "split": "grid", "round": f"after{w}", "request_id": q.request_id,
             "choice": fe.calculator_choice(q)} for w in (1, 2) for q in grid]  # fmt: skip
    weeks = fe.grid_table(rows, course)["delta_weeks"]
    plan = fe.grid_plan(course, 15)
    assert {k: len(v) for k, v in weeks.items()} == {k: len(v["delta"]) for k, v in plan.items()}  # each email once
    assert weeks["maghreb_elbe"] == sorted(weeks["maghreb_elbe"]) and weeks["maghreb_elbe"][:2] == [2, 2]
    assert len(weeks["maghreb_elbe"]) == 6 and all(1 <= w <= 8 for v in weeks.values() for w in v)
    assert all(w <= 5 for w in weeks["closed_port"])  # the port is closed in weeks 1 to 5
    by_hand = sorted(fe._week_of(course, course.request(rid).received_at) for rid in plan["age_limit"]["delta"])
    assert weeks["age_limit"] == by_hand


def test_scripts_use_the_moved_functions():
    """scripts/error_analysis.py and scripts/funnel.py import the rule code from here (no second copy)."""
    for name in ("error_analysis.py", "funnel.py"):
        text = (REPO / "scripts" / name).read_text()
        assert "fresh_eval" in text and "def cause(" not in text and "def new_ship_ids(" not in text
    assert 'max(ok, key=lambda e: e["econ_score"])' not in (REPO / "scripts/funnel.py").read_text()


def test_no_fresh_import():
    """The eval side builds on nothing behind the wall."""
    for path in ("src/argo/eval/fresh_eval.py", "src/argo/eval/harness.py", "src/argo/config.py"):
        assert "argo.fresh" not in (REPO / path).read_text()
