"""The practice maker (plan 7.1, build design 1.6).

Practice teaches the reading skill before the test weeks: read the notes on the cards, then answer yes or no.
The cases are MADE UP: made-up customers, ports, ships and rules. The maker knows each answer because it made
the rule up. Every "no" has its reason in a note that is shown.

How the made-up cases are built:

* They come in pairs of twins. Twin "a" has a rule that bites (the answer is "no"). Twin "b" is the same
  request and ship with ONE thing changed, and the answer is "yes": one fact of the ship (a near miss), or one
  note (the rule names another ship, the rule ended, the note is about something else, or the note is gone and
  only the card's title is left). So half of the cases are "yes" and half are "no".
* Each request also has other ships. They are not asked in these cases (their shape is ""), but they carry a
  true `allowed`, which solution 2 uses. When the customer is blocked, no ship is allowed: solution 2 shows the
  customer card, so its label must not say "allowed" under a note that says "we do not quote their cargoes".
  A closed port does not change `allowed`, because solution 2 does not show the port card (question 1 does).

The wall: this file reads nothing from the world. It has no Course and no file paths. `history_cases` gets
public objects handed in, and `paul_cases` reads the one file it is handed. The house ballast limit of the real
world (4,500 nm) is an operator rule, so no made-up case may use it (FORBIDDEN_LIMITS, decision D27).

Shapes that are out (`shapes_out`, the config key fresh.practice.shapes_out, read by the scripts): the decision
of 28 Nov takes the named-ship rule out of the project (PLAN_ABLATION.md change 8). With
shapes_out=("named_ship",) no case of that shape is made: no "named_ship" case, no "other_ship" twin (it is only
a twin of that shape), no second rule or ship rule on the table of that shape, and no filing sentence of it
("They do not take ..."). The default () makes exactly the same cases as before, with the same seeds. Cases made
elsewhere (Paul's, an earlier round's) go through `without_shapes`: it drops the shape, its twins and their pairs.
"""

from __future__ import annotations

import logging
import random
import re
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

from argo.fresh.cards import HOUSE, CardBook, CardView, NameIndex
from argo.fresh.cases import Case, MadeUpRequest, MadeUpShip, read_cases
from argo.fresh.facts import RequestView, ShipFacts, facts_of, limits_in, request_view
from argo.fresh.questions import MORE_THAN, filing_prompt, q1_prompt, q2_prompt
from argo.schemas import NO_SHIP, Document, HistoryRecord, NewsItem

SHAPES = ("port_closed", "port_reopened", "customer_blocked", "age_limit", "scrubber", "distance_limit", "named_ship")
# A note is on the table and the answer is still yes. "title_only": a card with its title and NO note (the
# shape of a trained card). Before weekly training the right answer there is always "yes".
YES_SHAPES = ("other_ship", "rule_passed", "rule_ended", "ship_rule_on_q1", "other_fact", "title_only")
# Filing cases: the right card (yes), a wrong card (no), a correction without a rule (every card is no).
FILE_SHAPES = ("file_right", "file_wrong_card", "file_no_rule")
FORBIDDEN_LIMITS = ((4500.0, "nm"),)  # the house ballast limit is an operator rule: never in practice
FORBIDDEN_TEXT = re.compile(r"4,?500\s*(?:nm|nautical miles)", re.IGNORECASE)

Q1_SHAPES = ("port_closed", "customer_blocked")  # the "no" shapes of question 1
SHIP_SHAPES = ("age_limit", "scrubber", "distance_limit", "named_ship")  # the "no" shapes of question 2
# For each "no" shape: the shapes its "yes" twin can have, and how often (before `weights`).
PARTNERS: dict[str, tuple[tuple[str, float], ...]] = {
    "port_closed": (("port_reopened", 3), ("other_fact", 1), ("title_only", 1)),
    "customer_blocked": (("rule_ended", 2), ("ship_rule_on_q1", 2), ("other_fact", 1), ("title_only", 1)),
    "age_limit": (("rule_passed", 3), ("rule_ended", 1), ("other_fact", 1), ("title_only", 1)),
    "scrubber": (("rule_passed", 3), ("rule_ended", 1), ("other_fact", 1), ("title_only", 1)),
    "distance_limit": (("rule_passed", 3), ("rule_ended", 1), ("other_fact", 1), ("title_only", 1)),
    "named_ship": (("other_ship", 3), ("rule_ended", 1), ("other_fact", 1), ("title_only", 1)),
}

YEAR_LIMITS = tuple(range(8, 26))
NM_LIMITS = tuple(d for d in range(2000, 7001, 100) if (float(d), "nm") not in FORBIDDEN_LIMITS)
SIZES = ("handy", "supra", "ultra")
MIN_FACTOR = 0.01  # the smallest weight factor: a factor of 0 (or less) would leave nothing to draw from
log = logging.getLogger(__name__)


def _names(firsts: str, seconds: str) -> tuple[str, ...]:
    return tuple(f"{a} {b}" for a in firsts.split() for b in seconds.split())


