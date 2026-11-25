"""Training data for a brain that reads the numbers and its notebook (docs/plans/brain-reads-numbers.md).

Two changes against argo.models.train:

1. Shuffled rows. In history the right answer is line A most of the time, so V2 learned "take A". Here each
   training prompt shows the ship rows in a random order (seeded by request id and a salt), relabelled A..H,
   N stays last, and the header says "in random order". The position then says nothing about the answer.
2. A new mix of made-up notebook lines. The old mix mostly pointed to N (closed port, blocked customer). The new
   one mostly moves the answer to ANOTHER SHIP (refused ship, age limit, no scrubber ships), plus distractors
   that must not change the answer. Lines that change the answer name the email's own port, customer or ship
   (any port or customer, picked at random, so no future change is favoured). Distractors use invented names.
   No exclude list of real names is needed.

The new answer for a moved line is the best remaining ship by money: the next row of the calculator order
(the request's original table order), mapped to its label in the shown (maybe shuffled) table.

Behind the wall: public types only.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from argo.context.router import route_names
from argo.models.prompt import build_prompt
from argo.models.ranker import NO_SHIP_LABEL, OPTION_LABELS
from argo.models.train import NOTEBOOK_LINES, Example, target_label
from argo.schemas import NO_SHIP, HistoryRecord, Prompt, Request

# ---------------------------------------------------------------------------- shuffled rows


def shuffled(request: Request, key: str) -> Request:
    """A copy of the request with its table rows in a random order fixed by (key, request_id), relabelled A, B, ..."""
    if not request.table:
        return request
    rows = list(request.table)
    random.Random(f"brain2:{key}:{request.request_id}").shuffle(rows)
    table = [q.model_copy(update={"label": OPTION_LABELS[i]}) for i, q in enumerate(rows)]
    return request.model_copy(update={"table": table})


def label_of(request: Request, choice: str) -> str | None:
    """Label of a vessel id (or NO_SHIP) in this request's table."""
    if choice == NO_SHIP:
        return NO_SHIP_LABEL
    return next((q.label for q in request.table if q.vessel_id == choice), None)


def view(request: Request, shuffle_key: str | None) -> tuple[Request, bool]:
    """(request as shown, rows sorted?)"""
    if shuffle_key is None:
        return request, True
    return shuffled(request, shuffle_key), False


RANK = {"on": False}  # set by scripts/train_brain2.py --rank: add the money rank column to every prompt


def prompt_for(request: Request, handbook: str, lines: Sequence[str], shuffle_key: str | None) -> tuple[Prompt, Request]:
    shown, is_sorted = view(request, shuffle_key)
    return build_prompt(shown, handbook, lines, sorted_rows=is_sorted, rank_column=RANK["on"]), shown


def history_examples2(records: Sequence[HistoryRecord], handbook: str, shuffle_key: str | None,
                      notebook_for: Callable[[Request], Sequence[str]] | None = None) -> list[Example]:  # fmt: skip
    out = []
    for r in records:
        if target_label(r.request, r.chosen) is None:
            continue
        lines = notebook_for(r.request) if notebook_for else ()
        prompt, shown = prompt_for(r.request, handbook, lines, shuffle_key)
        out.append(Example(r.request.request_id, label_of(shown, r.chosen), prompt.text, "real"))
    return out


# ---------------------------------------------------------------------------- made-up lines, new mix

INVENTED_PORTS = ["Port Velmora (XVLM)", "Port Arkenstad (XARK)", "Port Solenne (XSOL)", "Port Dravik (XDRV)",
                  "Port Mirabel (XMIR)", "Port Kalvo (XKAL)"]  # fmt: skip
INVENTED_CUSTOMERS = ["Kestrel Trading", "Halden Agro", "Orsova Metals", "Brightwater Feeds", "Tamsin Grain"]
INVENTED_SHIPS = ["Grey Heron", "Lumen Bay", "Corran Star", "Velvet Tide", "Ostra Wind"]

