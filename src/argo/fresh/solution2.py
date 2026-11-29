"""Solution 2: the same job in another packaging (plan 7.3, build design 1.5).

One prompt shows the cards and ALL ships of the table (plain facts, in a random order). The model writes one
short line per ship: "<ship>: allowed" or "<ship>: not allowed". Code then takes the ship with the best money
among the allowed ones (the first one in the calculator's order).

The lines are not written freely. For each ship we read one next-word probability, "allowed" against "not",
after the lines so far. The training label is the same text, so training and reading match.

Question 1 ("May we take this request?") is shared with solution 1: it is answered by the solution-1 adapter.
Behind the wall: public types and cards only.
"""

from __future__ import annotations

import json
import random
from collections.abc import Sequence

from argo.fresh.cards import HOUSE, CardView, render_card
from argo.fresh.cases import Case, MadeUpRequest
from argo.fresh.facts import RequestView, ShipFacts, facts_of, limits_in, render_facts, render_request, request_view
from argo.fresh.questions import ScoreModel, answer, p_yes, q1_prompt
from argo.fresh.system import FreshSystem, repo_path
from argo.schemas import NO_SHIP, Request

ALLOWED, NOT_ALLOWED = " allowed", " not"  # one token each after "<ship>:"
S2_TEXT = "For each ship, write one line: <ship>: allowed or <ship>: not allowed."


def s2_prompt(req: RequestView, customer_card: CardView | None, house_card: CardView | None,
              ships: Sequence[tuple[ShipFacts, CardView | None]], seed: int | str) -> tuple[str, list[int]]:  # fmt: skip
    """The cards, the request line, one facts line per ship in a seeded random order, the task.
    Returns the prompt and the shown order (indexes into `ships`). Give a seed that has the request in it
    (for example "20261120:REQ-01234"), so every request gets its own order."""
    order = list(range(len(ships)))
    random.Random(str(seed)).shuffle(order)
    cards = [customer_card, *(ships[i][1] for i in order), house_card]
    cards = [c for c in cards if c is not None and not c.empty]
    limits = limits_in(n.text for c in cards for n in c.notes)
    lines = [render_request(req), *(render_facts(ships[i][0], limits) for i in order)]
    return "\n\n".join([*(render_card(c) for c in cards), "\n".join(lines), S2_TEXT]), order


def s2_line(name: str, allowed: bool) -> str:
    return f"{name}: allowed" if allowed else f"{name}: not allowed"


def s2_answer(names_in_order: Sequence[str], allowed: Sequence[bool]) -> str:
    """The training label: "Nordic Crest: allowed\\nSilver Crest: not allowed" (the chat line is "Answer: " + this)."""
    return "\n".join(s2_line(n, a) for n, a in zip(names_in_order, allowed, strict=True))


def read_allowed_p(model: ScoreModel, prompt: str, names_in_order: Sequence[str]) -> list[float]:
    """P(allowed) per ship, read line by line: each ship is read after the lines chosen so far."""
    lines: list[str] = []
    out = []
    for name in names_in_order:
        cont = " " + "\n".join([*lines, f"{name}:"])
        p = model.p_first(prompt, cont, ALLOWED, NOT_ALLOWED)
        out.append(p)
        lines.append(s2_line(name, p >= 0.5))
    return out


def read_allowed(model: ScoreModel, prompt: str, names_in_order: Sequence[str]) -> list[bool]:
    """Which ships the model allows (P(allowed) of at least 0.5), in the shown order."""
    return [p >= 0.5 for p in read_allowed_p(model, prompt, names_in_order)]


def s2_cases(reqs: Sequence[MadeUpRequest], seed: int) -> list[Case]:
    """One training case per made-up request: the prompt with all its ships, and the lines as the answer."""
    out = []
    for r in reqs:
        prompt, order = s2_prompt(r.view, r.customer_card, r.house_card, [(s.facts, s.card) for s in r.ships],
                                  f"{seed}:{r.group_id}")  # fmt: skip
        label = s2_answer([r.ships[i].facts.name for i in order], [r.ships[i].allowed for i in order])
        out.append(Case(case_id=f"{r.group_id}-s2", question="s2", shape="s2", answer=label, prompt=prompt))
    return out


