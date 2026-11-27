"""The funnel (argo.eval.funnel, scripts/funnel.py): where a delta email is lost. No model."""

from __future__ import annotations

import importlib.util
from datetime import UTC, datetime

import pytest

from argo.config import REPO
from argo.context.notebook import Entry
from argo.eval.funnel import code_answer, code_breaks, code_right, notes_for, replay
from argo.schemas import NO_SHIP
from test_contracts import make_cargo, make_quote, make_request

AT = datetime(2026, 10, 20, 9, 0, tzinfo=UTC)


def ship(label, vid, name, scrubber=False, money=100_000.0):
    return make_quote(label, vid, money).model_copy(update={"name": name, "scrubber": scrubber})


def request():
    table = [ship("A", "AB-21", "Norrland Star", scrubber=True), ship("B", "AB-22", "Vasa Trader", money=90_000.0)]
    return make_request(request_id="REQ-05000", received_at=AT, customer="Parana Grains",
                        cargo=make_cargo(discharge_ports=["TNRAD"]), table=table)  # fmt: skip


def entry(eid, text, type="rule", status="active", created="2026-10-17T00:00:00Z"):
    return {"id": eid, "type": type, "text": text, "source": eid, "created": created, "status": status,
            "replaces": None, "uses": 0}  # fmt: skip


RULE = "Parana Grains takes no scrubber ships: never offer Parana Grains a ship with a scrubber."


def test_code_answer_is_the_first_row_the_notes_leave():
    r = request()
    rule = Entry.from_dict(entry("r1", RULE))
    assert code_answer([], r) == "AB-21" and code_answer([rule], r) == "AB-22"
    assert code_right([rule], r, "AB-22") and not code_right([], r, "AB-22")
    assert code_breaks([rule], r, "AB-21") and not code_breaks([], r, "AB-21")
    closed = Entry.from_dict(entry("f1", "Rades: port closed after a strike.", type="fact"))
    assert code_answer([closed], r.model_copy(update={"port_names": {"TNRAD": "Rades"}})) == NO_SHIP


def test_replay_gives_each_decision_the_notebook_of_its_moment():
    def decision(rid, at):
        return {"kind": "decision", "request_id": rid, "received_at": at, "notebook_ids": []}

    rows = [
        {"kind": "notebook", "op": "add", "entry": entry("old", "An old note.", created="2026-10-01T00:00:00Z")},
        decision("REQ-1", "2026-10-16T09:00:00+00:00"),
        {"kind": "notebook", "op": "add", "entry": entry("r1", RULE)},
        {"kind": "notebook", "op": "retire", "entry": entry("old", "An old note.", status="retired")},
        decision("REQ-2", "2026-10-16T12:00:00+00:00"),  # before the rule's date: not active yet
        decision("REQ-3", "2026-10-18T09:00:00+00:00"),
        {"kind": "notebook", "op": "add", "entry": entry("filter-REQ-3", "filter", type="filter") | {
            "source": "REQ-3", "filters": [{"filter": "no_scrubber", "from": "r1"}]}},
        {"kind": "feedback", "request_id": "REQ-3", "accepted": True},
    ]  # fmt: skip
    out = replay(rows)
    assert [(r["request_id"], [e.id for e in active], sorted(applied)) for r, active, applied in out] == [
        ("REQ-1", ["old"], []), ("REQ-2", [], []), ("REQ-3", ["r1"], ["r1"])]  # fmt: skip


def test_notes_for_reads_the_hand_notes_file_of_a_hand_run_only():
    assert [n.id for n in notes_for("ext1-handfilter-a-calc-full", REPO)][0] == "alexandria-closed"
    assert len(notes_for("ext1-hand-c-t8-full", REPO)) == 5
    assert notes_for("ext1-v4a-rules-calc-full", REPO) is None and notes_for("ext1-b3-full", REPO) is None


@pytest.mark.skipif(not (REPO / "data/worlds/ext-1/manifest.json").exists(), reason="look world not built here")
def test_the_report_on_the_look_world_goes_down_stage_by_stage():
    spec = importlib.util.spec_from_file_location("funnel_script", REPO / "scripts" / "funnel.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    res = script.build(["ext1-b3-full", "ext1-v4a-r-full", "ext1-v4a-rules-calc-full"], "ext1")
    for g, n in (("stream", 100), ("change@own", 243)):
        assert sum(k["n"] for k in res["knowable"][g].values()) == n
        for run in res["runs"].values():
            d = run["funnel"][g]
            assert d["delta_n"] == n
            assert d["delta_n"] >= d["delta_could_know"] >= d["delta_has_numbers"] >= d.get("delta_in_notebook", 0)
            assert d.get("delta_in_notebook", 0) >= d.get("delta_reached", 0)
    calc = res["runs"]["ext1-b3-full"]["funnel"]["stream"]
    assert calc.get("delta_in_notebook", 0) == 0 and calc.get("delta_right", 0) == 0 and calc.get("safe_wrong", 0) == 0
    learned = res["runs"]["ext1-v4a-rules-calc-full"]["funnel"]["stream"]
    assert learned["delta_right"] == 95 and learned["delta_in_notebook"] == 95 and learned.get("safe_wrong", 0) == 0
    assert res["splits"]["history train (training)"] == {"n": 727, "delta": 136, "by_kind": {
        "ballast_habit": 104, "age_limit": 23, "closed_port": 9}}  # fmt: skip
    assert "| `ext1-v4a-rules-calc-full` | 100 | 98 | 96 | 95 | 95 | 95 |" in script.markdown(res)
    # the EU carbon cost decides, and its number is not in the public table: 2 stream emails, 56 just after a
    # change (49 counted as EU carbon, 6 under the age limit, 1 under the named ship)
    assert {k: v["needs_number"] for k, v in res["knowable"]["stream"].items() if v["needs_number"]} == {"ets": 2}
    assert {k: v["needs_number"] for k, v in res["knowable"]["change@own"].items() if v["needs_number"]} == {
        "ets": 49, "age_limit": 6, "maghreb_elbe": 1}  # fmt: skip
    after = res["runs"]["ext1-v4a-rules-calc-full"]["funnel"]["change@own"]
    assert (after["delta_has_numbers"], after["delta_right"]) == (184, 183)
