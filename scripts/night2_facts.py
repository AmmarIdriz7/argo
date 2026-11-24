"""Every number of the night of 23 to 24 Nov in one file, with its source (docs/plans/night-23nov.md).
No model. Reads runs/<id>/scores.json and log.jsonl and results/night2_gates_*.json; writes results/night2_facts.json.

    PYTHONPATH=src .venv/bin/python scripts/night2_facts.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from argo.eval import metrics  # noqa: E402

RUNS = {
    "ext-1": {"calc": "ext1-b3-full", "untrained": "ext1-v1-full", "limit": "ext1-b4-full", "trained": "ext1-v2r-full",
              "notebook_before": "ext1-v4a-r-full", "notebook_n6b": "ext1-v4a-n6b-full", "notebook_t8_extra": "ext1-v4a-t8-full",
              "weekly_before": "ext1-v4b-replay-r-full", "weekly_s10": "ext1-v4b-replay-s10-full",
              "both_before": "ext1-v4c-r-full", "both_n6b_s10": "ext1-v4c-n-s10-full"},
    "ext-seed2": {"calc": "seed2-b3-full", "limit": "seed2-b4-full", "trained": "seed2-v2r-full",
                  "notebook_before": "seed2-v4a-r-full", "notebook_n6b": "seed2-v4a-n6b-full",
                  "weekly_before": "seed2-v4b-replay-r-full", "weekly_s10": "seed2-v4b-replay-s10-full"},
}  # fmt: skip
PAIRS = [("notebook_n6b", "calc"), ("notebook_n6b", "notebook_before"), ("notebook_t8_extra", "calc"),
         ("notebook_t8_extra", "notebook_before"), ("weekly_s10", "calc"), ("weekly_s10", "weekly_before"),
         ("both_n6b_s10", "calc"), ("both_n6b_s10", "both_before"), ("both_n6b_s10", "weekly_s10")]  # fmt: skip
SPLITS = ("stream", "change@own")


def run_facts(run_id: str) -> dict | None:
    d = REPO / "runs" / run_id
    if not (d / "scores.json").exists():
        return None
    s = json.loads((d / "scores.json").read_text())["splits"]
    out = {"run": run_id}
    for sp in SPLITS + ("weekly",):
        if sp in s:
            a = s[sp]["all"]
            out[sp] = {"right": a["right"], "n": a["n"], "top1": a["top1"], "range": a["range"]}
    if "retention" in s:
        out["old_skills"] = {w: {"right": v["right"], "n": v["n"]} for w, v in s["retention"].get("by_week", {}).items()}
    if "stream" in s:
        out["stream_by_week"] = {w: v["top1"] for w, v in s["stream"]["by_week"].items()}
    rows = [json.loads(x) for x in (d / "log.jsonl").read_text().splitlines() if x.strip()]
    dec = [r for r in rows if r["kind"] == "decision" and r.get("split") == "stream" and not r.get("automatic")]
    out["stream_no_ship_answers"] = sum(1 for r in dec if r["ranking"] and r["ranking"][0] == "NO_SHIP")
    out["stream_decisions_by_model"] = len(dec)
    trains = [r for r in rows if r["kind"] == "train"]
    if trains:
        out["train_weeks"] = len(trains)
        out["train_errors"] = sum(1 for t in trains if t.get("error"))
        out["train_examples"] = sum(t["examples"] for t in trains)
        out["surprise_copies"] = sum(t.get("surprise_copies", 0) for t in trains)
    return out


def main() -> None:
    facts = {"written_by": "scripts/night2_facts.py", "worlds": {}, "paired": {}, "checks": {}}
    for world, runs in RUNS.items():
        facts["worlds"][world] = {k: run_facts(v) for k, v in runs.items()}
        facts["paired"][world] = {}
        for a, b in PAIRS:
            if a in runs and b in runs and facts["worlds"][world][a] and facts["worlds"][world][b]:
                for sp in SPLITS:
                    r = metrics.compare_runs(REPO / "runs" / runs[a], REPO / "runs" / runs[b], split=sp)
                    lo, hi = r["range"]
                    facts["paired"][world][f"{a} - {b} @ {sp}"] = {"n": r["n"], "diff": r["diff"], "lo": lo, "hi": hi,
                                                                     "clear": lo > 0 or hi < 0}  # fmt: skip
    for name in ("try6b", "try8"):
        p = REPO / "results" / f"night2_gates_{name}.json"
        if p.exists():
            g = json.loads(p.read_text())
            facts["checks"][name] = {k: g[k] for k in ("R1_dev_sorted", "R2_dev_shuffled", "obey", "fooled_old", "fooled_paired",
                                                         "near_fooled_paired", "obey_by_kind", "pass")}  # fmt: skip
    out = REPO / "results" / "night2_facts.json"
    out.write_text(json.dumps(facts, indent=1))
    print("wrote", out)


if __name__ == "__main__":
    main()
