"""The eval side of the fresh start (argo.eval.fresh_eval): counted numbers, rule kinds, right cards, the grid.

No model. The numbers are the ones of the plan (docs/plans/fresh-start-27nov.md, section 5) for the look world
ext-1, without the 7 named-ship emails (decision of 28 Nov, PLAN_ABLATION.md change 8: the named-ship rule is out,
like EU carbon; tests/test_rules_out.py); the single emails were checked by hand against the label files.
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
    ("REQ-01546", "maghreb_elbe", ""),  # the named-ship rule is out: its emails get no correction, so no card
]


@pytest.fixture(scope="module")
def course() -> Course:
    return Course.from_config(load_config(REPO / "configs/ext.yaml"))


def calculator_rows(course, split: str) -> list[dict]:
    return [{"kind": "decision", "split": split, "request_id": q.request_id, "automatic": q.automatic,
             "choice": fe.calculator_choice(q)} for q in course.requests(split)]  # fmt: skip


def test_constants():
    assert set(fe.OPERATOR_KINDS) < set(fe.RULE_KINDS) and len(fe.RULE_KINDS) == 5
    assert fe.OUT_KINDS == ("maghreb_elbe",) and not set(fe.OUT_KINDS) & set(fe.RULE_KINDS)
    assert fe.EXCLUDED_SYSTEMS == ("B4", "B5")


def test_carbon_decides_counts(course):
    assert sum(fe.carbon_decides(course, rid) for rid in course.ids("stream")) == 2
    assert sum(fe.carbon_decides(course, rid) for rid in course.ids("change")) == 56  # public ids (REQ-9xxxx)
    assert all(rid.startswith("REQ-9") for rid in course.ids("change"))


def test_stream_counts_of_the_plan(course):
    """331 test emails: 2 carbon and 7 named-ship emails left out, 322 counted = 91 delta + 231 safe.
    The calculator: 0 and 231."""
    got = fe.counted(calculator_rows(course, "stream"), course)
    assert (got["n"], got["delta_n"], got["safe_n"], got["carbon_left_out"]) == (322, 91, 231, 2)
    assert got["named_ship_left_out"] == 7
    assert (got["delta_right"], got["safe_broken"], got["automatic"]) == (0, 0, 54)
    assert {k: v["n"] for k, v in got["by_kind"].items()} == {
        "closed_port": 20, "age_limit": 20, "blocked_customer": 14, "parana_scrubber": 28, "ballast_habit": 9}  # fmt: skip
    assert sum(got["by_kind"][k]["n"] for k in fe.OPERATOR_KINDS) == 37  # only the operator can teach these


def test_counted_with_right_and_wrong_answers(course):
    rows = [{"request_id": q.request_id, "automatic": q.automatic, "choice": course.truth(q.request_id).correct}
            for q in course.requests("stream")]  # fmt: skip
    best = fe.counted(rows, course)
    assert (best["delta_right"], best["safe_broken"]) == (91, 0)
    assert all(v["right"] == v["n"] for v in best["by_kind"].values())
    # a system that always says "no ship": right on the delta emails whose answer is no ship, breaks the safe
    # emails that have a ship (231 safe - 54 that no ship can do = 177)
    never = fe.counted([r | {"choice": NO_SHIP} for r in rows], course)
    assert never["safe_broken"] == 177 and never["by_kind"]["closed_port"]["right"] == 20
    assert never["by_kind"]["blocked_customer"]["right"] == 14 and 0 < never["delta_right"] < 91


def test_change_exam_counts(course):
    """600 change exams: 56 carbon and 6 named-ship emails left out, 538 counted = 181 delta + 357 safe."""
    got = fe.counted(calculator_rows(course, "change"), course)
    assert (got["n"], got["delta_n"], got["safe_n"], got["carbon_left_out"]) == (538, 181, 357, 56)
    assert got["named_ship_left_out"] == 6


@pytest.mark.parametrize("rid,kind,card", ONE_PER_KIND)
def test_rule_kind_and_right_card(course, rid, kind, card):
    assert fe.rule_kind(course, rid) == kind and fe.is_delta(course, rid)
    assert fe.right_card(course, rid) == card
    assert fe.rule_is_out(course, rid) is (kind in fe.OUT_KINDS)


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


def test_the_reopened_port_sentence_and_its_card(course, tmp_path):
    """PLAN_CENTRAL.md change 4: a wrong "no ship" to a port that is open again is answered with the reopening.
    That sentence is a port rule: it belongs on the card of the port that reopened, so filing it there is right."""
    assert fe.reopened_port(course, "REQ-01811") == "EGALY"  # from Alexandria on 5 Nov, the day it reopened
    assert fe.reopened_port(course, "REQ-01483") == "TRISK"  # from Iskenderun on 1 Oct, closed in June and July
    assert fe.reopened_port(course, "REQ-01531") is None  # from Alexandria on 7 Oct: closed, not reopened yet
    assert fe.reopened_port(course, "REQ-01487") is None  # to Alexandria on 1 Oct, before it closed
    assert fe.closed_port(course, "REQ-01811") is None
    for sentence in ("Port rule for Alexandria: the port has reopened.", "Alexandria has reopened."):
        assert fe.sentence_kind(sentence) == "reopened_port"
        assert fe.right_card(course, "REQ-01811", sentence) == "port:EGALY"
    assert not fe.says_out_rule("Alexandria has reopened. We can do this one with Norrland Star.", "should_offer")
    (tmp_path / "filing.jsonl").write_text(json.dumps({
        "request_id": "REQ-01811", "week": 6, "sentence": "Port rule for Alexandria: the port has reopened.",
        "way": "key", "candidates": [], "chosen": "port:EGALY", "p_yes": None, "repeat": False}) + "\n")  # fmt: skip
    got = fe.filing_scores(tmp_path, course)
    assert (got["n"], got["right"], got["no_rule_n"], got["no_rule_filed"]) == (1, 1, 0, 0)
    assert got["by_kind"] == {"reopened_port": {"n": 1, "right": 1}}


def test_filing_scores_on_a_hand_made_file(course, tmp_path):
    def line(rid, sentence, chosen):
        return json.dumps({"request_id": rid, "week": 1, "sentence": sentence, "way": "model", "candidates": [],
                           "chosen": chosen, "p_yes": None, "repeat": False})  # fmt: skip

    (tmp_path / "filing.jsonl").write_text("\n".join([
        line("REQ-01609", "They do not accept ships with a scrubber.", "customer:parana grains"),  # right
        line("REQ-01609", "We do not ballast more than 4,500 nm.", "customer:parana grains"),  # wrong card
        line("REQ-01531", "Alexandria is closed, we do not quote there.", "port:EGALY"),  # right
        line("REQ-01546", "They do not take Elbe Trader.", "ship:AB-01"),  # the named-ship rule is out: not scored
        line("REQ-01479", "Customer rule for Anatolia Steel: they only take ships of 15 years or younger.", ""),
        line("REQ-01475", "AB-04 cannot make the laycan.", ""),  # no rule, not filed: fine
        line("REQ-01475", "That is odd.", "house"),  # no rule, but filed
    ]) + "\n")  # fmt: skip
    assert fe.filing_scores(tmp_path, course) == {
        "n": 4, "right": 2, "wrong_card": 1, "not_filed": 1, "no_rule_n": 2, "no_rule_filed": 1, "left_out": 1,
        "by_kind": {"parana_scrubber": {"n": 1, "right": 1}, "ballast_habit": {"n": 1, "right": 0},
                    "closed_port": {"n": 1, "right": 1}, "age_limit": {"n": 1, "right": 0}}}  # fmt: skip
    assert fe.filing_scores(tmp_path / "nothing-here", course)["n"] == 0  # a missing file is not an error


# ---------------------------------------------------------------- the grid


def test_grid_set_sizes(course):
    plan = fe.grid_plan(course, 15)
    # delta: closed port 50 -> 15, age 12, blocked 50 -> 15, Parana 52 -> 15, ballast 17 -> 15. The named-ship
    # rule is out (28 Nov): no cell, and none of its 6 delta emails (they were the 6th kind before)
    assert {k: len(v["delta"]) for k, v in plan.items()} == {
        "closed_port": 15, "age_limit": 12, "blocked_customer": 15, "parana_scrubber": 15, "ballast_habit": 15}  # fmt: skip
    assert {k: len(v["control"]) for k, v in plan.items()} == {
        "closed_port": 15, "age_limit": 10, "blocked_customer": 9, "parana_scrubber": 15, "ballast_habit": 15}  # fmt: skip
    grid = fe.grid_set(course, 15)
    ids = [q.request_id for q in grid]
    assert len(ids) == len(set(ids)) == 72 + 64 and set(ids) <= set(course.ids("change"))
    assert ids == [q.request_id for q in fe.grid_set(course, 15)]  # the same list every time
    assert not any(fe.rule_is_out(course, rid) or course.request(rid).automatic for rid in ids)
    assert len(fe.grid_set(course, 1)) == 10 and len(fe.grid_set(course, 2)) == 20
    # a Maghreb Milling email is no longer a control of its own kind: the latest EGALY one is a closed-port control
    # now, and the earliest of the 15 before (REQ-90491) has dropped out
    assert "REQ-90572" in plan["closed_port"]["control"] and "REQ-90491" not in plan["closed_port"]["control"]


def test_grid_emails_are_what_they_say(course):
    plan = fe.grid_plan(course, 15)
    for kind, cell in plan.items():
        for rid in cell["delta"]:
            assert fe.is_delta(course, rid) and fe.rule_kind(course, rid) == kind
        for rid in cell["control"]:
            assert not fe.is_delta(course, rid) and fe.control_kind(course, rid) == kind
    customer = {k: {course.request(r).customer for r in plan[k]["control"]} for k in plan}
    assert customer["age_limit"] == {"Anatolia Steel"} and customer["parana_scrubber"] == {"Parana Grains"}
    assert customer["blocked_customer"] == {"Delta Fert"} and "maghreb_elbe" not in plan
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
                                       "parana_scrubber": (2, None), "ballast_habit": (1, None)}  # fmt: skip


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
                               "parana_scrubber": 0.0, "ballast_habit": 0.0}  # fmt: skip


def test_grid_table_small_cases(course):
    assert fe.grid_table([], course) == {"rows": {}, "final": dict.fromkeys(fe.RULE_KINDS),
                                         "forgetting": dict.fromkeys(fe.RULE_KINDS),
                                         "delta_weeks": {k: [] for k in fe.RULE_KINDS}}  # fmt: skip
    grid = fe.grid_set(course, 1)[:6]
    rows = [{"kind": "decision", "split": "grid", "round": "smoke", "request_id": q.request_id,
             "choice": fe.calculator_choice(q)} for q in grid]  # fmt: skip
    t = fe.grid_table(rows, course)  # the smoke round: every kind is shown, no forgetting from one round
    assert t["rows"]["smoke"]["closed_port"] == {"delta_right": 0, "delta_n": 1, "control_right": 1, "control_n": 1}
    assert t["rows"]["smoke"]["ballast_habit"]["delta_n"] == 0 and t["forgetting"]["closed_port"] is None
    assert set(t["rows"]["smoke"]) == set(fe.RULE_KINDS)  # no column of the named-ship rule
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
    """A card note shows only on emails dated on or after the note's day, so a grid delta email dated before its
    rule could be known can never become right. The table gives the weeks so the report can say it. (Before
    28 Nov two named-ship emails of week 2 were such a case; that rule is out now. In the look world every Parana
    grid email is dated in weeks 7 and 8, after the first Parana correction in week 3.)"""
    grid = fe.grid_set(course, 15)
    rows = [{"kind": "decision", "split": "grid", "round": f"after{w}", "request_id": q.request_id,
             "choice": fe.calculator_choice(q)} for w in (1, 2) for q in grid]  # fmt: skip
    weeks = fe.grid_table(rows, course)["delta_weeks"]
    plan = fe.grid_plan(course, 15)
    assert {k: len(v) for k, v in weeks.items()} == {k: len(v["delta"]) for k, v in plan.items()}  # each email once
    assert "maghreb_elbe" not in weeks and all(v == sorted(v) for v in weeks.values())
    assert all(1 <= w <= 8 for v in weeks.values() for w in v)
    assert all(w <= 5 for w in weeks["closed_port"])  # the port is closed in weeks 1 to 5
    assert weeks["parana_scrubber"] == [7] * 6 + [8] * 9
    by_hand = sorted(fe._week_of(course, course.request(rid).received_at) for rid in plan["age_limit"]["delta"])
    assert weeks["age_limit"] == by_hand


# ---------------------------------------------------------------- the column "Alexandria after it reopens"


def test_the_reopened_emails_by_hand(course):
    """PLAN_CENTRAL.md section 4: emails to Alexandria where a ship is the right answer, after it reopens on 5 Nov.
    Counted by hand from the label files: the change exams have 71 emails with EGALY as a port and a ship as the
    answer, all dated on or after 5 Nov; 4 are left out (EU carbon REQ-90321, -90401, -90509, the named ship
    REQ-90486), so 67 are counted, every one a safe email. 48 of them are change exams of the change
    alexandria_reopens (its 50 minus REQ-90486 and REQ-90509), 19 come from other changes. The stream has 10 such
    emails; the named-ship one REQ-01927 is left out: 9 (weeks 6, 7, 8: 4, 3, 2)."""
    change = [rid for rid in course.ids("change") if fe.is_reopened(course, rid)]
    assert len(change) == 67
    assert sum(course.change_info(rid)["change"] == "alexandria_reopens" for rid in change) == 48
    assert not {"REQ-90321", "REQ-90401", "REQ-90486", "REQ-90509"} & set(change)
    stream = [rid for rid in course.ids("stream") if fe.is_reopened(course, rid)]
    assert stream == ["REQ-01811", "REQ-01818", "REQ-01823", "REQ-01859", "REQ-01865", "REQ-01874", "REQ-01898",
                      "REQ-01967", "REQ-01979"]  # fmt: skip
    assert [course.request(rid).week for rid in stream] == [6, 6, 6, 6, 7, 7, 7, 8, 8]
    assert not fe.is_reopened(course, "REQ-01927")  # Alexandria after 5 Nov, but the named-ship rule decides it
    assert not fe.is_reopened(course, "REQ-01531")  # Alexandria on 7 Oct: closed, no ship is right
    assert not fe.is_reopened(course, "REQ-01483")  # Iskenderun on 1 Oct: it reopened in July, before the weeks
    for rid in change + stream:
        q = course.request(rid)
        assert "EGALY" in [q.cargo.load_port, *q.cargo.discharge_ports] and not fe.is_delta(course, rid)
        assert course.truth(rid).correct == q.table[0].vessel_id  # the calculator's ship is right
    # Paul's own labels agree: the 67 are exactly the counted safe change exams with a ship as the answer that the
    # reopening decides ("deciding_changes"), also the 19 of other changes
    decided = [rid for rid in course.ids("change") if "alexandria_reopens" in course.change_info(rid)["deciding_changes"]
               and not fe.rule_is_out(course, rid) and course.truth(rid).correct != NO_SHIP and not fe.is_delta(course, rid)]  # fmt: skip
    assert sorted(decided) == sorted(change)


def test_the_reopened_column_and_its_cap(course):
    """The column takes the latest `per_kind` of the 67 (the cap of every grid cell). In the look world these are
    the same emails as the closed-port controls, so the grid asks no new email: 136 at 15, 80 at 8, 10 at 1."""
    for per_kind, size in ((15, 136), (8, 80), (1, 10)):
        plan = fe.grid_plan(course, per_kind, reopened=True)
        assert plan["reopened"] == {"delta": [], "control": plan["closed_port"]["control"]}
        assert len(plan["reopened"]["control"]) == per_kind
        assert {k: v for k, v in plan.items() if k != "reopened"} == fe.grid_plan(course, per_kind)  # the rest as before
        grid = [q.request_id for q in fe.grid_set(course, per_kind, reopened=True)]
        assert grid == [q.request_id for q in fe.grid_set(course, per_kind)] and len(grid) == size
    latest = sorted((course.request(rid).received_at, rid) for rid in course.ids("change") if fe.is_reopened(course, rid))
    assert fe.grid_plan(course, 15, reopened=True)["reopened"]["control"] == [rid for _, rid in latest[::-1][:15]]
    assert len(fe.grid_plan(course, 100, reopened=True)["reopened"]["control"]) == 67  # no cap left: all 67
    assert fe.grid_columns(course, reopened=True) == {**fe.grid_columns(course), "reopened": (6, None)}
    assert "reopened" not in fe.grid_plan(course) and "reopened" not in fe.grid_columns(course)
    # the calculator never holds a port closed: right on all of them
    calc = fe.calculator_grid(course, 15, reopened=True)
    assert calc["reopened"] == {"delta_right": 0, "delta_n": 0, "control_right": 15, "control_n": 15}
    assert {k: v for k, v in calc.items() if k != "reopened"} == fe.calculator_grid(course, 15)
    assert fe.reopened_ids(course, None) is None and fe.reopened_ids(course, {"per_kind": 15}) is None
    eight = fe.grid_plan(course, 8, reopened=True)["reopened"]["control"]
    assert fe.reopened_ids(course, {"per_kind": 8, "reopened": True}) == set(eight) and len(eight) == 8


def test_grid_table_with_the_reopened_column(course):
    """A made-up run on the grid of 15 per kind that holds Alexandria closed until week 6 and then lets go: "no
    ship" on every Alexandria email after weeks 1 to 6, the right answer after weeks 7 and 8. The column starts in
    week 6 (the port reopens on 5 Nov): 0 of 15 after week 6, 15 of 15 after weeks 7 and 8."""
    settings = {"per_kind": 15, "reopened": True}
    grid = fe.grid_set(course, 15, reopened=True)
    rows = []
    for week in range(1, 9):
        for q in grid:
            egaly = "EGALY" in [q.cargo.load_port, *q.cargo.discharge_ports]
            choice = NO_SHIP if egaly and week <= 6 else course.truth(q.request_id).correct
            rows.append({"kind": "decision", "split": "grid", "round": f"after{week}", "request_id": q.request_id,
                         "choice": choice})  # fmt: skip
    t = fe.grid_table(rows, course, settings)
    for week in range(1, 6):
        assert t["rows"][f"after{week}"]["reopened"] is None  # the port is still closed: the column has not started
    assert t["rows"]["after6"]["reopened"] == {"delta_right": 0, "delta_n": 0, "control_right": 0, "control_n": 15}
    for week in (7, 8):
        assert t["rows"][f"after{week}"]["reopened"] == {"delta_right": 0, "delta_n": 0, "control_right": 15,
                                                         "control_n": 15}  # fmt: skip
    assert t["final"]["reopened"]["control_right"] == 15 and t["forgetting"]["reopened"] is None
    # the other columns are as without the setting; without it there is no column at all
    plain = fe.grid_table(rows, course)
    assert "reopened" not in plain["rows"]["after8"] and "reopened" not in plain["final"]
    assert {k: v for k, v in t["rows"]["after8"].items() if k != "reopened"} == plain["rows"]["after8"]
    assert {k: v for k, v in t["forgetting"].items() if k != "reopened"} == plain["forgetting"]
    assert fe.grid_table(rows, course, {"per_kind": 15, "reopened": False}) == plain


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