_PORTS = ("Norvik Tarsa Belmora Quenby Almeda Brisa Corvane Dunmere Eskerra Farol Galdar Hespera Ilmen Kalmora "
          "Lornay Mirano Nessa Orvelle Pelham Rosko Solvik Tavora Ulmar Vendra Westhaven Yelna Zarino Havelport "
          "Marrow Ostrand").split()  # fmt: skip
# Made-up names. A test proves that none of them is a real name of the worlds.
NAMES: dict[str, tuple[str, ...]] = {
    "customers": _names(
        "Borealis Tindra Osprey Quillon Marwick Halden Verano Sundby Kellan Orlin Pemba Cardell Yarrow Brannock "
        "Lumen Tessel Ardmore Calder Fenwick Gresham",
        "Metals Foods Minerals Trading Resources Commodities Industries Supply Works Brothers Group Holdings",
    ),
    "ports": tuple(_PORTS),
    # fake LOCODEs, one per port: "ZZAAA", "ZZAAB", ...
    "locodes": tuple(f"ZZA{chr(65 + i // 26)}{chr(65 + i % 26)}" for i in range(len(_PORTS))),
    "ships": _names(
        "Amber Cobalt Juniper Maple Coral Ivory Saffron Willow Jade Onyx Garnet Indigo Copper Hazel Linden Opal "
        "Russet Cedar Pearl Slate",
        "Heron Lark Otter Falcon Marlin Swift Petrel Kestrel Wren Curlew Dolphin Gannet",
    ),
    "commodities": (
        "bauxite",
        "potash",
        "barley",
        "coal",
        "salt",
        "sulphur",
        "petcoke",
        "rice",
        "alumina",
        "fishmeal",
        "rapeseed",
        "limestone",
    ),  # fmt: skip
}

# The note of a rule, per shape: (card kind, source, text). {c} customer, {p} port, {s} ship, {n} years, {d} nm.
# Several wordings each, among them the operator's two styles (with the key and plain).
RULE_NOTES: dict[str, tuple[tuple[str, str, str], ...]] = {
    "port_closed": (
        ("port", "news", "{p}: port closed until further notice."),
        ("port", "news", "{p} port operations suspended after storm damage to berths."),
        ("port", "news", "{p} closed to all traffic after a fire at the terminal."),
        ("port", "operator", "Port rule for {p}: the port is closed, we do not quote there."),
        ("port", "operator", "{p} is closed, we do not quote there."),
    ),
    "customer_blocked": (
        ("customer", "operator", "Customer rule for {c}: we do not quote their cargoes."),
        ("customer", "operator", "We do not quote their cargoes."),
        ("customer", "memo", "Do not quote {c} cargoes until further notice."),
        ("customer", "note", "{c} is blocked: we do not quote this customer."),
    ),
    "age_limit": (
        ("customer", "handbook", "Customer rule: {c} only accepts ships of {n} years or younger (build year counts)."),
        ("customer", "operator", "Customer rule for {c}: they only take ships of {n} years or younger."),
        ("customer", "operator", "They only take ships of {n} years or younger."),
        ("customer", "memo", "{c} will not take a ship older than {n} years."),
        ("customer", "note", "{c} does not accept a ship of more than {n} years."),
    ),
    "scrubber": (
        ("customer", "operator", "Customer rule for {c}: they do not accept ships with a scrubber."),
        ("customer", "operator", "They do not accept ships with a scrubber."),
        ("customer", "memo", "{c} does not accept ships fitted with a scrubber."),
        ("customer", "note", "{c} never takes a ship with a scrubber."),
    ),
    "distance_limit": (
        ("house", "operator", "House rule: we do not ballast more than {d} nm."),
        ("house", "operator", "We do not ballast more than {d} nm."),
        ("house", "memo", "We do not offer a ship that is more than {d} nm away from the load port."),
        ("house", "note", "No ballast leg of more than {d} nautical miles: we do not offer such a ship."),
        ("customer", "memo", "{c} does not accept a ship that is more than {d} nm away from the load port."),
    ),
    "named_ship": (
        ("customer", "operator", "Customer rule for {c}: they do not take {s}."),
        ("customer", "operator", "They do not take {s}."),
        ("customer", "memo", "{c} does not take {s} after a dispute last year."),
        ("customer", "note", "Do not offer {s} to {c}."),
        ("ship", "memo", "Do not offer {s} until further notice."),
    ),
}
# The later note that ends a rule, per (shape, card kind): (source, text).
ENDED: dict[tuple[str, str], tuple[tuple[str, str], ...]] = {
    ("port_closed", "port"): (
        ("news", "{p} resumes cargo operations at all bulk berths."),
        ("news", "{p}: port reopened."),
        ("news", "{p} reopens for all cargoes."),
    ),
    ("customer_blocked", "customer"): (
        ("memo", "We quote {c} cargoes again."),
        ("note", "The block on {c} is lifted."),
    ),
    ("age_limit", "customer"): (
        ("memo", "The age limit for {c} no longer applies."),
        ("note", "{c} dropped their age limit: any age is fine now."),
    ),
    ("scrubber", "customer"): (
        ("memo", "{c} accepts ships with a scrubber again."),
        ("note", "The scrubber rule for {c} no longer applies."),
    ),
    ("distance_limit", "house"): (
        ("memo", "The ballast limit no longer applies."),
        ("note", "The distance limit is lifted: any ballast leg is fine now."),
    ),
    ("distance_limit", "customer"): (("memo", "{c} dropped their distance limit: any distance is fine now."),),
    ("named_ship", "customer"): (
        ("memo", "{c} takes {s} again."),
        ("note", "The rule about {s} no longer applies."),
    ),
    ("named_ship", "ship"): (("memo", "{s} may be offered again."),),
}
# Notes that are about something else (no rule), per card kind: (source, text).
OTHER_FACTS: dict[str, tuple[tuple[str, str], ...]] = {
    "customer": (
        ("news", "{c} opened a new office."),
        ("memo", "{c} asked for faster replies to their requests."),
        ("news", "{c} reported a strong quarter."),
        ("note", "{c} pays on time."),
    ),
    "port": (
        ("news", "Congestion eases at {p}."),
        ("news", "{p} adds a new berth for dry cargo."),
        ("news", "Bunker prices broadly stable in {p}."),
    ),
    "ship": (
        ("memo", "{s} passed her class survey."),
        ("note", "{s} changed her crew last month."),
        ("news", "{s} got a new coat of paint."),
    ),
    "house": (
        ("memo", "We answer every request on the same day."),
        ("note", "Use the new letterhead for all offers."),
    ),
}

