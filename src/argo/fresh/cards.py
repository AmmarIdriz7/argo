"""The cards: the notebook of the fresh system (plan 6.3, build design 1.1).

A card is one page of the notebook. There are four kinds: one card per customer, per port and per ship, and
one card with the house rules. A note is one line on a card. Every note keeps its date, so a card can be read
"as of" the time of an email.

A card can also carry a mark. The mark says only THAT the card was trained into the weights, and since when.
It stores no note text. A marked card with no notes is still put on the table, with its title only, so the
model is asked and can answer from its weights (decision D0).

Old notes (PLAN_ABLATION.md change 2): the operator's reasons in the old emails can be filed at the start, the
same way as a correction of the test weeks, dated at the old email. They get the source "history", not
"operator": they are on the cards from the first day in every run, so nothing that takes the operator's notes
away (weekly training's closed book, drop_source("operator")) takes them away.

Behind the wall: this file sees only public types (Request, Feedback, HistoryRecord, ShipQuote) and plain text.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

from argo.schemas import Feedback, HistoryRecord, Request, ShipQuote

if TYPE_CHECKING:
    from argo.models.system_hand import HandNote

CARD_KINDS = ("customer", "port", "ship", "house")
HOUSE = "house"
HOUSE_DISPLAY = "House rules"
OPERATOR = "operator"  # the source of a correction of the test weeks
HISTORY = "history"  # the source of an old note: the operator's reason in an old email, filed at the start
GUESS = "guess"  # the source of a guessed note (F-R6, argo.fresh.guess); the model reads it as "operator"
TITLES = {"customer": "Customer card", "port": "Port card", "ship": "Ship card"}
LONG_AGO = datetime.min.replace(tzinfo=UTC)  # start of a hand note that is shown at every date (gate B)

# Short forms that end with a period but do not end a sentence.
ABBREVIATIONS = ("e.g.", "i.e.", "approx.", "vs.", "ca.", "incl.", "excl.")
KEY = re.compile(r"^\s*(?:(customer|port) rule for (.+?)|(house) rule)\s*:\s*", re.IGNORECASE)
# Sentences of an operator message that never carry a rule (build design 1.8, the operator's sentences).
NO_RULE = [re.compile(p, re.IGNORECASE) for p in (
    r"no\.?",
    r"take [^,:]+",
    r"go with [^,:]+",
    r"[^,:]+ earns more\.?",
    r"we can do this one with [^,:]+",
    r"no ship for this one\.?",
)]  # fmt: skip
END_WORDS = ("reopen", "until", "temporar")
# Words of a sentence about a state that can come back (a port closes, opens, closes again).
STATE_WORDS = ("closed", "suspend", "no cargo operations", "reopen", "resum")
log = logging.getLogger(__name__)


def _clean(text: str) -> str:
    """Whitespace collapsed to single spaces."""
    return " ".join(str(text).split())


def card_key(kind: str, ident: str = "") -> str:
    """The key of a card: "customer:<lower name>", "port:<LOCODE upper>", "ship:<vessel_id>", "house"."""
    if kind == HOUSE:
        return HOUSE
    if kind == "customer":
        return f"customer:{_clean(ident).lower()}"
    if kind == "port":
        return f"port:{ident.strip().upper()}"
    if kind == "ship":
        return f"ship:{ident.strip()}"
    raise ValueError(f"unknown card kind {kind!r}")


def kind_of(card: str) -> str:
    """The kind of a card key ("customer:parana grains" -> "customer")."""
    kind = card.split(":", 1)[0]
    if kind not in CARD_KINDS:
        raise ValueError(f"unknown card key {card!r}")
    return kind


def _iso(t: datetime | None) -> str | None:
    return None if t is None else t.isoformat()


def _time(s: str | None) -> datetime | None:
    return None if s is None else datetime.fromisoformat(s)


# ---------------------------------------------------------------------------- notes, filings, views


@dataclass(frozen=True)
class Note:
    """One line on a card."""

    note_id: str  # "<card key>#<n>", n counts from 1 per card
    card: str
    text: str
    source: str  # "handbook", a document kind ("memo", ...), "news", "operator", "history" (an old note) or
    #              "note" (a hand note)
    start: datetime
    until: datetime | None
    origin: str  # doc id, news id, request id or hand note id

    def visible(self, at: datetime) -> bool:
        return self.start <= at and (self.until is None or at < self.until)

    def to_dict(self) -> dict:
        return {**asdict(self), "start": _iso(self.start), "until": _iso(self.until)}

    @classmethod
    def from_dict(cls, d: dict) -> Note:
        return cls(note_id=d["note_id"], card=d["card"], text=d["text"], source=d["source"],
                   start=_time(d["start"]), until=_time(d.get("until")), origin=d.get("origin", ""))  # fmt: skip


@dataclass(frozen=True)
class Filing:
    """One operator sentence and the card it goes on. Made by the key way (code) or by the model."""

    request_id: str
    sentence: str
    card: str  # "" = the sentence goes on no card
    display: str
    at: datetime
    way: str  # "key" | "model"
    p_yes: float | None = None

    def to_dict(self) -> dict:
        return {**asdict(self), "at": _iso(self.at)}


@dataclass(frozen=True)
class CardView:
    """A card as it is read at one time: its visible notes, and whether it carries a visible mark."""

    key: str
    kind: str
    display: str
    notes: tuple[Note, ...]
    marked: bool = False

    @property
    def empty(self) -> bool:
        """No notes and no mark. A marked card with no notes is NOT empty."""
        return not self.notes and not self.marked

    def without_notes(self) -> CardView:
        """The same card with its title only (the closed-book shape of a trained card)."""
        return replace(self, notes=(), marked=True)

    @classmethod
    def made_up(cls, kind: str, display: str, notes: Sequence[tuple[str, str, datetime]],
                marked: bool = False) -> CardView:  # fmt: skip
        """A card for practice cases, from (text, source, start) triples."""
        key = HOUSE if kind == HOUSE else f"{kind}:{display.lower()}"
        made = [Note(f"{key}#{i}", key, _clean(text), source, start, None, "madeup")
                for i, (text, source, start) in enumerate(notes, 1)]  # fmt: skip
        made.sort(key=lambda n: (n.start, _number(n)))
        return cls(key=key, kind=kind, display=display, notes=tuple(made), marked=marked)


def _number(note: Note) -> int:
    return int(note.note_id.rsplit("#", 1)[1])


def render_card(view: CardView) -> str:
    """The card as prompt text. An empty card gives "". A marked card with no notes gives its title only."""
    if view.empty:
        return ""
    title = "House rules:" if view.kind == HOUSE else f"{TITLES[view.kind]}, {view.display}:"
    lines = [f"- {n.start.day} {n.start:%b}, {OPERATOR if n.source == GUESS else n.source}: {n.text}" for n in view.notes]
    return "\n".join([title, *lines])


# ---------------------------------------------------------------------------- sentences


def split_sentences(text: str) -> list[str]:
    """Split on newlines and on . ! ? followed by whitespace. "46.50" and "e.g." stay whole."""
    out: list[str] = []
    for line in str(text).splitlines():
        current = ""
        for part in re.split(r"(?<=[.!?])\s+", line.strip()):
            current = f"{current} {part}" if current else part
            if not current.lower().endswith(ABBREVIATIONS):
                out.append(current)
                current = ""
        if current:
            out.append(current)
    return [s for s in (_clean(x) for x in out) if s]


def parse_rule_sentence(sentence: str) -> tuple[str, str] | None:
    """("customer", name), ("port", name) or ("house", "") from the first words of a sentence, else None."""
    m = KEY.match(sentence)
    if not m:
        return None
    if m.group(3):
        return (HOUSE, "")
    return (m.group(1).lower(), _clean(m.group(2)))


def rule_sentences(message: str) -> list[str]:
    """The sentences of an operator message that may carry a rule. Which card they belong on is not decided here."""
    return [s for s in split_sentences(message) if not any(p.fullmatch(s.rstrip(".")) or p.fullmatch(s) for p in NO_RULE)]


def _bare(sentence: str) -> str:
    return _clean(KEY.sub("", _clean(sentence).lower(), count=1)).rstrip(".").strip()


def same_sentence(a: str, b: str) -> bool:
    """Equal after: lower case, whitespace collapsed, final period dropped, leading key dropped."""
    return _bare(a) == _bare(b)


# ---------------------------------------------------------------------------- names


@dataclass(frozen=True)
class Mentions:
    customers: tuple[str, ...] = ()  # display names
    ports: tuple[str, ...] = ()  # LOCODEs
    ships: tuple[str, ...] = ()  # vessel ids

    def __bool__(self) -> bool:
        return bool(self.customers or self.ports or self.ships)


@lru_cache(maxsize=4096)
def _word(name: str) -> re.Pattern:
    return re.compile(rf"(?<!\w){re.escape(name)}(?!\w)")


@dataclass
class NameIndex:
    """The names the system has seen in public requests: customers, ports and ships."""

    customers: dict[str, str] = field(default_factory=dict)  # lower name -> display name
    ports: dict[str, str] = field(default_factory=dict)  # lower name or lower LOCODE -> LOCODE
    port_names: dict[str, str] = field(default_factory=dict)  # LOCODE -> display name
    ships: dict[str, str] = field(default_factory=dict)  # lower name -> vessel id
    ship_names: dict[str, str] = field(default_factory=dict)  # vessel id -> display name

    def add_request(self, request: Request) -> bool:
        """Learn the names of one request. True when a new name was learned."""
        before = (len(self.customers), len(self.ports), len(self.ships))
        self.customers.setdefault(_clean(request.customer).lower(), request.customer)
        cargo = request.cargo
        for code in {cargo.load_port, *cargo.discharge_ports, *request.port_names}:
            name = request.port_names.get(code)
            self.ports.setdefault(code.lower(), code)
            if name:
                self.ports.setdefault(name.lower(), code)
                self.port_names.setdefault(code, name)
        for quote in request.table:
            self.ships.setdefault(quote.name.lower(), quote.vessel_id)
            self.ship_names.setdefault(quote.vessel_id, quote.name)
        return (len(self.customers), len(self.ports), len(self.ships)) != before

    def mentions(self, sentence: str) -> Mentions:
        """Which known names a sentence has, as whole words, any case. The longest name is taken first and its
        letters are used up, so a port name inside a ship name does not count as the port."""
        text = sentence.lower()
        names = [(n, "customer", d) for n, d in self.customers.items()]
        names += [(n, "port", c) for n, c in self.ports.items()]
        names += [(n, "ship", v) for n, v in self.ships.items()]
        found: dict[str, list[str]] = {"customer": [], "port": [], "ship": []}
        for name, kind, ident in sorted(names, key=lambda x: (-len(x[0]), x[1], x[0])):
            if name and _word(name).search(text):
                text = _word(name).sub(" " * len(name), text)
                if ident not in found[kind]:
                    found[kind].append(ident)
        return Mentions(tuple(sorted(found["customer"])), tuple(sorted(found["port"])), tuple(sorted(found["ship"])))


# ---------------------------------------------------------------------------- the book


class CardBook:
    """All cards of one system: notes, marks, and the sentences that could not be filed yet."""

    def __init__(self) -> None:
        self._notes: dict[str, list[Note]] = {}
        self._display: dict[str, str] = {}
        self._marks: dict[str, datetime] = {}
        self._count: dict[str, int] = {}  # highest note number used per card (never reused, saved in to_json)
        self.unfiled: list[dict] = []  # {"text", "source", "start", "origin"}: sentences that name nothing yet
        self.unresolved: list[dict] = []  # {"id", "kind", "scope"}: hand note scopes the index did not know
        self._events: list[dict] = []

    # --- filing (plan 6.3) ---

    def add(self, card: str, display: str, text: str, source: str, start: datetime,
            until: datetime | None = None, origin: str = "") -> Note | None:  # fmt: skip
        """Put one note on a card. None when the same sentence can already be read on this card at `start`
        (stored once). A copy that cannot be read at `start` (it ended, or it starts later) does not count.
        A state sentence (a port closes) is stored again when a newer note stands on the card after the old
        copy: the port opened in between, so the card must not end with "reopens" while the port is closed."""
        kind_of(card)
        text = _clean(text)
        if not text:
            return None
        seen = sorted((n for n in self._notes.get(card, []) if n.visible(start)), key=lambda n: (n.start, _number(n)))
        same = [i for i, n in enumerate(seen) if same_sentence(n.text, text)]
        if same:
            is_state = any(w in text.lower() for w in STATE_WORDS)
            if not is_state or same[-1] == len(seen) - 1:
                return None
        self._name(card, display)
        self._count[card] = self._count.get(card, 0) + 1
        note = Note(f"{card}#{self._count[card]}", card, text, source, start, until, origin)
        self._notes.setdefault(card, []).append(note)
        self._events.append({"op": "add", "entry": note.to_dict()})
        return note

    def _name(self, card: str, display: str) -> None:
        """Keep the name for the card's title. A name that is only the key again (the LOCODE, the lower-case
        customer name) is not kept, so a real name that comes later is taken."""
        if card == HOUSE:
            return
        part = card.split(":", 1)[1]
        if display and display != part and self._display.get(card) in (None, part):
            self._display[card] = display

    def _file_sentence(self, sentence: str, source: str, start: datetime, origin: str,
                       index: NameIndex) -> list[Note] | None:  # fmt: skip
        """One sentence of a document or the news. None when it names nothing (so it stays unfiled)."""
        m = index.mentions(sentence)
        if not m:
            return None
        targets = [(card_key("customer", c), c) for c in m.customers]
        targets += [(card_key("port", p), index.port_names.get(p, p)) for p in m.ports]
        if not m.customers:  # a ship sentence that names a customer is about the customer
            targets += [(card_key("ship", v), index.ship_names.get(v, v)) for v in m.ships]
        notes = [self.add(card, display, sentence, source, start, origin=origin) for card, display in targets]
        return [n for n in notes if n is not None]

    def file_text(self, text: str, source: str, start: datetime, origin: str, index: NameIndex) -> list[Note]:
        """File a document, a news item or the handbook, sentence by sentence. Returns the new notes."""
        out: list[Note] = []
        for sentence in split_sentences(text):
            notes = self._file_sentence(sentence, source, start, origin, index)
            if notes is None:
                if not any(same_sentence(u["text"], sentence) for u in self.unfiled):
                    self.unfiled.append({"text": sentence, "source": source, "start": start, "origin": origin})
            else:
                out += notes
        return out

    def refile(self, index: NameIndex) -> list[Note]:
        """Try the unfiled sentences again, after the index learned a new name."""
        out: list[Note] = []
        still: list[dict] = []
        for u in self.unfiled:
            notes = self._file_sentence(u["text"], u["source"], u["start"], u["origin"], index)
            if notes is None:
                still.append(u)
            else:
                out += notes
        self.unfiled = still
        return out

    def plan_correction(self, request: Request, feedback: Feedback, index: NameIndex) -> list[Filing]:
        """The KEY way: the first words of each rule sentence say which card it belongs on. Changes nothing."""
        if feedback.accepted:
            return []
        out = []
        for sentence in rule_sentences(feedback.message):
            card, display = "", ""
            parsed = parse_rule_sentence(sentence)
            if parsed and parsed[0] == HOUSE:
                card, display = HOUSE, HOUSE_DISPLAY
            elif parsed and parsed[0] == "customer":
                card = card_key("customer", parsed[1])
                display = index.customers.get(parsed[1].lower(), parsed[1])
            elif parsed and parsed[0] == "port":
                by_name = {name.lower(): code for code, name in request.port_names.items()}
                code = by_name.get(parsed[1].lower()) or index.ports.get(parsed[1].lower())
                if code:
                    card = card_key("port", code)
                    display = request.port_names.get(code) or index.port_names.get(code, parsed[1])
            out.append(Filing(request.request_id, sentence, card, display, request.received_at, "key"))
        return out

    def apply_filings(self, filings: Sequence[Filing], source: str = OPERATOR) -> list[Note]:
        """Add every filing that has a card as a note (an operator note, unless `source` says otherwise).
        Returns the new notes."""
        notes = [self.add(f.card, f.display, f.sentence, source, f.at, origin=f.request_id)
                 for f in filings if f.card]  # fmt: skip
        return [n for n in notes if n is not None]

    def file_history(self, history: Sequence[HistoryRecord], index: NameIndex) -> list[Note]:
        """The operator's notes of old emails, each on its card the KEY way, exactly as a correction of the test
        weeks is filed (plan_correction), dated at the old email's time and with the source "history". A record
        without a note is skipped, and a sentence without a key goes on no card. Returns the new notes. Changes
        no mark.

        The old emails are filed in time order, whatever order they come in. So a rule that many old emails say
        is stored once, dated at the first email that said it. (A note is only "already there" when it can be
        read at the time of the email: filed late first, the rule would be stored twice.)"""
        out: list[Note] = []
        for record in sorted(history, key=lambda r: r.request.received_at):
            if record.operator_note:
                said = Feedback(request_id=record.request.request_id, accepted=False, correct=record.chosen,
                                message=record.operator_note)  # fmt: skip
                out += self.apply_filings(self.plan_correction(record.request, said, index), source=HISTORY)
        return out

    def is_repeat(self, filing: Filing) -> bool:
        """A repeat mistake: the rule was already on the card (a visible note with the same sentence), or the
        card was already trained (a mark) when this correction came. An old note counts too: the operator said
        that rule before, in an old email (PLAN_CENTRAL.md: "although the operator has already explained that
        rule once")."""
        if not filing.card:
            return False
        mark = self._marks.get(filing.card)
        if mark is not None and mark <= filing.at:
            return True
        return any(n.visible(filing.at) and same_sentence(n.text, filing.sentence)
                   for n in self._notes.get(filing.card, []))  # fmt: skip

    def file_hand_notes(self, notes: Sequence[HandNote], index: NameIndex, always: Sequence[str] = ()) -> list[Note]:
        """File hand-written notes by their scope: customers, ports, ships; a note with no scope is a house rule.
        Add the history requests to the index first, so it knows the names. A port or ship the index does not
        know is skipped (except a port given as a 5-letter LOCODE); it is written to `self.unresolved` and to
        the log, never dropped without a word. A customer the index does not know gets a card without a title
        name; the real name is taken when the first request of that customer comes."""
        out: list[Note | None] = []
        for note in notes:
            start = LONG_AGO if note.id in always else note.start
            targets: list[tuple[str, str]] = []
            missed: list[tuple[str, str]] = []
            for c in sorted(note.customers):
                targets.append((card_key("customer", c), index.customers.get(_clean(c).lower(), "")))
            for p in sorted(note.ports):
                code = index.ports.get(p.lower()) or (p.upper() if len(p) == 5 and p.isalpha() else None)
                if code:
                    targets.append((card_key("port", code), index.port_names.get(code, "")))
                else:
                    missed.append(("port", p))
            ids = {v.lower(): v for v in index.ship_names}
            for s in sorted(note.ships):
                vessel = index.ships.get(s.lower()) or ids.get(s.lower())
                if vessel:
                    targets.append((card_key("ship", vessel), index.ship_names.get(vessel, vessel)))
                else:
                    missed.append(("ship", s))
            for kind, scope in missed:
                self.unresolved.append({"id": note.id, "kind": kind, "scope": scope})
                log.warning("hand note %s: %s %r is not known, not filed there", note.id, kind, scope)
            if not (note.customers or note.ports or note.ships):
                targets.append((HOUSE, HOUSE_DISPLAY))
            for card, display in dict(targets).items():
                out.append(self.add(card, display, note.text, "note", start, until=note.until, origin=note.id))
        return [n for n in out if n is not None]

    # --- the trained-card mark (D0) ---

    def mark(self, card: str, display: str, start: datetime) -> bool:
        """Remember THAT this card was trained, from `start` on. Keeps the earliest start. True when new."""
        kind_of(card)
        self._name(card, display)
        old = self._marks.get(card)
        if old is None or start < old:
            self._marks[card] = start
            self._events.append({"op": "mark", "entry": {"card": card, "start": _iso(start)}})
        return old is None

    def marks(self) -> dict[str, datetime]:
        return dict(self._marks)

    # --- reading ---

    def display_of(self, card: str) -> str:
        """The name shown in the card's title. Falls back to the key when no name was ever given."""
        if card == HOUSE:
            return HOUSE_DISPLAY
        return self._display.get(card) or card.split(":", 1)[1]

    def _view(self, card: str, at: datetime, display: str = "") -> CardView:
        notes = sorted((n for n in self._notes.get(card, []) if n.visible(at)), key=lambda n: (n.start, _number(n)))
        mark = self._marks.get(card)
        self._name(card, display)  # a card filed before its name was known learns the name here
        name = display if display and card != HOUSE else self.display_of(card)
        return CardView(card, kind_of(card), name, tuple(notes), marked=mark is not None and mark <= at)

    def view(self, card: str, at: datetime) -> CardView:
        """The card as of `at`: visible notes, oldest first, and whether a mark is visible."""
        return self._view(card, at)

    def q1_cards(self, request: Request) -> list[CardView]:
        """Cards for question 1: the customer, the load port, each discharge port. Empty cards are dropped."""
        at, cargo = request.received_at, request.cargo
        views = [self._view(card_key("customer", request.customer), at, request.customer)]
        for code in dict.fromkeys([cargo.load_port, *cargo.discharge_ports]):
            views.append(self._view(card_key("port", code), at, request.port_names.get(code, "")))
        return [v for v in views if not v.empty]

    def q2_cards(self, request: Request, quote: ShipQuote) -> list[CardView]:
        """Cards for question 2: the customer, this ship, the house rules. Empty cards are dropped."""
        at = request.received_at
        views = [
            self._view(card_key("customer", request.customer), at, request.customer),
            self._view(card_key("ship", quote.vessel_id), at, quote.name),
            self._view(HOUSE, at),
        ]
        return [v for v in views if not v.empty]

    def notes_on(self, card: str) -> list[Note]:
        """All notes of a card, visible or not."""
        return list(self._notes.get(card, []))

    def changed_cards(self, since: datetime, until: datetime) -> list[str]:
        """Card keys that got any note with since <= start < until, sorted."""
        return sorted(c for c, notes in self._notes.items() if any(since <= n.start < until for n in notes))

    def has_known_end(self, card: str, at: datetime) -> bool:
        """True when the card's rule is a state that ends: every port card (a closure ends, the end comes as
        news), a visible note with an end date, or a visible note that says "reopen", "until" or "temporar"."""
        if kind_of(card) == "port":
            return True
        seen = [n for n in self._notes.get(card, []) if n.visible(at)]
        return any(n.until is not None or any(w in n.text.lower() for w in END_WORDS) for n in seen)

    # --- removing and copying ---

    def remove(self, note_ids: Iterable[str]) -> list[Note]:
        ids = set(note_ids)
        gone: list[Note] = []
        for card, notes in self._notes.items():
            gone += [n for n in notes if n.note_id in ids]
            self._notes[card] = [n for n in notes if n.note_id not in ids]
        self._events += [{"op": "retire", "entry": n.to_dict()} for n in gone]
        return gone

    def drop_source(self, source: str) -> list[Note]:
        """Take out every note of one source (for example "operator"). Marks stay."""
        return self.remove([n.note_id for notes in self._notes.values() for n in notes if n.source == source])

    def copy(self) -> CardBook:
        """A deep copy. The copy has an empty event queue."""
        return CardBook.from_json(self.to_json())

    # --- logging and files ---

    def events(self) -> list[dict]:
        """Every add, retire and mark since the last call."""
        out, self._events = self._events, []
        return out

    def cards(self) -> list[str]:
        """Every card that has a note or a mark, sorted."""
        return sorted({c for c, notes in self._notes.items() if notes} | set(self._marks))

    def write_dir(self, cards_dir: Path) -> None:
        """One text file per card that has a note or a mark (for reading), plus cards.json (the real state)."""
        cards_dir = Path(cards_dir)
        cards_dir.mkdir(parents=True, exist_ok=True)
        for card in self.cards():
            kind = kind_of(card)
            lines = [f"# {kind} card: {self.display_of(card)}"]
            if card in self._marks:
                lines.append(f"# trained since {self._marks[card].date().isoformat()}")
            for n in sorted(self._notes.get(card, []), key=lambda n: (n.start, _number(n))):
                parts = [n.start.date().isoformat(), n.source, n.origin]
                if n.until is not None:
                    parts.append(f"until {n.until.date().isoformat()}")
                lines.append(" | ".join([*parts, n.text]))
            if kind == HOUSE:
                path = cards_dir / "house.txt"
            else:
                ident = card.split(":", 1)[1]
                slug = re.sub(r"[^a-z0-9]+", "-", ident.lower()).strip("-") if kind == "customer" else ident
                path = cards_dir / kind / f"{slug.replace('/', '-')}.txt"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(lines) + "\n")
        (cards_dir / "cards.json").write_text(json.dumps(self.to_json(), indent=1, sort_keys=True) + "\n")

    def to_json(self) -> dict:
        return {
            "notes": [n.to_dict() for notes in self._notes.values() for n in notes],
            "unfiled": [{**u, "start": _iso(u["start"])} for u in self.unfiled],
            "marks": {card: _iso(t) for card, t in self._marks.items()},
            "display": dict(self._display),  # card key -> name in the title (not in the design: see the report)
            "count": dict(self._count),  # card key -> highest note number ever used, so a number is never reused
        }

    @classmethod
    def from_json(cls, d: dict) -> CardBook:
        """Build a book from to_json(). A note deleted from the "notes" list by hand is simply not there."""
        book = cls()
        for nd in d.get("notes") or []:
            note = Note.from_dict(nd)
            book._notes.setdefault(note.card, []).append(note)
            book._count[note.card] = max(book._count.get(note.card, 0), _number(note))
        book.unfiled = [{**u, "start": _time(u["start"])} for u in d.get("unfiled") or []]
        book._marks = {card: _time(t) for card, t in (d.get("marks") or {}).items()}
        book._display = dict(d.get("display") or {})
        for card, n in (d.get("count") or {}).items():  # an old file has no "count": the highest note number is used
            book._count[card] = max(book._count.get(card, 0), int(n))
        return book
