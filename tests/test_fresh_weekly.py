"""Weekly training (src/argo/fresh/weekly.py): open book, then closed book. No model is loaded and no training
is started: every test uses FakeScoreModel or ReadingFake and the fake trainer (or a spy).

The small world of these tests: two customers (Anatolia Steel with an age rule from the handbook, Parana Grains
with no card), two ships (Nordic Crest AB-01: 21 years old, scrubber; Silver Crest AB-02: 11 years, none). In
week 1 the operator says that Parana Grains does not take scrubber ships.
"""

from __future__ import annotations

import json
import random
import re
import subprocess
from datetime import UTC, date, datetime, timedelta
from functools import partial
from pathlib import Path

import pytest

from argo.config import REPO, load_config
from argo.fresh import weekly
from argo.fresh.cards import HOUSE
from argo.fresh.cases import Case, read_cases, write_cases
from argo.fresh.questions import FakeScoreModel, ReadingFake
from argo.fresh.system import PRESETS, FreshSystem, WeekRecord, fake_trainer, fresh_config
from argo.schemas import NO_SHIP, Day, Document, HistoryRecord, NewsItem
from fresh_helpers import feedback, quote, request

MAR31 = datetime(2026, 3, 31, tzinfo=UTC)
MONDAY = date(2026, 10, 5)
WEEK1 = datetime(2026, 10, 5, tzinfo=UTC)
AGE = "Anatolia Steel only accepts ships of 15 years or younger."
CRANE = "Nordic Crest has a new crane."
PARANA = "customer:parana grains"
ANATOLIA = "customer:anatolia steel"
RULE = "Customer rule for Parana Grains: they do not accept ships with a scrubber."
TITLE = "Customer card, Parana Grains:"
HAS_WORLD = (REPO / "data/worlds/ext-1/manifest.json").exists()


@pytest.fixture(autouse=True)
def _temp_roots(tmp_path, monkeypatch):
    """Never read the real chosen.json, never write a real run folder, never be in dry-run mode by accident."""
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.delenv("ARGO_FRESH_FAKE", raising=False)


def reading(fn=None) -> FakeScoreModel:
    """The careful reader, in a model that also keeps every prompt it was asked. `fn` can change an answer."""
    reader = ReadingFake()

    def answer(prompt: str, cont: str) -> float:
        p = reader.p_first(prompt, cont, " yes", " no")
        return p if fn is None else fn(prompt, p)

    return FakeScoreModel(answer)


def two_ships(request_id="REQ-1", customer="Parana Grains", at=WEEK1 + timedelta(days=1, hours=8), **kw):
    table = [quote("AB-01", "Nordic Crest", build_year=2005, scrubber=True),
             quote("AB-02", "Silver Crest", build_year=2015, label="B")]  # fmt: skip
    return request(request_id, customer, table=table, at=at, **kw)


class Spy:
    """A trainer that only remembers how it was called."""

    def __init__(self, fail: bool = False):
        self.calls: list[dict] = []
        self.fail = fail

    def __call__(self, examples, work_dir, s, epochs=1.0, resume_from=None, **kw):
        self.calls.append({"examples": list(examples), "work_dir": Path(work_dir), "settings": s, "epochs": epochs,
                           "resume_from": resume_from})  # fmt: skip
        if self.fail:
            raise RuntimeError("no memory left")
        return fake_trainer(examples, work_dir, s, epochs, resume_from)


def make(name="F-R4", tmp_path: Path | None = None, model=None, trainer=None, **weekly_keys) -> FreshSystem:
    cfg = {"fresh": {"model": "test-model", "weekly": weekly_keys}, "brain": {"rank": 8}, "seeds": {"global": 7}}
    system = FreshSystem(name, PRESETS[name], fresh_config(cfg), score_model=model or reading(),
                         trainer=trainer or fake_trainer)  # fmt: skip
    if tmp_path is not None:
        system.set_run_dir(tmp_path / name)
    history = [HistoryRecord(request=two_ships("H-1", "Anatolia Steel", at=MAR31), chosen="AB-02"),
               HistoryRecord(request=two_ships("H-2", at=MAR31), chosen="AB-01")]  # fmt: skip
    docs = [
        Document(doc_id="DOC-1", available_at=MAR31, kind="handbook", title="Handbook", text=AGE),
        Document(doc_id="DOC-2", available_at=MAR31, kind="memo", title="Crane", text=CRANE),
    ]
    system.start(AGE, history, docs, [])
    return system


def email(system: FreshSystem, req, right="AB-02", message=RULE + " Take Silver Crest.") -> bool:
    """One stream email: the system answers, the operator accepts or corrects. True when it was accepted."""
    choice = system.decide(req).ranking[0]
    ok = choice == right
    system.learn(req, feedback("" if ok else message, req.request_id, accepted=ok, correct=right))
    return ok


def week_one(system: FreshSystem, news=(), probes=()) -> list:
    """Week 1: two Parana Grains emails. The first is corrected with the scrubber rule."""
    reqs = [two_ships("REQ-1"), two_ships("REQ-2", at=WEEK1 + timedelta(days=3, hours=8))]
    system.begin_day(Day(date=MONDAY, week=1, news=list(news), documents=[], requests=reqs, probes=list(probes)))
    for req in reqs:
        email(system, req)
    return reqs


def week_cases(system: FreshSystem, week: int = 1) -> list[Case]:
    return read_cases(system.run_dir / "weekly" / f"week{week:02d}" / "cases.jsonl")


def by_id(cases) -> dict[str, Case]:
    return {c.case_id: c for c in cases}


# ---------------------------------------------------------------- which cards are trained


def test_week_end_is_seven_days_or_just_after_the_last_email():
    s = make()
    assert weekly.week_end_of(s) is None
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=[two_ships()], probes=[]))
    assert weekly.week_end_of(s) == WEEK1 + timedelta(days=7)
    late = two_ships("REQ-9", at=WEEK1 + timedelta(days=9))
    s.week_frames.append(late)
    assert weekly.week_end_of(s) == late.received_at + timedelta(seconds=1)


def test_a_card_changed_only_by_news_is_trained_a_port_and_a_reopens_card_are_not():
    s = make()
    news = [NewsItem(news_id="N-1", available_at=WEEK1, text="Anatolia Steel now also ships coils."),
            NewsItem(news_id="N-2", available_at=WEEK1, text="Aliaga: port closed to commercial traffic."),
            NewsItem(news_id="N-3", available_at=WEEK1, text="The yard of Parana Grains reopens in March.")]  # fmt: skip
    s.begin_day(Day(date=MONDAY, week=1, news=news, documents=[], requests=[two_ships()], probes=[]))
    end = weekly.week_end_of(s)
    assert s.cards.changed_cards(WEEK1, end) == [ANATOLIA, PARANA, "port:TRALI"]
    assert weekly.trained_cards(s, s.cards, end) == [ANATOLIA]  # the port and the "reopens" card get no case
    # fresh.weekly.train_ended (PLAN_CENTRAL.md change 5): every card that changed is trained
    assert weekly.trained_cards(s, s.cards, end, ended=True) == [ANATOLIA, PARANA, "port:TRALI"]
    assert make(train_ended=True).fc.weekly.train_ended is True and s.fc.weekly.train_ended is False
    cases = weekly.open_book_cases(1, [ANATOLIA], s.cards, s.week_frames, s.history_by_customer, reading(),
                                   s.fc.weekly, {}, random.Random(0), at=end)  # fmt: skip
    mine = [c for c in cases if c.card == ANATOLIA]
    # a news note is not taken away later (only operator notes are), so it stays on the closed card
    assert mine and all("news: Anatolia Steel now also ships coils." in c.prompt and AGE in c.prompt for c in mine)
    assert not any(c.card.startswith("port:") for c in cases)


def test_a_repeat_mistake_trains_a_card_that_did_not_change():
    s = make()
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=[two_ships()], probes=[]))
    end = weekly.week_end_of(s)
    assert weekly.trained_cards(s, s.cards, end) == []
    s.repeat_cards[ANATOLIA] = 1
    assert weekly.trained_cards(s, s.cards, end) == [ANATOLIA]


# ---------------------------------------------------------------- open book, closed book


