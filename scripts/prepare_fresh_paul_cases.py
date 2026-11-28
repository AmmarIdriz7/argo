"""Validate Paul's fresh Case JSONL and export mlx-lm chat training rows."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from argo.models.fresh_case_data import case_report, load_fresh_cases


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=Path("data/augmentation/fresh_paul_cases.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("runs/paul-fresh-practice/train.jsonl"))
    args = parser.parse_args()
    cases = load_fresh_cases(args.cases)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as file:
        for case in cases:
            file.write(json.dumps(case.example().chat()) + "\n")
    report = case_report(cases)
    args.out.with_suffix(".report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
