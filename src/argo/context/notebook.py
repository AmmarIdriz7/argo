"""The notebook: Argo's written memory (docs/NIGHT_RUN.md B4.3).

An entry is a fact (a port is closed, a ship was sold), a rule (a customer takes no ships older than 15 years)
or an example (a correction without a usable reason). Entries are never deleted, only retired, so the log shows
the whole story. Public information only: entries are made from news, documents and operator messages.

Ids are deterministic: "<type>-<source>", e.g. "fact-NEWS-0024", with "-2", "-3" ... if the same source gives
a second entry of the same type.

`status` is the current state. The notebook is used in time order (the stream), so `active(at)` only checks
`created <= at` and `status == "active"`; it does not replay retirements.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime

from argo.schemas import Request

TYPES = ("fact", "rule", "example")
MAX_IN_PROMPT = 30


def iso(t: datetime) -> str:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


@dataclass
class Entry:
    id: str
    type: str
    text: str
    source: str
    created: datetime
    status: str = "active"
    replaces: str | None = None
    uses: int = 0

    def to_dict(self) -> dict:
        return asdict(self) | {"created": iso(self.created)}

    @classmethod
    def from_dict(cls, d: dict) -> Entry:
        return cls(**(d | {"created": parse_iso(d["created"])}))

    def line(self) -> str:
        """One line for the prompt: the text with all whitespace collapsed."""
        return f"[{self.type}] " + " ".join(self.text.split())


def request_keys(request: Request) -> list[str]:
    """Words of a request that an entry can mention: customer, ports (code and name), ship names and nicknames."""
    c = request.cargo
    ports = [c.load_port, *c.discharge_ports]
    keys = [request.customer, *ports, *(request.port_names.get(p, "") for p in ports)]
    for q in request.table:
        keys += [q.name, q.nickname, q.vessel_id]
    return [k for k in keys if k and len(k) >= 3]


@dataclass
class Notebook:
    entries: list[Entry] = field(default_factory=list)

    # ------------------------------------------------------------ changes
    def add(self, type: str, text: str, source: str, created: datetime, replaces: str | None = None) -> Entry:
        """Add an entry. If `replaces` names an active entry, that one is retired."""
        if type not in TYPES:
            raise ValueError(f"unknown entry type {type!r}")
        base = f"{type}-{source}"
        taken = {e.id for e in self.entries}
        eid, n = base, 1
        while eid in taken:
            n += 1
            eid = f"{base}-{n}"
        entry = Entry(id=eid, type=type, text=text, source=source, created=created, replaces=replaces)
        if replaces is not None:
            self.retire(replaces)
        self.entries.append(entry)
        return entry

    def retire(self, entry_id: str) -> Entry:
        e = self.get(entry_id)
        e.status = "retired"
        return e

    def use(self, entry_ids: list[str]) -> None:
        """Count that these entries were in the prompt of a correct answer."""
        for eid in entry_ids:
            self.get(eid).uses += 1

    # ------------------------------------------------------------ reading
    def get(self, entry_id: str) -> Entry:
        for e in self.entries:
            if e.id == entry_id:
                return e
        raise KeyError(entry_id)

    def active(self, at: datetime | None = None) -> list[Entry]:
        return [e for e in self.entries if e.status == "active" and (at is None or e.created <= at)]

    def select(self, request: Request, limit: int = MAX_IN_PROMPT) -> list[Entry]:
        """The entries for one request's prompt. All active ones if they fit, else the entries that mention the
        request's customer, ports or ships first (newest first), filled up with the newest other entries.
        Returned in notebook order."""
        pool = self.active(request.received_at)
        if len(pool) <= limit:
            return pool
        keys = [k.lower() for k in request_keys(request)]

        def matches(e: Entry) -> bool:
            text = e.text.lower()
            return any(k in text for k in keys)

        newest = sorted(pool, key=lambda e: e.created, reverse=True)
        hit = [e for e in newest if matches(e)]
        rest = [e for e in newest if not matches(e)]
        chosen = {e.id for e in (hit + rest)[:limit]}
        return [e for e in pool if e.id in chosen]

    def render(self, entries: list[Entry] | None = None) -> str:
        """Short text block for the prompt, one line per entry. Empty string when there is nothing."""
        entries = self.active() if entries is None else entries
        return "\n".join(e.line() for e in entries)

    # ------------------------------------------------------------ logging
    def to_dict(self) -> dict:
        return {"entries": [e.to_dict() for e in self.entries]}

    @classmethod
    def from_dict(cls, d: dict) -> Notebook:
        return cls([Entry.from_dict(x) for x in d["entries"]])


def log_line(op: str, entry: Entry, at: datetime) -> dict:
    """The run-log record {"kind":"notebook","op":"add|retire","entry":{...},"at":iso}."""
    if op not in ("add", "retire"):
        raise ValueError(op)
    return {"kind": "notebook", "op": op, "entry": entry.to_dict(), "at": iso(at)}
