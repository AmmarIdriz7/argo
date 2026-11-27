"""The rule learner (argo.context.rule_learner) and V4a-rules (argo.models.system_rules). No model is loaded."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from argo.context.rule_learner import RuleLearner, families_for, named_in
from argo.models.prompt import set_layout
from argo.models.system_notebook import NOTE_RULE
from argo.models.system_rules import RulesSystem, handbook_rules
from argo.schemas import NO_SHIP, Day, Feedback, HistoryRecord, NewsItem
from test_contracts import make_cargo, make_quote, make_request
from test_system_notebook import NAMES, FakeRanker

AT = datetime(2026, 10, 15, 9, 0, tzinfo=UTC)
HANDBOOK = ("Argo Bulk chartering handbook v1\nHow we choose a ship. Do not quote cargoes to or from a port listed as "
            "closed in the news feed. Customer rule: Anatolia Steel only accepts ships of 15 years or younger (build "
            "year counts). If no ship qualifies, decline politely.")  # fmt: skip


@pytest.fixture(autouse=True)
def switches_off():
    yield
    NOTE_RULE["on"] = False
    set_layout()


def ship(label, vid, name, scrubber=False, year=2018, ballast=1000.0, money=100_000.0):
    return make_quote(label, vid, money).model_copy(update={"name": name, "scrubber": scrubber, "build_year": year,
                                                           "ballast_nm": ballast})  # fmt: skip


STAR = ("AB-21", "Norrland Star")  # scrubber ship
VASA = ("AB-22", "Vasa Trader")
ELBE = ("AB-01", "Elbe Trader")


def req(n, customer="Parana Grains", table=None, at=AT, dport="TNRAD"):
    table = table or [ship("A", *STAR, scrubber=True), ship("B", *VASA, money=90_000.0)]
    return make_request(request_id=f"REQ-0{n:04d}", received_at=at + timedelta(minutes=n), customer=customer,
                        port_names=NAMES, cargo=make_cargo(discharge_ports=[dport]), table=table)  # fmt: skip


def texts(learner):
    return [r.text for r in learner.rules()]


# ---------------------------------------------------------------- the operator's words


def test_the_operators_words_pick_the_kind_of_rule():
    assert families_for("the Spirit is too far away, we do not ballast that long. Elbe Breeze.") == ("ballast",)
    assert families_for("Too far to ballast, took the closer ship.") == ("ballast",)
    assert families_for("Anatolia Steel only takes ships of 15 years or younger, Wilhelmsburg is from 2008.") == (
        "age",
    )
    assert families_for("Anatolia age limit, younger ship.") == ("age",)
    assert families_for("Not the Trader for Maghreb Milling, they had cargo claims with her. Moor.") == ("ship",)
    for written in ("Not this one, a port on this voyage is closed right now. We are not quoting there.",
                    "We do not work with Delta Fert anymore, see the memo. Decline.", "Port closed, not quoting.",
                    "Moor is about USD 1,037 better on the voyage result once you count ETS. Go with Moor."):  # fmt: skip
        assert families_for(written) == ()
    for no_reason in ("No. Take Vasa Trader.", "Nothing we have fits this customer or this voyage. Decline.", "", None):
        assert len(families_for(no_reason)) == 4


def test_named_in_finds_the_one_refused_ship_with_that_word():
    rows = [ship("A", *ELBE), ship("B", "AB-13", "Elbe Breeze")]
    assert named_in("Not the Trader for Maghreb Milling.", rows).vessel_id == "AB-01"
    assert named_in("Not the Elbe for them.", rows) is None  # two ships have that word
    assert named_in("No. Take Elbe Breeze.", rows) is None


# ---------------------------------------------------------------- the learner


def test_two_corrections_without_a_reason_make_a_scrubber_rule_and_one_does_not():
    learner = RuleLearner()
    learner.observe(req(1), "AB-22", text="No. Take Vasa Trader.")
    assert texts(learner) == []
    other = [ship("A", "AB-23", "Altona Spirit", scrubber=True), ship("B", *VASA, money=90_000.0)]
    learner.observe(req(2, table=other), "AB-22", text="No. Take Vasa Trader.")
    assert texts(learner) == [
        "Parana Grains takes no scrubber ships: never offer Parana Grains a ship with a scrubber."
    ]
    assert learner.rules()[0].support == ("REQ-00001", "REQ-00002")


def test_the_same_ship_refused_twice_gives_a_ship_rule_only_when_no_wider_rule_covers_it():
    learner = RuleLearner()
    for n in (1, 2):  # Norrland Star refused twice: the scrubber rule covers both emails, so no ship rule
        learner.observe(req(n), "AB-22")
    assert [r.key for r in learner.rules()] == ["scrubber|Parana Grains"]
    plain = [ship("A", *ELBE), ship("B", *VASA, money=90_000.0)]
    for n in (3, 4):  # Elbe Trader has no scrubber: only a ship rule can explain it
        learner.observe(req(n, "Maghreb Milling", plain), "AB-22")
    assert "Maghreb Milling: do not offer Elbe Trader." in texts(learner)


def test_taking_a_scrubber_ship_takes_the_rule_back_and_it_can_come_again():
    learner = RuleLearner()
    for n in (1, 2):
        learner.observe(req(n), "AB-22")
    assert len(learner.rules()) == 1
    learner.observe(req(3), "AB-21")  # the operator takes the scrubber ship
    assert learner.rules() == []
    learner.observe(req(4), "AB-22")
    assert learner.rules() == []  # one email since then is not enough
    learner.observe(req(5), "AB-22")
    assert [r.support for r in learner.rules()] == [("REQ-00004", "REQ-00005")]


def test_a_decline_counts_only_for_a_rule_that_removes_every_row():
    learner = RuleLearner()
    for n in (1, 2):  # one row has no scrubber: "no scrubber ships" would leave it standing
        learner.observe(req(n), NO_SHIP)
    assert texts(learner) == []
    both = [ship("A", *STAR, scrubber=True), ship("B", "AB-23", "Altona Spirit", scrubber=True, money=90_000.0)]
    for n in (3, 4):
        learner.observe(req(n, table=both), NO_SHIP, text="Nothing we have fits this customer or this voyage. Decline.")
    assert [r.key for r in learner.rules()] == ["scrubber|Parana Grains"]


def test_rows_a_note_explains_are_not_counted():
    learner = RuleLearner()
    for n in (1, 2):
        learner.observe(req(n), "AB-22", explained={"AB-21"})
    assert learner.rules() == []


def test_a_reply_with_words_about_one_ship_makes_the_rule_at_once_with_the_full_name():
    learner = RuleLearner()
    table = [ship("A", *ELBE), ship("B", "AB-13", "Elbe Breeze", money=90_000.0)]
    learner.observe(req(1, "Maghreb Milling", table), "AB-13",
                    text="Not the Trader for Maghreb Milling, they had cargo claims with her. Elbe Breeze.")  # fmt: skip
    assert texts(learner) == ["Maghreb Milling: do not offer Elbe Trader."]


def test_the_ballast_limit_lies_between_the_ships_taken_and_the_ships_refused():
    learner = RuleLearner()

    def far(nm):
        return [ship("A", "AB-30", "Far One", ballast=nm), ship("B", "AB-31", "Near One", ballast=4486.0, money=1.0)]

    learner.observe(req(1, "Anyone", far(5025.0)), "AB-31", text="Too far to ballast, took the closer ship.")
    assert learner.rules() == []
    learner.observe(req(2, "Other", far(4520.0)), "AB-31", text="Too far to ballast, took the closer ship.")
    assert texts(learner) == ["We do not ballast a ship more than 4,519 nm to the load port."]
    learner.observe(req(3, "Third", [ship("A", "AB-30", "Far One", ballast=4600.0)]), "AB-30")  # 4,600 nm was taken
    assert learner.rules() == []  # only 5,025 is still above every ship taken: one email is not enough


def test_an_age_rule_needs_refused_ships_older_than_every_ship_the_customer_took():
    learner = RuleLearner()
    table = [ship("A", "AB-40", "Old One", year=2008), ship("B", "AB-41", "New One", year=2015, money=1.0)]
    for n in (1, 2):
        learner.observe(req(n, "Steel Co", table), "AB-41", text="Too old for them, the younger ship.")
    assert texts(learner) == ["Steel Co only takes ships of 17 years or younger (no ship built in 2008 or before)."]
    learner.observe(req(3, "Steel Co", [ship("A", "AB-40", "Old One", year=2008)]), "AB-40")
    assert learner.rules() == []


# ---------------------------------------------------------------- V4a-rules


def started(history=()):
    s = RulesSystem(ranker=FakeRanker())
    s.start(HANDBOOK, list(history), [], [])
    s.notebook_events()
    return s


def answer(s, r, correct, message="No."):
    d = s.decide(r)
    s.learn(r, Feedback(request_id=r.request_id, accepted=d.ranking[0] == correct, correct=correct,
                        message="OK, going with that." if d.ranking[0] == correct else message))  # fmt: skip
    return d.ranking[0]


def test_handbook_rules_keeps_only_sentences_code_can_check():
    assert handbook_rules(HANDBOOK) == ["Customer rule: Anatolia Steel only accepts ships of 15 years or younger "
                                        "(build year counts)."]  # fmt: skip
    s = started()
    old = [ship("A", "AB-40", "Old One", year=2008), ship("B", "AB-41", "New One", year=2015, money=1.0)]
    assert s.decide(req(1, "Anatolia Steel", old)).ranking[0] == "AB-41"  # the handbook rule, from the first email
    assert s.decide(req(2, "Nile Flour", old)).ranking[0] == "AB-40"


def test_it_learns_a_rule_from_two_corrections_writes_it_as_a_note_and_code_applies_it():
    s = started()
    assert answer(s, req(1), "AB-22", "No. Take Vasa Trader.") == "AB-21"
    assert answer(s, req(2), "AB-22", "No. Take Vasa Trader.") == "AB-21"
    events = s.notebook_events()
    ev = [e for e in events if e["entry"]["source"].startswith("learned")]
    assert [(e["op"], e["entry"]["type"]) for e in ev] == [("add", "rule")]
    assert ev[0]["entry"]["text"].startswith("Parana Grains takes no scrubber ships")
    assert "REQ-00001, REQ-00002" in ev[0]["entry"]["text"]
    # the examples of the two emails behind the rule are retired: the rule says it, and code applies it
    assert [(e["entry"]["type"], e["entry"]["source"]) for e in events if e["op"] == "retire"] == [
        ("example", "REQ-00001"), ("example", "REQ-00002")]  # fmt: skip
    assert answer(s, req(3), "AB-22") == "AB-22"  # right now, and no new correction is needed
    assert "scrubber ships" not in s.ranker.prompts[-1]  # a note code has applied is not shown to the model
    assert answer(s, req(4, "Nile Flour"), "AB-21") == "AB-21"  # another customer keeps the scrubber ship
    # ... and the model does not read Parana's rule on Nile Flour's email: code has checked that it does not apply
    assert "scrubber ships" not in s.ranker.prompts[-1] and "Parana Grains takes" not in s.ranker.prompts[-1]
    # the examples of the two emails behind the rule are retired: the rule says it, and code applies it
    assert "we proposed Norrland Star" not in s.ranker.prompts[-1]


def test_the_operator_taking_a_removed_ship_retires_the_learned_note():
    s = started()
    for n in (1, 2):
        answer(s, req(n), "AB-22", "No. Take Vasa Trader.")
    assert (
        answer(s, req(3), "AB-21", "No. Take Norrland Star.") == "AB-22"
    )  # the rule is over: he takes the scrubber ship
    ops = [(e["op"], e["entry"]["source"]) for e in s.notebook_events() if e["entry"]["type"] == "rule"]
    assert ops[-1] == ("retire", "learned-scrubber-Parana_Grains")
    assert answer(s, req(4), "AB-21") == "AB-21"


def test_a_written_note_the_operator_speaks_against_is_retired():
    s = started()
    closed = NewsItem(
        news_id="NEWS-9001", available_at=AT - timedelta(hours=3), text="Rades: port closed after a strike."
    )
    s.begin_day(Day(date=AT.date(), week=1, news=[closed], documents=[], requests=[], probes=[]))
    plain = [ship("A", *ELBE), ship("B", *VASA, money=90_000.0)]
    assert answer(s, req(1, "Nile Flour", plain), "AB-01", "We can do this one with Elbe Trader.") == NO_SHIP
    assert s.retired_by_operator == ["fact-NEWS-9001"]
    assert answer(s, req(2, "Nile Flour", plain), "AB-01") == "AB-01"


def test_history_is_evidence_at_the_start():
    def record(n, far):
        table = [ship("A", "AB-30", "Far One", ballast=far), ship("B", "AB-31", "Near One", ballast=900.0, money=1.0)]
        r = req(n, f"Customer {n}", table, at=AT - timedelta(days=60))
        return HistoryRecord(request=r, chosen="AB-31", operator_note="Too far to ballast, took the closer ship.")

    s = started([record(1, 5025.0), record(2, 4520.0)])
    assert [e.text for e in s.notebook.active() if e.source.startswith("learned")][0].startswith(
        "We do not ballast a ship more than 4,519 nm"
    )
    far = [ship("A", "AB-32", "Third", ballast=4700.0), ship("B", *VASA, money=1.0)]
    assert s.decide(req(9, "Nile Flour", far)).ranking[0] == "AB-22"


def test_make_system_knows_v4a_rules():
    from argo.config import REPO, load_config
    from argo.eval.systems import SYSTEMS, make_system

    assert "V4a-rules" in SYSTEMS
    s = make_system("V4a-rules", None, load_config(REPO / "configs/ext_r.yaml"), ranker=FakeRanker())
    assert isinstance(s, RulesSystem) and s.name == "V4a-rules" and s.hide_checked and s.need == 2
