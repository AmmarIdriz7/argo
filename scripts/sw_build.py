"""Stream-watch, the step without a model (docs/plans/stream-watch.md): builds every case file.

    .venv/bin/python scripts/sw_build.py --train 30001-30040 --test 30101-30110 --out runs/stream-watch/cases

The worlds are the watching night's (scripts/watch_build.py worlds). The look world ext-1 is read for the
email-level test; the check world and the sealed exam world are never touched. Files:

    pool.jsonl         every case of the 8 test weeks of the training worlds (held-out ships left out)
    stream_test.jsonl  the fixed test of the test weeks, from the test worlds: some cases per group, spread over weeks
    look_cases.jsonl   the cases of the look world's own test weeks (the "one desk" runs train on them)
    look_mails.jsonl   the look world's 331 test emails, each with its table, for the email-level test
    pool_mails.jsonl   the test emails of the first --mail-worlds training worlds, each with its table
    counts.json        what is in each file, per week, and what was left out and why

No model is loaded here.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from argo.config import REPO
from argo.eval import fresh_eval as fe
from argo.eval import streamwatch as S
from argo.eval import watch as W
from argo.sim.course import Course

WORLDS = REPO / "data" / "worlds"
LOOK = WORLDS / "ext-1"
STREAM_LABELS = "stream/stream_labels.jsonl"
QUOTA = {  # the fixed test of the test weeks: cases per group
    "distance": 60, "age": 60, "closed": 80, "scrubber": 80, "blocked": 80,
    "parana_ok": 80, "scrubber_other": 50, "alex_reopened": 60, "deltafert_before": 40,
    "anatolia_young": 40, "iskenderun_open": 30, "old_other": 40, "near_distance": 40, "plain": 100,
}  # fmt: skip


def seeds(spec: str) -> list[int]:
    out: list[int] = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def check_events(world_dir: Path) -> None:
    """The dates in argo.eval.streamwatch must be this world's dates."""
    ev = json.loads((world_dir / "world/events.json").read_text())
    for key, want in S.EVENTS.items():
        got = tuple(ev[key]) if isinstance(ev[key], list) else ev[key]
        if got != want:
            raise ValueError(f"{world_dir.name}: event {key} is {got}, expected {want}")


def load(world_dir: Path) -> tuple[Course, dict]:
    check_events(world_dir)
    return Course.from_world(world_dir), W.read_labels(world_dir, STREAM_LABELS)


def per_week(cases: list[W.Case]) -> dict:
    out: dict[int, Counter] = defaultdict(Counter)
    for c in cases:
        out[S.week_of(c.received)][S.group_of(c)] += 1
    return {str(wk): dict(sorted(out[wk].items())) for wk in sorted(out)}


def look_meta(course, request_id: str) -> dict:
    """How the main night counts this email (argo.eval.fresh_eval): counted or left out, and the rule kind."""
    return {"counted": not fe.rule_is_out(course, request_id), "delta": fe.is_delta(course, request_id),
            "kind": fe.rule_kind(course, request_id), "reopened": fe.is_reopened(course, request_id)}  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--train", default="30001-30040")
    ap.add_argument("--test", default="30101-30110")
    ap.add_argument("--mail-worlds", type=int, default=10, help="training worlds whose emails go into pool_mails")
    ap.add_argument("--mails-only", action="store_true", help="write only pool_mails.jsonl")
    ap.add_argument("--out", type=Path, default=REPO / "runs" / "stream-watch" / "cases")
    a = ap.parse_args(argv)
    train, test = seeds(a.train), seeds(a.test)
    if set(train) & set(test):
        print("sw_build: a seed is both a training and a test world. Stopped.", file=sys.stderr)
        return 2
    a.out.mkdir(parents=True, exist_ok=True)
    skipped: Counter = Counter()

    if a.mails_only:  # only the training worlds' emails (the "corrections first" runs); the other files stay
        rows = []
        for s in train[: a.mail_worlds]:
            world = f"watch-{s}"
            course, labels = load(WORLDS / world)
            rows += [S.mail_row(world, req, labels[course.hidden_id(req.request_id)]) for req in course.requests("stream")]
        S.write_rows(a.out / "pool_mails.jsonl", rows)
        print(f"sw_build: pool_mails.jsonl has {len(rows)} emails of {min(a.mail_worlds, len(train))} worlds", flush=True)
        return 0

    pool: list[W.Case] = []
    pool_mails: list[dict] = []
    for i, s in enumerate(train):
        world = f"watch-{s}"
        course, labels = load(WORLDS / world)
        cases, why = S.stream_cases(course, labels, world)
        pool += cases
        skipped += why
        if i < a.mail_worlds:
            for req in course.requests("stream"):
                pool_mails.append(S.mail_row(world, req, labels[course.hidden_id(req.request_id)]))
    pool = W.without_held_out(pool)

    test_pool: list[W.Case] = []
    for s in test:
        world = f"watch-{s}"
        course, labels = load(WORLDS / world)
        test_pool += S.stream_cases(course, labels, world)[0]
    test_pool = W.without_held_out(test_pool)
    stream_test = S.stream_test(test_pool, QUOTA, seed=11)

    course, labels = load(LOOK)
    look_cases = W.without_held_out(S.stream_cases(course, labels, "ext-1")[0])
    look_mails = [S.mail_row("ext-1", req, labels[course.hidden_id(req.request_id)],
                             **look_meta(course, req.request_id)) for req in course.requests("stream")]  # fmt: skip

    files = {"pool": pool, "stream_test": stream_test, "look_cases": look_cases}
    for name, cases in files.items():
        W.write_cases(a.out / f"{name}.jsonl", cases)
    S.write_rows(a.out / "look_mails.jsonl", look_mails)
    S.write_rows(a.out / "pool_mails.jsonl", pool_mails)

    counted = [m for m in look_mails if m["counted"]]
    look = S.mail_scores([m | {"choice": m["calculator"]} for m in look_mails])
    info = {
        "made": W.now(), "train_worlds": train, "test_worlds": test, "held_out_ships": list(W.HELD_OUT_SHIPS),
        "files": {name: S.mix_counts(cases) | {"per_week": per_week(cases)} for name, cases in files.items()},
        "test_pool": S.mix_counts(test_pool),
        "pool_worlds_per_week_no": {
            str(wk): dict(sorted(Counter(c.target for c in pool if S.week_of(c.received) == wk and c.target != "yes").items()))
            for wk in range(1, S.WEEKS + 1)},
        "look_mails": {"n": len(look_mails), "counted": len(counted),
                       "automatic_counted": sum(1 for m in counted if m["automatic"]),
                       "calculator": look},
        "pool_mails": {"n": len(pool_mails), "worlds": min(a.mail_worlds, len(train))},
        "skipped": dict(sorted(skipped.items())),
    }  # fmt: skip
    (a.out / "counts.json").write_text(json.dumps(info, indent=1) + "\n")
    print(json.dumps({k: v["n"] for k, v in info["files"].items()}), flush=True)
    print("look world, the calculator:", json.dumps(look), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
