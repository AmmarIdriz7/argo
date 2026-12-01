"""The fresh system: one system, seven switch settings (plan 6, build design 1.5).

For one email the model is asked up to two kinds of yes/no questions:

* Q1 "May we take this request?" once, with the customer card and the port cards;
* Q2 "Is this ship allowed for this request?" per ship, from the top of the calculator's order, with the
  customer card, the ship's card and the house rules. The first ship with a "yes" is the answer.

The skip rule: a question whose cards are all empty is not asked, the answer is "yes". A card that carries a
mark (it was trained into the weights) is not empty: it is shown with its title only, so the model is asked
and can answer from its weights (decision D0).

The switches say which memory is on:

    F-R1     cards from documents and news (and the old notes, below) only, no correction is used
    F-R2     + a correction goes on its card at once
    F-R3     + weekly training on the corrections (old cases mixed in), corrections NOT kept on cards
    F-R4     both: corrections on cards and weekly training (the main system)
    F-R5     like F-R3, without old cases mixed in
    F-GIVEN  the hand-written notes are on the cards, nothing is learned (gates B and C)
    F-S2     solution 2 (argo.fresh.solution2)
    F-R6     like F-R2, but the note is GUESSED from what the operator sent, never read from his message
             (argo.fresh.guess)

The old notes (fresh.cards.history_notes, PLAN_ABLATION.md change 2): at the start, the operator's note of each
old email is filed on its card the way learn() files a correction (the key way), dated at the old email. This
happens in every preset, so every run starts with the same cards: the old rules. These notes are not
corrections of the run: they are not repeat mistakes, not week records and not in filing.jsonl, and they set no
mark. A later correction that says the same rule is a repeat mistake (see CardBook.is_repeat).

Only the operator teaches (fresh.cards.stream_docs: false, PLAN_CENTRAL.md change 3): the documents and news of
the test weeks (days with week 1 or later) are not filed on cards. The names of their emails are still learned,
and the documents and news from before the weeks (start, and the old month of tier dev, week 0) are still filed.
So every note dated in the test weeks comes from the operator. Default true: every day's items are filed.

Behind the wall: this file sees only public types (Request, Feedback, Day, ...) and the cards.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from datetime import UTC, date, datetime, time
from pathlib import Path

from argo.config import REPO, results_root, runs_root
from argo.fresh import filing
from argo.fresh.cards import LONG_AGO, CardBook, CardView, Filing, NameIndex
from argo.fresh.facts import RequestView, ShipFacts, facts_of, request_view
from argo.fresh.questions import (
    ScoreModel,
    Thresholds,
    answer,
    is_fake,
    make_score_model,
    p_yes,
    q1_prompt,
    q2_prompt,
)
from argo.schemas import NO_SHIP, Day, Decision, Document, Feedback, HistoryRecord, NewsItem, Request

ADAPTER_FILE = "adapters.safetensors"
FILED_FILE = "filed.json"  # next to cards.json: the ids of the documents, news and hand notes that were filed
HAND = "note:"  # a hand note is written into filed.json as "note:<its id>"
OWN_LOGS = ("questions.jsonl", "filing.jsonl", "repeats.jsonl")  # the log files this system writes itself


@dataclass(frozen=True)
class Switches:
    corrections_on_cards: bool  # R2, R4: a correction goes on its card at once
    weekly_train: bool  # R3, R4, R5
    replay: bool  # R3, R4 (False in R5)
    hand_notes: bool  # F-GIVEN, F-S2: the hand notes are filed on cards
    solution: int = 1  # 2 only for F-S2


PRESETS: dict[str, Switches] = {
    "F-R1": Switches(False, False, False, False),
    "F-R2": Switches(True, False, False, False),
    "F-R3": Switches(False, True, True, False),
    "F-R4": Switches(True, True, True, False),
    "F-R5": Switches(False, True, False, False),
    "F-GIVEN": Switches(False, False, False, True),
    "F-S2": Switches(False, False, False, True, solution=2),
    "F-R6": Switches(True, False, False, False),  # learn() is GuessSystem.learn (argo.fresh.guess)
    "F-R8": Switches(True, False, False, False),  # R2 plus the company weights (argo.fresh.company)
    "F-R9": Switches(True, False, False, False),  # R6 plus the company weights
}
GUESS_SYSTEMS = ("F-R6", "F-R9")
COMPANY_SYSTEMS = ("F-R8", "F-R9")  # need fresh.company.dir
FRESH_SYSTEMS = tuple(PRESETS)


@dataclass(frozen=True)
class WeeklyConfig:
    """The keys of fresh.weekly (build design, section 3)."""

    sure: float = 0.9
    other_customers: int = 2
    frames_per_card: int = 20
    max_cases: int = 600
    replay_per_new: float = 1.0
    practice_per_new: float = 0.5
    epochs: float = 1.0
    learning_rate: float = 2e-5
    weak_boost: float = 2.0  # 1.0 turns the repeat-mistake boost off
    practice_file: str | None = None  # set by fresh_config from chosen.json "practice_run"
    train_ended: bool = False  # True: port cards and cards with a known end are trained too (argo.fresh.weekly)
    real_only: bool = False  # True (R5c, docs/plans/r5c-30nov.md): train on the week's real decisions only, no
    #   open-book cases, every week with a decision (argo.fresh.weekly.train_week)


@dataclass(frozen=True)
class FreshConfig:
    """What the system reads from the config: cfg["fresh"], plus cfg["brain"] and cfg["seeds"]."""

    model: str
    adapter: str | None  # the RESOLVED solution-1 adapter (see fresh_config)
    thresholds: Thresholds  # the RESOLVED thresholds
    chosen: dict | None  # the content of chosen.json when it was read, else None
    hand_notes: str | None
    hand_notes_drop: tuple[str, ...]
    hand_notes_always: tuple[str, ...]
    extra_notes: str | None
    from_json: str | None  # start from this cards.json
    drop_sources: tuple[str, ...]  # sources taken out after from_json is loaded (noteout: ("operator",))
    ask_all_ships: bool  # gate B only
    log_prompts: bool
    filing: str  # "key" | "model"
    filing_min: float
    weekly: WeeklyConfig
    grid_per_kind: int
    s2_adapter: str | None  # fresh.solution2.adapter
    s2_q1_from: str | None  # fresh.solution2.q1_from: a run folder of the solution-1 gate C
    brain: dict  # cfg["brain"], the source of LoraSettings.from_config(brain)
    seed: int  # seeds.global
    adapter_from: str = "config"  # where the adapter came from: "override" | "chosen" | "config"
    thresholds_from: str = "config"  # the same for the thresholds
    history_notes: bool = False  # fresh.cards.history_notes: file the notes of the old emails at the start
    stream_docs: bool = True  # fresh.cards.stream_docs: False = documents and news of the test weeks are not filed
    grid_reopened: bool = False  # fresh.grid.reopened: the harness adds a grid column (eval side only, never read here)
    guess_keep: int = 1  # fresh.guess.keep: F-R6 keeps this many guessed notes per correction
    company_dir: str | None = None  # fresh.company.dir: the company-weights run (F-R8, F-R9)


def _path(value) -> str | None:
    """A path of the config as text. None, "" and "none" mean: nothing."""
    if value is None or str(value).strip().lower() in ("", "none", "null"):
        return None
    return str(value)


def repo_path(value: str | None) -> Path | None:
    """A config path as a Path. A relative path is relative to the repo root."""
    if not value:
        return None
    p = Path(value)
    return p if p.is_absolute() else REPO / p


def fresh_config(cfg: dict) -> FreshConfig:
    """Read the fresh settings and resolve adapter and thresholds ONCE. The first that is set wins:

        adapter:    1. fresh.adapter_override ("none" means the untrained base)
                    2. "adapter" of the chosen file (results root / fresh.chosen_file), when that file exists
                    3. fresh.adapter
        thresholds: 1. fresh.thresholds_override ({q1, q2})
                    2. "thresholds" of the chosen file, when it exists
                    3. fresh.thresholds
                    This order holds for q1 and q2 each on its own: an override with only q1 changes only q1,
                    q2 comes from the chosen file (or the config). A missing key never silently becomes 0.5
                    while a lower source has a value for it.

    So a command-line flag (it sets an override) always wins over chosen.json, and fresh.adapter_override
    changes ONLY the adapter: the frozen gate-B thresholds stay (the noteout and wrongnote runs)."""
    f = cfg.get("fresh") or {}
    cards = f.get("cards") or {}
    s2 = f.get("solution2") or {}
    chosen = None
    chosen_file = results_root() / str(f.get("chosen_file") or "chosen.json")
    if chosen_file.is_file():
        chosen = json.loads(chosen_file.read_text())

    if f.get("adapter_override") is not None:
        adapter, adapter_from = _path(f["adapter_override"]), "override"
    elif chosen is not None and "adapter" in chosen:
        adapter, adapter_from = _path(chosen["adapter"]), "chosen"
    else:
        adapter, adapter_from = _path(f.get("adapter")), "config"

    th, th_from = dict(f.get("thresholds") or {}), "config"
    if chosen is not None and chosen.get("thresholds"):
        th, th_from = th | dict(chosen["thresholds"]), "chosen"
    if f.get("thresholds_override"):
        th, th_from = th | dict(f["thresholds_override"]), "override"
    unknown_th = set(f.get("thresholds_override") or {}) - {"q1", "q2"}
    if unknown_th:  # a typo in a hand-typed override must not pass silently
        raise ValueError(f"fresh.thresholds_override has unknown keys {sorted(unknown_th)}, known: q1, q2")

    w = dict(f.get("weekly") or {})
    known = set(WeeklyConfig.__dataclass_fields__)
    unknown = set(w) - known
    if unknown:
        raise ValueError(f"fresh.weekly has unknown keys {sorted(unknown)}")
    if chosen is not None and chosen.get("practice_run"):
        w["practice_file"] = str(runs_root() / str(chosen["practice_run"]) / "cases.jsonl")
    for key in ("sure", "replay_per_new", "practice_per_new", "epochs", "learning_rate", "weak_boost"):
        if key in w:
            w[key] = float(w[key])

    way = str(f.get("filing") or "key")
    if way not in ("key", "model"):
        raise ValueError(f"fresh.filing must be key or model, not {way!r}")
    return FreshConfig(
        model=str(f.get("model") or (cfg.get("brain") or {}).get("model") or ""),
        adapter=adapter,
        thresholds=Thresholds.from_dict(th),
        chosen=chosen,
        hand_notes=_path(cards.get("hand_notes")),
        hand_notes_drop=tuple(cards.get("hand_notes_drop") or ()),
        hand_notes_always=tuple(cards.get("hand_notes_always") or ()),
        extra_notes=_path(cards.get("extra_notes")),
        from_json=_path(cards.get("from_json")),
        drop_sources=tuple(cards.get("drop_sources") or ()),
        ask_all_ships=bool(f.get("ask_all_ships", False)),
        log_prompts=bool(f.get("log_prompts", False)),
        filing=way,
        filing_min=float(f.get("filing_min", 0.5)),
        weekly=WeeklyConfig(**w),
        grid_per_kind=int((f.get("grid") or {}).get("per_kind", 15)),
        s2_adapter=_path(s2.get("adapter")),
        s2_q1_from=_path(s2.get("q1_from")),
        brain=dict(cfg.get("brain") or {}),
        seed=int((cfg.get("seeds") or {}).get("global", 0)),
        adapter_from=adapter_from,
        thresholds_from=th_from,
        history_notes=bool(cards.get("history_notes", False)),
        stream_docs=bool(cards.get("stream_docs", True)),
        grid_reopened=bool((f.get("grid") or {}).get("reopened", False)),
        guess_keep=int((f.get("guess") or {}).get("keep", 1)),
        company_dir=_path((f.get("company") or {}).get("dir")),
    )


# ---------------------------------------------------------------------------- the trainer


def fake_trainer(examples, work_dir, s=None, epochs=1.0, resume_from=None, **kw) -> dict:
    """The trainer of a dry run. Writes a small adapter folder and returns at once. Never starts a process."""
    adapter = Path(work_dir) / "adapter"
    adapter.mkdir(parents=True, exist_ok=True)
    n = len(examples)
    (adapter / "adapter_config.json").write_text(json.dumps({"fake": True, "examples": n}))
    return {"adapter": str(adapter), "iters": n, "seconds": 0.0, "exit": 0}


def make_trainer() -> Callable[..., dict]:
    """fake_trainer in a dry run (ARGO_FRESH_FAKE=1), else the real trainer (it starts scripts/mlx_lora.py)."""
    if is_fake():
        return fake_trainer
    from argo.models.brain import train_adapter

    return train_adapter


# ---------------------------------------------------------------------------- the system


@dataclass(frozen=True)
class WeekRecord:
    request: Request
    feedback: Feedback
    proposed: str  # what the system answered (a vessel id or NO_SHIP)
    filings: tuple[Filing, ...]  # () for an accepted answer or a correction without a rule sentence


def file_sha256(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


class FreshSystem:
    """One system for the settings R1 to R5 and F-GIVEN. The names of the public attributes are fixed by the
    build design (1.5): weekly training reads exactly these."""

    grid_after_week = True  # the harness asks the grid after every week

    def __init__(self, name: str, switches: Switches, fc: FreshConfig, score_model: ScoreModel | None = None,
                 model_factory: Callable[[str | None], ScoreModel] | None = None,
                 trainer: Callable[..., dict] | None = None,
                 week_trainer: Callable[..., dict] | None = None) -> None:  # fmt: skip
        self.name = name
        self.switches = switches
        self.fc = fc
        self.cards = CardBook()
        self.index = NameIndex()
        self.thresholds = fc.thresholds
        self.adapter = fc.adapter
        self.score_model = score_model
        if model_factory is None:
            if score_model is not None:
                model_factory = lambda adapter: score_model  # noqa: E731 - tests: always the given model
            else:
                # a relative adapter path of the config is relative to the repo root, wherever the run starts
                model_factory = lambda adapter: make_score_model(fc, str(repo_path(adapter)) if adapter else None)  # noqa: E731
        self.model_factory = model_factory
        self.trainer = trainer if trainer is not None else make_trainer()
        self.week_trainer = week_trainer
        self.run_dir: Path | None = None
        self.week_start: datetime | None = None
        self.week_frames: list[Request] = []
        self.week_records: list[WeekRecord] = []
        self.history_by_customer: dict[str, list[Request]] = {}
        self.repeat_cards: dict[str, int] = {}
        self.brain_changes = switches.weekly_train
        self.grid_per_kind = fc.grid_per_kind
        self.grid_reopened = fc.grid_reopened  # a harness hook, like grid_per_kind
        self.last_notebook_ids: list[str] = []
        self.model_desc = f"{fc.model}+{fc.adapter or 'base'}"
        self.calls = 0  # decide calls so far (only for the question log)
        self._last: tuple[str, str] | None = None  # (request id, choice) of the last decide
        self._train_events: list[dict] = []
        self._hand_notes: list = []  # the hand notes that are filed, kept to file them again for new names
        self._filed: set[str] = set()  # ids of the documents and news that were filed (written to filed.json)
        self._loaded_events: list[dict] = []  # one "add" or "mark" per note or mark that from_json loaded
        self.company = None  # argo.fresh.company.CompanyWeights in F-R8 and F-R9 (set by make_fresh_system)
        self.weeks_done = 0  # the last week whose end_week ran

    # ------------------------------------------------------------------ model and files

    def ensure_model(self) -> ScoreModel:
        """The model with the adapter in use now. It is loaded on the first question."""
        if self.score_model is None:
            self.score_model = self.model_factory(self.adapter)
        return self.score_model

    def close_model(self) -> None:
        if self.score_model is not None:
            self.score_model.close()
            self.score_model = None

    def set_run_dir(self, run_dir: Path) -> None:
        """Called once by the harness, right after it made the run folder. Without it no file is written.

        The system's own log files are emptied here, the same way the harness empties log.jsonl: a step that
        is run once more into the same folder must not keep the lines of the dead try (else the `call` numbers
        are there twice and every count from these files is too high)."""
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        for name in OWN_LOGS:
            (self.run_dir / name).unlink(missing_ok=True)
        self.write_fresh_json()

    def fresh_info(self) -> dict:
        """What this run used. Written to fresh.json."""
        adapter_file = repo_path(self.fc.adapter) / ADAPTER_FILE if self.fc.adapter else None
        return {
            "system": self.name,
            "switches": asdict(self.switches),
            "model": self.fc.model,
            "adapter": self.fc.adapter,
            "adapter_sha256": file_sha256(adapter_file) if adapter_file else None,
            "adapter_from": self.fc.adapter_from,
            "thresholds": self.thresholds.to_dict(),
            "thresholds_from": self.fc.thresholds_from,
            "filing": self.fc.filing,
            "history_notes": self.fc.history_notes,
            "stream_docs": self.fc.stream_docs,
            "train_ended": self.fc.weekly.train_ended,
            "chosen": self.fc.chosen,
        }

    def write_fresh_json(self) -> None:
        if self.run_dir is not None:
            (self.run_dir / "fresh.json").write_text(json.dumps(self.fresh_info(), indent=1) + "\n")

    def _log(self, file_name: str, record: dict) -> None:
        """One JSON line into a file of the run folder."""
        if self.run_dir is not None:
            with (self.run_dir / file_name).open("a") as f:
                f.write(json.dumps(record) + "\n")

    def _write_cards(self, week: int) -> None:
        """The cards as files (build design 2.1), plus filed.json: the ids of every document, news item and
        hand note ("note:<id>") that was filed so far. A run that starts from this cards.json does not file
        those again, so a note that a person deleted from cards.json stays away."""
        if self.run_dir is not None:
            folder = self.run_dir / "cards" / f"week{week:02d}"
            self.cards.write_dir(folder)
            (folder / FILED_FILE).write_text(json.dumps(sorted(self._filed)) + "\n")

    # ------------------------------------------------------------------ start and days

    def start(self, handbook: str, history: list[HistoryRecord], documents: list[Document],
              news: list[NewsItem]) -> None:  # fmt: skip
        """Before the first day: learn the names, build the cards from the handbook, documents and news.

        Starting from a cards.json (fresh.cards.from_json, the noteout and wrongnote runs). Three things to know:

        * What the loaded book filed already is not filed again. A document, news or hand note that a person
          deleted from cards.json stays away. For a hand note this holds when the person deleted it from EVERY
          card it was on; a hand note that is still on one card is filed again on all its cards. (To take a
          hand note out for sure, use fresh.cards.hand_notes_drop.)
        * The loaded book of a finished run holds the news of ALL weeks. The grid rounds after the early weeks
          then see news a normal run would not know yet. So for noteout and wrongnote use only the stream,
          weekly and change numbers, NOT the grid curve.
        * The harness log gets one "add" row per loaded note and one "mark" row per loaded mark (before the
          "retire" rows of drop_sources), so a notebook size counted from log.jsonl is right.

        With fresh.cards.history_notes the operator's notes of the old emails are filed too, after the documents
        and the news (`_file_history`)."""
        for record in history:
            self.index.add_request(record.request)
            self.history_by_customer.setdefault(record.request.customer.lower(), []).append(record.request)
        gone_notes: set[str] = set()
        if self.fc.from_json:
            path = repo_path(self.fc.from_json)
            data = json.loads(path.read_text())
            self.cards = CardBook.from_json(data)
            loaded = self.cards.to_json()
            self._loaded_events = [{"op": "add", "entry": n} for n in loaded["notes"]]
            self._loaded_events += [{"op": "mark", "entry": {"card": c, "start": t}} for c, t in loaded["marks"].items()]
            for source in self.fc.drop_sources:
                self.cards.drop_source(source)
            # What the loaded book has filed already is not filed again (see _write_cards).
            on_cards = {n["origin"] for n in data.get("notes") or []}
            self._filed = on_cards | {u["origin"] for u in data.get("unfiled") or []}
            if path.with_name(FILED_FILE).is_file():
                self._filed |= set(json.loads(path.with_name(FILED_FILE).read_text()))
            # A hand note that was filed before and is on no card of the loaded file: a person deleted it.
            gone_notes = {i[len(HAND):] for i in self._filed if i.startswith(HAND)} - on_cards
        first = min((d.available_at for d in documents), default=None)
        first = first or min((n.available_at for n in news), default=LONG_AGO)
        if "handbook" not in self._filed:
            self.cards.file_text(handbook, "handbook", first, "handbook", self.index)
            self._filed.add("handbook")
        self._file_items(documents, news)
        self.cards.refile(self.index)
        if self.fc.history_notes:
            self._file_history(history)
        from argo.models.system_hand import load_notes

        if self.switches.hand_notes and self.fc.hand_notes:
            notes = load_notes(repo_path(self.fc.hand_notes), line_chars=10_000)
            self._hand_notes += [n for n in notes if n.id not in self.fc.hand_notes_drop]
        if self.fc.extra_notes:  # the "wrong note in" test: filed in any preset
            self._hand_notes += load_notes(repo_path(self.fc.extra_notes), line_chars=10_000)
        self._hand_notes = [n for n in self._hand_notes if n.id not in gone_notes]
        self._file_hand_notes()
        self._write_cards(0)

    def _file_history(self, history: list[HistoryRecord]) -> None:
        """The old notes: the operator's note of each old email on its card, the key way, as learn() files a
        correction, dated at the old email and with the source "history" (CardBook.file_history). They come
        before the first day, so no week counts them as a change and no mark starts from them. Nothing is
        counted as a repeat mistake and nothing goes into the week's records or the filing log: these notes are
        what the run starts with. An old email that a loaded cards.json has filed already is not filed again."""
        old = [r for r in history if r.operator_note and r.request.request_id not in self._filed]
        self.cards.file_history(old, self.index)
        self._filed |= {r.request.request_id for r in old}

    def _file_items(self, documents: list[Document], news: list[NewsItem]) -> None:
        """Documents and news, sentence by sentence, onto the cards they name. Titles are not filed."""
        for d in documents:
            if d.doc_id not in self._filed:
                self.cards.file_text(d.text, d.kind, d.available_at, d.doc_id, self.index)
                self._filed.add(d.doc_id)
        for n in news:
            if n.news_id not in self._filed:
                self.cards.file_text(n.text, "news", n.available_at, n.news_id, self.index)
                self._filed.add(n.news_id)

    def _file_hand_notes(self) -> None:
        """File the hand notes by their scope. A note that is on its card already is not stored twice."""
        if self._hand_notes:
            self.cards.unresolved = []  # the list is built again: only what is still not known stays in it
            self.cards.file_hand_notes(self._hand_notes, self.index, always=self.fc.hand_notes_always)
            self._filed |= {HAND + n.id for n in self._hand_notes}

    def begin_day(self, day: Day) -> None:
        """New names, news and documents of the day. Exam emails (day.probes) are never looked at here. With
        fresh.cards.stream_docs off, the news and documents of a test week (week 1 or later) are not filed: only
        the operator teaches in the test weeks. The names of the day's emails are learned either way."""
        if self.week_start is None:
            self.week_start = datetime.combine(day.date, time(), UTC)
        new_name = False
        for request in day.requests:
            new_name = self.index.add_request(request) or new_name
        self.week_frames += list(day.requests)
        if self.fc.stream_docs or day.week < 1:
            self._file_items(day.documents, day.news)
        if new_name:
            self.cards.refile(self.index)
            self._file_hand_notes()

    def end_day(self, day: date) -> None:
        pass

    # ------------------------------------------------------------------ one email

    def _write_question(self, request: Request, q: str, cards: list[CardView], p: float | None, ans: str,
                        vessel_id: str | None = None, tokens: int = 0, extra: bool = False,
                        prompt: str | None = None, **more) -> None:  # fmt: skip
        """One line of the question log (build design 2.2), and the ids of the notes that were shown."""
        note_ids = [n.note_id for c in cards for n in c.notes]
        self.last_notebook_ids += [i for i in note_ids if i not in self.last_notebook_ids]
        line = {
            "call": self.calls, "request_id": request.request_id, "at": request.received_at.isoformat(), "q": q,
            "vessel_id": vessel_id, "asked": p is not None, "p_yes": None if p is None else round(p, 6),
            "answer": ans, "cards": [c.key for c in cards], "note_ids": note_ids,
            "title_only": [c.key for c in cards if c.marked and not c.notes], "tokens": tokens, "extra": extra,
            **more,
        }  # fmt: skip
        if prompt is not None and self.fc.log_prompts:
            line["prompt"] = prompt
        self._log("questions.jsonl", line)

    def _question(self, request: Request, view: RequestView, q: str, cards: list[CardView], th: float,
                  quote=None, extra: bool = False) -> str:  # fmt: skip
        """One question: asked when a card is on the table, else skipped with "yes". Writes its log line."""
        p, tokens, prompt = None, 0, None
        if cards:
            ship: ShipFacts | None = facts_of(quote, request.received_at) if quote is not None else None
            prompt = q1_prompt(view, cards) if ship is None else q2_prompt(view, ship, cards)
            model = self.ensure_model()
            p = p_yes(model, prompt)
            tokens = model.count_tokens(prompt)
        ans = answer(p, th) if p is not None else "yes"
        self._write_question(request, q, cards, p, ans, quote.vessel_id if quote is not None else None, tokens,
                             extra, prompt)  # fmt: skip
        return ans

    def _ranking(self, request: Request) -> list[str]:
        """Q1, then Q2 per ship in the calculator's order. Returns the ranking, the choice first."""
        view = request_view(request)
        table = [q.vessel_id for q in request.table]
        th = self.thresholds
        if self._question(request, view, "q1", self.cards.q1_cards(request), th.q1) == "no":
            if self.fc.ask_all_ships:  # gate B: P(yes) of every ship is logged, the answer stays NO_SHIP
                for quote in request.table:
                    self._question(request, view, "q2", self.cards.q2_cards(request, quote), th.q2, quote, extra=True)
            return [NO_SHIP, *table]
        chosen = None
        company = self._company_p(request) if self.company is not None else None
        for i, quote in enumerate(request.table):
            if chosen is not None and not self.fc.ask_all_ships:
                break
            cards = self.cards.q2_cards(request, quote)
            ans = self._question(request, view, "q2", cards, th.q2, quote, extra=chosen is not None)
            if ans == "yes" and company is not None and company[i] < self.company.threshold:
                ans = "no"  # R8, R9: a ship is offered only if the card model and the company weights say yes
            if ans == "yes" and chosen is None:
                chosen = quote.vessel_id
        if chosen is None:
            return [NO_SHIP, *table]
        return [chosen, *(v for v in table if v != chosen), NO_SHIP]

    def _company_p(self, request: Request) -> list[float]:
        """P(yes) of the company weights for every ship of the table (R8, R9). The company adapter is swapped into
        the loaded model, and the card adapter back after. One log line per ship (q "company")."""
        from argo.fresh.company import company_prompt, swap_adapter

        model = self.ensure_model()
        week = self.company.week_for(request.received_at.date(), self.weeks_done)
        swap_adapter(model, self.company.adapter(week))
        try:
            out = [p_yes(model, company_prompt(request, quote)) for quote in request.table]
        finally:
            if self.adapter:
                swap_adapter(model, str(repo_path(self.adapter)))
        for quote, p in zip(request.table, out, strict=True):
            self._write_question(request, "company", [], p, answer(p, self.company.threshold), quote.vessel_id,
                                 company_week=week)  # fmt: skip
        return out

    def decide(self, request: Request) -> Decision:
        """Answer one email. Changes no card, no mark, no frame and no weight (exam emails come here too)."""
        self.calls += 1
        self.last_notebook_ids = []
        titles = dict(self.cards._display)  # reading a card can learn its title name: put that back after
        try:
            ranking = self._ranking(request)
        finally:
            self.cards._display = titles
        self._last = (request.request_id, ranking[0])
        return Decision(request_id=request.request_id, system=self.name, ranking=ranking)

    def learn(self, request: Request, feedback: Feedback) -> None:
        """The operator's reply to a stream email. Which memory it goes into is set by the switches."""
        s = self.switches
        proposed = self._last[1] if self._last and self._last[0] == request.request_id else ""
        if feedback.accepted or not (s.corrections_on_cards or s.weekly_train):
            if s.weekly_train:
                self.week_records.append(WeekRecord(request, feedback, proposed, ()))
            return
        week = request.week or 0
        details: list[dict] = []
        if self.fc.filing == "key":
            filings = self.cards.plan_correction(request, feedback, self.index)
        else:
            filings = filing.file_by_model(self.ensure_model(), request, feedback, proposed, self.index,
                                           self.fc.filing_min, log=details)  # fmt: skip
        for i, f in enumerate(filings):
            repeat = self.cards.is_repeat(f)
            if repeat:
                self.repeat_cards[f.card] = self.repeat_cards.get(f.card, 0) + 1
                self._log("repeats.jsonl", {"week": week, "request_id": request.request_id, "card": f.card,
                                            "sentence": f.sentence})  # fmt: skip
            self._log("filing.jsonl", {
                "request_id": request.request_id, "week": week, "sentence": f.sentence, "way": f.way,
                "candidates": details[i]["candidates"] if i < len(details) else [], "chosen": f.card,
                "p_yes": f.p_yes, "repeat": repeat,
            })  # fmt: skip
        if s.corrections_on_cards:
            self.cards.apply_filings(filings)
        self.week_records.append(WeekRecord(request, feedback, proposed, tuple(filings)))

    # ------------------------------------------------------------------ the week

    def week_book(self) -> CardBook:
        """The book weekly training reads. R4: the cards themselves (the corrections are on them). R3, R5: a
        copy of the real cards plus this week's corrections, so the open-book prompts match the real prompts
        while the system's own cards never get an operator note."""
        if self.switches.corrections_on_cards:
            return self.cards
        book = self.cards.copy()
        book.apply_filings([f for r in self.week_records for f in r.filings])
        return book

    def end_week(self, week: int) -> None:
        """Weekly training (when it is on), then the cards are written and the week state is cleared."""
        if self.switches.weekly_train:
            try:
                trainer = self.week_trainer
                if trainer is None:  # the real one; imported here, tests pass a stub
                    from argo.fresh.weekly import train_week as trainer
                event = dict(trainer(week, self, self.run_dir, self.fc.weekly, self.trainer))
            except Exception as e:  # noqa: BLE001 - a failed training must not end an 8-week run
                event = {"error": repr(e)}
            event = {"week": week, "examples": 0, "seconds": 0} | event
            # No adapter in the event (None, "") means: keep the adapter in use. It never means "back to base".
            event["adapter"] = event.get("adapter") or self.adapter
            self._train_events.append(event)
            if not event.get("error") and event["adapter"] != self.adapter:
                self.adapter = event["adapter"]
                self.close_model()  # the next question loads the new adapter
        self.weeks_done = max(self.weeks_done, week)
        self._write_cards(week)
        self.week_frames = []
        self.week_records = []
        self.repeat_cards = {}
        self.week_start = None

    # ------------------------------------------------------------------ events for the harness log

    def notebook_events(self) -> list[dict]:
        """Every add, retire and mark on the cards since the last call (the first call also gives one add or
        mark per note or mark that was loaded from a cards.json). Each entry also gets an "id" (the
        note id, or "mark:<card>"): the old score code reads entry["id"] of every notebook row."""
        out = []
        loaded, self._loaded_events = self._loaded_events, []  # the notes and marks of from_json come first
        for ev in loaded + self.cards.events():
            entry = ev["entry"]
            out.append({**ev, "entry": {"id": entry.get("note_id") or f"mark:{entry['card']}", **entry}})
        return out

    def train_events(self) -> list[dict]:
        out, self._train_events = self._train_events, []
        return out