def test_one_changed_customer_card_gives_q2_for_every_ship_of_its_frames(tmp_path):
    s = make("F-R4", tmp_path)
    week_one(s)
    event = weekly.train_week(1, s, s.run_dir, s.fc.weekly, s.trainer)
    cases = week_cases(s)
    mine = [c for c in cases if c.shape == "open_book"]
    assert {c.card for c in mine} == {PARANA}
    # three frames (two emails of the week, one history email), each: question 1, then both ships
    ids = [
        f"W01-customer-parana-grains-{r}-{q}" for r in ("REQ-1", "REQ-2", "H-2") for q in ("q1", "q2-AB-01", "q2-AB-02")
    ]
    assert [c.case_id for c in mine] == ids
    assert [c.answer for c in mine] == ["yes", "no", "yes"] * 3  # the scrubber ship is refused, hand-checked
    assert all(c.open_p_yes in (0.05, 0.95) and c.source == "weekly" and c.week == 1 for c in mine)
    assert event["new"] == len(cases) and event["cards"] == [PARANA] and not event.get("error")


def test_only_sure_answers_are_kept():
    s = make()
    week_one(s)
    unsure = reading(lambda prompt, p: 0.85 if "Ship: Silver Crest" in prompt else p)  # below 0.9: not kept
    cases = weekly.open_book_cases(1, [PARANA], s.cards, s.week_frames, s.history_by_customer, unsure,
                                   s.fc.weekly, {}, random.Random(0))  # fmt: skip
    assert cases and not any("Ship: Silver Crest" in c.prompt for c in cases)
    assert all(max(c.open_p_yes, 1 - c.open_p_yes) >= 0.9 for c in cases)
    edge = reading(lambda prompt, p: 0.9 if "Ship: Silver Crest" in prompt else p)  # exactly 0.9: kept
    cases = weekly.open_book_cases(1, [PARANA], s.cards, s.week_frames, s.history_by_customer, edge,
                                   s.fc.weekly, {}, random.Random(0))  # fmt: skip
    assert any("Ship: Silver Crest" in c.prompt and c.answer == "yes" for c in cases)


def test_closed_book_prompts_have_the_title_and_none_of_the_notes_and_keep_the_other_cards(tmp_path):
    model = reading()
    s = make("F-R4", tmp_path, model=model)
    week_one(s)
    weekly.train_week(1, s, s.run_dir, s.fc.weekly, s.trainer)
    case = by_id(week_cases(s))["W01-customer-parana-grains-REQ-2-q2-AB-01"]
    assert case.prompt == (
        "Customer card, Parana Grains:\n\n"
        "Ship card, Nordic Crest:\n- 31 Mar, memo: Nordic Crest has a new crane.\n\n"
        "Request: Parana Grains, scrap, Rotterdam to Aliaga\n"
        "Ship: Nordic Crest. Size Supramax. Age 21 years. Scrubber fitted. 1,200 nm away.\n\n"
        "Is this ship allowed for this request? Answer yes or no."
    )
    assert case.answer == "no"  # the answer comes from the open-book prompt, where the note was on the table
    open_book = [
        p for p in model.prompts if "Ship: Nordic Crest" in p and "they do not accept ships with a scrubber" in p
    ]
    assert open_book  # the model WAS asked with the note
    for c in week_cases(s):
        if c.card == PARANA:
            assert TITLE in c.prompt and "scrubber." not in c.prompt.split("Request:")[0]
    other = [c for c in week_cases(s) if c.shape == "other_customer"]
    assert other and all(AGE in c.prompt and c.card == "" for c in other)  # the other customer: nothing hidden
    assert {c.answer for c in other} == {"yes", "no"}  # Anatolia Steel: the old ship no, the young ship yes


def test_closed_book_prompt_is_byte_equal_to_the_prompt_decide_builds_once_the_note_is_gone(tmp_path):
    model = reading()
    s = make("F-R3", tmp_path, model=model)
    reqs = week_one(s)
    s.end_week(1)  # the real train_week, through the system
    assert s.cards.marks() == {PARANA: reqs[0].received_at}
    cases = by_id(week_cases(s))
    model.prompts.clear()
    s.decide(reqs[1])  # the second email came after the correction: the mark is visible, the note is gone
    assert model.prompts == [cases["W01-customer-parana-grains-REQ-2-q1"].prompt,
                             cases["W01-customer-parana-grains-REQ-2-q2-AB-01"].prompt]  # fmt: skip
    assert model.prompts[0].startswith(TITLE + "\n\nRequest: Parana Grains")
    log = [json.loads(x) for x in (s.run_dir / "questions.jsonl").read_text().splitlines()][-2:]
    assert all(x["title_only"] == [PARANA] for x in log) and log[0]["note_ids"] == []
    assert log[1]["note_ids"] == ["ship:AB-01#1"]  # the ship card keeps its note, the Parana card has none


def test_no_exam_request_is_a_frame(tmp_path):
    model = reading()
    s = make("F-R4", tmp_path, model=model)
    probe = two_ships("EXAM-1", "Parana Grains", at=WEEK1 + timedelta(days=2))
    week_one(s, probes=[probe])
    model.prompts.clear()
    event = weekly.train_week(1, s, s.run_dir, s.fc.weekly, s.trainer)
    assert event["new"] > 0 and probe not in s.week_frames
    assert not any("EXAM-1" in c.case_id for c in week_cases(s))
    assert sorted({c.case_id.split("-REQ-")[1][0] for c in week_cases(s) if "-REQ-" in c.case_id}) == ["1", "2"]


def test_ship_card_and_house_card_questions():
    s = make()
    reqs = [two_ships("REQ-1"), two_ships("REQ-2", "Anatolia Steel")]
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=reqs, probes=[]))
    s.cards.add("ship:AB-02", "Silver Crest", "Do not offer Silver Crest this month.", "operator", WEEK1)
    s.cards.add(HOUSE, "", "House rule: no ship that is more than 1,000 nm away.", "operator", WEEK1)
    wc = s.fc.weekly
    args = (s.cards, s.week_frames, s.history_by_customer, reading(), wc, {}, random.Random(0))
    ship = [c for c in weekly.open_book_cases(1, ["ship:AB-02"], *args) if c.card == "ship:AB-02"]
    # only this ship, in the frames whose table has it: two emails of the week, then two history emails
    assert [c.case_id for c in ship] == [f"W01-ship-AB-02-{r}-q2-AB-02" for r in ("REQ-1", "REQ-2", "H-1", "H-2")]
    assert all(c.answer == "no" and "Ship card, Silver Crest:\n\n" in c.prompt for c in ship)
    house = [c for c in weekly.open_book_cases(1, [HOUSE], *args) if c.card == HOUSE]
    # every ship of this week's frames only (no history frame); 1,200 nm is more than 1,000 nm: no
    assert [c.case_id for c in house] == [
        f"W01-house-{r}-q2-{v}" for r in ("REQ-1", "REQ-2") for v in ("AB-01", "AB-02")
    ]
    assert all(c.answer == "no" and "House rules:\n\n" in c.prompt and "1,000 nm" not in c.prompt for c in house)


def test_a_repeat_mistake_gets_weak_boost_times_the_frames():
    s = make(frames_per_card=1, weak_boost=2.0, other_customers=0)
    week_one(s)
    args = (s.cards, s.week_frames, s.history_by_customer, reading(), s.fc.weekly)
    plain = weekly.open_book_cases(1, [PARANA], *args, {}, random.Random(0))
    boosted = weekly.open_book_cases(1, [PARANA], *args, {PARANA: 1}, random.Random(0))
    frames = lambda cases: sorted({c.case_id.split("grains-")[1].rsplit("-q", 1)[0] for c in cases})  # noqa: E731
    assert frames(plain) == ["REQ-1"] and frames(boosted) == ["REQ-1", "REQ-2"]  # 1 frame, then round(1 * 2.0)
    # each "no" is tied to the "yes" of the same request (the near miss)
    pairs = {c.pair_id for c in boosted if c.question == "q2"}
    assert pairs == {"W01-customer-parana-grains-REQ-1", "W01-customer-parana-grains-REQ-2"}
    assert all(c.pair_id == "" for c in plain)
    off = make(frames_per_card=1, weak_boost=1.0, other_customers=0)  # 1.0 turns the boost off
    week_one(off)
    same = weekly.open_book_cases(1, [PARANA], off.cards, off.week_frames, off.history_by_customer, reading(),
                                  off.fc.weekly, {PARANA: 1}, random.Random(0))  # fmt: skip
    assert frames(same) == ["REQ-1"] and all(c.pair_id == "" for c in same)


