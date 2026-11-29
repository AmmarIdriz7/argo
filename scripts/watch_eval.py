"""Tests the checkpoints of one run of the watching night (docs/plans/night-28nov-watching.md, section 6). Run it
through the guard:

    .venv/bin/python scripts/guard.py --name watch-W-eval -- .venv/bin/python scripts/watch_eval.py --run W \
        --variant W --ckpts base,runs/watch-night/W/ckpt/step00050,runs/watch-night/W/ckpt/final \
        --sets test=runs/watch-night/cases/test.jsonl,heldout=runs/watch-night/cases/heldout.jsonl \
        --out runs/watch-night/W/eval

For every checkpoint and every set it reads, per case, P(yes): " yes" against " no" right after "Answer:". In the
variants with a reason it also reads the reason word: " distance", " age" and " closed" after "Answer: no,".
`--no-reason` skips that (run F). One progress line every 100 cases, one summary line per checkpoint and set.
Writes <out>/<checkpoint>/<set>.answers.jsonl and <set>.summary.json; a set that has its summary is skipped, so a
stopped night can go on. MlxRanker calls apply_limits() before the model loads; we call it here first as well.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from argo.config import REPO
from argo.eval import watch as W

MODEL = "mlx-community/Qwen2.5-3B-Instruct-4bit"
REASON_WORDS = tuple(f" {r}" for r in W.REASONS)


def progress(path: Path | None, line: str) -> None:
    stamp = time.strftime("%H:%M")
    print(f"{stamp} {line}", flush=True)
    if path:
        with Path(path).open("a") as f:
            f.write(f"- {stamp} {line}\n")


def f_k(ckpt: str) -> int:
    """Run F: the number of new Parana cases behind a checkpoint (.../F/k10/ckpt/final -> 10; run W's adapter: 0)."""
    for part in Path(ckpt).parts:
        if part.startswith("k") and part[1:].isdigit():
            return int(part[1:])
    return 0


def seen_of(ckpt: str, run: str) -> int | None:
    """How many training cases a checkpoint has seen: base 0, stepNNNNN N, final from train_done.json.
    Run F: the number of new Parana cases."""
    if run == "F":
        return f_k(ckpt)
    if ckpt == "base":
        return 0
    p = Path(ckpt)
    if p.name.startswith("step"):
        return int(p.name[4:])
    done = p.parent.parent / "train_done.json"
    return json.loads(done.read_text())["iters"] if done.exists() else None


def label_of(ckpt: str, run: str) -> str:
    if run == "F":
        return f"k{f_k(ckpt)}"
    if ckpt == "base":
        return "base"
    p = Path(ckpt)
    return p.name if p.parent.name == "ckpt" else f"{p.parent.name}-{p.name}"


def headline(s: dict) -> str:
    def pct(x):
        return "-" if x is None or x.get("share") is None else f"{100 * x['share']:.0f}% (n={x['n']})"

    parts = [f"balanced {100 * s['balanced']:.0f}%" if s.get("balanced") is not None else "balanced -"]
    parts += [f"{k} caught {pct(v)}" for k, v in s["caught"].items()]
    parts.append(f"hard yes refused {pct(s['hard_refused'].get('all'))}")
    if s.get("reason_right"):
        parts.append(f"reason right {pct(s['reason_right'])}")
    return ", ".join(parts)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--variant", default="W", choices=W.VARIANTS)
    ap.add_argument("--ckpts", required=True, help="comma separated: base, or adapter folders")
    ap.add_argument("--sets", required=True, help="name=path,name=path")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--no-reason", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="only the first n cases of each set (the speed check)")
    ap.add_argument("--every", type=int, default=100)
    ap.add_argument("--progress", type=Path, default=REPO / "runs" / "watch-night" / "PROGRESS.md")
    a = ap.parse_args(argv)

    from argo.models.mlx_safe import apply_limits

    apply_limits()
    from argo.fresh.questions import NO, YES, MlxScoreModel
    from argo.models.brain import free_model

    sets = {}
    for item in a.sets.split(","):
        name, _, path = item.partition("=")
        cases = W.read_cases(Path(path))
        sets[name] = cases[: a.limit] if a.limit else cases
    with_reason = a.variant != "yesno" and not a.no_reason
    timing = []
    for ckpt in [c.strip() for c in a.ckpts.split(",") if c.strip()]:
        label = label_of(ckpt, a.run)
        todo = {n: cs for n, cs in sets.items() if not (a.out / label / f"{n}.summary.json").exists()}
        if not todo:
            continue
        model = MlxScoreModel(MODEL, None if ckpt == "base" else ckpt)
        try:
            for name, cases in todo.items():
                rows, t0 = [], time.time()
                for i, c in enumerate(cases, 1):
                    prompt = W.render(c, a.variant)
                    p_yes = model.p_first(prompt, "", YES, NO)
                    # the reason word only counts for a "no" (summarize: reason right among the caught "no")
                    probs = model.p_words(prompt, NO + ",", REASON_WORDS) if with_reason and p_yes < 0.5 else None
                    reason = W.REASONS[max(range(len(probs)), key=probs.__getitem__)] if probs else None
                    rows.append({"case_id": c.case_id, "target": c.target, "hard": c.hard, "ship": c.ship,
                                 "p_yes": round(p_yes, 5), "reason": reason,
                                 "reason_probs": [round(x, 4) for x in probs] if probs else None})  # fmt: skip
                    if i % a.every == 0 and i < len(cases):
                        s = W.summarize(rows)
                        bal = f"{100 * s['balanced']:.0f}%" if s["balanced"] is not None else "-"
                        progress(a.progress, f"{a.run} {label} {name}: {i} of {len(cases)} cases, balanced so far {bal}")
                seconds = time.time() - t0
                timing.append(seconds / max(1, len(cases)))
                summary = W.summarize(rows) | {"run": a.run, "variant": a.variant, "checkpoint": label,
                                               "adapter": ckpt, "seen": seen_of(ckpt, a.run), "set": name,
                                               "seconds": round(seconds, 1), "finished": W.now()}  # fmt: skip
                d = a.out / label
                d.mkdir(parents=True, exist_ok=True)
                (d / f"{name}.answers.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
                (d / f"{name}.summary.json").write_text(json.dumps(summary, indent=1) + "\n")
                progress(a.progress, f"**{a.run} after {summary['seen']} cases, {name}:** {headline(summary)}")
        finally:
            model.close()
            del model
            free_model()
    if timing:
        (a.out / "speed.json").write_text(json.dumps({"sec_per_case": round(sum(timing) / len(timing), 4)}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
