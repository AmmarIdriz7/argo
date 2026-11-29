"""The reasons of the old emails (PLAN_ABLATION.md change 1, argo.sim.course.calculator_reason): with the config key
operator.history_reasons, every old email where the operator did not take the calculator's first ship gets the
operator's reply to that ship, in the words of the test weeks. Old configs keep the label's own notes.

Eval side: this file may read the labels. No model is loaded.
"""

from __future__ import annotations

from collections import Counter

import pytest

from argo.config import REPO, load_config
from argo.schemas import NO_SHIP, Feedback, FeedbackRecord
from argo.sim.course import Course, calculator_reason
from fresh_helpers import quote, request

EXT1 = REPO / "data/worlds/ext-1/manifest.json"
SEED2 = REPO / "data/worlds/ext-seed2/manifest.json"
LABEL_WORDS = ("hidden_exclusion", "rules_applied", "house_max_ballast", "customer_max_age_15", "decline_reason")
BALLAST = "House rule: we do not ballast more than 4,500 nm."
AGE = "Customer rule for Anatolia Steel: they only take ships of 15 years or younger."
ISKENDERUN = "Port rule for Iskenderun: the port is closed, we do not quote there."
needs_world = pytest.mark.skipif(not EXT1.exists(), reason="ext-1 not built here")


class FakeOperator:
    """Stands in for argo.sim.operator.OperatorDoor: always says `message`, with `correct` as the right choice."""

    def __init__(self, correct: str, message: str = f"{BALLAST} Take Silver Crest.", accepted: bool = False):
        self.correct, self.message, self.accepted = correct, message, accepted
        self.asked: list[list[str]] = []

    def feedback(self, decision) -> FeedbackRecord:
        self.asked.append(list(decision.ranking))
        fb = Feedback(request_id=decision.request_id, accepted=self.accepted, correct=self.correct,
                      message=self.message)  # fmt: skip
        return FeedbackRecord(feedback=fb, reason_code="house_max_ballast")


def two_ships(request_id: str = "H-1"):
    return request(request_id, table=[quote("AB-01", "Nordic Crest"), quote("AB-02", "Silver Crest", label="B")])


def delta_of(history):
    """The old emails where the operator did not take the calculator's first ship (and the table had one)."""
    return [h for h in history if h.request.table and h.chosen != h.request.table[0].vessel_id]


def test_calculator_reason_by_hand():
    # the operator took another ship: its reply to the calculator's first ship is the note
    op = FakeOperator("AB-02")
    assert calculator_reason(op, two_ships(), "AB-02") == f"{BALLAST} Take Silver Crest."
    assert op.asked == [["AB-01"]]  # asked once, about the first ship only
    # no ship, while the table had one: a note too
    op = FakeOperator(NO_SHIP, f"{BALLAST} No ship for this one.")
    assert calculator_reason(op, two_ships(), NO_SHIP) == f"{BALLAST} No ship for this one."
    # the operator took the first ship, or no ship could do the job: nothing to correct, nobody is asked
    op = FakeOperator("AB-01")
    assert calculator_reason(op, two_ships(), "AB-01") is None
    assert calculator_reason(op, request("H-2", table=[]), NO_SHIP) is None
    assert op.asked == []
    # a reply that does not fit the label is an error, never a quiet wrong note
    with pytest.raises(ValueError, match="does not fit"):
        calculator_reason(FakeOperator("AB-02", accepted=True), two_ships(), "AB-02")
    with pytest.raises(ValueError, match="does not fit"):
        calculator_reason(FakeOperator("AB-03"), two_ships(), "AB-02")


@needs_world
def test_old_configs_keep_exactly_the_label_notes():
    without = load_config(REPO / "configs/fresh_look.yaml")
    del without["operator"]["history_reasons"]  # the look config as it was before the key
    for cfg in (load_config(REPO / "configs/ext.yaml"), without):
        course = Course.from_config(cfg)
        assert course.history_reasons is None
        for split, n in (("train", 62), ("dev", 24)):
            history = course.history(split)
            label = [course._lab[h.request.request_id].get("operator_note") for h in history]
            assert [h.operator_note for h in history] == label
            assert sum(note is not None for note in label) == n


@needs_world
def test_the_look_config_gives_every_old_delta_email_the_operator_reason():
    cfg = load_config(REPO / "configs/fresh_look.yaml")
    course = Course.from_config(cfg)
    assert course.history_reasons is True and course.history_operator().explain is True  # as in the test weeks
    history = course.history("train")
    delta = delta_of(history)
    assert (len(history), len(delta)) == (1138, 136)
    assert [h.request.request_id for h in history if h.operator_note] == [h.request.request_id for h in delta]
    notes = [h.operator_note for h in delta]
    said = Counter(rule for note in notes for rule in (BALLAST, AGE, ISKENDERUN) if rule in note)
    assert said == {BALLAST: 104, AGE: 23, ISKENDERUN: 9}  # 104 + 23 + 9 = 136: one rule per old note
    for h in delta:
        if h.chosen == NO_SHIP:
            assert h.operator_note.endswith(("No ship for this one.", "we do not quote there."))
        else:
            name = next(q.name for q in h.request.table if q.vessel_id == h.chosen)  # the full name
            assert h.operator_note.endswith(f" Take {name}.")
    assert not any(word in note for note in notes for word in LABEL_WORDS)
    dev = course.history("dev")
    assert sum(h.operator_note is not None for h in dev) == len(delta_of(dev)) == 26


@needs_world
def test_an_old_email_whose_rule_is_out_gets_no_note(monkeypatch):
    """The decision of 28 Nov: no note about the named-ship rule or EU carbon reaches a card. The look world has
    no such old email, so one is marked "out" by hand here."""
    course = Course.from_config(load_config(REPO / "configs/fresh_look.yaml"))
    assert not any(course.rule_is_out(h.request.request_id) for h in course.history("train"))  # none in ext-1
    first = delta_of(course.history("train"))[0].request.request_id
    monkeypatch.setattr(course, "rule_is_out", lambda rid: rid == first)
    notes = {h.request.request_id: h.operator_note for h in course.history("train")}
    assert notes[first] is None and sum(n is not None for n in notes.values()) == 135


@pytest.mark.skipif(not SEED2.exists(), reason="ext-seed2 not built here")
def test_the_check_config_gives_the_reasons_too_but_not_for_the_named_ship_rule():
    from argo.eval import fresh_eval as fe

    course = Course.from_config(load_config(REPO / "configs/fresh_check.yaml"))
    for split, n_delta, n_out in (("train", 168, 6), ("dev", 14, 1)):
        history = course.history(split)
        delta = delta_of(history)
        out = [h for h in delta if course.rule_is_out(h.request.request_id)]
        assert (len(delta), len(out)) == (n_delta, n_out)
        assert {fe.rule_kind(course, h.request.request_id) for h in out} == {"maghreb_elbe"}  # Elbe Trader
        assert all(h.operator_note is None for h in out) and all(h.operator_note for h in delta if h not in out)
        assert sum(h.operator_note is not None for h in history) == n_delta - n_out
        notes = [h.operator_note for h in history if h.operator_note]
        assert not any("do not take" in note for note in notes)  # the named-ship sentence never comes
        assert not any(word in note for note in notes for word in LABEL_WORDS)