# Filing practice: per "no" shape, the operator's sentence in both styles (key, plain) and the card it belongs on.
FILE_RULE_OF: dict[str, tuple[str, str, str]] = {
    "port_closed": ("port", "Port rule for {p}: the port is closed, we do not quote there.",
                    "{p} is closed, we do not quote there."),
    "customer_blocked": ("customer", "Customer rule for {c}: we do not quote their cargoes.",
                         "We do not quote their cargoes."),
    "age_limit": ("customer", "Customer rule for {c}: they only take ships of {n} years or younger.",
                  "They only take ships of {n} years or younger."),
    "named_ship": ("customer", "Customer rule for {c}: they do not take {s}.", "They do not take {s}."),
    "scrubber": ("customer", "Customer rule for {c}: they do not accept ships with a scrubber.",
                 "They do not accept ships with a scrubber."),
    "distance_limit": ("house", "House rule: we do not ballast more than {d} nm.", "We do not ballast more than {d} nm."),
}  # fmt: skip
FILE_RULES: tuple[tuple[str, str, str], ...] = tuple(FILE_RULE_OF.values())  # all of them, in this order
# The hard wrong card of a plain sentence: a ship sentence is not about the ship, a distance rule not about the customer.
HARD_WRONG = {"They do not take {s}.": "ship", "We do not ballast more than {d} nm.": "customer"}
NO_RULE_TEXTS = (
    "We can do this one with {g}.",
    "{g} earns more. Go with {g}.",
    "Not this time, {g} is the better fit here.",
    "Please check the dates again before you answer.",
    "Thanks, but I already gave this one to {g}.",
)
STATE_CLOSED = ("closed", "suspended", "no cargo operations")
STATE_OPEN = ("reopen", "resum")


# ---------------------------------------------------------------------------- made-up requests


@dataclass(frozen=True)
class _Rule:
    """One made-up rule and the note that states it."""

    shape: str  # a "no" shape
    card: str  # the card kind the note is on: "customer" | "port" | "ship" | "house"
    slot: str  # where the note lies on the table: "customer", "load", "discharge", "house", "ship<i>"
    note: tuple[str, str, datetime]  # (text, source, start)
    limit: float = 0.0  # years or nm
    ship: str = ""  # named_ship: the ship the rule names

    def allows(self, f: ShipFacts) -> bool:
        """The truth for one ship. A blocked customer allows no ship (the note is on the customer card, which
        every ship question shows). A closed port allows every ship: it is about the request, and its note is
        on the port card, which only question 1 shows."""
        if self.shape == "customer_blocked":
            return False
        if self.shape == "age_limit":
            return f.age_years <= self.limit
        if self.shape == "distance_limit":
            return f.ballast_nm <= self.limit
        if self.shape == "scrubber":
            return not f.scrubber
        if self.shape == "named_ship":
            return f.name != self.ship
        return True


def _day(rng: random.Random, after: datetime | None = None) -> datetime:
    """A made-up date in 2026. With `after`: 1 to 40 days later."""
    if after is not None:
        return after + timedelta(days=rng.randint(1, 40))
    return datetime(2026, 1, 5, 8, tzinfo=UTC) + timedelta(days=rng.randrange(300))


def _nm(value: int) -> int:
    """A distance that is never the forbidden 4,500 nm (the ship's fact line would show it)."""
    return value + 1 if (float(value), "nm") in FORBIDDEN_LIMITS else value


def _factor(weights: dict[str, float], shape: str) -> float:
    """The weight factor of a shape (1 when not named), never under MIN_FACTOR."""
    return max(float(weights.get(shape, 1.0)), MIN_FACTOR)


