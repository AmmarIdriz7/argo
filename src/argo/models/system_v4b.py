"""V4b: the brain learns in the stream (docs/NIGHT_RUN.md B4.2, B4.5). No notebook.

Starts from the V2 adapter. Every stream email with feedback is kept with the person's final answer
(`Feedback.correct`). At the end of every `retrain_every` weeks the adapter is trained further on those emails:

* V4b-replay: plus 2 random history/train emails per new one (seeded with seeds.replay and the week),
* V4b-no-replay: the new emails only.

Exams never reach `learn`, so they are never trained on. Memory (B1a): the inference model is dropped before the
training child starts (scripts/mlx_lora.py, called directly: this process is already inside the guard and holds the
model lock) and loaded again with the new adapter afterwards.

Hooks for the harness: brain_changes = True (retention after weeks 4 and 8), train_events().
"""

from __future__ import annotations

import time
from pathlib import Path

from argo.models.brain import LoraSettings, copy_adapter, free_model, mix, replay_sample, train_adapter
from argo.models.system_v2 import V2System
from argo.models.train import Example, history_examples, make_example
from argo.schemas import Feedback, HistoryRecord, Request


class V4bSystem(V2System):
    brain_changes = True

    def __init__(self, ranker=None, model: str | None = None, adapter: str | Path | None = None, replay: bool = True,
                 work_dir: str | Path = "runs/brain/v4b", retrain_every: int = 1, replay_per_new: int = 2,
                 seed: int = 2, settings: LoraSettings | None = None, epochs: float = 1.0,
                 trainer=None, loader=None, rank_column: bool = False, surprise_copies: int = 1):  # fmt: skip
        """surprise_copies: how often an email where the person corrected us is used in that week's training
        (configs `brain.surprise_copies`, default 1 = as before; docs/plans/night-23nov.md, fix 2). Replay stays at
        `replay_per_new` old emails per training example, so the copies bring their share of old emails with them."""
        self.surprise_copies = max(1, int(surprise_copies))
        kw = {"model": model} if model else {}
        super().__init__(ranker=ranker, adapter=adapter, rank_column=rank_column, **kw)
        self.name = "V4b-replay" if replay else "V4b-no-replay"
        self.replay = replay
        self.work_dir = Path(work_dir)
        self.retrain_every = max(1, int(retrain_every))
        self.replay_per_new = replay_per_new
        self.seed = seed
        self.settings = settings or LoraSettings(model=self.model)
        self.epochs = epochs
        self.trainer = trainer or train_adapter
        self.loader = loader or self._load
        self.current_adapter: str | None = self.adapter
        self.pending: list[Example] = []
        self.history_pool: list[Example] = []
        self._events: list[dict] = []

    def start(self, handbook: str, history: list[HistoryRecord], documents, news) -> None:
        self.handbook = handbook
        self.history_pool = history_examples(history, handbook, rank_column=self.rank_column)  # same shape as test time
        if self.ranker is None:
            if not self.adapter or not (Path(self.adapter) / "adapters.safetensors").exists():
                raise FileNotFoundError(f"{self.name}: no V2 adapter at {self.adapter}; run scripts/train_v2.py first")
            # work on a copy, so the V2 adapter stays as it is
            self.current_adapter = str(copy_adapter(Path(self.adapter), self.work_dir / "week00"))
            self.ranker = self.loader(self.current_adapter)

    def learn(self, request: Request, feedback: Feedback) -> None:
        ex = make_example(request, feedback.correct, self.handbook, rank_column=self.rank_column)
        if ex is not None:
            self.pending.append(ex)
            if not feedback.accepted:  # a surprise: the person corrected us
                self.pending += [Example(ex.request_id, ex.label, ex.text, "surprise_copy")] * (self.surprise_copies - 1)

    def end_week(self, week: int) -> None:
        if week % self.retrain_every != 0 or not self.pending:
            return
        new = list(self.pending)
        replay = replay_sample(new, self.history_pool, self.replay_per_new, self.seed * 1000 + week) if self.replay else []
        examples = mix(new, replay, self.seed * 1000 + week)
        t0 = time.time()
        # B1a: never inference and training in memory together
        close = getattr(self.ranker, "close", None)
        if callable(close):
            close()
        self.ranker = None
        free_model()
        out_dir = self.work_dir / f"week{week:02d}"
        error = None
        try:
            result = self.trainer(examples, out_dir, self.settings, epochs=self.epochs, resume_from=self.current_adapter)
            self.current_adapter = result["adapter"]
        except Exception as e:  # noqa: BLE001 - keep the run going on the old adapter, and log it
            result, error = {}, repr(e)
        self.ranker = self.loader(self.current_adapter)
        seconds = round(time.time() - t0, 1)
        self.pending = []
        copies = sum(1 for e in new if e.kind == "surprise_copy")
        ev = {"week": week, "examples": len(examples), "seconds": seconds, "adapter": self.current_adapter,
              "new": len(new) - copies, "surprise_copies": copies, "replay": len(replay),
              "train_seconds": result.get("seconds")}  # fmt: skip
        if error:
            ev["error"] = error
        self._events.append(ev)

    def train_events(self) -> list[dict]:
        out, self._events = self._events, []
        return out