def test_a_repeat_in_r3_trains_the_marked_card_again(tmp_path):
    s = make("F-R3", tmp_path, model=FakeScoreModel(default=0.95))  # a model that never refuses: it repeats
    week_one(s)
    s.end_week(1)
    assert PARANA in s.cards.marks()
    req = two_ships("REQ-3", at=WEEK1 + timedelta(days=8, hours=8))
    s.begin_day(Day(date=MONDAY + timedelta(days=7), week=2, news=[], documents=[], requests=[req], probes=[]))
    assert email(s, req) is False and s.repeat_cards == {PARANA: 1}  # corrected on a marked card: a repeat
    event = weekly.train_week(2, s, s.run_dir, s.fc.weekly, s.trainer)
    assert event["repeats"] == {PARANA: 1} and event["cards"] == [PARANA] and event["new"] > 0
    real = by_id(week_cases(s, 2))
    assert real["W02-real-REQ-3-q2-AB-01"].answer == "no" and real["W02-real-REQ-3-q2-AB-02"].answer == "yes"


# ---------------------------------------------------------------- the real cases of the week


def test_real_cases_by_what_the_operator_said():
    s = make("F-R3")
    reqs = week_one(s)  # R3: no note is kept, so both emails are answered with AB-01 and corrected
    extra = two_ships("REQ-3", "Anatolia Steel", at=WEEK1 + timedelta(days=4))
    money = two_ships("REQ-4", "Anatolia Steel", at=WEEK1 + timedelta(days=4, hours=1))
    s.begin_day(Day(date=MONDAY + timedelta(days=4), week=1, news=[], documents=[], requests=[extra, money], probes=[]))
    assert email(s, extra) is True  # the age rule is on the card: AB-02, accepted
    s.week_records.append(WeekRecord(money, feedback("Silver Crest earns more. Go with Silver Crest.", "REQ-4"),
                                     "AB-01", ()))  # fmt: skip
    book = s.week_book()
    cases = by_id(weekly.real_cases(1, s.week_records, book, [PARANA], at=weekly.week_end_of(s)))
    assert sorted(cases) == ["W01-real-REQ-1-q2-AB-01", "W01-real-REQ-1-q2-AB-02", "W01-real-REQ-2-q2-AB-01",
                             "W01-real-REQ-2-q2-AB-02", "W01-real-REQ-3-q2-AB-02", "W01-real-REQ-4-q2-AB-02"]  # fmt: skip
    assert cases["W01-real-REQ-1-q2-AB-01"].answer == "no" and cases["W01-real-REQ-1-q2-AB-01"].card == PARANA
    assert cases["W01-real-REQ-1-q2-AB-02"].answer == "yes"
    assert cases["W01-real-REQ-3-q2-AB-02"].answer == "yes" and cases["W01-real-REQ-3-q2-AB-02"].card == ""
    assert cases["W01-real-REQ-4-q2-AB-02"].answer == "yes"  # corrected without a rule: only the right ship
    assert all(c.shape == "real" and c.open_p_yes is None for c in cases.values())
    parana = cases["W01-real-REQ-1-q2-AB-01"].prompt
    assert parana.startswith(TITLE + "\n\nShip card, Nordic Crest:") and "scrubber." not in parana.split("Request:")[0]
    assert AGE in cases["W01-real-REQ-3-q2-AB-02"].prompt  # a card that is not trained stays as it is
    assert reqs[0].received_at < weekly.week_end_of(s)


def test_real_case_question_1_when_no_ship_is_right_and_none_for_a_port_rule():
    s = make("F-R4")
    block = "Customer rule for Parana Grains: do not quote them."
    closed = "Port rule for Aliaga: port closed."
    reqs = [two_ships("REQ-1"), two_ships("REQ-2", "Anatolia Steel", at=WEEK1 + timedelta(days=2))]
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=reqs, probes=[]))
    email(s, reqs[0], right=NO_SHIP, message=block + " No ship for this one.")
    email(s, reqs[1], right=NO_SHIP, message=closed + " No ship for this one.")
    assert [f.card for r in s.week_records for f in r.filings] == [PARANA, "port:TRALI"]
    end = weekly.week_end_of(s)
    cards = weekly.trained_cards(s, s.cards, end)
    assert cards == [PARANA]  # the port card has a known end
    cases = weekly.real_cases(1, s.week_records, s.cards, cards, at=end)
    assert [(c.case_id, c.answer, c.card) for c in cases] == [("W01-real-REQ-1-q1", "no", PARANA),
                                                              ("W01-real-REQ-1-q2-AB-01", "no", PARANA)]  # fmt: skip
    assert cases[0].prompt.startswith(TITLE + "\n\n") and "do not quote" not in cases[0].prompt
    # open book: the model reads "do not quote", says no to question 1, and no ship of that frame is asked
    mine = [c for c in weekly.open_book_cases(1, cards, s.cards, s.week_frames, s.history_by_customer, reading(),
                                              s.fc.weekly, {}, random.Random(0), at=end) if c.card == PARANA]  # fmt: skip
    assert mine and all(c.question == "q1" and c.answer == "no" for c in mine)
    assert weekly.settle(cases, mine) == [*cases, *mine]  # they agree: all are kept


def test_no_ship_is_right_because_every_ship_was_refused_gives_no_question_1_no(tmp_path):
    """Both ships have a scrubber, so no ship is right. That is a ship rule, not "do not take the request":
    the model reads the card, says yes to question 1, and the guessed question 1 "no" is dropped."""
    s = make("F-R4", tmp_path)
    table = [quote("AB-01", "Nordic Crest", build_year=2005, scrubber=True),
             quote("AB-03", "Hanse Pioneer", build_year=2012, scrubber=True, label="B")]  # fmt: skip
    req = request("REQ-1", "Parana Grains", table=table, at=WEEK1 + timedelta(days=1, hours=8))
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=[req], probes=[]))
    email(s, req, right=NO_SHIP, message=RULE + " No ship for this one.")
    guess = weekly.real_cases(1, s.week_records, s.cards, [PARANA], at=weekly.week_end_of(s))
    assert [(c.question, c.answer) for c in guess] == [("q1", "no"), ("q2", "no")]
    weekly.train_week(1, s, s.run_dir, s.fc.weekly, s.trainer)
    cases = by_id(week_cases(s))
    assert "W01-real-REQ-1-q1" not in cases and cases["W01-customer-parana-grains-REQ-1-q1"].answer == "yes"
    assert cases["W01-real-REQ-1-q2-AB-01"].answer == "no"
    prompts = [c.prompt for c in cases.values()]
    assert all(len({c.answer for c in cases.values() if c.prompt == p}) == 1 for p in prompts)  # one answer per prompt
    # the operator's word wins over an open-book answer to question 2
    real = [Case("r", "q2", "real", "no", "same prompt")]
    opened = [Case("o", "q2", "open_book", "yes", "same prompt"), Case("o2", "q2", "open_book", "yes", "other")]
    assert [c.case_id for c in weekly.settle(real, opened)] == ["r", "o2"]


# ---------------------------------------------------------------- cards with a known end (PLAN_CENTRAL.md change 5)

PORT = "port:EGALY"
PORT_CLOSED = "Port rule for Alexandria: the port is closed, we do not quote there."
PORT_OPEN = "Port rule for Alexandria: the port has reopened."  # the operator's words (sim-ext/operator_sim.py)


def from_alexandria(request_id: str, at: datetime):
    """A cargo of Parana Grains (no card) from Alexandria: only the port card can be on the table of question 1."""
    return two_ships(request_id, at=at, load="EGALY")


def weights_learned_the_closure(prompt: str, p: float) -> float:
    """The careful reader, plus weights that learned the closure: a title-only Alexandria card means "no"."""
    return 0.05 if "Port card, Alexandria:\n\n" in prompt else p


def week_closed(s: FreshSystem):
    """Week 1: a ship is offered for a cargo from Alexandria, the operator says that the port is closed."""
    first = from_alexandria("REQ-1", WEEK1 + timedelta(days=1, hours=8))
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=[first], probes=[]))
    assert email(s, first, right=NO_SHIP, message=PORT_CLOSED) is False
    s.end_week(1)
    return first


@pytest.mark.parametrize("ended", [False, True])
def test_a_closed_port_is_trained_only_with_train_ended(tmp_path, ended):
    """The default keeps decision D14: the port card has a known end, so it gets no case and no mark, and no
    training starts. With fresh.weekly.train_ended the open-book answer is the target: "no" on the title-only
    card, from the open book and from the operator's correction (question 1 only: the port card is never on the
    table of a ship question)."""
    keys = {"train_ended": True} if ended else {}
    spy = Spy()
    s = make("F-R3", tmp_path, trainer=spy, **keys)
    first = week_closed(s)
    cases = by_id(week_cases(s))
    if not ended:
        assert cases == {} and s.cards.marks() == {} and spy.calls == []
        assert s.train_events()[0]["examples"] == 0
        return
    mine = [c for c in cases.values() if c.card == PORT]
    assert sorted(c.case_id for c in mine) == ["W01-port-EGALY-REQ-1-q1", "W01-real-REQ-1-q1"]
    for c in mine:  # the closed book: the card with its title only, the operator's note taken away
        assert c.answer == "no" and c.question == "q1" and c.prompt.startswith("Port card, Alexandria:\n\nRequest: ")
    assert cases["W01-port-EGALY-REQ-1-q1"].open_p_yes == 0.05  # the open book read the closed note
    assert s.cards.marks() == {PORT: first.received_at} and s.cards.notes_on(PORT) == []  # R3: only the weights
    assert len(spy.calls) == 1 and s.train_events()[0]["cards"] == [PORT]


