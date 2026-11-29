"""The watching test (docs/plans/night-28nov-watching.md): cases from past decisions, prompts, sets and scores.
Small hand-made decisions; every expected number is counted by hand."""

from __future__ import annotations

from datetime import UTC, date, datetime
from types import SimpleNamespace as NS

import pytest

from argo.eval import watch as W
from argo.fresh.questions import FakeScoreModel, softmax
from argo.schemas import NO_SHIP

HIDDEN_WORDS = ("hidden", "exclusion", "house_max_ballast", "customer_max_age_15", "rules_applied",
                "decline_reason", "score", "ranking", "correct_ship", "naive")  # fmt: skip


def quote(vid, name, year=2016, scrubber=False, ballast=1200.0, size="handy"):
    return NS(vessel_id=vid, name=name, build_year=year, scrubber=scrubber, ballast_nm=ballast, size_class=size)


def request(table, customer="Anatolia Steel", when=datetime(2026, 8, 3, 9, tzinfo=UTC), disch=("TRALA",)):
    return NS(request_id="REQ-1", received_at=when, customer=customer, automatic=not table, table=table,
              cargo=NS(commodity="scrap", load_port="NLRTM", discharge_ports=list(disch)),
              port_names={"NLRTM": "Rotterdam", "TRALA": "Aliaga", "TRISK": "Iskenderun"})  # fmt: skip


def label(excl, decline=None):
    return {"ship_evals": [{"vessel_id": v, "hidden_exclusion": e} for v, e in excl.items()], "decline_reason": decline}


def make(target, i, ship="S", hard=""):
    return W.Case(case_id=f"w:{i}:{target}:{ship}", world="w", request_id=str(i), vessel_id="V", ship=ship,
                  customer="C", commodity="x", load="L", discharge=("D",), ports=("P",), received="2026-08-01",
                  size="handy", age=5, scrubber=False, ballast_nm=1000, target=target, hard=hard)  # fmt: skip


def test_offer_gives_no_above_the_chosen_ship_and_yes_for_it():
    t = [quote("A", "Far", ballast=5600), quote("B", "Old", year=2009), quote("C", "Good"), quote("D", "Below")]
    lab = label({"A": "house_max_ballast", "B": "customer_max_age_15", "C": None, "D": None})
    cases, skipped = W.cases_of_record("w", request(t), "C", lab)
    assert [(c.vessel_id, c.target) for c in cases] == [("A", "distance"), ("B", "age"), ("C", "yes")]
    assert cases[0].ballast_nm == 5600 and cases[1].age == 17 and not skipped


def test_closed_port_decline_refuses_every_ship_with_closed():
    req = request([quote("A", "One"), quote("B", "Two")], when=datetime(2026, 6, 20, tzinfo=UTC), disch=("TRISK",))
    cases, _ = W.cases_of_record("w", req, NO_SHIP, label({"A": None, "B": None}, "port_closed"))
    assert [c.target for c in cases] == ["closed", "closed"]


def test_rule_decline_uses_each_ships_reason_and_an_empty_table_gives_nothing():
    t = [quote("A", "Far", ballast=6000), quote("B", "Old", year=2008)]
    lab = label({"A": "house_max_ballast", "B": "customer_max_age_15"}, "no_ship_allowed_by_customer_rules")
    assert [c.target for c in W.cases_of_record("w", request(t), NO_SHIP, lab)[0]] == ["distance", "age"]
    cases, skipped = W.cases_of_record("w", request([]), NO_SHIP, label({}, "no_feasible_ship"))
    assert cases == [] and sum(skipped.values()) == 1


def test_named_ship_rule_is_dropped_and_counted():
    t = [quote("A", "Elbe Trader"), quote("B", "Good")]
    lab = label({"A": "customer_refuses_ship", "B": None})
    cases, skipped = W.cases_of_record("w", request(t, customer="Maghreb Milling"), "B", lab)
    assert [c.target for c in cases] == ["yes"] and sum(skipped.values()) == 1


def test_prompts_show_no_name_no_hidden_field_and_no_comparison():
    t = [quote("A", "Finkenwerder", year=2009), quote("B", "Kehrwieder")]
    c = W.cases_of_record("w", request(t), "B", label({"A": "customer_max_age_15", "B": None}))[0][0]
    w = W.render(c, "W")
    assert "Finkenwerder" not in w and "Age 17 years" in w and "Received 3 August 2026" in w
    assert not any(h in w for h in HIDDEN_WORDS) and "more than" not in w and "4,500" not in w
    assert "Ship: Finkenwerder. Size handy." in W.render(c, "names")
    told = W.render(c, "T")
    assert all(rule in told for rule in W.RULES_TOLD) and told.endswith(W.QUESTION)
    assert W.render(c, "yesno").endswith(W.QUESTION_YESNO)
    assert W.target_text(c, "W") == "no, age" and W.target_text(c, "yesno") == "no"


