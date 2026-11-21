"""Train a brain adapter on history/train and pick the checkpoint on history/dev (docs/NIGHT_RUN.md B4.5, B4.6).

    # V2: plain prompts (no notebook)
    .venv/bin/python scripts/guard.py --name v2-train -- .venv/bin/python scripts/train_v2.py --kind plain --out runs/brain/v2
    # notebook adapter: notebook block in the prompts, optionally with made-up lines (B4.6)
    .venv/bin/python scripts/guard.py --name nb-train -- .venv/bin/python scripts/train_v2.py --kind notebook \
        --augment 300 --out runs/brain/notebook
    # only build the data and count tokens (no model, no guard needed)
    PYTHONPATH=src .venv/bin/python scripts/train_v2.py --kind notebook --dry-run

Steps: build examples (target = the operator's final choice), drop the ones longer than max-seq-length (counted),
train with scripts/mlx_lora.py as a child process (this process is already inside the guard), then load the model
once and score every saved checkpoint on history/dev, keep the best one in <out>/best and write <out>/summary.json.
Only history is used: train for training, dev for the choice (B1 rule 4).
"""

from __future__ import annotations

import os
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import argparse  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

from argo.config import DEFAULT_CONFIG, REPO, load_config  # noqa: E402
from argo.models.brain import LoraSettings, checkpoint_dir, checkpoints, copy_adapter, train_adapter  # noqa: E402
from argo.models.prompt import build_prompt  # noqa: E402
from argo.models.train import (  # noqa: E402
    FAKE_KINDS,
    NotebookAt,
    augmented_examples,
    drop_long,
    history_examples,
    obey_cases,
    obey_prompt,
    target_label,  # fmt: skip
)
from argo.sim.course import Course, ts  # noqa: E402

FAR = "2100-01-01T00:00:00Z"


def notebook_source(course: Course, cfg: dict) -> NotebookAt:
    far = ts(FAR)
    return NotebookAt(course.documents_at(far), course.news_at(far), course.handbook, limit=cfg.get("brain", {}).get("notebook_lines", 5))


def dev_eval(ranker, records, handbook: str, nb: NotebookAt | None) -> dict:
    """Top-1 on dev against the operator's final choice: non-automatic emails, and all emails (automatic = N)."""
    right = n = 0
    picks: dict[str, int] = {}
    for r in records:
        label = target_label(r.request, r.chosen)
        if r.request.automatic or label is None:
            continue
        prompt = build_prompt(r.request, handbook, nb.lines(r.request) if nb else ())
        top = ranker.rank(prompt)[0]
        picks[top] = picks.get(top, 0) + 1
        right += top == label
        n += 1
    auto = sum(1 for r in records if r.request.automatic)
    auto_right = sum(1 for r in records if r.request.automatic and r.chosen == "NO_SHIP")
    total = len(records)
    return {"n": n, "right": right, "pct": round(100 * right / max(n, 1), 1),
            "all_n": total, "all_pct": round(100 * (right + auto_right) / max(total, 1), 1),
            "automatic": auto, "picks": dict(sorted(picks.items()))}  # fmt: skip


def obey_eval(ranker, cases, handbook: str, nb: NotebookAt) -> dict:
    """Share of made-up notebook lines the model follows (B4.6), on dev emails kept apart from scripts/obey_test.py."""
    hits = sum(c.follows(ranker.rank(obey_prompt(c, handbook, nb.lines(c.record.request)))[0]) for c in cases)
    return {"obey_n": len(cases), "obey_pct": round(100 * hits / max(1, len(cases)), 1)}