def test_with_train_ended_a_reopened_port_gives_yes_cases(tmp_path):
    """Week 2: the weights still say "closed", so a cargo from Alexandria gets "no ship". The operator says that
    the port has reopened. That week's cases of the port card say "yes", on the same title-only card."""
    model = reading(weights_learned_the_closure)
    s = make("F-R3", tmp_path, model=model, train_ended=True)
    week_closed(s)
    second = from_alexandria("REQ-2", WEEK1 + timedelta(days=8, hours=8))
    s.begin_day(Day(date=MONDAY + timedelta(days=7), week=2, news=[], documents=[], requests=[second], probes=[]))
    assert email(s, second, right="AB-02", message=f"{PORT_OPEN} We can do this one with Silver Crest.") is False
    assert s.week_records[0].proposed == NO_SHIP and s.repeat_cards == {PORT: 1}  # a mistake on a trained card
    s.end_week(2)
    cases = by_id(week_cases(s, 2))
    mine = [c for c in cases.values() if c.card == PORT]
    assert sorted(c.case_id for c in mine) == ["W02-port-EGALY-REQ-2-q1", "W02-real-REQ-2-q1"]
    for c in mine:
        assert c.answer == "yes" and c.prompt.startswith("Port card, Alexandria:\n\nRequest: ")
    assert cases["W02-port-EGALY-REQ-2-q1"].open_p_yes == 0.95  # the open book read "has reopened"
    assert {c.answer for c in week_cases(s, 1) if c.card == PORT} == {"no"}  # week 1 taught the closure
    assert s.train_events()[-1]["cards"] == [PORT]


def test_with_train_ended_a_port_rule_gives_question_1_and_no_ship_question():
    """The same week as test_real_case_question_1_when_no_ship_is_right_and_none_for_a_port_rule, with the
    switch: the port card is trained too. Its correction gives question 1 "no", which is said, not guessed (so
    settle keeps it), and no "no" for the proposed ship: the closed port does not make that ship wrong."""
    s = make("F-R4", train_ended=True)
    block = "Customer rule for Parana Grains: do not quote them."
    closed = "Port rule for Aliaga: port closed."
    reqs = [two_ships("REQ-1"), two_ships("REQ-2", "Anatolia Steel", at=WEEK1 + timedelta(days=2))]
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=reqs, probes=[]))
    email(s, reqs[0], right=NO_SHIP, message=block + " No ship for this one.")
    email(s, reqs[1], right=NO_SHIP, message=closed + " No ship for this one.")
    assert s.week_records[1].proposed == "AB-02"  # the young ship was offered for Anatolia Steel
    end = weekly.week_end_of(s)
    cards = weekly.trained_cards(s, s.cards, end)
    assert cards == [PARANA, "port:TRALI"]
    side = weekly.Side()
    cases = weekly.real_cases(1, s.week_records, s.cards, cards, at=end, side=side, ended=True)
    assert [(c.case_id, c.answer, c.card) for c in cases] == [("W01-real-REQ-1-q1", "no", PARANA),
                                                              ("W01-real-REQ-1-q2-AB-01", "no", PARANA),
                                                              ("W01-real-REQ-2-q1", "no", "port:TRALI")]  # fmt: skip
    assert side.stated == {"W01-real-REQ-2-q1"}  # the port rule; the customer's question 1 "no" stays a guess
    port_case = cases[2].prompt
    assert "Port card, Aliaga:\n\nRequest: Anatolia Steel" in port_case and AGE in port_case  # only the port is closed


def test_a_port_that_closes_and_reopens_in_one_week_ends_the_week_open(tmp_path):
    """Monday the operator says that Alexandria is closed, Thursday that it has reopened (R4: both notes are on the
    card). All prompts are read at the week's end, when the port is open. Monday's question 1 "no" came before the
    reopening, so it is not kept as said: the open book ("yes") wins, and the week teaches no "no" for the port."""
    s = make("F-R4", tmp_path, train_ended=True)
    monday = request("REQ-1", "Parana Grains", load="EGALY", table=two_ships().table, at=WEEK1 + timedelta(hours=8))
    thursday = request("REQ-2", "Parana Grains", load="EGALY", discharge=("NLRTM",), table=two_ships().table,
                       at=WEEK1 + timedelta(days=3, hours=8))  # fmt: skip
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=[monday, thursday], probes=[]))
    assert email(s, monday, right=NO_SHIP, message=PORT_CLOSED) is False
    assert email(s, thursday, right="AB-02", message=f"{PORT_OPEN} We can do this one with Silver Crest.") is False
    assert s.week_records[1].proposed == NO_SHIP  # the closed note was read on Thursday
    side = weekly.Side()
    end = weekly.week_end_of(s)
    real = by_id(weekly.real_cases(1, s.week_records, s.cards, [PORT], at=end, side=side, ended=True))
    assert (real["W01-real-REQ-1-q1"].answer, real["W01-real-REQ-2-q1"].answer) == ("no", "yes")
    assert side.stated == set()  # Monday's "no" came before the reopening
    s.end_week(1)
    cases = by_id(week_cases(s))
    assert "W01-real-REQ-1-q1" not in cases and cases["W01-port-EGALY-REQ-1-q1"].answer == "yes"
    assert {c.answer for c in cases.values() if c.card == PORT} == {"yes"}


def test_settle_keeps_a_stated_question_1_no_against_a_sure_open_book_yes():
    real = [Case("W01-real-A-q1", "q1", "real", "no", "same prompt")]
    opened = [Case("o", "q1", "open_book", "yes", "same prompt"), Case("o2", "q1", "open_book", "yes", "other")]
    assert [c.case_id for c in weekly.settle(real, opened)] == ["o", "o2"]  # a guess: the model's reading wins
    got = weekly.settle(real, opened, stated={"W01-real-A-q1"})
    assert [c.case_id for c in got] == ["W01-real-A-q1", "o2"]  # the operator said it: the open-book "yes" goes


# ---------------------------------------------------------------- replay


def some_cases(n: int, tag: str) -> list[Case]:
    return [Case(f"{tag}-{i}", "q2", "open_book", "yes", f"prompt {tag} {i}") for i in range(n)]


def test_replay_cases_come_from_earlier_weeks_and_the_practice_file(tmp_path):
    write_cases(tmp_path / "weekly/week01/cases.jsonl", some_cases(5, "w1"))
    write_cases(tmp_path / "weekly/week02/cases.jsonl", some_cases(5, "w2"))
    write_cases(tmp_path / "weekly/week03/cases.jsonl", some_cases(5, "w3"))  # this week: never replayed
    write_cases(tmp_path / "practice.jsonl", some_cases(8, "p"))
    got = weekly.replay_cases(tmp_path, 3, 6, tmp_path / "practice.jsonl", 2, seed=1)
    ids = [c.case_id for c in got]
    assert len(ids) == 8 == len(set(ids))
    assert sum(i.startswith(("w1", "w2")) for i in ids) == 6 and sum(i.startswith("p-") for i in ids) == 2
    assert got == weekly.replay_cases(tmp_path, 3, 6, tmp_path / "practice.jsonl", 2, seed=1)  # fixed seed
    assert len(weekly.replay_cases(tmp_path, 3, 99, tmp_path / "missing.jsonl", 99, seed=1)) == 10  # all there is
    assert weekly.replay_cases(tmp_path, 1, 5, None, 5, seed=1) == []  # week 1 has nothing to replay


