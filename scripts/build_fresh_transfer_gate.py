"""Build an untouched fictional wording-transfer check for the fresh probe.

This set uses different fictional names and rule sentences from the practice
generator. It reads no Argo world files and is never included in training.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter
from pathlib import Path

SHAPES = (
    "port_closed", "port_reopened", "customer_blocked", "age_limit",
    "scrubber", "distance_limit", "named_ship",
)
SEED = 271130
PER_SHAPE = 20
OUT = Path("data/augmentation/fresh_transfer_gate.jsonl")


def card(kind: str, name: str, *notes: str) -> str:
    title = {"customer": "Customer card", "port": "Port card"}[kind]
    return f"{title}, {name}:\n" + "\n".join(f"- {note}" for note in notes)


def prompt(question: str, request: str, cards: list[str], ship: str = "") -> str:
    ending = (
        "May we take this request? Answer yes or no." if question == "q1"
        else "Is this ship allowed for this request? Answer yes or no."
    )
    return "\n\n".join([*cards, request, *([ship] if ship else []), ending])


def pair(shape: str, i: int, rng: random.Random) -> list[dict]:
    number = SHAPES.index(shape) * PER_SHAPE + i
    customer = f"Qadara Trading {number:03d}"
    load = f"Qelora Pier {number:03d}"
    discharge = f"Qanora Quay {number:03d}"
    vessel = f"Qenora Wave {number:03d}"
    other = f"Qenora Dawn {number:03d}"
    cargo = rng.choice(("kaolin", "feldspar", "paper rolls", "potash"))
    request = f"Request: {customer}, {cargo}, {load} to {discharge}"
    pid = f"paul-transfer-{shape}-{i:03d}"
    alternate = i % 2 == 0

    if shape == "port_closed":
        closed = (f"Port rule for {load}: cargo calls have been suspended by the harbor authority."
                  if alternate else f"Port rule for {load}: no loading or discharge is permitted.")
        open_port = f"Port rule for {load}: cargo calls are operating normally."
        prompts = (
            prompt("q1", request, [card("port", load, "1 Jun, news: " + closed)]),
            prompt("q1", request, [card("port", load, "1 Jun, news: " + open_port)]),
        )
        question, yes_shape = "q1", "other_fact"
    elif shape == "port_reopened":
        closed = f"1 Jun, news: Port rule for {load}: cargo calls have been suspended."
        reopened = (f"5 Jun, news: Port rule for {load}: the suspension has ended and calls may resume."
                    if alternate else f"5 Jun, news: Port rule for {load}: port reopened for cargo.")
        prompts = (
            prompt("q1", request, [card("port", load, closed)]),
            prompt("q1", request, [card("port", load, closed, reopened)]),
        )
        question, yes_shape = "q1", "rule_ended"
    elif shape == "customer_blocked":
        blocked = f"1 Jun, memo: Customer rule for {customer}: place all new cargo orders on the no-quote list."
        ship_only = f"1 Jun, memo: Customer rule for {customer}: vessels with scrubbers cannot be nominated."
        prompts = (
            prompt("q1", request, [card("customer", customer, blocked)]),
            prompt("q1", request, [card("customer", customer, ship_only)]),
        )
        question, yes_shape = "q1", "ship_rule_on_q1"
    elif shape == "age_limit":
        limit = rng.randint(9, 22)
        rule = (f"Customer rule for {customer}: maximum vessel age is {limit} years."
                if alternate else f"Customer rule for {customer}: ships must be no more than {limit} years old.")
        note = card("customer", customer, "1 Jun, handbook: " + rule)
        def ship(age: int) -> str:
            comparison = "more than" if age > limit else "not more than"
            return (f"Ship: {vessel}. Size Supramax. Age {age} years: {comparison} {limit} years. "
                    "No scrubber. 1,350 nm away.")
        prompts = (prompt("q2", request, [note], ship(limit + 1)),
                   prompt("q2", request, [note], ship(limit)))
        question, yes_shape = "q2", "rule_passed"
    elif shape == "scrubber":
        rule = (f"Customer rule for {customer}: vessels with exhaust-gas scrubbers are excluded."
                if alternate else f"Customer rule for {customer}: a fitted scrubber disqualifies a ship.")
        note = card("customer", customer, "1 Jun, handbook: " + rule)
        def ship(fitted: bool) -> str:
            return (f"Ship: {vessel}. Size Supramax. Age 8 years. "
                    f"{'Scrubber fitted.' if fitted else 'No scrubber.'} 1,350 nm away.")
        prompts = (prompt("q2", request, [note], ship(True)),
                   prompt("q2", request, [note], ship(False)))
        question, yes_shape = "q2", "rule_passed"
    elif shape == "distance_limit":
        limit = rng.randrange(2400, 6001, 200)
        rule = (f"House rule: maximum permitted ballast leg to loading is {limit:,} nm."
                if alternate else f"House rule: do not exceed {limit:,} nautical miles of ballast.")
        note = "House rules:\n- 1 Jun, note: " + rule
        def ship(distance: int) -> str:
            comparison = "more than" if distance > limit else "not more than"
            return (f"Ship: {vessel}. Size Supramax. Age 8 years. No scrubber. "
                    f"{distance:,} nm away: {comparison} {limit:,} nm.")
        prompts = (prompt("q2", request, [note], ship(limit + 200)),
                   prompt("q2", request, [note], ship(limit)))
        question, yes_shape = "q2", "rule_passed"
    else:
        rule = (f"Customer rule for {customer}: do not nominate {vessel}."
                if alternate else f"Customer rule for {customer}: voyage offers on {vessel} are refused.")
        note = card("customer", customer, "1 Jun, handbook: " + rule)
        def ship(name: str) -> str:
            return f"Ship: {name}. Size Supramax. Age 8 years. No scrubber. 1,350 nm away."
        prompts = (prompt("q2", request, [note], ship(vessel)),
                   prompt("q2", request, [note], ship(other)))
        question, yes_shape = "q2", "other_ship"

    return [
        {"case_id": pid + "-no", "question": question, "shape": shape, "answer": "no",
         "prompt": prompts[0], "pair_id": pid, "source": "paul"},
        {"case_id": pid + "-yes", "question": question, "shape": yes_shape, "answer": "yes",
         "prompt": prompts[1], "pair_id": pid, "source": "paul"},
    ]


def build() -> tuple[bytes, bytes]:
    rng = random.Random(SEED)
    cases = [item for shape in SHAPES for i in range(1, PER_SHAPE + 1) for item in pair(shape, i, rng)]
    rng.shuffle(cases)
    raw = "".join(json.dumps(item) + "\n" for item in cases).encode()
    manifest = {
        "purpose": "untouched wording-transfer check; never train on this file",
        "seed": SEED,
        "pairs_per_shape": PER_SHAPE,
        "pairs": PER_SHAPE * len(SHAPES),
        "cases": len(cases),
        "answers": dict(Counter(item["answer"] for item in cases)),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    return raw, (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw, meta = build()
    metadata_path = args.out.with_suffix(".manifest.json")
    if args.check:
        assert args.out.read_bytes() == raw and metadata_path.read_bytes() == meta
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(raw)
        metadata_path.write_bytes(meta)
    print(json.loads(meta)["sha256"])


if __name__ == "__main__":
    main()
