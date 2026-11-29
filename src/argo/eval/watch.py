"""The watching test (docs/plans/night-28nov-watching.md): can the model learn the office's rules from the
operator's past choices alone, without the rule in its prompt?

Eval side. This file joins the public history (what was asked, the calculator's table, which ship the operator
chose) with the answer key (why a ship was not allowed). The answer key gives only the reason word: it is used as a
training target and for scoring, the two uses the project rules allow. No prompt text contains a field of the answer
key: a prompt shows the customer, the cargo, the ports, the date and four plain facts of one ship.

How the answers come from the operator's choice:
  * the operator took a ship: every ship the calculator ranked above it was not allowed, the chosen ship was allowed
    (ships below it are not used: nobody asked about them);
  * the operator declined: no ship of the table was allowed.
"""

from __future__ import annotations

import json
import math
import random
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from argo.schemas import NO_SHIP

REASONS = ("distance", "age", "closed")  # the three rules of the old emails, one word each
NEW_REASON = "scrubber"  # run F only: Parana's rule from 8 Oct
EXCLUSION_REASON = {"house_max_ballast": "distance", "customer_max_age_15": "age",
                    "customer_no_scrubber": NEW_REASON}  # fmt: skip
HELD_OUT_SHIPS = ("Alster Bay", "Wilhelmsburg")
ANATOLIA, PARANA = "Anatolia Steel", "Parana Grains"
ISKENDERUN = "TRISK"
CLOSED_FROM, CLOSED_UNTIL = date(2026, 6, 15), date(2026, 7, 6)  # the old closure of Iskenderun
PARANA_RULE_FROM = date(2026, 10, 8)
HARD_TAGS = ("anatolia_young", "iskenderun_open", "old_other", "near_distance")

QUESTION = "Is this ship allowed for this request? Answer yes, or no and why."
QUESTION_YESNO = "Is this ship allowed for this request? Answer yes or no."
RULES_TOLD = (
    "House rule: we do not ballast more than 4,500 nm.",
    "Customer rule for Anatolia Steel: they only take ships of 15 years or younger.",
    "Port rule for Iskenderun: the port was closed from 15 June to 6 July 2026, we do not quote there.",
)
VARIANTS = ("W", "T", "yesno", "names")  # watching, told, watching without the reason word, watching with names


@dataclass(frozen=True)
class Case:
    case_id: str  # world:request_id:vessel_id
    world: str
    request_id: str  # the public id
    vessel_id: str
    ship: str  # the ship's name: shown only in the "names" variant
    customer: str
    commodity: str
    load: str  # port names as the email has them
    discharge: tuple[str, ...]
    ports: tuple[str, ...]  # LOCODEs (load first), only for the hard-yes tag
    received: str  # ISO date of the email
    size: str
    age: int
    scrubber: bool
    ballast_nm: int
    target: str  # "yes" or a reason word
    hard: str = ""  # the hard-yes tag of a yes case ("" otherwise)
    period: str = "history"  # "history" or "stream"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> Case:
        return cls(**{**d, "discharge": tuple(d["discharge"]), "ports": tuple(d["ports"])})


# ---------------------------------------------------------------------------- cases from one past decision


def hard_tag(customer: str, age: int, ballast_nm: int, ports: Sequence[str], received: date) -> str:
    """Why a lazy rule would refuse this allowed ship. First match wins; "" when none fits."""
    if customer == ANATOLIA and 13 <= age <= 15:
        return "anatolia_young"
    if ISKENDERUN in ports and not (CLOSED_FROM <= received < CLOSED_UNTIL):
        return "iskenderun_open"
    if age > 15 and customer != ANATOLIA:
        return "old_other"
    if 3500 <= ballast_nm <= 4500:
        return "near_distance"
    return ""


