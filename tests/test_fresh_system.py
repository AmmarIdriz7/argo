"""The fresh system (src/argo/fresh/system.py): skip rule, marks, the switches R1 to R5, learn, end_week,
starting from a cards.json, the dry-run switch, and a 2-week run through the real harness. No model is loaded:
every test uses FakeScoreModel or ReadingFake.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from argo.config import REPO, load_config
from argo.fresh import weekly
from argo.fresh.cards import HOUSE
from argo.fresh.questions import FakeScoreModel, ReadingFake
from argo.fresh.system import (
    FRESH_SYSTEMS,
    PRESETS,
    FreshSystem,
    fake_trainer,
    fresh_config,
    make_fresh_system,
    make_trainer,
)
from argo.schemas import NO_SHIP, Day, Document, HistoryRecord, NewsItem
from fresh_helpers import T0, assert_no_money, feedback, quote, request

MAR31 = datetime(2026, 3, 31, tzinfo=UTC)
OCT2 = datetime(2026, 10, 2, tzinfo=UTC)
AGE = "Anatolia Steel only accepts ships of 15 years or younger."
CLOSED = "Alexandria: port closed to commercial traffic."
PARANA = "customer:parana grains"
SCRUBBER_RULE = "Customer rule for Parana Grains: they do not accept ships with a scrubber."
HAS_WORLD = (REPO / "data/worlds/ext-1/manifest.json").exists()


@pytest.fixture(autouse=True)
def _temp_roots(tmp_path, monkeypatch):
    """Never read the real chosen.json, never write a real run folder, never be in dry-run mode by accident."""
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.delenv("ARGO_FRESH_FAKE", raising=False)


def cfg(**fresh) -> dict:
    return {"fresh": {"model": "test-model", **fresh}, "brain": {"rank": 8}, "seeds": {"global": 7}}


def old():
    return quote("AB-01", "Nordic Crest", build_year=2005, scrubber=True)  # 21 years old, scrubber


def young():
    return quote("AB-02", "Silver Crest", build_year=2015, label="B")  # 11 years old, no scrubber


def two_ships(request_id="REQ-1", customer="Anatolia Steel", **kw):
    return request(request_id, customer, table=[old(), young()], **kw)


def stub_week_trainer(calls: list, adapter: str | None = "new-adapter", error: str | None = None):
    def train_week(week, system, run_dir, wc, trainer):
        calls.append((week, len(system.week_frames), len(system.week_records)))
        event = {"week": week, "examples": 3, "seconds": 1.5, "adapter": adapter or system.adapter}
        return event | ({"error": error} if error else {})

    return train_week


def make(name="F-R2", model=None, run_dir: Path | None = None, week_trainer=None,
         history: list[HistoryRecord] | None = None, **fresh) -> FreshSystem:  # fmt: skip
    """A started system: the handbook has the age rule, the news has the closed port, the history knows the
    names of two customers and two ships (or the given old emails)."""
    system = FreshSystem(name, PRESETS[name], fresh_config(cfg(**fresh)), score_model=model or ReadingFake(),
                         trainer=fake_trainer, week_trainer=week_trainer)  # fmt: skip
    if run_dir is not None:
        system.set_run_dir(run_dir)
    if history is None:
        history = [HistoryRecord(request=two_ships("H-1", at=MAR31), chosen="AB-02"),
                   HistoryRecord(request=two_ships("H-2", "Parana Grains", at=MAR31), chosen="AB-01")]  # fmt: skip
    docs = [Document(doc_id="DOC-1", available_at=MAR31, kind="handbook", title="Handbook", text=AGE)]
    system.start(AGE, history, docs, [NewsItem(news_id="NEWS-1", available_at=OCT2, text=CLOSED)])
    system.cards.events()
    return system


def lines(run_dir: Path, name: str = "questions.jsonl") -> list[dict]:
    path = run_dir / name
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


# ---------------------------------------------------------------- start


def test_presets_and_names():
    assert FRESH_SYSTEMS == ("F-R1", "F-R2", "F-R3", "F-R4", "F-R5", "F-GIVEN", "F-S2", "F-R6", "F-R8", "F-R9")
    assert PRESETS["F-R4"].corrections_on_cards and PRESETS["F-R4"].weekly_train and PRESETS["F-R4"].replay
    assert PRESETS["F-R5"].weekly_train and not PRESETS["F-R5"].replay and not PRESETS["F-R5"].corrections_on_cards
    assert PRESETS["F-S2"].solution == 2 and PRESETS["F-GIVEN"].hand_notes


def test_start_files_handbook_once_and_news_on_the_port_card(tmp_path):
    s = make(run_dir=tmp_path)
    notes = s.cards.notes_on("customer:anatolia steel")
    assert [(n.text, n.source) for n in notes] == [(AGE, "handbook")]  # the handbook comes twice, stored once
    assert [n.text for n in s.cards.notes_on("port:EGALY")] == [CLOSED]
    assert list(s.history_by_customer) == ["anatolia steel", "parana grains"]
    assert (tmp_path / "cards/week00/cards.json").exists()
    assert (tmp_path / "cards/week00/customer/anatolia-steel.txt").exists()
    info = json.loads((tmp_path / "fresh.json").read_text())
    assert info["switches"]["corrections_on_cards"] is True and info["adapter"] is None
    assert info["adapter_from"] == "config" and info["thresholds"] == {"q1": 0.5, "q2": 0.5}


def test_begin_day_sets_the_week_and_never_reads_probes():
    s = make()
    probe = request("EXAM-1", "Secret Customer")
    stream = two_ships("REQ-1", "Baltic Timber")
    s.begin_day(Day(date=date(2026, 10, 9), week=2, news=[], documents=[], requests=[stream], probes=[probe]))
    assert s.week_start == datetime(2026, 10, 9, tzinfo=UTC)
    assert s.week_frames == [stream]
    assert "baltic timber" in s.index.customers and "secret customer" not in s.index.customers
    s.begin_day(Day(date=date(2026, 10, 9), week=2, documents=[], requests=[], probes=[],
                    news=[NewsItem(news_id="NEWS-2", available_at=T0, text="Baltic Timber pays late.")]))  # fmt: skip
    assert [n.text for n in s.cards.notes_on("customer:baltic timber")] == ["Baltic Timber pays late."]
    assert s.week_frames == [stream]  # a second call on the same day adds no frame


# ---------------------------------------------------------------- decide: skip rule and ranking


def test_no_card_no_question(tmp_path):
    model = FakeScoreModel(default=0.0)  # would say "no" to everything, but it is never asked
    s = make(model=model, run_dir=tmp_path)
    d = s.decide(two_ships(customer="Baltic Timber"))
    assert d.ranking == ["AB-01", "AB-02", NO_SHIP] and d.system == "F-R2"
    assert model.prompts == []
    log = lines(tmp_path)
    assert [(x["q"], x["asked"], x["answer"], x["p_yes"]) for x in log] == [("q1", False, "yes", None),
                                                                            ("q2", False, "yes", None)]  # fmt: skip
    assert log[1]["vessel_id"] == "AB-01" and log[0]["call"] == 1


def test_q1_says_no_for_a_closed_port(tmp_path):
    s = make(run_dir=tmp_path)
    d = s.decide(two_ships(customer="Baltic Timber", discharge=("EGALY",)))
    assert d.ranking == [NO_SHIP, "AB-01", "AB-02"]
    q1 = lines(tmp_path)[0]
    assert q1["asked"] and q1["answer"] == "no" and q1["cards"] == ["port:EGALY"] and q1["p_yes"] == 0.05
    assert q1["note_ids"] == ["port:EGALY#1"] and s.last_notebook_ids == ["port:EGALY#1"]
    assert len(lines(tmp_path)) == 1  # no Q2 after a "no" on Q1


def test_q2_takes_the_first_ship_with_a_yes(tmp_path):
    s = make(run_dir=tmp_path)
    d = s.decide(two_ships())  # Anatolia Steel: the 21-year-old ship is refused, the 11-year-old one is taken
    assert d.ranking == ["AB-02", "AB-01", NO_SHIP]
    log = lines(tmp_path)
    assert [(x["q"], x["vessel_id"], x["answer"]) for x in log] == [("q1", None, "yes"), ("q2", "AB-01", "no"),
                                                                    ("q2", "AB-02", "yes")]  # fmt: skip
    assert all(x["asked"] and x["tokens"] > 0 and not x["extra"] and "prompt" not in x for x in log)


def test_every_ship_refused_gives_no_ship():
    s = make()
    d = s.decide(request(table=[old(), quote("AB-03", "Grey Heron", build_year=2000, label="B")]))
    assert d.ranking == [NO_SHIP, "AB-01", "AB-03"]


def test_thresholds_decide_how_sure_a_no_must_be():
    model = FakeScoreModel(default=0.3)  # P(no) = 0.7
    assert make(model=model).decide(two_ships()).ranking[0] == NO_SHIP  # line 0.5: Q1 says no
    sure = make(model=model, thresholds={"q1": 0.8, "q2": 0.8})
    assert sure.decide(two_ships()).ranking[0] == "AB-01"  # line 0.8: 0.7 is not sure enough, so "yes"


def test_decide_twice_is_the_same_and_changes_no_card():
    s = make()
    before = json.dumps(s.cards.to_json(), sort_keys=True)
    req = two_ships(customer="Brand New Customer")  # reading a new card must not even keep its title name
    first, again = s.decide(two_ships()), s.decide(two_ships())
    s.decide(req)
    assert first == again
    assert json.dumps(s.cards.to_json(), sort_keys=True) == before
    assert s.cards.events() == [] and s.week_frames == [] and s.week_records == []


def test_log_prompts_writes_the_prompt(tmp_path):
    s = make(run_dir=tmp_path, log_prompts=True)
    s.decide(two_ships())
    q2 = lines(tmp_path)[1]
    assert q2["prompt"].startswith("Customer card, Anatolia Steel:\n- 31 Mar, handbook: " + AGE)
    assert "Ship: Nordic Crest. Size Supramax. Age 21 years: more than 15 years." in q2["prompt"]


# ---------------------------------------------------------------- the trained-card mark (D0)


def test_a_second_try_in_the_same_folder_starts_with_empty_logs(tmp_path):
    """A crashed step is run once more with the same run id: the lines of the dead try must be gone."""
    for _ in range(2):
        s = make("F-R2", FakeScoreModel(default=0.99), run_dir=tmp_path)
        s.decide(two_ships())
        correct(s)
        correct(s, "REQ-2")  # the same sentence on the same card again: a repeat
    assert [x["call"] for x in lines(tmp_path)] == [1, 1, 2, 2, 3, 3]  # three decide calls of ONE try, not of two
    assert len(lines(tmp_path, "filing.jsonl")) == 2 and len(lines(tmp_path, "repeats.jsonl")) == 1


def parana_says_no(prompt: str, cont: str) -> float:
    """A stand-in for trained weights: knows the Parana scrubber rule from the card's title alone."""
    return 0.02 if "Customer card, Parana Grains:" in prompt and "Scrubber fitted" in prompt else 0.98


