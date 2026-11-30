"""F-R6, guessed notes: learning from what the operator SENT, never from what he SAID (docs/plans/guess-notes-29nov.md).

F-R6 is F-R2 (a correction goes on the cards at once, no weekly training) with one change: `learn()` never reads
the operator's message. It uses only

* whether the answer was accepted, and which ship the operator sent (or NO_SHIP),
* the public request (customer, load and discharge ports and their names),
* the plain facts of the ships in the table (facts.ShipFacts: scrubber, age, ballast distance),
* what Argo itself answered.

On a correction the code writes CANDIDATE rules from facts that differ. There are five kinds, no more. We took them
from the industry calls; that the operator's rules are of these kinds is an assumption of this experiment:

    scrubber   Argo offered a ship with a scrubber, the operator sent one without      -> customer card
    age        Argo offered an older ship than the one the operator sent               -> customer card
    ballast    Argo offered a ship further away than the one the operator sent         -> house card
    closed     the operator sent no ship: the load port or a discharge port is closed  -> port card
    blocked    the operator sent no ship: we do not quote this customer                -> customer card

When the operator sent no ship, the three ship rules are candidates too, when they rule out every ship of the table.

The MODEL picks: one yes/no question per candidate ("could this rule be the reason?"), read as P(yes). The best
`fresh.guess.keep` candidates (default 1) go on their cards as notes with the source "guess". The model reads a
guessed note like any operator note (cards.render_card shows it as "operator"), with no "maybe".

Confirm or drop. Every correction is kept as evidence on each card it gave a candidate for. When an answer that
had a guessed note in view (shown in one of its questions) is corrected, that guess is dropped and its card is
guessed again: every candidate ever written for that card that the new reply does not break, scored by the sum of
log P(yes) over all corrections kept for that card. When Argo said NO_SHIP and the operator sent a ship, the
guessed "closed" and "blocked" notes on this request's customer and ports are dropped (a reopening), together
with the guesses in view, and nothing new is guessed and no card is guessed again (fixed after run fresh-r6-ext1-1,
which guessed the card again here, against the design). An accepted answer leaves every guess as it is; it is logged as a confirmation.

Everything is written to guesses.jsonl in the run folder. Behind the wall: public types only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

from argo.fresh.cards import GUESS, HOUSE, HOUSE_DISPLAY, card_key
from argo.fresh.facts import RequestView, ShipFacts, facts_of, limits_in, render_facts, render_request, request_view
from argo.fresh.questions import p_yes
from argo.fresh.system import FreshSystem
from argo.schemas import NO_SHIP, Feedback, Request

KINDS = ("scrubber", "age", "ballast", "closed", "blocked")
SHIP_KINDS = ("scrubber", "age", "ballast")
BLOCK_KINDS = ("closed", "blocked")
GUESS_LOG = "guesses.jsonl"
GUESS_INTRO = "The operator corrected an answer."
GUESS_QUESTION = "Could this rule be the reason for the operator's choice? Answer yes or no."
NO_SHIP_LINE = "The operator sent no ship: we do not quote this request."
FLOOR = 1e-6  # log P(yes) of a probability of 0 would be minus infinity


# ---------------------------------------------------------------------------- the rule sentences (the cards' forms)


def scrubber_rule(customer: str) -> str:
    return f"Customer rule for {customer}: they do not accept ships with a scrubber."


def age_rule(customer: str, years: int) -> str:
    return f"Customer rule for {customer}: they only take ships of {years} years or younger."


def ballast_rule(limit_nm: int) -> str:
    return f"House rule: we do not ballast more than {limit_nm:,} nm."


def closed_rule(port_name: str) -> str:
    return f"Port rule for {port_name}: the port is closed, we do not quote there."


def blocked_rule(customer: str) -> str:
    return f"Customer rule for {customer}: we do not quote their cargoes."


def limit_below(ballast_nm: int) -> int:
    """The ballast limit just under a ship's distance, in whole hundreds: 5,230 -> 5,200, 5,200 -> 5,100."""
    return max(0, (ballast_nm - 1) // 100 * 100)


# ---------------------------------------------------------------------------- one correction, without words


@dataclass(frozen=True)
class Correction:
    """What the operator DID on one email. There is no message field: the words are never kept."""

    request_id: str
    at: datetime
    view: RequestView
    customer: str
    ports: tuple[tuple[str, str], ...]  # (LOCODE, name): the load port first, then the discharge ports, each once
    offered: str  # what Argo answered: a vessel id or NO_SHIP
    sent: str  # what the operator sent: a vessel id or NO_SHIP
    ships: tuple[tuple[str, ShipFacts], ...]  # (vessel id, facts) of the table, in the calculator's order

    def facts(self, vessel_id: str) -> ShipFacts | None:
        return next((f for v, f in self.ships if v == vessel_id), None)


def correction_of(request: Request, offered: str, sent: str) -> Correction:
    cargo, names = request.cargo, request.port_names
    codes = list(dict.fromkeys([cargo.load_port, *cargo.discharge_ports]))
    return Correction(
        request_id=request.request_id,
        at=request.received_at,
        view=request_view(request),
        customer=request.customer,
        ports=tuple((c, names.get(c, c)) for c in codes),
        offered=offered,
        sent=sent,
        ships=tuple((q.vessel_id, facts_of(q, request.received_at)) for q in request.table),
    )


@dataclass(frozen=True)
class Candidate:
    """One possible reason for a correction: a rule sentence and the card it goes on."""

    kind: str  # one of KINDS
    card: str
    display: str
    sentence: str
    limit: int | None = None  # the years of an age rule, the nm of a ballast rule
    port: str | None = None  # the LOCODE of a "closed" rule


def _customer_card(c: Correction) -> tuple[str, str]:
    return card_key("customer", c.customer), c.customer


def candidates(c: Correction) -> list[Candidate]:
    """The candidate rules of one correction, from facts that differ (see the module text). Empty when the reply
    gives no fact to guess from (Argo said NO_SHIP, or the two ships do not differ in the three facts)."""
    card, name = _customer_card(c)
    out: list[Candidate] = []
    offered = c.facts(c.offered) if c.offered != NO_SHIP else None
    if offered is None:  # Argo said no ship (or the answer is not known): a reopening adds nothing (drops only)
        return out
    if c.sent != NO_SHIP:
        sent = c.facts(c.sent)
        if sent is None:
            return out
        if offered.scrubber and not sent.scrubber:
            out.append(Candidate("scrubber", card, name, scrubber_rule(name)))
        if offered.age_years > sent.age_years:
            n = offered.age_years - 1
            out.append(Candidate("age", card, name, age_rule(name, n), limit=n))
        if offered.ballast_nm > sent.ballast_nm:
            limit = max(limit_below(offered.ballast_nm), sent.ballast_nm)
            out.append(Candidate("ballast", HOUSE, HOUSE_DISPLAY, ballast_rule(limit), limit=limit))
        return out
    # The operator sent no ship: the ports, the customer, and ship rules that rule out the whole table.
    for code, port_name in c.ports:
        out.append(Candidate("closed", card_key("port", code), port_name, closed_rule(port_name), port=code))
    out.append(Candidate("blocked", card, name, blocked_rule(name)))
    facts = [f for _, f in c.ships]
    if facts and all(f.scrubber for f in facts):
        out.append(Candidate("scrubber", card, name, scrubber_rule(name)))
    youngest = min((f.age_years for f in facts), default=0)
    if youngest - 1 >= 1:
        out.append(Candidate("age", card, name, age_rule(name, youngest - 1), limit=youngest - 1))
    nearest = min((f.ballast_nm for f in facts), default=0)
    if limit_below(nearest) >= 100:
        limit = limit_below(nearest)
        out.append(Candidate("ballast", HOUSE, HOUSE_DISPLAY, ballast_rule(limit), limit=limit))
    return out


def breaks(cand: Candidate, c: Correction) -> bool:
    """True when the operator's reply in `c` breaks this rule: he sent a ship the rule would not allow."""
    if c.sent == NO_SHIP:
        return False
    same_customer = cand.card == _customer_card(c)[0]
    if cand.kind == "closed":
        return cand.port in {code for code, _ in c.ports}
    if cand.kind == "blocked":
        return same_customer
    sent = c.facts(c.sent)
    if sent is None:
        return False
    if cand.kind == "scrubber":
        return same_customer and sent.scrubber
    if cand.kind == "age":
        return same_customer and sent.age_years > (cand.limit or 0)
    if cand.kind == "ballast":
        return sent.ballast_nm > (cand.limit or 0)
    return False


def guess_prompt(c: Correction, sentence: str) -> str:
    """The question for one candidate. The ship lines carry the comparison with the rule's number (as in Q2), so
    the model reads, it does not count. When the operator sent no ship, every ship of the table is listed."""
    limits = limits_in([sentence])
    lines = [GUESS_INTRO, render_request(c.view)]
    offered = c.facts(c.offered)
    if offered is not None:
        lines.append("We offered: " + render_facts(offered, limits))
    if c.sent == NO_SHIP:
        lines.append(NO_SHIP_LINE)
        others = [f for v, f in c.ships if v != c.offered]
        if others:
            lines.append("Other ships in the table:")
            lines += ["- " + render_facts(f, limits) for f in others]
    else:
        sent = c.facts(c.sent)
        lines.append("The operator sent instead: " + (render_facts(sent, limits) if sent else c.sent))
    lines.append(f"Rule: {sentence}")
    return "\n".join(lines) + "\n\n" + GUESS_QUESTION


# ---------------------------------------------------------------------------- the system


class GuessSystem(FreshSystem):
    """F-R6. Everything as FreshSystem (cards, questions, weeks), except `learn()`."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.keep = max(1, int(self.fc.guess_keep))
        self.evidence: dict[str, list[Correction]] = {}  # card -> the corrections that gave it a candidate
        self.pool: dict[str, dict[str, Candidate]] = {}  # card -> every candidate ever written for it, by sentence
        self.p_cache: dict[tuple[str, str], float] = {}  # (request id, sentence) -> P(yes)
        self.guess_cand: dict[str, Candidate] = {}  # note id of a guessed note -> its candidate

    def set_run_dir(self, run_dir) -> None:
        super().set_run_dir(run_dir)
        (self.run_dir / GUESS_LOG).unlink(missing_ok=True)

    def fresh_info(self) -> dict:
        return {**super().fresh_info(), "guess_keep": self.fc.guess_keep}

    # ------------------------------------------------------------------ scoring

    def score(self, c: Correction, sentence: str) -> float:
        """P(yes) of "could this rule be the reason?" for one correction. Asked once per pair, then remembered."""
        key = (c.request_id, sentence)
        if key not in self.p_cache:
            self.p_cache[key] = p_yes(self.ensure_model(), guess_prompt(c, sentence))
        return self.p_cache[key]

    def evidence_score(self, card: str, sentence: str) -> float:
        """The sum of log P(yes) of one candidate over every correction kept for its card."""
        return sum(math.log(max(self.score(c, sentence), FLOOR)) for c in self.evidence.get(card, []))

    # ------------------------------------------------------------------ the notes

    def _guessed_notes(self, at: datetime) -> list:
        return [
            n for card in self.cards.cards() for n in self.cards.notes_on(card) if n.source == GUESS and n.visible(at)
        ]

    def _add_guess(self, cand: Candidate, c: Correction, week: int, event: str, **more) -> None:
        note = self.cards.add(cand.card, cand.display, cand.sentence, GUESS, c.at, origin=c.request_id)
        if note is not None:
            self.guess_cand[note.note_id] = cand
        self._log(GUESS_LOG, {"event": event, "request_id": c.request_id, "week": week, "card": cand.card,
                              "kind": cand.kind, "sentence": cand.sentence, "note_id": note.note_id if note else None,
                              "already_on_card": note is None, **more})  # fmt: skip

    def _reguess(self, card: str, c: Correction, week: int, dropped: str) -> bool:
        """Guess one card again from all its evidence. True when a note was put back on the card."""
        pool = [cand for cand in self.pool.get(card, {}).values() if not breaks(cand, c)]
        if not pool:
            self._log(GUESS_LOG, {"event": "reguess_none", "request_id": c.request_id, "week": week, "card": card,
                                  "dropped": dropped})  # fmt: skip
            return False
        scored = [(self.evidence_score(card, cand.sentence), cand) for cand in pool]
        scored.sort(key=lambda x: (-x[0], KINDS.index(x[1].kind), x[1].sentence))
        best_score, best = scored[0]
        self._add_guess(best, c, week, "reguess", dropped=dropped, same_again=best.sentence == dropped,
                        evidence_n=len(self.evidence.get(card, [])), sum_log_p=round(best_score, 4),
                        pool=[{"sentence": s.sentence, "sum_log_p": round(v, 4)} for v, s in scored])  # fmt: skip
        return True

    # ------------------------------------------------------------------ learn

    def learn(self, request: Request, feedback: Feedback) -> None:
        """The operator's reply. Reads feedback.accepted and feedback.correct, never feedback.message."""
        mine = self._last is not None and self._last[0] == request.request_id
        offered = self._last[1] if mine else ""
        shown = set(self.last_notebook_ids) if mine else set()
        week = request.week or 0
        at = request.received_at
        in_view = [n for n in self._guessed_notes(at) if n.note_id in shown]
        if feedback.accepted:
            if in_view:
                self._log(GUESS_LOG, {"event": "confirm", "request_id": request.request_id, "week": week,
                                      "note_ids": [n.note_id for n in in_view]})  # fmt: skip
            return
        if not offered:  # the answer of this email is not known: nothing to compare
            return
        c = correction_of(request, offered, feedback.correct)
        cands = candidates(c)
        for cand in cands:
            p = self.score(c, cand.sentence)
            self._log(GUESS_LOG, {"event": "candidate", "request_id": c.request_id, "week": week, "offered": offered,
                                  "sent": c.sent, "kind": cand.kind, "card": cand.card, "sentence": cand.sentence,
                                  "p_yes": round(p, 6)})  # fmt: skip
        for card in dict.fromkeys(cand.card for cand in cands):
            self.evidence.setdefault(card, []).append(c)
        for cand in cands:
            self.pool.setdefault(cand.card, {}).setdefault(cand.sentence, cand)

        # Drop: the guesses that were in view of this wrong answer, and on a reopening the guessed blocks.
        drop = list(in_view)
        reopening = offered == NO_SHIP and c.sent != NO_SHIP
        if reopening:
            mine_cards = {_customer_card(c)[0], *(card_key("port", code) for code, _ in c.ports)}
            drop += [n for n in self._guessed_notes(at) if n.card in mine_cards and n not in drop
                     and self.guess_cand.get(n.note_id, Candidate("", "", "", "")).kind in BLOCK_KINDS]  # fmt: skip
        reguessed: set[str] = set()
        for note in drop:
            self.cards.remove([note.note_id])
            self._log(GUESS_LOG, {"event": "drop", "request_id": c.request_id, "week": week, "card": note.card,
                                  "note_id": note.note_id, "sentence": note.text, "reopening": reopening})  # fmt: skip
        for note in drop:  # a reopening adds nothing (Argo said no ship: there is no ship fact to guess from)
            if note.card not in reguessed and not reopening:
                self._reguess(note.card, c, week, note.text)
                reguessed.add(note.card)

        # The new guess of this correction (none on a reopening: candidates() gives none there).
        fresh = [cand for cand in cands if cand.card not in reguessed]
        fresh.sort(
            key=lambda cand: (-self.p_cache[(c.request_id, cand.sentence)], KINDS.index(cand.kind), cand.sentence)
        )
        for cand in fresh[: self.keep]:
            self._add_guess(cand, c, week, "guess", p_yes=round(self.p_cache[(c.request_id, cand.sentence)], 6))
        if not cands and not drop:
            self._log(GUESS_LOG, {"event": "no_candidate", "request_id": c.request_id, "week": week,
                                  "offered": offered, "sent": c.sent})  # fmt: skip
