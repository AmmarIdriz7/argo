"""V3-hand-filter (argo.models.system_hand.HandFilterSystem) and the two filter rules it switches on
(argo.models.system_filter: ballast limit, full ship names). Fake rankers only; no model is loaded."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from argo.config import REPO, load_config
from argo.context.notebook import Entry
from argo.models.prompt import set_layout
from argo.models.system_filter import find_filters
from argo.models.system_hand import HandFilterSystem, load_notes, note_from_dict
from argo.models.system_notebook import NOTE_RULE
from argo.schemas import NO_SHIP
from test_contracts import make_cargo, make_quote, make_request
from test_system_notebook import HANDBOOK, NAMES, FakeRanker

NAMES2 = NAMES | {"DEHAM": "Hamburg"}
AT = datetime(2026, 11, 2, 9, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def switches_off():
    yield
    NOTE_RULE["on"] = False
    set_layout()


def ship(label, vid, name, ballast=3000.0, year=2018, scrubber=False, money=100_000.0):
    return make_quote(label, vid, money).model_copy(update={"name": name, "ballast_nm": ballast, "build_year": year,
                                                           "scrubber": scrubber})  # fmt: skip


def req(customer="Maghreb Milling", dport="TNRAD", table=None, at=AT, rid="REQ-07001"):
    table = table or [ship("A", "AB-01", "Elbe Trader"), ship("B", "AB-02", "Elbe Breeze", money=90_000.0)]
    return make_request(request_id=rid, received_at=at, customer=customer, port_names=NAMES2,
                        cargo=make_cargo(discharge_ports=[dport]), table=table)  # fmt: skip


def rule(text, eid="r1"):
    return Entry(id=eid, type="rule", text=text, source="test", created=AT)


MAGHREB = "Maghreb Milling had cargo claims with Elbe Trader. Do not offer Elbe Trader to Maghreb Milling; offer the next best ship."
BALLAST = ("We do not ballast a ship more than 4,500 nm to the load port. If a ship's ballast nm is over 4500, do not "
           "offer it; offer the next best ship, or decline if none is left.")  # fmt: skip


# ---------------------------------------------------------------- the two new rules, off by default


def test_full_ship_names_keep_the_other_elbe_ship_and_the_default_stays_as_it_was():
    old = find_filters([rule(MAGHREB)], req())
    assert sorted(old.removed) == ["AB-01", "AB-02"]  # the first word "Elbe": V3-filter and V4a-filter unchanged
    new = find_filters([rule(MAGHREB)], req(), full_ship_names=True)
    assert list(new.removed) == ["AB-01"] and new.fired == [("named_ship", "r1")]
    assert find_filters([rule(MAGHREB)], req(customer="Nile Flour"), full_ship_names=True).fired == []


def test_ballast_limit_removes_only_rows_over_the_limit_and_only_when_asked():
    table = [ship("A", "AB-01", "Far Away", ballast=4520), ship("B", "AB-02", "Just In", ballast=4500),
             ship("C", "AB-03", "Close By", ballast=900)]  # fmt: skip
    assert find_filters([rule(BALLAST)], req(table=table)).fired == []
    f = find_filters([rule(BALLAST)], req(table=table, customer="Anyone"), ballast=True)
    assert list(f.removed) == ["AB-01"] and f.fired == [("ballast_limit", "r1")] and not f.no_ship
    # a text about ballast without a limit, or without a "not", is no filter
    assert (
        find_filters([rule("Ballast was long last week, over 5,000 nm.")], req(table=table), ballast=True).fired == []
    )
    assert find_filters([rule("Ballast is fine.")], req(table=table), ballast=True).fired == []


def test_every_note_of_shape_a_becomes_the_filter_it_says_except_eu_carbon():
    notes = {n.id: n.entry() for n in load_notes(REPO / "configs/notes/look_claude_a.yaml")}
    old = ship("A", "AB-01", "Norrland Star", year=2010, scrubber=True, ballast=4800)
    young = ship("B", "AB-02", "Elbe Breeze", year=2015, money=90_000.0)
    cases = {  # note id: (customer, discharge port, filter it fires, removed rows, no ship)
        "alexandria-closed": ("Nile Flour", "EGALY", "port_closed", [], True),
        "anatolia-age": ("Anatolia Steel", "TNRAD", "max_age", ["AB-01"], False),
        "delta-fert-blocked": ("Delta Fert", "TNRAD", "customer_blocked", [], True),
        "parana-no-scrubber": ("Parana Grains", "TNRAD", "no_scrubber", ["AB-01"], False),
        "ballast-limit": ("Anyone", "TNRAD", "ballast_limit", ["AB-01"], False),
    }
    for nid, (customer, port, name, removed, no_ship) in cases.items():
        f = find_filters([notes[nid]], req(customer, port, [old, young]), ballast=True, full_ship_names=True)
        assert f.fired == [(name, nid)] and list(f.removed) == removed and bool(f.no_ship) is no_ship, nid
    trader = ship("A", "AB-01", "Elbe Trader")
    f = find_filters([notes["maghreb-elbe-trader"]], req(table=[trader, young]), ballast=True, full_ship_names=True)
    assert f.fired == [("named_ship", "maghreb-elbe-trader")] and list(f.removed) == ["AB-01"]
    f = find_filters(
        [notes["eu-carbon-cost"]], req("Anyone", "DEHAM", [old, young]), ballast=True, full_ship_names=True
    )
    assert f.fired == []


# ---------------------------------------------------------------- V3-hand-filter


def note(nid, text, start="2026-10-01", until=None, **scope):
    d = {"id": nid, "text": text, "from": start, "source": "test"}
    return note_from_dict(d | ({"until": until} if until else {}) | ({"scope": scope} if scope else {}))


EU = note("eu", "From 29 Oct count EU carbon cost in the voyage result.", ports=["DEHAM"])


def started(*notes):
    s = HandFilterSystem(list(notes), ranker=FakeRanker())
    s.start(HANDBOOK, [], [], [])
    s.notebook_events()
    return s


def test_an_applied_note_is_not_shown_and_a_note_code_cannot_check_still_is():
    s = started(note("maghreb", MAGHREB, customers=["Maghreb Milling"]), EU)
    d = s.decide(req(dport="DEHAM"))
    assert d.ranking[0] == "AB-02" and d.ranking[-1] == "AB-01"  # Elbe Breeze offered, Elbe Trader at the end
    assert s.last_notebook_ids == ["eu"]
    assert "EU carbon cost" in s.ranker.prompts[-1] and "Elbe Trader" not in s.ranker.prompts[-1]
    assert s.filter_counts == {"named_ship": 1}
    ev = s.notebook_events()
    assert [e["op"] for e in ev] == ["add", "retire"] and ev[0]["entry"]["filters"] == [
        {"filter": "named_ship", "from": "maghreb"}
    ]
    # the next email: nothing fires, both notes back to normal (EU shown, Maghreb out of scope)
    s.decide(req(customer="Nile Flour", dport="DEHAM", rid="REQ-07002"))
    assert s.last_notebook_ids == ["eu"] and s.keeper.hidden == set()


def test_only_the_notes_of_this_email_can_become_filters():
    closed = note("alex", "Alexandria (EGALY) is closed from 2 Oct. Decline them.", start="2026-10-02",
                  until="2026-11-05", ports=["EGALY"])  # fmt: skip
    blocked = note("delta", "From 22 Oct we do not quote Delta Fert cargoes.", start="2026-10-22",
                   customers=["Delta Fert"])  # fmt: skip
    s = started(closed, blocked)
    assert s.decide(req(customer="Nile Flour", dport="EGALY")).ranking[0] == NO_SHIP
    n = len(s.ranker.prompts)  # no ship by code: the model is not asked
    after = datetime(2026, 11, 5, 0, 0, tzinfo=UTC)  # reopened: the note is past its "until"
    assert s.decide(req(customer="Nile Flour", dport="EGALY", at=after, rid="REQ-07003")).ranking[0] == "AB-01"
    early = datetime(2026, 10, 21, 23, 0, tzinfo=UTC)  # before the memo: Delta Fert is quoted as usual
    assert s.decide(req(customer="Delta Fert", at=early, rid="REQ-07004")).ranking[0] == "AB-01"
    assert s.decide(req(customer="Delta Fert", rid="REQ-07005")).ranking[0] == NO_SHIP
    assert len(s.ranker.prompts) == n + 2


def test_a_checked_note_that_removes_nothing_is_not_shown_either():
    s = started(note("ballast", BALLAST), EU)
    d = s.decide(req(customer="Anyone", dport="DEHAM"))  # both ships under 4,500 nm: no filter fires
    assert d.ranking[0] == "AB-01" and s.last_notebook_ids == ["eu"]
    assert "4,500 nm" not in s.ranker.prompts[-1] and "EU carbon cost" in s.ranker.prompts[-1]
    s2 = started(note("maghreb", MAGHREB, customers=["Maghreb Milling"]))
    s2.decide(req(table=[ship("A", "AB-02", "Elbe Breeze")]))  # Elbe Trader not in the table
    assert s2.last_notebook_ids == [] and "Elbe Trader" not in s2.ranker.prompts[-1]


def test_every_ship_filtered_out_means_no_ship():
    b = note("ballast", BALLAST)
    s = started(b)
    d = s.decide(req(customer="Anyone", table=[ship("A", "AB-01", "Far", ballast=5000)]))
    assert d.ranking == [NO_SHIP, "AB-01"]


@pytest.mark.parametrize("path", ["configs/ext_handfilter_a_r.yaml", "configs/ext_handfilter_a_t8.yaml"])
def test_make_system_builds_v3_hand_filter_from_the_configs(path):
    from argo.eval.systems import SYSTEMS, make_system

    assert "V3-hand-filter" in SYSTEMS
    cfg = load_config(REPO / path)
    s = make_system("V3-hand-filter", None, cfg, ranker=FakeRanker())
    assert isinstance(s, HandFilterSystem) and s.name == "V3-hand-filter"
    assert s.filter_options == {"ballast": True, "full_ship_names": True}
    assert (REPO / s.adapter_path).exists() and len(s.notes) == 7


def test_rules_about_other_customers_and_other_ports_count_as_checked_when_the_names_are_known():
    """A note code can read is not for the model, also when it does not apply to this email (27 Nov: the learned
    rule "Maghreb Milling: do not offer Elbe Trader" was in the prompt of 596 emails of other customers)."""
    r = req(customer="Nile Flour")
    notes = [rule("Maghreb Milling: do not offer Elbe Trader.", "ship"),
             rule("Parana Grains takes no scrubber ships: never offer Parana Grains a ship with a scrubber.", "scr"),
             rule("Memo: Delta Fert: With immediate effect we do not quote Delta Fert cargoes.", "block"),
             rule("Customer rule: Anatolia Steel only accepts ships of 15 years or younger.", "age"),
             rule("Alexandria: port closed after a strike.", "closed"),
             rule("Iskenderun resumes cargo operations at all bulk berths.", "open"),
             rule("We take no ships older than 25 years.", "general"),
             rule("Memo: count EU ETS in voyage results.", "carbon")]  # fmt: skip
    options = {"ballast": True, "full_ship_names": True}
    assert find_filters(notes, r, **options).checked == []  # no names known: as before, nothing is hidden
    known = {"known_customers": {"Maghreb Milling", "Parana Grains", "Delta Fert", "Anatolia Steel", "Nile Flour"},
             "known_ports": {"Alexandria", "Iskenderun", "Rades"}}  # fmt: skip
    f = find_filters(notes, r, **options, **known)
    assert f.checked == ["ship", "scr", "block", "age", "closed", "open"]  # not the general rule, not the memo
    assert not f.fired and not f.removed and not f.no_ship  # checked only: nothing is removed
    mine = find_filters(notes, req(customer="Maghreb Milling"), **options, **known)
    assert mine.removed == {"AB-01": ["named_ship"]} and "ship" in mine.checked  # its own customer: applied
    there = find_filters([rule("Rades: port closed after a strike.", "rades")], r, **options, **known)
    assert there.no_ship == ["port_closed"]  # a closed port on this voyage still means no ship
    back = find_filters([rule("Rades reopens to commercial traffic.", "rades")], r, **options, **known)
    assert back.checked == []  # news about a port of this voyage stays in the prompt

