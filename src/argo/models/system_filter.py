"""V3-filter and V4a-filter: "the notebook as a filter".

EXTRA, built during the night run AFTER seeing the results (not part of the plan in docs/NIGHT_RUN.md B4.2):
every version on the trained V2 adapter scored exactly B3 (the brain always takes table line A and ignores the
notebook; obey test < 80%, runs/brain/CHOICE.json), while B4 (calculator + written rules) reached 93.3%.
So here plain code applies the notebook before the ranker answers. Report it as a post-hoc extra.

Same notebook as V3 / V4a (KeywordLibrarian, KeywordRouter), same ranker and adapter. Before the ranker is asked,
the ACTIVE notebook entries (public text only: news, documents, and the operator's corrections) are turned into
filters with generic keyword rules:

    port_closed      a fact/rule says closed/closure/strike/... and names a load or discharge port -> NO_SHIP
    customer_blocked a fact/rule names the customer and says "do not quote / do not work with / ..." -> NO_SHIP
    no_scrubber      a rule names the customer and refuses scrubber ships -> scrubber rows removed
    max_age          a rule names the customer and gives "N years or younger / up to N years / ..." -> older rows out
    named_ship       a rule names the customer and says "not (the) <Name>" -> rows whose name has that word out
    ship_sold        a fact/rule says sold / leaves our fleet and names a ship -> that row out

Two more rules, only when asked for (V3-hand-filter, src/argo/models/system_hand.py; off for V3-filter and
V4a-filter, so their runs stay as they were):

    ballast_limit    a rule says "do not / never ... ballast ... more than / over N nm" -> rows with ballast_nm > N out
    full ship names  named_ship takes the whole ship name after "not", so "not offer Elbe Trader" keeps Elbe Breeze
                     (the default takes the first word "Elbe" and removes both)

The remaining rows are relabelled A, B, ... and ranked by the same ranker; none left -> NO_SHIP. Removed rows go
to the end of the ranking. Example entries (corrections without a reason) are not used as filters.
Ship facts (scrubber, build year, name) come only from the public table row. Nothing is hard-coded about any real
port, customer or ship: the rules work for any name that appears in the text.

Corrections are stored as "Customer (Load -> Discharge): message". The route prefix is cut before looking for port
or ship names, so "a port on this voyage is closed" (no port named) gives no port filter.

Log: each fired filter is a one-use note in the notebook log: op "add" then op "retire" of an entry with type
"filter" (so the notebook size in the report does not change); extra fields `filters` and `removed` in the entry.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from argo.context.librarian import CLOSE_WORDS, OPEN_WORDS
from argo.context.notebook import Entry, iso
from argo.models.prompt import ranking_from_labels
from argo.models.ranker import OPTION_LABELS
from argo.models.system_notebook import V3System, V4aSystem, is_correction
from argo.schemas import NO_SHIP, Decision, Request, ShipQuote

BLOCK_WORDS = ("do not quote", "don't quote", "not quote", "do not work with", "don't work with", "not work with",
               "do not trade", "don't trade", "not trade with", "blocked", "blacklist", "stop trading",
               "no longer quote", "no longer work", "no business with")  # fmt: skip
SOLD_WORDS = ("sold", "leaves our fleet", "left our fleet", "left the fleet", "leaves the fleet", "new owners")
SCRUBBER_NO = re.compile(r"\bno scrubber|\b(?:not|never|n't|no longer)\s+(?:\w+\s+){0,2}scrubber|without (?:a )?scrubber"
                         r"|scrubber (?:ships|vessels|tonnage) (?:are )?(?:not|never)", re.I)  # fmt: skip
AGE = re.compile(r"(\d{1,2})\s*years? or younger|up to (\d{1,2})\s*years|not older than (\d{1,2})\s*years"
                 r"|no (?:ships? )?older than (\d{1,2})\s*years|max(?:imum)? age (?:of )?(\d{1,2})"
                 r"|under (\d{1,2})\s*years", re.I)  # fmt: skip
BALLAST = re.compile(r"ballast\w*\b[^.;]*?\b(?:more than|over|above|beyond|longer than)\s+(\d[\d,]*)\s*(?:nm|nautical)",
                     re.I)  # fmt: skip
NEGATION = ("do not", "don't", "never", "not ", "no ship")
NOT_NAME = re.compile(r"\bnot (?:(?:offer|take|use|the) )?[A-Z]")  # a "not <Ship name>" rule, whole names
NOT_SHIP = re.compile(r"\b(?i:not) (?:(?i:the|take|use|offer) )?([A-Z][\w'-]{2,})")
PREFIX = re.compile(r"^[^:()]*\([^)]*\):\s*")  # "Customer (A -> B): " of a correction entry


@dataclass
class Filters:
    no_ship: list[str] = field(default_factory=list)  # filter names that ask for NO_SHIP
    removed: dict[str, list[str]] = field(default_factory=dict)  # vessel id -> filter names
    fired: list[tuple[str, str]] = field(default_factory=list)  # (filter name, entry id)
    checked: list[str] = field(default_factory=list)  # entry ids code has checked for this request, fired or not
    removed_by: dict[str, list[str]] = field(default_factory=dict)  # vessel id -> entry ids that removed it
    no_ship_by: list[str] = field(default_factory=list)  # entry ids that ask for NO_SHIP

    def fire(self, name: str, entry: Entry) -> None:
        if (name, entry.id) not in self.fired:
            self.fired.append((name, entry.id))
        self.check(entry)

    def remove(self, q: ShipQuote, name: str, entry: Entry) -> None:
        """This entry takes this ship out of the table."""
        self.removed.setdefault(q.vessel_id, []).append(name)
        self.removed_by.setdefault(q.vessel_id, []).append(entry.id)
        self.fire(name, entry)

    def decline(self, name: str, entry: Entry) -> None:
        """This entry asks for no ship."""
        self.no_ship.append(name)
        self.no_ship_by.append(entry.id)
        self.fire(name, entry)

    def explained(self, request: Request) -> set[str]:
        """The vessel ids of this request that some entry removes (all of them when an entry asks for no ship)."""
        return {q.vessel_id for q in request.table} if self.no_ship else set(self.removed)

    def against(self, chosen: str) -> list[str]:
        """The entry ids that speak against the ship the operator took (it was removed, or no ship was asked)."""
        return list(dict.fromkeys([*self.no_ship_by, *self.removed_by.get(chosen, [])])) if chosen != NO_SHIP else []

    def check(self, entry: Entry) -> None:
        if entry.id not in self.checked:
            self.checked.append(entry.id)


def body(e: Entry) -> str:
    """The entry text without the 'Customer (route):' prefix of a correction."""
    text = " ".join(e.text.split())
    return PREFIX.sub("", text, count=1) if is_correction(e) else text


def has(text: str, words) -> bool:
    t = text.lower()
    return any(w in t for w in words)


def word_in(name: str, text: str) -> bool:
    return bool(name) and re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text, re.I) is not None


def max_age(text: str) -> int | None:
    m = AGE.search(text)
    return int(next(g for g in m.groups() if g)) if m else None


def ballast_limit(text: str) -> float | None:
    """N of "do not ballast more than N nm" (a negation in the same text), else None."""
    m = BALLAST.search(text)
    return float(m.group(1).replace(",", "")) if m and has(text, NEGATION) else None


def named(text: str, name: str) -> bool:
    """Does the text say "not (offer/take/use/the) <the whole name>"?"""
    return bool(name) and re.search(r"\bnot (?:(?:offer|take|use|the) )?" + re.escape(name) + r"(?!\w)", text,
                                    re.I) is not None  # fmt: skip


def find_filters(entries: list[Entry], request: Request, ballast: bool = False, full_ship_names: bool = False,
                 known_customers=(), known_ports=()) -> Filters:  # fmt: skip
    """Filters for one request from the active notebook entries (generic keyword rules, public text only).
    ballast, full_ship_names: the two rules that are off by default (module docstring).
    known_customers, known_ports: names the system has seen in its emails. With them, a rule code can read that is
    about another customer, and news that a port closed or reopened when the port is not on this voyage, count as
    checked too: code has decided that the note does not apply to this email, so the model does not have to read
    it (FilterMixin.hide_checked). They never change which ships are removed."""
    f = Filters()
    c = request.cargo
    ports = [c.load_port, *c.discharge_ports]
    year = request.received_at.year
    others = [name for name in known_customers if name and name != request.customer]
    for e in entries:
        if e.type == "example":
            continue
        text, full = body(e), " ".join(e.text.split())
        for_customer = word_in(request.customer, full)
        # A port is closed (and the same entry does not say it reopened).
        here = any(word_in(p, text) or word_in(request.port_names.get(p, ""), text) for p in ports)
        if has(text, CLOSE_WORDS) and not has(text, OPEN_WORDS) and here:
            f.decline("port_closed", e)
        elif (has(text, CLOSE_WORDS) or has(text, OPEN_WORDS)) and not here and any(word_in(p, text) for p in known_ports):
            f.check(e)  # news that a port we know closed or reopened, and the port is not on this voyage
        # The customer is blocked.
        if for_customer and has(full, BLOCK_WORDS):
            f.decline("customer_blocked", e)
        # Ships leave the fleet.
        if has(text, SOLD_WORDS):
            f.check(e)
            for q in request.table:
                if word_in(q.name, text):
                    f.remove(q, "ship_sold", e)
        limit_nm = ballast_limit(text) if ballast else None
        if limit_nm is not None:
            f.check(e)
            for q in request.table:
                if q.ballast_nm > limit_nm:
                    f.remove(q, "ballast_limit", e)
        if not for_customer:
            if any(word_in(name, full) for name in others) and (
                has(full, BLOCK_WORDS) or SCRUBBER_NO.search(text) or max_age(text) is not None
                or (full_ship_names and NOT_NAME.search(text))
            ):  # fmt: skip
                f.check(e)  # a rule about another customer: it does not apply to this email
            continue
        # The customer refuses a kind of ship.
        if SCRUBBER_NO.search(text):
            f.check(e)
            for q in request.table:
                if q.scrubber:
                    f.remove(q, "no_scrubber", e)
        limit = max_age(text)
        if limit is not None:
            f.check(e)
            for q in request.table:
                if year - q.build_year > limit:
                    f.remove(q, "max_age", e)
        if full_ship_names:
            if NOT_NAME.search(text):
                f.check(e)
            for q in request.table:
                if named(text, q.name):
                    f.remove(q, "named_ship", e)
            continue
        for word in NOT_SHIP.findall(text):
            for q in request.table:
                if len(word) >= 4 and any(w.lower() == word.lower() for w in q.name.split()):
                    f.remove(q, "named_ship", e)
    return f


def relabel(rows: list[ShipQuote]) -> list[ShipQuote]:
    return [q.model_copy(update={"label": OPTION_LABELS[i]}) for i, q in enumerate(rows)]


class FilterMixin:
    """decide() with the notebook filters in front of the wrapped system's ranker."""

    filter_options: dict = {}  # keyword arguments of find_filters
    hide_checked = False  # True: a note code has checked for this email is not shown to the model (V3-hand-filter)

    def _filter_init(self) -> None:
        self.filter_counts: Counter = Counter()
        self._filter_notes: list[dict] = []
        self.seen_customers: set[str] = set()  # names from the emails so far (hide_checked: find_filters)
        self.seen_ports: set[str] = set()

    def filter_entries(self, request: Request) -> list[Entry]:
        """The entries that can become filters for this request: every active one."""
        return self.notebook.active(request.received_at)

    def fit_filtered(self, small: Request, f: Filters):
        """(entries, prompt) for the table that is left after the filters."""
        return self.keeper.fit(small, self.handbook, self.count_tokens())

    def filters_for(self, request: Request) -> Filters:
        if not self.hide_checked:
            return find_filters(self.filter_entries(request), request, **self.filter_options)
        self.seen_customers.add(request.customer)
        self.seen_ports.update(name for name in request.port_names.values() if name)
        return find_filters(self.filter_entries(request), request, **self.filter_options,
                            known_customers=self.seen_customers, known_ports=self.seen_ports)  # fmt: skip

    def decide(self, request: Request) -> Decision:
        f = self.filters_for(request)
        self.keeper.hidden = set(f.checked) if self.hide_checked else set()
        try:
            return self._decide(request, f)
        finally:
            self.keeper.hidden = set()

    def _decide(self, request: Request, f: Filters) -> Decision:
        if not f.fired:
            return super().decide(request)
        for name, _ in f.fired:
            self.filter_counts[name] += 1
        kept = [q for q in request.table if q.vessel_id not in f.removed]
        removed = [q.vessel_id for q in request.table if q.vessel_id in f.removed]
        if f.no_ship or not kept:
            ranking = [NO_SHIP] + [q.vessel_id for q in kept] + removed
            self.last_notebook_ids = []
            self._asked[request.request_id] = (NO_SHIP, [])
        else:
            small = request.model_copy(update={"table": relabel(kept)})
            entries, prompt = self.fit_filtered(small, f)
            ranking = ranking_from_labels(self.ranker.rank(prompt), prompt) + removed
            ids = [e.id for e in entries]
            self.last_notebook_ids = ids
            self._asked[request.request_id] = (ranking[0], ids)
        self._note(request, f, ranking[0])
        return Decision(request_id=request.request_id, system=self.name, ranking=ranking,
                        reason="filters: " + ", ".join(sorted({n for n, _ in f.fired})))  # fmt: skip

    def _note(self, request: Request, f: Filters, choice: str) -> None:
        names = sorted({n for n, _ in f.fired})
        text = f"filter {', '.join(names)} -> {choice}" + (f"; removed {', '.join(f.removed)}" if f.removed else "")
        entry = {"id": f"filter-{request.request_id}", "type": "filter", "text": text, "source": request.request_id,
                 "created": iso(request.received_at), "status": "retired", "replaces": None, "uses": 0,
                 "filters": [{"filter": n, "from": eid} for n, eid in f.fired], "removed": f.removed,
                 "no_ship": bool(f.no_ship)}  # fmt: skip
        at = iso(request.received_at)
        self._filter_notes += [{"kind": "notebook", "op": "add", "entry": entry, "at": at},
                               {"kind": "notebook", "op": "retire", "entry": entry, "at": at}]  # fmt: skip

    def notebook_events(self) -> list[dict]:
        out, self._filter_notes = super().notebook_events() + self._filter_notes, []
        return out


class V3FilterSystem(FilterMixin, V3System):
    name = "V3-filter"

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self._filter_init()


class V4aFilterSystem(FilterMixin, V4aSystem):
    name = "V4a-filter"

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self._filter_init()
