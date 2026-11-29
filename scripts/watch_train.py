"""One training run of the watching night (docs/plans/night-28nov-watching.md, section 5). Run it through the guard:

    .venv/bin/python scripts/guard.py --name watch-W-train -- .venv/bin/python scripts/watch_train.py \
        --run W --variant W --cases runs/watch-night/cases/train_seq.jsonl --n 9000 \
        --dev runs/watch-night/cases/dev.jsonl --out runs/watch-night/W --keep 50,100,200,400,800,1600,3200,6400

Run F: --resume <adapter folder> --new runs/watch-night/cases/f_new.jsonl --k 10. It trains on k new cases (k/2
Parana scrubber ships, the answer is no; k/2 allowed Parana ships) and k replay cases taken from --cases.

The training goes through argo.models.brain.train_adapter, so through scripts/mlx_lora.py: batch 1, at most 1,024
tokens, 8 layers, only the answer is trained. The checkpoints named in --keep become loadable folders
<out>/ckpt/stepNNNNN, the last adapter becomes <out>/ckpt/final, and the other saved steps are deleted. One line
goes into the progress file every 500 steps (training loss, and the loss on the dev cases when there are some).
Writes <out>/train_done.json. This process loads no model itself: the child mlx_lora.py does, after its limits.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

from argo.config import REPO
from argo.eval import watch as W
from argo.models.brain import ADAPTER_FILE, LoraSettings, checkpoint_dir, checkpoints, copy_adapter, train_adapter
from argo.models.train import Example

ANSI = re.compile(r"\x1b\[[0-9;]*m")
ROW = re.compile(r"^\s*(\d+)\s+(\d+\.\d+)\s")  # "   500    0.149 ▲   9   3.0k"
MODEL = "mlx-community/Qwen2.5-3B-Instruct-4bit"


def progress(path: Path | None, line: str) -> None:
    stamp = time.strftime("%H:%M")
    print(f"{stamp} {line}", flush=True)
    if path:
        with Path(path).open("a") as f:
            f.write(f"- {stamp} {line}\n")


class StreamRunner:
    """Runs mlx_lora.py like subprocess.run, but reads its output line by line: writes it to the log, puts a
    milestone into the progress file every `every` steps, and measures the seconds per step."""

    def __init__(self, run: str, progress_file: Path | None, every: int = 500, eval_every: int = 500):
        self.run, self.progress_file, self.every, self.eval_every = run, progress_file, every, eval_every
        self.marks: list[tuple[int, float]] = []
        self.losses: list[tuple[int, float]] = []
        self.val: list[str] = []

    def __call__(self, cmd, cwd=None, env=None, stdout=None, stderr=None):
        cmd = list(cmd)
        if "--steps-per-eval" in cmd:  # brain.lora_command evaluates only at the end; we want the dev loss on the way
            cmd[cmd.index("--steps-per-eval") + 1] = str(self.eval_every)
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             bufsize=1)  # fmt: skip
        for line in p.stdout:
            if stdout is not None:
                stdout.write(line)
                stdout.flush()
            clean = ANSI.sub("", line).rstrip()
            row = ROW.match(clean)
            if row:
                it, loss = int(row.group(1)), float(row.group(2))
                self.marks.append((it, time.time()))
                self.losses.append((it, loss))
                if it % self.every == 0:
                    progress(self.progress_file, f"{self.run}: training step {it:,}, training loss {loss:.3f}, "
                                                 f"{self.sec_per_step():.2f} s per step")  # fmt: skip
            elif "val" in clean.lower() and re.search(r"\d\.\d", clean):
                self.val.append(clean.strip())
                progress(self.progress_file, f"{self.run}: dev loss line: {clean.strip()}")
        p.wait()
        return SimpleNamespace(returncode=p.returncode)

    def sec_per_step(self) -> float:
        """The median time between two report lines, divided by the steps between them."""
        gaps = [(t2 - t1) / (i2 - i1) for (i1, t1), (i2, t2) in zip(self.marks, self.marks[1:], strict=False) if i2 > i1]
        return statistics.median(gaps) if gaps else float("nan")


def examples(cases: list[W.Case], variant: str) -> list[Example]:
    return [Example(c.case_id, W.target_text(c, variant), W.render(c, variant), variant) for c in cases]


def f_cases(new: list[W.Case], replay_pool: list[W.Case], k: int, seed: int) -> list[W.Case]:
    """Run F: k/2 Parana scrubber "no", k/2 allowed Parana ships, and k replay cases, shuffled."""
    rng = random.Random(seed)
    no = [c for c in new if c.target == W.NEW_REASON]
    yes = [c for c in new if c.target == "yes"]
    picked = rng.sample(no, min(k // 2, len(no))) + rng.sample(yes, min(k - k // 2, len(yes)))
    out = picked + rng.sample(replay_pool, min(k, len(replay_pool)))
    rng.shuffle(out)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--variant", default="W", choices=W.VARIANTS)
    ap.add_argument("--cases", type=Path, required=True)
    ap.add_argument("--n", type=int, default=0, help="use the first n cases (0: all)")
    ap.add_argument("--dev", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--save-every", type=int, default=50)
    ap.add_argument("--keep", default="", help="checkpoint steps to keep, comma separated")
    ap.add_argument("--resume", type=Path, default=None, help="an adapter folder to go on from (run F)")
    ap.add_argument("--new", type=Path, default=None, help="run F: the new Parana cases")
    ap.add_argument("--k", type=int, default=0, help="run F: the number of new cases")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--progress", type=Path, default=REPO / "runs" / "watch-night" / "PROGRESS.md")
    a = ap.parse_args(argv)

    t0 = time.time()
    a.out.mkdir(parents=True, exist_ok=True)
    cases = W.read_cases(a.cases)
    if a.new is not None:
        cases = f_cases(W.read_cases(a.new), cases, a.k, a.seed)
    elif a.n:
        cases = cases[: a.n]
    if not cases:
        print("watch_train: no cases", file=sys.stderr)
        return 1
    held = [c for c in cases if c.ship in W.HELD_OUT_SHIPS]
    if held:
        print(f"watch_train: {len(held)} cases of a held-out ship in the training data. Stopped.", file=sys.stderr)
        return 2
    longest = max(len(W.render(c, a.variant)) for c in cases)
    if longest > 3000:  # about 750 tokens; the trainer's limit is 1,024
        print(f"watch_train: a prompt has {longest} characters, too long. Stopped.", file=sys.stderr)
        return 2
    dev = examples(W.read_cases(a.dev), a.variant) if a.dev else []
    settings = LoraSettings(model=MODEL, learning_rate=a.lr, save_every=a.save_every, steps_per_report=50,
                            seed=a.seed)  # fmt: skip
    work = a.out / "work"
    progress(a.progress, f"{a.run}: training starts, {len(cases):,} cases (variant {a.variant}, learning rate "
                         f"{a.lr:g}{', from ' + str(a.resume) if a.resume else ''})")  # fmt: skip
    runner = StreamRunner(a.run, a.progress)
    try:
        out = train_adapter(examples(cases, a.variant), work, settings, epochs=1.0, resume_from=a.resume, valid=dev,
                            runner=runner)  # fmt: skip
    except Exception as err:  # noqa: BLE001 - reported in the progress file and by the exit code
        progress(a.progress, f"{a.run}: training FAILED: {err}")
        return 1

    adapter = Path(out["adapter"])
    ckpt = a.out / "ckpt"
    keep = sorted({int(x) for x in a.keep.split(",") if x.strip()})
    kept = []
    for step in checkpoints(adapter):
        if step in keep:
            checkpoint_dir(adapter, step, ckpt / f"step{step:05d}")
            kept.append(step)
    copy_adapter(adapter, ckpt / "final")
    for f in adapter.glob(f"*_{ADAPTER_FILE}"):  # the other saved steps: about 13 MB each
        f.unlink()
    shutil.rmtree(work / "data", ignore_errors=True)
    done = {
        "run": a.run, "variant": a.variant, "cases": len(cases), "iters": out["iters"], "lr": a.lr,
        "seconds": out["seconds"], "sec_per_step": round(runner.sec_per_step(), 4), "kept": kept,
        "final": str(ckpt / "final"), "resume": str(a.resume) if a.resume else None, "k": a.k or None,
        "by_target": W.counts(cases)["by_target"], "losses": runner.losses[-5:], "dev_lines": runner.val[-3:],
        "total_seconds": round(time.time() - t0, 1), "finished": W.now(),
    }  # fmt: skip
    (a.out / "train_done.json").write_text(json.dumps(done, indent=1) + "\n")
    progress(a.progress, f"{a.run}: training done, {out['iters']:,} steps in {out['seconds'] / 60:.0f} min "
                         f"({done['sec_per_step']} s per step)")  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
