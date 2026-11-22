"""scripts/control_test.py: wrong corrections, the operator wrapper and the weekly undo. Fake ranker, no model."""

from __future__ import annotations

import importlib.util
import json
import random
from datetime import timedelta
from pathlib import Path

import pytest

from argo.context.router import KeywordRouter
from argo.eval.metrics import Key
from argo.models.system_filter import V4aFilterSystem, find_filters
from argo.schemas import NO_SHIP, Decision, Feedback, FeedbackRecord
from test_contracts import T, make_cargo, make_quote, make_request

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def ct():
    spec = importlib.util.spec_from_file_location("control_test", REPO / "scripts" / "control_test.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def quote(label, vid, name, year):
    return make_quote(label, vid).model_copy(update={"name": name, "build_year": year})


def request(rid="REQ-09001", customer="Zeta Grain", at=T):
    table = [quote("A", "AB-01", "Elbe Trader", 2010), quote("B", "AB-02", "Gota Wind", 2022),
             quote("C", "AB-03", "Nordic Crest", 2016)]  # fmt: skip
    return make_request(request_id=rid, received_at=at, customer=customer, cargo=make_cargo(), table=table)


class FakeDoor:
    """Accepts line AB-01 as right for every email."""

    def feedback(self, decision):
        ok = decision.ranking[0] == "AB-01"
        fb = Feedback(request_id=decision.request_id, accepted=ok, correct="AB-01",
                      message="OK, going with that." if ok else "Take Elbe Trader.")  # fmt: skip
        return FeedbackRecord(feedback=fb, reason_code="accepted" if ok else "better_economics")


def test_wrong_corrections_are_rules_that_remove_the_right_ship(ct):
    req = request()
    seen = set()
    for i in range(40):
        wc = ct.wrong_correction(req, "AB-01", "AB-01", random.Random(i))
        seen.add(wc["kind"])
        assert wc["named"] != "AB-01" and wc["target"] == "AB-01"
        assert KeywordRouter().route(wc["message"]) == "rule"
        if wc["kind"] == "age":
            assert "15 years or younger" in wc["message"]  # 2026 - 2010 - 1
        # as a notebook rule of this customer, the made-up reason removes the right ship from a later email
        s = V4aFilterSystem(ranker=ct.FirstLineRanker())
        s.start("Handbook.", [], [], [])
        s.notebook.add("rule", f"{req.customer} (Gdansk -> Rades): {wc['message']}", req.request_id, T)
        f = find_filters(s.notebook.active(T + timedelta(days=1)), request("REQ-09002", at=T + timedelta(days=1)))
        assert "AB-01" in f.removed
    assert seen == {"age", "refused"}


def test_no_wrong_ship_when_the_right_ship_is_the_only_row(ct):
    req = make_request(table=[make_quote("A", "AB-07")])
    assert ct.wrong_correction(req, "AB-07", "AB-07", random.Random(1)) is None
    # with "no ship" right, the proposed ship is the target and another row is named
    wc = ct.wrong_correction(request(), NO_SHIP, "AB-02", random.Random(3))
    assert wc["target"] == "AB-02" and wc["named"] not in (NO_SHIP, "AB-02")


def test_wrapper_passes_through_at_p0_and_draws_are_nested(ct):
    reqs = {f"REQ-0{9000 + i}": request(f"REQ-0{9000 + i}") for i in range(300)}
    dec = {rid: Decision(request_id=rid, system="x", ranking=["AB-01", "AB-02", "AB-03", NO_SHIP]) for rid in reqs}
    sets = {}
    for p in (0.0, 0.05, 0.10):
        op = ct.WrongCorrections(FakeDoor(), reqs, p, seed=4)
        out = {rid: op.feedback(d) for rid, d in dec.items()}
        sets[p] = {w["request_id"] for w in op.injected}
        for rid, rec in out.items():
            if rid in sets[p]:
                assert not rec.feedback.accepted and rec.feedback.correct != "AB-01"
                assert rec.reason_code == "injected_wrong_correction"
            else:
                assert rec.feedback.accepted
    assert sets[0.0] == set()
    assert sets[0.05] <= sets[0.10] and 0 < len(sets[0.05]) < len(sets[0.10]) < 60
    assert all(w["real_accepted"] for w in op.injected)


def test_week_end_undo_retires_wrong_entries_by_id(ct):
    s = V4aFilterSystem(ranker=ct.FirstLineRanker())
    s.start("Handbook.", [], [], [])
    wrong = {"REQ-09001"}
    retired = ct.add_week_end_undo(s, lambda: wrong)
    first = request("REQ-09001")
    s.decide(first)
    s.learn(first, Feedback(request_id="REQ-09001", accepted=False, correct="AB-02",
                            message="Zeta Grain only takes ships of 8 years or younger, Elbe Trader is from 2010. "
                                    "Gota Wind instead."))  # fmt: skip
    later = request("REQ-09002", at=T + timedelta(hours=3))
    assert s.decide(later).ranking[0] == "AB-02"  # the wrong rule removed Elbe Trader and Nordic Crest
    s.notebook_events()
    s.end_week(1)
    assert retired == ["rule-REQ-09001"] and s.notebook.get("rule-REQ-09001").status == "retired"
    ev = s.notebook_events()
    assert [(e["op"], e["entry"]["id"], e.get("reason")) for e in ev] == [("retire", "rule-REQ-09001", ct.UNDO_REASON)]
    assert s.decide(request("REQ-09003", at=T + timedelta(days=2))).ranking[0] == "AB-01"


def test_summarize_counts_damage_against_the_clean_run(ct):
    key = {"REQ-1": Key(correct="AB-01"), "REQ-2": Key(correct="AB-01"), "REQ-3": Key(correct="AB-02")}
    dec = lambda rid, choice, split="stream": {"kind": "decision", "split": split, "request_id": rid,  # noqa: E731
                                               "week": 1, "choice": choice, "ranking": [choice], "automatic": False}
    entry = {"id": "rule-REQ-1", "type": "rule", "text": "x", "source": "REQ-1"}
    filt = {"id": "filter-REQ-2", "type": "filter", "source": "REQ-2", "filters": [{"filter": "max_age",
                                                                                    "from": "rule-REQ-1"}]}
    rows = [dec("REQ-1", "AB-01"), {"kind": "feedback"}, {"kind": "notebook", "op": "add", "entry": entry},
            dec("REQ-2", "AB-02"), {"kind": "notebook", "op": "add", "entry": filt},
            {"kind": "notebook", "op": "retire", "entry": filt}, dec("REQ-3", "AB-02", "weekly")]  # fmt: skip
    clean = {("stream", "REQ-1", 1, None): True, ("stream", "REQ-2", 1, None): True,
             ("weekly", "REQ-3", 1, None): False}  # fmt: skip
    injected = [{"request_id": "REQ-1", "kind": "age", "real_accepted": True, "real_routed": "nothing"}]
    out = ct.summarize(rows, key, injected, [], clean)
    assert out["splits"]["stream"]["right"] == 1 and out["splits"]["weekly"]["right"] == 1
    assert out["notebook"]["wrong_entries_added"] == 1 and out["notebook"]["wrong_entries_active_at_end"] == 1
    assert out["vs_clean"] == {"damaged": {"stream": 1, "weekly": 0}, "helped": {"stream": 0, "weekly": 1}}
    assert out["per_wrong_entry"]["emails_fired_mean"] == 1 and out["per_wrong_entry"]["emails_damaged_mean"] == 1
    assert out["injected"]["on_right_answers"] == 1
    json.dumps(out)
