"""Obey test of several brain2 adapters on the SAME dev emails (critique item 5b, docs/writeup/INSTRUCTOR_CRITIQUE.md).

Today try 4 has an obey n of 42 and try 5 an n of 78, on different emails (results/brain2_try4_gates.json,
results/brain2_try5_gates.json). This script builds the try-5 test set once, exactly as scripts/train_brain2.py
does (same config, same seed + 7, same kinds, test n = min(--obey-n, usable - --pick-n) = 117 emails), with the money
rank column on (both adapters were trained with it), and asks every adapter in turn in ONE process: the base model
loads once and the adapters are swapped (MlxRanker.load_adapter_weights; try 4 and try 5 have the same LoRA shape).

Writes results/brain2_obey_compare.json: per adapter the obey and fooled counts with 95% Wilson ranges, per kind
counts with Wilson ranges, and a paired table on the changing cases (both follow / only one / neither).
History/dev only. Never the stream or the probes. Run it through scripts/guard.py (B1a):

    .venv/bin/python scripts/guard.py --lock /Users/ammaridriz/argo/runs/night/model.lock --log runs/ext-guard.log \
        --name brain2-obey-compare -- env PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/obey_compare.py
    # test set only, no model
    PYTHONPATH=src .venv/bin/python scripts/obey_compare.py --dry-run
"""

from __future__ import annotations

import os
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import argparse  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402
from collections.abc import Callable, Sequence  # noqa: E402
from pathlib import Path  # noqa: E402

from argo.config import DEFAULT_CONFIG, REPO, load_config  # noqa: E402
from argo.models.train2 import CHANGING, RANK, label_of, obey_cases2, prompt_for, usable_obey, wilson  # noqa: E402

ADAPTERS = ("runs/brain2/try4/best", "runs/brain2/try5/best")
KINDS = CHANGING + ("distractor",) * 3  # as scripts/train_brain2.py


def test_set(dev_recs, obey_n: int, pick_n: int, seed: int):
    """The try-5 obey test cases: same call and arguments as scripts/train_brain2.py."""
    n = min(obey_n, usable_obey(dev_recs) - pick_n)
    return obey_cases2(dev_recs, n, seed + 7, KINDS)


def case_rows(ranker, cases, handbook: str, nb) -> list[dict]:
    """One row per case. Prompt exactly as scripts/train_brain2.py obey_eval: sorted table, the made-up line first,
    then at most 4 real notebook lines. `ok` = followed (changing) or not fooled (distractor)."""
    rows = []
    for c in cases:
        lines = [c.fake.line, *(nb.lines(c.record.request) if nb else [])[:4]]
        prompt, shown = prompt_for(c.record.request, handbook, lines, None)
        top = ranker.rank(prompt)[0]
        rows.append({"request_id": c.record.request.request_id, "kind": c.fake.kind, "top": top,
                     "want": label_of(shown, c.fake.choice), "ok": int(top == label_of(shown, c.fake.choice))})  # fmt: skip
    return rows


def summary(rows: Sequence[dict]) -> dict:
    """Same numbers as scripts/train_brain2.py obey_eval, plus Wilson ranges for the totals and every kind."""
    by: dict[str, list[int]] = {}
    for r in rows:
        by.setdefault(r["kind"], []).append(r["ok"])
    changing = [x for k, v in by.items() if k != "distractor" for x in v]
    distract = by.get("distractor", [])
    ok, fooled = sum(changing), len(distract) - sum(distract)
    return {
        "obey_n": len(changing), "obey_k": ok, "obey_pct": round(100 * ok / max(1, len(changing)), 1),
        "obey_range95": list(wilson(ok, len(changing))),
        "fooled_n": len(distract), "fooled_k": fooled, "fooled_pct": round(100 * fooled / max(1, len(distract)), 1),
        "fooled_range95": list(wilson(fooled, len(distract))),
        "obey_by_kind": {k: f"{sum(v)}/{len(v)}" for k, v in sorted(by.items())},
        "obey_by_kind_range95": {k: list(wilson(sum(v), len(v))) for k, v in sorted(by.items())},
    }  # fmt: skip


def paired(a: Sequence[dict], b: Sequence[dict]) -> dict:
    """Changing cases only, same emails in the same order: both follow, only a, only b, neither."""
    pairs = [(x["ok"], y["ok"]) for x, y in zip(a, b, strict=True) if x["kind"] != "distractor"]
    assert all(x["request_id"] == y["request_id"] for x, y in zip(a, b, strict=True))
    return {"n": len(pairs), "both": sum(1 for p in pairs if p == (1, 1)), "only_first": sum(1 for p in pairs if p == (1, 0)),
            "only_second": sum(1 for p in pairs if p == (0, 1)), "neither": sum(1 for p in pairs if p == (0, 0))}  # fmt: skip


