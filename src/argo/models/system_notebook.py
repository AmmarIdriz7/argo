"""V3 and V4a: the trained brain plus a written notebook (docs/NIGHT_RUN.md B4.2, B4.3).

    V3   notebook filled by the KeywordLibrarian from documents and news as they arrive. No learning from corrections.
    V4a  as V3, plus every correction from `learn` goes through the KeywordRouter:
         rule -> rule entry, example -> example entry, nothing -> nothing.

Both put a short notebook block into the prompt (argo.models.prompt): at most PROMPT_LINES lines picked for the
request, each cut to LINE_CHARS characters, so prompts stay <= 1024 tokens on the 3B tokenizer (lead decision).
Retired entries never reach the prompt (Notebook.active only returns active ones), so "Alexandria reopens" in
week 6 takes the closure out again.

Brain: MlxRanker on the base model with the "notebook adapter" (configs/night.yaml brain.notebook_adapter, trained by
the brain builder with notebook blocks in its prompts, B4.6). `notebook_adapter(cfg, repo)` reads that path; when it
is missing the system runs on the base model and says so (`adapter_note`, and `model_desc` in config.json).

Behind the wall: public types only (argo.schemas public part, argo.context). The ranker is built lazily in `start`
so tests can pass a fake one. Any process that builds the MlxRanker must run through scripts/guard.py (B1a).

`NotebookKeeper` is the shared part (librarian + selection + prompt lines). Training code that wants the same
notebook block as test time can use it on history: `keeper.file(items)` in time order, then `keeper.prompt_lines(r)`.

Optional harness hooks: last_notebook_ids, notebook_events(); brain_changes = False (the brain is frozen).
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from collections.abc import Callable
from datetime import date
from functools import lru_cache
from pathlib import Path

from argo.context.librarian import Item, KeywordLibrarian, Librarian, file_item, from_document, from_news
from argo.context.notebook import Entry, Notebook, log_line, request_keys
from argo.context.router import KeywordRouter, Router, file_correction
from argo.models.prompt import build_prompt, ranking_from_labels
from argo.schemas import Day, Decision, Document, Feedback, HistoryRecord, NewsItem, Prompt, Request

NOTEBOOK_MODEL = "mlx-community/Qwen2.5-3B-Instruct-4bit"  # lead decision after P2
PROMPT_LINES = 5
LINE_CHARS = 240
MAX_CORRECTIONS_IN_PROMPT = 3  # so the facts from news and documents keep room
TOKEN_BUDGET = 1024  # lead decision: prompts <= 1024 tokens (the LoRA max-seq-length)
# The note rule (docs/plans/night-23nov.md, fix 1), off by default. Set from configs `brain.note_rule`
# (argo.eval.systems) and by scripts/train_brain2.py --note-rule. With it, a news or document note that names a
# customer, port or ship we know is shown only on emails with that customer, port or ship. Notes that name none we
# know (a new carbon cost) are always shown. Notes from corrections keep their old limit: they must name the
# email's customer or one of its ports.
NOTE_RULE = {"on": False}


def names_of(request: Request) -> set[str]:
    """Lower-case words of one email that a note can name: customer, ports (code and name), ships (name,
    nickname, id). Public."""
    return {k.lower() for k in request_keys(request)}


def about(text: str, names) -> bool:
    """Does this note text name one of these names, as a whole word? ('Onne' is a port, it is not in 'tonnes'.)"""
    names = frozenset(names)
    return bool(names) and _pattern(names).search(text.lower()) is not None


@lru_cache(maxsize=256)
def _pattern(names: frozenset[str]) -> re.Pattern:
    alts = "|".join(re.escape(k) for k in sorted(names, key=len, reverse=True))
    return re.compile(r"(?<![a-z0-9])(?:" + alts + r")(?![a-z0-9])")


def notebook_adapter(cfg: dict, repo: Path) -> tuple[str | None, str]:
    """(adapter path or None, note). Reads cfg['brain']['notebook_adapter']; a relative path is under `repo`.
    None when the key is missing or the folder has no adapter_config.json (then the base model is used)."""
    raw = ((cfg or {}).get("brain") or {}).get("notebook_adapter")
    if not raw:
        return None, "brain.notebook_adapter not set in config: base model, no adapter"
    path = Path(raw) if Path(raw).is_absolute() else Path(repo) / raw
    if not (path / "adapter_config.json").exists():
        return None, f"notebook adapter {raw} not found (no adapter_config.json): base model, no adapter"
    return str(path), f"notebook adapter {raw}"


def is_correction(e: Entry) -> bool:
    """Entries written from an operator message have the request id as source."""
    return e.source.startswith("REQ")


def in_handbook(item: Item, handbook: str) -> bool:
    """The handbook (and lexicon) text is already in every prompt; do not repeat it in the notebook."""
    text = " ".join(item.text.split())
    return bool(text) and text in " ".join(handbook.split())


class NotebookKeeper:
    """The notebook, the librarian that writes news and documents into it, and the selection for one prompt."""

    def __init__(self, handbook: str = "", librarian: Librarian | None = None, lines: int = PROMPT_LINES,
                 line_chars: int = LINE_CHARS, rank_column: bool = False, note_rule: bool | None = None,
                 known=()):  # fmt: skip
        self.note_rule = NOTE_RULE["on"] if note_rule is None else bool(note_rule)
        self.known: set[str] = set(known)  # names of every email seen so far (see `see`)
        self.handbook = handbook
        self.rank_column = rank_column  # configs brain.prompt_rank: money rank column in the table
        self.librarian = librarian or KeywordLibrarian()
        self.notebook = Notebook()
        self.lines = lines
        self.line_chars = line_chars
        self._events: list[dict] = []
        self.hidden: set[str] = set()  # entry ids kept out of the prompt for the email being decided

    # ------------------------------------------------------------ writing
    def file(self, items: list[Item]) -> None:
        """News and documents in time order. Handbook text is skipped (it is in the prompt already)."""
        for item in sorted(items, key=lambda i: (i.at, i.source)):
            if item.kind != "news" and in_handbook(item, self.handbook):
                continue
            self._events += file_item(self.librarian, item, self.notebook)

    def file_public(self, news: list[NewsItem], documents: list[Document]) -> None:
        self.file([from_document(d) for d in documents] + [from_news(n) for n in news])

    def record(self, op: str, entry: Entry, at) -> None:
        self._events.append(log_line(op, entry, at))

    def events(self) -> list[dict]:
        out, self._events = self._events, []
        return out

    # ------------------------------------------------------------ reading
    def see(self, request: Request) -> None:
        """Remember the names of this email (customer, ports, ships). The note rule needs to know which words are
        names: a note that names a known one is about that customer, port or ship."""
        self.known |= names_of(request)

    def candidates(self, request: Request) -> list[Entry]:
        """Active entries for this request, best first, without repeats; corrections that do not touch the request
        are left out.

        Order: news/document entries that mention the request (customer, port code or name, ship name), then
        corrections that mention its customer or ports (at most MAX_CORRECTIONS_IN_PROMPT), then the newest other
        news/document entries. Newest first inside each group."""
        pool = [e for e in self.notebook.active(request.received_at) if e.id not in self.hidden]
        c = request.cargo
        ports = [c.load_port, *c.discharge_ports]
        voyage = [request.customer, *ports, *(request.port_names.get(p, "") for p in ports)]
        ships = [x for q in request.table for x in (q.name, q.vessel_id)]

        def hits(e: Entry, keys: list[str]) -> bool:
            t = e.text.lower()
            return any(k.lower() in t for k in keys if k and len(k) >= 3)

        newest = sorted(pool, key=lambda e: e.created, reverse=True)
        facts = [e for e in newest if not is_correction(e)]
        hit_facts = [e for e in facts if hits(e, voyage + ships)]
        hit_corr = [e for e in newest if is_correction(e) and hits(e, voyage)][:MAX_CORRECTIONS_IN_PROMPT]
        rest = [e for e in facts if e not in hit_facts]
        if self.note_rule:  # fix 1: a note about another customer, port or ship is not shown
            self.see(request)
            mine = names_of(request)
            rest = [e for e in rest if not about(e.text, self.known) or about(e.text, mine)]
        out: list[Entry] = []
        seen: set[str] = set()
        for e in hit_facts + hit_corr + rest:
            if self.line(e) not in seen:
                seen.add(self.line(e))
                out.append(e)
        return out

    def select(self, request: Request) -> list[Entry]:
        """At most `lines` candidates, in notebook order (no token budget; see `fit`)."""
        ids = {e.id for e in self.candidates(request)[: self.lines]}
        return [e for e in self.notebook.entries if e.id in ids]

    def fit(self, request: Request, handbook: str, count_tokens: Callable[[str], int] | None = None,
            budget: int = TOKEN_BUDGET) -> tuple[list[Entry], Prompt]:  # fmt: skip
        """The entries and the prompt for one request: candidates best first, each kept only while the whole prompt
        stays within `budget` tokens and at most `lines` entries. Entries appear in notebook order.
        `count_tokens(text)` counts the full model input (MlxRanker.encode); without it a rough chars/3 is used."""
        count = count_tokens or estimate_tokens
        chosen: list[Entry] = []
        prompt = build_prompt(request, handbook, rank_column=self.rank_column)
        if count(prompt.text) > budget:
            return [], prompt
        order = {e.id: i for i, e in enumerate(self.notebook.entries)}
        for e in self.candidates(request):
            if len(chosen) == self.lines:
                break
            trial = sorted([*chosen, e], key=lambda x: order[x.id])
            p = build_prompt(request, handbook, [self.line(x) for x in trial], rank_column=self.rank_column)
            if count(p.text) <= budget:
                chosen, prompt = trial, p
        return chosen, prompt

    def line(self, e: Entry) -> str:
        text = e.line()
        return text if len(text) <= self.line_chars else text[: self.line_chars - 3].rstrip() + "..."

    def prompt_lines(self, request: Request, entries: list[Entry] | None = None) -> list[str]:
        entries = self.select(request) if entries is None else entries
        return [self.line(e) for e in entries]


def estimate_tokens(text: str) -> int:
    """Rough token count for tests and fake rankers (the 3B tokenizer gives about 2.8 characters per token here)."""
    return len(text) * 10 // 28 + 30


class NotebookSystem:
    """V3. Subclass V4aSystem adds the router."""

    name = "V3"
    brain_changes = False  # the brain is frozen; retention is asked once, at the start

    def __init__(self, ranker=None, model: str = NOTEBOOK_MODEL, adapter_path: str | None = None,
                 adapter_note: str = "", lines: int = PROMPT_LINES, line_chars: int = LINE_CHARS,
                 rank_column: bool = False):  # fmt: skip
        self.ranker = ranker
        self.rank_column = rank_column  # configs brain.prompt_rank: money rank column in the table
        self.model = model
        self.adapter_path = adapter_path
        self.adapter_note = adapter_note or (f"notebook adapter {adapter_path}" if adapter_path else "base model")
        self.model_desc = model + (f"+{adapter_path}" if adapter_path else "")
        self.lines, self.line_chars = lines, line_chars
        self.handbook = ""
        self.keeper = NotebookKeeper(lines=lines, line_chars=line_chars, rank_column=rank_column)
        self.last_notebook_ids: list[str] = []
        self._asked: dict[str, tuple[str, list[str]]] = {}  # request id -> (our first choice, entry ids used)
        self.bins: Counter = Counter()

    @property
    def notebook(self) -> Notebook:
        return self.keeper.notebook

    def start(
        self, handbook: str, history: list[HistoryRecord], documents: list[Document], news: list[NewsItem]
    ) -> None:
        self.handbook = handbook
        self.keeper = NotebookKeeper(handbook=handbook, lines=self.lines, line_chars=self.line_chars,
                                     rank_column=self.rank_column)
        for r in history:  # the names in the old emails (only the note rule reads them)
            self.keeper.see(r.request)
        self.keeper.file_public(news, documents)
        if self.ranker is None:
            print(f"[{self.name}] {self.adapter_note}", file=sys.stderr, flush=True)
            from argo.models.ranker import MlxRanker

            self.ranker = MlxRanker(self.model, adapter_path=self.adapter_path)

    def begin_day(self, day: Day) -> None:
        self.keeper.file_public(day.news, day.documents)

    def count_tokens(self) -> Callable[[str], int] | None:
        """Exact model-input length when the ranker can tokenize (MlxRanker.encode), else None (rough estimate)."""
        enc = getattr(self.ranker, "encode", None)
        return (lambda text: len(enc(text))) if callable(enc) else None

    def decide(self, request: Request) -> Decision:
        entries, prompt = self.keeper.fit(request, self.handbook, self.count_tokens())
        ids = [e.id for e in entries]
        ranking = ranking_from_labels(self.ranker.rank(prompt), prompt)
        self.last_notebook_ids = ids
        # Bookkeeping only (what we proposed, for learn); the answer does not depend on it.
        self._asked[request.request_id] = (ranking[0], ids)
        return Decision(request_id=request.request_id, system=self.name, ranking=ranking)

    def learn(self, request: Request, feedback: Feedback) -> None:
        proposed, ids = self._asked.pop(request.request_id, (None, []))
        if proposed is not None and proposed == feedback.correct and ids:
            self.notebook.use(ids)  # usage counter for the report, not learning
        if proposed is not None and not feedback.accepted:
            self.correction(request, proposed, feedback)

    def correction(self, request: Request, proposed: str, feedback: Feedback) -> None:
        """V3 does not learn from corrections."""

    def end_day(self, day: date) -> None:
        pass

    def end_week(self, week: int) -> None:
        pass

    def notebook_events(self) -> list[dict]:
        return self.keeper.events()

    def notebook_size(self) -> int:
        return len(self.notebook.active())


class V3System(NotebookSystem):
    name = "V3"


class V4aSystem(NotebookSystem):
    """V3 plus corrections: the KeywordRouter files each one (rule / example / nothing)."""

    name = "V4a"

    def __init__(self, *args, router: Router | None = None, **kw):
        super().__init__(*args, **kw)
        self.router = router or KeywordRouter()

    def correction(self, request: Request, proposed: str, feedback: Feedback) -> None:
        b, entry = file_correction(self.router, request, proposed, feedback, self.notebook, with_route=True)
        self.bins[b] += 1
        if entry is not None:
            self.keeper.record("add", entry, request.received_at)