def test_the_mark_is_used(tmp_path):
    marked = make("F-R3", FakeScoreModel(parana_says_no), run_dir=tmp_path / "marked")
    marked.cards.mark(PARANA, "Parana Grains", T0 - timedelta(days=1))
    req = two_ships(customer="Parana Grains")
    assert marked.decide(req).ranking == ["AB-02", "AB-01", NO_SHIP]  # away from the calculator's ship
    log = lines(tmp_path / "marked")
    assert all(x["asked"] and x["title_only"] == [PARANA] and x["note_ids"] == [] for x in log)
    assert marked.score_model.prompts[1].startswith("Customer card, Parana Grains:\n\nRequest: Parana Grains")

    plain = make("F-R3", FakeScoreModel(parana_says_no), run_dir=tmp_path / "plain")
    assert plain.decide(req).ranking[0] == "AB-01"  # without the mark the same email is not asked
    assert plain.score_model.prompts == [] and not any(x["asked"] for x in lines(tmp_path / "plain"))


def test_a_mark_dated_after_the_email_is_not_shown():
    s = make("F-R3", FakeScoreModel(parana_says_no))
    s.cards.mark(PARANA, "Parana Grains", T0 + timedelta(days=1))
    assert s.decide(two_ships(customer="Parana Grains")).ranking[0] == "AB-01"


