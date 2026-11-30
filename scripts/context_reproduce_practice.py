"""Reproduce the committed practice set locally; run only under guard.py."""

import json
from pathlib import Path

from argo.fresh.cases import read_cases
from argo.models.brain import LoraSettings, train_adapter

if __name__ == "__main__":
    cases = read_cases(Path("runs/fresh-practice-ext1-1/cases.jsonl"))
    assert len(cases) == 6000
    result = train_adapter(
        [c.example() for c in cases],
        Path("runs/paul-context-practice"),
        LoraSettings(model="/private/tmp/argo-qwen-model", seed=0),
    )
    print(json.dumps(result), flush=True)