@pytest.mark.parametrize(
    ("customer", "age", "ballast", "ports", "day", "tag"),
    [
        ("Anatolia Steel", 15, 1000, ("NLRTM",), "2026-08-01", "anatolia_young"),
        ("Delta Fert", 18, 1000, ("NLRTM",), "2026-08-01", "old_other"),
        ("Delta Fert", 5, 4200, ("NLRTM",), "2026-08-01", "near_distance"),
        ("Delta Fert", 5, 1000, ("TRISK",), "2026-07-10", "iskenderun_open"),
        ("Delta Fert", 5, 1000, ("TRISK",), "2026-06-20", ""),
        ("Anatolia Steel", 18, 1000, ("NLRTM",), "2026-08-01", ""),
    ],
)
def test_hard_tag(customer, age, ballast, ports, day, tag):
    assert W.hard_tag(customer, age, ballast, ports, date.fromisoformat(day)) == tag


def test_balanced_mix_in_blocks_of_six_and_the_cap():
    pool = ([make("yes", i) for i in range(30)] + [make("distance", i) for i in range(10)]
            + [make("age", i) for i in range(5)] + [make("closed", i) for i in range(8)])  # fmt: skip
    seq = W.balanced(pool, n_max=9000, seed=1)
    assert len(seq) == 30  # age runs out after 5 blocks
    for b in range(5):
        assert sorted(c.target for c in seq[6 * b : 6 * b + 6]) == ["age", "closed", "distance", "yes", "yes", "yes"]
    assert len(W.balanced(pool, n_max=12, seed=1)) == 12


def test_held_out_ships_are_split_off_and_keep_every_age_case():
    pool = [make("yes", i, ship="Alster Bay") for i in range(3)] + [make("age", i, ship="Nordic Crest") for i in range(3)]
    assert {c.ship for c in W.without_held_out(pool)} == {"Nordic Crest"}
    assert {c.ship for c in W.held_out(pool)} == {"Alster Bay"}
    held = [make("age", i, ship="Wilhelmsburg") for i in range(80)] + [make("distance", i) for i in range(70)]
    held += [make("yes", 100 + i) for i in range(70)] + [make("yes", 200 + i, hard="old_other") for i in range(70)]
    got = W.held_out_set(held, seed=5)
    assert sum(1 for c in got if c.target == "age") == 80  # never sampled down
    assert sum(1 for c in got if c.target == "distance") == 50 and sum(1 for c in got if c.hard) == 50


def test_test_set_takes_plain_hard_and_each_reason():
    pool = [make("yes", i) for i in range(10)] + [make("yes", 100 + i, hard="old_other") for i in range(10)]
    pool += [make("yes", 200 + i, hard="anatolia_young") for i in range(2)]
    pool += [make(r, 300 + i) for r in W.REASONS for i in range(5)]
    got = W.test_set(pool, seed=3, n_plain=4, n_hard=6, n_reason=3)
    hard = [c.hard for c in got if c.hard]
    assert len([c for c in got if c.target == "yes" and not c.hard]) == 4
    assert len(hard) == 6 and hard.count("anatolia_young") == 2  # the rare tag gets all it has
    assert all(sum(1 for c in got if c.target == r) == 3 for r in W.REASONS)


def test_f_sets_keep_parana_after_the_rule_and_tag_other_scrubber_ships():
    base = make("yes", 0).to_dict()

    def case(i, **kw):
        return W.Case.from_dict({**base, "case_id": f"f{i}", **kw})

    stream = [case(1, customer=W.PARANA, target=W.NEW_REASON, scrubber=True, received="2026-10-20"),
              case(2, customer=W.PARANA, target="yes", scrubber=False, received="2026-10-20"),
              case(3, customer=W.PARANA, target=W.NEW_REASON, scrubber=True, received="2026-10-05"),
              case(4, customer="Delta Fert", target="yes", scrubber=True, received="2026-11-02")]  # fmt: skip
    got = {c.case_id: c for c in W.f_sets(stream, seed=4)}
    assert set(got) == {"f1", "f2", "f4"} and got["f4"].hard == "scrubber_other"


def test_summarize_hand_counted():
    rows = [{"target": "yes", "hard": "", "p_yes": 0.9, "reason": "age"},
            {"target": "yes", "hard": "old_other", "p_yes": 0.2, "reason": "age"},
            {"target": "age", "hard": "", "p_yes": 0.1, "reason": "age"},
            {"target": "distance", "hard": "", "p_yes": 0.6, "reason": "age"}]  # fmt: skip
    s = W.summarize(rows)
    assert (s["yes_right"]["k"], s["no_right"]["k"], s["balanced"]) == (1, 1, 0.5)
    assert s["caught"]["age"]["k"] == 1 and s["caught"]["distance"]["k"] == 0
    assert s["hard_refused"]["all"]["k"] == 1 and s["hard_refused"]["old_other"]["n"] == 1
    assert s["reason_right"]["k"] == 1 and s["reason_right"]["n"] == 1 and not s["reason_right"]["trust"]


def test_wilson_and_round_trip_and_the_reason_words():
    assert W.wilson(0, 0) is None
    lo, hi = W.wilson(5, 10)
    assert 0.23 < lo < 0.24 and 0.76 < hi < 0.77
    c = make("closed", 7)
    assert W.Case.from_dict(c.to_dict()) == c
    assert FakeScoreModel().p_words("p", " no,", [" distance", " age", " closed"]) == [1 / 3] * 3
    assert abs(sum(softmax([2.0, 1.0, -3.0])) - 1) < 1e-9
