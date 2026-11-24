"""The table after the night of 23 to 24 Nov (docs/plans/night-23nov.md): old and new runs side by side, and which
number goes on slide 3. No model. Reads runs/<id>/scores.json and log.jsonl; writes results/night2_summary.json.

    PYTHONPATH=src .venv/bin/python scripts/night2_report.py

Slide rule (written before the night): the "+ notebook" bar is the run of the better notebook model (chosen on old
emails, scripts/night2_pick.py), the "+ weekly retraining" bar is the run with every surprise 10 times. If a new
run is worse than today's bar on the slide's measure (change exams, round own), the bar stays.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from argo.eval import metrics  # noqa: E402

spec = importlib.util.spec_from_file_location("_night2_pick", REPO / "scripts" / "night2_pick.py")
pk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pk)

ROWS = {  # world -> rows of the table: (label, run id, old or new)
    "ext-1": [("Untrained model", "ext1-v1-full", "old"), ("Calculator", "ext1-b3-full", "old"),
              ("Limit: every written rule known", "ext1-b4-full", "old"), ("Trained model", "ext1-v2r-full", "old"),
              ("+ notebook, before (try 4)", "ext1-v4a-r-full", "old"),
              ("+ notebook, try 6b + note rule", "ext1-v4a-n6b-full", "new"),
              ("+ notebook, try 8 + note rule", "ext1-v4a-t8-full", "new"),
              ("+ weekly retraining, before", "ext1-v4b-replay-r-full", "old"),
              ("+ weekly retraining, surprises x 10", "ext1-v4b-replay-s10-full", "new"),
              ("both, before", "ext1-v4c-r-full", "old"), ("both, new", "ext1-v4c-n-s10-full", "new")],
    "ext-seed2": [("Calculator", "seed2-b3-full", "old"), ("Limit: every written rule known", "seed2-b4-full", "old"),
                  ("Trained model", "seed2-v2r-full", "old"), ("+ notebook, before (try 4)", "seed2-v4a-r-full", "old"),
                  ("+ notebook, try 6b + note rule", "seed2-v4a-n6b-full", "new"),
                  ("+ notebook, try 8 + note rule", "seed2-v4a-t8-full", "new"),
                  ("+ weekly retraining, before", "seed2-v4b-replay-r-full", "old"),
                  ("+ weekly retraining, surprises x 10", "seed2-v4b-replay-s10-full", "new")],
}  # fmt: skip
CALC = {"ext-1": "ext1-b3-full", "ext-seed2": "seed2-b3-full"}
SPLITS = ("stream", "change@own")


def scores(run_id: str) -> dict | None:
    p = REPO / "runs" / run_id / "scores.json"
    if not p.exists():
        return None
    s = json.loads(p.read_text())["splits"]
    return {k: s[k]["all"] for k in SPLITS if k in s}


def train_errors(run_id: str) -> int:
    """Weeks whose training failed (the run then went on with the old adapter; argo.models.system_v4b end_week)."""
    p = REPO / "runs" / run_id / "log.jsonl"
    return sum(1 for line in p.open() if '"kind": "train"' in line and '"error"' in line) if p.exists() else 0


def against(run_id: str, base: str, split: str) -> dict | None:
    try:
        r = metrics.compare_runs(REPO / "runs" / run_id, REPO / "runs" / base, split=split)
    except Exception as e:  # noqa: BLE001 - a missing run is not an error of the report
        return {"error": repr(e)[:80]}
    lo, hi = r["range"]
    return {"n": r["n"], "diff": r["diff"], "lo": lo, "hi": hi}


def table(world: str) -> list[dict]:
    out = []
    for label, run_id, age in ROWS[world]:
        sc = scores(run_id)
        row = {"label": label, "run": run_id, "kind": age, "done": sc is not None}
        if sc:
            row["scores"] = sc
            row["train_errors"] = train_errors(run_id)
            if run_id != CALC[world]:
                row["vs_calculator"] = {sp: against(run_id, CALC[world], sp) for sp in SPLITS if sp in sc}
        out.append(row)
    return out


def slide(rows: list[dict], better: str) -> dict:
    """The two bars that may change, by the slide rule."""
    by = {r["run"]: r for r in rows if r["done"]}

    def top(run):
        return by[run]["scores"]["change@own"]["top1"] if run in by and "change@own" in by[run]["scores"] else None

    def bar(old_run, new_run):
        old, new = top(old_run), top(new_run)
        if new is None:
            return {"value": old, "run": old_run, "note": f"{new_run} has not run: the bar stays"}
        if old is not None and new < old:
            return {"value": old, "run": old_run, "note": f"{new_run} got {new}, below today's {old}: the bar stays, the fix did not help"}
        return {"value": new, "run": new_run, "note": f"new ({old} before)"}

    nb_run = "ext1-v4a-t8-full" if better == "try8" else "ext1-v4a-n6b-full"
    return {"+ notebook": bar("ext1-v4a-r-full", nb_run),
            "+ weekly retraining": bar("ext1-v4b-replay-r-full", "ext1-v4b-replay-s10-full")}  # fmt: skip


def fmt(row: dict) -> str:
    if not row["done"]:
        return f"{row['label']:<38} {row['run']:<28} not run"
    parts = []
    for sp in SPLITS:
        a = row["scores"].get(sp)
        if not a:
            parts.append(" " * 34)
            continue
        vs = (row.get("vs_calculator") or {}).get(sp) or {}
        d = f" ({vs['diff']:+.1f}, {vs['lo']:.1f} to {vs['hi']:.1f})" if "diff" in vs else ""
        parts.append(f"{a['top1']:5.1f} n={a['n']}{d:<22}")
    bad = f"  TRAINING FAILED IN {row['train_errors']} WEEKS" if row.get("train_errors") else ""
    return f"{row['label']:<38} {row['run']:<28} " + " | ".join(parts) + bad


def main() -> None:
    choice = pk.pick(pk.read("try6b"), pk.read("try8"))
    out = {"pick": choice, "worlds": {w: table(w) for w in ROWS}}
    out["slide"] = slide(out["worlds"]["ext-1"], choice["better"])
    (REPO / "results" / "night2_summary.json").write_text(json.dumps(out, indent=1))
    for w in ROWS:
        print(f"\n{w}: right answers per 100. Columns: all test emails | just after a change. In brackets: points against the calculator, with range.")
        for row in out["worlds"][w]:
            print(("* " if row["kind"] == "new" else "  ") + fmt(row))
    print("\nBetter notebook model, chosen on old emails:", choice["better"], "-", choice["why"])
    for name, b in out["slide"].items():
        print(f"Slide bar '{name}': {b['value']} ({b['run']}; {b['note']})")


if __name__ == "__main__":
    main()
