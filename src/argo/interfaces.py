"""The three seams between workstreams.

    Environment (simulator)  <->  runner (eval)  <->  System (context + model)
                                                         |
                                                 Prompt -> Ranker (model)

If your code satisfies one of these protocols, it plugs into everyone else's.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date
from typing import Protocol, runtime_checkable

from argo.schemas import (
    Day,
    Decision,
    Feedback,
    FleetSnapshot,
    HistoryRecord,
    Prompt,
    Request,
    World,
)


@runtime_checkable
class Environment(Protocol):
    """Built by the simulator workstream. The only door to the simulated company."""

    world: World
    handbook: str
    """The company rules that are written down on day one, as plain text."""

    def history(self) -> Iterable[HistoryRecord]:
        """Six months of past decisions, for fine-tuning."""
        ...

    def days(self) -> Iterable[Day]:
        """The eight-week learning stream, one day at a time, in order."""
        ...

    def feedback(self, decision: Decision) -> Feedback:
        """The operator accepts or overrules. Call once per stream request, after the system decided."""
        ...


@runtime_checkable
class System(Protocol):
    """One version in the comparison (simple rule, V1 ... V4c).

    The runner calls these in a fixed order: start once, then per day
    begin_day -> (decide -> learn) per request -> end_day, and end_week after
    the last day of each week.

    `decide` must have no side effects. The runner also calls it on probe
    requests that the system must not learn from.
    """

    name: str

    def start(self, world: World, handbook: str, history: Iterable[HistoryRecord]) -> None: ...

    def begin_day(self, day: Day) -> None:
        """New facts arrive: today's fleet table and news. Applied immediately."""
        ...

    def decide(self, request: Request, fleet: FleetSnapshot) -> Decision: ...

    def learn(self, request: Request, fleet: FleetSnapshot, feedback: Feedback) -> None:
        """Called after every stream decision. Store it, route it, or ignore it."""
        ...

    def end_day(self, day: date) -> None:
        """Same-day consolidation: clear rules go into context here."""
        ...

    def end_week(self, week: int) -> None:
        """Weekly retraining with replay happens here."""
        ...


@runtime_checkable
class Ranker(Protocol):
    """Built by the models workstream. Turns a prompt into an ordering of its option labels."""

    name: str

    def rank(self, prompt: Prompt) -> list[str]:
        """Option labels, best first. Every label in prompt.options appears exactly once."""
        ...
