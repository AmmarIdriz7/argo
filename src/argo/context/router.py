"""The router: sorts each operator correction into a bin (docs/NIGHT_RUN.md B4.3).

    rule     the operator states a general reason ("this customer does not accept scrubber ships")
             -> the sentence becomes a rule entry in the notebook
    example  no reason, or a vague one ("too far away", "No. Take X.")
             -> the case is saved as an example entry and goes into the next brain training
    nothing  the reason is the calculation (cheaper, too late, too small)
             -> only a normal training example

The router reads only the public message text. Two versions share `route(message) -> bin`:
KeywordRouter (word lists) and LlmRouter (asks a model through a plain callable).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Protocol

from argo.context.notebook import Entry, Notebook
from argo.schemas import NO_SHIP, Feedback, Request

BINS = ("rule", "example", "nothing")

# A general reason that holds beyond this one email: a customer rule, a company rule, a closed port, a sold ship.
RULE_WORDS = ("closed", "memo", "do not work with", "don't work with", "no longer work", "stopped working with",
              "only take", "only accept", "only want", "younger", "too old", "years old", "age limit",
              "does not accept", "doesn't accept", "do not accept", "don't accept", "won't accept", "will not accept",
              "refuse", "claims", "banned", "ban", "blacklist", "scrubber", "sold", "not ours", "policy")  # fmt: skip
# The reason is the calculation that the table already shows.
NOTHING_WORDS = ("usd", "$", "cheaper", "better on", "better result", "better voyage", "break-even", "breakeven",
                 "per tonne", "per ton", "result", "ets", "carbon", "cost", "laycan", "cannot make", "can't make",
                 "won't make", "too late", "in time", "cancelling", "too small", "cannot lift", "can't lift", "intake",
                 "stowage", "capacity", "not one of our ships", "not in our fleet", "don't have")  # fmt: skip


class Router(Protocol):
    name: str

    def route(self, message: str) -> str: ...


def has_any(text: str, words: tuple[str, ...]) -> bool:
    """True if a word list item starts a word of the text: 'ets' finds "ETS" but not "lets", 'ban' finds "banned"."""
    t = text.lower()
    return any(re.search((r"\b" if w[0].isalnum() else "") + re.escape(w), t) for w in words)


class KeywordRouter:
    """Rule words first (they are the most specific), then calculation words, else example."""

    name = "keyword"

    def route(self, message: str) -> str:
        if has_any(message, RULE_WORDS):
            return "rule"
        if has_any(message, NOTHING_WORDS):
            return "nothing"
        return "example"


LLM_PROMPT = """An operator corrected our ship suggestion. Sort the message into one bin and answer with one word.
rule: the operator states a general reason that also holds for other emails (a customer rule, a company rule,
a closed port, a ship that left the fleet).
example: no reason, or a vague one.
nothing: the reason is the calculation (cheaper, better result, too late, too small).

Message: {message}
Bin:"""


class LlmRouter:
    name = "llm"

    def __init__(self, ask: Callable[[str], str]):
        self.ask = ask

    def route(self, message: str) -> str:
        words = self.ask(LLM_PROMPT.format(message=message)).strip().lower().split()
        first = words[0].strip(".,:;\"'") if words else ""
        return first if first in BINS else "example"


def route_feedback(router: Router, feedback: Feedback) -> str:
    """Accepted answers carry no correction."""
    return "nothing" if feedback.accepted else router.route(feedback.message)


def _ship(request: Request, vessel_id: str) -> str:
    if vessel_id == NO_SHIP:
        return "no ship"
    for q in request.table:
        if q.vessel_id == vessel_id:
            return (f"{q.name} (built {q.build_year}, scrubber {'yes' if q.scrubber else 'no'}, "
                    f"ballast {q.ballast_nm:.0f} nm)")  # fmt: skip
    return vessel_id


def example_text(request: Request, proposed: str, feedback: Feedback) -> str:
    c = request.cargo
    route = f"{c.load_port}->{'/'.join(c.discharge_ports)}"
    return (f"{request.customer}, {c.commodity} {route}: we proposed {_ship(request, proposed)}, operator took "
            f"{_ship(request, feedback.correct)}. Said: \"{feedback.message}\"")  # fmt: skip


def route_names(request: Request) -> str:
    """'Santos -> Alexandria' from the port names of the view (codes when a name is missing)."""
    c, names = request.cargo, request.port_names
    return f"{names.get(c.load_port, c.load_port)} -> {', '.join(names.get(p, p) for p in c.discharge_ports)}"


def file_correction(router: Router, request: Request, proposed: str, feedback: Feedback,
                    notebook: Notebook, with_route: bool = False) -> tuple[str, Entry | None]:  # fmt: skip
    """Route one correction and write the entry it calls for. Returns (bin, new entry or None).

    `with_route` puts the voyage's port names into a rule entry ("Acme (Santos -> Alexandria): ..."), so a message
    like "a port on this voyage is closed" matches later requests to that port and is retired when it reopens."""
    b = route_feedback(router, feedback)
    at = request.received_at
    if b == "rule":
        who = f"{request.customer} ({route_names(request)})" if with_route else request.customer
        return b, notebook.add("rule", f"{who}: {feedback.message}", request.request_id, at)
    if b == "example":
        return b, notebook.add("example", example_text(request, proposed, feedback), request.request_id, at)
    return b, None
