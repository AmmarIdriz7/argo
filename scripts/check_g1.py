"""Gate G1 (docs/NIGHT_RUN.md P1): B1 to B4 through our data door must give exactly Paul's numbers.

Compares our accuracy with argo-sim/data/validation-report.json for every split, and per stream week for B3 and
B4. Prints ours vs Paul's, then counts of every set. Exits 1 on any mismatch. No model is loaded.

    PYTHONPATH=src .venv/bin/python scripts/check_g1.py [--json out.json]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter

from argo.config import load_config
from argo.eval.baselines import PAUL_NAMES, accuracy
from argo.sim.course import SPLITS, Course

PAUL_SPLIT = {"train": "history/train", "dev": "history/dev", "stream": "stream/stream",
              "weekly": "probes/weekly", "retention": "probes/retention"}  # fmt: skip


def compare(course: Course) -> tuple[list[dict], bool]:
    report = json.loads((course.data / "validation-report.json").read_text())
    rows, ok = [], True
    for split in SPLITS:
        ours = accuracy(course, split)
        for name, paul_key in PAUL_NAMES.items():
            paul = report["baselines_accuracy_pct"][paul_key][PAUL_SPLIT[split]]
            rows.append(dict(split=split, week=None, system=name, ours=ours[name], paul=paul))
    weekly = accuracy(course, "stream", by_week=True)
    for name in ("B3", "B4"):
        paul_weeks = report["calculator_baselines_by_stream_week"][PAUL_NAMES[name]]
        for week, paul in paul_weeks.items():
            rows.append(dict(split="stream", week=int(week), system=name, ours=weekly[name].get(int(week)), paul=paul))
    for r in rows:
        r["match"] = r["ours"] == r["paul"]
        ok = ok and r["match"]
    return rows, ok


def counts(course: Course) -> dict:
    out = {}
    for split in SPLITS:
        views = course.requests(split)
        in_table = sum(course.truth(r.request_id).correct in {q.vessel_id for q in r.table} for r in views)
        offers = sum(course.truth(r.request_id).correct != "NO_SHIP" for r in views)
        out[split] = dict(emails=len(views), with_feasible_ship=sum(not r.automatic for r in views),
                          offers=offers, right_ship_in_table=in_table)  # fmt: skip
    out["stream_per_week"] = dict(sorted(Counter(r.week for r in course.requests("stream")).items()))
    out["lexicon_probes"] = len(course.lexicon_probes())
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", help="also write the result to this file")
    args = ap.parse_args()
    course = Course.from_config(load_config())
    rows, ok = compare(course)
    print(f"data version {course.manifest['version']}")
    print("stream, the four G1 numbers:")
    for r in rows:
        if r["split"] == "stream" and r["week"] is None:
            print(f"  {r['system']} {PAUL_NAMES[r['system']]:32s} ours {r['ours']:5.1f}  paul {r['paul']:5.1f}"
                  f"  {'ok' if r['match'] else 'MISMATCH'}")  # fmt: skip
    bad = [r for r in rows if not r["match"]]
    print(f"all comparisons: {len(rows) - len(bad)} of {len(rows)} match")
    for r in bad:
        print(f"  MISMATCH {r}")
    c = counts(course)
    print("counts:")
    for split, v in c.items():
        print(f"  {split}: {v}")
    if args.json:
        with open(args.json, "w") as f:
            json.dump({"gate": "G1", "passed": ok, "rows": rows, "counts": c}, f, indent=1)
    print("G1", "PASSED" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
