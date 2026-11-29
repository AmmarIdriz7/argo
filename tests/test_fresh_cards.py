"""The cards of the fresh system (src/argo/fresh/cards.py). Every expected value is worked out by hand."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

from argo.fresh.cards import (
    HOUSE,
    LONG_AGO,
    CardBook,
    CardView,
    Filing,
    NameIndex,
    Note,
    card_key,
    parse_rule_sentence,
    render_card,
    rule_sentences,
    same_sentence,
    split_sentences,
)
from argo.fresh.facts import request_view
from argo.fresh.questions import ReadingFake, p_yes, q1_prompt
from argo.models.system_hand import HandNote
from argo.schemas import NO_SHIP, HistoryRecord
from fresh_helpers import T0, feedback, quote, request

MAR31 = datetime(2026, 3, 31, tzinfo=UTC)
OCT2 = datetime(2026, 10, 2, tzinfo=UTC)
NOV5 = datetime(2026, 11, 5, tzinfo=UTC)
HANDBOOK = (
    "Argo Bulk chartering handbook v1\n"
    "How we choose a ship. Only quote ships that can reach the load port before the cancelling date. "
    "Do not quote cargoes to or from a port listed as closed in the news feed. "
    "Customer rule: Anatolia Steel only accepts ships of 15 years or younger (build year counts). "
    "If no ship qualifies, decline politely."
)
AGE = "Customer rule: Anatolia Steel only accepts ships of 15 years or younger (build year counts)."
CLOSED = "Alexandria: port closed to commercial traffic amid civil unrest."
SCRUBBER = "Customer rule for Parana Grains: they do not accept ships with a scrubber."
PARANA = "customer:parana grains"


def make_index() -> NameIndex:
    index = NameIndex()
    ships = [quote("AB-01", "Nordic Crest"), quote("AB-02", "Silver Crest", label="B")]
    index.add_request(request("REQ-1", "Anatolia Steel", table=ships))
    index.add_request(request("REQ-2", "Parana Grains", load="EGALY", table=ships))
    return index


def hand(id: str, text: str, customers=(), ports=(), ships=(), start=OCT2, until=None) -> HandNote:
    return HandNote(id=id, text=text, start=start, until=until, customers=frozenset(customers),
                    ports=frozenset(ports), ships=frozenset(ships), source="test")  # fmt: skip


# ---------------------------------------------------------------- sentences and keys


def test_card_keys():
    assert card_key("customer", "Parana  Grains") == PARANA
    assert card_key("port", "egaly") == "port:EGALY"
    assert card_key("ship", "AB-04") == "ship:AB-04"
    assert card_key("house", "") == HOUSE == "house"


def test_split_sentences_keeps_numbers_and_short_forms_whole():
    text = "Freight is 46.50 per tonne. Use small ships, e.g. Handysize.  Done!\n\nNext line"
    assert split_sentences(text) == ["Freight is 46.50 per tonne.", "Use small ships, e.g. Handysize.", "Done!",
                                     "Next line"]  # fmt: skip
    assert split_sentences("  \n ") == []


def test_parse_rule_sentence():
    assert parse_rule_sentence(SCRUBBER) == ("customer", "Parana Grains")
    assert parse_rule_sentence("Port rule for Alexandria: the port is closed, we do not quote there.") == ("port", "Alexandria")
    assert parse_rule_sentence("House rule: we do not ballast more than 4,500 nm.") == ("house", "")
    assert parse_rule_sentence("They do not accept ships with a scrubber.") is None
    assert parse_rule_sentence(AGE) is None  # the handbook says "Customer rule:", without "for X"


def test_rule_sentences_drops_what_carries_no_rule():
    assert rule_sentences(SCRUBBER + " Take Nordic Crest.") == [SCRUBBER]
    assert rule_sentences("No. Take Nordic Crest.") == []
    assert rule_sentences("Nordic Crest earns more. Go with Nordic Crest.") == []
    assert rule_sentences("We can do this one with Nordic Crest.") == []
    assert rule_sentences("No ship for this one.") == []
    two = "They do not take Silver Crest. We do not ballast more than 4,500 nm. No ship for this one."
    assert rule_sentences(two) == ["They do not take Silver Crest.", "We do not ballast more than 4,500 nm."]


def test_same_sentence_ignores_case_spaces_period_and_key():
    assert same_sentence(SCRUBBER, "they do not accept  ships with a scrubber")
    assert same_sentence("House rule: We do not ballast more than 4,500 nm.", "we do not ballast more than 4,500 nm")
    assert not same_sentence(SCRUBBER, "They do not accept ships without a scrubber.")


# ---------------------------------------------------------------- names


def test_index_learns_names_and_finds_whole_words():
    index = NameIndex()
    assert index.add_request(request("REQ-1", "Parana Grains", table=[quote("AB-01", "Nordic Crest")])) is True
    assert index.add_request(request("REQ-1", "Parana Grains", table=[quote("AB-01", "Nordic Crest")])) is False
    assert index.customers == {"parana grains": "Parana Grains"}
    assert index.ports["alexandria"] == index.ports["egaly"] == "EGALY" and index.port_names["EGALY"] == "Alexandria"
    assert index.ships == {"nordic crest": "AB-01"} and index.ship_names == {"AB-01": "Nordic Crest"}
    m = index.mentions("PARANA GRAINS loads at Alexandria (EGALY) with Nordic Crest.")
    assert (m.customers, m.ports, m.ships) == (("Parana Grains",), ("EGALY",), ("AB-01",))
    assert not index.mentions("Paranagua and the Alexandrian fleet")  # no whole word


def test_a_port_name_inside_a_ship_name_is_not_the_port():
    index = NameIndex()
    index.add_request(request(table=[quote("AB-09", "Rotterdam Express")]))
    m = index.mentions("Rotterdam Express is delayed.")
    assert m.ships == ("AB-09",) and m.ports == ()


# ---------------------------------------------------------------- filing documents and news


def test_handbook_age_sentence_lands_on_the_customer_card_and_nowhere_else():
    book, index = CardBook(), make_index()
    notes = book.file_text(HANDBOOK, "handbook", MAR31, "DOC-001", index)
    assert [n.card for n in notes] == ["customer:anatolia steel"]
    assert book.cards() == ["customer:anatolia steel"]
    note = notes[0]
    assert (note.note_id, note.text, note.source, note.start, note.until, note.origin) == (
        "customer:anatolia steel#1", AGE, "handbook", MAR31, None, "DOC-001")  # fmt: skip
    assert len(book.unfiled) == 5  # the title line and four sentences that name nothing
    # the handbook comes a second time, as a document: nothing is stored twice
    assert book.file_text(HANDBOOK, "handbook", MAR31, "DOC-001", index) == []
    assert len(book.notes_on("customer:anatolia steel")) == 1 and len(book.unfiled) == 5


def test_news_lands_on_the_port_card():
    book = CardBook()
    notes = book.file_text(CLOSED + " Owners advised to avoid calls.", "news", OCT2, "NEWS-0067", make_index())
    assert [(n.card, n.text) for n in notes] == [("port:EGALY", CLOSED)]
    assert book.view("port:EGALY", T0).display == "Alexandria"


def test_ship_sentence_with_a_customer_goes_on_the_customer_card_only():
    book, index = CardBook(), make_index()
    book.file_text("Anatolia Steel had cargo claims with Nordic Crest.", "memo", OCT2, "DOC-9", index)
    assert book.cards() == ["customer:anatolia steel"]
    book.file_text("Nordic Crest leaves our fleet today.", "memo", OCT2, "DOC-10", index)
    assert book.cards() == ["customer:anatolia steel", "ship:AB-01"]
    # a sentence with a customer and a port goes on both
    book.file_text("Parana Grains now loads at Alexandria.", "memo", OCT2, "DOC-11", index)
    assert book.cards() == ["customer:anatolia steel", PARANA, "port:EGALY", "ship:AB-01"]


def test_refile_after_a_new_name():
    book, index = CardBook(), make_index()
    assert book.file_text("Baltic Dawn joins our fleet today.", "onboarding", OCT2, "DOC-003", index) == []
    assert [u["text"] for u in book.unfiled] == ["Baltic Dawn joins our fleet today."]
    assert book.refile(index) == []  # still unknown
    assert index.add_request(request("REQ-3", table=[quote("LB-01", "Baltic Dawn")])) is True
    notes = book.refile(index)
    assert [(n.card, n.start, n.origin) for n in notes] == [("ship:LB-01", OCT2, "DOC-003")]
    assert book.unfiled == []


def test_the_same_sentence_is_stored_once_with_and_without_the_key():
    book = CardBook()
    first = book.add(PARANA, "Parana Grains", SCRUBBER, "operator", T0, origin="REQ-1")
    assert first is not None and first.note_id == PARANA + "#1"
    assert book.add(PARANA, "Parana Grains", SCRUBBER, "operator", T0 + timedelta(days=1), origin="REQ-2") is None
    assert book.add(PARANA, "Parana Grains", "They do not accept ships with a scrubber.", "operator", T0) is None
    assert [n.note_id for n in book.notes_on(PARANA)] == [PARANA + "#1"]
    # the same words on another card are a different note
    assert book.add(HOUSE, "", "They do not accept ships with a scrubber.", "operator", T0) is not None


# ---------------------------------------------------------------- operator corrections (the key way)


def test_plan_correction_files_by_the_key_and_changes_nothing():
    book, index = CardBook(), make_index()
    req = request("REQ-7", "Parana Grains", table=[quote("AB-02", "Silver Crest"), quote("AB-01", label="B")])
    before = json.dumps(book.to_json(), sort_keys=True)
    filings = book.plan_correction(req, feedback(SCRUBBER + " Take Nordic Crest.", "REQ-7"), index)
    assert filings == [Filing("REQ-7", SCRUBBER, PARANA, "Parana Grains", T0, "key", None)]
    assert json.dumps(book.to_json(), sort_keys=True) == before and book.events() == []  # nothing changed
    assert book.cards() == []  # so nothing is on Nordic Crest's card either

    notes = book.apply_filings(filings)
    assert [(n.card, n.text, n.source, n.start, n.origin) for n in notes] == [(PARANA, SCRUBBER, "operator", T0, "REQ-7")]
    assert book.cards() == [PARANA] and book.notes_on("ship:AB-01") == []
    assert book.apply_filings(filings) == []  # the same sentence again: stored once


def test_plan_correction_without_a_rule():
    book, index, req = CardBook(), make_index(), request()
    assert book.plan_correction(req, feedback("No ship for this one."), index) == []
    assert book.plan_correction(req, feedback("We can do this one with Nordic Crest."), index) == []
    assert book.plan_correction(req, feedback("Nordic Crest earns more. Go with Nordic Crest."), index) == []
    assert book.plan_correction(req, feedback(SCRUBBER, accepted=True), index) == []  # accepted: never filed
    # a plain sentence has no key, so the key way puts it on no card
    plain = book.plan_correction(req, feedback("They do not accept ships with a scrubber. Take Nordic Crest."), index)
    assert [(f.sentence, f.card, f.display, f.way) for f in plain] == [
        ("They do not accept ships with a scrubber.", "", "", "key")]  # fmt: skip
    assert book.apply_filings(plain) == [] and book.cards() == []


def test_plan_correction_port_and_house_keys():
    book, index = CardBook(), make_index()
    req = request(load="EGALY")
    msg = ("Port rule for Alexandria: the port is closed, we do not quote there. "
           "House rule: we do not ballast more than 4,500 nm. No ship for this one.")  # fmt: skip
    filings = book.plan_correction(req, feedback(msg), index)
    assert [(f.card, f.display) for f in filings] == [("port:EGALY", "Alexandria"), (HOUSE, "House rules")]
    unknown = book.plan_correction(req, feedback("Port rule for Atlantis: the port is closed."), index)
    assert [f.card for f in unknown] == [""]  # a port nobody knows goes on no card
    assert filings[0].to_dict()["at"] == "2026-10-09T08:00:00+00:00"


def test_is_repeat_for_the_same_sentence_and_for_a_marked_card():
    book = CardBook()
    filing = Filing("REQ-8", SCRUBBER, PARANA, "Parana Grains", T0, "key")
    assert book.is_repeat(filing) is False
    book.apply_filings([filing])
    later = Filing("REQ-9", "They do not accept ships with a scrubber.", PARANA, "Parana Grains",
                   T0 + timedelta(days=3), "model", 0.9)  # fmt: skip
    assert book.is_repeat(later) is True
    assert book.is_repeat(Filing("REQ-9", "They do not take Silver Crest.", PARANA, "", T0, "key")) is False
    assert book.is_repeat(Filing("REQ-9", SCRUBBER, "", "", T0, "key")) is False  # no card

    marked = CardBook()  # R3 and R5: no note is kept, only the mark
    marked.mark(HOUSE, "", T0)
    house = "House rule: we do not ballast more than 4,500 nm."
    assert marked.is_repeat(Filing("REQ-9", house, HOUSE, "House rules", T0 + timedelta(days=1), "key")) is True
    assert marked.is_repeat(Filing("REQ-9", house, HOUSE, "House rules", T0 - timedelta(days=1), "key")) is False


def test_file_history_files_each_old_note_the_key_way_dated_at_its_email():
    book, index = CardBook(), make_index()
    apr = datetime(2026, 4, 14, 9, tzinfo=UTC)
    both = ("House rule: we do not ballast more than 4,500 nm. Customer rule for Anatolia Steel: they only take "
            "ships of 15 years or younger. No ship for this one.")  # fmt: skip
    old = [
        HistoryRecord(request=request("H-1", at=apr), chosen=NO_SHIP, operator_note=both),
        HistoryRecord(request=request("H-2", at=apr + timedelta(days=1)), chosen="AB-02",
                      operator_note="Too far to ballast, took the closer ship."),  # no key: on no card
        HistoryRecord(request=request("H-3", "Parana Grains", at=apr), chosen="AB-01"),  # no note
    ]  # fmt: skip
    notes = book.file_history(old, index)
    assert [(n.card, n.text, n.source, n.start, n.origin) for n in notes] == [
        (HOUSE, "House rule: we do not ballast more than 4,500 nm.", "history", apr, "H-1"),
        ("customer:anatolia steel", "Customer rule for Anatolia Steel: they only take ships of 15 years or younger.",
         "history", apr, "H-1"),
    ]  # fmt: skip
    assert book.cards() == ["customer:anatolia steel", HOUSE] and book.marks() == {} and book.unfiled == []
    assert book.file_history(old, index) == []  # the same sentence on the same card is stored once
    again = Filing("REQ-9", "House rule: we do not ballast more than 4,500 nm.", HOUSE, "House rules", T0, "key")
    assert book.is_repeat(again) is True  # a later mistake on it is a repeat: the operator said it in an old email


def test_file_history_takes_the_old_emails_in_time_order():
    """The later email comes first in the list. Without the time order the rule would be stored twice: the note of
    17 Apr cannot be read on 14 Apr, so it would not count as "already there"."""
    book, index = CardBook(), make_index()
    apr = datetime(2026, 4, 14, 9, tzinfo=UTC)
    said = "House rule: we do not ballast more than 4,500 nm. No ship for this one."
    late = HistoryRecord(request=request("H-2", at=apr + timedelta(days=3)), chosen=NO_SHIP, operator_note=said)
    early = HistoryRecord(request=request("H-1", at=apr), chosen=NO_SHIP, operator_note=said)
    notes = book.file_history([late, early], index)
    assert [(n.card, n.start, n.origin) for n in notes] == [(HOUSE, apr, "H-1")]
    assert len(book.view(HOUSE, apr + timedelta(days=5)).notes) == 1


# ---------------------------------------------------------------- reading


def test_visibility_by_start_and_until():
    note = Note("house#1", HOUSE, "x", "note", OCT2, NOV5, "n1")
    assert not note.visible(OCT2 - timedelta(seconds=1))
    assert note.visible(OCT2) and note.visible(NOV5 - timedelta(seconds=1))
    assert not note.visible(NOV5)  # the end is not included
    assert Note.from_dict(note.to_dict()) == note
    book = CardBook()
    book.add("port:EGALY", "Alexandria", CLOSED, "news", OCT2, origin="NEWS-0067")
    book.add("port:EGALY", "Alexandria", "Alexandria reopens to commercial traffic.", "news", NOV5, origin="NEWS-0076")
    assert book.view("port:EGALY", OCT2 - timedelta(days=1)).empty
    assert [n.origin for n in book.view("port:EGALY", T0).notes] == ["NEWS-0067"]
    assert [n.origin for n in book.view("port:EGALY", NOV5).notes] == ["NEWS-0067", "NEWS-0076"]  # oldest first


def test_q1_and_q2_cards_drop_empty_cards():
    book = CardBook()
    ship = quote("AB-01", "Nordic Crest")
    req = request("REQ-1", "Parana Grains", load="EGALY", discharge=("TRALI", "EGALY"), table=[ship])
    assert book.q1_cards(req) == [] and book.q2_cards(req, ship) == []
    book.add("port:EGALY", "", CLOSED, "news", OCT2)
    book.add(PARANA, "", SCRUBBER, "operator", OCT2)
    book.add(HOUSE, "", "House rule: we do not ballast more than 4,500 nm.", "operator", OCT2)
    book.add("ship:AB-01", "", "Nordic Crest is in dry dock.", "memo", OCT2)
    book.add("ship:AB-02", "", "Silver Crest is in dry dock.", "memo", OCT2)
    q1 = book.q1_cards(req)
    assert [(v.key, v.display) for v in q1] == [(PARANA, "Parana Grains"), ("port:EGALY", "Alexandria")]
    q2 = book.q2_cards(req, ship)
    assert [(v.key, v.display) for v in q2] == [(PARANA, "Parana Grains"), ("ship:AB-01", "Nordic Crest"),
                                                (HOUSE, "House rules")]  # fmt: skip
    early = request("REQ-0", "Parana Grains", load="EGALY", table=[ship], at=OCT2 - timedelta(days=1))
    assert book.q1_cards(early) == [] and book.q2_cards(early, ship) == []  # the notes are not there yet


def test_render_card():
    book = CardBook()
    book.add("customer:anatolia steel", "Anatolia Steel", AGE, "handbook", MAR31)
    book.add("customer:anatolia steel", "Anatolia Steel", "They  do not take\nSilver Crest.", "operator", T0)
    assert render_card(book.view("customer:anatolia steel", T0)) == (
        "Customer card, Anatolia Steel:\n"
        "- 31 Mar, handbook: " + AGE + "\n"
        "- 9 Oct, operator: They do not take Silver Crest."
    )
    port = CardView.made_up("port", "Zzport", [("Zzport is closed.", "news", OCT2)])
    assert (port.key, port.notes[0].note_id) == ("port:zzport", "port:zzport#1")
    assert render_card(port) == "Port card, Zzport:\n- 2 Oct, news: Zzport is closed."
    ship = CardView.made_up("ship", "Zz Star", [("Zz Star is in dry dock.", "memo", OCT2)])
    assert render_card(ship).splitlines()[0] == "Ship card, Zz Star:"
    house = CardView.made_up("house", "House rules", [("We do not ballast more than 3,000 nm.", "operator", OCT2)])
    assert render_card(house) == "House rules:\n- 2 Oct, operator: We do not ballast more than 3,000 nm."
    assert render_card(book.view("customer:nobody", T0)) == ""  # an empty card is left out


# ---------------------------------------------------------------- the trained-card mark (D0)


def test_a_marked_card_with_no_notes_is_asked_with_its_title_only():
    book = CardBook()
    ship = quote("AB-01", "Nordic Crest")
    req = request("REQ-1", "Parana Grains", table=[ship])
    assert book.mark(PARANA, "Parana Grains", T0 - timedelta(days=1)) is True
    assert book.mark(PARANA, "Parana Grains", T0) is False  # already marked; the earliest start is kept
    assert book.marks() == {PARANA: T0 - timedelta(days=1)}
    view = book.view(PARANA, T0)
    assert view.marked and view.notes == () and not view.empty
    assert render_card(view) == "Customer card, Parana Grains:"
    assert [v.key for v in book.q1_cards(req)] == [PARANA]
    assert [v.key for v in book.q2_cards(req, ship)] == [PARANA]
    # not visible before its start
    before = request("REQ-0", "Parana Grains", table=[ship], at=T0 - timedelta(days=2))
    assert book.view(PARANA, before.received_at).empty
    assert book.q1_cards(before) == [] and book.q2_cards(before, ship) == []
    # house and port marks work the same way
    book.mark(HOUSE, "", T0)
    assert render_card(book.view(HOUSE, T0)) == "House rules:"
    assert [v.key for v in book.q2_cards(req, ship)] == [PARANA, HOUSE]


def test_an_earlier_mark_replaces_a_later_one():
    book = CardBook()
    book.mark(HOUSE, "", T0)
    assert book.mark(HOUSE, "", T0 - timedelta(days=3)) is False
    assert book.marks() == {HOUSE: T0 - timedelta(days=3)}


def test_the_mark_survives_json_and_dropping_operator_notes():
    book = CardBook()
    book.add(PARANA, "Parana Grains", SCRUBBER, "operator", T0, origin="REQ-1")
    book.add(PARANA, "Parana Grains", "Parana Grains pays on time.", "memo", OCT2, origin="DOC-7")
    book.mark(PARANA, "Parana Grains", T0)
    again = CardBook.from_json(json.loads(json.dumps(book.to_json())))
    assert again.marks() == {PARANA: T0} and again.to_json() == book.to_json()
    gone = again.drop_source("operator")
    assert [n.text for n in gone] == [SCRUBBER]
    view = again.view(PARANA, T0)
    assert view.marked and [n.source for n in view.notes] == ["memo"]
    again.drop_source("memo")
    left = again.view(PARANA, T0)
    assert left.marked and not left.empty and render_card(left) == "Customer card, Parana Grains:"


def test_without_notes_is_the_closed_book_shape():
    view = CardView.made_up("customer", "Zz Mills", [("They only take ships of 12 years or younger.", "operator", OCT2)])
    closed = view.without_notes()
    assert (closed.key, closed.display, closed.notes, closed.marked, closed.empty) == (
        "customer:zz mills", "Zz Mills", (), True, False)  # fmt: skip
    assert render_card(closed) == "Customer card, Zz Mills:"
    assert CardView.made_up("customer", "Zz Mills", [], marked=True) == closed
    assert CardView.made_up("customer", "Zz Mills", []).empty


# ---------------------------------------------------------------- weekly training helpers


def test_changed_cards_counts_news_and_operator_notes():
    book = CardBook()
    week = datetime(2026, 10, 5, tzinfo=UTC)
    book.add("customer:anatolia steel", "", AGE, "handbook", MAR31)  # long before the week
    book.add("port:EGALY", "", CLOSED, "news", week)  # the first moment counts
    book.add(PARANA, "", SCRUBBER, "operator", T0)
    book.add(HOUSE, "", "House rule: x.", "operator", week + timedelta(days=7))  # the end is not included
    assert book.changed_cards(week, week + timedelta(days=7)) == [PARANA, "port:EGALY"]
    book.mark("ship:AB-01", "", T0)  # a mark is not a change
    assert book.changed_cards(week, week + timedelta(days=7)) == [PARANA, "port:EGALY"]


def test_has_known_end():
    book = CardBook()
    assert book.has_known_end("port:EGALY", T0) is True  # every port card: a closure ends
    book.add(PARANA, "", SCRUBBER, "operator", OCT2)
    assert book.has_known_end(PARANA, T0) is False
    book.add(PARANA, "", "Parana Grains reopens its account in December.", "memo", NOV5)
    assert book.has_known_end(PARANA, T0) is False  # that note is not visible yet
    assert book.has_known_end(PARANA, NOV5) is True
    book.add(HOUSE, "", "No night berthing.", "note", OCT2, until=NOV5)
    assert book.has_known_end(HOUSE, T0) is True and book.has_known_end(HOUSE, NOV5) is False
    book.add("ship:AB-01", "", "Nordic Crest is temporarily off hire.", "memo", OCT2)
    assert book.has_known_end("ship:AB-01", T0) is True


def test_hand_notes_go_by_scope():
    book, index = CardBook(), make_index()
    notes = [
        hand("alexandria-closed", "Alexandria (EGALY) is closed.", ports=["alexandria", "egaly"], until=NOV5),
        hand("parana-no-scrubber", "Parana Grains does not take scrubber ships.", customers=["parana grains"]),
        hand("crest", "Nordic Crest is slow.", ships=["nordic crest"]),
        hand("ballast-limit", "We do not ballast a ship more than 4,500 nm."),
    ]
    filed = book.file_hand_notes(notes, index, always=["ballast-limit"])
    assert [(n.card, n.source, n.origin) for n in filed] == [
        ("port:EGALY", "note", "alexandria-closed"),  # the name and the LOCODE are one card
        (PARANA, "note", "parana-no-scrubber"),
        ("ship:AB-01", "note", "crest"),
        (HOUSE, "note", "ballast-limit"),
    ]
    assert filed[0].until == NOV5 and filed[1].start == OCT2
    assert filed[3].start == LONG_AGO == datetime(1, 1, 1, tzinfo=UTC)
    assert book.view(HOUSE, MAR31).notes and book.view(PARANA, MAR31).empty  # only "always" notes show in March
    assert book.view(PARANA, T0).display == "Parana Grains"


# ---------------------------------------------------------------- removing, copying, logging, files


def test_remove_drop_source_and_events():
    book = CardBook()
    a = book.add(PARANA, "Parana Grains", SCRUBBER, "operator", T0, origin="REQ-1")
    b = book.add(PARANA, "Parana Grains", "Parana Grains pays on time.", "memo", OCT2, origin="DOC-7")
    book.mark(PARANA, "Parana Grains", T0)
    events = book.events()
    assert [e["op"] for e in events] == ["add", "add", "mark"]
    assert events[0]["entry"] == a.to_dict() and events[2]["entry"] == {"card": PARANA, "start": T0.isoformat()}
    assert book.events() == []  # drained
    assert book.remove([b.note_id, "nothing#9"]) == [b]
    assert [(e["op"], e["entry"]["note_id"]) for e in book.events()] == [("retire", b.note_id)]
    # a removed number is not used again
    c = book.add(PARANA, "Parana Grains", "Parana Grains pays on time.", "memo", OCT2)
    assert c.note_id == PARANA + "#3"


def test_copy_is_independent():
    book = CardBook()
    book.add(PARANA, "Parana Grains", SCRUBBER, "operator", T0)
    book.file_text("Nothing is named here.", "news", OCT2, "NEWS-1", NameIndex())
    twin = book.copy()
    assert twin.to_json() == book.to_json() and twin.events() == []  # the copy has an empty event queue
    twin.add(HOUSE, "", "House rule: x.", "operator", T0)
    twin.mark(PARANA, "", T0)
    twin.drop_source("operator")
    twin.unfiled.clear()
    assert book.cards() == [PARANA] and book.marks() == {} and len(book.notes_on(PARANA)) == 1
    assert len(book.unfiled) == 1
    assert len(book.events()) == 1  # only its own add


def test_write_dir_and_a_note_deleted_by_hand(tmp_path):
    book = CardBook()
    book.add(PARANA, "Parana Grains", SCRUBBER, "operator", datetime(2026, 10, 17, 9, tzinfo=UTC), origin="REQ-01234")
    book.mark(PARANA, "Parana Grains", datetime(2026, 10, 17, 9, tzinfo=UTC))
    book.add("port:EGALY", "Alexandria", "Alexandria (EGALY) is closed.", "note", OCT2, until=NOV5, origin="alexandria-closed")
    book.add("port:EGALY", "Alexandria", CLOSED, "news", OCT2, origin="NEWS-0067")
    book.add(HOUSE, "", "House rule: we do not ballast more than 4,500 nm.", "operator", T0, origin="REQ-2")
    book.add("ship:AB-01", "Nordic Crest", "Nordic Crest is in dry dock.", "memo", OCT2, origin="DOC-9")
    book.mark("customer:maghreb milling", "Maghreb Milling", T0)  # a mark alone also gets a file
    out = tmp_path / "cards" / "week02"
    book.write_dir(out)
    assert sorted(str(p.relative_to(out)) for p in out.rglob("*") if p.is_file()) == [
        "cards.json", "customer/maghreb-milling.txt", "customer/parana-grains.txt", "house.txt", "port/EGALY.txt",
        "ship/AB-01.txt"]  # fmt: skip
    assert (out / "customer" / "parana-grains.txt").read_text() == (
        "# customer card: Parana Grains\n"
        "# trained since 2026-10-17\n"
        "2026-10-17 | operator | REQ-01234 | " + SCRUBBER + "\n"
    )
    assert (out / "port" / "EGALY.txt").read_text() == (
        "# port card: Alexandria\n"
        "2026-10-02 | note | alexandria-closed | until 2026-11-05 | Alexandria (EGALY) is closed.\n"
        "2026-10-02 | news | NEWS-0067 | " + CLOSED + "\n"
    )
    assert (out / "customer" / "maghreb-milling.txt").read_text() == (
        "# customer card: Maghreb Milling\n# trained since 2026-10-09\n")  # fmt: skip
    assert (out / "house.txt").read_text().splitlines()[0] == "# house card: House rules"

    data = json.loads((out / "cards.json").read_text())
    assert set(data) == {"notes", "unfiled", "marks", "display", "count"}
    assert CardBook.from_json(data).to_json() == book.to_json()
    # take a wrong note out by hand: delete its entry in cards.json
    data["notes"] = [n for n in data["notes"] if n["origin"] != "REQ-01234"]
    edited = CardBook.from_json(data)
    assert edited.notes_on(PARANA) == [] and edited.view(PARANA, NOV5).marked
    assert edited.view(PARANA, NOV5).display == "Parana Grains"
    assert edited.add(PARANA, "", "new", "operator", NOV5).note_id == PARANA + "#2"  # "#1" is never used again
    del data["count"]  # a file from before the counters were saved: the highest note number left is used
    assert CardBook.from_json(data).add(PARANA, "", "new", "operator", NOV5).note_id == PARANA + "#1"


# ---------------------------------------------------------------- bugs found by the review


def test_a_copy_that_cannot_be_read_does_not_block_the_sentence():
    rule = "Parana Grains does not take scrubber ships."
    oct10, oct16, oct17, oct20 = (datetime(2026, 10, d, tzinfo=UTC) for d in (10, 16, 17, 20))
    # (a) the hand note ended on 10 Oct; the operator says the same rule on 20 Oct: it is stored
    book = CardBook()
    book.file_hand_notes([hand("h", rule, customers=["parana grains"], until=oct10)], make_index())
    filing = Filing("REQ-9", rule, PARANA, "Parana Grains", oct20, "key")
    assert not book.is_repeat(filing)
    assert len(book.apply_filings([filing])) == 1
    assert [n.source for n in book.view(PARANA, oct20 + timedelta(days=1)).notes] == ["operator"]
    # (b) the hand note starts on 17 Oct; the operator says the rule on 16 Oct: it is stored and shows on 16 Oct
    book = CardBook()
    book.file_hand_notes([hand("h", rule, customers=["parana grains"], start=oct17)], make_index())
    assert book.add(PARANA, "Parana Grains", rule, "operator", oct16) is not None
    assert [n.source for n in book.view(PARANA, oct16).notes] == ["operator"]


def test_a_port_that_closes_a_second_time_with_the_same_words():
    book, port = CardBook(), "port:EGALY"
    days = [datetime(2026, 10, d, tzinfo=UTC) for d in (2, 3, 9, 20, 21)]
    reopens = "Alexandria reopens to commercial traffic."
    assert book.add(port, "Alexandria", CLOSED, "news", days[0]) is not None
    assert book.add(port, "Alexandria", CLOSED, "news", days[1]) is None  # still the newest note: stored once
    assert book.add(port, "Alexandria", reopens, "news", days[2]) is not None
    assert book.add(port, "Alexandria", CLOSED, "news", days[3]) is not None  # closed again: the card must say so
    assert book.add(port, "Alexandria", CLOSED, "news", days[4]) is None
    assert [n.text for n in book.view(port, days[4]).notes] == [CLOSED, reopens, CLOSED]
    # filler news is not a state: it is stored once, also with other notes in between
    filler = "Bunker prices broadly stable in Alexandria."
    assert book.add(port, "Alexandria", filler, "news", days[3]) is not None
    assert book.add(port, "Alexandria", "Congestion eases at Alexandria.", "news", days[4]) is not None
    assert book.add(port, "Alexandria", filler, "news", days[4] + timedelta(days=1)) is None


PORT_CLOSED = "Port rule for Alexandria: the port is closed, we do not quote there."
PORT_OPEN = "Port rule for Alexandria: the port has reopened."  # the operator's words (sim-ext/operator_sim.py)


def test_the_operator_s_reopened_port_ends_its_closed_note():
    """PLAN_CENTRAL.md change 4. The operator's two port sentences, filed the key way (as learn files them in R2
    and R4). After the reopening the card ends with it, so the closed note is no longer the newest word on open or
    closed: a careful reader takes the request again. When the port closes once more, and opens once more, each
    sentence is stored again (a state sentence, see CardBook.add), so the card always ends with the state of now."""
    book, index, port = CardBook(), make_index(), "port:EGALY"
    oct7, nov5, nov9, nov20, nov25 = (datetime(2026, m, d, 9, tzinfo=UTC)
                                      for m, d in ((10, 7), (11, 5), (11, 9), (11, 20), (11, 25)))  # fmt: skip
    reader = ReadingFake()

    def correct(at: datetime, message: str, right: str) -> list[Filing]:
        req = request(f"REQ-{at:%m%d}", "Parana Grains", load="EGALY", at=at)
        filings = book.plan_correction(req, feedback(message, req.request_id, correct=right), index)
        book.apply_filings(filings)
        return filings

    def may_take(at: datetime) -> float:  # P(yes) of question 1 for a cargo from Alexandria
        req = request("REQ-X", "Parana Grains", load="EGALY", at=at)
        return p_yes(reader, q1_prompt(request_view(req), book.q1_cards(req)))

    assert [(f.card, f.sentence) for f in correct(oct7, PORT_CLOSED, NO_SHIP)] == [(port, PORT_CLOSED)]
    assert may_take(oct7 + timedelta(hours=1)) == 0.05
    # "We can do this one with ..." carries no rule: only the port sentence is filed, on the Alexandria card
    reopened = correct(nov5, f"{PORT_OPEN} We can do this one with Nordic Crest.", "AB-01")
    assert [(f.card, f.display, f.sentence) for f in reopened] == [(port, "Alexandria", PORT_OPEN)]
    assert [(n.text, n.source) for n in book.view(port, nov9).notes] == [(PORT_CLOSED, "operator"),
                                                                       (PORT_OPEN, "operator")]  # fmt: skip
    assert may_take(nov9) == 0.95  # the closed note is no longer in force
    assert may_take(nov5 - timedelta(hours=1)) == 0.05  # read as of an earlier date, the port was still closed
    assert book.apply_filings(reopened) == []  # said twice in a row: stored once
    correct(nov20, PORT_CLOSED, NO_SHIP)  # closed once more
    correct(nov25, f"{PORT_OPEN} We can do this one with Nordic Crest.", "AB-01")  # and open once more
    assert [n.text for n in book.view(port, nov20).notes] == [PORT_CLOSED, PORT_OPEN, PORT_CLOSED]
    assert may_take(nov20 + timedelta(hours=1)) == 0.05
    assert [n.text for n in book.view(port, nov25).notes] == [PORT_CLOSED, PORT_OPEN, PORT_CLOSED, PORT_OPEN]
    assert may_take(nov25 + timedelta(hours=1)) == 0.95


def test_hand_notes_filed_before_the_names_are_known():
    book = CardBook()
    notes = [
        hand("p-name", "Alexandria is closed.", ports=["alexandria"]),
        hand("p-code", "EGALY is closed for bulk.", ports=["EGALY"]),
        hand("s", "Nordic Crest is slow.", ships=["nordic crest"]),
        hand("c", "Parana Grains does not take scrubber ships.", customers=["parana grains"]),
    ]
    filed = book.file_hand_notes(notes, NameIndex())
    assert [n.origin for n in filed] == ["p-code", "c"]
    # the two scopes that could not be found are written down, not dropped without a word
    assert book.unresolved == [{"id": "p-name", "kind": "port", "scope": "alexandria"},
                               {"id": "s", "kind": "ship", "scope": "nordic crest"}]  # fmt: skip
    assert book.view("port:EGALY", T0).display == "EGALY"  # no name yet: the key
    # the first request brings the real names; from then on view() shows the same title as the live prompt
    req = request("REQ-2", "Parana Grains", load="EGALY")
    assert [v.display for v in book.q1_cards(req)] == ["Parana Grains", "Alexandria"]
    assert book.view("port:EGALY", T0).display == "Alexandria"
    assert render_card(book.view(PARANA, T0)).splitlines()[0] == "Customer card, Parana Grains:"
    assert book.copy().view("port:EGALY", T0).display == "Alexandria"
    # a mark set without a name, and a note filed with the LOCODE as name, also take the real name later
    book = CardBook()
    book.mark(PARANA, "", T0)
    book.add("port:TRALI", "TRALI", "Aliaga: berth 2 under repair.", "news", OCT2)
    book.mark(PARANA, "Parana Grains", T0)
    book.add("port:TRALI", "Aliaga", "Aliaga: berth 2 open again.", "news", T0)
    assert book.view(PARANA, T0).display == "Parana Grains" and book.view("port:TRALI", T0).display == "Aliaga"
    # a name that was given is never replaced by another one
    book.add("port:TRALI", "Aliaga Port", "Aliaga: pilots on strike.", "news", T0)
    assert book.view("port:TRALI", T0).display == "Aliaga"


def test_a_note_number_is_not_reused_after_copy_or_json():
    book = CardBook()
    book.add(PARANA, "Parana Grains", SCRUBBER, "operator", T0)
    second = book.add(PARANA, "Parana Grains", "Parana Grains pays on time.", "memo", OCT2)
    book.remove([second.note_id])
    twin = book.copy()
    again = CardBook.from_json(json.loads(json.dumps(book.to_json())))
    for b in (book, twin, again):
        assert b.add(PARANA, "", "A new sentence.", "operator", T0).note_id == PARANA + "#3"
