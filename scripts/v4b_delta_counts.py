"""How many examples weekly retraining on the delta would train on, per week, without any model (no model job).

It replays the operator's replies of an old run log (by default the calculator, B3) into the real V4b system of a
config, with a fake trainer that only counts. So the counts come from the same code a real run uses
(argo.models.system_v4b_delta with brain.retrain_delta: true, or plain V4b without it), for a model that answers
like the calculator. Then it estimates the run time from the seconds per example of a reference run.

    PYTHONPATH=src .venv/bin/python scripts/v4b_delta_counts.py
    PYTHONPATH=src .venv/bin/python scripts/v4b_delta_counts.py --config configs/ext_r.yaml   # plain V4b, as before

Eval side (a script): it reads the public view of the world through argo.sim.course, and the run log.
"""

from __future__ import annotations

import os
import sys

# scripts/ is sys.path[0]; scripts/queue.py would shadow the standard library's queue.
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import argparse  # noqa: E402
import json  # noqa: E402
from datetime import datetime  # noqa: E402
from pathlib import Path  # noqa: E402

from argo.config import REPO, load_config  # noqa: E402
from argo.eval.systems import make_system  # noqa: E402
from argo.schemas import Feedback  # noqa: E402
from argo.sim.course import Course  # noqa: E402


class NoRanker:
    """Stands in for the model. Never asked: this script only calls learn and end_week."""

    def close(self) -> None:
        pass


class CountingTrainer:
    """A fake trainer: keeps the kinds of the examples, trains nothing."""

    def __init__(self):
        self.calls: list[list[str]] = []

    def __call__(self, examples, out_dir, settings, epochs=1.0, resume_from=None):
        self.calls.append([e.kind for e in examples])
        return {"adapter": str(Path(out_dir) / "adapter"), "seconds": 0.0}


def read_log(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def count_weeks(system, course, rows: list[dict]) -> list[dict]:
    """Feed the stream feedback of `rows` into `system` in log order and end each week as the log does.
    Returns the system's train events (one per week that trains, or says why it does not)."""
    system.trainer = CountingTrainer()
    system.loader = lambda path: NoRanker()
    system.start(course.handbook, course.history("train"), [], [])
    events = []
    for r in rows:
        if r["kind"] == "feedback":
            fb = Feedback(request_id=r["request_id"], accepted=r["accepted"], correct=r["final"], message=r["message"])
            system.learn(course.request(r["request_id"]), fb)
        elif r["kind"] == "end_week":
            system.end_week(r["week"])
            events += system.train_events()
    return events


def run_minutes(run_dir: Path) -> float:
    c = json.loads((run_dir / "config.json").read_text())
    start, end = (datetime.fromisoformat(c[k]) for k in ("started", "finished"))
    return (end - start).total_seconds() / 60


def time_estimate(events: list[dict], ref_dir: Path) -> dict:
    """Minutes for a run with these train events, from a reference run on the same world and tier:
    the reference time without training (answering the emails) + seconds per training example x examples
    + the reference's model reload time per training week."""
    ref_dir = Path(ref_dir).resolve()
    ref = [r for r in read_log(ref_dir / "log.jsonl") if r["kind"] == "train"]
    total, train = run_minutes(ref_dir), sum(t["seconds"] for t in ref) / 60
    per_example = sum(t["train_seconds"] for t in ref) / sum(t["examples"] for t in ref)
    reload = sum(t["seconds"] - t["train_seconds"] for t in ref) / len(ref)
    trained = [e for e in events if e["examples"]]
    train_new = (sum(e["examples"] for e in trained) * per_example + len(trained) * reload) / 60
    name = str(ref_dir.relative_to(REPO)) if ref_dir.is_relative_to(REPO) else str(ref_dir)
    return {"reference_run": name, "reference_minutes": round(total, 1),
            "reference_training_minutes": round(train, 1), "reference_answering_minutes": round(total - train, 1),
            "seconds_per_example": round(per_example, 3), "reload_seconds_per_week": round(reload, 1),
            "training_minutes": round(train_new, 1), "estimated_minutes": round(total - train + train_new, 1)}  # fmt: skip


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=str(REPO / "configs" / "ext_v4b_delta.yaml"))
    ap.add_argument("--log", default=str(REPO / "runs" / "ext1-b3-full" / "log.jsonl"), help="run log to replay")
    ap.add_argument("--system", default="V4b-replay")
    ap.add_argument("--reference", default=str(REPO / "runs" / "ext1-v4b-replay-s10-full"), help="run for the time")
    ap.add_argument("--out", default=None, help="also write the result as JSON here")
    a = ap.parse_args()
    cfg = load_config(a.config)
    course = Course.from_config(cfg)
    system = make_system(a.system, course, cfg, ranker=NoRanker())
    events = count_weeks(system, course, read_log(Path(a.log)))
    keys = ("week", "examples", "overrules", "surprise_copies", "contrast", "new", "replay", "replay_pool", "skipped")
    weeks = [{k: e[k] for k in keys if k in e} for e in events]
    out = {"config": a.config, "log": a.log, "system": a.system, "class": type(system).__name__,
           "weeks": weeks, "total_examples": sum(e["examples"] for e in events),
           "time": time_estimate(events, Path(a.reference))}  # fmt: skip
    text = json.dumps(out, indent=1)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
