"""The watching night, the two steps without a model (docs/plans/night-28nov-watching.md, sections 3 and 4).

    .venv/bin/python scripts/watch_build.py worlds --train 30001-30040 --test 30101-30110
    .venv/bin/python scripts/watch_build.py cases --train 30001-30040 --test 30101-30110 --out runs/watch-night/cases

worlds: makes the new worlds with sim-ext/generate_course.py into data/worlds/watch-<seed> (same company, ships and
rules as ext-1; options --parana-boost 30 --silent-scrubber). A world that exists is skipped.

cases: builds the case files (argo.eval.watch):
    train_seq.jsonl  the training cases in their order: half yes, half no, the no half in thirds
    dev.jsonl        unseen September cases of the training worlds, for the validation loss
    test.jsonl       the fixed main test from the test worlds (150 yes, 150 hard yes, 100 per reason)
    heldout.jsonl    every case of the two held-out ships in the test worlds
    f_new.jsonl      run F: Parana cases after 8 Oct from the test weeks of the training worlds
    f_test.jsonl     run F: its test, from the test weeks of the test worlds
    counts.json      what is in each file, and what was left out and why
Exit 3 when the held-out ships have fewer than 20 age cases: make more test worlds and run it again.
No model is loaded here.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from argo.config import REPO
from argo.eval import watch as W
from argo.sim.course import Course

WORLDS = REPO / "data" / "worlds"
GENERATOR = REPO / "sim-ext" / "generate_course.py"
OPTIONS = ["--parana-boost", "30", "--silent-scrubber"]
LABEL_FILES = ("history/train_labels.jsonl", "history/dev_labels.jsonl", "stream/stream_labels.jsonl")
N_MAX = 9000
MIN_HELD_OUT_AGE = 20


def seeds(spec: str) -> list[int]:
    """ "30001-30040" or "30001,30005" -> the list of seeds."""
    out: list[int] = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def world_dir(seed: int) -> Path:
    return WORLDS / f"watch-{seed}"


def make_worlds(all_seeds: list[int]) -> int:
    made = 0
    for s in all_seeds:
        out = world_dir(s)
        if (out / "manifest.json").exists():
            continue
        cmd = [sys.executable, str(GENERATOR), "--out", str(out), "--seed", str(s), *OPTIONS]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
        made += 1
    print(f"watch_build worlds: {made} made, {len(all_seeds) - made} were there already", flush=True)
    return 0


def load(seed: int) -> tuple[Course, dict]:
    d = world_dir(seed)
    return Course.from_world(d), W.read_labels(d, *LABEL_FILES)


def mix_of(cases: list[W.Case], wanted: dict[str, int], seed: int) -> list[W.Case]:
    import random

    rng = random.Random(seed)
    out: list[W.Case] = []
    for kind, n in wanted.items():
        pool = [c for c in cases if c.target == kind]
        out += rng.sample(pool, min(n, len(pool)))
    rng.shuffle(out)
    return out


def build_cases(train: list[int], test: list[int], out: Path, n_max: int = N_MAX) -> int:
    out.mkdir(parents=True, exist_ok=True)
    skipped: Counter = Counter()
    hist_train, hist_dev, f_pool, test_pool, f_test_pool = [], [], [], [], []
    for s in train:
        course, labels = load(s)
        for split, bucket in (("train", hist_train), ("dev", hist_dev)):
            cases, why = W.world_cases(course, labels, f"watch-{s}", split)
            bucket += cases
            skipped += why
        f_pool += W.stream_cases(course, labels, f"watch-{s}")
    for s in test:
        course, labels = load(s)
        for split in ("train", "dev"):
            cases, why = W.world_cases(course, labels, f"watch-{s}", split)
            test_pool += cases
            skipped += why
        f_test_pool += W.stream_cases(course, labels, f"watch-{s}")

    train_seq = W.balanced(W.without_held_out(hist_train), n_max, seed=1)
    dev = mix_of(W.without_held_out(hist_dev), {"yes": 120, "distance": 60, "age": 60, "closed": 60}, seed=2)
    test_main = W.test_set(W.without_held_out(test_pool), seed=3)
    heldout = W.held_out_set(W.held_out(test_pool), seed=5)
    after = [c for c in f_pool if c.received >= W.PARANA_RULE_FROM.isoformat() and c.customer == W.PARANA]
    f_new = W.without_held_out(c for c in after if c.target == W.NEW_REASON or (c.target == "yes" and not c.scrubber))
    f_test = W.f_sets(W.without_held_out(f_test_pool), seed=4)

    files = {"train_seq": train_seq, "dev": dev, "test": test_main, "heldout": heldout, "f_new": f_new,
             "f_test": f_test}  # fmt: skip
    for name, cases in files.items():
        W.write_cases(out / f"{name}.jsonl", cases)
    held_age = sum(1 for c in heldout if c.target == "age")
    info = {
        "made": W.now(), "train_worlds": train, "test_worlds": test, "held_out_ships": list(W.HELD_OUT_SHIPS),
        "pool": {"history_train": W.counts(hist_train), "test_worlds": W.counts(test_pool)},
        "files": {name: W.counts(cases) for name, cases in files.items()},
        "held_out_age_cases": held_age, "skipped": dict(sorted(skipped.items())),
        "in_training_but_held_out": sum(1 for c in train_seq + dev + test_main if c.ship in W.HELD_OUT_SHIPS),
    }  # fmt: skip
    (out / "counts.json").write_text(json.dumps(info, indent=1) + "\n")
    print(json.dumps({k: v["by_target"] for k, v in info["files"].items()}), flush=True)
    print(f"watch_build cases: held-out ships have {held_age} age cases in the test worlds", flush=True)
    if info["in_training_but_held_out"]:
        print("watch_build cases: a held-out ship is in a training or main test file. Stopped.", file=sys.stderr)
        return 2
    return 0 if held_age >= MIN_HELD_OUT_AGE else 3


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["worlds", "cases"])
    ap.add_argument("--train", default="30001-30040")
    ap.add_argument("--test", default="30101-30110")
    ap.add_argument("--out", type=Path, default=REPO / "runs" / "watch-night" / "cases")
    ap.add_argument("--n-max", type=int, default=N_MAX, help="at most this many training cases")
    a = ap.parse_args(argv)
    train, test = seeds(a.train), seeds(a.test)
    if set(train) & set(test):
        print("watch_build: a seed is both a training and a test world. Stopped.", file=sys.stderr)
        return 2
    if a.what == "worlds":
        return make_worlds(train + test)
    return build_cases(train, test, a.out, a.n_max)


if __name__ == "__main__":
    sys.exit(main())
