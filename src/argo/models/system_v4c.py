"""V4c and V4c-move: the notebook of V4a plus the weekly brain retrain with replay of V4b (docs/NIGHT_RUN.md B4.2,
B4.3, B4.5).

V4c
* Notebook as in V4a (NotebookKeeper: keyword librarian for news and documents, at most 5 short lines per prompt).
* Every correction goes through the router:
      rule    -> a rule entry in the notebook
      example -> an example entry AND the case is put into the next brain training once more (EXAMPLE_COPIES extra)
      nothing -> nothing extra
* Every stream email with feedback is a training example with the person's final answer (`Feedback.correct`), as in
  V4b. The example text is the prompt the brain saw at decide time (with its notebook lines), so training matches
  test time (B4.5). Examples longer than the LoRA max-seq-length are dropped and counted (mlx-lm would cut the
  answer off).
* At the end of every `retrain_every` weeks the adapter is trained further on those emails plus 2 random history
  emails per new one (replay, seeded). Replay prompts carry the notebook block as of each history email's date
  (argo.models.train.NotebookAt), the same format the notebook adapter was trained on.
* Start adapter: the notebook adapter if it exists, else the V2 adapter, else the base model (then the first retrain
  makes a new adapter). `model_desc` says which.

V4c-move (B4.3 last paragraph, "first version, not tuned")
* At each weekly retrain, an active entry that is at least MOVE_MIN_DAYS old and was in the prompt of at least
  MOVE_MIN_USES correct answers is "moved": the emails it was used on go into this training MOVE_COPIES times each,
  with the prompt WITHOUT the entry. After training, those prompts (without the entry, no feedback) are scored again.
  All still right -> the entry is retired, logged with reason "moved to brain". Else it stays. Each entry is tried
  once. Results also go to <work_dir>/moves.jsonl.

Memory (B1a): the inference model is dropped before training (scripts/mlx_lora.py as a child, never through the
guard again: this process holds the model lock) and loaded again afterwards.

Behind the wall: public types only. Harness hooks: brain_changes = True, train_events(), notebook_events(),
last_notebook_ids.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timedelta
from pathlib import Path

from argo.context.notebook import log_line
from argo.context.router import LlmRouter, Router
from argo.models.brain import LoraSettings, copy_adapter, free_model, has_adapter, mix, replay_sample, train_adapter
from argo.models.prompt import build_prompt, ranking_from_labels
from argo.models.system_notebook import NOTEBOOK_MODEL, V4aSystem
from argo.models.train import Example, NotebookAt, history_examples, target_label
from argo.schemas import Decision, Document, Feedback, HistoryRecord, NewsItem, Request

EXAMPLE_COPIES = 1  # extra copies of a case the router put into the example bin
MOVE_MIN_DAYS = 14
MOVE_MIN_USES = 3
MOVE_COPIES = 3
ANSWER_TOKENS = 8  # room for " A" and the end token after the prompt


def start_adapter(notebook_adapter: str | None, v2_adapter: str | Path | None) -> tuple[str | None, str]:
    """(adapter dir or None, which): the notebook adapter, else the V2 adapter, else the base model."""
    if notebook_adapter and has_adapter(notebook_adapter):
        return str(notebook_adapter), "notebook adapter"
    if v2_adapter and has_adapter(v2_adapter):
        return str(v2_adapter), "v2 adapter (notebook adapter missing)"
    return None, "base model (no notebook or v2 adapter)"


class V4cSystem(V4aSystem):
    name = "V4c"
    brain_changes = True
    move = False

    def __init__(self, ranker=None, model: str = NOTEBOOK_MODEL, adapter_path: str | None = None,
                 adapter_note: str = "", router: Router | None = None, model_router: bool = False,
                 work_dir: str | Path = "runs/v4c-brain/v4c", retrain_every: int = 1, replay_per_new: int = 2,
                 seed: int = 2, settings: LoraSettings | None = None, epochs: float = 1.0,
                 trainer=None, loader=None, max_seq_length: int = 1024, rank_column: bool = False,
                 surprise_copies: int = 1):  # fmt: skip
        super().__init__(ranker=ranker, model=model, adapter_path=adapter_path, adapter_note=adapter_note,
                         router=router, rank_column=rank_column)  # fmt: skip
        self.surprise_copies = max(1, int(surprise_copies))  # as V4bSystem (configs brain.surprise_copies)
        if model_router:  # not the frozen setting; see scripts/score_context_llm.py
            from argo.models.llm_ask import router_ask

            self.router = LlmRouter(router_ask(lambda: self.ranker))
        self.work_dir = Path(work_dir)
        self.retrain_every = max(1, int(retrain_every))
        self.replay_per_new = replay_per_new
        self.seed = seed
        self.settings = settings or LoraSettings(model=model)
        self.epochs = epochs
        self.trainer = trainer or train_adapter
        self.loader = loader or self._load
        self.max_seq_length = max_seq_length
        self.current_adapter: str | None = adapter_path
        self.pending: list[Example] = []
        self.history_pool: list[Example] = []
        self.dropped_long = 0
        self.dropped_long_history = 0
        self.clock: datetime | None = None
        self._prompts: dict[str, tuple[list[str], list[str]]] = {}  # request id -> (entry ids, lines) at decide
        self._uses: dict[str, list[tuple[Request, list[str], list[str], str]]] = {}  # entry id -> correct uses
        self._tried: set[str] = set()
        self._train_events: list[dict] = []
        self.model_desc = model + (f"+{adapter_path}" if adapter_path else "") + f" ({self.adapter_note})"

    # ------------------------------------------------------------ model
    def _load(self, adapter: str | None):
        from argo.models.ranker import MlxRanker

        return MlxRanker(self.model, adapter_path=adapter)

    def start(self, handbook: str, history: list[HistoryRecord], documents: list[Document],
              news: list[NewsItem]) -> None:  # fmt: skip
        ranker = self.ranker
        self.ranker = ranker or _NotYet()  # the parent start must not build a ranker; we do it below
        super().start(handbook, history, documents, news)
        at = NotebookAt(documents, news, handbook, limit=self.lines, known=self.keeper.known)
        self.history_pool = history_examples(history, handbook, notebook_for=at.lines, rank_column=self.rank_column)
        if ranker is None:
            if self.current_adapter:  # work on a copy, so the start adapter stays as it is
                self.current_adapter = str(copy_adapter(Path(self.current_adapter), self.work_dir / "week00"))
            ranker = self.loader(self.current_adapter)
        self.ranker = ranker
        count = self.count_tokens()
        if count is not None:  # long replay prompts would lose their answer in mlx-lm; drop them
            n = len(self.history_pool)
            self.history_pool = [e for e in self.history_pool if count(e.text) + ANSWER_TOKENS <= self.max_seq_length]
            self.dropped_long_history = n - len(self.history_pool)

    # ------------------------------------------------------------ answering
    def decide(self, request: Request) -> Decision:
        entries, prompt = self.keeper.fit(request, self.handbook, self.count_tokens())
        ids = [e.id for e in entries]
        ranking = ranking_from_labels(self.ranker.rank(prompt), prompt)
        self.last_notebook_ids = ids
        self.clock = max(self.clock, request.received_at) if self.clock else request.received_at
        self._asked[request.request_id] = (ranking[0], ids)
        self._prompts[request.request_id] = (ids, self.keeper.prompt_lines(request, entries))
        return Decision(request_id=request.request_id, system=self.name, ranking=ranking)

    def learn(self, request: Request, feedback: Feedback) -> None:
        proposed = self._asked.get(request.request_id, (None, []))[0]
        self.last_bin = None
        ids, lines = self._prompts.pop(request.request_id, ([], []))
        super().learn(request, feedback)  # usage counter and the router (rule / example entries)
        if proposed is not None and proposed == feedback.correct:
            for eid in ids:
                self._uses.setdefault(eid, []).append((request, ids, lines, feedback.correct))
        ex = self.example(request, feedback.correct, lines)
        if ex is None:
            return
        self.pending.append(ex)
        if not feedback.accepted:  # a surprise: used surprise_copies times in this week's training
            self.pending += [Example(ex.request_id, ex.label, ex.text, "surprise_copy")] * (self.surprise_copies - 1)
        if proposed is not None and not feedback.accepted and self.last_bin == "example":
            self.pending += [Example(ex.request_id, ex.label, ex.text, "routed_example")] * EXAMPLE_COPIES

    def correction(self, request: Request, proposed: str, feedback: Feedback) -> None:
        before = self.bins.copy()
        super().correction(request, proposed, feedback)
        self.last_bin = next((b for b in self.bins if self.bins[b] != before[b]), None)

    last_bin: str | None = None

    def example(self, request: Request, chosen: str, lines: list[str], kind: str = "real") -> Example | None:
        """The training example for one email with these notebook lines, or None (automatic, or too long)."""
        label = target_label(request, chosen)
        if label is None:
            return None
        text = build_prompt(request, self.handbook, lines, rank_column=self.rank_column).text
        count = self.count_tokens()
        if count is not None and count(text) + ANSWER_TOKENS > self.max_seq_length:
            self.dropped_long += 1
            return None
        return Example(request.request_id, label, text, kind)

    # ------------------------------------------------------------ moving (V4c-move)
    def move_candidates(self) -> list[str]:
        if not self.move or self.clock is None:
            return []
        old = self.clock - timedelta(days=MOVE_MIN_DAYS)
        return [e.id for e in self.notebook.active() if e.id not in self._tried and e.created <= old
                and len(self._uses.get(e.id, [])) >= MOVE_MIN_USES]  # fmt: skip

    def move_cases(self, eid: str) -> list[tuple[Request, list[str], str]]:
        """(request, notebook lines without the entry, right ship) for each correct use of the entry."""
        out = []
        for req, ids, lines, correct in self._uses.get(eid, []):
            keep = [line for i, line in zip(ids, lines, strict=True) if i != eid]
            out.append((req, keep, correct))
        return out

    def check_moves(self, moved: list[str], week: int) -> list[dict]:
        """After training: ask each moved entry's emails again without it. All right -> retire."""
        results = []
        for eid in moved:
            cases = self.move_cases(eid)
            right = 0
            for req, lines, correct in cases:
                prompt = build_prompt(req, self.handbook, lines, rank_column=self.rank_column)
                right += ranking_from_labels(self.ranker.rank(prompt), prompt)[0] == correct
            entry = self.notebook.get(eid)
            retire = bool(cases) and right == len(cases)
            if retire:
                self.notebook.retire(eid)
                ev = log_line("retire", entry, self.clock)
                ev["reason"] = "moved to brain"
                self.keeper._events.append(ev)
            res = {"week": week, "entry": eid, "type": entry.type, "uses": len(cases), "right_without": right,
                   "result": "moved to brain" if retire else "kept"}  # fmt: skip
            results.append(res)
        if results:
            self.work_dir.mkdir(parents=True, exist_ok=True)
            with (self.work_dir / "moves.jsonl").open("a") as f:
                for r in results:
                    f.write(json.dumps(r) + "\n")
        return results

    # ------------------------------------------------------------ weekly retrain
    def end_week(self, week: int) -> None:
        if week % self.retrain_every != 0 or not self.pending:
            return
        new = list(self.pending)
        moved = self.move_candidates()
        extra = []
        for eid in moved:
            self._tried.add(eid)
            for req, lines, correct in self.move_cases(eid):
                ex = self.example(req, correct, lines, kind="moved")
                extra += [ex] * MOVE_COPIES if ex else []
        rseed = self.seed * 1000 + week
        real = [e for e in new if e.kind == "real"]  # 2 replay emails per stream email, routed copies do not count
        surprise = [e for e in new if e.kind == "surprise_copy"]  # surprise copies do: they bring old emails along
        replay = replay_sample(real + surprise, self.history_pool, self.replay_per_new, rseed)
        examples = mix(new + extra, replay, rseed)
        t0 = time.time()
        close = getattr(self.ranker, "close", None)  # B1a: never inference and training in memory together
        if callable(close):
            close()
        self.ranker = None
        free_model()
        error = None
        try:
            result = self.trainer(examples, self.work_dir / f"week{week:02d}", self.settings, epochs=self.epochs,
                                  resume_from=self.current_adapter)  # fmt: skip
            self.current_adapter = result["adapter"]
        except Exception as e:  # noqa: BLE001 - keep the run going on the old adapter, and log it
            result, error = {}, repr(e)
        self.ranker = self.loader(self.current_adapter)
        seconds = round(time.time() - t0, 1)
        self.pending = []
        moves = self.check_moves(moved, week) if moved and error is None else []
        ev = {"week": week, "examples": len(examples), "seconds": seconds, "adapter": self.current_adapter,
              "new": len(real), "surprise_copies": len(surprise), "routed_copies": len(new) - len(real) - len(surprise),
              "replay": len(replay), "moved_examples": len(extra), "moves": moves,
              "dropped_long": self.dropped_long, "train_seconds": result.get("seconds"),
              "notebook_size": self.notebook_size()}  # fmt: skip
        if error:
            ev["error"] = error
        self._train_events.append(ev)

    def train_events(self) -> list[dict]:
        out, self._train_events = self._train_events, []
        return out


class V4cMoveSystem(V4cSystem):
    name = "V4c-move"
    move = True


class _NotYet:
    """Placeholder ranker during start (V4c builds the real one after the notebook is ready)."""

    def rank(self, prompt):
        raise RuntimeError("ranker not loaded yet")