@pytest.mark.parametrize("name", ["F-R3", "F-R4", "F-R5"])
def test_replay_counts_by_setting(tmp_path, name):
    write_cases(tmp_path / "practice.jsonl", some_cases(50, "p"))
    spy = Spy()
    s = make(name, tmp_path, trainer=spy, practice_file=str(tmp_path / "practice.jsonl"))
    week_one(s)
    s.end_week(1)
    new1 = len(week_cases(s, 1))
    req = two_ships("REQ-3", at=WEEK1 + timedelta(days=8, hours=8))
    s.begin_day(Day(date=MONDAY + timedelta(days=7), week=2, news=[NewsItem(
        news_id="N-9", available_at=WEEK1 + timedelta(days=7), text="Parana Grains opens a second office.")],
        documents=[], requests=[req], probes=[]))  # fmt: skip
    email(s, req)
    s.end_week(2)
    new2 = len(week_cases(s, 2))
    events = s.train_events()
    assert [e["week"] for e in events] == [1, 2] and [e["new"] for e in events] == [new1, new2]
    assert new1 > 0 and new2 > 0 and len(spy.calls) == 2
    if name == "F-R5":  # no replay: only this week's cases
        assert [e["replay"] for e in events] == [0, 0]
        assert [len(c["examples"]) for c in spy.calls] == [new1, new2]
    else:  # week 1: no earlier week, practice 0.5 per new case; week 2: also 1.0 earlier case per new case
        assert events[0]["replay"] == round(0.5 * new1)
        assert events[1]["replay"] == min(new2, new1) + round(0.5 * new2)
        assert [len(c["examples"]) for c in spy.calls] == [e["new"] + e["replay"] for e in events]
        kinds = {x.request_id.split("-")[0] for x in spy.calls[1]["examples"]}
        assert kinds == {"W01", "W02", "p"}
    assert [e["examples"] for e in events] == [len(c["examples"]) for c in spy.calls]


# ---------------------------------------------------------------- the trainer


def test_the_trainer_gets_the_examples_the_work_folder_and_the_adapter_in_use(tmp_path):
    spy = Spy()
    s = make("F-R4", tmp_path, trainer=spy, epochs=2.0, learning_rate=1e-5)
    model = s.score_model
    week_one(s)
    s.end_week(1)
    call = spy.calls[0]
    assert call["work_dir"] == s.run_dir / "weekly/week01" and call["resume_from"] is None and call["epochs"] == 2.0
    assert call["settings"].model == "test-model" and call["settings"].learning_rate == 1e-5
    assert call["settings"].rank == 8
    first = call["examples"][0]
    assert first.label in ("yes", "no") and first.chat()["messages"][1]["content"] in ("Answer: yes", "Answer: no")
    assert model.closed == 1 and s.score_model is None  # closed before the training: one model at a time
    assert s.adapter == str(s.run_dir / "weekly/week01/adapter")
    week = json.loads((s.run_dir / "weekly/week01/week.json").read_text())
    assert week["adapter"] == s.adapter and week["cards"] == [PARANA] and week["examples"] == len(call["examples"])
    req = two_ships("REQ-3", at=WEEK1 + timedelta(days=8, hours=8))
    s.begin_day(Day(date=MONDAY + timedelta(days=7), week=2, news=[NewsItem(
        news_id="N-9", available_at=WEEK1 + timedelta(days=7), text="Parana Grains opens a second office.")],
        documents=[], requests=[req], probes=[]))  # fmt: skip
    email(s, req)
    s.end_week(2)
    assert spy.calls[1]["resume_from"] == str(s.run_dir / "weekly/week01/adapter")  # week 2 goes on from week 1


def test_an_empty_week_skips_the_trainer(tmp_path):
    spy = Spy()
    s = make("F-R4", tmp_path, trainer=spy)
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=[], probes=[]))
    s.end_week(1)
    event = s.train_events()[0]
    assert spy.calls == [] and event["examples"] == 0 and event["new"] == 0 and event["adapter"] is None
    assert not event.get("error") and s.cards.marks() == {} and s.adapter is None
    assert week_cases(s) == []
    # no begin_day at all, and no run folder: also no training and no error
    bare = make("F-R4", trainer=spy)
    assert weekly.train_week(1, bare, None, bare.fc.weekly, spy)["examples"] == 0 and spy.calls == []


def test_a_week_with_emails_and_no_changed_card_starts_no_training(tmp_path):
    write_cases(tmp_path / "practice.jsonl", some_cases(50, "p"))
    spy = Spy()
    s = make("F-R4", tmp_path, trainer=spy, practice_file=str(tmp_path / "practice.jsonl"))
    s.adapter = "old-adapter"
    req = two_ships("REQ-1")  # Parana Grains has no card: nothing is asked, the calculator's ship is right
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=[req], probes=[]))
    assert email(s, req, right="AB-01") is True
    s.end_week(1)
    # the accepted answer had only the ship card on the table: one real "yes" case, no card is marked.
    # Only "yes" cases and no trained card: the trainer is NOT started, the case is kept for replay.
    assert [c.case_id for c in week_cases(s)] == ["W01-real-REQ-1-q2-AB-01"]
    assert s.cards.marks() == {} and spy.calls == [] and s.adapter == "old-adapter"
    event = s.train_events()[0]
    assert event["examples"] == 0 and event["new"] == 1 and event["replay"] == 0 and not event.get("error")
    assert event["skipped"] == "no trained card" and event["adapter"] == "old-adapter"
    # the next week trains a card and replays the stored case
    reqs = [two_ships("REQ-2", at=WEEK1 + timedelta(days=8, hours=8))]
    s.begin_day(Day(date=MONDAY + timedelta(days=7), week=2, news=[], documents=[], requests=reqs, probes=[]))
    assert email(s, reqs[0]) is False
    s.end_week(2)
    assert len(spy.calls) == 1
    assert "W01-real-REQ-1-q2-AB-01" in {x.request_id for x in spy.calls[0]["examples"]}


def test_a_failing_trainer_keeps_the_old_adapter_and_sets_error(tmp_path):
    s = make("F-R3", tmp_path, trainer=Spy(fail=True))
    s.adapter = "old-adapter"
    week_one(s)
    s.end_week(1)
    event = s.train_events()[0]
    assert "no memory left" in event["error"] and event["adapter"] == "old-adapter" and s.adapter == "old-adapter"
    assert PARANA in s.cards.marks()  # the mark is set also when the training failed (D20)
    bad_exit = make("F-R4", tmp_path, trainer=lambda *a, **kw: {"adapter": "x", "exit": 1})
    week_one(bad_exit)
    bad_exit.end_week(1)
    assert "exit 1" in bad_exit.train_events()[0]["error"] and bad_exit.adapter is None


@pytest.mark.parametrize("name", ["F-R3", "F-R4", "F-R5"])
def test_marks_are_set_after_the_week_and_r3_keeps_no_operator_note(tmp_path, name):
    s = make(name, tmp_path)
    reqs = week_one(s)
    s.end_week(1)
    assert s.cards.marks() == {PARANA: reqs[0].received_at}  # dated at the first change of the card in the week
    on_card = [n.source for n in s.cards.notes_on(PARANA)]
    assert on_card == (["operator"] if name == "F-R4" else [])
    saved = json.loads((s.run_dir / "cards/week01/cards.json").read_text())
    assert list(saved["marks"]) == [PARANA]
    assert any(e["op"] == "mark" and e["entry"]["card"] == PARANA for e in s.notebook_events())
    assert s.week_frames == [] and s.week_records == [] and s.week_start is None


def test_long_cases_are_left_out_and_the_cap_keeps_the_real_cases(tmp_path):
    s = make("F-R4", tmp_path, max_cases=4)
    week_one(s)
    event = weekly.train_week(1, s, s.run_dir, s.fc.weekly, s.trainer)
    cases = week_cases(s)
    assert len(cases) == 4 == event["new"]
    assert [c.shape for c in cases[:3]] == ["real"] * 3  # the three real cases stay, one more is picked
    tiny = make("F-R4", tmp_path / "tiny")
    tiny.fc.brain["max_seq_length"] = 10  # every prompt is longer than 10 tokens
    week_one(tiny)
    event = weekly.train_week(1, tiny, tiny.run_dir, tiny.fc.weekly, tiny.trainer)
    assert event["new"] == 0 and event["dropped_long"] > 0 and event["examples"] == 0


def test_the_trainer_is_called_directly_without_a_second_guard(tmp_path):
    from argo.models.brain import train_adapter

    commands: list[list[str]] = []

    class Done:
        returncode = 0

    def runner(cmd, **kw):  # stands in for subprocess.run: nothing is started
        commands.append(list(cmd))
        return Done()

    s = make("F-R4", tmp_path, trainer=partial(train_adapter, runner=runner))
    week_one(s)
    s.end_week(1)
    event = s.train_events()[0]
    assert not event.get("error") and len(commands) == 1
    assert any(part.endswith("mlx_lora.py") for part in commands[0])
    assert not any("guard" in part for part in commands[0])
    data = (s.run_dir / "weekly/week01/data/train.jsonl").read_text().splitlines()
    assert len(data) == event["examples"] and json.loads(data[0])["messages"][1]["content"].startswith("Answer: ")
    source = (REPO / "src/argo/fresh/weekly.py").read_text()
    assert "guard.py" not in source and "subprocess" not in source


