"""The loop (argo.eval.harness) with recording systems, and gate G3's B3 number. No model loads here."""

from __future__ import annotations

import json
from collections import Counter

import pytest

from argo.config import load_config
from argo.eval.harness import Harness, RunLog, play, quick_scores
from argo.eval.systems import B3FirstLine, make_system
from argo.schemas import NO_SHIP, Decision
from argo.sim.course import Course
from argo.sim.operator import OperatorDoor

KINDS = {"decision", "feedback", "notebook", "train", "end_week"}
DECISION_KEYS = {"kind", "split", "request_id", "received_at", "week", "choice", "ranking", "table", "automatic",
                 "seconds", "notebook_ids"}  # fmt: skip


@pytest.fixture(scope="module")
def course() -> Course:
    return Course.from_config(load_config())


@pytest.fixture(scope="module")
def operator() -> OperatorDoor:
    return OperatorDoor()


class Recorder:
    """Takes the first line, records every call and what it could see, logs one notebook add per news item."""

    name = "REC"

    def __init__(self, brain_changes: bool = False):
        self.brain_changes = brain_changes
        self.calls: list[tuple] = []
        self.seen_news: dict[str, object] = {}
        self.seen_docs: dict[str, object] = {}
        self.violations: list[str] = []
        self._events: list[dict] = []
        self.last_notebook_ids: list[str] = []

    def start(self, handbook, history, documents, news):
        self.calls.append(("start", len(history)))
        for n in news:
            self.seen_news[n.news_id] = n.available_at
        for d in documents:
            self.seen_docs[d.doc_id] = d.available_at

    def begin_day(self, day):
        self.calls.append(("begin_day", str(day.date)))
        for n in day.news:
            self.seen_news[n.news_id] = n.available_at
            self._events.append({"op": "add", "entry": {"id": n.news_id, "type": "fact", "text": n.text}})
        for d in day.documents:
            self.seen_docs[d.doc_id] = d.available_at

    def decide(self, request):
        self.calls.append(("decide", request.request_id))
        for k, at in {**self.seen_news, **self.seen_docs}.items():
            if at > request.received_at:
                self.violations.append(f"{k} at {at} seen by {request.request_id} at {request.received_at}")
        self.last_notebook_ids = list(self.seen_news)[-1:]
        return Decision(request_id=request.request_id, system=self.name, ranking=[request.table[0].vessel_id, NO_SHIP])

    def learn(self, request, feedback):
        self.calls.append(("learn", request.request_id, feedback.accepted))

    def end_day(self, day):
        self.calls.append(("end_day", str(day)))

    def end_week(self, week):
        self.calls.append(("end_week", week))

    def notebook_events(self):
        out, self._events = self._events, []
        return out


def rows(run_dir) -> list[dict]:
    return [json.loads(line) for line in (run_dir / "log.jsonl").read_text().splitlines()]


def test_smoke_order_and_format(course, operator, tmp_path):
    sys_ = Recorder()
    cfg = play(sys_, course, operator, tmp_path, "smoke", "t-smoke")
    log = rows(tmp_path)
    assert {r["kind"] for r in log} <= KINDS
    dec = [r for r in log if r["kind"] == "decision"]
    assert all(set(r) == DECISION_KEYS for r in dec)
    # weeks 1 and 2 of the stream: 43 + 42 emails (docs/NIGHT_RUN.md B2), and the weekly probes of those weeks
    split_n = Counter(r["split"] for r in dec)
    assert split_n["stream"] == 85
    assert split_n["weekly"] == sum(len(d.probes) for d in course.days() if d.week <= 2)
    # feedback only for non-automatic stream emails, right after their decision, and learn sees the same
    fb = [r for r in log if r["kind"] == "feedback"]
    auto = [r for r in dec if r["automatic"]]
    assert len(fb) == split_n["stream"] - sum(r["split"] == "stream" for r in auto)
    for i, r in enumerate(log):
        if r["kind"] == "feedback":
            assert log[i - 1]["kind"] == "decision" and log[i - 1]["request_id"] == r["request_id"]
            assert set(r) == {"kind", "request_id", "accepted", "final", "message"}
    assert [c[1] for c in sys_.calls if c[0] == "learn"] == [r["request_id"] for r in fb]
    # automatic emails are never shown to the system
    decided = {c[1] for c in sys_.calls if c[0] == "decide"}
    assert all(r["request_id"] not in decided and r["choice"] == NO_SHIP for r in auto)
    assert sys_.calls[0] == ("start", 1138)
    assert [c[1] for c in sys_.calls if c[0] == "end_week"] == [1, 2]
    assert [r["week"] for r in log if r["kind"] == "end_week"] == [1, 2]
    # decisions in time order, and nothing is seen before its available_at
    times = [r["received_at"] for r in dec]
    assert times == sorted(times)
    assert sys_.violations == []
    # the hidden reason code and other hidden words never reach the log
    text = (tmp_path / "log.jsonl").read_text()
    for needle in ["reason_code", "should_offer", "customer_no_scrubber", "hidden_exclusion", "rules_applied"]:
        assert needle not in text
    assert cfg["tier"] == "smoke" and cfg["splits"] == ["stream", "weekly"] and cfg["finished"]
    assert json.loads((tmp_path / "config.json").read_text())["data_version"] == "course-1.0"


