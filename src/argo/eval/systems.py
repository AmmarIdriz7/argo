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
SYSTEMS = (*BASELINES, "V1", "V2", "V3", "V4a", "V4b-replay", "V4b-no-replay", "V4c", "V4c-move", "V1-shuffled", "V2-shuffled", "V3-filter", "V4a-filter",
           "V3-hand")  # fmt: skip


def make_system(name: str, course, cfg: dict, model: str | None = None, ranker=None):
    """A fresh system by name. `ranker` replaces the model in tests."""
    if name in BASELINES:
        return BASELINES[name](course, seed=cfg["seeds"]["global"])
    apply_prompt_options(cfg)
    rank = prompt_rank(cfg)
    if name == "V1":
        from argo.models.system_v1 import V1_MODEL, V1System

        return V1System(ranker=ranker, model=model or V1_MODEL, rank_column=rank)
    if name in ("V2", "V4b-replay", "V4b-no-replay"):
        return make_brain_system(name, cfg, model=model, ranker=ranker)
    if name in ("V3", "V4a"):
        from argo.config import REPO
        from argo.models.system_notebook import NOTEBOOK_MODEL, V3System, V4aSystem, notebook_adapter

        adapter, note = notebook_adapter(cfg, REPO)
        cls = V3System if name == "V3" else V4aSystem
        return cls(ranker=ranker, model=model or NOTEBOOK_MODEL, adapter_path=adapter, adapter_note=note,
                   rank_column=rank)  # fmt: skip
    if name in ("V3-filter", "V4a-filter"):  # extra after the results: notebook as a filter (system_filter)
        from argo.config import REPO
        from argo.models.system_filter import V3FilterSystem, V4aFilterSystem
        from argo.models.system_notebook import NOTEBOOK_MODEL, notebook_adapter

        adapter, note = notebook_adapter(cfg, REPO)
        cls = V3FilterSystem if name == "V3-filter" else V4aFilterSystem
        return cls(ranker=ranker, model=model or NOTEBOOK_MODEL, adapter_path=adapter, adapter_note=note,
                   rank_column=rank)  # fmt: skip
    if name == "V3-hand":  # delta-plan step 2: a fixed notebook of hand notes (system_hand)
        return make_hand_system(cfg, model=model, ranker=ranker)
    if name in ("V4c", "V4c-move"):
        return make_v4c_system(name, cfg, model=model, ranker=ranker)
    if name in ("V1-shuffled", "V2-shuffled"):  # B6 job 9: rows in a seeded random order (system_v2_shuffled)
        from argo.models.system_v2_shuffled import V1ShuffledSystem, V2ShuffledSystem

        if name == "V1-shuffled":
            from argo.models.system_v1 import V1_MODEL

            return V1ShuffledSystem(ranker=ranker, model=model or V1_MODEL, seed=cfg["seeds"]["global"], rank_column=rank)
        base = make_brain_system("V2", cfg, model=model, ranker=ranker)
        return V2ShuffledSystem(ranker=ranker, model=base.model, adapter=base.adapter, seed=cfg["seeds"]["global"],
                                rank_column=rank)  # fmt: skip
    raise ValueError(f"unknown system {name!r}; known: {', '.join(SYSTEMS)}")


def prompt_rank(cfg: dict) -> bool:
    """configs `brain.prompt_rank` (default false): the model systems show the calculator's money rank column in the
    table (argo.models.prompt.table_lines), as the brain2 adapters were trained (scripts/train_brain2.py --rank)."""
    return bool(((cfg or {}).get("brain") or {}).get("prompt_rank", False))


def apply_prompt_options(cfg: dict) -> dict:
    """Set the two prompt switches of docs/plans/night-23nov.md from configs `brain` (both off when missing):
    `note_rule` (only notes about this email, argo.models.system_notebook.NOTE_RULE) and `prompt_layout`
    {notebook_last, age} (argo.models.prompt.LAYOUT). Returns what was set."""
    from argo.models.prompt import set_layout
    from argo.models.system_notebook import NOTE_RULE

    brain = (cfg or {}).get("brain") or {}
    layout = brain.get("prompt_layout") or {}
    NOTE_RULE["on"] = bool(brain.get("note_rule", False))
    set_layout(notebook_last=layout.get("notebook_last", False), age=layout.get("age", False))
    return {"note_rule": NOTE_RULE["on"], "notebook_last": bool(layout.get("notebook_last", False)),
            "age": bool(layout.get("age", False))}  # fmt: skip


def surprise_copies(cfg: dict) -> int:
    """configs `brain.surprise_copies` (default 1): how often a corrected email is used in the weekly training."""
    return int(((cfg or {}).get("brain") or {}).get("surprise_copies", 1) or 1)


def retrain_delta(cfg: dict) -> bool:
    """configs `brain.retrain_delta` (default false): V4b trains each week only on the delta: the week's overrules,
    a few accepted emails of the same customer, and replay from the history delta (argo.models.system_v4b_delta)."""
    return bool(((cfg or {}).get("brain") or {}).get("retrain_delta", False))


def delta_contrast(cfg: dict) -> int:
    """configs `brain.delta_contrast` (default 1): with retrain_delta, at most this many accepted emails of the same
    customer and week per overrule. 0 means no contrast."""
    value = ((cfg or {}).get("brain") or {}).get("delta_contrast", 1)
    return max(0, int(1 if value is None else value))


