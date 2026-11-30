"""Stream-watch, a side test (docs/plans/stream-watch.md): is the age limit learned as a limit when the old emails
show ships of every age?

In the watching night every ship has one fixed age, and no training ship is older than 17. So the age rule was only
ever seen at 16 and 17, and no run refused a 20-year-old ship for Anatolia. Here the same 5,886 training cases get
other ages, as if the company had ships from 3 to 30 years. The answers stay what the office's rule says:

  * Anatolia, refused for its age:  a new age from 16 to 30 (still refused);
  * Anatolia, any other case:       a new age from 3 to 15 (the age must not become a second reason);
  * every other customer:           a new age from 3 to 30 (the age does not matter for them).

    .venv/bin/python scripts/sw_ages.py cases
    .venv/bin/python scripts/guard.py --name sw-ages-probe --lock runs/stream-watch/model.lock -- \
        .venv/bin/python scripts/sw_ages.py probe --adapters base=runs/stream-watch/base/ckpt/final,ages=...

cases: writes runs/stream-watch/ages/train_seq.jsonl (no model). probe: the watching night's age probe
(scripts/watch_probe.py: 20 real test cases per value, the ship 2,500 nm away, the date 12 August), with ages up to
30. Writes results/stream-watch/ages_probe.json. With --ages and --file the same probe asks other ages (the second
probe asks ages that no training case shows: 1, 2 and 31 to 50).
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from argo.config import REPO
from argo.eval import watch as W

MODEL = "mlx-community/Qwen2.5-3B-Instruct-4bit"
CASES = REPO / "runs" / "watch-night" / "cases"
OUT = REPO / "runs" / "stream-watch" / "ages"
AGES = (10, 12, 14, 15, 16, 17, 18, 19, 20, 22, 25, 28, 30)
PER_VALUE = 20
LIMIT = 15


def new_age(c: W.Case, rng: random.Random) -> int:
    if c.customer == W.ANATOLIA:
        return rng.randint(LIMIT + 1, 30) if c.target == "age" else rng.randint(3, LIMIT)
    return rng.randint(3, 30)


def with_ages(cases: list[W.Case], seed: int) -> list[W.Case]:
    """The same cases with other ages (see the module text). The hard-yes tag is worked out again."""
    rng = random.Random(seed)
    out = []
    for c in cases:
        age = new_age(c, rng)
        hard = W.hard_tag(c.customer, age, c.ballast_nm, c.ports, date.fromisoformat(c.received)) if c.target == "yes" else ""
        out.append(W.Case.from_dict({**c.to_dict(), "age": age, "hard": hard}))
    return out


def build(seed: int) -> int:
    cases = with_ages(W.read_cases(CASES / "train_seq.jsonl"), seed)
    W.write_cases(OUT / "train_seq.jsonl", cases)
    refused = Counter(c.age for c in cases if c.target == "age")
    info = {"made": W.now(), "seed": seed, "n": len(cases), "by_target": dict(Counter(c.target for c in cases)),
            "age_refusals_per_age": dict(sorted(refused.items())),
            "anatolia_allowed_ages": dict(sorted(Counter(c.age for c in cases if c.customer == W.ANATOLIA and c.target == "yes").items())),
            "other_customers_over_15": sum(1 for c in cases if c.customer != W.ANATOLIA and c.age > LIMIT)}  # fmt: skip
    (OUT / "counts.json").write_text(json.dumps(info, indent=1) + "\n")
    print(json.dumps(info), flush=True)
    return 0


def probe(adapters: str, out: Path, ages: tuple[int, ...] = AGES, file: str = "ages_probe.json") -> int:
    from argo.models.mlx_safe import apply_limits

    apply_limits()
    from argo.fresh.questions import NO, YES, MlxScoreModel
    from argo.models.brain import free_model

    pool = W.read_cases(CASES / "test.jsonl") + W.read_cases(CASES / "heldout.jsonl")
    groups = {"Anatolia Steel": [c for c in pool if c.customer == W.ANATOLIA][:PER_VALUE],
              "other customers": [c for c in pool if c.customer != W.ANATOLIA and W.ISKENDERUN not in c.ports][:PER_VALUE]}  # fmt: skip
    result: dict = {"made": W.now(), "per_value": PER_VALUE, "ages": list(ages), "adapters": {}}
    for spec in adapters.split(","):
        name, _, folder = spec.partition("=")
        if not Path(folder).exists():
            print(f"sw_ages: {folder} is missing, {name} skipped", flush=True)
            continue
        model = MlxScoreModel(MODEL, folder)
        try:
            cells = {}
            for group, base in groups.items():
                for age in ages:
                    no = 0
                    for c in base:
                        case = W.Case.from_dict({**c.to_dict(), "age": age, "ballast_nm": 2500, "received": "2026-08-12",
                                                 "hard": ""})  # fmt: skip
                        no += model.p_first(W.render(case, "W"), "", YES, NO) < 0.5
                    cells[f"{group}|{age}"] = {"group": group, "age": age, "no": no, "n": len(base),
                                               "right_is_no": group == "Anatolia Steel" and age > LIMIT}  # fmt: skip
            result["adapters"][name] = {"folder": folder, "cells": list(cells.values())}
            line = " ".join(f"{a}:{cells[f'Anatolia Steel|{a}']['no']}" for a in ages)
            other = sum(cells[f"other customers|{a}"]["no"] for a in ages)
            print(f"sw_ages: {name}: Anatolia, refused of {PER_VALUE} per age: {line} | other customers refused: "
                  f"{other} of {PER_VALUE * len(ages)}", flush=True)  # fmt: skip
        finally:
            model.close()
            del model
            free_model()
    out.mkdir(parents=True, exist_ok=True)
    (out / file).write_text(json.dumps(result, indent=1) + "\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["cases", "probe"])
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--adapters", default="", help="probe: name=folder,name=folder")
    ap.add_argument("--out", type=Path, default=REPO / "results" / "stream-watch")
    ap.add_argument("--ages", default="", help="probe: other ages than the usual ones, as 31,35,40")
    ap.add_argument("--file", default="ages_probe.json", help="probe: the name of the result file in --out")
    a = ap.parse_args(argv)
    if a.what == "cases":
        return build(a.seed)
    ages = tuple(int(x) for x in a.ages.split(",") if x.strip()) or AGES
    return probe(a.adapters, a.out, ages, a.file)


if __name__ == "__main__":
    sys.exit(main())
