"""Colab check (docs/COLAB_CHECK.md): train a V2-style LoRA brain and rank dev emails on a Colab GPU.

Runs ON the Colab runtime, not on the laptop. Standalone: it needs only the files that
scripts/colab/export_prompts.py writes (rendered history prompts), no argo code and no argo-sim/ data.

    python brain_check.py hw
    python brain_check.py train --backend mlx --model mlx-community/Qwen2.5-3B-Instruct-4bit \
        --train-file train_sorted.jsonl --epochs 2 --out out/v2-mlx-3b
    python brain_check.py eval  --backend mlx --model mlx-community/Qwen2.5-3B-Instruct-4bit \
        --adapter out/v2-mlx-3b/adapter --dev-file dev_sorted.jsonl --out out/v2-mlx-3b/dev_sorted.json

Two backends, same prompt text and same LoRA settings as the laptop (src/argo/models/brain.py):
  mlx  mlx-lm on MLX's CUDA backend: the laptop's own code path (python -m mlx_lm lora, same flags).
  hf   Hugging Face transformers + peft: the port. fp16 weights (the T4 has no bf16), or 4-bit with --load-4bit.
LoRA: rank 8, scale 20 (peft: lora_alpha = 160, since scale = alpha / rank), dropout 0, all linear layers of the
last 8 blocks, Adam lr 2e-5, batch 1, max length 1024, loss only on the answer tokens ("--mask-prompt").

Ranking (as src/argo/models/ranker.py): the prompt is one user message in the chat template, the assistant turn
starts with "Answer:", and the next-token log-prob of " A", " B", ... " N" is read. No text is generated.
Dev score (as scripts/train_v2.py dev_eval): top-1 against the operator's final choice on the non-automatic
emails (pct), and on all emails with automatic ones counted right when the operator chose no ship (all_pct).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

ANSWER_PREFIX = "Answer:"
SEED = 1120  # the laptop's LoRA seed: seeds.global % 10000 (scripts/train_v2.py)
LORA = {"rank": 8, "scale": 20.0, "dropout": 0.0, "num_layers": 8, "lr": 2e-5, "max_len": 1024}


def read_jsonl(path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def save(path, obj) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1))
    print(json.dumps(obj), flush=True)


# ---------------------------------------------------------------------------- hardware


def hw() -> dict:
    def run(cmd):
        try:
            return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60).stdout.strip()
        except Exception as e:  # noqa: BLE001
            return f"error: {e}"

    out = {"gpu": run("nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv,noheader"),
           "cuda": run("nvcc --version | tail -1"), "ram": run("free -g | head -2"), "disk": run("df -h / /content | tail -2"),
           "cpus": os.cpu_count(), "python": sys.version.split()[0], "glibc": run("ldd --version | head -1"),
           "uptime": run("uptime")}  # fmt: skip
    save("out/hw.json", out)
    return out


# ---------------------------------------------------------------------------- mlx backend


def mlx_train(a) -> dict:
    rows = read_jsonl(a.train_file)
    iters = max(1, round(len(rows) * a.epochs))
    data = Path(a.out) / "data"
    data.mkdir(parents=True, exist_ok=True)
    shutil.copy(a.train_file, data / "train.jsonl")
    cfg = Path(a.out) / "lora.yaml"
    cfg.write_text(f"lora_parameters: {{rank: {LORA['rank']}, dropout: {LORA['dropout']}, scale: {LORA['scale']}}}\n")
    adapter = Path(a.out) / "adapter"
    cmd = [sys.executable, "-m", "mlx_lm", "lora", "--model", a.model, "--train", "--data", str(data),
           "--fine-tune-type", "lora", "--mask-prompt", "--batch-size", "1", "--num-layers", str(LORA["num_layers"]),
           "--iters", str(iters), "--learning-rate", str(a.lr), "--max-seq-length", str(LORA["max_len"]),
           "--grad-checkpoint", "--adapter-path", str(adapter), "--seed", str(SEED), "--steps-per-report", "50",
           "--steps-per-eval", str(iters), "--val-batches", "0", "--save-every", str(iters + 1), "-c", str(cfg)]  # fmt: skip
    if a.max_iters:
        cmd[cmd.index("--iters") + 1] = str(a.max_iters)
        iters = a.max_iters
    t0 = time.time()
    log = Path(a.out) / "train.log"
    with log.open("w") as f:
        code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
    sec = time.time() - t0
    tail = log.read_text().splitlines()[-15:]
    res = {"backend": "mlx", "model": a.model, "iters": iters, "exit": code, "seconds": round(sec, 1),
           "minutes": round(sec / 60, 2), "sec_per_step_wall": round(sec / iters, 3), "log_tail": tail}  # fmt: skip
    save(Path(a.out) / "train.json", res)
    return res


class MlxRank:
    def __init__(self, model: str, adapter: str | None):
        from mlx_lm import load

        self.model, self.tok = load(model, adapter_path=adapter)
        self.ids: dict[str, int] = {}

    def encode(self, text: str) -> list[int]:
        s = self.tok.apply_chat_template([{"role": "user", "content": text}], add_generation_prompt=True, tokenize=False)
        return self.tok.encode(s + ANSWER_PREFIX)

    def label_id(self, label: str) -> int:
        if label not in self.ids:
            probe = self.encode("x")
            ids = self.tok.encode(self.tok.apply_chat_template([{"role": "user", "content": "x"}],
                                                               add_generation_prompt=True, tokenize=False)
                                  + ANSWER_PREFIX + " " + label)  # fmt: skip
            assert ids[: len(probe)] == probe and len(ids) == len(probe) + 1, label
            self.ids[label] = ids[-1]
        return self.ids[label]

    def scores(self, text: str, labels: list[str]) -> list[float]:
        import mlx.core as mx

        logits = self.model(mx.array(self.encode(text))[None])
        last = logits[0, -1].astype(mx.float32)
        logp = last - mx.logsumexp(last)
        return logp[[self.label_id(lab) for lab in labels]].tolist()

    def peak_gb(self):
        import mlx.core as mx

        f = getattr(mx, "get_peak_memory", None) or getattr(mx.metal, "get_peak_memory", None)
        return round(f() / 1e9, 2) if f else None


# ---------------------------------------------------------------------------- hf backend


def hf_load(model: str, load_4bit: bool):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(model)
    kw = {"dtype": torch.float16, "device_map": {"": 0}}
    if load_4bit:
        from transformers import BitsAndBytesConfig

        kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                                       bnb_4bit_compute_dtype=torch.float16)  # fmt: skip
    return AutoModelForCausalLM.from_pretrained(model, **kw), tok


def hf_tokens(tok, messages) -> tuple[list[int], int]:
    """(tokens, offset) as mlx-lm's ChatDataset with mask_prompt: the loss starts at `offset`."""
    full = tok.encode(tok.apply_chat_template(messages, tokenize=False), add_special_tokens=False)
    prompt = tok.encode(tok.apply_chat_template(messages[:-1], tokenize=False, add_generation_prompt=True),
                        add_special_tokens=False)  # fmt: skip
    assert full[: len(prompt)] == prompt, "chat template: prompt is not a prefix of the full chat"
    return full[: LORA["max_len"]], len(prompt)