# ---------------------------------------------------------------- ask_all_ships (gate B)


def test_ask_all_ships_logs_q2_also_when_q1_says_no(tmp_path):
    s = make("F-GIVEN", FakeScoreModel(default=0.3), run_dir=tmp_path, ask_all_ships=True)
    d = s.decide(two_ships())  # Q1: P(yes) 0.3 at the line 0.5 -> "no"
    assert d.ranking == [NO_SHIP, "AB-01", "AB-02"]
    log = lines(tmp_path)
    assert [(x["q"], x["vessel_id"], x["extra"], x["p_yes"]) for x in log] == [
        ("q1", None, False, 0.3), ("q2", "AB-01", True, 0.3), ("q2", "AB-02", True, 0.3)]  # fmt: skip


def test_ask_all_ships_goes_on_after_the_first_yes(tmp_path):
    s = make("F-GIVEN", run_dir=tmp_path, ask_all_ships=True)
    third = quote("AB-03", "Grey Heron", build_year=2016, label="C")
    d = s.decide(request(table=[old(), young(), third]))
    assert d.ranking == ["AB-02", "AB-01", "AB-03", NO_SHIP]  # the answer stays the first "yes"
    q2 = [x for x in lines(tmp_path) if x["q"] == "q2"]
    assert [(x["vessel_id"], x["answer"], x["extra"]) for x in q2] == [
        ("AB-01", "no", False), ("AB-02", "yes", False), ("AB-03", "yes", True)]  # fmt: skip


# ---------------------------------------------------------------- learn: the five settings


def correct(system: FreshSystem, request_id="REQ-1", message=SCRUBBER_RULE + " Take Silver Crest."):
    req = two_ships(request_id, "Parana Grains")
    system.decide(req)
    system.learn(req, feedback(message, request_id))
    return req


@pytest.mark.parametrize(("name", "on_card", "kept"), [("F-R1", False, False), ("F-R2", True, True),
                                                      ("F-R3", False, True), ("F-R4", True, True),
                                                      ("F-R5", False, True), ("F-GIVEN", False, False)])  # fmt: skip
def test_learn_by_setting(tmp_path, name, on_card, kept):
    s = make(name, run_dir=tmp_path)
    correct(s)
    notes = [(n.text, n.source, n.origin) for n in s.cards.notes_on(PARANA)]
    assert notes == ([(SCRUBBER_RULE, "operator", "REQ-1")] if on_card else [])
    filed = lines(tmp_path, "filing.jsonl")
    if not kept:  # R1 and F-GIVEN: the correction is not used at all
        assert s.week_records == [] and filed == []
        return
    assert filed == [{"request_id": "REQ-1", "week": 1, "sentence": SCRUBBER_RULE, "way": "key", "candidates": [],
                      "chosen": PARANA, "p_yes": None, "repeat": False}]  # fmt: skip
    record = s.week_records[0]
    assert record.proposed == "AB-01" and [f.card for f in record.filings] == [PARANA]
    assert s.cards.marks() == {}  # a mark is set only by weekly training


def test_an_accepted_answer_is_kept_only_for_weekly_training():
    for name, n in (("F-R2", 0), ("F-R4", 1)):
        s = make(name)
        req = two_ships()
        s.decide(req)
        s.learn(req, feedback("ok", accepted=True, correct="AB-02"))
        assert len(s.week_records) == n
        assert all(r.filings == () and r.proposed == "AB-02" for r in s.week_records)


def test_the_note_is_used_in_the_next_answer_in_r2_and_not_in_r3():
    r2, r3 = make("F-R2"), make("F-R3")
    for s in (r2, r3):
        correct(s)
    later = two_ships("REQ-2", "Parana Grains", at=T0 + timedelta(hours=1))
    assert r2.decide(later).ranking[0] == "AB-02"  # the note is on the card: the scrubber ship is refused
    assert r3.decide(later).ranking[0] == "AB-01"  # R3 keeps no note and has no mark yet: a week late


