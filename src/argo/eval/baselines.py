"""Systems without a model (docs/NIGHT_RUN.md B4.2), as small pure functions that return a vessel id or NO_SHIP.

They mirror Paul's baselines in argo-sim/validate_course.py and must reproduce validation-report.json (gate G1):
B1 always_decline, B2 cheapest_hire_feasible, B3 calculator_only_no_rules, B4 calculator_plus_written_rules.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from argo.schemas import NO_SHIP, Document, NewsItem, Request, ShipQuote


def b1_no_ship(request: Request) -> str:
    return NO_SHIP


def b2_cheapest(feasible: Sequence[ShipQuote], hire_usd_day: dict[str, float]) -> str:
    """Lowest daily hire among ALL feasible ships (Paul's cheapest_hire_feasible), not only the 8 in the table.
    Ties go to the lower vessel id, which is Paul's ship_evals order."""
    if not feasible:
        return NO_SHIP
    return min(feasible, key=lambda q: (hire_usd_day[q.vessel_id], q.vessel_id)).vessel_id


def b3_first_line(request: Request) -> str:
    """The calculator's best ship: the first line of the table."""
    return request.table[0].vessel_id if request.table else NO_SHIP


# ---------------------------------------------------------------- B4: written rules read from the text

CLOSE = re.compile(r"\b(closed|suspended)\b", re.I)
REOPEN = re.compile(r"\b(reopens|resumes)\b", re.I)
BLACKLIST = re.compile(r"do not quote ([A-Z][\w ]+?) cargoes")
MAX_AGE = re.compile(r"([A-Z][\w]*(?: [A-Z][\w]*)*) only accepts ships of (\d+) years or younger")
ETS_MEMO = re.compile(r"deduct EU ETS", re.I)


def closed_ports(news: Sequence[NewsItem], port_names: dict[str, str]) -> set[str]:
    """Ports (of this request) that the news, read in time order, says are closed now."""
    closed: set[str] = set()
    for item in sorted(news, key=lambda n: n.available_at):
        for code, name in port_names.items():
            if name not in item.text:
                continue
            if REOPEN.search(item.text):
                closed.discard(code)
            elif CLOSE.search(item.text):
                closed.add(code)
    return closed


def written_rules(documents: Sequence[Document]) -> tuple[set[str], dict[str, int], bool]:
    """Blacklisted customers, maximum ship age per customer, and whether the ETS memo is in force."""
    blacklist: set[str] = set()
    max_age: dict[str, int] = {}
    ets = False
    for d in documents:
        blacklist.update(m.strip() for m in BLACKLIST.findall(d.text))
        max_age.update({c: int(a) for c, a in MAX_AGE.findall(d.text)})
        ets = ets or bool(ETS_MEMO.search(d.text))
    return blacklist, max_age, ets


def b4_written_rules(
    request: Request,
    feasible: Sequence[ShipQuote],
    documents: Sequence[Document],
    news: Sequence[NewsItem],
    ets_adjusted_money: dict[str, float],
) -> str:
    """Calculator plus the written rules: closed ports (news), customer age limit (handbook), blacklist (memo),
    EU ETS (memo). The 'perfect notebook' ceiling.

    `ets_adjusted_money` comes from the hidden truth: version 1 has no ETS column in the table, so the ETS memo
    can only be applied with Paul's numbers. Eval only; before the memo it equals `money`.
    """
    c = request.cargo
    ports = {p: request.port_names[p] for p in [c.load_port, *c.discharge_ports]}
    if closed_ports(news, ports):
        return NO_SHIP
    blacklist, max_age, ets = written_rules(documents)
    if request.customer in blacklist:
        return NO_SHIP
    limit = max_age.get(request.customer)
    ok = [q for q in feasible if limit is None or request.received_at.year - q.build_year <= limit]
    if not ok:
        return NO_SHIP
    money = (lambda q: ets_adjusted_money[q.vessel_id]) if ets else (lambda q: q.money)
    if c.freight_usd_t is None:  # break-even: lowest first
        return min(ok, key=money).vessel_id
    return max(ok, key=money).vessel_id


# ---------------------------------------------------------------- scoring through the data door (gate G1)

PAUL_NAMES = {
    "B1": "always_decline",
    "B2": "cheapest_hire_feasible",
    "B3": "calculator_only_no_rules",
    "B4": "calculator_plus_written_rules",
}
"""Our names to the keys of validation-report.json `baselines_accuracy_pct`."""


def predict_all(course, request: Request) -> dict[str, str]:
    """B1 to B4 for one request, through the public view plus the eval-only pieces (all feasible ships for B2,
    ETS-adjusted money for B4). `course` is an argo.sim.course.Course."""
    rid = request.request_id
    feasible = course.feasible(rid)
    at = request.received_at
    return {
        "B1": b1_no_ship(request),
        "B2": b2_cheapest(feasible, course.hire_usd_day()),
        "B3": b3_first_line(request),
        "B4": b4_written_rules(request, feasible, course.documents_at(at), course.news_at(at),
                               course.truth(rid).ets_adjusted_money),
    }  # fmt: skip


def accuracy(course, split: str, by_week: bool = False) -> dict:
    """Percent right per baseline, rounded to one decimal like Paul's report.
    by_week=False: {"B1": 28.3, ...}. by_week=True: {"B3": {1: 79.1, ...}, ...}."""
    hits: dict = {}
    for r in course.requests(split):
        correct = course.truth(r.request_id).correct
        for name, pred in predict_all(course, r).items():
            key = (name, r.week) if by_week else name
            a, n = hits.get(key, (0, 0))
            hits[key] = (a + (pred == correct), n + 1)
    pct = {k: round(100 * a / n, 1) for k, (a, n) in hits.items()}
    if not by_week:
        return pct
    out: dict = {}
    for (name, week), p in sorted(pct.items()):
        out.setdefault(name, {})[week] = p
    return out
