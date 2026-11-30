"""Stream-watch: one run over the 8 test weeks (docs/plans/stream-watch.md). Run it through the guard:

    .venv/bin/python scripts/guard.py --name sw-A-replay --lock runs/stream-watch/model.lock -- \
        .venv/bin/python scripts/sw_train.py --run A-replay --pool runs/stream-watch/cases/pool.jsonl \
        --cap 100 --replay 1 --base runs/stream-watch/base/ckpt/final --out runs/stream-watch/A-replay

Week by week:
  1. the week's new cases are picked. Two ways (--protocol):
     all          from all decisions of that week (argo.eval.streamwatch.weekly_new);
     corrections  last week's adapter first answers every email of the week at the training desks (--mails). The
                  emails it got wrong come first, the rest fills up to half yes and half no
                  (argo.eval.streamwatch.corrections_new). A week without a mistake trains nothing;
  2. with --replay R above 0, R old cases per new case are mixed in (the old emails' training cases and the new
     cases of earlier weeks);
  3. one pass of LoRA training from last week's adapter (argo.models.brain.train_adapter, so scripts/mlx_lora.py:
     batch 1, at most 1,024 tokens, 8 layers, only the answer is trained);
  4. the adapter is kept as <out>/weekNN/adapter, with week.json (what it trained on) next to it.

<out>/week00/adapter is the base adapter. A week that is done is skipped at a new start. The training itself runs
in the child mlx_lora.py. With --protocol corrections this process also loads the model to answer the week's
emails, and drops it again before the training child starts (never both at once).
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from argo.config import REPO
from argo.eval import streamwatch as S
from argo.eval import watch as W
from argo.models.brain import LoraSettings, copy_adapter, has_adapter, train_adapter
from argo.models.train import Example

MODEL = "mlx-community/Qwen2.5-3B-Instruct-4bit"
VARIANT = "W"


def progress(path: Path | None, line: str) -> None:
    stamp = time.strftime("%H:%M")
    print(f"{stamp} {line}", flush=True)
    if path:
        with Path(path).open("a") as f:
            f.write(f"- {stamp} {line}\n")


def examples(cases: list[W.Case], variant: str = VARIANT) -> list[Example]:
    return [Example(c.case_id, W.target_text(c, variant), W.render(c, variant), variant) for c in cases]


def with_replay(new: list[W.Case], old: list[W.Case], replay: float, seed: int, wk: int):
    """(the replay cases, the training list in a fixed shuffled order) for one week's new cases."""
    rep = S.replay_sample(old, round(replay * len(new)), seed=seed * 1000 + 500 + wk) if replay > 0 else []
    both = new + rep
    random.Random(seed * 1000 + 900 + wk).shuffle(both)
    return rep, both


def week_sets(pool: list[W.Case], history: list[W.Case], weeks: int, cap: int, replay: float, seed: int):
    """Protocol "all", for every week: (the new cases, the replay cases, the training list). Seeded, and each
    week depends only on the weeks before it. `main` builds the same lists week by week."""
    old = list(history)
    out = []
    for wk in range(1, weeks + 1):
        new = S.weekly_new([c for c in pool if S.week_of(c.received) == wk], cap, seed=seed * 1000 + wk)
        rep, both = with_replay(new, old, replay, seed, wk)
        out.append((new, rep, both))
        old += new
    return out


def recipe_runner(bias_correction: bool, warmup: int, lr: float):
    """A runner for argo.models.brain.train_adapter that changes two optimizer settings. mlx_lm reads both only
    from its config file, so they are added to the file train_adapter wrote, just before the trainer starts.

    Why: every weekly training starts a new Adam optimizer, and MLX's Adam has no bias correction by default. Its
    first steps are then several times larger than the learning rate says (about 6 times at step 10, 3 times at
    step 100, 1.6 times at step 500). A short weekly training is made of such steps only.
      bias_correction  Adam with bias correction: the first steps have the size the learning rate says;
      warmup           the learning rate rises from 0 to its value over this many steps."""

    def run(cmd, cwd=None, env=None, stdout=None, stderr=None):
        cfg = Path(cmd[cmd.index("-c") + 1])
        conf = json.loads(cfg.read_text())
        if bias_correction:
            conf["optimizer_config"] = {"adam": {"bias_correction": True}}
        if warmup:
            conf["lr_schedule"] = {"name": "linear_schedule", "arguments": [lr, lr, 1], "warmup": warmup,
                                   "warmup_init": 0.0}  # fmt: skip
        cfg.write_text(json.dumps(conf))
        return subprocess.run(cmd, cwd=cwd, env=env, stdout=stdout, stderr=stderr)

    return run