def test_week_book_in_r3_has_the_corrections_and_the_cards_do_not():
    s = make("F-R3")
    correct(s)
    book = s.week_book()
    assert book is not s.cards
    assert [n.source for n in book.notes_on(PARANA)] == ["operator"]
    assert [n.text for n in book.notes_on("customer:anatolia steel")] == [AGE]  # the documents' notes are there
    assert s.cards.notes_on(PARANA) == []
    assert all(n["source"] != "operator" for n in s.cards.to_json()["notes"])
    r4 = make("F-R4")
    assert r4.week_book() is r4.cards


def test_notebook_events_carry_an_id_for_the_old_score_code():
    s = make("F-R2")
    correct(s)
    s.cards.mark(PARANA, "Parana Grains", T0)
    events = s.notebook_events()
    assert [(e["op"], e["entry"]["id"]) for e in events] == [("add", PARANA + "#1"), ("mark", "mark:" + PARANA)]
    assert events[0]["entry"]["note_id"] == PARANA + "#1" and events[0]["entry"]["source"] == "operator"
    assert s.notebook_events() == []


def test_a_correction_without_a_rule_goes_on_no_card(tmp_path):
    s = make(run_dir=tmp_path)
    correct(s, message="Silver Crest earns more. Go with Silver Crest.")
    assert s.week_records[0].filings == () and lines(tmp_path, "filing.jsonl") == []
    assert all(n["source"] != "operator" for n in s.cards.to_json()["notes"])


def test_repeat_mistakes_are_counted_and_logged(tmp_path):
    s = make("F-R2", FakeScoreModel(default=0.99), run_dir=tmp_path)  # never refuses, so it repeats its mistake
    correct(s, "REQ-1")
    assert s.repeat_cards == {}
    correct(s, "REQ-2")  # the same rule again: it was on the card already
    assert s.repeat_cards == {PARANA: 1}
    assert lines(tmp_path, "repeats.jsonl") == [{"week": 1, "request_id": "REQ-2", "card": PARANA,
                                                 "sentence": SCRUBBER_RULE}]  # fmt: skip
    assert [x["repeat"] for x in lines(tmp_path, "filing.jsonl")] == [False, True]
    assert len(s.cards.notes_on(PARANA)) == 1  # the sentence is stored once


def test_a_correction_on_a_marked_card_is_a_repeat_in_r3(tmp_path):
    s = make("F-R3", FakeScoreModel(default=0.99), run_dir=tmp_path)
    s.cards.mark(PARANA, "Parana Grains", T0 - timedelta(days=7))  # trained last week, and still wrong
    correct(s)
    assert s.repeat_cards == {PARANA: 1} and len(lines(tmp_path, "repeats.jsonl")) == 1


def test_model_filing_is_used_when_the_config_says_so(tmp_path):
    s = make("F-R2", run_dir=tmp_path, filing="model")
    correct(s, message="They do not accept ships with a scrubber. Take Silver Crest.")  # plain speech, no key
    assert [n.text for n in s.cards.notes_on(PARANA)] == ["They do not accept ships with a scrubber."]
    line = lines(tmp_path, "filing.jsonl")[0]
    assert line["way"] == "model" and line["chosen"] == PARANA and line["p_yes"] == 0.95
    assert [c["card"] for c in line["candidates"]] == [PARANA, "port:NLRTM", "port:TRALI", "ship:AB-01", HOUSE]


# ---------------------------------------------------------------- end_week


def test_end_week_switches_the_adapter_and_clears_the_week(tmp_path):
    calls: list = []
    model = FakeScoreModel(default=0.99)
    s = make("F-R4", model, run_dir=tmp_path, week_trainer=stub_week_trainer(calls))
    s.begin_day(Day(date=date(2026, 10, 9), week=1, news=[], documents=[], requests=[two_ships()], probes=[]))
    correct(s)
    s.decide(two_ships())
    assert s.score_model is model and s.adapter is None
    s.end_week(1)
    assert calls == [(1, 1, 1)]  # the week trainer saw the week's frame and record
    assert s.adapter == "new-adapter" and s.score_model is None and model.closed == 1
    assert s.week_frames == [] and s.week_records == [] and s.repeat_cards == {} and s.week_start is None
    assert s.train_events() == [{"week": 1, "examples": 3, "seconds": 1.5, "adapter": "new-adapter"}]
    assert s.train_events() == []
    assert (tmp_path / "cards/week01/cards.json").exists()
    assert s.ensure_model() is model  # the next question loads a model again


def test_a_failed_weekly_training_keeps_the_adapter():
    calls: list = []
    s = make("F-R3", week_trainer=stub_week_trainer(calls, adapter="half-made", error="exit 1"))
    s.ensure_model()
    s.end_week(2)
    assert s.adapter is None and s.score_model is not None
    assert s.train_events()[0]["error"] == "exit 1"

    def crash(*a):
        raise RuntimeError("boom")

    s = make("F-R3", week_trainer=crash)
    s.end_week(3)  # must not raise: one bad week must not end an 8-week run
    event = s.train_events()[0]
    assert event["week"] == 3 and event["examples"] == 0 and "boom" in event["error"] and event["adapter"] is None


def test_a_week_event_without_an_adapter_keeps_the_adapter_in_use():
    def no_adapter(week, system, run_dir, wc, trainer):
        return {"adapter": None, "examples": 0}

    s = make("F-R4", week_trainer=no_adapter, adapter="start-adapter")
    model = s.ensure_model()
    s.end_week(1)
    assert s.adapter == "start-adapter" and s.score_model is model  # not back to the untrained base model
    assert s.train_events()[0]["adapter"] == "start-adapter"