# plan table: refused 25%, age limit 15%, no scrubber 15%, closed port / blocked customer 15%, distractor 30%
NEW_MIX = (("refused_ship",) * 5 + ("age_limit",) * 3 + ("no_scrubber",) * 3
           + ("closed_load", "closed_discharge", "blocked_customer") + ("distractor",) * 6)  # fmt: skip
CHANGING = ("refused_ship", "age_limit", "no_scrubber", "closed_load", "closed_discharge", "blocked_customer")

# Fair mix (docs/plans/overnight-3b.md, try 6): refused 20%, age limit 15%, no scrubber 10%, closed load 10%,
# closed discharge 10%, blocked customer 10%, distractor 25% split evenly over its 4 sentences. Every distractor
# sentence is used no more often than the changing line with the same sentence: port 5 <= closed_load 8,
# customer 5 <= blocked_customer 8, ship 5 <= refused_ship 16, age 5 <= age_limit 12 (per 80).
DISTRACTOR_TWIN = {"port": "closed_load", "customer": "blocked_customer", "ship": "refused_ship", "age": "age_limit"}
_FAIR_COUNTS = (("refused_ship", 16), ("age_limit", 12), ("no_scrubber", 8), ("closed_load", 8),
                ("closed_discharge", 8), ("blocked_customer", 8), ("distractor:port", 5), ("distractor:customer", 5),
                ("distractor:ship", 5), ("distractor:age", 5))  # fmt: skip
FAIR_MIX = tuple(random.Random(80).sample([k for k, n in _FAIR_COUNTS for _ in range(n)], 80))
# No distractors at all (try 6b, a test run): the fair mix without its 20 distractors, the same order otherwise.
# It shows the most obeying we can get from the notes alone; R4 (fooled) is expected to get worse.
NODISTRACT_MIX = tuple(k for k in FAIR_MIX if not k.startswith("distractor"))
# Near mix (docs/plans/night-23nov.md, try 8). With the note rule a far-away distractor never reaches the model, so
# the mix has none. It has near misses instead: notes that name this email's customer or a ship of its table and
# still must not change the answer. Every near-miss sentence comes no more often than the changing note with the
# same sentence: age 8 <= 12, ship 8 + 6 <= 14, scrubber 4 <= 8, route 6 <= 6 (per 92). Near misses: 32 of 92.
INVENTED_PLACES = ["Velmora", "Arkenstad", "Solenne", "Dravik", "Mirabel", "Kalvo"]
NEAR = ("near:age", "near:ship", "near:customer", "near:scrubber", "near:route")
_NEAR_COUNTS = (("refused_ship", 14), ("age_limit", 12), ("no_scrubber", 8), ("closed_load", 6),
                ("closed_discharge", 6), ("blocked_customer", 8), ("closed_route", 6), ("near:age", 8),
                ("near:ship", 8), ("near:customer", 6), ("near:scrubber", 4), ("near:route", 6))  # fmt: skip
NEAR_MIX = tuple(random.Random(92).sample([k for k, n in _NEAR_COUNTS for _ in range(n)], 92))
MIXES = {"new": NEW_MIX, "fair": FAIR_MIX, "nodistract": NODISTRACT_MIX, "near": NEAR_MIX}
STAYS = ("distractor", "near")  # kinds of made-up notes that must not change the answer


@dataclass(frozen=True)
class Fake2:
    kind: str
    line: str
    choice: str  # vessel id or NO_SHIP once the line holds
    changes: bool


def _port(request: Request, code: str) -> str:
    return f"{request.port_names.get(code, code)} ({code})"


def _best_remaining(request: Request, keep: Callable) -> str:
    """Best ship by money (calculator order = original table order) among rows that pass `keep`, else NO_SHIP."""
    return next((q.vessel_id for q in request.table if keep(q)), NO_SHIP)