def work_subdir(cfg: dict) -> str:
    """configs `brain.work_subdir` (default ""): a sub folder for the retrain work dirs of V4b and V4c, so runs on
    different worlds do not share (and overwrite) week adapters and moves.jsonl. Empty keeps the old folders."""
    return str(((cfg or {}).get("brain") or {}).get("work_subdir", "") or "")


def hand_notes_path(cfg: dict):
    """configs `brain.hand_notes`: the notes file of V3-hand, relative to the repo (or absolute). Raises when unset."""
    from pathlib import Path

    from argo.config import REPO

    raw = ((cfg or {}).get("brain") or {}).get("hand_notes")
    if not raw:
        raise ValueError("V3-hand needs brain.hand_notes in the config (a notes file, e.g. configs/notes/...)")
    return Path(raw) if Path(raw).is_absolute() else REPO / raw


def make_hand_system(cfg: dict, model: str | None = None, ranker=None):
    """V3-hand: the notes of brain.hand_notes, model brain.model, adapter brain.notebook_adapter (as V3 and V4a),
    at most brain.notebook_lines notes per prompt."""
    from argo.config import REPO
    from argo.models.system_hand import HandSystem, load_notes
    from argo.models.system_notebook import NOTEBOOK_MODEL, PROMPT_LINES, notebook_adapter

    brain = (cfg or {}).get("brain") or {}
    notes = load_notes(hand_notes_path(cfg))
    adapter, note = notebook_adapter(cfg, REPO)
    return HandSystem(notes, ranker=ranker, model=model or brain.get("model", NOTEBOOK_MODEL), adapter_path=adapter,
                      adapter_note=note, lines=int(brain.get("notebook_lines", PROMPT_LINES)),
                      rank_column=prompt_rank(cfg))  # fmt: skip


def make_brain_system(name: str, cfg: dict, model: str | None = None, ranker=None):
    """V2 and V4b from configs/night.yaml `brain` (adapter paths relative to the repo)."""
    from argo.config import REPO
    from argo.models.brain import LoraSettings
    from argo.models.system_v1 import V1_MODEL
    from argo.models.system_v2 import V2System
    from argo.models.system_v4b import V4bSystem

    brain = cfg.get("brain", {})
    model = model or brain.get("model", V1_MODEL)
    adapter = REPO / brain.get("v2_adapter", "runs/brain/v2-final")
    rank = prompt_rank(cfg)
    if name == "V2":
        return V2System(ranker=ranker, model=model, adapter=adapter, rank_column=rank)
    replay = name == "V4b-replay"
    cls, extra = V4bSystem, {}
    if retrain_delta(cfg):  # docs/plans/delta-plan.md step 4: weekly retraining on the delta only, same system name
        from argo.models.system_v4b_delta import V4bDeltaSystem

        cls, extra = V4bDeltaSystem, {"delta_contrast": delta_contrast(cfg)}
    return cls(ranker=ranker, model=model, adapter=adapter, replay=replay, rank_column=rank,
               work_dir=REPO / "runs" / "brain" / work_subdir(cfg) / name.lower(), retrain_every=brain.get("retrain_every_weeks", 1),
               replay_per_new=brain.get("replay_per_new", 2), seed=cfg["seeds"]["replay"],
               settings=LoraSettings.from_config(brain, model=model,
                                                 learning_rate=brain.get("retrain_learning_rate", 2e-5)),
               epochs=brain.get("retrain_epochs", 1.0), surprise_copies=surprise_copies(cfg), **extra)  # fmt: skip


def make_v4c_system(name: str, cfg: dict, model: str | None = None, ranker=None, **kw):
    """V4c and V4c-move: start from the notebook adapter, else the V2 adapter, else the base model (B4.2).
    Retrain settings as V4b-replay (configs/night.yaml `brain`). Work dir runs/v4c-brain/<name>."""
    from argo.config import REPO
    from argo.models.brain import LoraSettings
    from argo.models.system_notebook import NOTEBOOK_MODEL, notebook_adapter
    from argo.models.system_v4c import V4cMoveSystem, V4cSystem, start_adapter

    brain = cfg.get("brain", {})
    model = model or brain.get("model", NOTEBOOK_MODEL)
    nb, _ = notebook_adapter(cfg, REPO)
    adapter, note = start_adapter(nb, REPO / brain.get("v2_adapter", "runs/brain/v2-final"))
    cls = V4cSystem if name == "V4c" else V4cMoveSystem
    return cls(ranker=ranker, model=model, adapter_path=adapter, adapter_note=note, rank_column=prompt_rank(cfg),
               work_dir=REPO / "runs" / "v4c-brain" / work_subdir(cfg) / name.lower(), retrain_every=brain.get("retrain_every_weeks", 1),
               replay_per_new=brain.get("replay_per_new", 2), seed=cfg["seeds"]["replay"],
               settings=LoraSettings.from_config(brain, model=model,
                                                 learning_rate=brain.get("retrain_learning_rate", 2e-5)),
               epochs=brain.get("retrain_epochs", 1.0), max_seq_length=brain.get("max_seq_length", 1024),
               surprise_copies=surprise_copies(cfg), **kw)  # fmt: skip