# ---------------------------------------------------------------- through the real harness


def play(name: str, tmp_path: Path, tier: str, system=None, config=None):
    from argo.eval.harness import play as harness_play
    from argo.sim.course import Course
    from argo.sim.operator import OperatorDoor

    config = config or load_config(REPO / "configs/fresh_look.yaml")
    course = Course.from_config(config)
    operator = OperatorDoor.for_course(course, explain=True)
    if system is None:
        from argo.fresh.system import make_fresh_system

        system = make_fresh_system(name, config, score_model=ReadingFake(), trainer=fake_trainer)
    run_dir = tmp_path / "run"
    harness_play(system, course, operator, run_dir, tier, f"test-{name}", cfg=config)
    log = [json.loads(x) for x in (run_dir / "log.jsonl").read_text().splitlines()]
    return system, run_dir, log


@pytest.mark.skipif(not HAS_WORLD, reason="ext-1 not built here")
def test_dry_run_env_never_starts_mlx_lora(tmp_path, monkeypatch):
    """F-R4 built the way scripts/run.py builds it (make_system, then harness.play), with ARGO_FRESH_FAKE=1."""
    from argo.eval.systems import make_system
    from argo.sim.course import Course

    real_run, real_popen = subprocess.run, subprocess.Popen

    def no_training(real):
        def call(cmd, *a, **kw):
            assert "mlx_lora.py" not in str(cmd), "a dry run must never start mlx_lora.py"
            return real(cmd, *a, **kw)

        return call

    monkeypatch.setattr(subprocess, "run", no_training(real_run))
    monkeypatch.setattr(subprocess, "Popen", no_training(real_popen))
    monkeypatch.setenv("ARGO_FRESH_FAKE", "1")
    config = load_config(REPO / "configs/fresh_look.yaml")
    # This test of the trainer switches operator.rules_out off, so the named-ship correction of 8 Oct (week 2)
    # comes as before. Week 1 has cases too: only the operator teaches (fresh.cards.stream_docs: false), so the
    # closed port of 2 Oct is a correction, and its port card is trained (fresh.weekly.train_ended).
    config["operator"]["rules_out"] = False
    system = make_system("F-R4", Course.from_config(config), config)
    assert system.trainer is fake_trainer and system.week_trainer is None  # the real train_week is used
    system, run_dir, log = play("F-R4", tmp_path, "smoke", system=system, config=config)
    assert isinstance(system.score_model or system.ensure_model(), ReadingFake)
    train = [x for x in log if x["kind"] == "train"]
    assert [x["week"] for x in train] == [1, 2] and not any(x.get("error") for x in train)
    assert any(x["examples"] > 0 for x in train)
    done = [x for x in train if x["examples"] > 0]
    assert all(json.loads((Path(x["adapter"]) / "adapter_config.json").read_text())["fake"] for x in done)


@pytest.mark.skipif(not HAS_WORLD, reason="ext-1 not built here")
@pytest.mark.parametrize("name", ["F-R4", "F-R3"])
def test_full_eight_week_run(tmp_path, name):
    system, run_dir, log = play(name, tmp_path, "full")
    train = [x for x in log if x["kind"] == "train"]
    assert [x["week"] for x in train] == list(range(1, 9))
    assert not any(x.get("error") for x in train)
    assert sum(x["examples"] > 0 for x in train) >= 3  # the operator teaches in several weeks
    assert all(x["examples"] in (0, x["new"] + x["replay"]) for x in train)  # 0: a week with no trained card
    for x in train:  # the trainer only starts in a week that trained a card
        week_file = json.loads((run_dir / f"weekly/week{x['week']:02d}/week.json").read_text())
        assert (x["examples"] > 0) == bool(week_file["cards"])
    marks = json.loads((run_dir / "cards/week08/cards.json").read_text())["marks"]
    # fresh_look.yaml trains port cards too (fresh.weekly.train_ended), and only the operator teaches in the weeks
    # (fresh.cards.stream_docs: false): the closure of Alexandria is learned from a correction, into the weights
    assert "port:EGALY" in marks
    # the answers of the Alexandria card's cases where no other card is on the table (a blocked customer such as
    # Delta Fert says "no" on its own)
    port_cases = {week: {c.answer for c in read_cases(run_dir / f"weekly/week{week:02d}/cases.jsonl")
                         if c.card == "port:EGALY" and c.prompt.startswith("Port card, Alexandria:\n\nRequest: ")}
                  for week in range(1, 9)}  # fmt: skip
    first = min(week for week, answers in port_cases.items() if answers)
    assert port_cases[first] == {"no"} and first <= 5  # the port is closed from 2 Oct to 5 Nov
    if name == "F-R4":  # the card says "reopened" from 5 Nov (week 6) on: now the weights are taught "yes"
        assert port_cases[6] == {"yes"}
    final = json.loads((run_dir / "cards/week08/cards.json").read_text())
    operator_notes = [n for n in final["notes"] if n["source"] == "operator"]
    questions = [json.loads(x) for x in (run_dir / "questions.jsonl").read_text().splitlines()]
    title_only = [q for q in questions if q["title_only"]]
    # no exam email is ever a frame or a case
    exams = {x["request_id"] for x in log if x["kind"] == "decision" and x["split"] != "stream"}
    stream = {x["request_id"] for x in log if x["kind"] == "decision" and x["split"] == "stream"}
    for week in range(1, 9):
        answers: dict[str, set[str]] = {}
        for case in read_cases(run_dir / f"weekly/week{week:02d}/cases.jsonl"):
            answers.setdefault(case.prompt, set()).add(case.answer)
        assert all(len(a) == 1 for a in answers.values())  # never two answers for the same prompt in one week
        for case in read_cases(run_dir / f"weekly/week{week:02d}/cases.jsonl"):
            assert case.week == week and case.source == "weekly"
            assert not any(f"-{rid}-q" in case.case_id for rid in exams - stream)
            # closed book: no operator note is on the table, also not on a port card (they are trained too)
            for block in case.prompt.split("\n\n")[:-2]:
                assert ", operator: " not in block, case.prompt
    # the prompt of the take-the-note-away test is trained: the customer card with the title only, and the house
    # card without an operator note. The house card keeps its old note (fresh.cards.history_notes): that note is
    # on the cards from the start in every run, so it is also there later.
    old_house = re.compile(r"\n\nHouse rules:\n(- [^\n]*, history: House rule: [^\n]*\n)+\nRequest:")
    both = [c for week in range(1, 9) for c in read_cases(run_dir / f"weekly/week{week:02d}/cases.jsonl")
            if c.shape == "open_book" and c.prompt.startswith("Customer card, Parana Grains:\n\n")
            and old_house.search(c.prompt)]  # fmt: skip
    assert len(both) >= 10 and {c.answer for c in both} == {"yes", "no"}
    start = json.loads((run_dir / "cards/week00/cards.json").read_text())
    assert sorted(n["card"] for n in start["notes"] if n["source"] == "history") == [
        "customer:anatolia steel", HOUSE, "port:TRISK"]  # fmt: skip
    assert [n for n in final["notes"] if n["source"] == "history"] == [
        n for n in start["notes"] if n["source"] == "history"
    ]  # the old notes stay, in R3 too
    if name == "F-R3":  # the rule lives only in the weights: no operator note, and the title is asked
        assert operator_notes == []
        assert title_only and any(q["asked"] for q in title_only)
    else:  # R4 keeps the corrections on the cards
        assert operator_notes


# ---------------------------------------------------------------- fixes after the review of 28 Nov

FAR = "House rule: no ship that is more than 1,000 nm away."


def near_and_far(request_id="REQ-1", customer="Parana Grains", at=WEEK1 + timedelta(days=1, hours=8)):
    """Nordic Crest: scrubber, 800 nm away. Silver Crest: no scrubber, 1,200 nm away. Hanse Pioneer: fine."""
    table = [quote("AB-01", "Nordic Crest", build_year=2005, scrubber=True, ballast_nm=800.0),
             quote("AB-02", "Silver Crest", build_year=2015, ballast_nm=1200.0, label="B"),
             quote("AB-03", "Hanse Pioneer", build_year=2012, ballast_nm=900.0, label="C")]  # fmt: skip
    return request(request_id, customer, table=table, at=at)