class Solution2System(FreshSystem):
    """F-S2. Q1 comes from the solution-1 adapter: read from the question log of the solution-1 gate C
    (fc.s2_q1_from) when this email is in it, else asked from the solution-1 model. The ship list is read
    with the solution-2 adapter. Only one model is loaded at a time. Nothing is learned (preset F-S2)."""

    def __init__(self, *args, **kw) -> None:
        super().__init__(*args, **kw)
        self.q1_swaps = 0  # how often the solution-1 model had to be loaded for a Q1
        self._loaded: object = self  # the adapter of the loaded model (self = nothing chosen yet)
        self._q1_log: dict[str, float] | None = None
        self.model_desc = f"{self.fc.model}+{self.fc.s2_adapter or 'base'} (Q1: {self.fc.adapter or 'base'})"

    def fresh_info(self) -> dict:
        return super().fresh_info() | {"s2_adapter": self.fc.s2_adapter, "q1_from": self.fc.s2_q1_from,
                                       "q1_swaps": self.q1_swaps}  # fmt: skip

    def _model_for(self, adapter: str | None) -> ScoreModel:
        """The model with this adapter. Another loaded model is closed first (one model at a time)."""
        if self.score_model is None or self._loaded != adapter:
            self.close_model()
            self.score_model = self.model_factory(adapter)
            self._loaded = adapter
        return self.score_model

    def q1_from_log(self, request_id: str) -> float | None:
        """P(yes) of Q1 for this email in the solution-1 run, or None when it was not asked there."""
        if self._q1_log is None:
            self._q1_log = {}
            path = repo_path(self.fc.s2_q1_from)
            path = path / "questions.jsonl" if path else None
            if path and path.is_file():
                for text in path.read_text().splitlines():
                    line = json.loads(text) if text.strip() else {}
                    if line.get("q") == "q1" and line.get("asked") and line.get("p_yes") is not None:
                        self._q1_log.setdefault(line["request_id"], float(line["p_yes"]))
        return self._q1_log.get(request_id)

    def _q1(self, request: Request, view: RequestView) -> str:
        cards = self.cards.q1_cards(request)
        if not cards:
            self._write_question(request, "q1", cards, None, "yes", adapter=self.fc.adapter)
            return "yes"
        prompt = q1_prompt(view, cards)
        p, tokens, source = self.q1_from_log(request.request_id), 0, "log"
        if p is None:
            source = "model"
            if self._loaded != self.fc.adapter and self.fc.adapter != self.fc.s2_adapter:
                self.q1_swaps += 1
                self.write_fresh_json()
            model = self._model_for(self.fc.adapter)
            p = p_yes(model, prompt)
            tokens = model.count_tokens(prompt)
        ans = answer(p, self.thresholds.q1)
        self._write_question(request, "q1", cards, p, ans, None, tokens, False, prompt,
                             adapter=self.fc.adapter, **{"from": source})  # fmt: skip
        return ans

    def _ranking(self, request: Request) -> list[str]:
        view = request_view(request)
        table = [q.vessel_id for q in request.table]
        if self._q1(request, view) == "no" or not table:
            return [NO_SHIP, *table]
        at = request.received_at
        shown = [{c.kind: c for c in self.cards.q2_cards(request, q)} for q in request.table]  # per ship, no empty card
        if not any(shown):
            # nothing is written about this email: the calculator's ship, the model is not asked
            self._write_question(request, "s2", [], None, "yes", table[0], adapter=self.fc.s2_adapter)
            return [table[0], *table[1:], NO_SHIP]
        customer = next((c["customer"] for c in shown if "customer" in c), None)
        house = next((c[HOUSE] for c in shown if HOUSE in c), None)
        ships = [(facts_of(q, at), c.get("ship")) for q, c in zip(request.table, shown, strict=True)]
        prompt, order = s2_prompt(view, customer, house, ships, f"{self.fc.seed}:{request.request_id}")
        model = self._model_for(self.fc.s2_adapter)
        ps = read_allowed_p(model, prompt, [ships[i][0].name for i in order])
        p_of = dict(zip(order, ps, strict=True))
        tokens = model.count_tokens(prompt)
        chosen = None
        for i, quote in enumerate(request.table):  # one log line per ship, in the calculator's order
            ok = p_of[i] >= 0.5
            self._write_question(request, "s2", list(shown[i].values()), p_of[i], "yes" if ok else "no",
                                 quote.vessel_id, tokens, False, prompt if i == 0 else None,
                                 adapter=self.fc.s2_adapter, shown_at=order.index(i))  # fmt: skip
            if ok and chosen is None:
                chosen = quote.vessel_id
        if chosen is None:
            return [NO_SHIP, *table]
        return [chosen, *(v for v in table if v != chosen), NO_SHIP]