def test_no_weekly_training_without_the_switch(tmp_path):
    calls: list = []
    s = make("F-R2", run_dir=tmp_path, week_trainer=stub_week_trainer(calls))
    s.end_week(1)
    assert calls == [] and s.train_events() == [] and (tmp_path / "cards/week01").is_dir()
    assert s.brain_changes is False and make("F-R5").brain_changes is True and s.grid_after_week is True


# ---------------------------------------------------------------- hand notes, from_json


def notes_file(tmp_path: Path, name: str = "notes.yaml") -> str:
    path = tmp_path / name
    path.write_text(
        "notes:\n"
        "  - {id: parana, text: 'Parana Grains does not accept ships with a scrubber.', from: 2026-10-01,\n"
        "     scope: {customers: [Parana Grains]}, source: test}\n"
        "  - {id: ballast, text: 'We do not ballast more than 4,500 nm.', from: 2026-10-20, source: test}\n"
        "  - {id: eu-carbon-cost, text: 'Carbon costs money.', from: 2026-10-01, source: test}\n"
    )
    return str(path)


def test_hand_notes_only_in_the_given_setting(tmp_path):
    path = notes_file(tmp_path)
    given = make("F-GIVEN", cards={"hand_notes": path, "hand_notes_drop": ["eu-carbon-cost"]})
    assert [n.source for n in given.cards.notes_on(PARANA)] == ["note"]
    assert [n.text for n in given.cards.notes_on(HOUSE)] == ["We do not ballast more than 4,500 nm."]  # carbon dropped
    assert given.decide(two_ships(customer="Parana Grains")).ranking[0] == "AB-02"
    assert given.cards.view(HOUSE, T0).empty  # the ballast note starts on 20 Oct
    always = make("F-GIVEN", cards={"hand_notes": path, "hand_notes_always": ["ballast"]})
    assert not always.cards.view(HOUSE, MAR31).empty  # gate B: shown at every date
    r1 = make("F-R1", cards={"hand_notes": path})
    assert r1.cards.notes_on(PARANA) == []
    extra = make("F-R1", cards={"extra_notes": path})  # the wrong-note test: filed in any setting
    assert len(extra.cards.notes_on(PARANA)) == 1


def test_from_json_a_deleted_note_is_gone_marks_stay_nothing_doubled(tmp_path):
    first = make("F-R2", run_dir=tmp_path / "a")
    correct(first)
    first.cards.mark(PARANA, "Parana Grains", T0)
    first.end_week(1)
    path = tmp_path / "a/cards/week01/cards.json"
    assert json.loads((tmp_path / "a/cards/week01/filed.json").read_text()) == ["DOC-1", "NEWS-1", "handbook"]
    data = json.loads(path.read_text())
    assert len(data["notes"]) == 3  # age rule, closed port, the operator's scrubber rule

    again = make("F-R1", cards={"from_json": str(path)})
    assert len(again.cards.to_json()["notes"]) == 3  # start() files the same documents again: no doubles
    assert again.cards.marks() == {PARANA: T0}

    data["notes"] = [n for n in data["notes"] if n["card"] != "port:EGALY"]  # a person deletes the port note
    path.write_text(json.dumps(data))
    edited = make("F-R1", cards={"from_json": str(path)})
    assert edited.cards.notes_on("port:EGALY") == []  # gone, also though the news item comes again at start
    assert len(edited.cards.notes_on(PARANA)) == 1 and edited.cards.marks() == {PARANA: T0}

    noteout = make("F-R1", FakeScoreModel(parana_says_no), cards={"from_json": str(path), "drop_sources": ["operator"]})
    assert noteout.cards.notes_on(PARANA) == [] and noteout.cards.marks() == {PARANA: T0}
    later = two_ships("REQ-9", "Parana Grains", at=T0 + timedelta(days=1))
    assert noteout.decide(later).ranking[0] == "AB-02"  # asked with the title only, answered from "the weights"


def test_from_json_a_deleted_hand_note_stays_away(tmp_path):
    path = notes_file(tmp_path)
    first = make("F-GIVEN", run_dir=tmp_path / "a", cards={"hand_notes": path})
    cards = tmp_path / "a/cards/week00/cards.json"
    assert "note:parana" in json.loads(cards.with_name("filed.json").read_text())
    same = make("F-GIVEN", cards={"hand_notes": path, "from_json": str(cards)})
    assert same.cards.to_json()["notes"] == first.cards.to_json()["notes"]  # nothing lost, nothing doubled

    data = json.loads(cards.read_text())
    data["notes"] = [n for n in data["notes"] if n["origin"] != "parana"]  # a person deletes the Parana note
    cards.write_text(json.dumps(data))
    edited = make("F-GIVEN", run_dir=tmp_path / "b", cards={"hand_notes": path, "from_json": str(cards)})
    assert edited.cards.notes_on(PARANA) == [] and len(edited.cards.notes_on(HOUSE)) == 2  # the others stay
    new_name = request("REQ-7", "Baltic Timber", table=[young()])
    edited.begin_day(Day(date=date(2026, 10, 9), week=1, news=[], documents=[], requests=[new_name], probes=[]))
    assert edited.cards.notes_on(PARANA) == []  # filing again for a new name does not bring it back
    edited.end_week(1)  # and it stays away in a run that starts from THIS run's cards
    third = make("F-GIVEN", cards={"hand_notes": path, "from_json": str(tmp_path / "b/cards/week01/cards.json")})
    assert third.cards.notes_on(PARANA) == []


