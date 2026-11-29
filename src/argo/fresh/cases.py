"""The shared case types (build design 1.4).

A case is one training or test line: a prompt and its right answer. Practice, weekly training, solution 2 and
the scripts all use these small types, so they live here.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from argo.fresh.cards import CardView
from argo.fresh.facts import RequestView, ShipFacts

if TYPE_CHECKING:
    from argo.models.train import Example


@dataclass(frozen=True)
class Case:
    case_id: str  # "<group_id>-q1", "<group_id>-q2-<i>", "<group_id>-file-<i>", "<group_id>-s2"
    question: str  # "q1" | "q2" | "file" | "s2"
    shape: str  # a practice shape name, "history", "open_book", "real", "other_customer"
    answer: str  # "yes" | "no"; for "s2" the full text of the answer lines
    prompt: str
    pair_id: str = ""  # the same request and ship with the rule and with a near miss
    source: str = "madeup"  # "madeup" | "history" | "paul" | "weekly"
    card: str = ""  # weekly cases: the changed card key
    week: int = 0  # weekly cases
    open_p_yes: float | None = None  # weekly open-book cases: the model's P(yes) with the card on the table
    limit: tuple[float, str] | None = None  # made-up limit cases: (value, unit), for the wall test

    def example(self) -> Example:
        """The training example: the prompt as the user message, "Answer: <answer>" as the reply."""
        from argo.models.train import Example

        return Example(self.case_id, self.answer, self.prompt, kind=self.shape)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["limit"] = list(self.limit) if self.limit is not None else None
        return d

    @classmethod
    def from_dict(cls, d: dict) -> Case:
        limit = d.get("limit")
        return cls(**{**d, "limit": (float(limit[0]), str(limit[1])) if limit is not None else None})


@dataclass(frozen=True)
class MadeUpShip:
    facts: ShipFacts
    card: CardView | None
    allowed: bool
    shape: str  # the shape that decides this ship ("" when nothing applies)


@dataclass(frozen=True)
class MadeUpRequest:
    group_id: str  # "P1-000123"
    view: RequestView
    customer_card: CardView | None
    port_cards: tuple[CardView, ...]
    house_card: CardView | None
    may_take: bool  # the truth of Q1
    q1_shape: str
    ships: tuple[MadeUpShip, ...]  # in a made-up money order (for solution 2)


def write_cases(path: Path, cases: Sequence[Case]) -> None:
    """One case per line, as JSON."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(c.to_dict()) + "\n" for c in cases))


def read_cases(path: Path) -> list[Case]:
    """The cases of a file. An empty list when the file is missing."""
    path = Path(path)
    if not path.exists():
        return []
    return [Case.from_dict(json.loads(line)) for line in path.read_text().splitlines() if line.strip()]