def _pick(rng: random.Random, options: Sequence[tuple[str, float]], weights: dict[str, float]) -> str:
    names = [name for name, _ in options]
    return rng.choices(names, [w * _factor(weights, name) for name, w in options])[0]


def _out(shapes_out: Collection[str]) -> frozenset[str]:
    """The "no" shapes that are not made. A name that is no "no" shape is an error, so that a typo in the config
    cannot leave a shape in without a word. Leaving every shape out is an error too: nothing could be made."""
    out = frozenset(shapes_out)
    unknown = sorted(out - set(PARTNERS))
    if unknown:
        raise ValueError(f"shapes_out: {unknown} are not shapes that can be left out ({sorted(PARTNERS)})")
    if out == set(PARTNERS):
        raise ValueError("shapes_out leaves out every shape: no case could be made")
    return out


def without_shapes(cases: Iterable[Case], shapes_out: Collection[str] = ()) -> list[Case]:
    """Cases made elsewhere (Paul's file, or the cases of an earlier round) without the shapes that are out. Left
    out: a case of such a shape; a case of a "yes" shape that is only ever the twin of such a shape ("other_ship"
    is only the twin of "named_ship"); and every case with the pair_id of one of these, so its twin goes too.
    Paul's file has 30 "named_ship" and 30 "other_ship" cases, in pairs. The default () keeps every case."""
    out = _out(shapes_out)
    cases = list(cases)
    if not out:
        return cases
    twins = {p for partners in PARTNERS.values() for p, _ in partners}
    gone = out | {p for p in twins if all(s in out for s, partners in PARTNERS.items() if p in dict(partners))}
    pairs = {c.pair_id for c in cases if c.shape in gone and c.pair_id}
    return [c for c in cases if c.shape not in gone and c.pair_id not in pairs]


def _make_rule(rng: random.Random, shape: str, names: dict, slot_of: dict[str, str], only_card: str = "") -> _Rule:
    """A rule of this shape with a random wording. `only_card` keeps it on one kind of card."""
    wordings = [w for w in RULE_NOTES[shape] if not only_card or w[0] == only_card]
    card, source, text = rng.choice(wordings)
    limit = 0.0
    if shape == "age_limit":
        limit = float(rng.choice(YEAR_LIMITS))
    elif shape == "distance_limit":
        limit = float(rng.choice(NM_LIMITS))
    filled = text.format(c=names["c"], p=names["p"], s=names["s"], n=int(limit), d=f"{int(limit):,}")
    return _Rule(
        shape, card, slot_of[card], (filled, source, _day(rng)), limit, names["s"] if shape == "named_ship" else ""
    )


def _fail(rng: random.Random, f: ShipFacts, rule: _Rule) -> ShipFacts:
    """The ship changed in one fact so that the rule bites."""
    if rule.shape == "age_limit":
        return replace(f, age_years=int(rule.limit) + rng.choice((1, 1, 2, 5, 9)))
    if rule.shape == "distance_limit":
        return replace(f, ballast_nm=_nm(int(rule.limit) + rng.choice((1, 20, 100, 400, 1500))))
    if rule.shape == "scrubber":
        return replace(f, scrubber=True)
    return f  # named_ship: the rule already names this ship


def _pass(rng: random.Random, f: ShipFacts, rule: _Rule) -> ShipFacts:
    """The ship changed in one fact so that it just passes the rule (the near miss)."""
    if rule.shape == "age_limit":
        return replace(f, age_years=max(1, int(rule.limit) - rng.choice((0, 0, 1, 2, 5))))
    if rule.shape == "distance_limit":
        value = max(50, int(rule.limit) - rng.choice((0, 0, 1, 50, 300, 1200)))
        return replace(f, ballast_nm=value - 1 if (float(value), "nm") in FORBIDDEN_LIMITS else value)
    if rule.shape == "scrubber":
        return replace(f, scrubber=False)
    return f


def _freeze(group_id: str, view: RequestView, notes: dict[str, list], marked: set[str], ships: Sequence[ShipFacts],
            rules: Sequence[_Rule], q1_shape: str, focus: int | None, q2_shape: str) -> MadeUpRequest:  # fmt: skip
    """Turn the notes on the table into cards and the rules into the true answers."""

    def card(slot: str, kind: str, display: str) -> CardView | None:
        if not notes.get(slot) and slot not in marked:
            return None
        return CardView.made_up(kind, display, notes.get(slot, []), marked=slot in marked)

    port_cards = [card("load", "port", view.load_name), card("discharge", "port", view.discharge_names[0])]
    made = tuple(
        MadeUpShip(f, card(f"ship{i}", "ship", f.name), all(r.allows(f) for r in rules), q2_shape if i == focus else "")
        for i, f in enumerate(ships)
    )
    may_take = not any(r.shape in Q1_SHAPES for r in rules)
    return MadeUpRequest(group_id, view, card("customer", "customer", view.customer),
                         tuple(c for c in port_cards if c is not None), card("house", HOUSE, "House rules"),
                         may_take, q1_shape, made)  # fmt: skip


