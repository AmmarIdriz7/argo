"""The librarian: writes news items and documents into the notebook (docs/NIGHT_RUN.md B4.3).

For each item it decides keep or ignore, the entry type, and which older entries the item cancels
(a port reopens -> the closure entry is retired). It reads only public text and the date.

Two versions share one small interface (`judge`):
* KeywordLibrarian: word lists, no model.
* LlmLibrarian: asks a model through a plain callable `ask(prompt) -> answer`, so the model side can be plugged
  in later without this file importing any model code.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol

from argo.context.notebook import Entry, Notebook, log_line
from argo.schemas import Document, NewsItem

# A port or route stops working.
CLOSE_WORDS = ("closed", "closure", "suspended", "shut", "halted", "no cargo operations", "strike", "blockade",
               "embargo", "avoid calls", "not accepting")  # fmt: skip
# It works again.
OPEN_WORDS = ("reopen", "re-open", "resume", "back to normal", "working normally", "lifted", "open again")
# Our fleet changes.
FLEET_WORDS = ("sold", "acquired", "acquisition", "joins our fleet", "join our fleet", "leaves our fleet",
               "new owners", "renamed")  # fmt: skip
# Capitalised words that are not names.
NOT_NAMES = {"The", "This", "That", "With", "From", "Owners", "Port", "Ports", "Memo", "Today", "Below", "Until",
             "After", "Before", "Argo", "Bulk", "Customer", "Only", "Names"}  # fmt: skip


@dataclass(frozen=True)
class Item:
    """The public part of a news item or a document."""

    source: str
    at: datetime
    text: str
    kind: str  # "news", or the document kind (handbook, lexicon, memo, onboarding, ...)
    title: str = ""


def from_news(n: NewsItem) -> Item:
    return Item(source=n.news_id, at=n.available_at, text=n.text, kind="news")


def from_document(d: Document) -> Item:
    return Item(source=d.doc_id, at=d.available_at, text=d.text, kind=d.kind, title=d.title)


@dataclass
class Verdict:
    keep: bool
    type: str = "fact"
    retires: list[str] = field(default_factory=list)


class Librarian(Protocol):
    name: str

    def judge(self, item: Item, notebook: Notebook) -> Verdict: ...


def has_any(text: str, words: tuple[str, ...]) -> bool:
    t = text.lower()
    return any(w in t for w in words)


def names(text: str) -> set[str]:
    """Capitalised words of 4+ letters, minus common non-names. 'Alexandria: port closed' -> {'Alexandria'}."""
    return {w for w in re.findall(r"[A-Z][\w'-]{3,}", text) if w not in NOT_NAMES}


def entry_text(item: Item) -> str:
    text = " ".join(item.text.split())
    return f"{item.title}: {text}" if item.title else text


class KeywordLibrarian:
    name = "keyword"

    def judge(self, item: Item, notebook: Notebook) -> Verdict:
        if item.kind != "news":
            # Company documents are always kept. Handbooks and memos set rules, unless they report a fleet change.
            is_rule = item.kind in ("handbook", "memo") and not has_any(item.text, FLEET_WORDS)
            return Verdict(keep=True, type="rule" if is_rule else "fact", retires=self.cancels(item, notebook))
        if has_any(item.text, OPEN_WORDS) or has_any(item.text, CLOSE_WORDS) or has_any(item.text, FLEET_WORDS):
            return Verdict(keep=True, type="fact", retires=self.cancels(item, notebook))
        return Verdict(keep=False)

    def cancels(self, item: Item, notebook: Notebook) -> list[str]:
        """An 'open again' item retires the active closure entries that share a name with it."""
        if not has_any(item.text, OPEN_WORDS):
            return []
        mine = names(item.text)
        return [e.id for e in notebook.active(item.at)
                if has_any(e.text, CLOSE_WORDS) and not has_any(e.text, OPEN_WORDS) and names(e.text) & mine]  # fmt: skip


LLM_PROMPT = """You keep the notebook of a ship chartering desk. Read the new item and answer in one line.
Answer "KEEP fact", "KEEP rule" or "IGNORE". Keep only items that change which ship we may offer
(a port closes or reopens, a ship joins or leaves the fleet, a customer rule, a company rule).
If the item cancels notebook entries, add "RETIRE <id>" for each, e.g. "KEEP fact RETIRE fact-N-1".

Notebook:
{notebook}

New item ({kind}, {date}):
{text}

Answer:"""


class LlmLibrarian:
    """Asks a model. `ask` gets the prompt and returns the model's text."""

    name = "llm"

    def __init__(self, ask: Callable[[str], str]):
        self.ask = ask

    def prompt(self, item: Item, notebook: Notebook) -> str:
        lines = [f"{e.id}: {e.line()}" for e in notebook.active(item.at)]
        return LLM_PROMPT.format(notebook="\n".join(lines) or "(empty)", kind=item.kind,
                                 date=item.at.date().isoformat(), text=entry_text(item))  # fmt: skip

    def judge(self, item: Item, notebook: Notebook) -> Verdict:
        return parse_answer(self.ask(self.prompt(item, notebook)), {e.id for e in notebook.active(item.at)})


def parse_answer(answer: str, known_ids: set[str]) -> Verdict:
    """'KEEP rule RETIRE fact-N-1' -> Verdict(True, 'rule', ['fact-N-1']). Anything unclear means IGNORE."""
    words = answer.split()
    if not words or words[0].upper() != "KEEP":
        return Verdict(keep=False)
    kind = words[1].lower() if len(words) > 1 and words[1].lower() in ("fact", "rule") else "fact"
    retires = [words[i + 1] for i, w in enumerate(words[:-1]) if w.upper() == "RETIRE" and words[i + 1] in known_ids]
    return Verdict(keep=True, type=kind, retires=retires)


def file_item(librarian: Librarian, item: Item, notebook: Notebook) -> list[dict]:
    """Judge one item and apply the verdict to the notebook. Returns the notebook log lines (B3 run format)."""
    v = librarian.judge(item, notebook)
    if not v.keep:
        return []
    out = []
    retired: list[Entry] = [notebook.retire(eid) for eid in v.retires]
    out += [log_line("retire", e, item.at) for e in retired]
    entry = notebook.add(v.type, entry_text(item), item.source, item.at, replaces=v.retires[0] if v.retires else None)
    out.append(log_line("add", entry, item.at))
    return out
