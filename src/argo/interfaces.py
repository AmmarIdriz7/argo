"""The seams between the parts.

    data door (argo.sim)  <->  harness (argo.eval)  <->  System (context + model)
                                                             |
                                                     Prompt -> Ranker (model)

Systems only ever receive public types from argo.schemas.
"""

from __future__ import annotations

from datetime import date
from typing import Protocol, runtime_checkable

from argo.schemas import Day, Decision, Document, Feedback, HistoryRecord, NewsItem, Prompt, Request


@runtime_checkable
class System(Protocol):
    """One version in the comparison (B0 ... V4c).

    The harness calls these in a fixed order: start once, then per day
    begin_day -> (decide -> learn) per stream request -> end_day, and end_week
    after the last day of each week. Probes are only passed to `decide`.

    `decide` must have no side effects: the harness also calls it on probe
    requests that the system must not learn from.
    """

    name: str

    def start(self, handbook: str, history: list[HistoryRecord], documents: list[Document], news: list[NewsItem]) -> None:
        """Before the stream: the handbook, the training history, and every document and news item before day 1."""
        ...

    def begin_day(self, day: Day) -> None:
        """New news and documents of this day arrive. Applied immediately."""
        ...

    def decide(self, request: Request) -> Decision: ...

    def learn(self, request: Request, feedback: Feedback) -> None:
        """Called after every non-automatic stream decision. Store it, route it, or ignore it."""
        ...

    def end_day(self, day: date) -> None: ...

    def end_week(self, week: int) -> None:
        """Weekly retraining happens here."""
        ...


@runtime_checkable
class Ranker(Protocol):
    """Turns a prompt into an ordering of its option labels."""

    name: str

    def rank(self, prompt: Prompt) -> list[str]:
        """Option labels, best first. Every label in prompt.options appears exactly once."""
        ...
