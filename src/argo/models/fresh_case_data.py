"""Validate paired fresh practice cases and export them for LoRA training.

This module has no dependency on the unfinished argo.fresh package or a model.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from argo.models.train import Example

QUESTIONS = {"q1", "q2"}
ANSWERS = {"yes", "no"}
NO_SHAPES = {
    "port_closed",
    "port_reopened",
    "customer_blocked",
    "age_limit",
    "scrubber",
    "distance_limit",
    "named_ship",
}
YES_SHAPES = {"other_ship", "rule_passed", "rule_ended", "ship_rule_on_q1", "other_fact"}
FUTURE_NAMES = ("Anatolia Steel", "Maghreb Milling", "Parana Grains", "Delta Fert", "Elbe Trader")


@dataclass(frozen=True)
class FreshPracticeCase:
    case_id: str
    question: str
    shape: str
    answer: str
    prompt: str
    pair_id: str
    source: str

    @classmethod
    def from_dict(cls, data: dict) -> FreshPracticeCase:
        required = set(cls.__dataclass_fields__)
        if set(data) != required or not all(isinstance(data[key], str) for key in required):
            raise ValueError("fresh case must have exactly seven string fields")
        case = cls(**data)
        expected_question = (
            "May we take this request? Answer yes or no."
            if case.question == "q1" else
            "Is this ship allowed for this request? Answer yes or no."
        )
        if case.question not in QUESTIONS or case.answer not in ANSWERS:
            raise ValueError(f"{case.case_id}: invalid question or answer")
        if case.shape not in (NO_SHAPES if case.answer == "no" else YES_SHAPES):
            raise ValueError(f"{case.case_id}: shape does not match answer")
        if not case.case_id or not case.pair_id or case.source != "paul":
            raise ValueError(f"{case.case_id}: missing id, pair, or source")
        if not case.prompt.endswith(expected_question):
            raise ValueError(f"{case.case_id}: prompt does not match question")
        if case.prompt.count("Request: ") != 1:
            raise ValueError(f"{case.case_id}: expected one request line")
        if case.question == "q2" and case.prompt.count("Ship: ") != 1:
            raise ValueError(f"{case.case_id}: expected one ship line")
        if any(name.casefold() in case.prompt.casefold() for name in FUTURE_NAMES):
            raise ValueError(f"{case.case_id}: real rule name in fictional practice")
        return case

    def example(self) -> Example:
        return Example(self.case_id, self.answer, self.prompt, kind=self.shape)


def load_fresh_cases(path: Path) -> list[FreshPracticeCase]:
    cases = [FreshPracticeCase.from_dict(json.loads(line)) for line in path.read_text().splitlines() if line.strip()]
    if not cases:
        raise ValueError("fresh case file is empty")
    if len({case.case_id for case in cases}) != len(cases):
        raise ValueError("fresh case ids must be unique")
    pairs: dict[str, list[FreshPracticeCase]] = defaultdict(list)
    for case in cases:
        pairs[case.pair_id].append(case)
    for pair_id, pair in pairs.items():
        if len(pair) != 2 or {case.answer for case in pair} != ANSWERS:
            raise ValueError(f"{pair_id}: pair must contain one yes and one no")
        if len({case.question for case in pair}) != 1:
            raise ValueError(f"{pair_id}: pair mixes Q1 and Q2")
        requests = {
            line for case in pair for line in case.prompt.splitlines() if line.startswith("Request: ")
        }
        if len(requests) != 1:
            raise ValueError(f"{pair_id}: pair changes the request")
        if pair[0].prompt == pair[1].prompt:
            raise ValueError(f"{pair_id}: pair has identical prompts")
    return cases


def case_report(cases: list[FreshPracticeCase]) -> dict:
    return {
        "cases": len(cases),
        "pairs": len({case.pair_id for case in cases}),
        "answers": dict(sorted(Counter(case.answer for case in cases).items())),
        "questions": dict(sorted(Counter(case.question for case in cases).items())),
        "shapes": dict(sorted(Counter(case.shape for case in cases).items())),
    }