def test_from_json_puts_the_loaded_notes_into_the_log(tmp_path):
    first = make("F-R2", run_dir=tmp_path / "a")
    correct(first)
    first.cards.mark(PARANA, "Parana Grains", T0)
    first.end_week(1)
    path = str(tmp_path / "a/cards/week01/cards.json")
    s = FreshSystem("F-R1", PRESETS["F-R1"], fresh_config(cfg(cards={"from_json": path, "drop_sources": ["operator"]})),
                    score_model=ReadingFake(), trainer=fake_trainer)  # fmt: skip
    s.start(AGE, [], [], [])
    events = s.notebook_events()
    assert [e["op"] for e in events] == ["add", "add", "add", "mark", "retire"]  # loaded first, then the drop
    assert all(e["entry"]["id"] for e in events) and events[3]["entry"]["id"] == "mark:" + PARANA
    size = sum({"add": 1, "retire": -1}.get(e["op"], 0) for e in events)
    assert size == len(s.cards.to_json()["notes"]) == 2  # the size counted from the log is the real size
    assert s.notebook_events() == []


# ---------------------------------------------------------------- the old notes (PLAN_ABLATION.md change 2)

APR = datetime(2026, 4, 14, 9, tzinfo=UTC)
BALLAST = "House rule: we do not ballast more than 4,500 nm."
OLD_AGE = "Customer rule for Anatolia Steel: they only take ships of 15 years or younger."
OLD_PORT = "Port rule for Alexandria: the port is closed, we do not quote there."
LABEL_WORDS = ("hidden_exclusion", "rules_applied", "house_max_ballast", "customer_max_age_15", "decline_reason")
OLD_NOTES = {"history_notes": True}


def old_emails() -> list[HistoryRecord]:
    """Five old emails with the notes the course gives them (operator.history_reasons): the operator's reply to
    the calculator's first ship, Nordic Crest. Parana's operator took that ship, so its email has no note."""
    day = timedelta(days=1)
    return [
        HistoryRecord(request=two_ships("H-1", at=APR), chosen="AB-02", operator_note=f"{OLD_AGE} Take Silver Crest."),
        HistoryRecord(request=two_ships("H-2", "Baltic Timber", at=APR + day), chosen=NO_SHIP,
                      operator_note=f"{BALLAST} No ship for this one."),
        HistoryRecord(request=two_ships("H-3", "Baltic Timber", at=APR + 2 * day), chosen="AB-02",
                      operator_note=f"{BALLAST} Take Silver Crest."),  # the same rule again
        HistoryRecord(request=two_ships("H-4", "Parana Grains", at=APR + 3 * day), chosen="AB-01"),
        HistoryRecord(request=request("H-5", "Baltic Timber", discharge=("EGALY",), table=[old(), young()],
                                      at=APR + 4 * day), chosen=NO_SHIP, operator_note=OLD_PORT),
    ]  # fmt: skip


@pytest.mark.parametrize("name", ["F-R1", "F-R2", "F-R3", "F-R4", "F-R5"])
def test_start_files_the_old_notes_on_their_cards_in_every_preset(tmp_path, name):
    s = make(name, run_dir=tmp_path, history=old_emails(), cards=OLD_NOTES)
    # said twice, stored once: dated at the first old email that said it, like a correction of that email
    assert [(n.text, n.source, n.start, n.origin) for n in s.cards.notes_on(HOUSE)] == [
        (BALLAST, "history", APR + timedelta(days=1), "H-2")]  # fmt: skip
    assert [(n.text, n.source) for n in s.cards.notes_on("customer:anatolia steel")] == [
        (AGE, "handbook"), (OLD_AGE, "history")]  # fmt: skip
    assert [(n.text, n.source) for n in s.cards.notes_on("port:EGALY")] == [(CLOSED, "news"), (OLD_PORT, "history")]
    assert s.cards.notes_on(PARANA) == []
    texts = " ".join(n["text"] for n in s.cards.to_json()["notes"]).lower()
    assert not any(word in texts for word in LABEL_WORDS)
    # what the run starts with, not a correction of the run: no mark, no repeat, no week record, no filing line
    assert s.cards.marks() == {} and s.repeat_cards == {} and s.week_records == []
    assert lines(tmp_path, "filing.jsonl") == [] and lines(tmp_path, "repeats.jsonl") == []
    week0 = json.loads((tmp_path / "cards/week00/cards.json").read_text())
    assert sorted(n["card"] for n in week0["notes"] if n["source"] == "history") == [
        "customer:anatolia steel", HOUSE, "port:EGALY"]  # fmt: skip
    assert {"H-1", "H-2", "H-3", "H-5"} <= set(json.loads((tmp_path / "cards/week00/filed.json").read_text()))
    assert json.loads((tmp_path / "fresh.json").read_text())["history_notes"] is True


def test_without_the_key_the_old_notes_stay_off_the_cards(tmp_path):
    s = make("F-R2", run_dir=tmp_path, history=old_emails())
    assert s.cards.notes_on(HOUSE) == [] and [n.source for n in s.cards.notes_on("customer:anatolia steel")] == [
        "handbook"]  # fmt: skip
    assert [n.source for n in s.cards.notes_on("port:EGALY")] == ["news"]
    assert json.loads((tmp_path / "fresh.json").read_text())["history_notes"] is False


