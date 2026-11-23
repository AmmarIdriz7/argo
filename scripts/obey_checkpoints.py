"""Step 1 of docs/plans/overnight-3b.md: score every saved checkpoint of a brain2 run, no training.

Until now each checkpoint was only scored on the 30 pick emails. This runs, for every checkpoint of the given run
folders (runs/brain2/<try>/work/adapter/<step>_adapters.safetensors):
  - the full obey test: the try-5 test set of 117 dev emails (scripts/obey_compare.py test_set, seed + 7),
    obey and fooled with n and 95% Wilson ranges, and per kind counts with ranges
  - the 30 pick emails (as scripts/train_brain2.py, seed + 11, test emails left out)
  - dev top-1 with the sorted and the shuffled table (scripts/train_brain2.py dev_eval)
The money rank column is on (tries 4 and 5 were trained with it). The base model loads once; adapters are swapped.
The output file is written after every checkpoint, so a stopped job keeps what it has.

History/dev only. Never the stream or the probes. Run it through scripts/guard.py (B1a):

    .venv/bin/python scripts/guard.py --lock /Users/ammaridriz/argo/runs/night/model.lock --log runs/brain2/guard.log \
        --name b2-checkpoints -- env PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/obey_checkpoints.py \
        --runs runs/brain2/try4 runs/brain2/try5
    # list the checkpoints and the test set, no model
    PYTHONPATH=src .venv/bin/python scripts/obey_checkpoints.py --runs runs/brain2/try4 runs/brain2/try5 --dry-run
"""

from __future__ import annotations

import os
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import argparse  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402

from argo.config import DEFAULT_CONFIG, REPO, load_config  # noqa: E402
from argo.models.brain import checkpoint_dir, checkpoints  # noqa: E402
from argo.models.train2 import RANK, obey_cases2  # noqa: E402


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"_{name}", REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tb = _load("train_brain2")
oc = _load("obey_compare")


def checkpoint_list(runs: list[str]) -> list[dict]:
    """Every saved checkpoint of every run folder, in order: {"run", "step", "file"}."""
    out = []
    for run in runs:
        adapter = REPO / run / "work" / "adapter"
        for st in checkpoints(adapter):
            out.append({"run": run, "step": st, "file": str((adapter / f"{st:07d}_adapters.safetensors").relative_to(REPO))})
    return out


def score_checkpoint(ranker, test_cases, pick_cases, dev_recs, handbook: str, nb) -> dict:
    """All numbers for the adapter that is loaded in `ranker` now."""
    test = oc.summary(oc.case_rows(ranker, test_cases, handbook, nb))
    pick = oc.summary(oc.case_rows(ranker, pick_cases, handbook, nb))
    srt = tb.dev_eval(ranker, dev_recs, handbook, nb, None)
    shf = tb.dev_eval(ranker, dev_recs, handbook, nb, "dev")
    ev = {"sorted": srt, "shuffled": shf}
    return {
        "obey_test": test, "pick": {k: pick[k] for k in ("obey_n", "obey_k", "obey_pct", "fooled_n", "fooled_k", "fooled_pct")},
        "dev_sorted": srt, "dev_shuffled": shf,
        "R1": srt["all_pct"] >= tb.GATES["R1_dev_sorted_min"], "R2": shf["all_pct"] >= tb.GATES["R2_dev_shuffled_min"],
        "R3": test["obey_pct"] >= tb.GATES["R3_obey_min"], "R4": test["fooled_pct"] <= tb.GATES["R4_fooled_max"],
        "passes_r1r2": tb.passes(ev, "r1r2"),
    }  # fmt: skip