def save_checkpoint(model, opt, path: Path, step: int, losses: list, step_times: list, run: dict) -> None:
    """Adapter + optimizer state + step, so a stopped run can go on (--resume) as if it never stopped."""
    import torch

    tmp = path.with_name(path.name + ".tmp")
    for old in (tmp, path):
        shutil.rmtree(old, ignore_errors=True)
    model.save_pretrained(tmp)
    torch.save(opt.state_dict(), tmp / "optimizer.pt")
    (tmp / "state.json").write_text(json.dumps({"step": step, "losses": losses, "step_times": step_times, **run}))
    tmp.rename(path)  # a half-written checkpoint never has the final name
    print(f"checkpoint {path}", flush=True)


def check_checkpoint(path) -> None:
    """Before the (slow) model load: is this a whole checkpoint from save_checkpoint()?"""
    missing = [f for f in ("adapter_model.safetensors", "optimizer.pt", "state.json") if not (Path(path) / f).is_file()]
    if missing:
        raise SystemExit(f"--resume {path}: not a whole checkpoint, missing {missing}")


def load_checkpoint(model, opt, path, run: dict) -> tuple[int, list, list]:
    import torch
    from peft import set_peft_model_state_dict
    from safetensors.torch import load_file

    path = Path(path)
    st = json.loads((path / "state.json").read_text())
    for k, v in run.items():  # same file, steps, lr and seed, else "skip the first `step` steps" is wrong
        assert st.get(k) == v, f"checkpoint {k}={st.get(k)!r}, this run {v!r}"
    res = set_peft_model_state_dict(model, load_file(path / "adapter_model.safetensors"))
    assert not res.unexpected_keys, res.unexpected_keys
    lora_missing = [k for k in res.missing_keys if "lora_" in k]
    assert not lora_missing, lora_missing[:5]
    # map to cpu: load_state_dict moves exp_avg/exp_avg_sq to the GPU and keeps Adam's `step` on the cpu, as fresh
    opt.load_state_dict(torch.load(path / "optimizer.pt", map_location="cpu"))
    assert st["step"] < run["iters"], st
    return st["step"], st["losses"], st["step_times"]


