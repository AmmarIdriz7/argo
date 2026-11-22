"""V1: the base model ranks the table, no notebook, no learning (docs/NIGHT_RUN.md B4.2).

Behind the wall: public types only. The ranker is any object with ``rank(prompt) -> labels`` (argo.interfaces.Ranker);
by default an ``MlxRanker`` on the 3B model, built lazily in ``start`` so that tests can pass a fake one.
Any process that builds the MlxRanker must run through scripts/guard.py (B1a); MlxRanker sets the MLX limits.
"""

from __future__ import annotations

from datetime import date

from argo.models.prompt import build_prompt, ranking_from_labels
from argo.schemas import Day, Decision, Document, Feedback, HistoryRecord, NewsItem, Request

V1_MODEL = "mlx-community/Qwen2.5-3B-Instruct-4bit"  # lead decision after P2


class V1System:
    name = "V1"
    brain_changes = False  # retention is asked once, at the start

    def __init__(self, ranker=None, model: str = V1_MODEL, rank_column: bool = False):
        self.ranker = ranker
        self.model = model
        self.rank_column = rank_column  # configs brain.prompt_rank: money rank column in the table
        self.handbook = ""
        self.last_notebook_ids: list[str] = []

    def start(self, handbook: str, history: list[HistoryRecord], documents: list[Document], news: list[NewsItem]) -> None:
        self.handbook = handbook
        if self.ranker is None:
            from argo.models.ranker import MlxRanker

            self.ranker = MlxRanker(self.model)

    def begin_day(self, day: Day) -> None:
        pass

    def decide(self, request: Request) -> Decision:
        prompt = build_prompt(request, self.handbook, rank_column=self.rank_column)
        order = self.ranker.rank(prompt)
        return Decision(request_id=request.request_id, system=self.name, ranking=ranking_from_labels(order, prompt))

    def learn(self, request: Request, feedback: Feedback) -> None:
        pass

    def end_day(self, day: date) -> None:
        pass

    def end_week(self, week: int) -> None:
        pass
