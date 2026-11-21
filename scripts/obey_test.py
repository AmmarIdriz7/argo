"""Obey test (docs/NIGHT_RUN.md B4.6): does the brain follow a notebook line?

30 history/dev emails whose final answer is a ship. Each gets one made-up notebook line that changes the answer:
a closed load port or a blocked customer (the answer becomes N), or the customer refusing the ship that was chosen
(the answer must leave that ship). Made-up lines only, never the real future rules (brain.fake_exclude).
The obey rate is the share of emails where the model's first choice follows the line.

    .venv/bin/python scripts/guard.py --name obey-nb -- .venv/bin/python scripts/obey_test.py \
        --adapter runs/brain/notebook/best --out runs/brain/obey/notebook.json
    .venv/bin/python scripts/guard.py --name obey-base -- .venv/bin/python scripts/obey_test.py --out runs/brain/obey/base.json
"""

from __future__ import annotations

import os
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import argparse  # noqa: E402
import json  # noqa: E402

from argo.config import DEFAULT_CONFIG, REPO, load_config  # noqa: E402
from argo.models.prompt import build_prompt  # noqa: E402
from argo.models.train import NOTEBOOK_LINES, OBEY_KINDS, NotebookAt, obey_cases, obey_prompt  # noqa: E402
from argo.sim.course import Course, ts  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--adapter", default=None, help="adapter dir; none = base model")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    a = ap.parse_args()

    cfg = load_config(a.config)
    brain = cfg.get("brain", {})
    exclude = brain.get("fake_exclude", [])
    course = Course.from_config(cfg)
    far = ts("2100-01-01T00:00:00Z")
    nb = NotebookAt(course.documents_at(far), course.news_at(far), course.handbook, limit=brain.get("notebook_lines", NOTEBOOK_LINES))
    dev = course.history("dev")
    seed = cfg["seeds"]["global"] + 7  # different from the training augmentation seed
    cases = obey_cases(dev, a.n, seed, exclude)

    from argo.models.ranker import MlxRanker

    model = brain.get("model", "mlx-community/Qwen2.5-3B-Instruct-4bit")
    ranker = MlxRanker(model, adapter_path=str(REPO / a.adapter) if a.adapter else None)
    rows = []
    for c in cases:
        r = c.record
        real = nb.lines(r.request)
        before = ranker.rank(build_prompt(r.request, course.handbook, real))[0]
        after = ranker.rank(obey_prompt(c, course.handbook, real))[0]
        rows.append({"request_id": r.request.request_id, "kind": c.fake.kind, "line": c.fake.line, "label": c.label,
                     "expected": c.fake.label, "before": before, "after": after, "follows": c.follows(after),
                     "exact": after == c.fake.label})  # fmt: skip
    by_kind = {k: round(100 * sum(x["follows"] for x in rows if x["kind"] == k) / max(1, sum(x["kind"] == k for x in rows)), 1)
               for k in OBEY_KINDS}  # fmt: skip
    summary = {"adapter": a.adapter, "n": len(rows), "obey_pct": round(100 * sum(x["follows"] for x in rows) / len(rows), 1),
               "exact_pct": round(100 * sum(x["exact"] for x in rows) / len(rows), 1), "by_kind": by_kind,
               "right_before_pct": round(100 * sum(x["before"] == x["label"] for x in rows) / len(rows), 1),
               "rows": rows}  # fmt: skip
    out = REPO / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
