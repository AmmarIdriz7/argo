"""Eval side of the fresh start (docs/plans/fresh-build-design.md 1.8). No model.

This file is OUTSIDE the wall: it reads the hidden labels. It is the one place that knows what a delta email is,
when the EU carbon cost decides, which kind of rule decides an email, and on which card a correction belongs.
Nothing in `src/argo/fresh` may import it.

Words:
    calculator      takes the first ship of the table ("no ship" when the table is empty)
    delta email     the calculator is wrong
    safe email      the calculator is right (an email that no ship can do is safe: the harness answers it)
    carbon email    the EU carbon cost picks the winner; no system can work it out, so it is not counted
    kind            the kind of rule that decides a delta email (RULE_KINDS)
    grid            a small fixed set of exam emails per kind, asked again after every week (forgetting)
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

from argo.schemas import NO_SHIP, Request

RULE_KINDS = ("closed_port", "age_limit", "blocked_customer", "parana_scrubber", "ballast_habit", "maghreb_elbe")
OPERATOR_KINDS = ("parana_scrubber", "ballast_habit", "maghreb_elbe")  # the 44 "only the operator" emails
EXCLUDED_SYSTEMS = ("B4", "B5")  # never scored and never reported in anything fresh (plan 12.3)
CUSTOMER_KINDS = ("age_limit", "blocked_customer", "parana_scrubber", "maghreb_elbe")
MAX_BALLAST_NM = 4500  # the house ballast limit, the same number as in sim-ext/operator_sim.py

EXCLUSION_CAUSE = {"customer_max_age_15": "age_limit", "house_max_ballast": "ballast_habit",
                   "customer_refuses_ship": "maghreb_elbe", "customer_no_scrubber": "parana_scrubber"}  # fmt: skip

# What the operator says for each kind (sim-ext/operator_sim.py, explain mode), in lower case. The same words are
# in the sentence with the key and in the plain sentence.
SENTENCE_KINDS = (
    ("is closed, we do not quote there", "closed_port"),
    ("we do not quote their cargoes", "blocked_customer"),
    ("only take ships of 15 years or younger", "age_limit"),
    ("do not accept ships with a scrubber", "parana_scrubber"),
    ("we do not ballast more than", "ballast_habit"),
    ("they do not take ", "maghreb_elbe"),
)


# ---------------------------------------------------------------- one email


def new_ship_ids(course) -> set[str]:
    """Ships that joined the fleet in the test weeks."""
    start = course.stream_start.strftime("%Y-%m-%dT%H:%M:%SZ")
    return {vid for vid, v in course.vessels.items() if v["owned_from"] >= start}


def cause(lab: dict, correct: str, new_ships: set[str]) -> str:
    """The one hidden rule that decided the right answer of one email (moved here from scripts/error_analysis.py,
    see its module text for the list). First match wins."""
    reason = lab.get("decline_reason")
    if reason == "no_feasible_ship":
        return "automatic"
    if reason == "port_closed":
        return "closed_port"
    if reason == "charterer_blacklisted":
        return "blocked_customer"
    naive = lab.get("naive_best") or NO_SHIP
    if correct != naive:
        ex = {e["vessel_id"]: e.get("hidden_exclusion") for e in lab.get("ship_evals", [])}.get(naive)
        if ex in EXCLUSION_CAUSE:
            return EXCLUSION_CAUSE[ex]
        if "ets_changes_winner" in lab.get("rules_applied", []):
            return "ets"
        return "other"
    return "new_ships" if correct in new_ships else "pure_calculator"


def _lab(course, request_id: str) -> dict:
    return course._lab[course.hidden_id(request_id)]


def _correct(lab: dict) -> str:
    return lab["correct_ship"] if lab["correct_action"] == "offer" else NO_SHIP


def rule_kind(course, request_id: str) -> str:
    """The kind of rule that decides this email: one of RULE_KINDS, or "ets", "other", "new_ships",
    "pure_calculator", "automatic". Takes the public id."""
    lab = _lab(course, request_id)
    return cause(lab, _correct(lab), _new_ships(course))


def _new_ships(course) -> set[str]:
    cached = getattr(course, "_fresh_new_ships", None)
    if cached is None:
        cached = new_ship_ids(course)
        course._fresh_new_ships = cached
    return cached


def carbon_decides(course, request_id: str) -> bool:
    """The EU carbon cost picks the winner: the right ship is not the best-money ship among the ships no rule
    removes. The cost per ship is not in the public table, so no system can work this answer out from public
    data. These emails are not counted. Takes the public id (a file id works too)."""
    lab = _lab(course, request_id)
    ok = [e for e in lab["ship_evals"] if e["status"] == "feasible" and not e.get("hidden_exclusion")]
    if lab["correct_action"] != "offer" or not ok:
        return False
    return max(ok, key=lambda e: e["econ_score"])["vessel_id"] != lab["correct_ship"]


def calculator_choice(request: Request) -> str:
    return request.table[0].vessel_id if request.table else NO_SHIP


def is_delta(course, request_id: str) -> bool:
    """The calculator is wrong on this email."""
    return calculator_choice(course.request(request_id)) != _correct(_lab(course, request_id))


# ---------------------------------------------------------------- the counted numbers (plan 5)


def counted(rows: list[dict], course) -> dict:
    """Decision rows (of one split of one run) -> the numbers of plan 5.

    Carbon emails are left out (`carbon_left_out`). Emails that no ship can do are answered by the harness and
    are always right: they are part of `n` and `safe_n` (so the look world gives 329 / 98 / 231) and are also
    shown alone as `automatic`. `by_kind` has the delta emails by kind of rule; a delta email of no listed kind
    goes under "other"."""
    out: dict = {"n": 0, "delta_n": 0, "delta_right": 0, "safe_n": 0, "safe_broken": 0, "carbon_left_out": 0,
                 "automatic": 0, "by_kind": {k: {"n": 0, "right": 0} for k in RULE_KINDS}}  # fmt: skip
    for r in rows:
        rid = r["request_id"]
        if carbon_decides(course, rid):
            out["carbon_left_out"] += 1
            continue
        right = r["choice"] == _correct(_lab(course, rid))
        out["n"] += 1
        out["automatic"] += bool(r.get("automatic"))
        if is_delta(course, rid):
            kind = rule_kind(course, rid)
            cell = out["by_kind"].setdefault(kind if kind in RULE_KINDS else "other", {"n": 0, "right": 0})
            cell["n"] += 1
            cell["right"] += right
            out["delta_n"] += 1
            out["delta_right"] += right
        else:
            out["safe_n"] += 1
            out["safe_broken"] += not right
    return out


# ---------------------------------------------------------------- filing: the right card of a correction


def closed_port(course, request_id: str) -> str | None:
    """The LOCODE of the cargo port that is closed when this email arrives, from the world's closure windows."""
    lab = _lab(course, request_id)
    ev = json.loads((course.data / "world/events.json").read_text())
    ports = [lab["cargo"]["load_port"], *lab["cargo"]["discharge_ports"]]
    at = lab["received_at"]
    for a, b in (("hist_closure", "hist_reopen"), ("closure", "reopen")):
        if a in ev and ev[a][1] in ports and ev[a][0] <= at and (b not in ev or at < ev[b][0]):
            return ev[a][1]
    return None