def test_a_mistake_on_an_old_rule_is_a_repeat_and_the_old_notes_are_no_change_of_the_week(tmp_path):
    s = make("F-R3", FakeScoreModel(default=0.99), run_dir=tmp_path, history=old_emails(), cards=OLD_NOTES)
    s.begin_day(Day(date=T0.date(), week=1, news=[], documents=[], requests=[], probes=[]))
    far = two_ships("REQ-1", "Baltic Timber")
    s.decide(far)
    s.learn(far, feedback(f"{BALLAST} Take Silver Crest.", "REQ-1"))  # the old rule, said again
    correct(s, "REQ-2")  # Parana's scrubber rule is new: not a repeat
    assert s.repeat_cards == {HOUSE: 1}
    assert lines(tmp_path, "repeats.jsonl") == [{"week": 1, "request_id": "REQ-1", "card": HOUSE, "sentence": BALLAST}]
    book, end = s.week_book(), weekly.week_end_of(s)
    assert book.changed_cards(s.week_start, end) == [PARANA]  # the old notes are dated in April
    assert weekly.trained_cards(s, book, end) == [PARANA, HOUSE]  # the house card only for its repeat mistake
    closed = weekly.closed_view(book.view(HOUSE, end))  # closed book: the old note stays, as it stays later
    assert [(n.text, n.source) for n in closed.notes] == [(BALLAST, "history")] and closed.marked
    assert weekly.closed_view(book.view(PARANA, end)).notes == ()  # the week's correction is taken away
    assert s.cards.marks() == {}


def test_from_json_keeps_the_old_notes_when_the_operator_notes_are_dropped(tmp_path):
    first = make("F-R2", run_dir=tmp_path / "a", history=old_emails(), cards=OLD_NOTES)
    correct(first)
    first.end_week(1)
    path = str(tmp_path / "a/cards/week01/cards.json")
    out = make("F-R1", history=old_emails(), cards={**OLD_NOTES, "from_json": path, "drop_sources": ["operator"]})
    assert [(n.text, n.source) for n in out.cards.notes_on(HOUSE)] == [(BALLAST, "history")]  # kept, not doubled
    assert out.cards.notes_on(PARANA) == []  # the run's correction is gone
    assert len(out.cards.to_json()["notes"]) == len(first.cards.to_json()["notes"]) - 1


# ---------------------------------------------------------------- only the operator teaches (PLAN_CENTRAL.md change 3)


def test_without_stream_docs_every_note_of_the_test_weeks_comes_from_the_operator(tmp_path):
    """fresh.cards.stream_docs: false. The news and memos of a test week are not filed, the names of its emails
    are still learned, and what came before the weeks stays on the cards. With the default (true) the same day
    files its news and memo, as before."""
    week1 = date(2026, 10, 9)
    news = [NewsItem(news_id="NEWS-2", available_at=T0, text="Baltic Timber pays late.")]
    memo = [Document(doc_id="DOC-2", available_at=T0, kind="memo", title="Memo", text="Parana Grains moved office.")]
    only = make(run_dir=tmp_path, cards={"stream_docs": False})
    every = make()
    for s in (only, every):
        s.begin_day(Day(date=week1, week=1, news=news, documents=memo, requests=[two_ships("REQ-0", "Baltic Timber")],
                        probes=[]))  # fmt: skip
        correct(s)  # the operator's scrubber rule for Parana Grains, on 9 Oct
    assert "baltic timber" in only.index.customers  # the name is learned all the same
    assert only.cards.notes_on("customer:baltic timber") == []
    assert [(n.text, n.source) for n in only.cards.notes_on(PARANA)] == [(SCRUBBER_RULE, "operator")]
    in_weeks = [n for c in only.cards.cards() for n in only.cards.notes_on(c) if n.start >= only.week_start]
    assert [(n.card, n.source) for n in in_weeks] == [(PARANA, "operator")]
    before = {
        (n.card, n.source) for c in only.cards.cards() for n in only.cards.notes_on(c) if n.start < only.week_start
    }
    assert before == {("customer:anatolia steel", "handbook"), ("port:EGALY", "news")}  # from before the weeks
    assert json.loads((tmp_path / "fresh.json").read_text())["stream_docs"] is False
    # the default: the news and the memo of the day are filed, as before
    assert [n.source for n in every.cards.notes_on("customer:baltic timber")] == ["news"]
    assert [(n.text, n.source) for n in every.cards.notes_on(PARANA)] == [("Parana Grains moved office.", "memo"),
                                                                        (SCRUBBER_RULE, "operator")]  # fmt: skip
    # the old month of tier dev (week 0) is not a test week: its news is filed also with the switch off
    dev = make(cards={"stream_docs": False})
    sep1 = datetime(2026, 9, 1, 9, tzinfo=UTC)
    old_news = [NewsItem(news_id="NEWS-0", available_at=sep1, text="Baltic Timber pays late.")]
    dev.begin_day(Day(date=sep1.date(), week=0, news=old_news, documents=[],
                      requests=[two_ships("D-1", "Baltic Timber", at=sep1)], probes=[]))  # fmt: skip
    assert [n.source for n in dev.cards.notes_on("customer:baltic timber")] == ["news"]


# ---------------------------------------------------------------- the dry-run switch


def test_fake_trainer_writes_an_adapter_folder_and_starts_nothing(tmp_path, monkeypatch):
    import subprocess

    def forbidden(*a, **kw):
        raise AssertionError("the fake trainer must not start a process")

    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    out = fake_trainer([1, 2, 3], tmp_path / "work", None, epochs=1.0, resume_from="old")
    assert out == {"adapter": str(tmp_path / "work/adapter"), "iters": 3, "seconds": 0.0, "exit": 0}
    assert json.loads((tmp_path / "work/adapter/adapter_config.json").read_text()) == {"fake": True, "examples": 3}


