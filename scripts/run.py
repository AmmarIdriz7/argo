"""Run one system on one tier through the harness and write runs/<run_id>/ (the shared run format).

    PYTHONPATH=src .venv/bin/python scripts/run.py --system B3 --tier full --run-id b3-full
    PYTHONPATH=src .venv/bin/python scripts/run.py --system B3 --tier full --run-id ext1-b3-full --config configs/ext.yaml

A sealed world (the exam world ext-seed3, configs/exam.yaml) needs --final: only for a final run, once per system,
after its guess is committed. Every opening is written to runs/exam_opens.log (argo.sim.course.check_seal).

The config's data section picks the world (Paul's argo-sim/data by default, or data/worlds/<name> of sim-ext); the
operator is that world's own (argo.sim.operator.OperatorDoor.for_course).

A system with a model (V1) must be started through the guard (B1a):

    .venv/bin/python scripts/guard.py --name v1-smoke -- .venv/bin/python scripts/run.py --system V1 --tier smoke --run-id v1-smoke

At the end: argo.eval.metrics writes scores.json if that module exists; then done.json with the quick top-1
numbers (the queue skips a job once done.json or scores.json is there).
"""

from __future__ import annotations

import os
import sys

# scripts/ is sys.path[0]; scripts/queue.py would shadow the standard library's queue (used by mlx_lm).
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import argparse  # noqa: E402
import importlib  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402

from argo.config import DEFAULT_CONFIG, REPO, load_config  # noqa: E402
from argo.eval.harness import TIERS, now_iso, play, quick_scores  # noqa: E402
from argo.eval.systems import SYSTEMS, make_system  # noqa: E402
from argo.sim.course import FINAL_ENV, Course  # noqa: E402
from argo.sim.operator import OperatorDoor  # noqa: E402


def write_scores(run_dir) -> str:
    """Call argo.eval.metrics if it exists (another builder writes it). Never fails the run."""
    try:
        metrics = importlib.import_module("argo.eval.metrics")
    except ImportError:
        return "metrics module missing"
    for fn in ("write_scores", "score_run"):
        f = getattr(metrics, fn, None)
        if callable(f):
            try:
                f(run_dir)
                return f"metrics.{fn} ok"
            except Exception as e:  # noqa: BLE001 - the run itself is done, report and go on
                return f"metrics.{fn} failed: {e!r}"
    return "metrics has no write_scores/score_run"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--system", required=True, choices=SYSTEMS)
    ap.add_argument("--tier", required=True, choices=sorted(TIERS))
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", default=None, help="model id for V systems (default: the system's own)")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--final", action="store_true",
                    help="open a sealed world (the exam world): only for a final run, after its guess is committed")  # fmt: skip
    a = ap.parse_args()
    if a.final:
        os.environ[FINAL_ENV] = "1"

    t0 = time.time()  # wall clock (perf_counter stops while macOS suspends the process)
    cfg = load_config(a.config)
    course = Course.from_config(cfg)
    system = make_system(a.system, course, cfg, model=a.model)
    model = getattr(system, "model_desc", None) or getattr(system, "model", None)  # V3/V4a: model+adapter
    run_dir = REPO / "runs" / a.run_id
    play(system, course, OperatorDoor.for_course(course), run_dir, a.tier, a.run_id, model=model, cfg_path=a.config)
    quick = quick_scores(run_dir, course)
    scores = write_scores(run_dir)
    seconds = round(time.time() - t0, 1)
    done = {"run_id": a.run_id, "finished": now_iso(), "seconds": seconds, "quick_top1": quick, "scores": scores}
    (run_dir / "done.json").write_text(json.dumps(done, indent=1))
    print(json.dumps(done))
    return 0


if __name__ == "__main__":
    sys.exit(main())
