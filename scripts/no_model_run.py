"""A run with no model: the system's ranker always takes the first line of the table it is shown.

    PYTHONPATH=src .venv/bin/python scripts/no_model_run.py --system V3-hand-filter \
        --config configs/ext_handfilter_a_r.yaml --run-id ext1-handfilter-a-calc-full

For V3-hand-filter this is "the calculator plus the hand rules in code": code removes the ships (or answers no
ship) that the notes it can check say, and the first remaining line is the answer. So it shows what code alone
does with the notes, and the model runs of the same notes show what the model adds or breaks. No model is loaded,
so no guard is needed. Writes runs/<run id>/ like scripts/run.py (log.jsonl, scores.json, done.json); done.json
and config.json say "first-line ranker, no model".
"""

from __future__ import annotations

import os
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import argparse  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402

from argo.config import REPO, load_config  # noqa: E402
from argo.eval.harness import TIERS, now_iso, play, quick_scores  # noqa: E402
from argo.eval.systems import SYSTEMS, make_system  # noqa: E402
from argo.sim.course import Course  # noqa: E402
from argo.sim.operator import OperatorDoor  # noqa: E402

NO_MODEL = "first-line ranker, no model"


class FirstLine:
    """Takes the first table line (then the others in table order, N last)."""

    name = "first-line"

    def rank(self, prompt) -> list[str]:
        return list(prompt.options)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--system", required=True, choices=SYSTEMS)
    ap.add_argument("--config", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--tier", default="full", choices=sorted(TIERS))
    a = ap.parse_args(argv)
    run_dir = REPO / "runs" / a.run_id
    if (run_dir / "done.json").exists():
        raise SystemExit(f"{run_dir} is done already: use a new run id")
    t0 = time.time()
    cfg = load_config(a.config)
    course = Course.from_config(cfg)
    system = make_system(a.system, course, cfg, ranker=FirstLine())
    play(system, course, OperatorDoor.for_course(course), run_dir, a.tier, a.run_id, model=NO_MODEL, cfg_path=a.config)
    quick = quick_scores(run_dir, course)
    from argo.eval import metrics

    metrics.score_run(run_dir)
    done = {"run_id": a.run_id, "finished": now_iso(), "seconds": round(time.time() - t0, 1), "quick_top1": quick,
            "scores": "metrics.score_run ok", "ranker": NO_MODEL}  # fmt: skip
    (run_dir / "done.json").write_text(json.dumps(done, indent=1))
    print(json.dumps(done))
    return 0


if __name__ == "__main__":
    sys.exit(main())