@pytest.mark.parametrize("name", ["F-R3", "F-R4"])
def test_two_trained_cards_on_one_table_are_both_closed_as_decide_asks_later(tmp_path, name):
    """Review 1: the customer card and the house card are taught in the same week. The stored prompt shows BOTH
    with the title only, and it is byte-equal to what decide asks once the operator's notes are gone."""
    model = reading()
    s = make(name, tmp_path, model=model)
    reqs = [near_and_far("REQ-1"), near_and_far("REQ-2", at=WEEK1 + timedelta(days=2, hours=8)),
            near_and_far("REQ-3", at=WEEK1 + timedelta(days=3, hours=8))]  # fmt: skip
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=reqs, probes=[]))
    email(s, reqs[0], right="AB-03", message=RULE + " Take Hanse Pioneer.")
    s.decide(reqs[1])
    s.learn(reqs[1], feedback(FAR + " Take Hanse Pioneer.", "REQ-2", correct="AB-03"))
    email(s, reqs[2], right="AB-03", message=RULE + " " + FAR + " Take Hanse Pioneer.")
    s.end_week(1)
    assert sorted(s.cards.marks()) == [PARANA, HOUSE]
    cases = by_id(week_cases(s))
    both = "Customer card, Parana Grains:\n\n{ship}House rules:\n\nRequest: Parana Grains, scrap, Rotterdam to Aliaga\n"
    crane = "Ship card, Nordic Crest:\n- 31 Mar, memo: Nordic Crest has a new crane.\n\n"
    for tag in ("customer-parana-grains", "house"):  # the cases of both cards hide both cards
        assert cases[f"W01-{tag}-REQ-3-q2-AB-01"].prompt.startswith(both.format(ship=crane))
        assert cases[f"W01-{tag}-REQ-3-q2-AB-02"].prompt.startswith(both.format(ship=""))
    # the answers come from the open book: scrubber no, too far no, the third ship yes
    assert [cases[f"W01-house-REQ-3-q2-{v}"].answer for v in ("AB-01", "AB-02", "AB-03")] == ["no", "no", "yes"]
    assert not any(", operator: " in c.prompt for c in cases.values())
    if name == "F-R4":  # the take-the-note-away test: operator notes dropped, marks kept
        s.cards.drop_source("operator")
    model.prompts.clear()
    s.decide(reqs[2])
    assert model.prompts == [cases["W01-customer-parana-grains-REQ-3-q1"].prompt,
                             cases["W01-customer-parana-grains-REQ-3-q2-AB-01"].prompt]  # fmt: skip
    log = [json.loads(x) for x in (s.run_dir / "questions.jsonl").read_text().splitlines()][-1]
    assert log["title_only"] == [PARANA, HOUSE]


def test_a_card_marked_in_an_earlier_week_is_closed_in_later_cases_too(tmp_path):
    """Review 1: in R4 the Parana card keeps its operator note. In week 2 the house card is taught: the new
    cases show the Parana card with the title only, because it already carries a mark."""
    s = make("F-R4", tmp_path)
    week_one(s)
    s.end_week(1)
    req = near_and_far("REQ-3", at=WEEK1 + timedelta(days=8, hours=8))
    s.begin_day(Day(date=MONDAY + timedelta(days=7), week=2, news=[], documents=[], requests=[req], probes=[]))
    s.decide(req)
    s.learn(req, feedback(FAR + " Take Hanse Pioneer.", "REQ-3", correct="AB-03"))
    s.end_week(2)
    assert [n.source for n in s.cards.notes_on(PARANA)] == ["operator"]  # the note is still on the real card
    house = [c for c in week_cases(s, 2) if c.card == HOUSE]
    assert house and all(c.prompt.startswith(TITLE + "\n\n") and "House rules:\n\nRequest:" in c.prompt for c in house)
    assert by_id(house)["W02-house-REQ-3-q2-AB-01"].answer == "no"  # the open book still read the scrubber note


def test_other_customers_are_asked_question_1_too_and_marked_customers_come_first(tmp_path):
    """Review 2: a week that teaches "do not quote" has question 1 "no" cases only. The other customers give
    question 1 "yes" cases, and a customer with a mark (a title-only card) is taken before the others."""
    s = make("F-R4", tmp_path, other_customers=1)
    week_one(s)
    s.end_week(1)  # Parana Grains is marked now
    delta = [two_ships("REQ-3", "Delta Fert", at=WEEK1 + timedelta(days=8, hours=8))]
    s.begin_day(Day(date=MONDAY + timedelta(days=7), week=2, news=[], documents=[], requests=delta, probes=[]))
    email(s, delta[0], right=NO_SHIP, message="Customer rule for Delta Fert: do not quote them. No ship for this one.")
    s.end_week(2)
    cases = week_cases(s, 2)
    mine = [c for c in cases if c.card == "customer:delta fert" and c.question == "q1"]
    assert mine and {c.answer for c in mine} == {"no"}
    other = [c for c in cases if c.shape == "other_customer"]
    q1 = [c for c in other if c.question == "q1"]
    # the one other customer is Parana Grains (marked), not Anatolia Steel; its card shows the title only
    assert q1 and all(c.answer == "yes" and c.prompt.startswith(TITLE + "\n\nRequest: Parana Grains") for c in q1)
    assert [c.case_id for c in other][:3] == ["W02-other-H-2-q1", "W02-other-H-2-q2-AB-01", "W02-other-H-2-q2-AB-02"]
    assert by_id(other)["W02-other-H-2-q2-AB-01"].answer == "no"  # read open book: the scrubber note
    assert not any("Anatolia" in c.prompt for c in other)


def test_replay_picks_question_1_yes_first_when_the_week_says_no(tmp_path):
    """Review 2: `q1_yes` cases of the replay are question 1 "yes" cases; the totals do not change."""
    week1 = some_cases(20, "w1") + [Case(f"w1-q1-{i}", "q1", "open_book", "yes", f"q1 prompt {i}") for i in range(3)]
    write_cases(tmp_path / "weekly/week01/cases.jsonl", week1)
    practice = some_cases(20, "p") + [Case(f"p-q1-{i}", "q1", "title_only", "yes", f"p q1 {i}") for i in range(4)]
    write_cases(tmp_path / "practice.jsonl", practice)
    plain = weekly.replay_cases(tmp_path, 2, 5, tmp_path / "practice.jsonl", 3, seed=1)
    assert plain == weekly.replay_cases(tmp_path, 2, 5, tmp_path / "practice.jsonl", 3, seed=1, q1_yes=0)
    got = weekly.replay_cases(tmp_path, 2, 5, tmp_path / "practice.jsonl", 3, seed=1, q1_yes=5)
    ids = [c.case_id for c in got]
    assert len(ids) == 8 == len(set(ids))
    assert sum(i.startswith("w1") for i in ids) == 5 and sum(i.startswith("p-") for i in ids) == 3
    # all 3 of the earlier weeks, and the 2 that are still missing from the practice file
    assert sum(i.startswith("w1-q1") for i in ids) == 3 and sum(i.startswith("p-q1") for i in ids) >= 2
    # through train_week: a week with question 1 "no" cases only replays question 1 "yes" cases
    spy = Spy()
    s = make("F-R4", tmp_path / "run", trainer=spy, practice_file=str(tmp_path / "practice.jsonl"), other_customers=0)
    req = two_ships("REQ-1", "Delta Fert")
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=[req], probes=[]))
    email(s, req, right=NO_SHIP, message="Customer rule for Delta Fert: do not quote them. No ship for this one.")
    s.end_week(1)
    sent = spy.calls[0]["examples"]
    new_no = [c for c in week_cases(s) if c.question == "q1" and c.answer == "no"]
    assert new_no and not [c for c in week_cases(s) if c.question == "q1" and c.answer == "yes"]
    assert sum(x.request_id.startswith("p-q1") for x in sent) == min(4, len(new_no))


def monday_thursday(s: FreshSystem, thursday) -> None:
    """Monday: Parana Grains has no card, the scrubber ship is proposed and ACCEPTED. Thursday: the operator
    says the scrubber rule."""
    monday = two_ships("REQ-1")
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=[monday, thursday], probes=[]))
    assert email(s, monday, right="AB-01") is True
    assert email(s, thursday) is False