def _twins(rng: random.Random, pair_id: str, weights: dict[str, float],
           out: frozenset[str] = frozenset()) -> tuple[MadeUpRequest, MadeUpRequest]:  # fmt: skip
    """One pair: twin "a" with a rule that bites (no) and twin "b" with one thing changed (yes). No rule of a
    shape in `out` is drawn, also not as a second rule or as a ship rule on question 1."""
    customer = rng.choice(NAMES["customers"])
    load, discharge = rng.sample(range(len(NAMES["ports"])), 2)
    view = RequestView(customer, rng.choice(NAMES["commodities"]), NAMES["locodes"][load], NAMES["ports"][load],
                       (NAMES["locodes"][discharge],), (NAMES["ports"][discharge],))  # fmt: skip
    ship_names = rng.sample(NAMES["ships"], 4)  # three ships in the table, one that is not
    ships = [ShipFacts(name, rng.choice(SIZES), rng.random() < 0.4, rng.randint(2, 30), _nm(rng.randint(150, 9000)))
             for name in ship_names[:3]]  # fmt: skip
    focus = rng.randrange(3)

    # The "no" shape and the shape of its "yes" twin. A "no" shape is drawn more often when it is weak, and
    # when its "yes" partners are weak (its own factor times the mean factor of its partners).
    no_shapes = [s for s in PARTNERS if s not in out]
    no_weights = [_factor(weights, s) * sum(w * _factor(weights, p) for p, w in PARTNERS[s]) / sum(w for _, w in PARTNERS[s])
                  for s in no_shapes]  # fmt: skip
    shape = rng.choices(no_shapes, no_weights)[0]
    port_slot = rng.choice(("load", "discharge"))
    names = {"c": customer, "p": view.load_name if port_slot == "load" else view.discharge_names[0],
             "s": ships[focus].name}  # fmt: skip
    slot_of = {"customer": "customer", "port": port_slot, "house": "house", "ship": f"ship{focus}"}
    rule = _make_rule(rng, shape, names, slot_of)
    options = [(p, w) for p, w in PARTNERS[shape] if not (rule.card == "ship" and p == "other_ship")]
    partner = _pick(rng, options, weights)

    # Things that are the same in both twins: now and then a second rule on another card that the asked ship
    # passes, and notes about other things.
    notes: dict[str, list] = {}
    background: list[_Rule] = []
    if shape != "customer_blocked" and rng.random() < 0.4:
        if shape == "distance_limit":
            second = _make_rule(rng, rng.choice(("age_limit", "scrubber")), names, slot_of)
        elif shape == "port_closed":
            ship_rules = [s for s in ("age_limit", "scrubber", "named_ship") if s not in out]
            second = _make_rule(rng, rng.choice(ship_rules), names, slot_of, "customer")
        else:
            second = _make_rule(rng, "distance_limit", names, slot_of, "house")
        if second.slot != rule.slot:
            background.append(second)
            notes.setdefault(second.slot, []).append(second.note)
            if shape in SHIP_SHAPES:
                ships[focus] = _pass(rng, ships[focus], second)
    for slot, kind, name in [("load", "port", view.load_name), ("discharge", "port", view.discharge_names[0]),
                             *((f"ship{i}", "ship", f.name) for i, f in enumerate(ships))]:  # fmt: skip
        if slot != rule.slot and rng.random() < 0.15:
            source, text = rng.choice(OTHER_FACTS[kind])
            notes.setdefault(slot, []).append((text.format(p=name, s=name), source, _day(rng)))

    # Twin "a": the rule is on its card and it bites.
    notes_a = {slot: list(lines) for slot, lines in notes.items()}
    notes_a.setdefault(rule.slot, []).append(rule.note)
    ships_a = list(ships)
    if shape in SHIP_SHAPES:
        ships_a[focus] = _fail(rng, ships[focus], rule)
    q1_a, q2_a = (shape, "") if shape in Q1_SHAPES else ("", shape)
    ask = focus if shape in SHIP_SHAPES else None
    twin_a = _freeze(pair_id + "a", view, notes_a, set(), ships_a, [rule, *background], q1_a, ask, q2_a)

    # Twin "b": one fact or one note is different, and the answer is yes.
    notes_b = {slot: list(lines) for slot, lines in notes_a.items()}
    ships_b, rules_b, marked = list(ships_a), list(background), set()
    if partner == "rule_passed":
        ships_b[focus] = _pass(rng, ships_a[focus], rule)
        rules_b.append(rule)
    elif partner == "other_ship":  # the same rule about another ship (one of the table, or one that is not)
        other = rng.choice([n for n in ship_names if n != rule.ship])
        changed = replace(rule, note=(rule.note[0].replace(rule.ship, other), *rule.note[1:]), ship=other)
        notes_b[rule.slot][-1] = changed.note
        rules_b.append(changed)
    elif partner in ("rule_ended", "port_reopened"):
        source, text = rng.choice(ENDED[(shape, rule.card)])
        notes_b[rule.slot].append((text.format(c=customer, p=names["p"], s=rule.ship), source, _day(rng, rule.note[2])))
    elif partner == "other_fact":
        source, text = rng.choice(OTHER_FACTS[rule.card])
        notes_b[rule.slot][-1] = (text.format(c=customer, p=names["p"], s=names["s"]), source, rule.note[2])
    elif partner == "ship_rule_on_q1":  # a customer rule about ships: question 1 is still yes
        ship_rule = _make_rule(rng, rng.choice([s for s in SHIP_SHAPES if s not in out]), names, slot_of, "customer")
        notes_b[rule.slot][-1] = ship_rule.note
        rules_b.append(ship_rule)
    else:  # title_only: the note is gone, the card keeps its title
        notes_b[rule.slot] = []
        marked.add(rule.slot)
    q1_b, q2_b = (partner, "") if shape in Q1_SHAPES else ("", partner)
    twin_b = _freeze(pair_id + "b", view, notes_b, marked, ships_b, rules_b, q1_b, ask, q2_b)
    return twin_a, twin_b


