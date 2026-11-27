"""The rule learner: it turns the operator's choices into rules that code can check.

docs/plans/delta-plan.md step 3; the professor's points F4 ("your notebook should be taking notes on those ones that
are the difference and understanding the rules") and F5 (an overrule marks a delta case); the team's point 5b
(a correction that gives no reason: "No. Take Vasa Trader.").

The idea. The ship table is sorted by money. When the operator takes ship C, he has refused every row above C
(every row when he declines). A refused row that no rule of the notebook explains is evidence that a rule is
missing. The learner keeps simple candidate rules, each a test on one public column of the table:

    scrubber   "<customer> takes no scrubber ships"            column scrubber, per customer
    ship       "<customer>: do not offer <ship>"               column name, per customer
    age        "<customer> only takes ships of N years or younger"   column build year, per customer
    ballast    "we do not ballast a ship more than N nm"       column ballast nm, for everyone

A candidate collects the emails that support it (it removes an unexplained refused row and keeps the ship the
operator took). A decline supports a candidate only when the candidate removes every unexplained row: a rule that
leaves a ship standing does not explain why the operator took none. It becomes a rule when `need` emails support it (2), or at once when the operator's words name it
("Not the Trader for ..." and one refused ship has "Trader" in its name). The operator's words also narrow the
candidates: a reply about ballast supports only the ballast rule, a reply about age only the age rule.

Unlearning. When the operator takes a ship that a yes/no rule (scrubber, ship) would remove, the rule is wrong or
over: its support is cleared, so a customer who changes his mind is followed in both directions. The two number
rules keep every ship ever taken: the limit always lies between the ships taken and the ships refused.

The learner returns its rules as plain sentences. The system files them in the notebook, and the same code that
reads news and memos (argo.models.system_filter.find_filters) reads them back. Public types only.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from argo.schemas import NO_SHIP, Request, ShipQuote

NEED = 2
FAMILIES = ("scrubber", "ship", "age", "ballast")
BALLAST_WORDS = ("ballast", "too far")
AGE_WORDS = ("years or younger", "age limit", "too old", "younger ship", "older than")
SCRUBBER_WORDS = ("scrubber",)
WRITTEN_WORDS = ("port closed", "is closed", "closed right now", "see the memo", "do not work with", "count ets")
NOT_WORD = re.compile(r"\b(?i:not) (?:(?i:the|take|use|offer) )?([A-Z][\w'-]{2,})")


def families_for(text: str) -> tuple[str, ...]:
    """Which kinds of rule the operator's words allow. No words, or words with no reason: every kind.
    A reason that a written note covers (closed port, memo, EU carbon cost): none."""
    t = (text or "").lower()
    if any(w in t for w in BALLAST_WORDS):
        return ("ballast",)
    if any(w in t for w in AGE_WORDS):
        return ("age",)
    if any(w in t for w in SCRUBBER_WORDS):
        return ("scrubber",)
    if NOT_WORD.search(text or ""):
        return ("ship",)
    if any(w in t for w in WRITTEN_WORDS):
        return ()
    return FAMILIES


def named_in(text: str, rows: list[ShipQuote]) -> ShipQuote | None:
    """The one refused ship the operator names after "not" ("Not the Trader ..." -> Elbe Trader), else None."""
    words = {w.lower() for w in NOT_WORD.findall(text or "")}
    hits = [q for q in rows if words & {w.lower() for w in q.name.split()}]
    return hits[0] if len(hits) == 1 else None


@dataclass(frozen=True)
class Rule:
    """One learned rule, as the notebook holds it."""

    key: str  # stable name: "scrubber|Parana Grains", "ship|Maghreb Milling|AB-01", "age|...", "ballast"
    text: str  # the sentence code reads back (system_filter.find_filters)
    support: tuple[str, ...]  # request ids of the emails behind it


@dataclass
class YesNo:
    """A scrubber or ship candidate: the emails that support it since the operator last contradicted it."""

    support: list[str] = field(default_factory=list)
    sure: bool = False  # the operator's words named it


@dataclass
class RuleLearner:
    need: int = NEED
    scrubber: dict[str, YesNo] = field(default_factory=dict)  # customer -> candidate
    ship: dict[tuple[str, str], YesNo] = field(default_factory=dict)  # (customer, vessel id) -> candidate
    ship_names: dict[str, str] = field(default_factory=dict)  # vessel id -> name
    refused_years: dict[str, list[tuple[int, str]]] = field(default_factory=dict)  # customer -> (year, request id)
    oldest_taken: dict[str, int] = field(default_factory=dict)  # customer -> lowest build year ever taken
    refused_ballast: list[tuple[float, str]] = field(default_factory=list)  # (ballast nm, request id)
    longest_ballast: float = 0.0  # the longest ballast of a ship ever taken
    year: int = 2026  # the year of the newest email (an age rule is written in years)

    # ---------------------------------------------------------------- evidence
    def observe(self, request: Request, chosen: str, explained: set[str] | None = None, text: str = "") -> None:
        """One decision of the operator. `explained`: vessel ids of refused rows that a rule already in the notebook
        removes (all rows when a written rule says "no ship"). `text`: the operator's words, if any."""
        rows = list(request.table)
        if not rows:
            return
        self.year = max(self.year, request.received_at.year)
        for q in rows:
            self.ship_names[q.vessel_id] = q.name
        taken = next((q for q in rows if q.vessel_id == chosen), None)
        if chosen != NO_SHIP and taken is None:
            return  # a ship outside the table: nothing to compare
        customer, rid = request.customer, request.request_id
        if taken is not None:
            self._took(customer, taken)
        refused = rows if taken is None else rows[: rows.index(taken)]
        open_rows = [q for q in refused if q.vessel_id not in (explained or set())]
        allowed = families_for(text)
        named = named_in(text, refused) if "ship" in allowed else None
        oldest = self.oldest_taken.get(customer)
        fits = {  # per kind of rule: the open rows it would remove (and it keeps the ship taken)
            "scrubber": [q for q in open_rows if q.scrubber and not (taken and taken.scrubber)],
            "ship": [q for q in open_rows if named is None or named.vessel_id == q.vessel_id],
            "age": [q for q in open_rows if (q.build_year < taken.build_year if taken else
                                             oldest is not None and q.build_year < oldest)],
            "ballast": [q for q in open_rows if (q.ballast_nm > taken.ballast_nm if taken else
                                                 0 < self.longest_ballast < q.ballast_nm)],
        }  # fmt: skip
        for kind in allowed:
            hit = fits[kind]
            if taken is None and (len(hit) != len(open_rows) or (kind == "ship" and len(hit) != 1)):
                continue  # a decline: this kind of rule would leave a ship standing
            for q in hit:
                if kind == "scrubber":
                    self._add(self.scrubber.setdefault(customer, YesNo()), rid)
                elif kind == "ship":
                    c = self.ship.setdefault((customer, q.vessel_id), YesNo())
                    self._add(c, rid)
                    c.sure = c.sure or named is not None
                elif kind == "age":
                    self.refused_years.setdefault(customer, []).append((q.build_year, rid))
                else:
                    self.refused_ballast.append((q.ballast_nm, rid))

    @staticmethod
    def _add(c: YesNo, rid: str) -> None:
        if rid not in c.support:
            c.support.append(rid)

    def _took(self, customer: str, q: ShipQuote) -> None:
        """The operator took this ship: every yes/no candidate that would remove it starts again from zero."""
        if q.scrubber and customer in self.scrubber:
            self.scrubber[customer] = YesNo()
        if (customer, q.vessel_id) in self.ship:
            self.ship[(customer, q.vessel_id)] = YesNo()
        self.oldest_taken[customer] = min(self.oldest_taken.get(customer, q.build_year), q.build_year)
        self.longest_ballast = max(self.longest_ballast, q.ballast_nm)

    # ---------------------------------------------------------------- the rules
    def rules(self) -> list[Rule]:
        """Every candidate with enough support, as a sentence. General rules first; a ship rule is left out when a
        scrubber rule of the same customer already covers every email behind it."""
        out: list[Rule] = []
        limit = self._ballast_limit()
        if limit is not None:
            n, ids = limit
            out.append(Rule("ballast", f"We do not ballast a ship more than {n:,} nm to the load port.", ids))
        for customer in sorted(self.refused_years):
            cut = self._age_cut(customer)
            if cut is not None:
                year, ids = cut
                years = self.year - year - 1
                out.append(Rule(f"age|{customer}", f"{customer} only takes ships of {years} years or younger "
                                f"(no ship built in {year} or before).", ids))  # fmt: skip
        covered: dict[str, set[str]] = {}
        for customer, c in sorted(self.scrubber.items()):
            if len(c.support) >= self.need:
                covered[customer] = set(c.support)
                out.append(Rule(f"scrubber|{customer}", f"{customer} takes no scrubber ships: never offer "
                                f"{customer} a ship with a scrubber.", tuple(c.support)))  # fmt: skip
        for (customer, vid), c in sorted(self.ship.items()):
            if not (c.sure or len(c.support) >= self.need):
                continue
            if not c.sure and set(c.support) <= covered.get(customer, set()):
                continue
            name = self.ship_names.get(vid, vid)
            out.append(Rule(f"ship|{customer}|{vid}", f"{customer}: do not offer {name}.", tuple(c.support)))
        return out

    def _ballast_limit(self) -> tuple[int, tuple[str, ...]] | None:
        """(N, emails): refused ships ballast more than N nm, and no ship ever taken did. None without enough emails."""
        over = [(v, rid) for v, rid in self.refused_ballast if v > self.longest_ballast]
        ids = tuple(dict.fromkeys(rid for _, rid in over))
        if len(ids) < self.need:
            return None
        n = math.ceil(min(v for v, _ in over)) - 1
        return (n, ids) if n >= self.longest_ballast else None

    def _age_cut(self, customer: str) -> tuple[int, tuple[str, ...]] | None:
        """(year, emails): refused ships were built in `year` or before, and every ship the customer took is newer."""
        oldest = self.oldest_taken.get(customer)
        under = [(y, rid) for y, rid in self.refused_years.get(customer, []) if oldest is None or y < oldest]
        ids = tuple(dict.fromkeys(rid for _, rid in under))
        if len(ids) < self.need:
            return None
        return max(y for y, _ in under), ids
