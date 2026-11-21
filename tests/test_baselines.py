"""Systems without a model (argo.eval.baselines) and gate G1: our B1 to B4 give Paul's numbers exactly."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta

import pytest

from argo.config import REPO, load_config
from argo.eval import baselines as b
from argo.schemas import NO_SHIP, NewsItem
from argo.sim.course import SIM_DIR, SPLITS, Course

PAUL = {"train": "history/train", "dev": "history/dev", "stream": "stream/stream",
        "retention": "probes/retention", "weekly": "probes/weekly"}  # fmt: skip


@pytest.fixture(scope="module")
def course() -> Course:
    return Course.from_config(load_config())


@pytest.fixture(scope="module")
def report() -> dict:
    return json.loads((SIM_DIR / "data/validation-report.json").read_text())


def test_gate_g1_every_split_matches_validation_report(course, report):
    for split in SPLITS:
        got = b.accuracy(course, split)
        for name, key in b.PAUL_NAMES.items():
            assert got[name] == report["baselines_accuracy_pct"][key][PAUL[split]], (split, name)


def test_gate_g1_stream_weeks_match(course, report):
    got = b.accuracy(course, "stream", by_week=True)
    for name in ("B3", "B4"):
        want = report["calculator_baselines_by_stream_week"][b.PAUL_NAMES[name]]
        assert {str(w): p for w, p in got[name].items()} == want, name


def test_gate_g1_stream_numbers_by_hand(course):
    """The four stream numbers the plan names."""
    got = b.accuracy(course, "stream")
    assert [got[k] for k in ("B1", "B2", "B3", "B4")] == [28.3, 43.7, 78.1, 93.3]


def test_check_g1_script_passes(tmp_path):
    out = tmp_path / "g1.json"
    env = os.environ | {"PYTHONPATH": str(REPO / "src")}
    proc = subprocess.run([sys.executable, str(REPO / "scripts/check_g1.py"), "--json", str(out)],
                          capture_output=True, text=True, env=env, cwd=REPO)  # fmt: skip
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "G1 PASSED" in proc.stdout
    res = json.loads(out.read_text())
    assert res["passed"] and all(r["match"] for r in res["rows"])
    assert res["counts"]["stream_per_week"] == {"1": 43, "2": 42, "3": 41, "4": 50, "5": 50, "6": 37, "7": 43, "8": 37}


def test_check_g1_fails_on_mismatch(course, monkeypatch):
    sys.path.insert(0, str(REPO / "scripts"))
    try:
        import check_g1
    finally:
        sys.path.pop(0)
    def wrong(c, split, by_week=False):
        return {k: {w: 0.0 for w in range(1, 9)} for k in b.PAUL_NAMES} if by_week else dict.fromkeys(b.PAUL_NAMES, 0.0)

    monkeypatch.setattr(check_g1, "accuracy", wrong)
    rows, ok = check_g1.compare(course)
    assert not ok and not any(r["match"] for r in rows)


def test_b4_on_the_table_alone_is_the_same(course):
    """A system only sees at most 8 rows. B4 on those rows still gives 93.3 on the stream."""
    hits, rs = 0, course.requests("stream")
    for r in rs:
        t = course.truth(r.request_id)
        docs, news = course.documents_at(r.received_at), course.news_at(r.received_at)
        hits += b.b4_written_rules(r, r.table, docs, news, t.ets_adjusted_money) == t.correct
    assert round(100 * hits / len(rs), 1) == 93.3


def test_right_ship_is_always_in_the_table(course):
    for split in SPLITS:
        for r in course.requests(split):
            correct = course.truth(r.request_id).correct
            assert correct == NO_SHIP or correct in {q.vessel_id for q in r.table}, r.request_id


def test_b4_reads_rules_from_text(course):
    at = datetime(2026, 10, 23, tzinfo=UTC)
    blacklist, max_age, ets = b.written_rules(course.documents_at(at))
    assert blacklist == {"Delta Fert"} and max_age == {"Anatolia Steel": 15} and not ets
    assert b.written_rules(course.documents_at(at + timedelta(days=7)))[2]
    names = {"EGALY": "Alexandria", "TRISK": "Iskenderun"}
    assert b.closed_ports(course.news_at(datetime(2026, 10, 2, tzinfo=UTC)), names) == {"EGALY"}
    assert b.closed_ports(course.news_at(datetime(2026, 11, 5, tzinfo=UTC)), names) == set()
    assert b.closed_ports(course.news_at(datetime(2026, 6, 20, tzinfo=UTC)), names) == {"TRISK"}


def test_small_baselines(course):
    r = course.request("REQ-01475")
    assert b.b1_no_ship(r) == NO_SHIP
    assert b.b3_first_line(r) == r.table[0].vessel_id
    assert b.b2_cheapest([], {}) == NO_SHIP
    f = course.feasible("REQ-01475")
    hire = course.hire_usd_day()
    assert b.b2_cheapest(f, hire) == min(f, key=lambda q: hire[q.vessel_id]).vessel_id
    auto = next(x for x in course.requests("stream") if x.automatic)
    assert b.b3_first_line(auto) == NO_SHIP


def test_closed_ports_follow_time_order():
    t0 = datetime(2026, 1, 1, tzinfo=UTC)
    news = [NewsItem(news_id="2", available_at=t0 + timedelta(days=2), text="Port of Alexandria reopens."),
            NewsItem(news_id="1", available_at=t0, text="Port of Alexandria closed after a storm.")]  # fmt: skip
    assert b.closed_ports(news, {"EGALY": "Alexandria"}) == set()
    assert b.closed_ports(news[1:], {"EGALY": "Alexandria"}) == {"EGALY"}