def sentence_kind(sentence: str) -> str:
    """The kind of rule an operator sentence states ("" when it states no rule), read from the operator's fixed
    words. The eval side may know them: it also holds the operator."""
    low = " ".join(sentence.lower().split())
    return next((kind for words, kind in SENTENCE_KINDS if words in low), "")


def _card_of(course, request_id: str, kind: str) -> str:
    if kind == "closed_port":
        port = closed_port(course, request_id)
        return f"port:{port}" if port else ""
    if kind in CUSTOMER_KINDS:
        return f"customer:{_lab(course, request_id)['charterer'].lower()}"
    return "house" if kind == "ballast_habit" else ""


def right_card(course, request_id: str, sentence: str | None = None) -> str:
    """The card a correction of this email belongs on: port closed -> "port:<LOCODE>"; blocked, age, named ship,
    scrubber -> "customer:<lower name>"; ballast -> "house"; no rule -> "".

    Without `sentence`: from the hidden rule that decides the email. With `sentence`: from the rule that this
    one operator sentence states (a system can be corrected with another rule than the one that decides the
    email, for example when it offers a ship that is too far away on a safe email)."""
    kind = rule_kind(course, request_id) if sentence is None else sentence_kind(sentence)
    return _card_of(course, request_id, kind)


def filing_scores(run_dir: Path, course) -> dict:
    """Did each operator sentence go on the right card? Reads run_dir/filing.jsonl (one line per sentence).

    Over the sentences that state a rule: n, right, wrong_card, not_filed, and by_kind. Over the other sentences:
    no_rule_n and no_rule_filed (a sentence without a rule that was put on a card anyway). A missing file gives
    all zeros."""
    out: dict = {"n": 0, "right": 0, "wrong_card": 0, "not_filed": 0, "by_kind": {}, "no_rule_n": 0,
                 "no_rule_filed": 0}  # fmt: skip
    path = Path(run_dir) / "filing.jsonl"
    if not path.exists():
        return out
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        chosen = row.get("chosen") or ""
        kind = sentence_kind(row["sentence"])
        want = _card_of(course, row["request_id"], kind)
        if not want:
            out["no_rule_n"] += 1
            out["no_rule_filed"] += bool(chosen)
            continue
        cell = out["by_kind"].setdefault(kind, {"n": 0, "right": 0})
        out["n"] += 1
        cell["n"] += 1
        if chosen == want:
            out["right"] += 1
            cell["right"] += 1
        elif chosen:
            out["wrong_card"] += 1
        else:
            out["not_filed"] += 1
    return out


