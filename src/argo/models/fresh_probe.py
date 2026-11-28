"""Pair-safe split and binary scoring for the independent fresh practice probe."""

from __future__ import annotations

import hashlib
import math
import random
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence

from argo.models.fresh_case_data import FreshPracticeCase, case_report


def split_pairs(cases: Sequence[FreshPracticeCase], seed: int = 271129,
                test_per_shape: int = 6) -> tuple[list[FreshPracticeCase], list[FreshPracticeCase]]:
    """Hold out whole no/yes pairs, stratified by the no-case rule shape."""
    pairs: dict[str, list[FreshPracticeCase]] = defaultdict(list)
    for case in cases:
        pairs[case.pair_id].append(case)
    by_shape: dict[str, list[str]] = defaultdict(list)
    for pair_id, pair in pairs.items():
        if len(pair) != 2 or {case.answer for case in pair} != {"yes", "no"}:
            raise ValueError(f"invalid pair {pair_id}")
        no_case = next(case for case in pair if case.answer == "no")
        by_shape[no_case.shape].append(pair_id)
    rng = random.Random(seed)
    test_ids: set[str] = set()
    for shape, ids in sorted(by_shape.items()):
        if len(ids) <= test_per_shape:
            raise ValueError(f"{shape}: too few pairs for held-out split")
        test_ids.update(rng.sample(sorted(ids), test_per_shape))
    train = [case for case in cases if case.pair_id not in test_ids]
    test = [case for case in cases if case.pair_id in test_ids]
    assert {case.pair_id for case in train}.isdisjoint({case.pair_id for case in test})
    return train, test


def evaluate(cases: Sequence[FreshPracticeCase], p_yes: Callable[[str], float]) -> tuple[dict, list[dict]]:
    rows = []
    for case in cases:
        probability = float(p_yes(case.prompt))
        if not math.isfinite(probability) or not 0 <= probability <= 1:
            raise ValueError(f"{case.case_id}: invalid P(yes)")
        predicted = "yes" if probability > 0.5 else "no"
        rows.append({
            "case_id": case.case_id,
            "pair_id": case.pair_id,
            "question": case.question,
            "shape": case.shape,
            "answer": case.answer,
            "predicted": predicted,
            "p_yes": round(probability, 6),
            "correct": predicted == case.answer,
        })
    by_answer = {}
    for answer in ("no", "yes"):
        group = [row for row in rows if row["answer"] == answer]
        by_answer[answer] = {"right": sum(row["correct"] for row in group), "n": len(group)}
    by_shape = {}
    for shape in sorted({row["shape"] for row in rows}):
        group = [row for row in rows if row["shape"] == shape]
        by_shape[shape] = {"right": sum(row["correct"] for row in group), "n": len(group)}
    pairs: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        pairs[row["pair_id"]].append(row)
    summary = {
        **case_report(list(cases)),
        "overall": {"right": sum(row["correct"] for row in rows), "n": len(rows)},
        "by_answer": by_answer,
        "by_shape": by_shape,
        "pairs_both_right": sum(len(group) == 2 and all(row["correct"] for row in group) for group in pairs.values()),
        "pairs_n": len(pairs),
    }
    return summary, rows


def fake_p_yes(prompt: str) -> float:
    """Deterministic dry-run scorer; has no label access and is not a model."""
    value = int.from_bytes(hashlib.sha256(prompt.encode()).digest()[:8], "big")
    return 0.2 + 0.6 * (value / (2**64 - 1))


class MlxYesNoScorer:
    """Read P(yes) against P(no) at the next token after Answer:."""

    def __init__(self, model: str, adapter: str | None = None) -> None:
        from argo.models.ranker import MlxRanker

        self.ranker = MlxRanker(model, adapter_path=adapter)
        self.yes_id = self.ranker.label_token_id("yes")
        self.no_id = self.ranker.label_token_id("no")

    def p_yes(self, prompt: str) -> float:
        logp = self.ranker._last_logits(self.ranker.encode(prompt))
        yes, no = logp[[self.yes_id, self.no_id]].tolist()
        return 1 / (1 + math.exp(no - yes))

    def max_tokens(self, cases: Sequence[FreshPracticeCase]) -> int:
        return max(len(self.ranker.encode(case.prompt)) + 2 for case in cases)

    def close(self) -> None:
        self.ranker.close()