def answer_week(adapter: Path, mails: list[dict], variant: str = VARIANT) -> list[dict]:
    """Protocol "corrections": the adapter answers every email (argo.eval.streamwatch.answer_mail, the same way
    as in the tests). The model is loaded here and dropped again before this function returns."""
    from argo.models.mlx_safe import apply_limits

    apply_limits()
    from argo.fresh.questions import MlxScoreModel
    from argo.models.brain import free_model

    model = MlxScoreModel(MODEL, str(adapter), reuse_prefix=True)
    try:
        return [S.answer_mail(model, m, variant) for m in mails]
    finally:
        model.close()
        del model
        free_model()


def cases_in(mails: list[dict]) -> list[W.Case]:
    return W.without_held_out(W.Case.from_dict(c) for m in mails for c in m["cases"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--protocol", choices=["all", "corrections"], default="all")
    ap.add_argument("--pool", type=Path, default=None, help="protocol all: the cases of the test weeks to train on")
    ap.add_argument("--mails", type=Path, default=None, help="protocol corrections: the training desks' emails")
    ap.add_argument("--worlds", type=int, default=0, help="use only the first n worlds (0: all)")
    ap.add_argument("--history", type=Path, default=REPO / "runs" / "watch-night" / "cases" / "train_seq.jsonl",
                    help="the old emails' training cases (the replay pool starts with them)")  # fmt: skip
    ap.add_argument("--cap", type=int, default=100, help="at most this many refused cases per reason and week")
    ap.add_argument("--replay", type=float, default=0.0, help="old cases per new case (0: no replay)")
    ap.add_argument("--base", type=Path, required=True, help="the adapter folder to start from")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--weeks", type=int, default=S.WEEKS)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--variant", default=VARIANT, choices=["W", "yesno"], help="yesno: the answer is only yes or no, no reason word")
    ap.add_argument("--bias-correction", action="store_true", help="Adam with bias correction (see recipe_runner)")
    ap.add_argument("--warmup", type=int, default=0, help="learning-rate warm-up steps of every weekly training")
    ap.add_argument("--progress", type=Path, default=REPO / "runs" / "stream-watch" / "PROGRESS.md")
    a = ap.parse_args(argv)

    if not has_adapter(a.base):
        print(f"sw_train: no adapter in {a.base}", file=sys.stderr)
        return 1
    source = a.pool if a.protocol == "all" else a.mails
    if source is None:
        print("sw_train: protocol all needs --pool, protocol corrections needs --mails", file=sys.stderr)
        return 2
    pool: list[W.Case] = []
    mails: list[dict] = []
    if a.protocol == "all":
        pool = W.read_cases(a.pool)
        worlds = sorted({c.world for c in pool})[: a.worlds or None]
        pool = [c for c in pool if c.world in set(worlds)]
    else:
        mails = S.read_rows(a.mails)
        worlds = sorted({m["world"] for m in mails})[: a.worlds or None]
        mails = [m for m in mails if m["world"] in set(worlds)]
    history = W.read_cases(a.history)
    held = [c for c in pool + history if c.ship in W.HELD_OUT_SHIPS]
    if held:
        print(f"sw_train: {len(held)} cases of a held-out ship in the training data. Stopped.", file=sys.stderr)
        return 2
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    progress(a.progress, f"{a.run}: starts. Protocol {a.protocol}, {len(worlds)} desk(s), cap {a.cap} per reason and "
                         f"week, replay {a.replay:g} per new case, seed {a.seed}"
                         f"{', Adam with bias correction' if a.bias_correction else ''}{f', warm-up {a.warmup} steps' if a.warmup else ''}.")  # fmt: skip

    if not has_adapter(a.out / "week00" / "adapter"):
        copy_adapter(a.base, a.out / "week00" / "adapter")
    prev = a.out / "week00" / "adapter"
    old = list(history)
    seen: Counter = Counter()
    weeks_done = []
    for wk in range(1, a.weeks + 1):
        d = a.out / f"week{wk:02d}"
        info_file = d / "week.json"
        if has_adapter(d / "adapter") and info_file.exists() and (d / "new_cases.jsonl").exists():
            new = W.read_cases(d / "new_cases.jsonl")  # a week that is done: only its new cases are needed again
            old += new
            seen.update(c.target for c in new)
            weeks_done.append(json.loads(info_file.read_text()))
            prev = d / "adapter"
            continue
        d.mkdir(parents=True, exist_ok=True)
        info = {"run": a.run, "week": wk, "protocol": a.protocol, "from": str(prev)}
        if a.protocol == "all":
            new = S.weekly_new([c for c in pool if S.week_of(c.received) == wk], a.cap, seed=a.seed * 1000 + wk)
        else:
            mine = [m for m in mails if m["week"] == wk]
            t1 = time.time()
            answers = answer_week(prev, mine, a.variant)
            misses = [S.miss_kind(m, r["choice"]) for m, r in zip(mine, answers, strict=True)]
            S.write_rows(d / "answers.jsonl", (
                {"world": m["world"], "request_id": m["request_id"], "automatic": m["automatic"], "correct": m["correct"],
                 "choice": r["choice"], "miss": miss, "p_yes": r["p_yes"]}
                for m, r, miss in zip(mine, answers, misses, strict=True)))  # fmt: skip
            wrong = [m for m, miss in zip(mine, misses, strict=True) if miss != "right"]
            right = [m for m, miss in zip(mine, misses, strict=True) if miss == "right"]
            new = S.corrections_new(cases_in(wrong), cases_in(right), a.cap, seed=a.seed * 1000 + wk)
            asked = sum(1 for m in mine if not m["automatic"])
            info["answered"] = {"emails": len(mine), "asked": asked, "corrections": len(wrong),
                                "by_miss": dict(sorted(Counter(x for x in misses if x != "right").items())),
                                "seconds": round(time.time() - t1, 1)}  # fmt: skip
            progress(a.progress, f"{a.run}: week {wk} answered by the adapter after week {wk - 1}: {len(wrong)} "
                                 f"corrections in {asked} asked emails. {info['answered']['by_miss']}")  # fmt: skip
        rep, both = with_replay(new, old, a.replay, a.seed, wk)
        seen.update(c.target for c in new)
        W.write_cases(d / "new_cases.jsonl", new)
        S.write_rows(d / "train_cases.jsonl", (
            {"case_id": c.case_id, "role": "new" if i < len(new) else "replay", "target": c.target,
             "group": S.group_of(c), "received": c.received}
            for i, c in enumerate(new + rep)))  # fmt: skip
        info |= {"new": S.mix_counts(new), "replay": S.mix_counts(rep), "cases": len(both),
                 "seen_new_by_target": dict(sorted(seen.items()))}  # fmt: skip
        if both:
            settings = LoraSettings(model=MODEL, learning_rate=a.lr, save_every=0, steps_per_report=50,
                                    seed=a.seed * 1000 + wk)  # fmt: skip
            try:
                extra = {"runner": recipe_runner(a.bias_correction, a.warmup, a.lr)} if a.bias_correction or a.warmup else {}
                out = train_adapter(examples(both, a.variant), d / "work", settings, epochs=1.0, resume_from=prev, **extra)
            except Exception as err:  # noqa: BLE001 - reported in the progress file and by the exit code
                progress(a.progress, f"{a.run}: week {wk} training FAILED: {err}")
                return 1
            copy_adapter(Path(out["adapter"]), d / "adapter")
            shutil.rmtree(d / "work" / "adapter", ignore_errors=True)
            shutil.rmtree(d / "work" / "data", ignore_errors=True)
            info |= {"iters": out["iters"], "seconds": out["seconds"]}
        else:  # nothing to train on this week: the adapter stays as it is
            copy_adapter(prev, d / "adapter")
            info |= {"iters": 0, "seconds": 0.0}
        info["finished"] = W.now()
        info_file.write_text(json.dumps(info, indent=1) + "\n")
        weeks_done.append(info)
        old += new
        prev = d / "adapter"
        progress(a.progress, f"{a.run}: week {wk} trained, {len(new)} new + {len(rep)} replay cases in "
                             f"{info['seconds'] / 60:.1f} min. New so far per answer: {info['seen_new_by_target']}")  # fmt: skip

    done = {"run": a.run, "protocol": a.protocol, "source": str(source), "desks": len(worlds), "cap": a.cap,
            "replay": a.replay, "seed": a.seed, "lr": a.lr, "weeks": a.weeks, "base": str(a.base),
            "bias_correction": a.bias_correction, "warmup": a.warmup, "variant": a.variant,
            "iters": sum(w["iters"] for w in weeks_done), "train_seconds": round(sum(w["seconds"] for w in weeks_done), 1),
            "total_seconds": round(time.time() - t0, 1), "finished": W.now()}  # fmt: skip
    (a.out / "train_done.json").write_text(json.dumps(done, indent=1) + "\n")
    progress(a.progress, f"{a.run}: all {a.weeks} weeks trained, {done['iters']:,} steps in "
                         f"{done['train_seconds'] / 60:.0f} min")  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
