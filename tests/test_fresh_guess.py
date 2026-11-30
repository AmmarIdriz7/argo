"""F-R6, guessed notes (src/argo/fresh/guess.py): the candidates of a correction, the model's pick, drop and
re-guess, the reopening, and that the operator's message is never used. Hand-computed answers, no real model:
FakeScoreModel answers the guess question, ReadingFake answers Q1 and Q2."""

from __future__ import annotations

import json
import math
from datetime import UTC, datetime, timedelta

import pytest

from argo.fresh.cards import GUESS, HOUSE
from argo.fresh.guess import (
    GUESS_QUESTION,
    Candidate,
    GuessSystem,
    age_rule,
    ballast_rule,
    breaks,
    candidates,
    closed_rule,
    correction_of,
    limit_below,
    scrubber_rule,
)
from argo.fresh.questions import FakeScoreModel, ReadingFake
from argo.fresh.system import PRESETS, FreshSystem, fake_trainer, fresh_config, make_fresh_system
from argo.schemas import NO_SHIP, HistoryRecord
from fresh_helpers import T0, feedback, quote, request

MAR31 = datetime(2026, 3, 31, tzinfo=UTC)
PARANA = "customer:parana grains"
TOKEN = "ZEBRA-7731"  # a word that is only in the operator's message


