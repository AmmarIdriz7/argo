"""Time one V4b weekly retrain (docs/NIGHT_RUN.md B4.5: more than 3 minutes -> retrain every 2 weeks).

Uses history/dev emails as a stand-in week (36 emails with feasible ships and their final answers), the real
V4b code path (free the model, mlx_lora.py child, reload), and throws the adapter away. Run through the guard:

    .venv/bin/python scripts/guard.py --name retrain-check -- .venv/bin/python scripts/retrain_check.py
"""

from __future__ import annotations

import os
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import argparse  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import time  # noqa: E402

from argo.config import DEFAULT_CONFIG, REPO, load_config  # noqa: E402
from argo.eval.systems import make_brain_system  # noqa: E402
from argo.schemas import Feedback  # noqa: E402
from argo.sim.course import Course  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--emails", type=int, default=36, help="about one stream week")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    a = ap.parse_args()
    cfg = load_config(a.config)
    course = Course.from_config(cfg)
    system = make_brain_system("V4b-replay", cfg)
    system.work_dir = REPO / "runs" / "brain" / "retrain-check"
    if system.work_dir.exists():
        shutil.rmtree(system.work_dir)
    t0 = time.time()
    system.start(course.handbook, course.history("train"), [], [])
    load_s = round(time.time() - t0, 1)
    week = [r for r in course.history("dev") if not r.request.automatic][: a.emails]
    for r in week:
        system.decide(r.request)
        system.learn(r.request, Feedback(request_id=r.request.request_id, accepted=True, correct=r.chosen, message=""))
    system.end_week(1)
    ev = system.train_events()[0]
    out = {"emails": len(week), "load_seconds": load_s, **ev}
    (REPO / "runs" / "brain" / "retrain_check.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))
    shutil.rmtree(system.work_dir, ignore_errors=True)
    return 0 if "error" not in ev else 1


if __name__ == "__main__":
    sys.exit(main())
