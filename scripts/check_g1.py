"""Gate G1 (docs/NIGHT_RUN.md P1): B1 to B4 through our data door must give exactly the world's own numbers.

Compares our accuracy with the world's validation-report.json for every split, per stream week for B3 and B4, and,
for a world with change exams (docs/DATA_EXT.md), per change for decides and control emails. Prints ours vs the
report, then counts of every set. Exits 1 on any mismatch. No model is loaded.

    PYTHONPATH=src .venv/bin/python scripts/check_g1.py [--json out.json]                  # Paul's world (config)
    PYTHONPATH=src .venv/bin/python scripts/check_g1.py --world data/worlds/ext-1 [--json out.json]
    PYTHONPATH=src .venv/bin/python scripts/check_g1.py --config configs/ext.yaml
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter

from argo.config import DEFAULT_CONFIG, REPO, load_config
from argo.eval.baselines import PAUL_NAMES, accuracy, predict_all
from argo.sim.course import Course

PAUL_SPLIT = {"train": "history/train", "dev": "history/dev", "stream": "stream/stream",
              "weekly": "probes/weekly", "retention": "probes/retention", "change": "probes/change"}  # fmt: skip


def change_accuracy(course: Course) -> dict[str, dict[str, float]]:
    """B1 to B4 on the change exam split per "<change>/decides" and "<change>/control", like the report's
    change_exam_baselines_accuracy_pct."""
    hits: dict = {}
    for r in course.requests("change"):
        info = course.change_info(r.request_id)
        group = f"{info['change']}/{'control' if info['control'] else 'decides'}"
        correct = course.truth(r.request_id).correct
        for name, pred in predict_all(course, r).items():
            a, n = hits.get((name, group), (0, 0))
            hits[(name, group)] = (a + (pred == correct), n + 1)
    out: dict = {}
    for (name, group), (a, n) in sorted(hits.items()):
        out.setdefault(name, {})[group] = round(100 * a / n, 1)
    return out


def compare(course: Course) -> tuple[list[dict], bool]:
    report = json.loads((course.data / "validation-report.json").read_text())
    rows, ok = [], True
    for split in course.splits:
        ours = accuracy(course, split)
        for name, paul_key in PAUL_NAMES.items():
            paul = report["baselines_accuracy_pct"][paul_key][PAUL_SPLIT[split]]
            rows.append(dict(split=split, week=None, system=name, ours=ours[name], paul=paul))
    weekly = accuracy(course, "stream", by_week=True)
    for name in ("B3", "B4"):
        paul_weeks = report["calculator_baselines_by_stream_week"][PAUL_NAMES[name]]
        for week, paul in paul_weeks.items():
            rows.append(dict(split="stream", week=int(week), system=name, ours=weekly[name].get(int(week)), paul=paul))
    if "change" in course.splits:
        ours_ch = change_accuracy(course)
        for name, paul_key in PAUL_NAMES.items():
            paul_groups = report["change_exam_baselines_accuracy_pct"][paul_key]
            for group in sorted(set(paul_groups) | set(ours_ch.get(name, {}))):
                rows.append(dict(split="change", week=None, group=group, system=name,
                                 ours=ours_ch.get(name, {}).get(group), paul=paul_groups.get(group)))  # fmt: skip
    for r in rows:
        r["match"] = r["ours"] == r["paul"]
        ok = ok and r["match"]
    return rows, ok


def counts(course: Course) -> dict:
    out = {}
    for split in course.splits:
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
    ap.add_argument("--world", help="a world folder (e.g. data/worlds/ext-1); its code folder comes from its manifest")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG), help="config whose data section names the world")
    args = ap.parse_args()
    if args.world:
        cfg = load_config(args.config)
        course = Course.from_world(REPO / args.world if not args.world.startswith("/") else args.world,
                                   max_rows=cfg["table"]["max_rows"], handbook_at=cfg["table"]["handbook_at"])  # fmt: skip
    else:
        course = Course.from_config(load_config(args.config))
    rows, ok = compare(course)
    print(f"world {course.describe()['data_dir']} (code {course.describe()['sim_dir']}), "
          f"data version {course.manifest['version']}")  # fmt: skip
    for split in ("stream", "change"):
        if not any(r["split"] == split for r in rows):
            continue
        print(f"{split}, the four G1 numbers (ours vs validation-report.json):")
        for r in rows:
            if r["split"] == split and r["week"] is None and "group" not in r:
                print(f"  {r['system']} {PAUL_NAMES[r['system']]:32s} ours {r['ours']:5.1f}  report {r['paul']:5.1f}"
                      f"  {'ok' if r['match'] else 'MISMATCH'}")  # fmt: skip
    groups = [r for r in rows if "group" in r]
    if groups:
        print(f"change exams per change: {sum(r['match'] for r in groups)} of {len(groups)} match")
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
            json.dump({"gate": "G1", "world": course.describe(), "passed": ok, "rows": rows, "counts": c}, f, indent=1)
    print("G1", "PASSED" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
