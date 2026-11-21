"""Notebook entries: add, replace, retire, select, render, round trip. Hand-computed answers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from argo.context.notebook import Entry, Notebook, log_line
from test_contracts import make_quote, make_request

T0 = datetime(2026, 10, 1, tzinfo=UTC)


def test_add_gives_deterministic_ids():
    nb = Notebook()
    a = nb.add("fact", "Alexandria closed.", "NEWS-1", T0)
    b = nb.add("fact", "Second line from the same news.", "NEWS-1", T0)
    c = nb.add("rule", "Delta Fert blocked.", "DOC-4", T0)
    assert [a.id, b.id, c.id] == ["fact-NEWS-1", "fact-NEWS-1-2", "rule-DOC-4"]
    assert a.status == "active" and a.uses == 0 and a.replaces is None
    with pytest.raises(ValueError):
        nb.add("opinion", "x", "NEWS-2", T0)


def test_replace_retires_the_old_entry():
    nb = Notebook()
    old = nb.add("fact", "Alexandria closed.", "NEWS-1", T0)
    new = nb.add("fact", "Alexandria reopens.", "NEWS-2", T0 + timedelta(days=30), replaces=old.id)
    assert old.status == "retired" and new.replaces == "fact-NEWS-1"
    assert [e.id for e in nb.active()] == ["fact-NEWS-2"]


def test_retire_and_active_at():
    nb = Notebook()
    nb.add("fact", "a", "N1", T0)
    nb.add("fact", "b", "N2", T0 + timedelta(days=2))
    assert [e.id for e in nb.active(T0 + timedelta(days=1))] == ["fact-N1"]  # N2 not written yet
    nb.retire("fact-N1")
    assert [e.id for e in nb.active()] == ["fact-N2"]
    with pytest.raises(KeyError):
        nb.retire("fact-N9")


def test_use_counts():
    nb = Notebook()
    nb.add("rule", "r", "D1", T0)
    nb.use(["rule-D1"])
    nb.use(["rule-D1"])
    assert nb.get("rule-D1").uses == 2


def test_render_is_one_line_per_entry():
    nb = Notebook()
    nb.add("fact", "Alexandria:  port closed.\nAvoid calls.", "N1", T0)
    nb.add("rule", "Delta Fert blocked.", "D4", T0)
    assert nb.render() == "[fact] Alexandria: port closed. Avoid calls.\n[rule] Delta Fert blocked."
    assert Notebook().render() == ""


def test_select_all_when_few_and_by_match_when_many():
    req = make_request(received_at=T0 + timedelta(days=100))  # customer Maghreb Milling, PLGDN -> TNRAD, EGDAM
    nb = Notebook()
    nb.add("rule", "Maghreb Milling refuses old ships.", "OLD", T0)  # oldest, but matches the customer
    for i in range(34):
        nb.add("fact", f"market note {i}", f"N{i}", T0 + timedelta(days=i + 1))
    nb.add("fact", "EGDAM congested.", "PORT", T0 + timedelta(days=50))  # matches a discharge port
    assert len(nb.select(req, limit=40)) == 36  # all fit
    got = nb.select(req, limit=5)
    # 2 matches, then the 3 newest others (market notes 33, 32, 31); returned in notebook order
    assert [e.source for e in got] == ["OLD", "N31", "N32", "N33", "PORT"]


def test_select_matches_ship_names():
    req = make_request(table=[make_quote("A", "AB-07")], received_at=T0 + timedelta(days=9))
    nb = Notebook()
    for i in range(3):
        nb.add("fact", f"note {i}", f"N{i}", T0 + timedelta(days=i + 1))
    nb.add("example", "We took the Pioneer last time.", "REQ-1", T0)
    assert [e.source for e in nb.select(req, limit=2)] == ["N2", "REQ-1"]  # notebook order


def test_round_trip_and_log_line():
    nb = Notebook()
    old = nb.add("fact", "a", "N1", T0)
    nb.add("fact", "b", "N2", T0, replaces=old.id)
    d = nb.to_dict()
    assert d["entries"][0] == {"id": "fact-N1", "type": "fact", "text": "a", "source": "N1",
                               "created": "2026-10-01T00:00:00Z", "status": "retired", "replaces": None, "uses": 0}  # fmt: skip
    assert Notebook.from_dict(d) == nb
    line = log_line("add", nb.get("fact-N2"), T0)
    assert line["kind"] == "notebook" and line["op"] == "add" and line["at"] == "2026-10-01T00:00:00Z"
    assert Entry.from_dict(line["entry"]).replaces == "fact-N1"