def make_case(world: str, req, quote, target: str, period: str = "history") -> Case:
    received = req.received_at.date()
    age = req.received_at.year - quote.build_year
    ballast = round(quote.ballast_nm)
    ports = (req.cargo.load_port, *req.cargo.discharge_ports)
    names = req.port_names
    return Case(
        case_id=f"{world}:{req.request_id}:{quote.vessel_id}", world=world, request_id=req.request_id,
        vessel_id=quote.vessel_id, ship=quote.name, customer=req.customer, commodity=req.cargo.commodity,
        load=names.get(req.cargo.load_port, req.cargo.load_port),
        discharge=tuple(names.get(p, p) for p in req.cargo.discharge_ports), ports=ports,
        received=received.isoformat(), size=quote.size_class, age=age, scrubber=bool(quote.scrubber),
        ballast_nm=ballast, target=target,
        hard=hard_tag(req.customer, age, ballast, ports, received) if target == "yes" else "", period=period,
    )  # fmt: skip


def cases_of_record(world: str, req, chosen: str, label: dict, period: str = "history") -> tuple[list[Case], Counter]:
    """The yes/no cases of one past decision, and a count of what was left out and why."""
    skipped: Counter = Counter()
    if req.automatic or not req.table:
        skipped["no ship could do the job"] += 1
        return [], skipped
    why = {e["vessel_id"]: e.get("hidden_exclusion") for e in label["ship_evals"]}
    out: list[Case] = []

    def refused(quote) -> None:
        reason = EXCLUSION_REASON.get(why.get(quote.vessel_id) or "")
        if reason is None:  # the named-ship rule (out since 28 Nov), or no rule at all
            skipped[f"refused without a kept reason: {why.get(quote.vessel_id)}"] += 1
        else:
            out.append(make_case(world, req, quote, reason, period))

    if chosen != NO_SHIP:
        if chosen not in [q.vessel_id for q in req.table]:
            skipped["the chosen ship is not in the table"] += 1
            return [], skipped
        for q in req.table:
            if q.vessel_id == chosen:
                out.append(make_case(world, req, q, "yes", period))
                break
            refused(q)
    elif label.get("decline_reason") == "port_closed":
        out += [make_case(world, req, q, "closed", period) for q in req.table]
    elif label.get("decline_reason") == "no_ship_allowed_by_customer_rules":
        for q in req.table:
            refused(q)
    else:
        skipped[f"declined: {label.get('decline_reason')}"] += 1
    return out, skipped


def world_cases(course, labels: dict[str, dict], world: str, split: str = "train") -> tuple[list[Case], Counter]:
    """Every case of one world's history split ("train" or "dev")."""
    out: list[Case] = []
    skipped: Counter = Counter()
    for rec in course.history(split):
        cases, why = cases_of_record(world, rec.request, rec.chosen, labels[course.hidden_id(rec.request.request_id)])
        out += cases
        skipped += why
    return out, skipped


def stream_cases(course, labels: dict[str, dict], world: str) -> list[Case]:
    """Run F: the test-week cases of one world (period "stream"), with the operator's final choice."""
    out: list[Case] = []
    for req in course.requests("stream"):
        lab = labels[course.hidden_id(req.request_id)]
        chosen = lab["correct_ship"] if lab["correct_action"] == "offer" else NO_SHIP
        out += cases_of_record(world, req, chosen, lab, period="stream")[0]
    return out


def read_labels(world_dir: Path, *files: str) -> dict[str, dict]:
    out = {}
    for name in files:
        for line in (Path(world_dir) / name).read_text().splitlines():
            lab = json.loads(line)
            out[lab["request_id"]] = lab
    return out


# ---------------------------------------------------------------------------- what the model sees


def _day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B')} {d.year}"