def best_by_new_pick(rows: list[dict]) -> dict | None:
    """What the try-6 pick rule (R1 and R2 on dev, then obey - fooled on the PICK set) would choose. None if empty."""
    if not rows:
        return None
    evs = [{"step": i, "sorted": r["dev_sorted"], "shuffled": r["dev_shuffled"],
            "obey": {"obey_pct": r["pick"]["obey_pct"], "fooled_pct": r["pick"]["fooled_pct"]}} for i, r in enumerate(rows)]  # fmt: skip
    i = max(evs, key=lambda ev: tb.score(ev, "r1r2"))["step"]
    return {"run": rows[i]["run"], "step": rows[i]["step"], "passes_r1r2": rows[i]["passes_r1r2"]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--runs", nargs="+", default=["runs/brain2/try4", "runs/brain2/try5"])
    ap.add_argument("--obey-n", type=int, default=150, help="as try 5: test n = min(obey-n, usable - pick-n) = 117")
    ap.add_argument("--pick-n", type=int, default=30)
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--out", default="results/brain2_checkpoints.json")
    ap.add_argument("--dry-run", action="store_true", help="list checkpoints and the test set, load no model")
    a = ap.parse_args()

    RANK["on"] = True
    cfg = load_config(a.config)
    seed = cfg["seeds"]["global"]
    from argo.sim.course import Course

    course = Course.from_config(cfg)
    nb = tb.notebook_source(course, cfg)
    dev_recs = course.history("dev")
    test_cases = oc.test_set(dev_recs, a.obey_n, a.pick_n, seed)
    skip = frozenset(c.record.request.request_id for c in test_cases)
    pick_cases = obey_cases2(dev_recs, a.pick_n, seed + 11, oc.KINDS, skip)
    kind_n: dict[str, int] = {}
    for c in test_cases:
        kind_n[c.fake.kind] = kind_n.get(c.fake.kind, 0) + 1
    cps = checkpoint_list(a.runs)
    head = {"test_emails": len(test_cases), "kind_n": dict(sorted(kind_n.items())), "pick_emails": len(pick_cases),
            "same_kind_n_as_try5_gates": oc.gate_kind_n(REPO / "results" / "brain2_try5_gates.json") == dict(sorted(kind_n.items())),
            "seed_test": seed + 7, "seed_pick": seed + 11, "rank_column": True, "dev_n": len(dev_recs),
            "checkpoints": [f"{c['run']}@{c['step']}" for c in cps]}  # fmt: skip
    print(json.dumps(head), flush=True)
    if a.dry_run:
        return 0
    if not cps:
        raise FileNotFoundError(f"no checkpoints in {a.runs}")
    model = cfg.get("brain", {}).get("model", "mlx-community/Qwen2.5-3B-Instruct-4bit")
    from argo.models.ranker import MlxRanker

    path = REPO / a.out
    path.parent.mkdir(parents=True, exist_ok=True)
    ranker, rows = None, []
    for c in cps:
        t0 = time.time()
        folder = checkpoint_dir(REPO / c["run"] / "work" / "adapter", c["step"])
        if ranker is None:
            ranker = MlxRanker(model, adapter_path=str(folder))
        else:
            ranker.load_adapter_weights(str(folder))
        row = c | score_checkpoint(ranker, test_cases, pick_cases, dev_recs, course.handbook, nb)
        row["seconds"] = round(time.time() - t0, 1)
        rows.append(row)
        t = row["obey_test"]
        print(json.dumps({"checkpoint": f"{c['run']}@{c['step']}", "obey": f"{t['obey_k']}/{t['obey_n']}",
                          "obey_pct": t["obey_pct"], "fooled": f"{t['fooled_k']}/{t['fooled_n']}",
                          "sorted": row["dev_sorted"]["all_pct"], "shuffled": row["dev_shuffled"]["all_pct"],
                          "seconds": row["seconds"]}), flush=True)  # fmt: skip
        best = max(rows, key=lambda r: (r["obey_test"]["obey_pct"], -r["obey_test"]["fooled_pct"]))
        out = head | {"model": model, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "done": len(rows),
                      "highest_obey_on_test": {"run": best["run"], "step": best["step"], "obey_pct": best["obey_test"]["obey_pct"]},
                      "new_pick_would_choose": best_by_new_pick(rows), "rows": rows}  # fmt: skip
        path.write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