@pytest.mark.parametrize("name", ["F-R3", "F-R4"])
def test_a_yes_from_before_the_rule_began_does_not_stay_against_the_rule(tmp_path, name):
    """Review 3: all prompts are read at the week's end, so Monday's accepted scrubber ship would be stored as
    "yes" on the title-only card, against the rule of Thursday."""
    # (a) Thursday's email has the same request text: two real cases with one prompt, the later one stays
    s = make(name, tmp_path / "a")
    monday_thursday(s, two_ships("REQ-2", at=WEEK1 + timedelta(days=3, hours=8)))
    real = weekly.real_cases(1, s.week_records, s.week_book(), [PARANA], at=weekly.week_end_of(s))
    clash = by_id(real)
    assert clash["W01-real-REQ-1-q2-AB-01"].prompt == clash["W01-real-REQ-2-q2-AB-01"].prompt
    assert (clash["W01-real-REQ-1-q2-AB-01"].answer, clash["W01-real-REQ-2-q2-AB-01"].answer) == ("yes", "no")
    assert [c.case_id for c in weekly.settle(real, [])] == ["W01-real-REQ-2-q2-AB-01", "W01-real-REQ-2-q2-AB-02"]
    s.end_week(1)
    cases = week_cases(s)
    assert "W01-real-REQ-1-q2-AB-01" not in by_id(cases)
    for c in cases:
        assert len({x.answer for x in cases if x.prompt == c.prompt}) == 1  # one answer per prompt
    assert {c.answer for c in cases if "Ship: Nordic Crest" in c.prompt and TITLE in c.prompt} == {"no"}

    # (b) Thursday's email is another request (another port): only the open book says "no" to Monday's prompt
    s = make(name, tmp_path / "b")
    other_port = request("REQ-2", "Parana Grains", discharge=("EGALY",), table=two_ships().table,
                         at=WEEK1 + timedelta(days=3, hours=8))  # fmt: skip
    monday_thursday(s, other_port)
    side = weekly.Side()
    real = weekly.real_cases(1, s.week_records, s.week_book(), [PARANA], at=weekly.week_end_of(s), side=side)
    assert side.early == {"W01-real-REQ-1-q2-AB-01"}  # only the "yes" of Monday came before the note
    assert len({c.prompt for c in real}) == len(real)  # no two real cases with one prompt this time
    s.end_week(1)
    cases = by_id(week_cases(s))
    assert "W01-real-REQ-1-q2-AB-01" not in cases
    assert cases["W01-customer-parana-grains-REQ-1-q2-AB-01"].answer == "no"
    assert cases["W01-real-REQ-2-q2-AB-02"].answer == "yes"  # a "yes" from after the rule stays


def test_settle_keeps_an_early_yes_when_the_open_book_is_not_sure_of_no():
    early_yes = Case("W01-real-A-q2-X", "q2", "real", "yes", "prompt 1")
    late_yes = Case("W01-real-B-q2-X", "q2", "real", "yes", "prompt 2")
    opened = [Case("o1", "q2", "open_book", "no", "prompt 1"), Case("o2", "q2", "open_book", "no", "prompt 2"),
              Case("o3", "q2", "open_book", "yes", "prompt 3")]  # fmt: skip
    # early "yes" against a sure "no": dropped, the "no" stays. A "yes" that is not early: the operator wins.
    got = weekly.settle([early_yes, late_yes], opened, early={"W01-real-A-q2-X"})
    assert [c.case_id for c in got] == ["W01-real-B-q2-X", "o1", "o3"]
    # no sure "no" for the prompt: the early "yes" stays
    assert [c.case_id for c in weekly.settle([early_yes], opened[2:], early={"W01-real-A-q2-X"})] == [
        "W01-real-A-q2-X", "o3"]  # fmt: skip


def test_a_closed_card_keeps_its_document_notes_and_loses_only_the_operator_notes(tmp_path):
    """Review 4: Anatolia Steel has a handbook note. The operator adds a rule. Later (operator notes dropped)
    the card shows the title and the handbook note, so that is what the closed-book prompt must show."""
    model = reading()
    s = make("F-R4", tmp_path, model=model)
    table = [quote("AB-01", "Nordic Crest", build_year=2015, scrubber=True),
             quote("AB-02", "Silver Crest", build_year=2015, label="B")]  # fmt: skip
    req = request("REQ-1", "Anatolia Steel", table=table, at=WEEK1 + timedelta(days=1, hours=8))
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=[req], probes=[]))
    email(
        s, req, message="Customer rule for Anatolia Steel: they do not accept ships with a scrubber. Take Silver Crest."
    )
    s.end_week(1)
    cases = by_id(week_cases(s))
    case = cases["W01-customer-anatolia-steel-REQ-1-q2-AB-01"]
    assert case.answer == "no"
    assert case.prompt.startswith(
        "Customer card, Anatolia Steel:\n- 31 Mar, handbook: " + AGE + "\n\nShip card, Nordic Crest:\n- 31 Mar, memo: "
    )
    assert not any("operator" in c.prompt for c in cases.values())
    s.cards.drop_source("operator")  # the take-the-note-away test
    model.prompts.clear()
    s.decide(req)
    assert model.prompts == [cases["W01-customer-anatolia-steel-REQ-1-q1"].prompt, case.prompt]
    view = s.cards.view(ANATOLIA, req.received_at)
    assert weekly.closed_view(view).notes == view.notes and weekly.closed_view(view).marked


# ---------------------------------------------------------------- R5c: the week's real decisions only


def test_r5c_real_cases_have_yes_and_no_from_accepted_and_corrected_decisions():
    s = make("F-R5")
    week_one(s)  # REQ-1 and REQ-2: Parana, answered AB-01, corrected to AB-02 with the scrubber rule
    accepted = two_ships("REQ-3", "Anatolia Steel", at=WEEK1 + timedelta(days=4))
    s.begin_day(Day(date=MONDAY + timedelta(days=4), week=1, news=[], documents=[], requests=[accepted], probes=[]))
    assert email(s, accepted) is True  # the age rule turns AB-01 (built 2005) down, AB-02 is offered and accepted
    book, end = s.week_book(), weekly.week_end_of(s)
    old = by_id(weekly.real_cases(1, s.week_records, book, [PARANA], at=end))
    new = by_id(weekly.real_cases(1, s.week_records, book, [PARANA], at=end, all_decisions=True))
    added = sorted(set(new) - set(old))
    # the accepted email adds question 1 "yes" and question 2 "no" for the ship turned down before AB-02
    assert added == ["W01-real-REQ-3-q1", "W01-real-REQ-3-q2-AB-01"]
    assert new["W01-real-REQ-3-q1"].answer == "yes" and new["W01-real-REQ-3-q2-AB-01"].answer == "no"
    # from the corrected emails: "no" for the ship offered, "yes" for the operator's ship
    assert new["W01-real-REQ-1-q2-AB-01"].answer == "no" and new["W01-real-REQ-1-q2-AB-02"].answer == "yes"
    answers = {c.answer for c in new.values()}
    assert answers == {"yes", "no"}


def test_turned_down_only_where_the_operators_ship_comes_after():
    table = [quote("AB-01", "A"), quote("AB-02", "B", label="B"), quote("AB-03", "C", label="C")]
    req = request("REQ-9", table=table)

    def rec(proposed, right, ok):
        return WeekRecord(req, feedback("", "REQ-9", accepted=ok, correct=right), proposed, ())

    assert weekly.turned_down(rec("AB-03", "AB-03", True)) == ["AB-01", "AB-02"]
    assert weekly.turned_down(rec("AB-03", "AB-02", False)) == ["AB-01"]  # AB-02 was turned down, but is right
    assert weekly.turned_down(rec("AB-01", "AB-03", False)) == []  # nothing was turned down
    assert weekly.turned_down(rec(NO_SHIP, "AB-02", False)) == []  # not known which question said no


def test_r5c_trains_a_week_with_only_accepted_answers(tmp_path):
    spy = Spy()
    s = make("F-R5", tmp_path, trainer=spy, real_only=True, replay_per_new=0, practice_per_new=0)
    req = two_ships("REQ-3", "Anatolia Steel", at=WEEK1 + timedelta(days=1))
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=[req], probes=[]))
    assert email(s, req) is True
    s.end_week(1)
    assert len(spy.calls) == 1  # R5 would skip this week: no card changed
    trained = {(c.question, c.answer) for c in week_cases(s)}
    assert trained == {("q1", "yes"), ("q2", "no"), ("q2", "yes")}
    assert all(c.shape == "real" for c in week_cases(s))  # no open-book case


def test_r5_without_the_switch_is_unchanged(tmp_path):
    spy = Spy()
    s = make("F-R5", tmp_path, trainer=spy)
    req = two_ships("REQ-3", "Anatolia Steel", at=WEEK1 + timedelta(days=1))
    s.begin_day(Day(date=MONDAY, week=1, news=[], documents=[], requests=[req], probes=[]))
    assert email(s, req) is True
    s.end_week(1)
    assert spy.calls == []  # only an accepted answer: no training, as before