def hf_train(a) -> dict:
    import torch
    from peft import LoraConfig, get_peft_model

    torch.manual_seed(SEED)
    if a.resume:
        check_checkpoint(a.resume)
    model, tok = hf_load(a.model, a.load_4bit)
    n_layers = model.config.num_hidden_layers
    if a.load_4bit:
        from peft import prepare_model_for_kbit_training

        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    else:
        model.gradient_checkpointing_enable()
        model.enable_input_require_grads()
    model.config.use_cache = False
    cfg = LoraConfig(r=LORA["rank"], lora_alpha=int(LORA["scale"] * LORA["rank"]), lora_dropout=LORA["dropout"],
                     target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
                     layers_to_transform=list(range(n_layers - LORA["num_layers"], n_layers)), task_type="CAUSAL_LM")  # fmt: skip
    model = get_peft_model(model, cfg)  # LoRA weights in fp32 (peft default), base frozen
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.Adam(params, lr=a.lr)
    rows = read_jsonl(a.train_file)
    data = [hf_tokens(tok, r["messages"]) for r in rows]
    iters = a.max_iters or max(1, round(len(rows) * a.epochs))
    run = {"train_file": Path(a.train_file).name, "rows": len(rows), "iters": iters, "lr": a.lr, "seed": SEED,
           "model": a.model, "load_4bit": a.load_4bit}  # fmt: skip
    start, done_losses, done_times = 0, [], []
    if a.resume:  # go on from a checkpoint (Colab stopped the runtime): same order, skip the steps already done
        start, done_losses, done_times = load_checkpoint(model, opt, a.resume, run)
        print(f"resumed from {a.resume} at step {start}", flush=True)
    order, rng = [], random.Random(SEED)
    while len(order) < iters:  # whole passes over the file, a new order each pass
        p = list(range(len(data)))
        rng.shuffle(p)
        order += p
    order = order[:iters]
    model.train()
    torch.cuda.reset_peak_memory_stats()
    t0, step_times, losses = time.time(), done_times, done_losses
    for i, j in enumerate(order):
        if i < start:
            continue
        ts = time.time()
        toks, off = data[j]
        ids = torch.tensor([toks], device="cuda")
        labels = ids.clone()
        labels[0, :off] = -100
        loss = model(input_ids=ids, labels=labels).loss
        loss.backward()
        opt.step()
        opt.zero_grad(set_to_none=True)
        torch.cuda.synchronize()
        step_times.append(time.time() - ts)
        losses.append(float(loss.detach()))
        if not math.isfinite(losses[-1]):
            raise RuntimeError(f"loss is {losses[-1]} at step {i}")
        if a.save_every and (i + 1) % a.save_every == 0 and i + 1 < iters:  # Colab can stop a busy runtime
            save_checkpoint(model, opt, Path(a.out) / f"checkpoint-{i + 1:05d}", i + 1, losses, step_times, run)
        if (i + 1) % 50 == 0:
            print(f"step {i + 1}/{iters} loss {sum(losses[-50:]) / 50:.4f} {sum(step_times[-50:]) / 50:.3f}s/step", flush=True)
    wall = time.time() - t0
    sec = sum(step_times)  # training time = the summed step times (no saves, no loading), same with or without resume
    model.save_pretrained(Path(a.out) / "adapter")
    warm = (step_times[5:start] + step_times[start + 5 :]) if start else step_times[5:]  # drop 5 cold steps per run
    warm = warm or step_times
    res = {"backend": "hf", "model": a.model, "load_4bit": a.load_4bit, "iters": iters, "exit": 0,
           "resumed_at": start, "seconds_this_run": round(wall, 1),
           "seconds": round(sec, 1), "minutes": round(sec / 60, 2), "sec_per_step": round(sum(warm) / len(warm), 3),
           "loss_first_last50": [round(sum(losses[:50]) / min(50, len(losses)), 3), round(sum(losses[-50:]) / min(50, len(losses)), 3)],
           "peak_gb_gpu": round(torch.cuda.max_memory_allocated() / 1e9, 2)}  # fmt: skip
    (Path(a.out) / "losses.json").write_text(json.dumps({"losses": losses, "step_times": step_times}))
    save(Path(a.out) / "train.json", res)
    return res


