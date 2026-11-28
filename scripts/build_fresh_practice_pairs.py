"""Build fictional, paired Q1/Q2 practice cases for the fresh model.

The cases use the Case JSONL contract in docs/plans/fresh-build-design.md 1.5.
No world, stream, probe, or exam file is read.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter
from pathlib import Path

SHAPES = (
    "port_closed",
    "port_reopened",
    "customer_blocked",
    "age_limit",
    "scrubber",
    "distance_limit",
    "named_ship",
)
SEED = 271128
PER_SHAPE = 30
OUT = Path("data/augmentation/fresh_paul_cases.jsonl")


def card(kind: str, display: str, *notes: str) -> str:
    title = {"customer": "Customer card", "port": "Port card", "ship": "Ship card"}[kind]
    return f"{title}, {display}:\n" + "\n".join(f"- {note}" for note in notes)


def q1(request: str, cards: list[str]) -> str:
    return "\n\n".join([*cards, request, "May we take this request? Answer yes or no."])


def q2(request: str, ship: str, cards: list[str]) -> str:
    return "\n\n".join([*cards, request, ship, "Is this ship allowed for this request? Answer yes or no."])


def case(pair_id: str, arm: str, question: str, shape: str, answer: str, prompt: str) -> dict:
    return {
        "case_id": f"{pair_id}-{arm}",
        "question": question,
        "shape": shape,
        "answer": answer,
        "prompt": prompt,
        "pair_id": pair_id,
        "source": "paul",
    }


def make_pair(shape: str, index: int, rng: random.Random) -> list[dict]:
    # The fictitious names are unique to each pair, while the answer changes
    # within that pair. Names cannot serve as a shortcut to the answer.
    number = SHAPES.index(shape) * PER_SHAPE + index
    customer = f"Zavora Works {number:03d}"
    load = f"Zelora Haven {number:03d}"
    discharge = f"Zanora Bay {number:03d}"
    ship_name = f"Zevora Star {number:03d}"
    other_ship = f"Zevora Moon {number:03d}"
    commodity = rng.choice(("clay", "limestone", "wood pulp", "salt"))
    request = f"Request: {customer}, {commodity}, {load} to {discharge}"
    pair_id = f"paul-fresh-{shape}-{index:03d}"

    if shape == "port_closed":
        closed = card("port", load, f"1 Apr, news: Port rule for {load}: closed to commercial traffic.")
        open_port = card("port", load, f"1 Apr, news: Port rule for {load}: open to commercial traffic.")
        prompts = (q1(request, [closed]), q1(request, [open_port]))
        question, yes_shape = "q1", "other_fact"
    elif shape == "port_reopened":
        closed = f"1 Apr, news: Port rule for {load}: closed to commercial traffic."
        reopened = f"4 Apr, news: Port rule for {load}: reopened to commercial traffic."
        prompts = (
            q1(request, [card("port", load, closed)]),
            q1(request, [card("port", load, closed, reopened)]),
        )
        question, yes_shape = "q1", "rule_ended"
    elif shape == "customer_blocked":
        blocked = card("customer", customer, f"1 Apr, memo: Customer rule for {customer}: do not quote any cargo.")
        ship_restriction = card(
            "customer",
            customer,
            f"1 Apr, memo: Customer rule for {customer}: do not take ships fitted with a scrubber.",
        )
        prompts = (q1(request, [blocked]), q1(request, [ship_restriction]))
        question, yes_shape = "q1", "ship_rule_on_q1"
    elif shape == "age_limit":
        limit = rng.randint(8, 25)
        note = card(
            "customer",
            customer,
            f"1 Apr, handbook: Customer rule for {customer}: ships older than {limit} years are not accepted.",
        )
        def ship(age: int) -> str:
            comparison = "more than" if age > limit else "not more than"
            return (
                f"Ship: {ship_name}. Size Handysize. Age {age} years: {comparison} {limit} years. "
                "No scrubber. 1,200 nm away."
            )
        allowed_age = limit if index % 2 else limit - 1
        prompts = (q2(request, ship(limit + 1), [note]), q2(request, ship(allowed_age), [note]))
        question, yes_shape = "q2", "rule_passed"
    elif shape == "scrubber":
        note = card(
            "customer",
            customer,
            f"1 Apr, handbook: Customer rule for {customer}: do not take ships fitted with a scrubber.",
        )
        def ship(fitted: bool) -> str:
            scrubber = "Scrubber fitted." if fitted else "No scrubber."
            return f"Ship: {ship_name}. Size Handysize. Age 9 years. {scrubber} 1,200 nm away."
        prompts = (q2(request, ship(True), [note]), q2(request, ship(False), [note]))
        question, yes_shape = "q2", "rule_passed"
    elif shape == "distance_limit":
        limit = rng.randrange(2000, 7001, 250)
        note = f"1 Apr, note: House rule: do not ballast a ship more than {limit:,} nm to the load port."
        def ship(distance: int) -> str:
            comparison = "more than" if distance > limit else "not more than"
            return (
                f"Ship: {ship_name}. Size Handysize. Age 9 years. No scrubber. "
                f"{distance:,} nm away: {comparison} {limit:,} nm."
            )
        allowed_distance = limit if index % 2 else limit - 250
        prompts = (
            q2(request, ship(limit + 250), ["House rules:\n- " + note]),
            q2(request, ship(allowed_distance), ["House rules:\n- " + note]),
        )
        question, yes_shape = "q2", "rule_passed"
    else:
        note = card(
            "customer",
            customer,
            f"1 Apr, handbook: Customer rule for {customer}: do not take {ship_name}.",
        )
        def ship(name: str) -> str:
            return f"Ship: {name}. Size Handysize. Age 9 years. No scrubber. 1,200 nm away."
        prompts = (q2(request, ship(ship_name), [note]), q2(request, ship(other_ship), [note]))
        question, yes_shape = "q2", "other_ship"

    return [
        case(pair_id, "no", question, shape, "no", prompts[0]),
        case(pair_id, "yes", question, yes_shape, "yes", prompts[1]),
    ]


def build() -> tuple[list[dict], dict]:
    rng = random.Random(SEED)
    cases = [case for shape in SHAPES for i in range(1, PER_SHAPE + 1) for case in make_pair(shape, i, rng)]
    rng.shuffle(cases)
    by_pair: dict[str, list[dict]] = {}
    for item in cases:
        by_pair.setdefault(item["pair_id"], []).append(item)
    assert len(by_pair) == len(SHAPES) * PER_SHAPE
    assert all({x["answer"] for x in pair} == {"yes", "no"} and len(pair) == 2 for pair in by_pair.values())
    assert all(len({x["question"] for x in pair}) == 1 for pair in by_pair.values())
    assert all(len({x["prompt"] for x in pair}) == 2 for pair in by_pair.values())
    assert all(len({line for x in pair for line in x["prompt"].splitlines() if line.startswith("Request:")}) == 1
               for pair in by_pair.values())
    assert len({x["case_id"] for x in cases}) == len(cases)
    assert all(x["prompt"].endswith("Answer yes or no.") for x in cases)
    assert all("Zavora" in x["prompt"] and "Zelora" in x["prompt"] for x in cases)
    no_counts = Counter(x["shape"] for x in cases if x["answer"] == "no")
    assert all(no_counts[shape] == PER_SHAPE for shape in SHAPES)
    manifest = {
        "contract": "docs/plans/fresh-build-design.md 1.5 Case JSONL",
        "seed": SEED,
        "source": "fictional rules; no world or exam inputs",
        "pairs_per_shape": PER_SHAPE,
        "pairs": len(by_pair),
        "cases": len(cases),
        "answers": dict(Counter(x["answer"] for x in cases)),
        "no_shapes": dict(no_counts),
    }
    return cases, manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    cases, manifest = build()
    raw = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in cases).encode()
    manifest["sha256"] = hashlib.sha256(raw).hexdigest()
    meta = args.out.with_suffix(".manifest.json")
    metadata = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    if args.check:
        assert args.out.read_bytes() == raw
        assert meta.read_bytes() == metadata
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(raw)
        meta.write_bytes(metadata)
    print(f"{manifest['pairs']} pairs, {manifest['cases']} cases, sha256 {manifest['sha256']}")


if __name__ == "__main__":
    main()