def make_fresh_system(name: str, cfg: dict, model: str | None = None, score_model: ScoreModel | None = None,
                      trainer: Callable[..., dict] | None = None) -> FreshSystem:  # fmt: skip
    """A fresh system by its name. `model` replaces fresh.model. `score_model` replaces the model in tests."""
    if name not in PRESETS:
        raise ValueError(f"unknown fresh system {name!r}, known: {', '.join(PRESETS)}")
    fc = fresh_config(cfg)
    if model:
        fc = replace(fc, model=model)
    switches = PRESETS[name]
    if switches.solution == 2:
        from argo.fresh.solution2 import Solution2System

        return Solution2System(name, switches, fc, score_model=score_model, trainer=trainer)
    if name in GUESS_SYSTEMS:
        from argo.fresh.guess import GuessSystem

        system: FreshSystem = GuessSystem(name, switches, fc, score_model=score_model, trainer=trainer)
    else:
        system = FreshSystem(name, switches, fc, score_model=score_model, trainer=trainer)
    if name in COMPANY_SYSTEMS:
        if not fc.company_dir:
            raise ValueError(f"{name} needs fresh.company.dir (the company-weights run)")
        from argo.fresh.company import CompanyWeights

        system.company = CompanyWeights(repo_path(fc.company_dir))
        system.model_desc += f" + company weights {fc.company_dir}"
    return system