def test_news_released_by_received_at(course, operator, tmp_path):
    """NEWS-0067 (Alexandria closes, 2 Oct 00:00) is logged as a notebook add and stamped at its own time."""
    sys_ = Recorder()
    play(sys_, course, operator, tmp_path, "smoke", "t-news")
    adds = {r["entry"]["id"]: r for r in rows(tmp_path) if r["kind"] == "notebook"}
    assert adds["NEWS-0067"]["at"] == "2026-10-02T00:00:00+00:00"
    assert adds["NEWS-0067"]["op"] == "add"
    # NEWS-0068 is at 6 Oct 07:00: it reaches the system that day, before the first email after 07:00
    begin = [c[1] for c in sys_.calls if c[0] == "begin_day"]
    assert begin.count("2026-10-06") >= 1


def test_play_day_splits_begin_day_at_item_time(course, tmp_path):
    """6 Oct: emails before 07:00 do not see NEWS-0068, emails after do (hand-checked from news.jsonl)."""
    day = next(d for d in course.days() if str(d.date) == "2026-10-06")
    sys_ = Recorder()
    h = Harness(sys_, course, operator=OperatorDoor(), log=RunLog(tmp_path / "log.jsonl"))
    h.play_day(day, "stream", "weekly")
    assert sys_.violations == []
    assert "NEWS-0068" in sys_.seen_news
    assert sys_.calls[0][0] == "begin_day" and sys_.calls[-1][0] == "end_day"


def test_retention_rounds_only_when_the_brain_changes(course, operator, tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    play(Recorder(brain_changes=True), course, operator, a, "full", "t-a")
    play(Recorder(brain_changes=False), course, operator, b, "full", "t-b")
    ret_a = Counter(r["week"] for r in rows(a) if r["kind"] == "decision" and r["split"] == "retention")
    ret_b = Counter(r["week"] for r in rows(b) if r["kind"] == "decision" and r["split"] == "retention")
    assert ret_a == {0: 98, 4: 98, 8: 98}
    assert ret_b == {0: 98}


def test_gate_g3_b3_full_stream_is_781(course, operator, tmp_path):
    """B3 through the harness gives Paul's number (validation-report.json: 78.1 stream, 76.6 weekly, 88.8 retention)."""
    play(B3FirstLine(course), course, operator, tmp_path, "full", "t-b3")
    q = quick_scores(tmp_path, course)
    assert q["stream"] == {"n": 343, "right": 268, "pct": 78.1}
    assert q["weekly"]["pct"] == 76.6 and q["retention@0"]["pct"] == 88.8


def test_b5_is_perfect_and_b0_is_seeded(course, operator, tmp_path):
    cfg = load_config()
    play(make_system("B5", course, cfg), course, operator, tmp_path / "b5", "smoke", "t-b5")
    assert all(v["pct"] == 100.0 for v in quick_scores(tmp_path / "b5", course).values())
    for name in ("r1", "r2"):
        play(make_system("B0", course, cfg), course, operator, tmp_path / name, "smoke", name)
    choices = [[r["choice"] for r in rows(tmp_path / n) if r["kind"] == "decision"] for n in ("r1", "r2")]
    assert choices[0] == choices[1]


def test_dev_tier_has_no_feedback(course, operator, tmp_path):
    play(B3FirstLine(course), course, operator, tmp_path, "dev", "t-dev")
    log = rows(tmp_path)
    assert {r["kind"] for r in log} == {"decision"}
    assert len(log) == 238
    assert quick_scores(tmp_path, course)["dev"]["pct"] == 89.1  # docs/NIGHT_RUN.md G4: B3 on dev


def test_full_tier_on_pauls_world_has_no_change_split(course, operator, tmp_path):
    """Paul's world has no change exams: the full tier keeps its three splits, and config.json names the world."""
    cfg = play(Recorder(), course, operator, tmp_path, "full", "t-paul")
    assert cfg["splits"] == ["stream", "weekly", "retention"]
    assert (cfg["data_dir"], cfg["sim_dir"], cfg["data_version"]) == ("argo-sim/data", "argo-sim", "course-1.0")
    assert not any(r.get("split") == "change" or "round" in r for r in rows(tmp_path))
