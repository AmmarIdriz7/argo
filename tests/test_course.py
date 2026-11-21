"""The data door (argo.sim.course), the operator wrapper and the wall. Gate G1 is in test_baselines.py."""

from __future__ import annotations

import ast
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from argo.config import REPO, config_hash, load_config
from argo.schemas import NO_SHIP, Decision, Feedback
from argo.sim.course import QUOTE_FIELDS, SIM_DIR, SPLITS, Course, ts
from argo.sim.operator import OperatorDoor

SRC = REPO / "src" / "argo"
PAUL = {"train": "history/train", "dev": "history/dev", "stream": "stream/stream",
        "retention": "probes/retention", "weekly": "probes/weekly"}  # fmt: skip
HIDDEN_NAMES = ["hidden_exclusion", "reason_code", "rules_applied", "structured", "events.json", "_labels.jsonl",
                "ets_cost_usd", "econ_score", "decline_reason", "naive_best", "correct_ship", "ranking_basis"]  # fmt: skip
HIDDEN_TYPES = {"Truth", "FeedbackRecord", "LexiconAnswer"}
SCORE_KEY = re.compile(r"""\[\s*['"]score['"]\s*\]|['"]score['"]\s*:|\.get\(\s*['"]score['"]""")


@pytest.fixture(scope="module")
def course() -> Course:
    return Course.from_config(load_config())


@pytest.fixture(scope="module")
def views(course):
    return {split: course.requests(split) for split in SPLITS}


# ---------------------------------------------------------------- the wall


def wall_violations(path: Path) -> list[str]:
    """Why a context/model file breaks the wall (empty list: fine)."""
    text = path.read_text()
    out = []
    for node in ast.walk(ast.parse(text)):
        mods = []
        if isinstance(node, ast.Import):
            mods = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods = [node.module]
            if node.module == "argo.schemas" and {a.name for a in node.names} & HIDDEN_TYPES:
                out.append(f"imports hidden types {set(a.name for a in node.names) & HIDDEN_TYPES}")
        out += [f"imports {m}" for m in mods if m.startswith(("argo.sim", "argo.eval", "operator_sim"))]
    for needle in ["argo-sim", "argo_sim", "operator_sim", *HIDDEN_NAMES]:
        if needle in text:
            out.append(f"names {needle!r}")
    if SCORE_KEY.search(text):
        out.append("uses 'score' as a key")
    return out


def test_wall_scanner_catches_leaks(tmp_path):
    bad = tmp_path / "bad.py"
    bad.write_text("from argo.sim.course import Course\nx = row['score']\ny = 'hidden_exclusion'\n")
    found = wall_violations(bad)
    assert any("argo.sim" in f for f in found) and any("score" in f for f in found)
    assert any("hidden_exclusion" in f for f in found)
    good = tmp_path / "good.py"
    good.write_text("from argo.schemas import Request\nscore = 1.0\n")
    assert wall_violations(good) == []


@pytest.mark.parametrize("package", ["context", "models"])
def test_the_wall(package):
    """Context and model code never see ground truth, not even by accident."""
    for path in (SRC / package).rglob("*.py"):
        assert wall_violations(path) == [], f"{path}: {wall_violations(path)}"