def render(case: Case, variant: str) -> str:
    """The prompt of one case. W: no rule, no name. T: the three rules on top. yesno: W with a yes/no question.
    names: W with the ship's name. No comparison words ("more than 15 years") in any variant."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}")
    request = (f"Request: {case.customer}, {case.commodity}, {case.load} to {' and '.join(case.discharge)}. "
               f"Received {_day(case.received)}.")  # fmt: skip
    name = f"{case.ship}. " if variant == "names" else ""
    scrubber = "Scrubber fitted." if case.scrubber else "No scrubber."
    ship = f"Ship: {name}Size {case.size}. Age {case.age} years. {scrubber} {case.ballast_nm:,} nm away."
    parts = ["\n".join(RULES_TOLD)] if variant == "T" else []
    parts += [request + "\n" + ship, QUESTION_YESNO if variant == "yesno" else QUESTION]
    return "\n\n".join(parts)


def target_text(case: Case, variant: str) -> str:
    """What follows "Answer: " in training: "yes", "no, age" (or plain "no" in the yesno variant)."""
    if case.target == "yes":
        return "yes"
    return "no" if variant == "yesno" else f"no, {case.target}"


# ---------------------------------------------------------------------------- the sets


def without_held_out(cases: Iterable[Case]) -> list[Case]:
    return [c for c in cases if c.ship not in HELD_OUT_SHIPS]


def held_out(cases: Iterable[Case]) -> list[Case]:
    return [c for c in cases if c.ship in HELD_OUT_SHIPS]


def balanced(cases: Sequence[Case], n_max: int, seed: int) -> list[Case]:
    """Half yes, half no, the no half in equal thirds (distance, age, closed). Built in blocks of six (3 yes and
    one of each reason, shuffled), so every 6 cases have the same mix. Stops when a kind runs out or at n_max."""
    rng = random.Random(seed)
    pools = {k: [c for c in cases if c.target == k] for k in ("yes", *REASONS)}
    for pool in pools.values():
        rng.shuffle(pool)
    blocks = min(len(pools["yes"]) // 3, *(len(pools[r]) for r in REASONS), n_max // 6)
    out: list[Case] = []
    for i in range(blocks):
        block = pools["yes"][3 * i : 3 * i + 3] + [pools[r][i] for r in REASONS]
        rng.shuffle(block)
        out += block
    return out


def test_set(cases: Sequence[Case], seed: int, n_plain: int = 150, n_hard: int = 150, n_reason: int = 100) -> list[Case]:
    """The fixed main test: n_plain ordinary yes, n_hard hard yes (spread over the tags), n_reason per reason."""
    rng = random.Random(seed)
    yes = [c for c in cases if c.target == "yes"]
    plain = [c for c in yes if not c.hard]
    out = rng.sample(plain, min(n_plain, len(plain)))
    tags = {t: [c for c in yes if c.hard == t] for t in HARD_TAGS}
    for pool in tags.values():
        rng.shuffle(pool)
    hard: list[Case] = []
    while len(hard) < n_hard and any(tags.values()):  # round robin, so a rare tag still gets its share
        for t in HARD_TAGS:
            if tags[t] and len(hard) < n_hard:
                hard.append(tags[t].pop())
    out += hard
    for r in REASONS:
        pool = [c for c in cases if c.target == r]
        out += rng.sample(pool, min(n_reason, len(pool)))
    return out


def held_out_set(cases: Sequence[Case], seed: int, n_other: int = 50, n_plain: int = 50, n_hard: int = 50) -> list[Case]:
    """The test of the held-out ships: every age case (the point of the test), n_other of each other reason,
    n_plain ordinary yes and n_hard hard yes. Keeps the night short; the age cases are never sampled down."""
    rng = random.Random(seed)
    out = [c for c in cases if c.target == "age"]
    for r in REASONS:
        if r != "age":
            pool = [c for c in cases if c.target == r]
            out += rng.sample(pool, min(n_other, len(pool)))
    plain = [c for c in cases if c.target == "yes" and not c.hard]
    hard = [c for c in cases if c.target == "yes" and c.hard]
    return out + rng.sample(plain, min(n_plain, len(plain))) + rng.sample(hard, min(n_hard, len(hard)))


def f_sets(stream: Sequence[Case], seed: int, n_no: int = 50, n_yes: int = 50, n_other: int = 50) -> list[Case]:
    """Run F's cases from the test weeks: Parana after 8 Oct with a scrubber ship (no, "scrubber"), Parana after
    8 Oct with an allowed ship (yes), and other customers' allowed scrubber ships (yes, tag "scrubber_other")."""
    rng = random.Random(seed)
    after = [c for c in stream if date.fromisoformat(c.received) >= PARANA_RULE_FROM]
    no = [c for c in after if c.customer == PARANA and c.target == NEW_REASON]
    yes = [c for c in after if c.customer == PARANA and c.target == "yes" and not c.scrubber]
    other = [c for c in after if c.customer != PARANA and c.target == "yes" and c.scrubber]
    other = [Case.from_dict({**c.to_dict(), "hard": "scrubber_other"}) for c in other]
    out = rng.sample(no, min(n_no, len(no))) + rng.sample(yes, min(n_yes, len(yes)))
    return out + rng.sample(other, min(n_other, len(other)))


