"""Write the prompt files for the Colab check (docs/COLAB_CHECK.md). No model is loaded, only the tokenizer.

    PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/colab/export_prompts.py --out runs/colab/upload

Only history is used (train and dev), never the stream or the probes. The files hold rendered prompt text and the
operator's final choice as a label, nothing else from argo-sim/. These files are what we upload to Colab.

Files:
  train_sorted.jsonl     V2 training data: 727 chat examples, table sorted (best money first), same order as V2
  train_shuffled.jsonl   try 1 of docs/plans/brain-reads-numbers.md: 2 epochs x 727 examples, rows shuffled
                         per (request, epoch), header without "best money first"
  dev_sorted.jsonl       238 dev emails: prompt, labels, target label (operator's final choice), automatic flag
  dev_shuffled.jsonl     the same dev emails with rows shuffled like V2-shuffled (seed = seeds.global)
  manifest.json          counts, label shares, dropped for length, sha256 of each file, git commit
"""

from __future__ import annotations

import os
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import random  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

from argo.config import DEFAULT_CONFIG, REPO, load_config  # noqa: E402
from argo.models.prompt import build_prompt  # noqa: E402
from argo.models.ranker import prompt_labels  # noqa: E402
from argo.models.system_v2_shuffled import shuffle_table  # noqa: E402
from argo.models.train import Example, drop_long, history_examples, target_label  # noqa: E402
from argo.schemas import NO_SHIP  # noqa: E402
from argo.sim.course import Course  # noqa: E402

SORTED_WORDS = (", best money first (", ", highest first)", ", lowest first)")


def unsorted_text(text: str) -> str:
    """Prompt text without the words that say the rows are sorted (the plan: else the prompt lies).
    Stand-in for the planned change in src/argo/models/prompt.py; that file is not changed here."""
    if SORTED_WORDS[0] not in text:
        raise ValueError("prompt header changed; update SORTED_WORDS")
    text = text.replace(SORTED_WORDS[0], " (", 1)
    for w in SORTED_WORDS[1:]:
        text = text.replace(w, ")", 1)
    return text


def shuffled_example(record, handbook: str, seed: int) -> Example | None:
    request = shuffle_table(record.request, seed)
    label = target_label(request, record.chosen)
    if label is None:
        return None
    return Example(request.request_id, label, unsorted_text(build_prompt(request, handbook).text), "shuffled")


def dev_rows(records, handbook: str, shuffle_seed: int | None) -> list[dict]:
    rows = []
    for r in records:
        request = shuffle_table(r.request, shuffle_seed) if shuffle_seed is not None else r.request
        row = {"id": request.request_id, "automatic": bool(request.automatic),
               "auto_right": bool(request.automatic and r.chosen == NO_SHIP)}  # fmt: skip
        if not request.automatic:
            prompt = build_prompt(request, handbook)
            text = unsorted_text(prompt.text) if shuffle_seed is not None else prompt.text
            row |= {"text": text, "labels": prompt_labels(prompt), "target": target_label(request, r.chosen)}
        rows.append(row)
    return rows


def write(path: Path, rows) -> str:
    with path.open("w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def labels_of(examples) -> dict:
    out: dict[str, int] = {}
    for ex in examples:
        out[ex.label] = out.get(ex.label, 0) + 1
    return dict(sorted(out.items()))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="runs/colab/upload")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    a = ap.parse_args()
    cfg = load_config(a.config)
    seed = cfg["seeds"]["global"]
    course = Course.from_config(cfg)
    handbook = course.handbook
    train, dev = course.history("train"), course.history("dev")
    out = REPO / a.out
    out.mkdir(parents=True, exist_ok=True)

    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(cfg["brain"]["model"])
    max_len = cfg["brain"]["max_seq_length"]
    man: dict = {"seed": seed, "max_seq_length": max_len, "files": {}}

    # V2 data, exactly as scripts/train_v2.py --kind plain builds and orders it
    kept, dropped, longest = drop_long(history_examples(train, handbook), tok, max_len)
    random.Random(seed).shuffle(kept)
    man["files"]["train_sorted.jsonl"] = {"n": len(kept), "dropped_for_length": dropped, "longest_tokens": longest,
                                          "labels": labels_of(kept),
                                          "sha256": write(out / "train_sorted.jsonl", (ex.chat() for ex in kept))}

    # try 1: shuffled rows, a new order per epoch (seeds seed+1, seed+2; dev uses seed itself)
    rows, info = [], []
    for epoch in range(2):
        ex = [e for r in train if (e := shuffled_example(r, handbook, seed + 1 + epoch)) is not None]
        k, d, lg = drop_long(ex, tok, max_len)
        random.Random(seed + epoch).shuffle(k)
        rows += k
        info.append({"epoch": epoch, "n": len(k), "dropped_for_length": d, "longest_tokens": lg})
    man["files"]["train_shuffled.jsonl"] = {"n": len(rows), "epochs": info, "labels": labels_of(rows),
                                            "sha256": write(out / "train_shuffled.jsonl", (ex.chat() for ex in rows))}

    for name, s in (("dev_sorted.jsonl", None), ("dev_shuffled.jsonl", seed)):
        d = dev_rows(dev, handbook, s)
        targets: dict[str, int] = {}
        for row in d:
            if not row["automatic"]:
                targets[str(row["target"])] = targets.get(str(row["target"]), 0) + 1
        man["files"][name] = {"n": len(d), "automatic": sum(r["automatic"] for r in d),
                              "targets": dict(sorted(targets.items())), "sha256": write(out / name, d)}

    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout
    man["git_commit"] = commit.strip()
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    print(json.dumps(man, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