def test_dry_run_env_gives_the_reading_fake_and_the_fake_trainer(monkeypatch):
    from argo.models.brain import train_adapter

    assert make_trainer() is train_adapter  # only looked up, never called
    monkeypatch.setenv("ARGO_FRESH_FAKE", "1")
    assert make_trainer() is fake_trainer
    system = make_fresh_system("F-R4", load_config(REPO / "configs/fresh_look.yaml"))
    assert isinstance(system, FreshSystem) and system.switches == PRESETS["F-R4"]
    assert system.trainer is fake_trainer
    assert isinstance(system.ensure_model(), ReadingFake)
    assert system.fc.model == "mlx-community/Qwen2.5-3B-Instruct-4bit" and system.grid_per_kind == 15


def test_make_fresh_system_names_and_model():
    s = make_fresh_system("F-R1", cfg(), model="other-model", score_model=FakeScoreModel())
    assert s.fc.model == "other-model" and s.model_desc == "other-model+base" and s.name == "F-R1"
    with pytest.raises(ValueError, match="unknown fresh system"):
        make_fresh_system("F-R99", cfg())


# ---------------------------------------------------------------- two weeks through the real harness


@pytest.mark.skipif(not HAS_WORLD, reason="ext-1 not built here")
@pytest.mark.parametrize("kind", ["fake", "reading"])
def test_two_week_run_of_r2_through_the_harness(tmp_path, kind):
    from argo.eval.harness import play
    from argo.sim.course import Course
    from argo.sim.operator import OperatorDoor

    config = load_config(REPO / "configs/fresh_look.yaml")
    config["fresh"]["log_prompts"] = True
    # This test of the filing machinery switches operator.rules_out off (PLAN_ABLATION.md change 8): then the
    # named-ship rule of 8 Oct is corrected as before. The closed port of 2 Oct is a correction too, because only
    # the operator teaches in the test weeks (fresh.cards.stream_docs: false; see the end of the test).
    config["operator"]["rules_out"] = False
    course = Course.from_config(config)
    operator = OperatorDoor.for_course(course, explain=True)
    model = FakeScoreModel(default=0.9) if kind == "fake" else ReadingFake()
    system = make_fresh_system("F-R2", config, score_model=model)
    run_dir = tmp_path / "run"
    play(system, course, operator, run_dir, "smoke", "test-r2", cfg=config)

    log = [json.loads(x) for x in (run_dir / "log.jsonl").read_text().splitlines()]
    decisions = [x for x in log if x["kind"] == "decision" and not x["automatic"]]
    questions = lines(run_dir)
    assert len(decisions) > 50
    # the n-th decide call is the n-th decision row that was really asked
    assert sorted({q["call"] for q in questions}) == list(range(1, len(decisions) + 1))
    by_call = {q["call"]: q["request_id"] for q in questions}
    assert [by_call[i + 1] for i in range(len(decisions))] == [d["request_id"] for d in decisions]
    assert all(d["ranking"][0] == d["choice"] and len(set(d["ranking"])) == len(d["ranking"]) for d in decisions)
    for week in (0, 1, 2):
        assert (run_dir / f"cards/week{week:02d}/cards.json").exists()
    assert not any(x["kind"] == "train" for x in log)  # R2 has no weekly training
    from argo.eval import metrics

    assert metrics.notebook_sizes(log)["final"] > 0  # the old score code can read our notebook rows

    corrections = [x for x in log if x["kind"] == "feedback" and not x["accepted"]]
    filed = lines(run_dir, "filing.jsonl")
    assert corrections and filed and all(f["way"] == "key" for f in filed)
    final = json.loads((run_dir / "cards/week02/cards.json").read_text())
    operator_notes = [n for n in final["notes"] if n["source"] == "operator"]
    # the old notes (fresh.cards.history_notes): on their cards from the start. A correction that says the same
    # rule is stored once, and it is a repeat mistake: the operator said that rule before, in an old email.
    start = json.loads((run_dir / "cards/week00/cards.json").read_text())
    old = {(n["card"], n["text"]) for n in start["notes"] if n["source"] == "history"}
    assert {card for card, _ in old} == {HOUSE, "customer:anatolia steel", "port:TRISK"}
    said = {(f["chosen"], f["sentence"]) for f in filed if f["chosen"]}
    assert len(operator_notes) == len(said - old)
    assert all(f["repeat"] for f in filed if (f["chosen"], f["sentence"]) in old)
    assert any(x["kind"] == "notebook" and x["entry"].get("source") == "operator" for x in log)
    assert final["marks"] == {}
    # only the operator teaches in the test weeks (fresh.cards.stream_docs: false in fresh_look.yaml): every note
    # dated in them is the operator's. The closure of Alexandria (2 Oct) is learned from a correction.
    in_weeks = [n for n in final["notes"] if datetime.fromisoformat(n["start"]) >= course.stream_start]
    assert in_weeks and {n["source"] for n in in_weeks} == {"operator"}
    assert any(n["card"] == "port:EGALY" and "the port is closed" in n["text"] for n in in_weeks)

    # every prompt: no money, no row label, none of the hidden numbers of its own ship table
    requests = {r.request_id: r for split in ("stream", "weekly") for r in course.requests(split)}
    asked = [q for q in questions if q["asked"]]
    assert asked and all("prompt" in q for q in asked)
    for q in asked:
        assert_no_money(q["prompt"], requests[q["request_id"]].table)
        assert "Request: " in q["prompt"] and requests[q["request_id"]].email.body not in q["prompt"]
    if kind == "reading":  # the careful reader refuses something, and the operator notes are read later
        assert any(q["answer"] == "no" for q in asked)
        assert any(any(i in {n["note_id"] for n in operator_notes} for i in q["note_ids"]) for q in asked)
