"""V3-hand: the trained brain plus a FIXED notebook of hand-written notes (docs/plans/delta-plan.md, step 2).

The question: if the notebook holds good rules, written by a person, does the model use them on the emails where
the calculator is wrong? So the notebook here is fixed. It shows only the notes of one notes file (configs
`brain.hand_notes`, a path relative to the repo). It files nothing from news, documents or corrections, it never
learns from feedback, and it has no router. The brain is frozen, as in V3.

A notes file (YAML):

    notes:
      - id: alexandria-closed
        text: "Alexandria is closed from 2 Oct. Do not offer voyages to Alexandria."
        from: 2026-10-02            # shown only for emails received on or after this day (or 2026-10-16T07:09:00Z)
        until: 2026-11-05           # optional: not shown for emails received on or after this day
        scope: {ports: [Alexandria, EGALY]}   # optional lists customers, ports, ships; none = every email
        source: "news NEWS-0067, available 2 Oct"

When a note is shown: the email's customer is in `customers`, OR one of its load or discharge ports (code or port
name) is in `ports`, OR a ship of its table (name or vessel id) is in `ships`. Case does not matter, but the whole
name must match ("Onne" does not match "Tonnes"). A note with an empty scope is shown to every email.
`until` is not in the first plan of step 2. It is needed for a closed port that opens again: without it the note
"Alexandria is closed" would stay after the reopening news.

Each note becomes one notebook entry of type "rule" (prompt line "[rule] <text>"). A line is never cut: the file
does not load when a line is longer than LINE_CHARS (the same limit as V3, so scripts/look.py rebuilds it).
At most `lines` notes per prompt (configs brain.notebook_lines, 5), and the prompt stays within the token budget of
NotebookKeeper.fit: a note is dropped, the email is never cut. Notes are tried in file order, so the file order is
the priority when a prompt is near its budget: put the notes about one customer or port first, broad notes last.
In the prompt the notes also stand in file order. The prompt is argo.models.prompt.build_prompt, so the config's
prompt_layout and prompt_rank apply as in the other notebook systems.

Log: at start, one notebook "add" event per note (the harness writes them into log.jsonl), and every decision
line has the ids of the notes in its prompt. So scripts/look.py --from-run can rebuild the prompt.

V3-hand-filter (HandFilterSystem): the same notes, but plain code applies every note it can check before the
model is asked (argo.models.system_filter: closed port and blocked customer -> no ship; scrubber, age, ballast limit
and a ship named after "not" -> those rows out of the table). A note that became a filter is not shown to the model
for that email, so the model never reads "do not offer ..." about a table that is already cleaned. The same holds for
a note code has checked that removes nothing on this email (no ship over the ballast limit): the model would read
it as "decline". Only the notes of that email (date and scope as above) can become filters. The model still ranks what is left and reads the notes
code cannot check (for example the EU carbon cost).

Behind the wall: public types only. The notes file is written by people from public material.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from pathlib import Path

import yaml

from argo.context.notebook import Entry
from argo.models.system_filter import FilterMixin, find_filters
from argo.models.system_notebook import LINE_CHARS, NotebookKeeper, NotebookSystem
from argo.schemas import Day, Decision, Document, Feedback, HistoryRecord, NewsItem, Request

SCOPE_KEYS = ("customers", "ports", "ships")
NOTE_KEYS = {"id", "text", "from", "until", "scope", "source"}


def day_start(value) -> datetime:
    """A date from the notes file (YAML date or 'YYYY-MM-DD') as 00:00 UTC of that day. A date with a time
    (2026-10-16T07:09:00Z) keeps its time, so a note can start right after an operator reply; a time without a zone
    is UTC. The time is never cut off: that would show a note up to a day too early."""
    if isinstance(value, str) and len(value) > 10:
        value = datetime.fromisoformat(value)
    if isinstance(value, datetime):
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
    if isinstance(value, str):
        value = date.fromisoformat(value)
    if not isinstance(value, date):
        raise ValueError(f"not a date: {value!r}")
    return datetime.combine(value, time(), UTC)


@dataclass(frozen=True)
class HandNote:
    id: str
    text: str
    start: datetime  # "from" in the file
    until: datetime | None
    customers: frozenset[str]  # all lower case
    ports: frozenset[str]
    ships: frozenset[str]
    source: str

    def entry(self) -> Entry:
        return Entry(id=self.id, type="rule", text=self.text, source=f"hand: {self.source}", created=self.start)

    def shown(self, request: Request) -> bool:
        """Is this note shown for this email? Its date first, then its scope."""
        at = request.received_at
        if at < self.start or (self.until is not None and at >= self.until):
            return False
        if not (self.customers or self.ports or self.ships):
            return True
        c = request.cargo
        codes = [c.load_port, *c.discharge_ports]
        ports = {p.lower() for p in codes} | {request.port_names.get(p, "").lower() for p in codes}
        ships = {x.lower() for q in request.table for x in (q.name, q.vessel_id)}
        return request.customer.lower() in self.customers or bool(ports & self.ports) or bool(ships & self.ships)


def note_from_dict(d: dict, line_chars: int = LINE_CHARS) -> HandNote:
    """One note of the file. Raises ValueError when a field is missing or unknown, or the line is too long."""
    missing = {"id", "text", "from", "source"} - set(d)
    if missing:
        raise ValueError(f"note {d.get('id')!r}: missing {sorted(missing)}")
    unknown = set(d) - NOTE_KEYS
    if unknown:
        raise ValueError(f"note {d['id']!r}: unknown keys {sorted(unknown)}")
    scope = d.get("scope") or {}
    if set(scope) - set(SCOPE_KEYS):
        raise ValueError(f"note {d['id']!r}: unknown scope keys {sorted(set(scope) - set(SCOPE_KEYS))}")
    for k, v in scope.items():  # "customers: Delta Fert" (no brackets) would match single letters, so never
        if not isinstance(v, list):
            raise ValueError(f"note {d['id']!r}: scope {k} must be a list, e.g. {k}: [{v}]")
    words = {k: frozenset(str(x).lower() for x in scope.get(k) or []) for k in SCOPE_KEYS}
    note = HandNote(id=str(d["id"]), text=" ".join(str(d["text"]).split()), start=day_start(d["from"]),
                    until=day_start(d["until"]) if d.get("until") else None, source=str(d["source"]),
                    **words)  # fmt: skip
    if note.until is not None and note.until <= note.start:
        raise ValueError(f"note {note.id!r}: until is not after from")
    if len(note.entry().line()) > line_chars:
        raise ValueError(f"note {note.id!r}: line has {len(note.entry().line())} characters, limit {line_chars}")
    return note


def load_notes(path: Path | str, line_chars: int = LINE_CHARS) -> list[HandNote]:
    """Every note of a notes file, in file order. Ids must be unique."""
    data = yaml.safe_load(Path(path).read_text()) or {}
    notes = [note_from_dict(d, line_chars) for d in data.get("notes") or []]
    ids = [n.id for n in notes]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{path}: two notes have the same id")
    return notes


class HandKeeper(NotebookKeeper):
    """A NotebookKeeper whose notebook holds the hand notes and nothing else. `fit` and `line` are the parent's."""

    def __init__(self, notes: list[HandNote], **kw):
        super().__init__(**kw)
        self.notes = {n.id: n for n in notes}
        self.notebook.entries = [n.entry() for n in notes]
        self.hidden: set[str] = set()  # ids not shown in the prompt (V3-hand-filter: notes already applied)

    def file(self, items) -> None:
        """A fixed notebook: news and documents are not filed."""

    def of_email(self, request: Request) -> list[Entry]:
        """The notes of this email (date and scope), in file order."""
        return [e for e in self.notebook.entries if self.notes[e.id].shown(request)]

    def candidates(self, request: Request) -> list[Entry]:
        """The notes shown for this email, in file order."""
        return [e for e in self.of_email(request) if e.id not in self.hidden]


