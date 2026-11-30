"""Stream-watch (docs/plans/stream-watch.md): the cases of the test weeks, one week's training cases, the
email-level answer and the scores. Small hand-made decisions; every expected number is counted by hand."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from types import SimpleNamespace as NS

from argo.eval import streamwatch as S
from argo.eval import watch as W
from argo.schemas import NO_SHIP


def quote(vid, name, year=2016, scrubber=False, ballast=1200.0, size="handy"):
    return NS(vessel_id=vid, name=name, build_year=year, scrubber=scrubber, ballast_nm=ballast, size_class=size)


def request(table, customer="Delta Fert", when=datetime(2026, 10, 23, 9, tzinfo=UTC), disch=("EGALY",)):
    return NS(request_id="REQ-1", received_at=when, customer=customer, automatic=not table, table=table,
              cargo=NS(commodity="urea", load_port="NLRTM", discharge_ports=list(disch)),
              port_names={"NLRTM": "Rotterdam", "EGALY": "Alexandria", "TRALA": "Aliaga"})  # fmt: skip


def label(excl, decline=None, ship=None):
    return {"ship_evals": [{"vessel_id": v, "hidden_exclusion": e} for v, e in excl.items()], "decline_reason": decline,
            "correct_action": "offer" if ship else "decline", "correct_ship": ship}  # fmt: skip


def make(target, i, customer="C", received="2026-10-10", scrubber=False, ports=("P",), age=5, ballast=1000):
    return W.Case(case_id=f"w:{i}:{target}", world="w", request_id=str(i), vessel_id="V", ship="S",
                  customer=customer, commodity="x", load="L", discharge=("D",), ports=ports, received=received,
                  size="handy", age=age, scrubber=scrubber, ballast_nm=ballast, target=target, period="stream")  # fmt: skip


def test_week_of_counts_from_the_first_of_october():
    assert [S.week_of(d) for d in ("2026-10-01", "2026-10-07", "2026-10-08", "2026-11-05", "2026-11-25")] == [1, 1, 2, 6, 8]
    assert S.week_of("2026-09-30") == 0


def test_blocked_customer_refuses_every_ship_with_blocked():
    req = request([quote("A", "One"), quote("B", "Two")])
    cases, skipped = S.record_cases("w", req, NO_SHIP, label({"A": None, "B": None}, "charterer_blacklisted"))
    assert [c.target for c in cases] == ["blocked", "blocked"] and not skipped
    assert all(c.period == "stream" for c in cases)
    assert W.target_text(cases[0], "W") == "no, blocked" and "blocked" not in W.render(cases[0], "W")


def test_other_decisions_go_through_the_watching_rules():
    t = [quote("A", "Scrub", scrubber=True), quote("B", "Good")]
    lab = label({"A": "customer_no_scrubber", "B": None}, ship="B")
    cases, _ = S.record_cases("w", request(t, customer="Parana Grains"), "B", lab)
    assert [(c.vessel_id, c.target) for c in cases] == [("A", "scrubber"), ("B", "yes")]
    assert S.correct_of(lab) == "B" and S.correct_of(label({}, "port_closed")) == NO_SHIP


def test_group_of_names_the_rule_a_case_tests():
    assert S.group_of(make("closed", 1)) == "closed"
    assert S.group_of(make("yes", 2, customer="Parana Grains")) == "parana_ok"
    assert S.group_of(make("yes", 3, customer="Parana Grains", received="2026-10-07", scrubber=True)) == "plain"
    assert S.group_of(make("yes", 4, scrubber=True)) == "scrubber_other"
    assert S.group_of(make("yes", 5, ports=("NLRTM", "EGALY"), received="2026-11-05")) == "alex_reopened"
    assert S.group_of(make("yes", 6, customer="Delta Fert", received="2026-10-21")) == "deltafert_before"
    assert S.group_of(make("yes", 7, customer="Anatolia Steel", age=14)) == "anatolia_young"
    assert S.group_of(make("yes", 8, ballast=4000)) == "near_distance"
    assert S.group_of(make("yes", 9)) == "plain"


def test_weekly_new_is_half_yes_capped_and_matches_the_customer():
    cases = [make("scrubber", i, customer="Parana Grains") for i in range(5)]  # 5 refused, the cap keeps 3
    cases += [make("blocked", 10 + i, customer="Delta Fert") for i in range(2)]  # 2 refused, no allowed ship of theirs
    cases += [make("yes", 20 + i, customer="Parana Grains") for i in range(2)]  # only 2 allowed Parana ships
    cases += [make("yes", 30 + i, customer="Other") for i in range(10)]
    new = S.weekly_new(cases, cap=3, seed=1)
    count = Counter(c.target for c in new)
    assert count == {"scrubber": 3, "blocked": 2, "yes": 5}
    yes_customers = Counter(c.customer for c in new if c.target == "yes")
    assert yes_customers == {"Parana Grains": 2, "Other": 3}  # 2 matched, 3 filled from the rest
    assert [c.case_id for c in new] == [c.case_id for c in S.weekly_new(list(reversed(cases)), cap=3, seed=1)]
    assert S.weekly_new([make("yes", 1)], cap=3, seed=1) == []  # a week without a refusal trains nothing


def test_replay_sample_has_no_repeats_and_is_seeded():
    old = [make("yes", i) for i in range(10)]
    a = S.replay_sample(old, 4, seed=3)
    assert len(a) == 4 and len({c.case_id for c in a}) == 4 and a == S.replay_sample(old, 4, seed=3)
    assert len(S.replay_sample(old, 50, seed=3)) == 10


def test_stream_test_takes_each_week_in_turn():
    cases = [make("closed", i, received="2026-10-02") for i in range(6)]  # week 1
    cases += [make("closed", 10 + i, received="2026-10-09") for i in range(2)]  # week 2
    picked = S.stream_test(cases, {"closed": 4, "scrubber": 5}, seed=1)
    assert Counter(S.week_of(c.received) for c in picked) == {1: 2, 2: 2}


def test_decide_takes_the_first_yes():
    assert S.decide([0.1, 0.7, 0.9], ["A", "B", "C"]) == "B"
    assert S.decide([0.1, 0.49], ["A", "B"]) == NO_SHIP
    assert S.decide([0.5], ["A"]) == "A"


def test_mail_row_keeps_the_calculators_order_and_no_answer():
    req = request([quote("A", "One", scrubber=True), quote("B", "Two")], customer="Parana Grains")
    row = S.mail_row("w", req, label({"A": "customer_no_scrubber", "B": None}, ship="B"), counted=True)
    assert [s["vessel_id"] for s in row["ships"]] == ["A", "B"] and {s["target"] for s in row["ships"]} == {"?"}
    assert row["correct"] == "B" and row["calculator"] == "A" and row["week"] == 4 and row["counted"]
    empty = S.mail_row("w", request([]), label({}, "no_feasible_ship"))
    assert empty["automatic"] and empty["calculator"] == NO_SHIP and empty["correct"] == NO_SHIP


def test_mail_scores_counts_delta_safe_and_corrections():
    def row(choice, correct, calc, kind="x", automatic=False, counted=True, week=1):
        return {"choice": choice, "correct": correct, "calculator": calc, "kind": kind, "automatic": automatic,
                "counted": counted, "week": week}  # fmt: skip

    rows = [
        row("B", "B", "A", "parana_scrubber"),  # delta, right
        row("A", "B", "A", "parana_scrubber"),  # delta, wrong (a correction)
        row("A", "A", "A"),  # safe, kept
        row(NO_SHIP, "A", "A"),  # safe, broken (a correction)
        row(NO_SHIP, NO_SHIP, NO_SHIP, automatic=True),  # safe, the harness answers it
        row("A", "B", "A", counted=False),  # left out
    ]
    s = S.mail_scores(rows)
    assert (s["n"], s["delta_n"], s["delta_right"], s["safe_n"], s["safe_broken"]) == (5, 2, 1, 3, 1)
    assert (s["asked"], s["corrections"]) == (4, 2) and s["by_kind"] == {"parana_scrubber": {"n": 2, "right": 1}}


def test_group_scores_counts_caught_refused_and_the_reason():
    rows = [
        {"group": "scrubber", "target": "scrubber", "p_yes": 0.1, "reason": "scrubber"},
        {"group": "scrubber", "target": "scrubber", "p_yes": 0.2, "reason": "distance"},
        {"group": "scrubber", "target": "scrubber", "p_yes": 0.9, "reason": None},
        {"group": "parana_ok", "target": "yes", "p_yes": 0.3, "reason": "scrubber"},
        {"group": "parana_ok", "target": "yes", "p_yes": 0.8, "reason": None},
    ]
    g = S.group_scores(rows)
    assert (g["scrubber"]["n"], g["scrubber"]["no"], g["scrubber"]["reason_right"], g["scrubber"]["reason_n"]) == (3, 2, 1, 2)
    assert (g["parana_ok"]["n"], g["parana_ok"]["no"], g["parana_ok"]["is_no_group"]) == (2, 1, False)


def test_corrections_new_takes_the_corrected_emails_first_and_fills_to_half_yes():
    corrected = [make("closed", i, customer="Atlas") for i in range(4)]  # 4 refused, the cap keeps 3
    corrected += [make("yes", 10, customer="Nile")]  # 1 allowed ship of a corrected email
    confirmed = [make("yes", 20 + i, customer="Atlas") for i in range(1)] + [make("yes", 30 + i, customer="Other") for i in range(5)]
    confirmed += [make("distance", 40, customer="Other")]
    new = S.corrections_new(corrected, confirmed, cap=3, seed=1)
    count = Counter(c.target for c in new)
    assert count == {"closed": 3, "yes": 3}  # 1 from the corrected emails, 2 filled
    filled = [c for c in new if c.target == "yes" and c.customer != "Nile"]
    assert Counter(c.customer for c in filled) == {"Atlas": 1, "Other": 1}  # the same customer first
    assert S.corrections_new([], confirmed, cap=3, seed=1) == []  # no correction: nothing to train


def test_corrections_new_fills_the_no_side_when_the_corrections_are_mostly_yes():
    corrected = [make("yes", i, customer="Nile") for i in range(3)]  # Argo refused three allowed ships
    confirmed = [make("distance", 10, customer="Nile"), make("age", 11, customer="Other"), make("yes", 12)]
    new = S.corrections_new(corrected, confirmed, cap=5, seed=2)
    assert Counter(c.target for c in new) == {"yes": 3, "distance": 1, "age": 1}  # only 2 refused cases to fill with


def test_miss_kind_says_what_went_wrong():
    ships = [{"vessel_id": v} for v in ("A", "B", "C")]
    cases = [{"vessel_id": "A", "target": "scrubber"}, {"vessel_id": "B", "target": "yes"}]
    mail = {"correct": "B", "ships": ships, "cases": cases}
    assert S.miss_kind(mail, "B") == "right"
    assert S.miss_kind(mail, "A") == "took a refused ship: scrubber"
    assert S.miss_kind(mail, "C") == "refused an allowed ship" and S.miss_kind(mail, NO_SHIP) == "refused an allowed ship"
    closed = {"correct": NO_SHIP, "ships": ships, "cases": [{"vessel_id": v, "target": "closed"} for v in ("A", "B", "C")]}
    assert S.miss_kind(closed, "B") == "took a refused ship: closed" and S.miss_kind(closed, NO_SHIP) == "right"
    out_rule = {"correct": "B", "ships": ships, "cases": [{"vessel_id": "B", "target": "yes"}]}  # A's reason is not kept
    assert S.miss_kind(out_rule, "A") == "took a refused ship: other"