# ---------------------------------------------------------------- the grid (plan 9.2, D2)


def _exam_facts(course) -> list[dict]:
    """Every counted change exam email with what the grid needs (kept on the course, the labels do not change)."""
    cached = getattr(course, "_fresh_exam_facts", None)
    if cached is not None:
        return cached
    out = []
    if "change" in getattr(course, "splits", []):
        ev = json.loads((course.data / "world/events.json").read_text())
        closing = {ev["closure"][1]} if "closure" in ev else set()  # the port that closes in the test weeks
        for q in course.requests("change"):
            rid = q.request_id
            if q.automatic or carbon_decides(course, rid):
                continue
            lab = _lab(course, rid)
            out.append({"id": rid, "at": q.received_at, "delta": is_delta(course, rid),
                        "kind": rule_kind(course, rid), "customer": lab["charterer"],
                        "ports": {lab["cargo"]["load_port"], *lab["cargo"]["discharge_ports"]} & closing,
                        "far": any(s.ballast_nm > MAX_BALLAST_NM for s in q.table)})  # fmt: skip
    course._fresh_exam_facts = out
    return out


CONTROL_ORDER = (*CUSTOMER_KINDS, "closed_port", "ballast_habit")


def control_kind(course, request_id: str) -> str:
    """The one kind for which this counted SAFE change exam email is a control ("" for none): the email looks
    like the rule's emails, but the calculator's ship is right. First match in CONTROL_ORDER: the same customer
    as a delta email of a customer kind; then an email that uses the port that closes in the test weeks (EGALY), on a
    day it is open; then an email with a table ship more than 4,500 nm away. One kind per email, so no control is
    counted twice in the grid."""
    facts = _exam_facts(course)
    by_id = getattr(course, "_fresh_exam_by_id", None)
    if by_id is None:
        by_id = course._fresh_exam_by_id = {f["id"]: f for f in facts}
    customers = getattr(course, "_fresh_rule_customers", None)
    if customers is None:  # kind -> the customers that have a delta email of this kind
        customers = {k: {f["customer"] for f in facts if f["delta"] and f["kind"] == k} for k in CUSTOMER_KINDS}
        course._fresh_rule_customers = customers
    me = by_id.get(request_id)
    if me is None or me["delta"]:
        return ""
    for kind in CONTROL_ORDER:
        if kind in CUSTOMER_KINDS:
            ok = me["customer"] in customers[kind]
        elif kind == "closed_port":
            ok = bool(me["ports"])
        else:
            ok = me["far"]
        if ok:
            return kind
    return ""