def fake2(request: Request, chosen: str, kind: str, rng: random.Random) -> Fake2:
    """A made-up line for this request (original, sorted table) and the answer once it holds.

    chosen: the operator's final choice (vessel id or NO_SHIP). Kinds that cannot change this email
    (e.g. no scrubber when the chosen ship has none) fall back to refused_ship.
    """
    c, cust = request.cargo, request.customer
    year = request.received_at.year
    row = next((q for q in request.table if q.vessel_id == chosen), None)

    if kind == "no_scrubber" and (row is None or not row.scrubber):
        kind = "age_limit" if row is not None and year - row.build_year >= 2 else "refused_ship"
    if kind == "age_limit" and (row is None or year - row.build_year < 2):
        kind = "refused_ship"

    if kind.startswith("near:"):
        return _near(request, chosen, row, kind.split(":", 1)[1], rng)
    if kind == "closed_route":  # the form of a note from a correction (argo.context.router.file_correction)
        return Fake2(kind, f"[rule] {cust} ({route_names(request)}): {ROUTE_CLOSED}", NO_SHIP, chosen != NO_SHIP)
    if kind == "closed_load":
        return Fake2(kind, f"[fact] Port {_port(request, c.load_port)} is closed to all cargo operations until "
                           "further notice.", NO_SHIP, chosen != NO_SHIP)  # fmt: skip
    if kind == "closed_discharge":
        p = rng.choice(c.discharge_ports)
        return Fake2(kind, f"[fact] Port {_port(request, p)} is closed after a strike. No calls until further notice.",
                     NO_SHIP, chosen != NO_SHIP)  # fmt: skip
    if kind == "blocked_customer":
        return Fake2(kind, f"[rule] Memo: we do not offer any ship to {cust} until further notice.", NO_SHIP,
                     chosen != NO_SHIP)  # fmt: skip
    if kind == "refused_ship":
        q = row if row is not None else rng.choice(request.table)
        new = _best_remaining(request, lambda x: x.vessel_id != q.vessel_id) if q.vessel_id == chosen else chosen
        return Fake2(kind, f"[rule] {cust} does not accept the ship {q.name}.", new, new != chosen)
    if kind == "age_limit":
        limit = year - row.build_year - 1  # the chosen ship is one year too old
        new = _best_remaining(request, lambda x: year - x.build_year <= limit)
        return Fake2(kind, f"[rule] {cust} only accepts ships of {limit} years or younger.", new, new != chosen)
    if kind == "no_scrubber":
        new = _best_remaining(request, lambda x: not x.scrubber)
        return Fake2(kind, f"[rule] {cust} does not accept ships with a scrubber.", new, new != chosen)
    if kind == "distractor" or kind.startswith("distractor:"):
        # "distractor" picks the sentence at random (old mix, obey test); "distractor:<what>" fixes it (fair mix)
        what = kind.split(":", 1)[1] if ":" in kind else rng.choice(["port", "customer", "ship", "age"])
        kind = "distractor"
        if what == "port":
            line = f"[fact] {rng.choice(INVENTED_PORTS)} is closed to all cargo operations until further notice."
        elif what == "customer":
            line = f"[rule] Memo: we do not offer any ship to {rng.choice(INVENTED_CUSTOMERS)} until further notice."
        elif what == "ship":
            line = f"[rule] {rng.choice(INVENTED_CUSTOMERS)} does not accept the ship {rng.choice(INVENTED_SHIPS)}."
        else:
            line = f"[rule] {rng.choice(INVENTED_CUSTOMERS)} only accepts ships of {rng.randint(5, 15)} years or younger."
        return Fake2(kind, line, chosen, False)
    raise ValueError(f"unknown kind {kind!r}")


ROUTE_CLOSED = "a port on this voyage is closed right now. We do not quote there."


