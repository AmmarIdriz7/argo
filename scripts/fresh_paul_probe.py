"""Exploratory before/after LoRA probe on pair-held-out fictional Q1/Q2 cases.

Run the real model under scripts/guard.py; --fake checks the pipeline only.
This measures rule-reading transfer within the synthetic templates, not Argo
stream delta accuracy or safe accuracy.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from argo.models.brain import LoraSettings, free_model, train_adapter
from argo.models.fresh_case_data import load_fresh_cases
from argo.models.fresh_probe import MlxYesNoScorer, evaluate, fake_p_yes, split_pairs


def write_result(run_dir: Path, name: str, summary: dict, rows: list[dict]) -> None:
    (run_dir / f"{name}.json").write_text(json.dumps(summary, indent=2) + "\n")
    with (run_dir / f"{name}.jsonl").open("w") as file:
        for row in rows:
            file.write(json.dumps(row) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=Path("data/augmentation/fresh_paul_cases.jsonl"))
    parser.add_argument("--run-dir", type=Path, default=Path("runs/paul-fresh-probe"))
    parser.add_argument("--model", default="mlx-community/Qwen2.5-3B-Instruct-4bit")
    parser.add_argument("--train", action="store_true", help="train a LoRA adapter after the base-model score")
    parser.add_argument("--fake", action="store_true", help="dry run with a deterministic non-model scorer")
    parser.add_argument("--score-only", action="store_true", help="score every case in --cases without splitting or training")
    parser.add_argument("--adapter", help="adapter directory for --score-only")
    parser.add_argument("--seed", type=int, default=271129)
    args = parser.parse_args()
    if (args.fake and args.train) or (args.score_only and args.train):
        parser.error("--fake/--score-only cannot train")
    args.run_dir.mkdir(parents=True, exist_ok=True)
    cases = load_fresh_cases(args.cases)
    if args.score_only:
        if args.fake:
            summary, rows = evaluate(cases, fake_p_yes)
            summary["scorer"] = "deterministic fake; no model"
        else:
            scorer = MlxYesNoScorer(args.model, args.adapter)
            try:
                summary, rows = evaluate(cases, scorer.p_yes)
                summary["scorer"] = args.model + ("+" + args.adapter if args.adapter else "")
            finally:
                scorer.close()
                free_model()
        write_result(args.run_dir, "score", summary, rows)
        print(json.dumps(summary["by_answer"]))
        return
    train, test = split_pairs(cases, seed=args.seed)
    split = {
        "seed": args.seed,
        "train_cases": len(train),
        "test_cases": len(test),
        "train_pair_ids": sorted({case.pair_id for case in train}),
        "test_pair_ids": sorted({case.pair_id for case in test}),
        "note": "Exploratory synthetic template holdout; not the Argo stream or the sealed exam.",
    }
    (args.run_dir / "split.json").write_text(json.dumps(split, indent=2) + "\n")
    if args.fake:
        summary, rows = evaluate(test, fake_p_yes)
        summary["scorer"] = "deterministic fake; no model or training"
        write_result(args.run_dir, "fake", summary, rows)
        print(json.dumps(summary["overall"]))
        return

    scorer = MlxYesNoScorer(args.model)
    try:
        max_tokens = scorer.max_tokens(cases)
        if max_tokens > 1024:
            raise ValueError(f"training line could exceed 1024 tokens: {max_tokens}")
        summary, rows = evaluate(test, scorer.p_yes)
        summary["scorer"] = args.model
        summary["max_prompt_tokens_plus_answer"] = max_tokens
        write_result(args.run_dir, "base", summary, rows)
    finally:
        scorer.close()
        free_model()
    print("base", json.dumps(summary["by_answer"]))
    if not args.train:
        return

    settings = LoraSettings(model=args.model, seed=args.seed)
    work = args.run_dir / "train"
    work.mkdir(parents=True, exist_ok=True)
    result = train_adapter([case.example() for case in train], work, settings, epochs=1.0)
    adapter = result["adapter"]
    scorer = MlxYesNoScorer(args.model, adapter)
    try:
        summary, rows = evaluate(test, scorer.p_yes)
        summary["scorer"] = args.model + "+" + adapter
        summary["train_cases"] = len(train)
        write_result(args.run_dir, "trained", summary, rows)
    finally:
        scorer.close()
        free_model()
    print("trained", json.dumps(summary["by_answer"]))


if __name__ == "__main__":
    main()