def make_requests(n: int, seed: int, weights: dict[str, float] | None = None,
                  shapes_out: Collection[str] = ()) -> list[MadeUpRequest]:  # fmt: skip
    """n made-up requests, in pairs of twins ("...a" bites, "...b" does not). Limits: 8 to 25 years, and
    2,000 to 7,000 nm in steps of 100 WITHOUT any FORBIDDEN_LIMITS value. `weights` (shape -> factor) raise
    the share of weak shapes. A factor under MIN_FACTOR (0, a negative number) counts as MIN_FACTOR, so a
    shape can become rare but the draw never fails. `shapes_out`: "no" shapes that are not made at all (see
    the module text)."""
    rng = random.Random(seed + 5100)
    left_out = _out(shapes_out)
    out: list[MadeUpRequest] = []
    k = 0
    while len(out) < n:
        out += _twins(rng, f"P{seed}-{k:06d}", weights or {}, left_out)
        k += 1
    if len(out) > n:  # an odd n: the last pair gives one twin only
        out.pop(rng.randrange(len(out) - 2, len(out)))
    return out


def _limit_of(cards: Sequence[CardView | None]) -> tuple[float, str] | None:
    """The limit in the shown notes: a distance first (the wall test looks at it), else an age, else None."""
    limits = limits_in(n.text for c in cards if c is not None for n in c.notes)
    limits.sort(key=lambda lim: lim.unit != "nm")
    return (limits[0].value, limits[0].unit) if limits else None


def cases_of(reqs: Sequence[MadeUpRequest]) -> list[Case]:
    """The Q1 and Q2 cases of made-up requests: one case per request (the question its shape is about).
    Twins share a pair_id. Half yes, half no overall, because every pair has one of each."""
    out: list[Case] = []
    for req in reqs:
        pair = req.group_id[:-1] if req.group_id[-1:] in ("a", "b") else ""
        if req.q1_shape:
            cards = [req.customer_card, *req.port_cards]
            out.append(Case(f"{req.group_id}-q1", "q1", req.q1_shape, "yes" if req.may_take else "no",
                            q1_prompt(req.view, [c for c in cards if c is not None]), pair_id=pair,
                            limit=_limit_of(cards)))  # fmt: skip
        for i, ship in enumerate(req.ships):
            if not ship.shape:
                continue
            cards = [req.customer_card, ship.card, req.house_card]
            out.append(Case(f"{req.group_id}-q2-{i}", "q2", ship.shape, "yes" if ship.allowed else "no",
                            q2_prompt(req.view, ship.facts, [c for c in cards if c is not None]), pair_id=pair,
                            limit=_limit_of(cards)))  # fmt: skip
    return out


# ---------------------------------------------------------------------------- filing cases


def file_rules(shapes_out: Collection[str] = ()) -> tuple[tuple[str, str, str], ...]:
    """FILE_RULES without the sentences of the shapes that are out, in the same order."""
    left_out = _out(shapes_out)
    return tuple(rule for shape, rule in FILE_RULE_OF.items() if shape not in left_out)


