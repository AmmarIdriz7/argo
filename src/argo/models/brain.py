"""Brain training with LoRA (docs/NIGHT_RUN.md B4.5, B1a).

* `lora_command` builds the scripts/mlx_lora.py command with the B1a limits (batch 1, max-seq-length <= 1024,
  num-layers <= 8, --grad-checkpoint, --mask-prompt).
* `train_adapter` writes the data, runs mlx_lora.py as a child process and returns the adapter directory.
  It never goes through scripts/guard.py again: the caller is already inside a guarded job (the lock is held), and
  a second guard would wait for that lock forever.
* `replay_sample`: 2 random history examples per new one, seeded (B4.5).
* `Adapter`: a directory with adapter_config.json and adapters.safetensors (what mlx_lm.load(adapter_path=) reads),
  and `checkpoint_dir` makes such a directory from a saved step file.

Behind the wall: works on `argo.models.train.Example` only.
"""

from __future__ import annotations

import json
import os
import random
import shutil
import subprocess
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from argo.models.train import Example, write_data_dir

REPO = Path(__file__).resolve().parents[3]
MLX_LORA = REPO / "scripts" / "mlx_lora.py"
ADAPTER_FILE = "adapters.safetensors"
CONFIG_FILE = "adapter_config.json"


@dataclass(frozen=True)
class LoraSettings:
    model: str = "mlx-community/Qwen2.5-3B-Instruct-4bit"
    learning_rate: float = 2e-5
    num_layers: int = 8
    max_seq_length: int = 1024
    rank: int = 8
    scale: float = 20.0
    seed: int = 0
    save_every: int = 0  # 0: only the final adapter
    steps_per_report: int = 50

    @classmethod
    def from_config(cls, brain: dict, **over) -> LoraSettings:
        keys = {k: brain[k] for k in ("model", "learning_rate", "num_layers", "max_seq_length", "rank", "scale")
                if k in brain}  # fmt: skip
        return cls(**(keys | over))

    def check(self) -> None:
        if self.max_seq_length > 1024 or self.num_layers > 8:
            raise ValueError("B1a rule 4: max-seq-length <= 1024 and num-layers <= 8")


def lora_config(s: LoraSettings) -> dict:
    """The -c config file for mlx_lm lora (lora_parameters can only be set there)."""
    return {"lora_parameters": {"rank": s.rank, "dropout": 0.0, "scale": s.scale}}


def lora_command(s: LoraSettings, data_dir: Path, adapter_dir: Path, iters: int, config_file: Path,
                 resume: Path | None = None, python: str = sys.executable) -> list[str]:  # fmt: skip
    s.check()
    cmd = [python, str(MLX_LORA), "--model", s.model, "--train", "--data", str(data_dir),
           "--fine-tune-type", "lora", "--mask-prompt", "--batch-size", "1", "--num-layers", str(s.num_layers),
           "--iters", str(iters), "--learning-rate", str(s.learning_rate), "--max-seq-length", str(s.max_seq_length),
           "--grad-checkpoint", "--adapter-path", str(adapter_dir), "--seed", str(s.seed),
           "--steps-per-report", str(s.steps_per_report), "--steps-per-eval", str(max(iters, 1)),
           "--val-batches", "25", "--save-every", str(s.save_every or iters + 1), "-c", str(config_file)]  # fmt: skip
    if resume is not None:
        cmd += ["--resume-adapter-file", str(resume)]
    return cmd


def has_adapter(path: Path | str | None) -> bool:
    return path is not None and (Path(path) / ADAPTER_FILE).exists() and (Path(path) / CONFIG_FILE).exists()


def checkpoint_dir(adapter_dir: Path, step: int, out: Path | None = None) -> Path:
    """A loadable adapter directory for the checkpoint saved at `step` (mlx-lm names it 0000200_adapters...)."""
    adapter_dir = Path(adapter_dir)
    out = Path(out) if out else adapter_dir / f"step{step:05d}"
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(adapter_dir / f"{step:07d}_{ADAPTER_FILE}", out / ADAPTER_FILE)
    shutil.copy2(adapter_dir / CONFIG_FILE, out / CONFIG_FILE)
    return out


def checkpoints(adapter_dir: Path) -> list[int]:
    return sorted(int(p.name.split("_")[0]) for p in Path(adapter_dir).glob(f"*_{ADAPTER_FILE}"))


def copy_adapter(src: Path, dst: Path) -> Path:
    dst = Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(src) / ADAPTER_FILE, dst / ADAPTER_FILE)
    shutil.copy2(Path(src) / CONFIG_FILE, dst / CONFIG_FILE)
    return dst


def replay_sample(new: Sequence[Example], history: Sequence[Example], per_new: int, seed: int) -> list[Example]:
    """`per_new` random history examples for each new one, without repeats while history lasts. Seeded."""
    k = min(len(history), per_new * len(new))
    rng = random.Random(seed)
    picked = rng.sample(list(history), k)
    return [Example(e.request_id, e.label, e.text, "replay") for e in picked]


def mix(new: Sequence[Example], replay: Sequence[Example], seed: int) -> list[Example]:
    out = list(new) + list(replay)
    random.Random(seed).shuffle(out)
    return out


def train_adapter(examples: Sequence[Example], work_dir: Path, s: LoraSettings, epochs: float = 1.0,
                  resume_from: Path | None = None, valid: Sequence[Example] = (), log_name: str = "lora.log",
                  runner=subprocess.run) -> dict:  # fmt: skip
    """Train (or continue) one adapter. Returns {"adapter", "iters", "seconds", "exit", ...}.

    `runner` is replaced in tests. The child gets PYTHONPATH=src and HF_HUB_OFFLINE=1.
    """
    work_dir = Path(work_dir)
    data_dir, adapter_dir = work_dir / "data", work_dir / "adapter"
    counts = write_data_dir(data_dir, examples, valid)
    cfg_file = work_dir / "lora_config.yaml"
    cfg_file.write_text(json.dumps(lora_config(s)))  # JSON is valid YAML
    iters = max(1, round(len(examples) * epochs))
    resume = Path(resume_from) / ADAPTER_FILE if resume_from else None
    cmd = lora_command(s, data_dir, adapter_dir, iters, cfg_file, resume)
    env = os.environ | {"PYTHONPATH": str(REPO / "src"), "HF_HUB_OFFLINE": "1"}
    t0 = time.time()
    with (work_dir / log_name).open("a") as f:
        f.write(" ".join(cmd) + "\n")
        f.flush()
        code = runner(cmd, cwd=REPO, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
    seconds = round(time.time() - t0, 1)
    result = {"adapter": str(adapter_dir), "iters": iters, "seconds": seconds, "exit": code, **counts}
    (work_dir / "train.json").write_text(json.dumps(result, indent=1))
    if code != 0:
        raise RuntimeError(f"mlx_lora.py failed with exit {code}, see {work_dir / log_name}")
    return result


def free_model() -> None:
    """Drop MLX buffers after the caller deleted its model (B1a: inference and training never together)."""
    import gc

    gc.collect()
    try:
        import mlx.core as mx

        mx.clear_cache()
    except Exception:  # noqa: BLE001 - no MLX in unit tests
        pass
