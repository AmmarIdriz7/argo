"""`ask` callables for LlmRouter and LlmLibrarian (argo.context) that use a local model ranker (docs/NIGHT_RUN.md B4.3).

No free text: the ask turns the stub's prompt into a short multiple-choice question and reads the log-probability of
each answer letter with the ranker (MlxRanker.rank on a RankPrompt), then answers in the word format the stub parses.

    router_ask(get_ranker)     -> ask(prompt) -> "rule" | "example" | "nothing"
    librarian_ask(get_ranker)  -> ask(prompt) -> "IGNORE" | "KEEP fact" | "KEEP rule" [+ " RETIRE <id>"]

`get_ranker()` returns the current ranker (so a system can swap adapters). Behind the wall: text only.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from argo.models.ranker import NO_SHIP_LABEL, OPTION_LABELS, RankPrompt

ROUTER_BINS = {"A": "rule", "B": "example", "C": "nothing"}
LIB_KEEP = {"A": "IGNORE", "B": "KEEP fact", "C": "KEEP rule"}
MAX_LINE = 200  # notebook lines in the librarian question
MAX_LINES = 15
MAX_ITEM = 1500  # characters of the new item
LETTER = "Reply with one letter."


def top(ranker, text: str, labels) -> str:
    return ranker.rank(RankPrompt(text=text, labels=tuple(labels)))[0]


def router_ask(get_ranker: Callable[[], object]) -> Callable[[str], str]:
    def ask(prompt: str) -> str:
        head = prompt.rsplit("Bin:", 1)[0].rstrip()
        text = f"{head}\n\nAnswer A for rule, B for example, C for nothing. {LETTER}"
        return ROUTER_BINS[top(get_ranker(), text, ROUTER_BINS)]

    return ask


ENTRY = re.compile(r"^(\S+): (\[.*)$")


def parse_librarian_prompt(prompt: str) -> tuple[list[tuple[str, str]], str]:
    """(notebook entries as (id, line), the new item block) from argo.context.librarian.LLM_PROMPT."""
    nb = prompt.split("Notebook:\n", 1)[1].split("\n\nNew item", 1)[0]
    entries = [(m.group(1), m.group(2)) for m in map(ENTRY.match, nb.splitlines()) if m]
    item = "New item" + prompt.split("\n\nNew item", 1)[1].rsplit("Answer:", 1)[0].rstrip()
    return entries, item


def cut(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 3] + "..."


def librarian_ask(get_ranker: Callable[[], object]) -> Callable[[str], str]:
    def ask(prompt: str) -> str:
        entries, item = parse_librarian_prompt(prompt)
        entries = entries[-MAX_LINES:]
        item = cut(item, MAX_ITEM)
        nb = "\n".join(f"- {cut(line, MAX_LINE)}" for _, line in entries) or "(empty)"
        ranker = get_ranker()
        q1 = ("You keep the notebook of a ship chartering desk. Keep only items that change which ship we may offer "
              "(a port closes or reopens, a ship joins or leaves the fleet, a customer rule, a company rule).\n\n"
              f"Notebook:\n{nb}\n\n{item}\n\n"
              f"Answer A to ignore the item, B to keep it as a fact, C to keep it as a rule. {LETTER}")  # fmt: skip
        verdict = LIB_KEEP[top(ranker, q1, LIB_KEEP)]
        if verdict == "IGNORE" or not entries:
            return verdict
        options = entries[-len(OPTION_LABELS):]
        letters = OPTION_LABELS[: len(options)]
        listed = "\n".join(f"{a}: {cut(line, MAX_LINE)}" for a, (_, line) in zip(letters, options, strict=True))
        q2 = (f"{item}\n\nDoes the new item cancel one of these notebook entries (for example a port reopens after "
              f"a closure)?\n{listed}\n{NO_SHIP_LABEL}: none of them\n{LETTER}")  # fmt: skip
        pick = top(ranker, q2, [*letters, NO_SHIP_LABEL])
        if pick == NO_SHIP_LABEL:
            return verdict
        return f"{verdict} RETIRE {options[letters.index(pick)][0]}"

    return ask