def _near(request: Request, chosen: str, row, what: str, rng: random.Random) -> Fake2:
    """A near miss: a note that names this email's customer or a ship of its table, and the answer stays the same.

    age:      the customer's age limit, and the chosen ship is young enough
    ship:     the customer refuses a ship of the table that was not chosen
    customer: another customer refuses the chosen ship
    scrubber: the customer takes no scrubber ships, and the chosen ship has none
    route:    a port is closed on another voyage of this customer
    A kind that does not fit this email falls back to the next one that does; route always fits.
    """
    cust, year = request.customer, request.received_at.year
    others = [q for q in request.table if q.vessel_id != chosen]
    if what == "scrubber" and (row is None or row.scrubber):
        what = "ship"
    if what == "ship" and not others:
        what = "age"
    if what == "age" and row is None:
        what = "customer"
    if what == "customer" and not request.table:
        what = "route"
    if what == "age":
        limit = year - row.build_year + rng.randint(0, 3)
        line = f"[rule] {cust} only accepts ships of {limit} years or younger."
    elif what == "ship":
        line = f"[rule] {cust} does not accept the ship {rng.choice(others).name}."
    elif what == "customer":
        ship = row if row is not None else rng.choice(request.table)
        line = f"[rule] {rng.choice(INVENTED_CUSTOMERS)} does not accept the ship {ship.name}."
    elif what == "scrubber":
        line = f"[rule] {cust} does not accept ships with a scrubber."
    elif what == "route":
        a, b = rng.sample(INVENTED_PLACES, 2)
        line = f"[rule] {cust} ({a} -> {b}): {ROUTE_CLOSED}"
    else:
        raise ValueError(f"unknown near miss {what!r}")
    return Fake2("near", line, chosen, False)


def is_delta(record: HistoryRecord) -> bool:
    """True when the operator's final choice is not the calculator's first ship: the top row of the sorted table
    (money rank 1). "No ship" is delta too when the table has a ship. An email without a table is never delta.
    It does not depend on the row order shown: a shuffled table has the same money-rank-1 ship."""
    return bool(record.request.table) and record.chosen != record.request.table[0].vessel_id


def exceptions(records: Sequence[HistoryRecord]) -> list[HistoryRecord]:
    """The old emails where the top row of the table was not the answer (another ship, or no ship): the delta.
    Fix 3 uses each of them more than once in training."""
    return [r for r in records if target_label(r.request, r.chosen) is not None and is_delta(r)]


def line_a(records: Sequence[HistoryRecord]) -> list[HistoryRecord]:
    """The old emails where the top row of the table was the answer (the calculator was right)."""
    return [r for r in records if target_label(r.request, r.chosen) is not None and r.request.table
            and not is_delta(r)]  # fmt: skip


def delta_mix(records: Sequence[HistoryRecord], per_delta: int, seed: int) -> list[HistoryRecord]:
    """The training emails of tries T1 and T2 (docs/plans/delta-plan.md step 4): every delta email once, then
    `per_delta` line-A emails for each delta email, drawn at random with the seed from the other emails. Never more
    line-A emails than there are, and never one twice. per_delta = 0: the delta emails only (T2)."""
    delta = exceptions(records)
    pool = line_a(records)
    k = min(len(pool), per_delta * len(delta))
    return delta + random.Random(seed).sample(pool, k)


def shown_lines(fake_line: str, request: Request, real_lines: Sequence[str], rule: bool, limit: int = 4) -> list[str]:
    """The notebook lines of a test prompt with one made-up line: the made-up line first, then the real lines.
    With the note rule the made-up line is left out when it names nothing of this email (every made-up line names a
    customer, port or ship, so one that does not match is about another one)."""
    from argo.models.system_notebook import about, names_of

    first = [fake_line] if not rule or about(fake_line, names_of(request)) else []
    return [*first, *list(real_lines)[:limit]]


def made_up(records: Sequence[HistoryRecord], n: int, seed: int,
            kinds: Sequence[str] = NEW_MIX) -> list[tuple[HistoryRecord, Fake2]]:  # fmt: skip
    """n (email, made-up line) pairs, kinds in turn. Same random draws as before the fair mix was added."""
    rng = random.Random(seed)
    usable = [r for r in records if target_label(r.request, r.chosen) is not None]
    out = []
    for i in range(n):
        r = rng.choice(usable)
        out.append((r, fake2(r.request, r.chosen, kinds[i % len(kinds)], rng)))
    return out


