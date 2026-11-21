"""Count prompt tokens with the model tokenizer only (no weights load, so no guard needed).

    PYTHONPATH=src .venv/bin/python scripts/prompt_tokens.py [--model mlx-community/Qwen2.5-3B-Instruct-4bit]
"""

from __future__ import annotations

import argparse
import json
import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")

from transformers import AutoTokenizer  # noqa: E402

from argo.config import load_config  # noqa: E402
from argo.models.prompt import build_prompt  # noqa: E402
from argo.models.ranker import ANSWER_PREFIX  # noqa: E402
from argo.sim.course import SPLITS, Course  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="mlx-community/Qwen2.5-3B-Instruct-4bit")
    ap.add_argument("--notebook-lines", type=int, default=0, help="add this many made-up 25-word notebook lines")
    a = ap.parse_args()
    tok = AutoTokenizer.from_pretrained(a.model)
    course = Course.from_config(load_config())
    note = ["Example note line of about twenty five words that says a port is closed or a customer refuses a ship."]
    out = {}
    for split in SPLITS:
        n = []
        for r in course.requests(split):
            if r.automatic:
                continue
            p = build_prompt(r, course.handbook, note * a.notebook_lines)
            s = tok.apply_chat_template([{"role": "user", "content": p.text}], add_generation_prompt=True, tokenize=False)
            n.append(len(tok.encode(s + ANSWER_PREFIX)))
        out[split] = dict(prompts=len(n), mean=round(sum(n) / len(n)), max=max(n), over_1000=sum(x > 1000 for x in n))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
