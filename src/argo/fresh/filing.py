"""Filing by the model: on which card does an operator sentence belong? (build design 1.5)

The operator says a rule in plain words ("They do not accept ships with a scrubber."). Nothing in the sentence
names the card. So the model is asked one yes/no question per card of this email ("Is this a rule about the
customer Parana Grains?"), and the card with the highest P(yes) gets the sentence. When no card is likely
enough, the sentence goes on no card.

The note that is stored is the sentence as the operator said it. The title of the card says whom "they" means.
Behind the wall: this code sees the request and the operator's message, nothing else.
"""

from __future__ import annotations

from argo.fresh.cards import HOUSE, HOUSE_DISPLAY, Filing, NameIndex, card_key, rule_sentences
from argo.fresh.facts import request_view
from argo.fresh.questions import ScoreModel, filing_prompt, p_yes
from argo.schemas import NO_SHIP, Feedback, Request


def candidates(request: Request, proposed: str, index: NameIndex) -> list[tuple[str, str, str]]:
    """The cards a sentence can go on, as (card key, kind, display name). Only cards of this email: the
    customer, the load port, each discharge port, the ship the system answered, and the house card."""
    out = [(card_key("customer", request.customer), "customer", request.customer)]
    cargo = request.cargo
    for code in dict.fromkeys([cargo.load_port, *cargo.discharge_ports]):
        name = request.port_names.get(code) or index.port_names.get(code, code)
        out.append((card_key("port", code), "port", name))
    if proposed and proposed != NO_SHIP:
        name = next((q.name for q in request.table if q.vessel_id == proposed), None)
        out.append((card_key("ship", proposed), "ship", name or index.ship_names.get(proposed, proposed)))
    out.append((HOUSE, "house", HOUSE_DISPLAY))
    return out


def file_by_model(model: ScoreModel, request: Request, feedback: Feedback, proposed: str, index: NameIndex,
                  file_min: float, log: list[dict] | None = None) -> list[Filing]:  # fmt: skip
    """One Filing per rule sentence of a correction. The candidate with the highest P(yes) gets the sentence
    (the first one when two are equal). Below `file_min` the sentence goes on no card (card "").
    `log`, when given, gets {"sentence", "candidates": [{"card", "p_yes"}], "chosen"} per sentence."""
    if feedback.accepted:
        return []
    view = request_view(request)
    cands = candidates(request, proposed, index)
    ship = next((display for _, kind, display in cands if kind == "ship"), None)
    out = []
    for sentence in rule_sentences(feedback.message):
        ps = [p_yes(model, filing_prompt(view, ship, sentence, kind, display)) for _, kind, display in cands]
        best = max(range(len(cands)), key=lambda i: ps[i])
        card, _, display = cands[best] if ps[best] >= file_min else ("", "", "")
        out.append(Filing(request.request_id, sentence, card, display, request.received_at, "model", round(ps[best], 6)))
        if log is not None:
            log.append({
                "sentence": sentence,
                "candidates": [{"card": c[0], "p_yes": round(p, 6)} for c, p in zip(cands, ps, strict=True)],
                "chosen": card,
            })  # fmt: skip
    return out
