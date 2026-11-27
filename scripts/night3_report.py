"""The morning table of the night of 24 to 25 Nov (docs/plans/night-25nov.md). No model.

    PYTHONPATH=src .venv/bin/python scripts/night3_report.py > runs/night3/report.txt

Writes results/delta_scores_ext1.json and .md for every finished ext-1 run first (scripts/delta_scores.py), then
prints, for tonight's runs and the reference runs: right answers per 100 on all test emails and just after a
change, each split into the delta (the calculator is wrong) and the safe emails (the calculator is right), and
the paired difference against the trained model (ext1-v2r-full) on the delta and on the safe emails. Then the
two trainings on the delta (T1, T2) on old emails (history/dev). Every number comes from a file in runs/.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import delta_scores  # noqa: E402
import night3_pick  # noqa: E402

ROWS = [  # (label, run id); reference runs first, then tonight's runs in the order of the night
    ("Calculator", "ext1-b3-full"),
    ("Limit: every written rule known", "ext1-b4-full"),
    ("Trained model (try 5)", "ext1-v2r-full"),
    ("Try 6b, no notes", "ext1-v2-n6b-full"),
    ("Try 8, no notes", "ext1-v2-t8-full"),
    ("Hand notes (a) + try 5", "ext1-hand-a-r-full"),
    ("Hand notes (b) + try 5", "ext1-hand-b-r-full"),
    ("Hand notes (a) + try 6b", "ext1-hand-a-n6b-full"),
    ("Hand notes (b) + try 6b", "ext1-hand-b-n6b-full"),
    ("Hand notes (a) + try 8", "ext1-hand-a-t8-full"),
    ("Hand notes (b) + try 8", "ext1-hand-b-t8-full"),
    ("Hand notes (c) + try 6b", "ext1-hand-c-n6b-full"),
    ("Hand notes (c) + try 8", "ext1-hand-c-t8-full"),
    ("Hand rules in code, no model", "ext1-handfilter-a-calc-full"),
    ("Hand rules in code + try 5", "ext1-handfilter-a-r-full"),
    ("Hand rules in code + try 8", "ext1-handfilter-a-t8-full"),
    ("T1 delta-heavy, no notes", "ext1-v2-t1-full"),
    ("T2 delta-only, no notes", "ext1-v2-t2-full"),
    *[(f"Hand notes ({s}) + {t.upper()}", f"ext1-hand-{s}-{t}-full") for t in ("t1", "t2") for s in ("a", "b")],
    ("Weekly retraining on the delta", "ext1-v4b-delta-full"),
]


def pc(p: dict) -> str:
    return "-" if not p or not p["n"] else f"{p['pct']:5.1f}"


def df(p: dict | None) -> str:
    if not p or p.get("diff") is None:
        return "-"
    return f"{p['diff']:+.1f} ({p['range'][0]:+.1f} to {p['range'][1]:+.1f})"


def main() -> int:
    runs = delta_scores.finished_runs("ext1")
    res = delta_scores.score(runs, "ext1-v2r-full")
    out = REPO / "results" / "delta_scores_ext1.json"
    out.write_text(json.dumps(res, indent=1))
    out.with_suffix(".md").write_text(delta_scores.markdown(res))
    print("World ext-1 (the look world). Right answers per 100. delta = emails where the calculator is wrong "
          "(stream n = 100, just after a change n = 243), safe = the others. In brackets: points against the "
          "trained model (ext1-v2r-full) on the same emails, with a 95% range.\n")  # fmt: skip
    head = f"  {'':34}{'run':24}{'all':>6}{'delta':>7}{'safe':>7}   {'delta vs trained':24}{'safe vs trained'}"
    for g, name in (("stream", "All test emails (stream)"), ("change@own", "Just after a change (change exams)")):
        print(name)
        print(head)
        for label, rid in ROWS:
            r = res["runs"].get(rid)
            if r is None:
                if not rid.startswith("ext1-hand-") or "-t" not in rid[-8:]:
                    print(f"  {label:34}{rid:24}  not run")
                continue
            gr = r["groups"][g]
            vs = gr.get("vs_reference", {})
            print(f"  {label:34}{rid:24}{pc(gr['all']):>6}{pc(gr['delta']):>7}{pc(gr['safe']):>7}   "
                  f"{df(vs.get('delta')):24}{df(vs.get('safe'))}")  # fmt: skip
        print()
    print("Stream delta by the rule that decides it (right / n): results/delta_scores_ext1.md\n")
    print("Training on the delta, checked on old emails (history/dev, sorted table; delta n is small, see the ranges)")
    for name in ("t1", "t2"):
        g = REPO / "runs" / "brain2" / name / "gates.json"
        if not g.exists():
            print(f"  {name}: not finished")
            continue
        d = json.loads(g.read_text())

        def ds(x):
            return f"{x['right']}/{x['n']} ({x['pct']}%, {x['range95'][0]} to {x['range95'][1]})"

        print(f"  {name}: step {d['step']}, dev all {d['R1_dev_sorted']} (bar 87.1), delta {ds(d['delta_sorted'])}, "
              f"safe {ds(d['safe_sorted'])}, shuffled all {d['R2_dev_shuffled']}")  # fmt: skip
        for ref in d.get("references", []):
            print(f"      before ({ref['adapter']}, same layout): dev all {ref['R1_dev_sorted']}, "
                  f"delta {ds(ref['delta_sorted'])}, safe {ds(ref['safe_sorted'])}")  # fmt: skip
    b, bw = night3_pick.brain()
    s, sw = night3_pick.shape()
    print(f"\nPicks of the night: delta brain {b} ({bw}); note shape ({s}) ({sw})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
