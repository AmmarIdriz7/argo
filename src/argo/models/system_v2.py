"""V2: the model with the LoRA adapter trained on history/train, no notebook, no learning (docs/NIGHT_RUN.md B4.2).

Same prompt as V1 (argo.models.prompt.build_prompt with the handbook). The adapter path comes from
configs/night.yaml `brain.v2_adapter` (made by scripts/train_v2.py, checkpoint chosen on history/dev).
Run any process that builds the MlxRanker through scripts/guard.py (B1a).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from argo.models.prompt import build_prompt, ranking_from_labels
from argo.models.system_v1 import V1_MODEL
from argo.schemas import Day, Decision, Document, Feedback, HistoryRecord, NewsItem, Request


class V2System:
    name = "V2"
    brain_changes = False

    def __init__(self, ranker=None, model: str = V1_MODEL, adapter: str | Path | None = None, rank_column: bool = False):
        self.ranker = ranker
        self.model = model
        self.rank_column = rank_column  # configs brain.prompt_rank: money rank column in the table
        self.adapter = str(adapter) if adapter else None
        self.model_desc = model + (f"+{self.adapter}" if self.adapter else "")  # written to config.json
        self.handbook = ""
        self.last_notebook_ids: list[str] = []

    def _load(self, adapter: str | None):
        from argo.models.ranker import MlxRanker

        return MlxRanker(self.model, adapter_path=adapter)

    def start(self, handbook: str, history: list[HistoryRecord], documents: list[Document], news: list[NewsItem]) -> None:
        self.handbook = handbook
        if self.ranker is None:
            if not self.adapter or not (Path(self.adapter) / "adapters.safetensors").exists():
                raise FileNotFoundError(f"{self.name}: no adapter at {self.adapter}; run scripts/train_v2.py first")
            self.ranker = self._load(self.adapter)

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