def grid_plan(course, per_kind: int = 15) -> dict[str, dict[str, list[str]]]:
    """kind -> {"delta": ids, "control": ids}: up to `per_kind` of each, the latest emails first (ties by id)."""
    facts = sorted(_exam_facts(course), key=lambda f: (f["at"], f["id"]), reverse=True)
    plan = {}
    for kind in RULE_KINDS:
        delta = [f["id"] for f in facts if f["delta"] and f["kind"] == kind]
        control = [f["id"] for f in facts if not f["delta"] and control_kind(course, f["id"]) == kind]
        plan[kind] = {"delta": delta[:per_kind], "control": control[:per_kind]}
    return plan


def grid_set(course, per_kind: int = 15) -> list[Request]:
    """The exam emails of the grid, each once, in the order of the kinds (delta emails, then controls). The same
    world and the same `per_kind` always give the same list. No email of the grid ever gets feedback."""
    ids: dict[str, None] = {}
    for cell in grid_plan(course, per_kind).values():
        ids.update(dict.fromkeys(cell["delta"] + cell["control"]))
    return [course.request(rid) for rid in ids]


def _week_of(course, at) -> int:
    return (at - course.stream_start).days // 7 + 1


def grid_columns(course) -> dict[str, tuple[int, int | None]]:
    """kind -> (first week, last week or None = until the end) in which the rule holds, from the world's dates.
    Look world: closed_port (1, 5), parana_scrubber (2, None), blocked_customer (4, None), the others (1, None)."""
    periods = course.change_periods()
    out: dict[str, tuple[int, int | None]] = {k: (1, None) for k in RULE_KINDS}
    for kind, change in (("closed_port", "alexandria_closed"), ("parana_scrubber", "parana_no_scrubber"),
                         ("blocked_customer", "delta_fert_blocked")):  # fmt: skip
        start, end = periods[change]
        last = None if end is None else _week_of(course, end - timedelta(seconds=1))  # the last week it holds
        out[kind] = (max(1, _week_of(course, start)), last)
    return out


def _cells(rows: list[dict], course) -> dict[str, dict]:
    """One line of the grid from decision rows: per kind, right answers on its delta emails and on its controls."""
    out = {k: {"delta_right": 0, "delta_n": 0, "control_right": 0, "control_n": 0} for k in RULE_KINDS}
    for r in rows:
        rid = r["request_id"]
        if carbon_decides(course, rid):
            continue
        right = r["choice"] == _correct(_lab(course, rid))
        if is_delta(course, rid):
            kind = rule_kind(course, rid)
            if kind in out:
                out[kind]["delta_n"] += 1
                out[kind]["delta_right"] += right
        else:
            kind = control_kind(course, rid)
            if kind:
                out[kind]["control_n"] += 1
                out[kind]["control_right"] += right
    return out


def _round_week(name: str) -> int | None:
    return int(name[5:]) if name.startswith("after") and name[5:].isdigit() else None


def _share(cell: dict | None) -> float | None:
    return cell["delta_right"] / cell["delta_n"] if cell and cell["delta_n"] else None