class HandSystem(NotebookSystem):
    """V3-hand. `decide`, `count_tokens` and `notebook_events` are NotebookSystem's."""

    name = "V3-hand"

    def __init__(self, notes: list[HandNote], *args, **kw):
        super().__init__(*args, **kw)
        self.notes = list(notes)
        self.keeper = self.new_keeper("")

    def new_keeper(self, handbook: str) -> HandKeeper:
        return HandKeeper(self.notes, handbook=handbook, lines=self.lines, line_chars=self.line_chars,
                          rank_column=self.rank_column)  # fmt: skip

    def start(self, handbook: str, history: list[HistoryRecord], documents: list[Document],
              news: list[NewsItem]) -> None:  # fmt: skip
        super().start(handbook, [], [], [])  # the handbook and the ranker only
        self.keeper = self.new_keeper(handbook)
        for e in self.keeper.notebook.entries:  # one "add" line per note in the run log
            self.keeper.record("add", e, e.created)

    def begin_day(self, day: Day) -> None:
        """News and documents of the day are not filed."""

    def learn(self, request: Request, feedback: Feedback) -> None:
        """Feedback changes nothing (not even the usage counter)."""
        self._asked.pop(request.request_id, None)


class HandFilterSystem(FilterMixin, HandSystem):
    """V3-hand-filter: code applies the notes it can check, the model ranks the rest (module docstring)."""

    name = "V3-hand-filter"
    filter_options = {"ballast": True, "full_ship_names": True}

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self._filter_init()

    def filter_entries(self, request: Request) -> list[Entry]:
        """Only the notes of this email: its date and scope (a fixed notebook has every note active)."""
        return self.keeper.of_email(request)

    def decide(self, request: Request) -> Decision:
        """FilterMixin.decide, with every note code has checked for this email kept out of the prompt."""
        f = find_filters(self.filter_entries(request), request, **self.filter_options)
        self.keeper.hidden = set(f.checked)
        try:
            return super().decide(request)
        finally:
            self.keeper.hidden = set()