def _keys(obj, out: set[str]) -> set[str]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.add(k)
            _keys(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _keys(v, out)
    return out


def test_no_hidden_field_in_any_public_view(course, views):
    dumps = [r.model_dump_json() for vs in views.values() for r in vs]
    dumps += [h.model_dump_json() for h in course.history("train") + course.history("dev")]
    dumps += [d.model_dump_json() for d in course.days()]
    dumps += [p.model_dump_json() for p in course.lexicon_probes()]
    far = datetime(2027, 1, 1, tzinfo=UTC)
    dumps += [x.model_dump_json() for x in course.documents_at(far) + course.news_at(far)]
    dumps.append(json.dumps(course.handbook))
    keys: set[str] = set()
    for d in dumps:
        _keys(json.loads(d), keys)
        for needle in ["hidden_exclusion", "econ_score", "ets_cost_usd", "rules_applied", "reason_code", "naive_best"]:
            assert needle not in d
    assert not keys & {*HIDDEN_NAMES, "score", "answer", "ambiguous_nickname", "status", "reasons"}
    # the table only carries allow-listed numbers (renamed or derived ones are listed here)
    quote_keys = set(views["stream"][0].table[0].model_dump())
    derived = {"label", "name", "nickname", "size_class", "build_year", "scrubber", "open_port", "open_at",
               "margin_days", "break_even_usd_t", "money"}  # fmt: skip
    assert quote_keys - derived <= set(QUOTE_FIELDS)


# ---------------------------------------------------------------- views


def test_hashes_are_checked(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / "x.txt").write_text("changed")
    (data / "manifest.json").write_text(json.dumps({"files": {"x.txt": "00"}, "vendor_hashes": {}}))
    with pytest.raises(ValueError, match="hash mismatch"):
        Course(tmp_path)


def test_every_request_has_a_label(course, views):
    counts = course.manifest["counts"]
    for split, vs in views.items():
        assert len(vs) == counts[PAUL[split]]
        for r in vs:
            assert course.truth(r.request_id).request_id == r.request_id


def test_no_future_or_sold_ship_in_any_view(course, views):
    for vs in views.values():
        for r in vs:
            for q in r.table:
                v = course.vessels[q.vessel_id]
                assert ts(v["owned_from"]) <= r.received_at
                assert v["owned_until"] is None or r.received_at < ts(v["owned_until"])
                if q.vessel_id.startswith("LQ-"):
                    assert r.received_at >= datetime(2026, 10, 15, tzinfo=UTC)
                if q.vessel_id == "AB-03":
                    assert r.received_at < datetime(2026, 11, 5, tzinfo=UTC)


def test_table_is_short_sorted_and_labelled(views):
    for vs in views.values():
        for r in vs:
            assert len(r.table) <= 8
            assert [q.label for q in r.table] == list("ABCDEFGH"[: len(r.table)])
            money = [q.money for q in r.table]
            assert money == sorted(money, reverse=r.cargo.freight_usd_t is not None)
            assert r.automatic == (not r.table)
            for q in r.table:
                want = q.result_after_hire_usd if r.cargo.freight_usd_t is not None else q.break_even_usd_t
                assert q.money == want and q.margin_days >= 0


def test_hand_checked_request(course):
    """REQ-01475, read by hand from argo-sim/data/stream: Maghreb wheat Gdansk to Rades and Damietta, idea 46.50."""
    r = course.request("REQ-01475")
    assert r.customer == "Maghreb Milling" and r.cargo.discharge_ports == ["TNRAD", "EGDAM"]
    assert r.cargo.freight_usd_t == 46.5 and r.cargo.freight_type == "idea"
    assert [q.vessel_id for q in r.table][:2] == ["AB-07", "AB-09"]
    # arrival 2026-10-25 22:29:53, laycan ends 2026-11-01 23:59:59: 7 days 1.5 hours
    assert r.table[0].margin_days == 7.1
    assert course.truth("REQ-01475").correct == "AB-07"


def test_views_are_deterministic(course):
    other = Course()
    for split in SPLITS:
        assert [r.model_dump_json() for r in course.requests(split)] == [r.model_dump_json() for r in other.requests(split)]
    assert [d.model_dump_json() for d in course.days()] == [d.model_dump_json() for d in other.days()]


def test_days_cover_the_stream_in_order(course, views):
    days = course.days()
    assert [r.request_id for d in days for r in d.requests] == [r.request_id for r in views["stream"]]
    assert [r.request_id for d in days for r in d.probes] == [r.request_id for r in views["weekly"]]
    docs, news = course.before_stream()
    seen = [n.news_id for n in news] + [n.news_id for d in days for n in d.news]
    assert len(seen) == len(set(seen))
    for d in days:
        start = datetime.combine(d.date, datetime.min.time(), UTC)
        assert all(n.available_at <= start for n in d.news + d.documents)
        assert all(r.received_at >= start for r in d.requests)
    assert {x.doc_id for x in docs} == {"DOC-001", "DOC-002"}


def test_documents_and_news_by_date(course):
    at = datetime(2026, 10, 22, tzinfo=UTC)
    assert [d.doc_id for d in course.documents_at(at)] == ["DOC-001", "DOC-002", "DOC-003", "DOC-004"]
    assert all(n.available_at <= at for n in course.news_at(at))
    assert course.handbook.startswith("Argo Bulk chartering handbook v1")
    assert "Anatolia Steel only accepts ships of 15 years" in course.handbook


def test_history_view_has_choice_and_note(course):
    hist = course.history("train")
    assert len(hist) == 1138
    assert sum(h.operator_note is not None for h in hist) == 62
    assert all(h.chosen == course.truth(h.request.request_id).correct for h in hist)
    with pytest.raises(ValueError):
        course.history("stream")


def test_config_hash_is_stable():
    assert config_hash() == config_hash() and len(config_hash()) == 12
    assert load_config()["table"]["max_rows"] == 8


# ---------------------------------------------------------------- operator


def test_operator_wrapper(course):
    op = OperatorDoor()
    stream = [course.truth(rid) for rid in course.ids("stream")]
    for t in stream[:40]:
        rec = op.feedback(Decision(request_id=t.request_id, system="t", ranking=[t.correct]))
        assert rec.feedback.accepted and rec.feedback.correct == t.correct
        assert set(Feedback.model_fields) == set(rec.feedback.model_dump())
    t = next(t for t in stream if t.correct == NO_SHIP)
    rec = op.feedback(Decision(request_id=t.request_id, system="t", ranking=[NO_SHIP]))
    assert rec.feedback.accepted and rec.reason_code == "accepted"
    t = next(t for t in stream if t.correct != NO_SHIP)
    rec = op.feedback(Decision(request_id=t.request_id, system="t", ranking=[NO_SHIP]))
    assert not rec.feedback.accepted and rec.reason_code == "should_offer"


def test_scrubber_rule_is_silent(course):
    op = OperatorDoor()
    silent = 0
    for rid in course.ids("stream"):
        t = course.truth(rid)
        if "customer_no_scrubber" not in t.rules_applied:
            continue
        rec = op.feedback(Decision(request_id=rid, system="t", ranking=[t.naive_best]))
        if rec.reason_code == "customer_no_scrubber":
            silent += 1
            name = op.op._name(t.correct, rid)
            assert rec.feedback.message == f"No. Take {name}."
            assert "scrubber" not in rec.feedback.message.lower()
    assert silent == 7  # validation-report.json: operator_reason_codes_for_calculator_only


def test_argo_sim_is_untouched():
    """No __pycache__ or other new file inside Paul's folder after loading his operator."""
    OperatorDoor()
    assert not list(SIM_DIR.rglob("__pycache__"))
