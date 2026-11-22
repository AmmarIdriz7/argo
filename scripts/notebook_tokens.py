"""Prompt length of V3 / V4a with their real notebook, counted with the model tokenizer (no weights, no guard needed).

Plays the full tier with a first-line fake ranker (so V4a gets the corrections B3 would get), keeps every prompt
and counts tokens the way MlxRanker does (chat template + "Answer:").

    PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/notebook_tokens.py [--system V4a]
"""

from __future__ import annotations

import os
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import argparse  # noqa: E402
import json  # noqa: E402
import tempfile  # noqa: E402
from collections import Counter  # noqa: E402

from transformers import AutoTokenizer  # noqa: E402

from argo.config import DEFAULT_CONFIG, load_config  # noqa: E402
from argo.eval.harness import play  # noqa: E402
from argo.eval.systems import make_system  # noqa: E402
from argo.models.ranker import ANSWER_PREFIX  # noqa: E402
from argo.sim.course import Course  # noqa: E402
from argo.sim.operator import OperatorDoor  # noqa: E402


class FirstLine:
    """Takes the first table line. `encode` mirrors MlxRanker.encode, so the system fits its notebook exactly."""

    name = "first-line"

    def __init__(self, tok):
        self.tok = tok
        self.prompts: list[str] = []

    def encode(self, text: str) -> list[int]:
        msgs = [{"role": "user", "content": text}]
        return self.tok.encode(
            self.tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False) + ANSWER_PREFIX
        )

    def rank(self, prompt):
        self.prompts.append(prompt.text)
        return list(prompt.options)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", default="V4a")
    ap.add_argument("--tier", default="full")
    ap.add_argument("--model", default="mlx-community/Qwen2.5-3B-Instruct-4bit")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG), help="config whose data block names the world")
    a = ap.parse_args()
    tok = AutoTokenizer.from_pretrained(a.model)
    cfg = load_config(a.config)
    course = Course.from_config(cfg)
    ranker = FirstLine(tok)
    system = make_system(a.system, course, cfg, ranker=ranker)
    with tempfile.TemporaryDirectory() as d:
        play(system, course, OperatorDoor.for_course(course), d, a.tier, "tokens", cfg_path=a.config)
        rows = [json.loads(x) for x in open(os.path.join(d, "log.jsonl"))]
    n = []
    chars = []
    for text in ranker.prompts:
        n.append(len(ranker.encode(text)))
        chars.append(len(text))
    lines = [len(r["notebook_ids"]) for r in rows if r["kind"] == "decision" and not r["automatic"]]
    sizes = {}
    active: set[str] = set()
    for r in rows:
        if r["kind"] == "notebook":
            (active.add if r["op"] == "add" else active.discard)(r["entry"]["id"])
        if r["kind"] == "end_week":
            sizes[r["week"]] = len(active)
    out = {
        "system": a.system, "tier": a.tier, "prompts": len(n), "mean_tokens": round(sum(n) / len(n)), "max_tokens": max(n),
        "chars_per_token": round(sum(chars) / sum(n), 2),
        "over_1024": sum(x > 1024 for x in n), "mean_notebook_lines": round(sum(lines) / len(lines), 2),
        "max_notebook_lines": max(lines), "active_entries_end_of_week": sizes,
        "bins": dict(getattr(system, "bins", Counter())),
    }  # fmt: skip
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