class HfRank:
    def __init__(self, model: str, adapter: str | None, load_4bit: bool):
        import torch

        self.torch = torch
        self.model, self.tok = hf_load(model, load_4bit)
        if adapter:
            from peft import PeftModel

            self.model = PeftModel.from_pretrained(self.model, adapter)
        self.model.eval()
        torch.cuda.reset_peak_memory_stats()
        self.ids: dict[str, int] = {}

    def encode(self, text: str) -> list[int]:
        s = self.tok.apply_chat_template([{"role": "user", "content": text}], add_generation_prompt=True, tokenize=False)
        return self.tok.encode(s + ANSWER_PREFIX, add_special_tokens=False)

    def label_id(self, label: str) -> int:
        if label not in self.ids:
            base = self.tok.apply_chat_template([{"role": "user", "content": "x"}], add_generation_prompt=True, tokenize=False)
            probe = self.tok.encode(base + ANSWER_PREFIX, add_special_tokens=False)
            ids = self.tok.encode(base + ANSWER_PREFIX + " " + label, add_special_tokens=False)
            assert ids[: len(probe)] == probe and len(ids) == len(probe) + 1, label
            self.ids[label] = ids[-1]
        return self.ids[label]

    def scores(self, text: str, labels: list[str]) -> list[float]:
        torch = self.torch
        with torch.no_grad():
            ids = torch.tensor([self.encode(text)], device="cuda")
            last = self.model(input_ids=ids).logits[0, -1].float()
            logp = last - torch.logsumexp(last, 0)
        return logp[[self.label_id(lab) for lab in labels]].tolist()

    def peak_gb(self):
        return round(self.torch.cuda.max_memory_allocated() / 1e9, 2)


# ---------------------------------------------------------------------------- eval


def evaluate(a) -> dict:
    t_load = time.time()
    r = MlxRank(a.model, a.adapter) if a.backend == "mlx" else HfRank(a.model, a.adapter, a.load_4bit)
    load_s = time.time() - t_load
    rows = read_jsonl(a.dev_file)
    if a.limit:  # speed test: the first `limit` non-automatic emails only
        rows = [r for r in rows if not r["automatic"]][: a.limit]
    right = n = auto_right = 0
    picks: dict[str, int] = {}
    times = []
    for row in rows:
        if row["automatic"]:
            auto_right += row["auto_right"]
            continue
        if row["target"] is None:
            continue
        t = time.time()
        sc = r.scores(row["text"], row["labels"])
        times.append(time.time() - t)
        top = row["labels"][max(range(len(sc)), key=lambda i: (sc[i], -i))]
        picks[top] = picks.get(top, 0) + 1
        right += top == row["target"]
        n += 1
    warm = times[3:] or times
    res = {"backend": a.backend, "model": a.model, "adapter": a.adapter, "dev_file": a.dev_file, "n": n, "right": right,
           "pct": round(100 * right / max(n, 1), 1), "all_n": len(rows),
           "all_pct": round(100 * (right + auto_right) / max(len(rows), 1), 1), "automatic": len(rows) - n,
           "picks": dict(sorted(picks.items())), "sec_per_email": round(sum(warm) / len(warm), 3),
           "load_seconds": round(load_s, 1), "peak_gb": r.peak_gb()}  # fmt: skip
    save(a.out, res)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["hw", "train", "eval"])
    ap.add_argument("--backend", choices=["mlx", "hf"], default="mlx")
    ap.add_argument("--model", default="mlx-community/Qwen2.5-3B-Instruct-4bit")
    ap.add_argument("--load-4bit", action="store_true", help="hf only: 4-bit base weights (bitsandbytes nf4)")
    ap.add_argument("--train-file")
    ap.add_argument("--dev-file")
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--epochs", type=float, default=2.0)
    ap.add_argument("--limit", type=int, default=0, help="eval: only the first N non-automatic emails (speed test)")
    ap.add_argument("--max-iters", type=int, default=0, help="stop after this many steps (speed test)")
    ap.add_argument("--save-every", type=int, default=0, help="hf train: save the adapter every N steps")
    ap.add_argument("--resume", default=None, help="hf train: checkpoint folder to go on from (same file and seed)")
    ap.add_argument("--lr", type=float, default=LORA["lr"])
    ap.add_argument("--out", default="out/run")
    a = ap.parse_args()
    if a.cmd == "hw":
        hw()
    elif a.cmd == "train":
        (mlx_train if a.backend == "mlx" else hf_train)(a)
    else:
        evaluate(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