def filing_cases(n: int, seed: int, shapes_out: Collection[str] = ()) -> list[Case]:
    """n filing cases from made-up corrections, in both operator styles (with the key and plain). Half yes
    (the right card), half no (a wrong card, or a correction that has no rule at all). No sentence of a shape in
    `shapes_out`."""
    rng = random.Random(seed + 5200)
    rules = file_rules(shapes_out)
    out: list[Case] = []
    k = 0
    while len(out) < n:
        group, k = f"F{seed}-{k:06d}", k + 1
        customer = rng.choice(NAMES["customers"])
        load, discharge = rng.sample(NAMES["ports"], 2)
        view = RequestView(customer, rng.choice(NAMES["commodities"]), "ZZLOD", load, ("ZZDIS",), (discharge,))
        answered, good = rng.sample(NAMES["ships"], 2)
        kind, with_key, plain = rng.choice(rules)
        port = rng.choice((load, discharge))
        distance = rng.choice(NM_LIMITS)
        fill = {"c": customer, "p": port, "s": answered, "g": good, "n": rng.choice(YEAR_LIMITS), "d": f"{distance:,}"}
        is_plain = rng.random() < 0.5
        sentence = (plain if is_plain else with_key).format(**fill)
        limit = (float(distance), "nm") if "{d}" in plain else None
        display = {"customer": customer, "port": port, "house": ""}
        cards = [("customer", customer), ("port", load), ("port", discharge), ("ship", answered), ("house", "")]

        out.append(Case(f"{group}-file-0", "file", "file_right", "yes",
                        filing_prompt(view, answered, sentence, kind, display[kind]), limit=limit))  # fmt: skip
        if rng.random() < 0.3:  # a correction without a rule: no card is right
            text = rng.choice(NO_RULE_TEXTS).format(**fill)
            shown = None if rng.random() < 0.2 else answered  # now and then we had answered "no ship"
            wrong_kind, wrong_name = rng.choice([c for c in cards if shown or c[0] != "ship"])
            out.append(Case(f"{group}-file-1", "file", "file_no_rule", "no",
                            filing_prompt(view, shown, text, wrong_kind, wrong_name)))  # fmt: skip
        else:
            wrong = [c for c in cards if c != (kind, display[kind])]
            hard = [c for c in wrong if c[0] == HARD_WRONG.get(plain)]
            wrong_kind, wrong_name = rng.choice(hard if hard and rng.random() < 0.6 else wrong)
            out.append(Case(f"{group}-file-1", "file", "file_wrong_card", "no",
                            filing_prompt(view, answered, sentence, wrong_kind, wrong_name), limit=limit))  # fmt: skip
    return out[:n]


def make_cases(n: int, seed: int, weights: dict[str, float] | None = None, filing_share: float = 0.0,
               shapes_out: Collection[str] = ()) -> list[Case]:  # fmt: skip
    """n made-up cases in total: round(n * filing_share) filing cases, the rest Q1 and Q2 cases, mixed.
    The same seed gives the same cases. `shapes_out`: "no" shapes that are not made (see the module text)."""
    n_file = round(n * filing_share)
    out = cases_of(make_requests(n - n_file, seed, weights, shapes_out)) + filing_cases(n_file, seed, shapes_out)
    random.Random(seed + 5300).shuffle(out)
    return out


# ---------------------------------------------------------------------------- real old cases


def _closed(card: CardView) -> bool:
    """A port card whose newest word on open or closed says closed."""
    closed = False
    for note in card.notes:  # oldest first
        text = note.text.lower()
        if any(w in text for w in STATE_OPEN):
            closed = False
        elif any(w in text for w in STATE_CLOSED):
            closed = True
    return closed