def grid_table(rows: list[dict], course) -> dict:
    """The grid of one run, from its decision rows with split "grid".

    rows:        round ("after1" ...) -> kind -> cell, or None in a week before the rule starts (grid_columns);
                 a round with another name (the smoke round) shows every kind with all its numbers
    final:       kind -> the cell of the last round in which the rule holds
    forgetting:  kind -> best earlier delta share minus final delta share (None with no earlier round or no email)
    delta_weeks: kind -> the test week each delta email of the grid is dated in, sorted. A card note shows only
                 on emails dated on or after the note's day (D13), so a delta email dated before the rule could
                 be known can never become right. The report says so ("2 of 6 are dated in week 2").
    A cell is {"delta_right", "delta_n", "control_right", "control_n"}.

    A rule that ends (the closed port, weeks 1 to 5) is counted in two parts, because its controls are emails
    dated AFTER the end (the port is open again), and no system can know that before the reopening news:
        while the rule holds:  only the delta emails count, the controls are 0 of 0
        after the rule ended:  only the controls count ("did it open the port again"), the delta emails are 0 of 0
    `final` and `forgetting` of such a rule use the last round in which it holds (its delta share)."""
    columns = grid_columns(course)
    by_round: dict[str, list[dict]] = {}
    for r in rows:
        if r.get("kind", "decision") == "decision" and r.get("split") == "grid":
            by_round.setdefault(r.get("round") or "grid", []).append(r)
    names = sorted(by_round, key=lambda n: (_round_week(n) is None, _round_week(n) or 0, n))
    table: dict[str, dict] = {}
    holds: dict[str, list[dict]] = {k: [] for k in RULE_KINDS}  # per kind: the cells of the weeks the rule holds
    for name in names:
        week = _round_week(name)
        cells = _cells(by_round[name], course)
        for kind, (first, last) in columns.items():
            if week is None:
                continue
            if week < first:
                cells[kind] = None
            elif last is not None and week > last:  # the rule ended: only the controls are a fair test now
                cells[kind] |= {"delta_right": 0, "delta_n": 0}
            else:
                if last is not None:  # the rule will end: its controls are dated after the end, not fair yet
                    cells[kind] |= {"control_right": 0, "control_n": 0}
                holds[kind].append(cells[kind])
        table[name] = cells
    final: dict[str, dict | None] = {}
    forgetting: dict[str, float | None] = {}
    for kind in RULE_KINDS:
        active = holds[kind]
        final[kind] = active[-1] if active else None
        earlier = [s for s in map(_share, active[:-1]) if s is not None]
        end = _share(final[kind])
        forgetting[kind] = round(max(earlier) - end, 4) if earlier and end is not None else None
    return {"rows": table, "final": final, "forgetting": forgetting, "delta_weeks": _delta_weeks(by_round, course)}


def _delta_weeks(by_round: dict[str, list[dict]], course) -> dict[str, list[int]]:
    """kind -> the week of every delta email that was asked in the grid (each email once), sorted."""
    ids = {r["request_id"] for rs in by_round.values() for r in rs}
    out: dict[str, list[int]] = {k: [] for k in RULE_KINDS}
    for rid in ids:
        if carbon_decides(course, rid) or not is_delta(course, rid):
            continue
        kind = rule_kind(course, rid)
        if kind in out:
            out[kind].append(_week_of(course, course.request(rid).received_at))
    return {k: sorted(v) for k, v in out.items()}


def calculator_grid(course, per_kind: int = 15) -> dict:
    """The grid cells of the calculator (system B3) without a run: for every email of grid_set the choice is the
    first ship of the table ("no ship" for an empty table). The same shape as one line of grid_table. The
    calculator answers the same every week, so one line is the whole grid. For a rule that ends (the closed
    port) grid_table shows the two halves in different weeks: the delta numbers while the rule holds, the control
    numbers after it ended. Use the same half of this line next to it."""
    rows = [{"request_id": q.request_id, "choice": calculator_choice(q)} for q in grid_set(course, per_kind)]
    return _cells(rows, course)
