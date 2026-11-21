"""Write small FAKE runs in the shared run format, for the report and play-page tests (no model involved).

    PYTHONPATH=src .venv/bin/python scripts/fake_run.py [--weeks 8] [--out runs]

Writes two run folders:
* runs/fake-calc     always the first line of the table (this is B3, so the stream top-1 must be 78.1%)
* runs/fake-learner  PRETEND learner: takes the right answer with a probability that grows each week (it peeks
                     at the truth, so its numbers mean nothing), keeps a notebook of news and corrections.

Both use the real data door and Paul's operator through the wrapper, so ids, tables and messages are real.
The run ids start with 'fake-' and the system names with 'FAKE', so the report can leave them out.
"""

from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from argo.config import DEFAULT_CONFIG, config_hash  # noqa: E402
from argo.schemas import NO_SHIP, Decision, Request  # noqa: E402
from argo.sim.course import Course  # noqa: E402
from argo.sim.operator import OperatorDoor  # noqa: E402

RETENTION_WEEKS = (0, 4, 8)


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def git_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


class FakeSystem:
    def __init__(self, name: str, learner: bool, course: Course, seed: int = 7):
        self.name, self.learner, self.course = name, learner, course
        self.rng = random.Random(seed)
        self.notebook: dict[str, dict] = {}
        self.week = 0
        self.n = 0

    def choose(self, req: Request) -> tuple[str, list[str]]:
        table = [q.vessel_id for q in req.table]
        if not table:
            return NO_SHIP, [NO_SHIP]
        choice = table[0]
        if self.learner and self.rng.random() < 0.1 + 0.07 * self.week:
            choice = self.course.truth(req.request_id).correct  # the pretend part: it peeks
        ranking = [choice] + [x for x in [*table, NO_SHIP] if x != choice]
        return choice, ranking

    def add(self, typ: str, text: str, source: str, at: datetime) -> dict:
        self.n += 1
        e = {"id": f"nb-{self.n:03d}", "type": typ, "text": text[:300], "source": source, "created": iso(at),
             "status": "active", "replaces": None, "uses": 0}  # fmt: skip
        self.notebook[e["id"]] = e
        return e

    def retire(self, eid: str) -> dict:
        e = self.notebook.pop(eid) | {"status": "retired"}
        return e


def decision_row(split: str, req: Request, week: int | None, choice: str, ranking: list[str], secs: float,
                 nb: list[str]) -> dict:  # fmt: skip
    return {"kind": "decision", "split": split, "request_id": req.request_id, "received_at": iso(req.received_at),
            "week": week, "choice": choice, "ranking": ranking, "table": [q.vessel_id for q in req.table],
            "automatic": req.automatic, "seconds": secs, "notebook_ids": nb}  # fmt: skip


def play(course: Course, op: OperatorDoor, system: FakeSystem, weeks: int) -> list[dict]:
    log: list[dict] = []
    retention = course.requests("retention")

    def ask_retention(week: int) -> None:
        for req in retention:
            choice, ranking = system.choose(req)
            log.append(decision_row("retention", req, week, choice, ranking, 0.0, sorted(system.notebook)))

    if system.learner:
        ask_retention(0)
    for day in course.days():
        if day.week > weeks:
            break
        system.week = day.week
        if system.learner:
            for item in day.news:
                text = item.text.lower()
                if "reopen" in text or "resume" in text:
                    for eid, e in list(system.notebook.items()):
                        if e["type"] == "fact" and ("closed" in e["text"].lower() or "suspended" in e["text"].lower()):
                            log.append({"kind": "notebook", "op": "retire", "entry": system.retire(eid), "at": iso(item.available_at)})
                if any(w in text for w in ("closed", "suspended", "reopen", "resume", "sold")):
                    e = system.add("fact", item.text, item.news_id, item.available_at)
                    log.append({"kind": "notebook", "op": "add", "entry": e, "at": iso(item.available_at)})
        for req in sorted(day.requests + day.probes, key=lambda r: r.received_at):
            split = "stream" if req in day.requests else "weekly"
            choice, ranking = system.choose(req)
            secs = round(system.rng.uniform(0.3, 0.5), 3) if system.learner else 0.0
            log.append(decision_row(split, req, day.week, choice, ranking, secs, sorted(system.notebook)))
            if split != "stream" or req.automatic:
                continue
            fb = op.feedback(Decision(request_id=req.request_id, system=system.name, ranking=ranking)).feedback
            log.append({"kind": "feedback", "request_id": req.request_id, "accepted": fb.accepted,
                        "final": fb.correct, "message": fb.message})  # fmt: skip
            if system.learner and not fb.accepted:
                e = system.add("example", f"{req.customer}: {fb.message}", req.request_id, req.received_at)
                log.append({"kind": "notebook", "op": "add", "entry": e, "at": iso(req.received_at)})
        if day.date.weekday() == (course.stream_start.weekday() + 6) % 7:  # last day of a stream week
            if system.learner:
                n_ex = sum(1 for r in log if r["kind"] == "decision" and r["split"] == "stream" and r["week"] == day.week)
                log.append({"kind": "train", "week": day.week, "examples": n_ex,
                            "seconds": round(system.rng.uniform(60, 120), 1), "adapter": f"fake/adapter-w{day.week}"})  # fmt: skip
                if day.week in RETENTION_WEEKS:
                    ask_retention(day.week)
            log.append({"kind": "end_week", "week": day.week, "at": iso(datetime.combine(day.date, datetime.max.time(), UTC))})
    return log


def write_run(out: Path, run_id: str, system: str, log: list[dict], started: str) -> Path:
    d = out / run_id
    d.mkdir(parents=True, exist_ok=True)
    splits = sorted({r["split"] for r in log if r["kind"] == "decision"})
    course_version = json.loads((REPO / "argo-sim/data/manifest.json").read_text()).get("version")
    cfg = {"run_id": run_id, "system": system, "tier": "smoke", "git_commit": git_commit(),
           "config_hash": config_hash(DEFAULT_CONFIG), "model": None, "data_version": course_version,
           "splits": splits, "started": started, "finished": now()}  # fmt: skip
    (d / "config.json").write_text(json.dumps(cfg, indent=1))
    (d / "log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in log))
    return d


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Write fake runs in the shared run format.")
    ap.add_argument("--weeks", type=int, default=8)
    ap.add_argument("--out", default=str(REPO / "runs"))
    a = ap.parse_args(argv)
    course = Course()
    for run_id, system, learner in (("fake-calc", "FAKE-B3", False), ("fake-learner", "FAKE-learner", True)):
        started = now()
        log = play(course, OperatorDoor(), FakeSystem(system, learner, course), a.weeks)
        print(write_run(Path(a.out), run_id, system, log, started))


if __name__ == "__main__":
    main()