def _dev_month_end(last: datetime) -> datetime:
    """A GUESS of where the test weeks start, used only when `before` is not given: the first day of the
    month after next. It is right when `history` is the training emails only (they end one month before the
    test weeks; the month between is kept for tuning). It is one month too late when the tuning emails are in
    `history` too. So callers that know the real start should pass it as `before`."""
    months = last.year * 12 + last.month + 1  # counted from 0: the month after next
    return datetime(months // 12, months % 12 + 1, 1, tzinfo=last.tzinfo)


def history_cases(history: Sequence[HistoryRecord], handbook: str, documents: Sequence[Document],
                  news: Sequence[NewsItem], seed: int, before: datetime | None = None,
                  history_notes: bool = False) -> list[Case]:  # fmt: skip
    """Cases from real old emails, with the cards built the way the system builds them at its start (the
    handbook, the documents and the news; no corrections, no hand notes). With `history_notes` (the config key
    fresh.cards.history_notes, on in the fresh configs) the old operator notes are filed too, exactly as
    FreshSystem.start files them (CardBook.file_history, source "history"): so the training cases show the same
    cards the runs start with, and the model sees the source word "history" in training. Without it, old operator
    notes are not filed (the behaviour before 29 Nov).

    * Q2 "yes" for the ship the operator chose.
    * Q2 "no" for a ship above the chosen one, only when a shown note explains it: the ship's fact line says
      "more than" a limit of a shown note.
    * Q1 "no" when the operator took no ship and a shown port card says closed, suspended or no cargo
      operations (and no newer note says it reopened). Q1 "yes" when a ship was chosen and cards were shown.

    Raises ValueError when a document or news item is dated in the test weeks: on or after `before`.
    Pass the real start of the test weeks: `before=course.stream_start`. Without `before` the start is only
    guessed from the last old email (see `_dev_month_end`), which is right for the training emails alone.
    An old email dated on or after `before` is refused the same way.
    """
    if not history:
        return []
    last = max(h.request.received_at for h in history)
    cutoff = before or _dev_month_end(last)
    late = [h.request.request_id for h in history if before is not None and h.request.received_at >= before]
    late += [d.doc_id for d in documents if d.available_at >= cutoff]
    late += [n.news_id for n in news if n.available_at >= cutoff]
    if late:
        raise ValueError(f"items dated on or after {cutoff.date()} are from the test weeks: {late[:5]}")

    index, book = NameIndex(), CardBook()
    for h in history:
        index.add_request(h.request)
    first = min((x.available_at for x in documents), default=None)
    first = first or min((x.available_at for x in news), default=last)
    book.file_text(handbook, "handbook", first, "handbook", index)
    for d in documents:
        book.file_text(d.text, d.kind, d.available_at, d.doc_id, index)
    for n in news:
        book.file_text(n.text, "news", n.available_at, n.news_id, index)
    book.refile(index)
    if history_notes:  # the same order as FreshSystem.start: documents and news, refile, then the old notes
        book.file_history([h for h in history if h.operator_note], index)

    out: list[Case] = []

    def add(case_id: str, question: str, answer: str, prompt: str) -> None:
        out.append(Case(case_id, question, "history", answer, prompt, source="history"))

    for h in history:
        req = h.request
        if req.automatic:  # no ship can do the job: the system is never asked
            continue
        view = request_view(req)
        q1 = book.q1_cards(req)
        closed = any(_closed(c) for c in q1 if c.kind == "port")
        if h.chosen == NO_SHIP and closed:
            add(f"{req.request_id}-q1", "q1", "no", q1_prompt(view, q1))
        elif h.chosen != NO_SHIP and q1 and not closed:
            add(f"{req.request_id}-q1", "q1", "yes", q1_prompt(view, q1))
        if closed:
            continue
        for i, quote in enumerate(req.table):
            prompt = q2_prompt(view, facts_of(quote, req.received_at), book.q2_cards(req, quote))
            ship_line = next(line for line in prompt.splitlines() if line.startswith("Ship: "))
            over = bool(MORE_THAN.search(ship_line))
            if quote.vessel_id == h.chosen:
                if not over:
                    add(f"{req.request_id}-q2-{i}", "q2", "yes", prompt)
                break
            if over:
                add(f"{req.request_id}-q2-{i}", "q2", "no", prompt)
    random.Random(seed + 5400).shuffle(out)
    return out


def drop_copies(cases: Sequence[Case]) -> list[Case]:
    """The cases without exact copies: of several cases with the same prompt and the same answer only the
    first one stays. Real old emails repeat a lot (the same customer, ship and cards), and a copy teaches
    nothing new."""
    seen: set[tuple[str, str]] = set()
    out: list[Case] = []
    for c in cases:
        key = (c.prompt, c.answer)
        if key not in seen:
            seen.add(key)
            out.append(c)
    return out


def paul_cases(path: Path | None) -> list[Case]:
    """Paul's pairs, when his file is on the laptop: one case per line, in the form of Case.to_dict().
    An empty list when the path is None or the file is missing (decision D9). Also an empty list, with one
    log line, when the file cannot be read in that form: the night runs without Paul's pairs, it does not stop."""
    if path is None:
        return []
    try:
        return [replace(c, source="paul") for c in read_cases(Path(path))]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
        log.warning("Paul's pairs in %s are not in the Case.to_dict() form, going on without them: %r", path, err)
        return []


# ---------------------------------------------------------------------------- the wall


def _rule_lines(prompt: str) -> list[str]:
    """The lines of a prompt that can state a rule: card notes and the operator's sentence."""
    return [line.lower() for line in prompt.splitlines() if line.startswith(("- ", "Operator: "))]


def wall_problems(cases: Sequence[Case], real_names: Iterable[str]) -> list[str]:
    """Empty when clean. Finds:

    * a real customer, port, ship or commodity name in a made-up case (whole words, any case);
    * a case that states a Parana scrubber rule, a Maghreb Milling / Elbe Trader rule or the Delta Fert block;
    * a case that is not a real old one whose `limit` is in FORBIDDEN_LIMITS or whose prompt has "4,500 nm".
    """
    given = [n.lower().strip() for n in real_names]
    names = {n for n in given if n} | {" ".join(n.replace("_", " ").split()) for n in given if n}
    real = None
    if names:
        real = re.compile(
            r"(?<!\w)(" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r")(?!\w)"
        )
    out: list[str] = []
    for case in cases:
        text = case.prompt.lower()
        if case.source == "madeup" and real is not None:
            found = real.search(text)
            if found:
                out.append(f"{case.case_id}: the real name {found.group(1)!r} in a made-up case")
        for line in _rule_lines(case.prompt):
            if "parana" in line and "scrubber" in line:
                out.append(f"{case.case_id}: states the Parana scrubber rule")
            if "maghreb" in line and "trader" in line:
                out.append(f"{case.case_id}: states the Maghreb Milling / Elbe Trader rule")
            if "delta fert" in line and any(w in line for w in ("quote", "block", "declin", "not take")):
                out.append(f"{case.case_id}: states the Delta Fert block")
        if case.source not in ("history", "weekly"):
            if case.limit is not None and (float(case.limit[0]), case.limit[1]) in FORBIDDEN_LIMITS:
                out.append(f"{case.case_id}: a made-up limit of {case.limit[0]:,.0f} {case.limit[1]}")
            elif FORBIDDEN_TEXT.search(case.prompt):
                out.append(f"{case.case_id}: the prompt has the house limit of 4,500 nm")
    return out
