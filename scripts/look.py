"""Look inside one decision: the prompt the model reads, and how sure it is of each option. No training.

For one email the model reads one prompt and gives each option letter (A, B, ... and N for "no ship") a
probability. The answer is the letter with the highest one. This script rebuilds that prompt and prints the
probabilities twice: with notebook lines and without them. So you see what a note changes. It also prints the
right answer. See docs/TRAINING_EXPLAINED.md.

    look() { .venv/bin/python scripts/guard.py --name look -- env PYTHONPATH=src HF_HUB_OFFLINE=1 \
        .venv/bin/python scripts/look.py "$@"; }
    # the trained model of slide 3 (try 5) on one email of test world 1
    look --request REQ-01490
    # the same email with a note you write yourself (repeat --note for more lines)
    look --request REQ-01490 --note "[rule] Atlas Cement only accepts ships of 7 years or younger."
    # the notebook lines that a run showed for this email, read by the model that run used
    look --request REQ-01490 --from-run ext1-v4a-n6b-full --config configs/ext_n6b.yaml \
        --adapter runs/brain2/try6b/best
    # a model after weekly retraining (week 3, test world 1)
    look --request REQ-01490 --adapter runs/brain/ext-1-r/v4b-replay/week03/adapter

--adapter defaults to the trained model of the config (brain.v2_adapter). --base uses the model without training.
--prompt-only prints the prompt and the right answer and stops: no model, so no guard needed.
Like every model job it runs through scripts/guard.py, one model at a time (CLAUDE.md). It needs the test world
in data/worlds/ (docs/DATA_EXT.md, one command).
"""

from __future__ import annotations

import os
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import argparse  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
from pathlib import Path  # noqa: E402

from argo.config import DEFAULT_CONFIG, REPO, load_config  # noqa: E402
from argo.context.notebook import Entry  # noqa: E402
from argo.eval.systems import apply_prompt_options, prompt_rank  # noqa: E402
from argo.models.prompt import build_prompt, money_ranks  # noqa: E402
from argo.models.system_notebook import LINE_CHARS, NotebookKeeper  # noqa: E402
from argo.schemas import NO_SHIP  # noqa: E402


def notebook_from_run(log_path: Path, request_id: str, line_chars: int = LINE_CHARS) -> tuple[list[str], str]:
    """The notebook lines a run showed for one email, exactly as in its prompt, and the run's answer.

    The run log has every notebook entry when it was added, and for each decision the ids of the entries in the
    prompt (in notebook order). Entries never change after they are added (ops are only add and retire)."""
    keeper = NotebookKeeper(line_chars=line_chars)
    entries: dict[str, Entry] = {}
    with open(log_path) as f:
        for raw in f:
            d = json.loads(raw)
            if d.get("kind") == "notebook" and d.get("op") == "add":
                entries[d["entry"]["id"]] = Entry.from_dict(d["entry"])
            elif d.get("kind") == "decision" and d.get("request_id") == request_id:
                return [keeper.line(entries[i]) for i in d.get("notebook_ids", [])], d["choice"]
    raise SystemExit(f"{request_id} has no decision in {log_path}")


def percent(scores: dict[str, float]) -> dict[str, float]:
    """Log-probabilities of the option letters to percent of the options (they add up to 100)."""
    top = max(scores.values())
    weights = {k: math.exp(v - top) for k, v in scores.items()}
    total = sum(weights.values())
    return {k: 100 * w / total for k, w in weights.items()}


def rows(request, prompt, with_notes: dict[str, float], without: dict[str, float] | None, correct: str) -> list[str]:
    """One line per option: label, ship, money rank, percent with and without the notebook lines."""
    ranks = money_ranks(request)
    names = {q.label: q.name for q in request.table}
    out = [f"{'':2}{'label':6}{'ship':22}{'money rank':12}{'with notes':>11}" + (f"{'without':>10}" if without else "")]
    for label, choice in prompt.options.items():
        name = names.get(label, "no ship (decline)")
        rank = "" if choice == NO_SHIP else str(ranks[choice])
        mark = ">" if choice == correct else " "
        line = f"{mark} {label:6}{name[:21]:22}{rank:12}{with_notes[label]:10.1f}%"
        if without is not None:
            line += f"{without[label]:9.1f}%"
        out.append(line)
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--request", required=True, help="request id, e.g. REQ-01475")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG.parent / "ext_r.yaml"), help="the config the run used")
    ap.add_argument("--adapter", default=None, help="adapter folder (default: brain.v2_adapter of the config)")
    ap.add_argument("--base", action="store_true", help="the model without any training")
    ap.add_argument("--note", action="append", default=[], help="a notebook line, e.g. '[rule] ...'")
    ap.add_argument("--from-run", default=None, help="take the notebook lines this run showed for the email")
    ap.add_argument("--show-prompt", action="store_true", help="print the whole prompt")
    ap.add_argument("--prompt-only", action="store_true", help="print the prompt and stop: no model, no guard needed")
    a = ap.parse_args(argv)

    from argo.sim.course import Course

    cfg = load_config(a.config)
    apply_prompt_options(cfg)  # the same prompt layout as the run (notebook last, age column)
    rank_column = prompt_rank(cfg)
    course = Course.from_config(cfg)
    request = course.request(a.request)
    truth = course.truth(a.request)
    print(f"{a.request}, received {request.received_at:%Y-%m-%d}, week {request.week}, split {truth.split}, "
          f"world {course.manifest['version']}")  # fmt: skip
    if request.automatic:
        print("No ship can do it, so the harness answers 'no ship' without asking the model.")
        return

    lines, logged = list(a.note), None
    if a.from_run:
        run_lines, logged = notebook_from_run(REPO / "runs" / a.from_run / "log.jsonl", a.request)
        lines = run_lines + lines
    prompt = build_prompt(request, course.handbook, lines, rank_column=rank_column)
    plain = build_prompt(request, course.handbook, rank_column=rank_column)

    adapter = None if a.base else (a.adapter or cfg["brain"]["v2_adapter"])
    model = cfg["brain"]["model"]
    print(f"Model: {model}" + (f" + adapter {adapter}" if adapter else " (no training)"))
    print(f"Notebook lines in the prompt ({len(lines)}):" if lines else "No notebook lines.")
    for line in lines:
        print(f"  - {line}")
    if a.show_prompt or a.prompt_only:
        print("\n----- prompt -----\n" + prompt.text + "\n------------------")
    if a.prompt_only:
        right = next((k for k, v in prompt.options.items() if v == truth.correct), "not in the table")
        print(f"Right answer: {right} ({truth.correct})" + (f". The run answered {logged}." if logged else ""))
        return

    from argo.models.ranker import MlxRanker

    ranker = MlxRanker(model, adapter_path=str(REPO / adapter) if adapter else None)
    with_notes = percent(ranker.score(prompt))
    without = percent(ranker.score(plain)) if lines else None
    print()
    for line in rows(request, prompt, with_notes, without, truth.correct):
        print(line)
    right = next((k for k, v in prompt.options.items() if v == truth.correct), None)
    print(f"\n> = the right answer ({truth.correct}" + ("" if right else ", not in the table") + ")")
    print(f"Tokens in the prompt: {len(ranker.encode(prompt.text))} (the limit is 1024)")
    if logged is not None:
        ours = prompt.options[max(with_notes, key=with_notes.get)]
        same = "the same" if ours == logged else f"NOT the same (here {ours}): another model or config?"
        print(f"The run answered {logged}. This rebuild gives {same}.")


if __name__ == "__main__":
    main()
