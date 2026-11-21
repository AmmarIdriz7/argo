"""P2 speed test, step by step under the memory rules (docs/NIGHT_RUN.md B1a rule 5).

One stage per process. Every stage that loads a model runs through the guard:

    G=".venv/bin/python scripts/guard.py --interval 0.5"
    $G --name p2-1.5b-infer1 -- .venv/bin/python scripts/bench_speed.py --stage infer --n 1
    $G --name p2-1.5b-infer5 -- .venv/bin/python scripts/bench_speed.py --stage infer --n 5
    $G --name p2-1.5b-infer20 -- .venv/bin/python scripts/bench_speed.py --stage infer --n 20
    $G --name p2-1.5b-lora50 -- .venv/bin/python scripts/bench_speed.py --stage lora
    .venv/bin/python scripts/bench_speed.py --stage summary      # no model, writes runs/speed.json

A stage refuses to start unless the stage before it finished with a peak below 5 GB, by
both MLX's own peak and the guard's footprint peak in runs/night/guard.log. A model other
than the 1.5B starts only if the 1.5B LoRA peak was below 3.5 GB. The LoRA stage calls
scripts/mlx_lora.py with batch 1, max sequence length 1024, 8 layers, gradient checkpointing.

The prompt is a stand-in for the real prompt builder: day-one handbook, at most 8 feasible
ships from the label file's ship_evals (allowed fields only), and the email. Labels are read
here only to build the table and a LoRA target; this script is outside the wall.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "argo-sim" / "data"
GUARD_LOG = ROOT / "runs" / "night" / "guard.log"
SEED = 0
SMALL = "mlx-community/Qwen2.5-1.5B-Instruct-4bit"
BIG = "mlx-community/Qwen2.5-3B-Instruct-4bit"
ORDER = ("infer1", "infer5", "infer20", "lora50")
STEP_LIMIT_GB = 5.0  # B1a rule 5: go on only below this
BIG_MODEL_LIMIT_GB = 3.5  # B1a rule 5: test the 3B only if the 1.5B LoRA peak is below this
LORA_ARGS = {"batch_size": 1, "max_seq_length": 1024, "num_layers": 8, "iters": 50}

# Allowed table fields (B4.1 / P1 version-1 fallback). Never hidden_exclusion, score, ets_cost_usd.
TABLE_FIELDS = ("vessel_id", "ballast_nm", "arrival_load", "intake_t", "voyage_days")


# ---------------------------------------------------------------- data and prompt


def read_jsonl(path: Path) -> list[dict]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def handbook_text() -> str:
    docs = read_jsonl(DATA / "world" / "documents.jsonl")
    day_one = [d for d in docs if d["available_at"].startswith("2026-03-31")]
    return "\n\n".join(f"{d['title']}\n{d['text']}" for d in day_one)


def ship_table(label: dict) -> tuple[list[dict], bool]:
    """Feasible ships, sorted by money best first, at most 8. Returns rows and whether a freight is stated."""
    has_freight = label["cargo"].get("freight") is not None
    rows = []
    for ev in label["ship_evals"]:
        if ev.get("status") != "feasible":
            continue
        row = {k: ev.get(k) for k in TABLE_FIELDS}
        row["money"] = ev.get("result_after_hire_usd") if has_freight else ev.get("break_even_with_hire")
        rows.append(row)
    rows.sort(key=lambda r: -r["money"] if has_freight else r["money"])
    return rows[:8], has_freight


def build_prompt(req: dict, label: dict, handbook: str):
    from argo.models.ranker import NO_SHIP_LABEL, OPTION_LABELS, RankPrompt

    rows, has_freight = ship_table(label)
    money = "result after hire USD (higher is better)" if has_freight else "break-even freight USD/t (lower is better)"
    lines = [f"label | ship | ballast nm | arrives load port | intake t | voyage days | {money}"]
    labels = []
    for lab, r in zip(OPTION_LABELS, rows, strict=False):
        labels.append(lab)
        lines.append(
            f"{lab} | {r['vessel_id']} | {r['ballast_nm']} | {r['arrival_load'][:16]} | {r['intake_t']} | "
            f"{r['voyage_days']:.1f} | {r['money']:.2f}"
        )
    labels.append(NO_SHIP_LABEL)
    lines.append(f"{NO_SHIP_LABEL} | no ship, decline")
    text = (
        "You are the chartering assistant of Argo Bulk. Company handbook:\n\n"
        f"{handbook}\n\n"
        "Choose which ship to offer for the cargo request below, or no ship.\n\n"
        f"Email from {req['sender']}\nSubject: {req['subject']}\n\n{req['body']}\n\n"
        "Ships that can do the job, best money first:\n" + "\n".join(lines) + "\n\n"
        "Reply with the label only."
    )
    target = NO_SHIP_LABEL
    for lab, r in zip(OPTION_LABELS, rows, strict=False):
        if label.get("correct_action") == "offer" and r["vessel_id"] == label.get("correct_ship"):
            target = lab
    return RankPrompt(text=text, labels=tuple(labels)), target


def load_pairs(split: str, n: int) -> list[tuple[dict, dict]]:
    folder = "stream" if split == "stream" else "history"
    reqs = read_jsonl(DATA / folder / f"{split}_requests.jsonl")
    labels = {r["request_id"]: r for r in read_jsonl(DATA / folder / f"{split}_labels.jsonl")}
    pairs = [(r, labels[r["request_id"]]) for r in reqs]
    pairs = [p for p in pairs if ship_table(p[1])[0]]  # only emails that reach the model
    return pairs[:n]


# ---------------------------------------------------------------- gates (pure, tested)


def stage_name(n: int | None, stage: str) -> str:
    return f"infer{n}" if stage == "infer" else "lora50"


def guard_name(model: str, stage: str) -> str:
    return f"p2-{short_name(model)}-{stage}"


def short_name(model: str) -> str:
    return model.split("/")[-1]


def guard_peaks(log_text: str) -> dict[str, dict]:
    """Last end/killed record per job name in a guard log."""
    out: dict[str, dict] = {}
    for line in log_text.splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("event") in ("end", "killed"):
            out[rec["name"]] = rec
    return out


def stage_peak(record: dict | None, guard: dict | None) -> float | None:
    """Larger of MLX's own peak and the guard's footprint peak, in GB. None if neither is known."""
    vals = []
    if record and record.get("peak_gb_mlx") is not None:
        vals.append(record["peak_gb_mlx"])
    if guard and guard.get("peak_gb") is not None:
        vals.append(guard["peak_gb"])
    return max(vals) if vals else None


def may_start(stage: str, records: dict, guards: dict, model: str, small_records: dict | None = None) -> str | None:
    """Reason not to start ``stage``, or None. ``records`` are this model's stage results.

    ``guards`` maps guard job names to their end records. ``small_records`` are the 1.5B results,
    needed only when ``model`` is not the 1.5B.
    """
    i = ORDER.index(stage)
    if i == 0:
        if model != SMALL:
            small_records = small_records or {}
            lora = small_records.get("lora50")
            peak = stage_peak(lora, guards.get(guard_name(SMALL, "lora50")))
            if not (lora and lora.get("ok")) or peak is None:
                return "the 1.5B LoRA test has not passed yet"
            if peak >= BIG_MODEL_LIMIT_GB:
                return f"1.5B LoRA peak {peak:.2f} GB >= {BIG_MODEL_LIMIT_GB} GB (B1a rule 5)"
        return None
    prev = ORDER[i - 1]
    rec = records.get(prev)
    g = guards.get(guard_name(model, prev))
    if not rec or not rec.get("ok"):
        return f"step {prev} has not passed yet"
    if g is None:
        return f"step {prev} has no guard record (run it through scripts/guard.py)"
    if g.get("event") == "killed":
        return f"step {prev} was killed by the guard"
    peak = stage_peak(rec, g)
    if peak is None or peak >= STEP_LIMIT_GB:
        return f"step {prev} peak {peak} GB >= {STEP_LIMIT_GB} GB (B1a rule 5)"
    return None


ANSI = re.compile(r"\x1b\[[0-9;]*m")
TRAIN_LINE = re.compile(r"^\s*(\d+)\s+([0-9.]+)\s+[▼▲]")
VAL_LINE = re.compile(r"^\s*(\d+)\s+val\s+([0-9.]+)\s+([0-9.]+)s")


def parse_lora_log(lines: list[tuple[float, str]]) -> dict:
    """Parse mlx-lm 0.32.2 lora output, each line with the wall-clock second it arrived.

    Train lines look like '  10    1.234 ▼    6    0.1k', val lines like '   1    val 7.169    2.05s'.
    With --mask-prompt the printed tokens count only answer tokens, so time per step comes from
    the clock: last train line minus the 'iter' header line, minus the printed validation times.
    """
    t_header, t_last, it_last, losses, vals, val_s = None, None, 0, [], [], 0.0
    for t, raw in lines:
        line = ANSI.sub("", raw)
        if t_header is None and "train_loss" in line:
            t_header = t
        elif m := VAL_LINE.match(line):
            vals.append(float(m.group(2)))
            val_s += float(m.group(3))
        elif m := TRAIN_LINE.match(line):
            it_last, t_last = int(m.group(1)), t
            losses.append(float(m.group(2)))
    train_s = (t_last - t_header - val_s) if t_header is not None and t_last is not None else None
    return {
        "reports": len(losses),
        "iters_seen": it_last,
        "train_seconds": round(train_s, 2) if train_s is not None else None,
        "sec_per_step": round(train_s / it_last, 3) if train_s is not None and it_last else None,
        "train_loss_first_last": [losses[0], losses[-1]] if losses else None,
        "val_loss_first_last": [vals[0], vals[-1]] if vals else None,
    }


def estimate_b6(sec_per_email: float, sec_per_step: float, load_s: float = 3.0) -> dict:
    """Hours for the B6 job list. Assumptions are written into the result."""
    a = {
        "calls_per_version": 1150,  # upper end of 1,000-1,150 (B6)
        "versions": 8,  # V1 V2 V3 V4a V4b-no-replay V4b-replay V4c V4c-move
        "extra_calls": 165 * 4 + 60,  # V1 dev, V2 dev x3 checkpoints, obey test 30+30
        "v2_train_examples": 730,
        "v2_epochs": 2,
        "notebook_adapter_steps": 730 * 2,  # B4.6 adapter with notebook block in prompts
        "weeks": 8,
        "new_per_week": 43,
        "replay_factor": 2,  # two history emails per new one
        "replay_brain_versions": 3,  # V4b-replay, V4c, V4c-move
        "no_replay_brain_versions": 1,  # V4b-no-replay
        "retrain_epochs": 1,
        "overhead_factor": 1.25,  # model loads, longer prompts with notebook, harness
    }
    calls = a["calls_per_version"] * a["versions"] + a["extra_calls"]
    week_replay = a["new_per_week"] * (1 + a["replay_factor"]) * a["retrain_epochs"]
    week_plain = a["new_per_week"] * a["retrain_epochs"]
    retrain_steps = a["weeks"] * (a["replay_brain_versions"] * week_replay + a["no_replay_brain_versions"] * week_plain)
    steps = a["v2_train_examples"] * a["v2_epochs"] + a["notebook_adapter_steps"] + retrain_steps
    loads = a["versions"] * 2 + a["weeks"] * (a["replay_brain_versions"] + a["no_replay_brain_versions"]) * 2
    infer_h = calls * sec_per_email / 3600
    train_h = steps * sec_per_step / 3600
    load_h = loads * load_s / 3600
    raw = infer_h + train_h + load_h
    return {
        "assumptions": a,
        "model_calls": calls,
        "lora_steps": steps,
        "lora_steps_weekly_retrains": retrain_steps,
        "minutes_per_weekly_retrain_with_replay": round(week_replay * sec_per_step / 60, 2),
        "hours_inference": round(infer_h, 2),
        "hours_training": round(train_h, 2),
        "hours_raw": round(raw, 2),
        "hours_with_overhead": round(raw * a["overhead_factor"], 2),
    }


# ---------------------------------------------------------------- stages


def stage_file(model: str) -> Path:
    return ROOT / "runs" / "speed" / short_name(model) / "stages.json"


def load_records(model: str) -> dict:
    p = stage_file(model)
    return json.loads(p.read_text()) if p.exists() else {}


def save_record(model: str, stage: str, rec: dict) -> None:
    recs = load_records(model)
    recs[stage] = rec
    p = stage_file(model)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(recs, indent=2))


def read_guards() -> dict:
    return guard_peaks(GUARD_LOG.read_text()) if GUARD_LOG.exists() else {}


def run_infer(model: str, n: int) -> dict:
    from argo.models.mlx_safe import apply_limits

    limits = apply_limits()  # B1a rule 1, before mlx_lm loads anything
    import mlx.core as mx

    from argo.models.ranker import NO_SHIP_LABEL, OPTION_LABELS, MlxRanker, is_full_ranking

    handbook = handbook_text()
    pairs = load_pairs("stream", n)
    prompts = [build_prompt(r, lab, handbook)[0] for r, lab in pairs]
    mx.random.seed(SEED)
    t0 = time.perf_counter()
    ranker = MlxRanker(model, reuse_prefix=False)
    load_s = time.perf_counter() - t0
    label_ids = {lab: ranker.label_token_id(lab) for lab in (*OPTION_LABELS, NO_SHIP_LABEL)}  # G2: single tokens
    mx.reset_peak_memory()
    ranker.rank(prompts[0])  # warm-up, not timed
    secs, toks, errors, full, rankings = [], [], [], 0, []
    for p, (req, _) in zip(prompts, pairs, strict=True):
        t = time.perf_counter()
        try:
            order, scores = ranker.rank_with_scores(p)
        except Exception as e:  # noqa: BLE001 - count and report every failure
            errors.append(f"{req['request_id']}: {e!r}")
            continue
        secs.append(time.perf_counter() - t)
        toks.append(ranker.last_prompt_tokens)
        full += is_full_ranking(order, list(p.labels))
        rankings.append({"request_id": req["request_id"], "order": order})
        peak_now = mx.get_peak_memory() / 1e9
        if peak_now >= STEP_LIMIT_GB:
            errors.append(f"stopped: MLX peak {peak_now:.2f} GB >= {STEP_LIMIT_GB} GB")
            break
    peak = mx.get_peak_memory() / 1e9
    s = sorted(secs) or [0.0]
    return {
        "ok": not errors and full == len(prompts),
        "stage": f"infer{n}",
        "model": model,
        "limits": limits,
        "n_emails": len(prompts),
        "n_ok": len(secs),
        "n_full_ranking": full,
        "errors": errors,
        "load_seconds": round(load_s, 2),
        "sec_per_email_mean": round(statistics.mean(secs), 3) if secs else None,
        "sec_per_email_median": round(statistics.median(secs), 3) if secs else None,
        "sec_per_email_max": round(s[-1], 3),
        "prompt_tokens_mean": round(statistics.mean(toks), 1) if toks else None,
        "prompt_tokens_max": max(toks) if toks else None,
        "peak_gb_mlx": round(peak, 3),
        "label_token_ids": label_ids,
        "labels_single_token": True,  # label_token_id raises otherwise
        "rankings_sample": rankings[:3],
    }


def run_lora(model: str) -> dict:
    """Write ~100 training lines, then run scripts/mlx_lora.py as a child (the guard watches the tree)."""
    from transformers import AutoTokenizer

    from argo.models.ranker import training_example

    out = ROOT / "runs" / "speed" / short_name(model)
    data_dir = out / "lora_data"
    data_dir.mkdir(parents=True, exist_ok=True)
    tok = AutoTokenizer.from_pretrained(model, local_files_only=True)
    handbook = handbook_text()
    exs, lengths, cut = [], [], 0
    for req, lab in load_pairs("train", 130):
        prompt, target = build_prompt(req, lab, handbook)
        ex = training_example(prompt.text, target)
        n_tok = len(tok.encode(tok.apply_chat_template(ex["messages"], tokenize=False)))
        if n_tok > LORA_ARGS["max_seq_length"]:
            cut += 1  # dropped, not truncated: truncation would cut off the answer label
            continue
        lengths.append(n_tok)
        exs.append(ex)
    exs = exs[:110]
    (data_dir / "train.jsonl").write_text("".join(json.dumps(e) + "\n" for e in exs[:100]))
    (data_dir / "valid.jsonl").write_text("".join(json.dumps(e) + "\n" for e in exs[100:]))
    adapter = out / "adapter"
    cmd = [
        sys.executable, str(ROOT / "scripts" / "mlx_lora.py"), "--model", model, "--train", "--data", str(data_dir),
        "--iters", str(LORA_ARGS["iters"]), "--batch-size", str(LORA_ARGS["batch_size"]),
        "--num-layers", str(LORA_ARGS["num_layers"]), "--max-seq-length", str(LORA_ARGS["max_seq_length"]),
        "--grad-checkpoint", "--mask-prompt", "--learning-rate", "1e-5", "--steps-per-report", "10",
        "--steps-per-eval", "1000", "--val-batches", "5", "--save-every", "1000",
        "--adapter-path", str(adapter), "--seed", str(SEED),
    ]  # fmt: skip
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "HF_HUB_OFFLINE": "1", "PYTHONUNBUFFERED": "1"}
    log_path = out / "lora_log.txt"
    timed: list[tuple[float, str]] = []
    t0 = time.perf_counter()
    with log_path.open("w") as f:  # written line by line, so a kill keeps the log
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=ROOT, env=env, text=True)
        for line in proc.stdout:
            t = time.perf_counter() - t0
            timed.append((t, line.rstrip("\n")))
            f.write(f"{t:8.2f}  {ANSI.sub('', line)}")
            f.flush()
        code = proc.wait()
    wall = time.perf_counter() - t0
    log = "\n".join(line for _, line in timed)
    parsed = parse_lora_log(timed)
    size = sum(f.stat().st_size for f in adapter.glob("*.safetensors")) if adapter.exists() else 0
    return {
        "ok": code == 0 and parsed["iters_seen"] == LORA_ARGS["iters"],
        "stage": "lora50",
        "model": model,
        "returncode": code,
        **LORA_ARGS,
        "grad_checkpoint": True,
        "train_examples": min(100, len(exs)),
        "prompt_tokens_mean": round(statistics.mean(lengths), 1) if lengths else None,
        "prompt_tokens_max": max(lengths) if lengths else None,
        "prompts_cut_over_max_seq": cut,
        "wall_seconds_total": round(wall, 1),
        **parsed,
        "peak_gb_mlx": None,  # mlx-lm 0.32.2 no longer prints it; the guard footprint peak is used
        "adapter_mb": round(size / 1e6, 2),
        "cmd": " ".join(cmd[1:]),
        "log_tail": log[-1500:] if code else "",
    }


def summary() -> dict:
    guards = read_guards()
    models = {}
    for m in (SMALL, BIG):
        recs = load_records(m)
        if not recs:
            continue
        steps = {}
        for st in ORDER:
            rec, g = recs.get(st), guards.get(guard_name(m, st))
            if rec is None and g is None:
                continue
            steps[st] = {
                "ok": bool(rec and rec.get("ok")),
                "peak_gb_mlx": rec.get("peak_gb_mlx") if rec else None,
                "peak_gb_guard_footprint": g.get("peak_gb") if g else None,
                "guard_event": g.get("event") if g else None,
                "guard_reason": g.get("reason") if g else None,
            }
        inf = recs.get("infer20") or {}
        lora = recs.get("lora50") or {}
        entry = {
            "steps": steps,
            "sec_per_email": inf.get("sec_per_email_mean"),
            "sec_per_email_median": inf.get("sec_per_email_median"),
            "prompt_tokens_mean": inf.get("prompt_tokens_mean"),
            "load_seconds": inf.get("load_seconds"),
            "lora_sec_per_step": lora.get("sec_per_step"),
            "lora_prompts_cut": lora.get("prompts_cut_over_max_seq"),
            "lora_train_loss_first_last": lora.get("train_loss_first_last"),
            "peak_gb_inference": stage_peak(inf, guards.get(guard_name(m, "infer20"))),
            "peak_gb_lora": stage_peak(lora, guards.get(guard_name(m, "lora50"))),
            "gate_g2": bool(
                inf.get("ok") and inf.get("labels_single_token") and inf.get("n_full_ranking") == inf.get("n_emails")
            ),
        }
        if entry["sec_per_email"] and entry["lora_sec_per_step"]:
            entry["b6_estimate"] = estimate_b6(entry["sec_per_email"], entry["lora_sec_per_step"], inf["load_seconds"])
        models[short_name(m)] = entry
    kills = [r for r in guards.values() if r.get("event") == "killed" and r["name"].startswith("p2-")]
    return {"models": models, "guard_kills_p2": kills, **choose_model(models)}


def fits(entry: dict | None, budget_h: float, mem_gb: float) -> bool:
    if not entry or not entry.get("gate_g2") or "b6_estimate" not in entry:
        return False
    peaks = [entry.get("peak_gb_inference"), entry.get("peak_gb_lora")]
    if any(p is None or p >= mem_gb for p in peaks):
        return False
    return entry["b6_estimate"]["hours_with_overhead"] <= budget_h


def choose_model(models: dict, budget_h: float = 5.0, mem_gb: float = STEP_LIMIT_GB) -> dict:
    """The bigger model only if it fits both the time and the memory budget; else the 1.5B."""
    small, big = models.get(short_name(SMALL)), models.get(short_name(BIG))
    if fits(big, budget_h, mem_gb):
        chosen, why = BIG, "3B passed every step and fits the time and memory budget"
    else:
        chosen = SMALL
        if big is None:
            why = "3B not tested or not allowed (B1a rule 5)"
        else:
            why = "3B does not fit the time or memory budget"
        if not fits(small, budget_h, mem_gb):
            why += "; the 1.5B full list also exceeds the budget, cut by B6/B7"
    est = (models.get(short_name(chosen)) or {}).get("b6_estimate", {})
    return {
        "chosen_model": chosen,
        "choice_reason": why,
        "budget_hours_model_jobs": budget_h,
        "estimated_hours_for_B6": est.get("hours_with_overhead"),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=SMALL)
    ap.add_argument("--stage", choices=["infer", "lora", "summary"], required=True)
    ap.add_argument("--n", type=int, default=1, help="emails for --stage infer: 1, 5, 20")
    ap.add_argument("--force", action="store_true", help="skip the step gate (never for a model larger than 1.5B)")
    args = ap.parse_args()

    if args.stage == "summary":
        res = summary()
        out = ROOT / "runs" / "speed.json"
        old = json.loads(out.read_text()) if out.exists() else {}
        if "laptop_or_cloud" in old:  # written by hand for the morning report, keep it
            res["laptop_or_cloud"] = old["laptop_or_cloud"]
        out.write_text(json.dumps(res, indent=2))
        print(json.dumps(res, indent=2))
        return

    st = stage_name(args.n, args.stage)
    if st not in ORDER:
        sys.exit(f"--n must be 1, 5 or 20 (B1a rule 5), got {args.n}")
    reason = may_start(st, load_records(args.model), read_guards(), args.model, load_records(SMALL))
    if reason and not (args.force and args.model == SMALL):
        sys.exit(f"[bench_speed] not starting {st} for {short_name(args.model)}: {reason}")
    print(f"[bench_speed] {short_name(args.model)} {st}", flush=True)
    rec = run_infer(args.model, args.n) if args.stage == "infer" else run_lora(args.model)
    import mlx_lm

    rec["mlx_lm_version"] = mlx_lm.__version__
    rec["time"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    save_record(args.model, st, rec)
    print(json.dumps({k: v for k, v in rec.items() if k not in ("rankings_sample", "log_tail")}, indent=2))
    sys.exit(0 if rec["ok"] else 1)


if __name__ == "__main__":
    main()