def choose(evals: list[dict], slack: float = 2.0, obey_min: float = 80.0, gate: float = 5.0) -> dict:
    """Best dev top-1. Notebook adapters: the best dev top-1 among checkpoints that follow at least `obey_min` % of
    the made-up lines and lose at most `gate` points of dev top-1 (the G4 tolerance); if none does, the most obedient
    checkpoint within `slack` points of the best dev top-1. Ties: the earlier checkpoint."""
    if "obey_pct" not in evals[0]:
        return max(evals, key=lambda e: (e["pct"], -e["step"]))
    top = max(e["pct"] for e in evals)
    good = [e for e in evals if e["obey_pct"] >= obey_min and e["pct"] >= top - gate]
    if good:
        return max(good, key=lambda e: (e["pct"], e["obey_pct"], -e["step"]))
    near = [e for e in evals if e["pct"] >= top - slack]
    return max(near, key=lambda e: (e["obey_pct"], e["pct"], -e["step"]))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--kind", choices=["plain", "notebook"], default="plain")
    ap.add_argument("--out", default=None, help="output dir (default runs/brain/v2 or runs/brain/notebook)")
    ap.add_argument("--lr", type=float, default=None)
    ap.add_argument("--epochs", type=float, default=None)
    ap.add_argument("--save-every", type=int, default=None)
    ap.add_argument("--augment", type=int, default=0, help="made-up notebook line examples to add (B4.6)")
    ap.add_argument("--distractors", type=int, default=0,
                    help="made-up lines that do NOT touch the email, per kind of line that does (teaches relevance); "
                         "0 = one distractor kind among the five kinds")
    ap.add_argument("--obey-min", type=float, default=80.0, help="notebook adapters: prefer checkpoints that obey this much")
    ap.add_argument("--oversample", type=int, default=1,
                    help="repeat every example whose answer is not the first line (A) this many times")
    ap.add_argument("--resume", default=None, help="adapter dir to continue from")
    ap.add_argument("--eval-limit", type=int, default=0, help="score only the first N dev emails (0 = all)")
    ap.add_argument("--dry-run", action="store_true", help="build data and count tokens only")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    a = ap.parse_args()

    cfg = load_config(a.config)
    brain = cfg.get("brain", {})
    course = Course.from_config(cfg)
    handbook = course.handbook
    out = REPO / (a.out or f"runs/brain/{'v2' if a.kind == 'plain' else 'notebook'}")
    out.mkdir(parents=True, exist_ok=True)
    nb = notebook_source(course, cfg) if a.kind == "notebook" else None
    notebook_for = nb.lines if nb else None

    train_recs = course.history("train")
    dev_recs = course.history("dev")
    examples = history_examples(train_recs, handbook, notebook_for)
    if a.augment:
        changing = [k for k in FAKE_KINDS if k != "distractor"]
        harmless = ["distractor", "reopened"] * (a.distractors * len(changing) // 2) if a.distractors else ["distractor"]
        kinds = tuple(changing + harmless)
        examples += augmented_examples(train_recs, handbook, notebook_for, a.augment, seed=cfg["seeds"]["global"],
                                       exclude=brain.get("fake_exclude", []), kinds=kinds)  # fmt: skip

    from transformers import AutoTokenizer

    s = LoraSettings.from_config(brain)
    if a.lr is not None:
        s = LoraSettings(**(s.__dict__ | {"learning_rate": a.lr}))
    tok = AutoTokenizer.from_pretrained(s.model)
    kept, dropped, longest = drop_long(examples, tok, s.max_seq_length)
    stats = {"kind": a.kind, "examples": len(examples), "kept": len(kept), "dropped_for_length": dropped,
             "longest_tokens": longest, "augment": a.augment, "distractors": a.distractors,
             "oversample": a.oversample}  # fmt: skip
    if a.oversample > 1:
        kept = [ex for ex in kept for _ in range(1 if ex.label == "A" else a.oversample)]
        stats["after_oversample"] = len(kept)
    print(json.dumps(stats), flush=True)
    if a.dry_run:
        return 0

    import random

    random.Random(cfg["seeds"]["global"]).shuffle(kept)  # mlx-lm sorts by length, then shuffles batches
    epochs = a.epochs if a.epochs is not None else brain.get("epochs", 2)
    save_every = a.save_every or brain.get("save_every", 200)
    s = LoraSettings(**(s.__dict__ | {"save_every": save_every, "seed": cfg["seeds"]["global"] % 10000}))
    work = out / "work"
    if work.exists():
        shutil.rmtree(work)
    t0 = time.time()
    result = train_adapter(kept, work, s, epochs=epochs, resume_from=a.resume)
    train_minutes = round((time.time() - t0) / 60, 2)
    print(json.dumps({"trained": result, "minutes": train_minutes}), flush=True)

    # score checkpoints on dev, one model load
    adapter = Path(result["adapter"])
    steps = checkpoints(adapter)
    cands = [(st, checkpoint_dir(adapter, st)) for st in steps]
    if not steps or steps[-1] != result["iters"]:
        cands.append((result["iters"], adapter))
    from argo.models.ranker import MlxRanker

    ranker = MlxRanker(s.model, adapter_path=str(cands[0][1]))
    dev = dev_recs[: a.eval_limit] if a.eval_limit else dev_recs
    sel_cases = []
    if nb is not None:  # obey cases for the choice; the obey test's own 30 emails are left out
        exclude = brain.get("fake_exclude", [])
        test_ids = {c.record.request.request_id for c in obey_cases(dev_recs, 30, cfg["seeds"]["global"] + 7, exclude)}
        sel_cases = obey_cases(dev_recs, 30, cfg["seeds"]["global"] + 11, exclude, skip_ids=test_ids)
    evals = []
    for st, path in cands:
        ranker.load_adapter_weights(str(path))
        t1 = time.time()
        ev = dev_eval(ranker, dev, handbook, nb) | {"step": st, "adapter": str(path),
                                                    "seconds": round(time.time() - t1, 1)}  # fmt: skip
        if sel_cases:
            ev |= obey_eval(ranker, sel_cases, handbook, nb)
        evals.append(ev)
        print(json.dumps(ev), flush=True)
    best = choose(evals, obey_min=a.obey_min)
    best_dir = copy_adapter(Path(best["adapter"]), out / "best")
    summary = stats | {"settings": s.__dict__, "epochs": epochs, "iters": result["iters"],
                       "train_minutes": train_minutes, "evals": evals, "best_step": best["step"],
                       "best_dev": {k: best[k] for k in ("n", "right", "pct", "all_n", "all_pct", "picks", "obey_pct") if k in best},
                       "best_adapter": str(best_dir.relative_to(REPO))}  # fmt: skip
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps({"best_step": best["step"], "best_dev": summary["best_dev"], "adapter": summary["best_adapter"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