def compare(make_ranker: Callable[[str], object], adapters: Sequence[str], cases, handbook: str, nb,
            path_of: Callable[[str], str] = str) -> dict:  # fmt: skip
    """Build the ranker once with the first adapter, then swap in the others (path_of: adapter name -> folder).
    Results are keyed by the adapter names as given."""
    ranker = None
    out: dict[str, dict] = {}
    rows: dict[str, list[dict]] = {}
    for ad in adapters:
        t0 = time.time()
        if ranker is None:
            ranker = make_ranker(path_of(ad))
        else:
            ranker.load_adapter_weights(path_of(ad))
        rows[ad] = case_rows(ranker, cases, handbook, nb)
        out[ad] = summary(rows[ad]) | {"seconds": round(time.time() - t0, 1)}
    pairs = {f"{a} vs {b}": paired(rows[a], rows[b]) for i, a in enumerate(adapters) for b in adapters[i + 1 :]}
    return {"adapters": out, "paired_changing": pairs, "cases": {ad: rows[ad] for ad in adapters}}


def gate_kind_n(path: Path) -> dict[str, int] | None:
    """Per kind n of a gates.json obey test (to check that the test set is the try-5 one)."""
    if not path.exists():
        return None
    g = json.loads(path.read_text())
    return {k: int(v.split("/")[1]) for k, v in g.get("obey_by_kind", {}).items()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--adapters", nargs="+", default=list(ADAPTERS), help="adapter folders, relative to the repo")
    ap.add_argument("--obey-n", type=int, default=150, help="as try 5 (scripts/train_brain2.py --obey-n 150)")
    ap.add_argument("--pick-n", type=int, default=30, help="as try 5 (default of scripts/train_brain2.py)")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG), help="as try 5: configs/night.yaml (Paul's v1 history)")
    ap.add_argument("--out", default="results/brain2_obey_compare.json")
    ap.add_argument("--dry-run", action="store_true", help="build and print the test set, load no model")
    a = ap.parse_args()

    RANK["on"] = True  # prompt_rank on: both adapters were trained with the money rank column
    cfg = load_config(a.config)
    seed = cfg["seeds"]["global"]
    from argo.models.train import NotebookAt
    from argo.sim.course import Course, ts

    course = Course.from_config(cfg)
    far = ts("2100-01-01T00:00:00Z")  # as scripts/train_brain2.py notebook_source
    nb = NotebookAt(course.documents_at(far), course.news_at(far), course.handbook,
                    limit=cfg.get("brain", {}).get("notebook_lines", 5))  # fmt: skip
    cases = test_set(course.history("dev"), a.obey_n, a.pick_n, seed)
    kind_n: dict[str, int] = {}
    for c in cases:
        kind_n[c.fake.kind] = kind_n.get(c.fake.kind, 0) + 1
    try5 = gate_kind_n(REPO / "results" / "brain2_try5_gates.json")
    head = {"test_emails": len(cases), "kind_n": dict(sorted(kind_n.items())), "same_kind_n_as_try5_gates": try5 == dict(sorted(kind_n.items())),
            "config": str(Path(a.config).resolve().relative_to(REPO)) if Path(a.config).resolve().is_relative_to(REPO) else a.config,
            "seed": seed + 7, "obey_n_asked": a.obey_n, "pick_n": a.pick_n, "rank_column": True}  # fmt: skip
    print(json.dumps(head), flush=True)
    if a.dry_run:
        return 0
    for ad in a.adapters:
        if not (REPO / ad / "adapters.safetensors").exists():
            raise FileNotFoundError(f"no adapter at {REPO / ad}")
    model = cfg.get("brain", {}).get("model", "mlx-community/Qwen2.5-3B-Instruct-4bit")

    def make_ranker(path: str):
        from argo.models.ranker import MlxRanker

        return MlxRanker(model, adapter_path=path)

    res = compare(make_ranker, list(a.adapters), cases, course.handbook, nb, path_of=lambda ad: str(REPO / ad))
    out = head | {"model": model, "written": time.strftime("%Y-%m-%dT%H:%M:%S")} | res
    path = REPO / a.out
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: {x: v[x] for x in ("obey_pct", "obey_range95", "fooled_pct", "fooled_range95")}
                      for k, v in out["adapters"].items()}), flush=True)  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
