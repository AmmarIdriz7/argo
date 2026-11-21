"""V3 and V4a with a fake ranker (never loads a model): news -> notebook -> prompt, retiring, corrections."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from argo.models.prompt import build_prompt
from argo.models.system_notebook import (
    LINE_CHARS,
    PROMPT_LINES,
    NotebookKeeper,
    V3System,
    V4aSystem,
    notebook_adapter,
)
from argo.schemas import Day, Document, Feedback, NewsItem
from test_contracts import T, make_cargo, make_quote, make_request

HANDBOOK = "Argo Bulk chartering handbook v1\nHow we choose a ship. Quote the best one."
NAMES = {"PLGDN": "Gdansk", "EGALY": "Alexandria", "TNRAD": "Rades"}


class FakeRanker:
    """Takes the first table line; keeps every prompt it saw."""

    name = "fake"

    def __init__(self):
        self.prompts = []

    def rank(self, prompt):
        self.prompts.append(prompt.text)
        return list(prompt.options)


def alex_request(rid="REQ-02001", at=T, customer="Nile Flour"):
    return make_request(request_id=rid, received_at=at, customer=customer, port_names=NAMES,
                        cargo=make_cargo(discharge_ports=["EGALY"]),
                        table=[make_quote("A", "AB-07"), make_quote("B", "AB-09", 50_000.0)])  # fmt: skip


def rades_request(rid="REQ-02002", at=T, customer="Maghreb Milling"):
    return make_request(request_id=rid, received_at=at, customer=customer, port_names=NAMES,
                        cargo=make_cargo(discharge_ports=["TNRAD"]))  # fmt: skip


def day(at, news=(), docs=()):
    return Day(date=at.date(), week=1, news=list(news), documents=list(docs), requests=[], probes=[])


def news(nid, at, text):
    return NewsItem(news_id=nid, available_at=at, text=text)


CLOSE = "Alexandria: port closed to commercial traffic amid civil unrest. Owners advised to avoid calls."
REOPEN = "Alexandria reopens to commercial traffic; bulk berths working normally."


def started(cls=V3System, **kw):
    s = cls(ranker=FakeRanker(), **kw)
    hb = Document(doc_id="DOC-001", available_at=T - timedelta(days=200), kind="handbook",
                  title="Argo Bulk chartering handbook v1", text="How we choose a ship. Quote the best one.")  # fmt: skip
    s.start(HANDBOOK, [], [hb], [])
    s.notebook_events()
    return s


def test_news_closure_becomes_an_entry_used_in_the_prompt():
    s = started()
    assert s.notebook_size() == 0  # the handbook document is in the prompt already, not in the notebook
    s.begin_day(day(T, [news("NEWS-0067", T - timedelta(hours=1), CLOSE)]))
    ev = s.notebook_events()
    assert [(e["op"], e["entry"]["id"]) for e in ev] == [("add", "fact-NEWS-0067")]
    s.decide(alex_request())
    assert s.last_notebook_ids == ["fact-NEWS-0067"]
    assert "Notebook:\n- [fact] Alexandria: port closed" in s.ranker.prompts[-1]


def test_news_is_not_used_before_it_is_available():
    s = started()
    s.begin_day(day(T, [news("NEWS-0067", T + timedelta(hours=2), CLOSE)]))
    s.decide(alex_request(at=T))
    assert s.last_notebook_ids == [] and "Notebook:" not in s.ranker.prompts[-1]


def test_reopening_retires_the_closure_and_it_leaves_the_prompt():
    s = started(V4aSystem)
    s.begin_day(day(T, [news("NEWS-0067", T - timedelta(hours=1), CLOSE)]))
    # a correction about the closed port becomes a rule entry with the voyage in it
    r = alex_request()
    s.decide(r)
    s.learn(r, Feedback(request_id=r.request_id, accepted=False, correct="NO_SHIP",
                        message="Not this one, a port on this voyage is closed right now. We are not quoting there."))  # fmt: skip
    rule = s.notebook.get("rule-REQ-02001")
    assert "Alexandria" in rule.text and rule.text.startswith("Nile Flour (Gdansk -> Alexandria): Not this one")
    s.notebook_events()
    later = T + timedelta(days=35)
    s.begin_day(day(later, [news("NEWS-0076", later - timedelta(hours=1), REOPEN)]))
    ev = s.notebook_events()
    retired = {e["entry"]["id"] for e in ev if e["op"] == "retire"}
    assert retired == {"fact-NEWS-0067", "rule-REQ-02001"}
    assert [e["entry"]["id"] for e in ev if e["op"] == "add"] == ["fact-NEWS-0076"]
    s.decide(alex_request("REQ-02100", at=later))
    assert s.last_notebook_ids == ["fact-NEWS-0076"]
    assert "port closed" not in s.ranker.prompts[-1] and "Alexandria reopens" in s.ranker.prompts[-1]


def test_rule_correction_makes_a_rule_entry_in_v4a_only():
    msg = "Anatolia Steel only takes ships of 15 years or younger, Hanse Pioneer is from 2009. Take Elbe Bright."
    for cls, expect in ((V3System, 0), (V4aSystem, 1)):
        s = started(cls)
        r = rades_request(customer="Anatolia Steel")
        s.decide(r)
        s.learn(r, Feedback(request_id=r.request_id, accepted=False, correct="AB-09", message=msg))
        assert s.notebook_size() == expect, cls.name
        if expect:
            e = s.notebook.get("rule-REQ-02002")
            assert e.type == "rule" and msg in e.text and s.bins["rule"] == 1
            assert [x["op"] for x in s.notebook_events()] == ["add"]
            s.decide(rades_request("REQ-02003", at=T + timedelta(days=1), customer="Anatolia Steel"))
            assert s.last_notebook_ids == ["rule-REQ-02002"]
            s.decide(rades_request("REQ-02004", at=T + timedelta(days=1), customer="Somebody Else"))
            assert "rule-REQ-02002" in s.last_notebook_ids  # same voyage (ports) still matches
        else:
            assert s.notebook_events() == []


def test_silent_correction_makes_an_example_entry():
    s = started(V4aSystem)
    r = rades_request(customer="Parana Grains")
    s.decide(r)
    s.learn(r, Feedback(request_id=r.request_id, accepted=False, correct="AB-09", message="No. Take Vasa Trader."))
    e = s.notebook.get("example-REQ-02002")
    assert e.type == "example" and e.text.startswith("Parana Grains, wheat PLGDN->TNRAD: we proposed Hanse Pioneer")
    assert s.bins == {"example": 1}


def test_calculation_correction_and_accepted_answers_write_nothing():
    s = started(V4aSystem)
    r = rades_request()
    s.decide(r)
    s.learn(r, Feedback(request_id=r.request_id, accepted=False, correct="AB-09",
                        message="Altona Spirit is about USD 10,033 better on the voyage result once you count ETS."))  # fmt: skip
    r2 = rades_request("REQ-02010")
    s.decide(r2)
    s.learn(r2, Feedback(request_id=r2.request_id, accepted=True, correct="AB-07", message="Good, go ahead."))
    assert s.notebook_size() == 0 and s.bins == {"nothing": 1} and s.notebook_events() == []


def test_used_entries_are_counted_on_right_answers():
    s = started()
    s.begin_day(day(T, [news("NEWS-0067", T - timedelta(hours=1), CLOSE)]))
    r = alex_request()
    s.decide(r)
    s.learn(r, Feedback(request_id=r.request_id, accepted=True, correct="AB-07", message="ok"))
    assert s.notebook.get("fact-NEWS-0067").uses == 1


def test_selection_caps_lines_and_skips_other_customers_corrections():
    k = NotebookKeeper(handbook=HANDBOOK)
    t0 = T - timedelta(days=30)
    for i in range(8):
        k.notebook.add("fact", f"Port {i} news: Kemi{i} closed.", f"NEWS-01{i:02d}", t0 + timedelta(hours=i))
    for i in range(5):
        k.notebook.add(
            "rule", f"Nile Flour (Gdansk -> Alexandria): rule {i}", f"REQ-0300{i}", t0 + timedelta(days=1, hours=i)
        )
    k.notebook.add("example", "Other Co, wheat USHOU->JPTYO: we proposed X", "REQ-03100", t0 + timedelta(days=2))
    k.notebook.add("fact", "x" * 500, "DOC-009", t0 + timedelta(days=3))
    lines = k.prompt_lines(alex_request())
    assert len(lines) == PROMPT_LINES and all(len(x) <= LINE_CHARS for x in lines)
    picked = k.select(alex_request())
    ids = [e.id for e in picked]
    assert sum(i.startswith("rule-REQ") for i in ids) == 3  # corrections capped, they match the voyage
    assert "example-REQ-03100" not in ids  # other customer, other ports
    assert "fact-DOC-009" in ids  # newest general fact fills up
    assert lines[ids.index("fact-DOC-009")].endswith("...")


def test_notebook_prompt_stays_valid_and_has_the_block():
    k = NotebookKeeper(handbook=HANDBOOK)
    k.file_public([news("NEWS-0067", T - timedelta(hours=1), CLOSE)], [])
    p = build_prompt(alex_request(), HANDBOOK, k.prompt_lines(alex_request()))
    assert "Notebook:" in p.text and p.options["N"] == "NO_SHIP"


def test_notebook_adapter_from_config(tmp_path):
    assert notebook_adapter({}, tmp_path)[0] is None
    assert notebook_adapter({"brain": {"notebook_adapter": "adapters/nb"}}, tmp_path)[0] is None
    (tmp_path / "adapters" / "nb").mkdir(parents=True)
    (tmp_path / "adapters" / "nb" / "adapter_config.json").write_text("{}")
    path, note = notebook_adapter({"brain": {"notebook_adapter": "adapters/nb"}}, tmp_path)
    assert path == str(tmp_path / "adapters" / "nb") and "adapters/nb" in note


def test_make_system_registers_v3_and_v4a():
    from argo.eval.systems import SYSTEMS, make_system

    assert {"V3", "V4a"} <= set(SYSTEMS)
    s = make_system("V4a", None, {"seeds": {"global": 1}}, ranker=FakeRanker())
    assert isinstance(s, V4aSystem) and s.adapter_path is None and "base model" in s.adapter_note


@pytest.mark.parametrize("name", ["V3", "V4a"])
def test_smoke_tier_with_fake_ranker(name, tmp_path):
    """The real course, two stream weeks: Alexandria closes in week 1 and its entry reaches Alexandria prompts."""
    import json

    from argo.config import load_config
    from argo.eval.harness import play
    from argo.eval.systems import make_system
    from argo.sim.course import Course
    from argo.sim.operator import OperatorDoor

    course = Course.from_config(load_config())
    s = make_system(name, course, load_config(), ranker=FakeRanker())
    play(s, course, OperatorDoor(), tmp_path, "smoke", f"t-{name}")
    rows = [json.loads(x) for x in (tmp_path / "log.jsonl").read_text().splitlines()]
    adds = [r["entry"]["id"] for r in rows if r["kind"] == "notebook" and r["op"] == "add"]
    assert "fact-NEWS-0067" in adds
    used = [r for r in rows if r["kind"] == "decision" and "fact-NEWS-0067" in r["notebook_ids"]]
    assert used
    corrections = [a for a in adds if a.startswith(("rule-REQ", "example-REQ"))]
    assert (len(corrections) > 0) == (name == "V4a")
    assert all(len(r["notebook_ids"]) <= PROMPT_LINES for r in rows if r["kind"] == "decision")
    assert date(2026, 10, 1) <= date.fromisoformat(rows[-1]["at"][:10])