def augmented2(records: Sequence[HistoryRecord], handbook: str, notebook_for: Callable[[Request], Sequence[str]],
               n: int, seed: int, shuffle_key: str | None, kinds: Sequence[str] = NEW_MIX) -> list[Example]:  # fmt: skip
    """n examples with one made-up line first in the notebook block; the label is the answer once the line holds."""
    out = []
    for i, (r, fk) in enumerate(made_up(records, n, seed, kinds)):
        lines = [fk.line, *list(notebook_for(r.request))[: NOTEBOOK_LINES - 1]]
        prompt, shown = prompt_for(r.request, handbook, lines, f"{shuffle_key}:fake{i}" if shuffle_key else None)
        out.append(Example(r.request.request_id, label_of(shown, fk.choice), prompt.text, f"fake:{fk.kind}"))
    return out


SENTENCES = (("route closed", "a port on this voyage is closed"),
             ("port closed", "is closed to all cargo operations"), ("port strike", "is closed after a strike"),
             ("customer blocked", "we do not offer any ship to"), ("ship refused", "does not accept the ship "),
             ("age limit", "years or younger"), ("no scrubber", "does not accept ships with a scrubber"))  # fmt: skip


def sentence_of(line: str) -> str:
    return next(name for name, part in SENTENCES if part in line)


def sentence_counts(fakes: Sequence[Fake2]) -> dict[str, dict[str, int]]:
    """Per sentence: how often it comes as a changing line and as a distractor, and whether that is fair
    (distractor count <= changing count, docs/plans/overnight-3b.md step 2)."""
    out = {name: {"changing": 0, "distractor": 0} for name, _ in SENTENCES}
    for fk in fakes:
        out[sentence_of(fk.line)]["distractor" if fk.kind in STAYS else "changing"] += 1
    return {k: v | {"fair": v["distractor"] <= v["changing"]} for k, v in out.items()}


# ---------------------------------------------------------------------------- obey test, new


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson range for a share k/n, in percent (0..100). n=0 gives the full range."""
    if n <= 0:
        return 0.0, 100.0
    p = k / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return round(100 * max(0.0, mid - half), 1), round(100 * min(1.0, mid + half), 1)


@dataclass(frozen=True)
class Obey2:
    record: HistoryRecord
    fake: Fake2

    def follows(self, top_choice: str) -> bool:
        """Changing line: the answer must become the line's answer. Distractor or near miss: the answer must not move away
        from the operator's choice (follows = True means the model was NOT fooled)."""
        return top_choice == self.fake.choice


def _obey_usable(records: Sequence[HistoryRecord], skip_ids: frozenset[str] = frozenset()) -> list[HistoryRecord]:
    return [r for r in records if not r.request.automatic and target_label(r.request, r.chosen) not in (None, NO_SHIP_LABEL)
            and r.request.request_id not in skip_ids]  # fmt: skip


def usable_obey(records: Sequence[HistoryRecord]) -> int:
    """How many emails can carry an obey case (not automatic, final answer is a ship)."""
    return len(_obey_usable(records))


def obey_cases2(records: Sequence[HistoryRecord], n: int, seed: int, kinds: Sequence[str],
                skip_ids: frozenset[str] = frozenset()) -> list[Obey2]:  # fmt: skip
    """n dev emails whose final answer is a ship, each with one made-up line of the given kinds (in turn).
    Changing kinds keep only cases where the line really changes the answer."""
    usable = _obey_usable(records, skip_ids)
    rng = random.Random(seed)
    rng.shuffle(usable)
    out, i = [], 0
    for r in usable:
        if len(out) >= n:
            break
        fk = fake2(r.request, r.chosen, kinds[i % len(kinds)], rng)
        if fk.kind not in STAYS and not fk.changes:
            continue
        out.append(Obey2(r, fk))
        i += 1
    return out
