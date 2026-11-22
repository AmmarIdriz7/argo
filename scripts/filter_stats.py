"""Filter report for V3-filter / V4a-filter runs (extra after the results). Eval side: reads the truth for scoring.

    PYTHONPATH=src .venv/bin/python scripts/filter_stats.py runs/<run_id> [...]
    PYTHONPATH=src .venv/bin/python scripts/filter_stats.py --fake V4a-filter --tier full --out <dir>

Per run: top-1 per split, how often each filter fired (emails), and NO_SHIP answers from a filter that were wrong.
--fake plays the system with a first-line fake ranker (no model; the V2 adapter also always takes line A), to
check the filters before the real run.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from argo.config import DEFAULT_CONFIG, load_config  # noqa: E402
from argo.schemas import NO_SHIP  # noqa: E402
from argo.sim.course import Course  # noqa: E402


class FirstLine:
    name = "first-line"

    def rank(self, prompt):
        return list(prompt.options)


def stats(run_dir: Path, course: Course) -> dict:
    rows = [json.loads(line) for line in (run_dir / "log.jsonl").read_text().splitlines() if line.strip()]
    notes = {r["entry"]["source"]: r["entry"] for r in rows
             if r["kind"] == "notebook" and r["op"] == "add" and r["entry"].get("type") == "filter"}  # fmt: skip
    by_split: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    fired: Counter = Counter()
    effect: Counter = Counter()
    wrong_no_ship: list[dict] = []
    for r in rows:
        if r["kind"] != "decision":
            continue
        rid = r["request_id"]
        correct = course.truth(rid).correct
        by_split[r["split"]][0] += r["choice"] == correct
        by_split[r["split"]][1] += 1
        note = notes.get(rid)
        if note is None:
            continue
        for name in sorted({f["filter"] for f in note["filters"]}):
            fired[name] += 1
        first = r["table"][0] if r["table"] else NO_SHIP
        effect["changed_answer"] += r["choice"] != first
        effect["fixed"] += r["choice"] == correct and first != correct
        effect["broke"] += r["choice"] != correct and first == correct
        if r["choice"] == NO_SHIP and correct != NO_SHIP:
            wrong_no_ship.append({"request_id": rid, "split": r["split"], "correct": correct, "text": note["text"],
                                  "from": [f["from"] for f in note["filters"]]})  # fmt: skip
    return {"run": run_dir.name,
            "top1": {s: {"pct": round(100 * a / n, 1), "n": n} for s, (a, n) in by_split.items()},
            "filter_emails": dict(fired), "effect_vs_first_line": dict(effect),
            "wrong_no_ship": len(wrong_no_ship), "wrong_no_ship_cases": wrong_no_ship}  # fmt: skip


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*")
    ap.add_argument("--fake", default=None, help="system name to play with the first-line fake ranker")
    ap.add_argument("--tier", default="full")
    ap.add_argument("--out", default=None, help="folder for the fake run (default: scratch under runs/night)")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    a = ap.parse_args()
    cfg = load_config(a.config)
    course = Course.from_config(cfg)
    dirs = [Path(p) for p in a.runs]
    if a.fake:
        from argo.eval.harness import play
        from argo.eval.systems import make_system
        from argo.sim.operator import OperatorDoor

        out = Path(a.out or REPO / "runs" / "night" / "filter-fake") / f"{a.fake.lower()}-{a.tier}"
        system = make_system(a.fake, course, cfg, ranker=FirstLine())
        play(system, course, OperatorDoor.for_course(course), out, a.tier, out.name, model="fake first-line", cfg_path=a.config)
        dirs.append(out)
    for d in dirs:
        print(json.dumps(stats(d, course), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
