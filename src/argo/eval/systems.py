"""The systems without a model, B0 to B5, as `argo.interfaces.System` objects, and `make_system` for every name.

Eval side: B2, B4 and B5 may look at things a deployed assistant could not (all feasible ships, ETS-adjusted
money, the right answer). That is why they live here and not under argo.context or argo.models.
Each ranking puts the system's choice first, then the rest of the table in table order, then NO_SHIP.
"""

from __future__ import annotations

import random
from datetime import date

from argo.eval import baselines as b
from argo.schemas import NO_SHIP, Day, Decision, Document, Feedback, HistoryRecord, NewsItem, Request


def ranking_with_first(first: str, request: Request) -> list[str]:
    rest = [q.vessel_id for q in request.table] + [NO_SHIP]
    return [first] + [x for x in rest if x != first]


class Baseline:
    """No-op hooks; subclasses only choose."""

    name = "B?"
    brain_changes = False

    def __init__(self, course=None, seed: int = 0):
        self.course = course
        self.seed = seed
        self.last_notebook_ids: list[str] = []

    def start(self, handbook: str, history: list[HistoryRecord], documents: list[Document], news: list[NewsItem]) -> None:
        pass

    def begin_day(self, day: Day) -> None:
        pass

    def choose(self, request: Request) -> str:
        raise NotImplementedError

    def decide(self, request: Request) -> Decision:
        return Decision(request_id=request.request_id, system=self.name,
                        ranking=ranking_with_first(self.choose(request), request))  # fmt: skip

    def learn(self, request: Request, feedback: Feedback) -> None:
        pass

    def end_day(self, day: date) -> None:
        pass

    def end_week(self, week: int) -> None:
        pass


class B0Random(Baseline):
    """A random order of the table rows and NO_SHIP. Seeded per request, so a rerun gives the same answers."""

    name = "B0"

    def decide(self, request: Request) -> Decision:
        options = [q.vessel_id for q in request.table] + [NO_SHIP]
        random.Random(f"{self.seed}:{request.request_id}").shuffle(options)
        return Decision(request_id=request.request_id, system=self.name, ranking=options)


class B1NoShip(Baseline):
    name = "B1"

    def choose(self, request: Request) -> str:
        return b.b1_no_ship(request)


class B2Cheapest(Baseline):
    name = "B2"

    def choose(self, request: Request) -> str:
        return b.b2_cheapest(self.course.feasible(request.request_id), self.course.hire_usd_day())


class B3FirstLine(Baseline):
    name = "B3"

    def choose(self, request: Request) -> str:
        return b.b3_first_line(request)


class B4WrittenRules(Baseline):
    """Calculator plus written rules, with documents and news as of the email's received_at (same as gate G1)."""

    name = "B4"

    def choose(self, request: Request) -> str:
        rid, at = request.request_id, request.received_at
        c = self.course
        return b.b4_written_rules(request, c.feasible(rid), c.documents_at(at), c.news_at(at),
                                  c.truth(rid).ets_adjusted_money)  # fmt: skip


class B5Truth(Baseline):
    """Paul's right answer. Checks the harness and the scores (must be 100%)."""

    name = "B5"

    def choose(self, request: Request) -> str:
        return self.course.truth(request.request_id).correct


BASELINES = {cls.name: cls for cls in (B0Random, B1NoShip, B2Cheapest, B3FirstLine, B4WrittenRules, B5Truth)}
SYSTEMS = (*BASELINES, "V1")


def make_system(name: str, course, cfg: dict, model: str | None = None, ranker=None):
    """A fresh system by name. `ranker` replaces the model in tests."""
    if name in BASELINES:
        return BASELINES[name](course, seed=cfg["seeds"]["global"])
    if name == "V1":
        from argo.models.system_v1 import V1_MODEL, V1System

        return V1System(ranker=ranker, model=model or V1_MODEL)
    raise ValueError(f"unknown system {name!r}; known: {', '.join(SYSTEMS)}")
