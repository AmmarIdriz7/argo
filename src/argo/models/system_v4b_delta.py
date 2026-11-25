"""V4b on the delta: weekly retraining that looks only at the delta (docs/plans/delta-plan.md, step 4, the bullet
"Weekly retraining on the delta"). Switch: configs `brain.retrain_delta` (default false = plain V4b, as before).

The delta is the set of emails where the calculator's first ship is wrong. The professor said: put all the focus
there (docs/tuesday/professor-feedback.md, F7, F9). At run time we cannot see the delta directly, but an overrule
shows it: the operator did not accept our first choice (F5).

Each week this system trains on three kinds of examples:

1. overrules: every email of the week where the operator did not accept our first choice. The target is the
   operator's final choice. Each one is used `surprise_copies` times (as in V4b, default 1).
2. contrast: for each overrule, up to `delta_contrast` (default 1) emails of the SAME customer from the same week
   that the operator accepted. The target is our accepted choice. So the model also sees "this customer, and here
   the usual ship was right". Picked at random with a seed. Each accepted email is used at most once per week.
   No such email: no contrast for that overrule.
3. replay: `replay_per_new` old emails for each example of 1 and 2, drawn at random (seeded as in V4b) from the
   history delta only: the history/train emails where the operator's final choice was not the top-money row
   (argo.models.train2.exceptions), instead of from all history/train.

A week without an overrule trains nothing. Its train event says so ("skipped").
Every train event says what was used: retrain_delta, overrules, contrast, replay, replay_pool.

The wall: this file uses only the request, the operator's reply (accepted or not, the final choice) and the
history records' final choice. All of them are public.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass

from argo.models.system_v4b import V4bSystem
from argo.models.train import Example, history_examples, make_example
from argo.models.train2 import exceptions
from argo.schemas import Feedback, HistoryRecord, Request

SKIPPED = "no overrule this week, so no training"


@dataclass(frozen=True)
class Seen:
    """One stream email with the operator's reply, kept until the end of the week."""

    example: Example  # target: the operator's final choice
    customer: str
    week: int | None


def relabel(ex: Example, kind: str) -> Example:
    return Example(ex.request_id, ex.label, ex.text, kind)


def delta_week(overrules: Sequence[Seen], accepted: Sequence[Seen], per_overrule: int,
               rng: random.Random) -> tuple[list[Example], list[Example]]:  # fmt: skip
    """The week's overrule examples, and the contrast examples: for each overrule, up to `per_overrule` accepted
    emails of the same customer and the same week, picked with `rng`. An accepted email is used at most once."""
    used: set[int] = set()
    contrast = []
    for o in overrules:
        same = [i for i, a in enumerate(accepted) if i not in used and a.customer == o.customer and a.week == o.week]
        for i in rng.sample(same, min(max(0, per_overrule), len(same))):
            used.add(i)
            contrast.append(relabel(accepted[i].example, "contrast"))
    return [relabel(o.example, "overrule") for o in overrules], contrast


def with_copies(overrules: Sequence[Example], copies: int) -> list[Example]:
    """Each overrule, followed by copies - 1 more of it (kind "surprise_copy", as V4b counts them)."""
    out = []
    for ex in overrules:
        out += [ex] + [relabel(ex, "surprise_copy")] * (max(1, copies) - 1)
    return out


class V4bDeltaSystem(V4bSystem):
    """V4b-replay (or V4b-no-replay) with `brain.retrain_delta: true`. Same name, same start adapter and prompt."""

    def __init__(self, *args, delta_contrast: int = 1, **kw):
        super().__init__(*args, **kw)
        self.delta_contrast = max(0, int(delta_contrast))
        self.overrules: list[Seen] = []
        self.accepted: list[Seen] = []

    def start(self, handbook: str, history: list[HistoryRecord], documents, news) -> None:
        super().start(handbook, history, documents, news)
        # replay comes from the history delta only (the same prompt shape as at test time)
        self.history_pool = history_examples(exceptions(history), handbook, rank_column=self.rank_column)

    def learn(self, request: Request, feedback: Feedback) -> None:
        ex = make_example(request, feedback.correct, self.handbook, rank_column=self.rank_column)
        if ex is None:  # the final choice is not in the table: no training target
            return
        seen = Seen(ex, request.customer, request.week)
        (self.accepted if feedback.accepted else self.overrules).append(seen)

    def end_week(self, week: int) -> None:
        if week % self.retrain_every != 0:
            return
        rng = random.Random(f"delta-contrast:{self.seed}:{week}")
        overrules, contrast = delta_week(self.overrules, self.accepted, self.delta_contrast, rng)
        self.overrules, self.accepted = [], []
        info = {"retrain_delta": True, "overrules": len(overrules), "contrast": len(contrast),
                "replay_pool": len(self.history_pool)}  # fmt: skip
        if not overrules:
            self._events.append({"week": week, "examples": 0, "seconds": 0.0, "adapter": self.current_adapter,
                                 "new": 0, "replay": 0, "skipped": SKIPPED, **info})  # fmt: skip
            return
        # V4b.end_week trains on self.pending plus replay from self.history_pool (here: the history delta)
        self.pending = with_copies(overrules, self.surprise_copies) + contrast
        n_events = len(self._events)
        super().end_week(week)
        for ev in self._events[n_events:]:
            ev.update(info)