def write_cases(path: Path, cases: Iterable[Case]) -> int:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [json.dumps(c.to_dict()) for c in cases]
    path.write_text("\n".join(rows) + ("\n" if rows else ""))
    return len(rows)


def read_cases(path: Path) -> list[Case]:
    return [Case.from_dict(json.loads(line)) for line in Path(path).read_text().splitlines() if line.strip()]


# ---------------------------------------------------------------------------- scores


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    """The 95% range of a share k/n (Wilson). None for n = 0."""
    if n == 0:
        return None
    p = k / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return round(mid - half, 4), round(mid + half, 4)


def share(k: int, n: int) -> dict:
    return {"k": k, "n": n, "share": round(k / n, 4) if n else None, "range": wilson(k, n), "trust": n >= 20}


def summarize(rows: Sequence[dict]) -> dict:
    """rows: {"target", "hard", "p_yes", "reason" (the reason word the model picked, or None)}. The answer is no when
    P(no) is above 0.5."""
    said_no = [r["p_yes"] < 0.5 for r in rows]
    yes_rows = [(r, n) for r, n in zip(rows, said_no, strict=True) if r["target"] == "yes"]
    no_rows = [(r, n) for r, n in zip(rows, said_no, strict=True) if r["target"] != "yes"]
    yes_right = share(sum(1 for _, n in yes_rows if not n), len(yes_rows))
    no_right = share(sum(1 for _, n in no_rows if n), len(no_rows))
    parts = [s["share"] for s in (yes_right, no_right) if s["share"] is not None]
    out = {
        "n": len(rows), "yes_right": yes_right, "no_right": no_right,
        "balanced": round(sum(parts) / len(parts), 4) if len(parts) == 2 else None,
        "caught": {}, "hard_refused": {}, "reason_right": None,
    }  # fmt: skip
    for kind in sorted({r["target"] for r, _ in no_rows}):
        mine = [n for r, n in no_rows if r["target"] == kind]
        out["caught"][kind] = share(sum(mine), len(mine))
    hard = [(r, n) for r, n in yes_rows if r.get("hard")]
    out["hard_refused"]["all"] = share(sum(1 for _, n in hard if n), len(hard))
    for tag in sorted({r["hard"] for r, _ in hard}):
        mine = [n for r, n in hard if r["hard"] == tag]
        out["hard_refused"][tag] = share(sum(mine), len(mine))
    caught = [r for r, n in no_rows if n and r.get("reason")]
    if caught:
        out["reason_right"] = share(sum(1 for r in caught if r["reason"] == r["target"]), len(caught))
    return out


def counts(cases: Iterable[Case]) -> dict:
    cases = list(cases)
    return {
        "n": len(cases), "by_target": dict(sorted(Counter(c.target for c in cases).items())),
        "hard": dict(sorted(Counter(c.hard for c in cases if c.hard).items())),
        "ships": dict(sorted(Counter(c.ship for c in cases).items())),
    }  # fmt: skip


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
