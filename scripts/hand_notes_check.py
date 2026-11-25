"""No-model check of V3-hand: which notes the emails of a full run would see, and whether the prompts fit.

Plays the full tier of the config's world with V3-hand and a fake ranker that takes the first table line. So no
model is loaded and no guard is needed (only the tokenizer). These are the same emails, in the same order, that
`scripts/run.py --system V3-hand --tier full` asks and scores: retention (once at the start, the brain is frozen),
stream, weekly, and the change exams (round own, then round end). It reports:

* per note: how many asked emails see it (its date and scope match), and how many prompts hold it;
* per email: how many notes are in its prompt;
* how many prompts drop a note for the token budget, and how many for the line limit (brain.notebook_lines);
* the longest prompt in tokens (must be <= 1024);
* the notes no email sees (must be none: a wrong name in a scope or wrong dates).

Tokens are counted like MlxRanker.encode (chat template plus "Answer:") with the tokenizer of brain.model when it
loads offline, else with the rough estimate of system_notebook. The field "tokens" says which.

    PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/hand_notes_check.py --config configs/ext_hand_a_r.yaml \
        --out results/hand_notes_check_a_r.json
"""

from __future__ import annotations

import os
import sys

# scripts/ is sys.path[0]; scripts/queue.py would shadow the standard library's queue.
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import argparse  # noqa: E402
import json  # noqa: E402
import tempfile  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

from argo.config import REPO, load_config  # noqa: E402
from argo.eval.harness import play  # noqa: E402
from argo.eval.systems import hand_notes_path, make_system  # noqa: E402
from argo.models.ranker import ANSWER_PREFIX  # noqa: E402
from argo.models.system_notebook import TOKEN_BUDGET, estimate_tokens  # noqa: E402

ROUGH = "rough estimate (system_notebook.estimate_tokens: characters * 10 / 28 + 30)"


class FirstLine:
    """Takes the first table line and counts the tokens of every prompt it gets. With a tokenizer it has `encode`
    like MlxRanker, so V3-hand fits its notes with the exact count; without one the system uses the rough estimate."""

    name = "first-line"

    def __init__(self, tok=None):
        self.tok = tok
        self.tokens: list[int] = []
        if tok is not None:
            self.encode = self._encode

    def _encode(self, text: str) -> list[int]:
        msgs = [{"role": "user", "content": text}]
        return self.tok.encode(self.tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
                               + ANSWER_PREFIX)  # fmt: skip

    def count(self, text: str) -> int:
        return len(self._encode(text)) if self.tok is not None else estimate_tokens(text)

    def rank(self, prompt) -> list[str]:
        self.tokens.append(self.count(prompt.text))
        return list(prompt.options)


def load_tokenizer(model: str):
    """(tokenizer, what counts the tokens). None and the rough estimate when it does not load offline."""
    try:
        from transformers import AutoTokenizer

        return AutoTokenizer.from_pretrained(model), f"tokenizer of {model}"
    except Exception as e:  # noqa: BLE001 - any failure means: no tokenizer, use the estimate
        return None, f"{ROUGH}; the tokenizer of {model} did not load: {type(e).__name__}"


def split_key(row: dict) -> str:
    return f"change@{row['round']}" if row["split"] == "change" else row["split"]


def summarize(rows: list[dict], tokens: list[int], system, course, budget: int = TOKEN_BUDGET) -> dict:
    """The numbers of the check from the run log rows, the token count of each prompt (in order) and the system."""
    asked = [r for r in rows if r["kind"] == "decision" and not r["automatic"]]
    if len(asked) != len(tokens):
        raise ValueError(f"{len(asked)} asked emails but {len(tokens)} prompts")
    lines = system.lines
    per_note = {n.id: {"sees": 0, "in_prompt": 0, "sees_by_split": Counter()} for n in system.notes}
    per_prompt: Counter = Counter()
    budget_prompts = budget_notes = limit_prompts = limit_notes = 0
    for r in asked:
        seen = [e.id for e in system.keeper.candidates(course.request(r["request_id"]))]
        used = r["notebook_ids"]
        for i in seen:
            per_note[i]["sees"] += 1
            per_note[i]["sees_by_split"][split_key(r)] += 1
        for i in used:
            per_note[i]["in_prompt"] += 1
        per_prompt[len(used)] += 1
        lost = min(len(seen), lines) - len(used)  # notes that would fit the line limit but not the token budget
        budget_prompts += lost > 0
        budget_notes += lost
        limit_prompts += len(seen) > lines
        limit_notes += max(0, len(seen) - lines)
    adds = [r["entry"]["id"] for r in rows if r["kind"] == "notebook" and r["op"] == "add"]
    for v in per_note.values():
        v["sees_by_split"] = dict(sorted(v["sees_by_split"].items()))
    # A note no email sees has a wrong name in its scope ("Nile Flour" for "Nile Flour Mills") or wrong dates.
    never = [i for i, v in per_note.items() if v["sees"] == 0]
    return {
        "asked": dict(sorted(Counter(split_key(r) for r in asked).items())),
        "asked_total": len(asked),
        "automatic_not_asked": sum(r["kind"] == "decision" and r["automatic"] for r in rows),
        "notebook_add_lines_in_log": len(adds),
        "per_note": per_note,
        "notes_never_shown": never,
        "notes_per_prompt": {str(k): per_prompt[k] for k in sorted(per_prompt)},
        "prompts_with_notes": sum(n for k, n in per_prompt.items() if k > 0),
        "dropped_for_token_budget": {"prompts": budget_prompts, "notes": budget_notes},
        "dropped_for_line_limit": {"prompts": limit_prompts, "notes": limit_notes, "line_limit": lines},
        "longest_prompt_tokens": max(tokens),
        "mean_prompt_tokens": round(sum(tokens) / len(tokens), 1),
        "prompts_over_budget": sum(t > budget for t in tokens),
        "token_budget": budget,
        "ok": max(tokens) <= budget and not never,
    }  # fmt: skip


def check(cfg_path: Path | str) -> dict:
    from argo.sim.course import Course
    from argo.sim.operator import OperatorDoor

    cfg = load_config(cfg_path)
    course = Course.from_config(cfg)
    tok, how = load_tokenizer(cfg["brain"]["model"])
    ranker = FirstLine(tok)
    system = make_system("V3-hand", course, cfg, ranker=ranker)
    with tempfile.TemporaryDirectory() as d:
        play(system, course, OperatorDoor.for_course(course), Path(d), "full", "hand-notes-check", cfg_path=cfg_path)
        rows = [json.loads(x) for x in (Path(d) / "log.jsonl").read_text().splitlines()]
    out = {"config": str(cfg_path), "notes_file": os.path.relpath(hand_notes_path(cfg), REPO),
           "world": course.manifest["version"], "tokens": how,
           "prompt_layout": (cfg.get("brain") or {}).get("prompt_layout") or {}}  # fmt: skip
    return out | summarize(rows, ranker.tokens, system, course)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", required=True, help="a V3-hand config, e.g. configs/ext_hand_a_r.yaml")
    ap.add_argument("--out", default=None, help="write the result here too, e.g. results/hand_notes_check_a_r.json")
    a = ap.parse_args(argv)
    out = check(a.config)
    text = json.dumps(out, indent=1)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text + "\n")
    print(text)
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