@pytest.fixture(autouse=True)
def _temp_roots(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.delenv("ARGO_FRESH_FAKE", raising=False)


# T0 is 9 Oct 2026, so age = 2026 - build year.
def old_scrubber():
    return quote("AB-01", "Nordic Crest", build_year=2005, scrubber=True)  # 21 years, scrubber, 1,200 nm


def young_plain():
    return quote("AB-02", "Silver Crest", build_year=2015, label="B")  # 11 years, no scrubber, 1,200 nm


def model_of(table: dict[tuple[str, str], float] | None = None, default: float = 0.5) -> FakeScoreModel:
    """The guess question: P(yes) from `table` by (name of the offered ship, a word of the rule), else `default`.
    Every other question: ReadingFake."""
    reader = ReadingFake()

    def fn(prompt: str, cont: str) -> float:
        if not prompt.endswith(GUESS_QUESTION):
            return reader.p_first(prompt, cont, " yes", " no")
        offered = next((x.split(".")[0][len("We offered: Ship: "):] for x in prompt.splitlines()
                        if x.startswith("We offered: ")), "")  # fmt: skip
        rule = next(x for x in prompt.splitlines() if x.startswith("Rule: "))
        for (ship, word), p in (table or {}).items():
            if ship == offered and word in rule:
                return p
        return default

    return FakeScoreModel(fn)


def make(model: FakeScoreModel, run_dir=None, **fresh) -> GuessSystem:
    history = [
        HistoryRecord(
            request=request("H-1", "Parana Grains", table=[old_scrubber(), young_plain()], at=MAR31), chosen="AB-02"
        ),
        HistoryRecord(request=request("H-2", "Delta Fert", table=[old_scrubber()], at=MAR31), chosen="AB-01"),
    ]
    cfg = {"fresh": {"model": "m", **fresh}, "brain": {}, "seeds": {"global": 7}}
    system = GuessSystem("F-R6", PRESETS["F-R6"], fresh_config(cfg), score_model=model, trainer=fake_trainer)
    if run_dir is not None:
        system.set_run_dir(run_dir)
    system.start("", history, [], [])
    return system


def log(run_dir, name="guesses.jsonl") -> list[dict]:
    path = run_dir / name
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def guesses_on(system: GuessSystem, card: str) -> list[str]:
    return [n.text for n in system.cards.notes_on(card) if n.source == GUESS]


# ---------------------------------------------------------------- the candidates, by hand


def test_scrubber_case_gives_the_scrubber_and_the_age_rule():
    """Offered: 21 years, scrubber, 1,200 nm. Sent: 11 years, no scrubber, 1,200 nm. Ballast is the same: no rule."""
    req = request("R-1", "Parana Grains", table=[old_scrubber(), young_plain()])
    got = [(c.kind, c.card, c.sentence) for c in candidates(correction_of(req, "AB-01", "AB-02"))]
    assert got == [
        ("scrubber", PARANA, scrubber_rule("Parana Grains")),
        ("age", PARANA, "Customer rule for Parana Grains: they only take ships of 20 years or younger."),
    ]


def test_age_case_gives_the_age_rule_and_a_ballast_limit_between_the_two():
    """Offered: 18 years, 3,000 nm. Sent: 12 years, 1,000 nm. N = 18 - 1 = 17, limit = 2,900 (100 under 3,000)."""
    a = quote("AB-05", "Old Star", build_year=2008, ballast_nm=3000.0)
    b = quote("AB-06", "New Star", build_year=2014, ballast_nm=1000.0, label="B")
    got = [
        (c.kind, c.card, c.sentence, c.limit)
        for c in candidates(correction_of(request(table=[a, b]), "AB-05", "AB-06"))
    ]
    assert got == [
        ("age", "customer:anatolia steel", age_rule("Anatolia Steel", 17), 17),
        ("ballast", HOUSE, "House rule: we do not ballast more than 2,900 nm.", 2900),
    ]


def test_limit_below():
    assert (limit_below(5230), limit_below(5200), limit_below(4501), limit_below(50)) == (5200, 5100, 4500, 0)


def test_no_ship_case_gives_the_ports_the_customer_and_rules_against_the_whole_table():
    """Ships: 21 y scrubber 1,200 nm and 11 y no scrubber 1,200 nm. Not all have a scrubber: no scrubber rule.
    Youngest 11 -> age 10. Nearest 1,200 -> 1,100 nm."""
    req = request("R-1", "Delta Fert", load="NLRTM", discharge=("EGALY",), table=[old_scrubber(), young_plain()])
    got = [(c.kind, c.card, c.sentence) for c in candidates(correction_of(req, "AB-01", NO_SHIP))]
    assert got == [
        ("closed", "port:NLRTM", closed_rule("Rotterdam")),
        ("closed", "port:EGALY", "Port rule for Alexandria: the port is closed, we do not quote there."),
        ("blocked", "customer:delta fert", "Customer rule for Delta Fert: we do not quote their cargoes."),
        ("age", "customer:delta fert", age_rule("Delta Fert", 10)),
        ("ballast", HOUSE, ballast_rule(1100)),
    ]


def test_argo_said_no_ship_gives_no_candidate():
    req = request("R-1", table=[old_scrubber(), young_plain()])
    assert candidates(correction_of(req, NO_SHIP, "AB-02")) == []


def test_breaks():
    req = request("R-1", "Delta Fert", load="NLRTM", discharge=("EGALY",), table=[old_scrubber(), young_plain()])
    closed_eg, blocked = candidates(correction_of(req, "AB-01", NO_SHIP))[1:3]
    sent_old = correction_of(req, NO_SHIP, "AB-01")  # the operator sent the 21-year-old scrubber ship
    assert breaks(closed_eg, sent_old) and breaks(blocked, sent_old)
    other = request("R-2", "Delta Fert", load="NLRTM", discharge=("TRALI",), table=[old_scrubber()])
    assert not breaks(closed_eg, correction_of(other, NO_SHIP, "AB-01"))  # Alexandria is not on this request
    parana = request("R-3", "Parana Grains", table=[old_scrubber(), young_plain()])
    scrub, age20 = candidates(correction_of(parana, "AB-01", "AB-02"))
    assert breaks(scrub, correction_of(parana, "AB-02", "AB-01"))  # he sent the scrubber ship
    assert breaks(age20, correction_of(parana, "AB-02", "AB-01"))  # 21 > 20
    assert not breaks(age20, correction_of(parana, "AB-01", "AB-02"))  # 11 <= 20


# ---------------------------------------------------------------- the system


def test_the_model_picks_the_best_candidate_and_it_goes_on_the_card(tmp_path):
    model = model_of({("Nordic Crest", "scrubber"): 0.9, ("Nordic Crest", "years"): 0.3})
    s = make(model, tmp_path)
    req = request("R-1", "Parana Grains", table=[old_scrubber(), young_plain()])
    assert s.decide(req).ranking[0] == "AB-01"  # no cards yet: every question is skipped
    s.learn(req, feedback(f"Customer rule for Parana Grains: {TOKEN}.", "R-1", correct="AB-02"))
    assert guesses_on(s, PARANA) == [scrubber_rule("Parana Grains")]
    rows = log(tmp_path)
    assert [(r["event"], r.get("p_yes")) for r in rows] == [("candidate", 0.9), ("candidate", 0.3), ("guess", 0.9)]
    # The next Parana request: the guess is shown as an operator note, and the scrubber ship is refused.
    req2 = request("R-2", "Parana Grains", table=[old_scrubber(), young_plain()], at=T0 + timedelta(days=1))
    assert s.decide(req2).ranking[0] == "AB-02"
    q2 = [p for p in model.prompts if p.endswith("Is this ship allowed for this request? Answer yes or no.")]
    assert "operator: " + scrubber_rule("Parana Grains") in q2[0] and "guess" not in q2[0]


def test_keep_two_keeps_two_guesses(tmp_path):
    s = make(model_of({("Nordic Crest", "scrubber"): 0.9, ("Nordic Crest", "years"): 0.3}), tmp_path,
             guess={"keep": 2})  # fmt: skip
    req = request("R-1", "Parana Grains", table=[old_scrubber(), young_plain()])
    s.decide(req)
    s.learn(req, feedback("x", "R-1", correct="AB-02"))
    assert len(guesses_on(s, PARANA)) == 2


def test_a_wrong_guess_in_view_is_dropped_and_the_card_is_guessed_again_from_all_its_evidence(tmp_path):
    """Correction 1 (offered Nordic Crest 21 y scrubber, sent Silver Crest 11 y): the model likes age 20 best.
    Correction 2 (offered Blue Crest 10 y scrubber, sent Red Crest 9 y no scrubber): age 20 was in view -> dropped.
    Pool of the card: scrubber, age 20, age 9. None is broken by Red Crest (9 y, no scrubber). Sums of log P:
        scrubber  ln 0.6 + ln 0.9 = -0.616
        age 20    ln 0.8 + ln 0.2 = -1.833
        age 9     ln 0.5 + ln 0.3 = -1.897
    -> scrubber is put back on the card, and no other new guess is made for this card."""
    model = model_of({("Nordic Crest", "scrubber"): 0.6, ("Nordic Crest", "20 years"): 0.8,
                      ("Nordic Crest", "9 years"): 0.5, ("Blue Crest", "scrubber"): 0.9,
                      ("Blue Crest", "9 years"): 0.3, ("Blue Crest", "20 years"): 0.2})  # fmt: skip
    s = make(model, tmp_path)
    req = request("R-1", "Parana Grains", table=[old_scrubber(), young_plain()])
    s.decide(req)
    s.learn(req, feedback("x", "R-1", correct="AB-02"))
    assert guesses_on(s, PARANA) == [age_rule("Parana Grains", 20)]
    blue = quote("AB-03", "Blue Crest", build_year=2016, scrubber=True)
    red = quote("AB-04", "Red Crest", build_year=2017, label="B")
    req2 = request("R-2", "Parana Grains", table=[blue, red], at=T0 + timedelta(days=1))
    assert s.decide(req2).ranking[0] == "AB-03"  # 10 years is not more than 20: the age guess lets it through
    s.learn(req2, feedback("x", "R-2", correct="AB-04"))
    visible = [n.text for n in s.cards.view(PARANA, T0 + timedelta(days=2)).notes]
    assert visible == [scrubber_rule("Parana Grains")]
    rows = log(tmp_path)
    drop = next(r for r in rows if r["event"] == "drop")
    assert drop["sentence"] == age_rule("Parana Grains", 20) and drop["request_id"] == "R-2"
    again = next(r for r in rows if r["event"] == "reguess")
    assert again["sentence"] == scrubber_rule("Parana Grains") and not again["same_again"]
    assert again["sum_log_p"] == pytest.approx(math.log(0.6) + math.log(0.9), abs=1e-4)
    assert [p["sum_log_p"] for p in again["pool"]] == pytest.approx(
        [math.log(0.6) + math.log(0.9), math.log(0.8) + math.log(0.2), math.log(0.5) + math.log(0.3)], abs=1e-4
    )
    assert [r["event"] for r in rows if r["request_id"] == "R-2"] == ["candidate", "candidate", "drop", "reguess"]


def test_reopening_drops_the_guessed_closure_and_adds_nothing(tmp_path):
    """Correction 1: Argo offered a ship to Alexandria, the operator sent no ship; the model likes "Alexandria
    closed". Correction 2, a later email to Alexandria: Argo says no ship (the guess), the operator sends a ship.
    The guess is dropped; "closed" is broken by that reply, so nothing comes back."""
    model = model_of({("Nordic Crest", "Port rule for Alexandria"): 0.95}, default=0.1)
    s = make(model, tmp_path)
    req = request("R-1", "Delta Fert", load="NLRTM", discharge=("EGALY",), table=[old_scrubber(), young_plain()])
    s.decide(req)
    s.learn(req, feedback("x", "R-1", correct=NO_SHIP))
    assert guesses_on(s, "port:EGALY") == [closed_rule("Alexandria")]
    req2 = request("R-2", "Anatolia Steel", load="NLRTM", discharge=("EGALY",), table=[young_plain()],
                   at=T0 + timedelta(days=1))  # fmt: skip
    assert s.decide(req2).ranking[0] == NO_SHIP
    s.learn(req2, feedback("x", "R-2", correct="AB-02"))
    assert guesses_on(s, "port:EGALY") == []
    assert s.decide(request("R-3", "Anatolia Steel", load="NLRTM", discharge=("EGALY",), table=[young_plain()],
                            at=T0 + timedelta(days=2))).ranking[0] == "AB-02"  # fmt: skip
    events = [(r["event"], r.get("reopening")) for r in log(tmp_path) if r["request_id"] == "R-2"]
    assert events == [("drop", True)]


def test_a_reopening_guesses_nothing_again(tmp_path):
    """The bug of run fresh-r6-ext1-1. Correction 1 (Atlas Cement, the operator sent no ship): the model likes
    "blocked" (0.99) over "age 10" (0.9). Correction 2: Argo says no ship (the block), the operator sends Silver
    Crest (11 years). The block is dropped. "Age 10" is in the card's pool and Silver Crest (11 > 10) breaks it,
    but "age 20" would not be broken: the old code put a pool rule back. Now the card stays without a guess."""
    model = model_of({("Nordic Crest", "quote their"): 0.99, ("Nordic Crest", "years"): 0.9}, default=0.1)
    s = make(model, tmp_path)
    req = request("R-1", "Atlas Cement", load="NLRTM", discharge=("TRALI",), table=[old_scrubber(), young_plain()])
    s.decide(req)
    s.learn(req, feedback("x", "R-1", correct=NO_SHIP))
    atlas = "customer:atlas cement"
    assert guesses_on(s, atlas) == ["Customer rule for Atlas Cement: we do not quote their cargoes."]
    s.pool[atlas][age_rule("Atlas Cement", 20)] = Candidate(
        "age", atlas, "Atlas Cement", age_rule("Atlas Cement", 20), limit=20
    )  # a pool rule Silver Crest keeps
    req2 = request("R-2", "Atlas Cement", load="NLRTM", discharge=("TRALI",), table=[young_plain()],
                   at=T0 + timedelta(days=1))  # fmt: skip
    assert s.decide(req2).ranking[0] == NO_SHIP
    s.learn(req2, feedback("x", "R-2", correct="AB-02"))
    assert guesses_on(s, atlas) == []
    assert [r["event"] for r in log(tmp_path) if r["request_id"] == "R-2"] == ["drop"]


def test_an_accepted_answer_with_a_guess_in_view_is_a_confirmation(tmp_path):
    s = make(model_of({("Nordic Crest", "scrubber"): 0.9}, default=0.1), tmp_path)
    req = request("R-1", "Parana Grains", table=[old_scrubber(), young_plain()])
    s.decide(req)
    s.learn(req, feedback("x", "R-1", correct="AB-02"))
    req2 = request("R-2", "Parana Grains", table=[old_scrubber(), young_plain()], at=T0 + timedelta(days=1))
    s.decide(req2)
    s.learn(req2, feedback("", "R-2", accepted=True, correct="AB-02"))
    assert log(tmp_path)[-1]["event"] == "confirm"
    assert guesses_on(s, PARANA) == [scrubber_rule("Parana Grains")]


class NoMessage:
    """A reply whose message cannot be read: reading it fails the test."""

    def __init__(self, request_id: str, accepted: bool, correct: str):
        self.request_id, self.accepted, self.correct = request_id, accepted, correct

    @property
    def message(self) -> str:
        raise AssertionError("F-R6 read the operator's message")


def test_the_message_is_never_read(tmp_path):
    model = model_of({("Nordic Crest", "scrubber"): 0.9}, default=0.2)
    s = make(model, tmp_path)
    reqs = [
        request("R-1", "Parana Grains", table=[old_scrubber(), young_plain()]),
        request(
            "R-2", "Delta Fert", discharge=("EGALY",), table=[old_scrubber(), young_plain()], at=T0 + timedelta(hours=1)
        ),
        request("R-3", "Parana Grains", table=[old_scrubber(), young_plain()], at=T0 + timedelta(hours=2)),
    ]
    s.decide(reqs[0])
    s.learn(reqs[0], NoMessage("R-1", False, "AB-02"))
    s.decide(reqs[1])
    s.learn(reqs[1], NoMessage("R-2", False, NO_SHIP))
    s.decide(reqs[2])
    s.learn(reqs[2], NoMessage("R-3", True, "AB-02"))
    assert guesses_on(s, PARANA)  # it did learn something


def test_a_token_of_the_message_is_in_no_note_no_log_and_no_prompt(tmp_path):
    model = model_of({("Nordic Crest", "scrubber"): 0.9}, default=0.2)
    s = make(model, tmp_path)
    req = request("R-1", "Parana Grains", table=[old_scrubber(), young_plain()])
    s.decide(req)
    s.learn(req, feedback(f"Customer rule for Parana Grains: {TOKEN} only.", "R-1", correct="AB-02"))
    req2 = request("R-2", "Delta Fert", discharge=("EGALY",), table=[old_scrubber()], at=T0 + timedelta(hours=1))
    s.decide(req2)
    s.learn(req2, feedback(f"Port rule for Alexandria: {TOKEN}.", "R-2", correct=NO_SHIP))
    s.end_week(1)
    assert all(TOKEN not in n.text for card in s.cards.cards() for n in s.cards.notes_on(card))
    assert all(TOKEN not in p for p in model.prompts)
    files = [p for p in tmp_path.rglob("*") if p.is_file()]
    assert any(p.name == "guesses.jsonl" for p in files)
    assert all(TOKEN not in p.read_text() for p in files)


def test_make_fresh_system_builds_f_r6_and_leaves_r2_alone():
    cfg = {"fresh": {"model": "m"}}
    assert isinstance(make_fresh_system("F-R6", cfg, score_model=FakeScoreModel()), GuessSystem)
    r2 = make_fresh_system("F-R2", cfg, score_model=FakeScoreModel())
    assert type(r2) is FreshSystem and PRESETS["F-R2"] == PRESETS["F-R6"]
