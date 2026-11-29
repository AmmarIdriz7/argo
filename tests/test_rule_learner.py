"""The rule learner (argo.context.rule_learner). No model is loaded. The system that used it as a code solution is
gone from this branch (results/fresh/removed.json); the file stays because the funnel reads its rule families."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from argo.context.rule_learner import RuleLearner, families_for, named_in
from argo.models.prompt import set_layout
from argo.models.system_notebook import NOTE_RULE
from argo.schemas import NO_SHIP
from test_contracts import make_cargo, make_quote, make_request
from test_system_notebook import NAMES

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
