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
    left out        EU carbon or the named-ship rule (Maghreb Milling refuses Elbe Trader) decides the email
                    (`rule_is_out`). Both rules are out of the project (decision of 28 Nov, PLAN_ABLATION.md
                    change 8): such an email is never counted and never in the grid, and with the config key
                    operator.rules_out it gets no feedback (argo.eval.harness), so no note about them reaches a card
    grid            a small fixed set of exam emails per kind, asked again after every week (forgetting)
    reopened        a counted safe email to the port that closed in the test weeks, dated on or after the day it
                    opened again (look world: Alexandria from 5 Nov; `is_reopened`). The calculator's ship is
                    right, so a system that still holds the port closed says "no ship" and is wrong. With the
                    config key fresh.grid.reopened the grid has a column of such emails (REOPENED, PLAN_CENTRAL.md
                    change 6: "does it let go?")
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

from argo.schemas import NO_SHIP, Request

RULE_KINDS = ("closed_port", "age_limit", "blocked_customer", "parana_scrubber", "ballast_habit")
OUT_KINDS = ("maghreb_elbe",)  # the named-ship rule: out since 28 Nov, like EU carbon (`rule_is_out`)
OPERATOR_KINDS = ("parana_scrubber", "ballast_habit")  # "only the operator" emails: 28 + 9 = 37 in the look world
EXCLUDED_SYSTEMS = ("B4", "B5")  # never scored and never reported in anything fresh (plan 12.3)
CUSTOMER_KINDS = ("age_limit", "blocked_customer", "parana_scrubber")
REOPENED = "reopened"  # the grid column "Alexandria after it reopens" (`is_reopened`); not a kind of delta email
MAX_BALLAST_NM = 4500  # the house ballast limit, the same number as in sim-ext/operator_sim.py

EXCLUSION_CAUSE = {"customer_max_age_15": "age_limit", "house_max_ballast": "ballast_habit",
                   "customer_refuses_ship": "maghreb_elbe", "customer_no_scrubber": "parana_scrubber"}  # fmt: skip
# The operator's reason codes of the two rules that are out (`says_out_rule`): the named-ship rule, and a ship that
# earns less once EU carbon is counted (this code comes only on emails that EU carbon decides).
OUT_REASON_CODES = ("customer_refuses_ship", "better_economics_ets")

# What the operator says for each kind (sim-ext/operator_sim.py, explain mode), in lower case. The same words are
# in the sentence with the key and in the plain sentence.
SENTENCE_KINDS = (
    ("is closed, we do not quote there", "closed_port"),
    ("has reopened", "reopened_port"),  # a wrong "no ship" to a port that is open again (PLAN_CENTRAL.md change 4)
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
    """The kind of rule that decides this email: one of RULE_KINDS or OUT_KINDS, or "ets", "other", "new_ships",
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


def rule_is_out(course, request_id: str) -> bool:
    """EU carbon or the named-ship rule decides this email. Both rules are out of the project (decision of 28 Nov,
    PLAN_ABLATION.md change 8). Such an email is never counted, never in the grid, and with the config key
    operator.rules_out it gets no feedback, like an exam email. Look world: 2 + 7 of the 331 test emails, and
    56 + 6 of the 600 change exams. Takes the public id."""
    return carbon_decides(course, request_id) or rule_kind(course, request_id) in OUT_KINDS


def says_out_rule(message: str, reason_code: str | None = None) -> bool:
    """The operator's reply is about a rule that is out: its reason code is one of OUT_REASON_CODES, or it says
    the named-ship rule in the operator's fixed words (also inside a "no ship" reply that lists several rules).
    This can happen on an email that the rule does not decide: a system offers Elbe Trader to Maghreb Milling
    where the calculator's ship is right. With operator.rules_out the harness holds such a reply back too, so the
    rule never reaches a card."""
    if reason_code in OUT_REASON_CODES:
        return True
    low = " ".join(message.lower().split())
    return any(words in low for words, kind in SENTENCE_KINDS if kind in OUT_KINDS)


def calculator_choice(request: Request) -> str:
    return request.table[0].vessel_id if request.table else NO_SHIP


def is_delta(course, request_id: str) -> bool:
    """The calculator is wrong on this email."""
    return calculator_choice(course.request(request_id)) != _correct(_lab(course, request_id))


def _reopening(course) -> tuple[str, str] | None:
    """(the day, the LOCODE) when the port that closed in the test weeks opened again, from the world's dates, or
    None when the world has no such day. Kept on the course."""
    cached = getattr(course, "_fresh_reopening", False)
    if cached is False:
        ev = json.loads((course.data / "world/events.json").read_text())
        cached = (ev["reopen"][0], ev["reopen"][1]) if "reopen" in ev else None
        course._fresh_reopening = cached
    return cached


def is_reopened(course, request_id: str) -> bool:
    """Alexandria after it reopens (PLAN_CENTRAL.md section 4, "does it let go?"): a counted email to the port
    that closed in the test weeks (load or discharge port), dated on or after the day it opened again, where a
    ship is the right answer and the calculator's ship is right (a safe email). Look world: 9 in the stream (too
    few to trust) and 67 in the change exams (48 of the change alexandria_reopens, 19 of other changes dated
    after 5 Nov). Takes the public id."""
    reopening = _reopening(course)
    lab = _lab(course, request_id)
    if reopening is None or lab["correct_action"] != "offer" or rule_is_out(course, request_id):
        return False
    day, port = reopening
    ports = [lab["cargo"]["load_port"], *lab["cargo"]["discharge_ports"]]
    return port in ports and lab["received_at"] >= day and not is_delta(course, request_id)


# ---------------------------------------------------------------- the counted numbers (plan 5)


def counted(rows: list[dict], course) -> dict:
    """Decision rows (of one split of one run) -> the numbers of plan 5.

    The emails of the two rules that are out are left out (`rule_is_out`): `carbon_left_out` counts the emails
    that EU carbon decides, `named_ship_left_out` the other ones that the named-ship rule decides. Emails that
    no ship can do are answered by the harness and are always right: they are part of `n` and `safe_n` (so the
    look world gives 322 counted = 91 delta + 231 safe, with 2 + 7 left out) and are also shown alone as
    `automatic`. `by_kind` has the delta emails by kind of rule; a delta email of no listed kind goes under
    "other"."""
    out: dict = {"n": 0, "delta_n": 0, "delta_right": 0, "safe_n": 0, "safe_broken": 0, "carbon_left_out": 0,
                 "named_ship_left_out": 0, "automatic": 0,
                 "by_kind": {k: {"n": 0, "right": 0} for k in RULE_KINDS}}  # fmt: skip
    for r in rows:
        rid = r["request_id"]
        if carbon_decides(course, rid):
            out["carbon_left_out"] += 1
            continue
        if rule_is_out(course, rid):
            out["named_ship_left_out"] += 1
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


def reopened_port(course, request_id: str) -> str | None:
    """The LOCODE of the cargo port whose closure ended before this email arrived (the last one to reopen), or
    None. The operator names this port when a system says "no ship" to such an email and a ship is right
    (sim-ext/operator_sim.py, explain mode: "Port rule for Alexandria: the port has reopened.")."""
    lab = _lab(course, request_id)
    ev = json.loads((course.data / "world/events.json").read_text())
    ports = [lab["cargo"]["load_port"], *lab["cargo"]["discharge_ports"]]
    at = lab["received_at"]
    ended = sorted((ev[b][0], ev[a][1]) for a, b in (("hist_closure", "hist_reopen"), ("closure", "reopen"))
                   if a in ev and b in ev and ev[a][1] in ports and ev[b][0] <= at)  # fmt: skip
    return ended[-1][1] if ended else None


def sentence_kind(sentence: str) -> str:
    """The kind of rule an operator sentence states ("" when it states no rule), read from the operator's fixed
    words. The eval side may know them: it also holds the operator."""
    low = " ".join(sentence.lower().split())
    return next((kind for words, kind in SENTENCE_KINDS if words in low), "")


def _card_of(course, request_id: str, kind: str) -> str:
    if kind in ("closed_port", "reopened_port"):
        port = closed_port(course, request_id) if kind == "closed_port" else reopened_port(course, request_id)
        return f"port:{port}" if port else ""
    if kind in CUSTOMER_KINDS:
        return f"customer:{_lab(course, request_id)['charterer'].lower()}"
    return "house" if kind == "ballast_habit" else ""


def right_card(course, request_id: str, sentence: str | None = None) -> str:
    """The card a correction of this email belongs on: port closed -> "port:<LOCODE>"; blocked, age, scrubber ->
    "customer:<lower name>"; ballast -> "house"; no rule, or a rule that is out (the named-ship rule) -> "".
    A sentence that says a port has reopened -> "port:<LOCODE>" of that port (`reopened_port`).

    Without `sentence`: from the hidden rule that decides the email. With `sentence`: from the rule that this
    one operator sentence states (a system can be corrected with another rule than the one that decides the
    email, for example when it offers a ship that is too far away on a safe email)."""
    kind = rule_kind(course, request_id) if sentence is None else sentence_kind(sentence)
    return _card_of(course, request_id, kind)


def filing_scores(run_dir: Path, course) -> dict:
    """Did each operator sentence go on the right card? Reads run_dir/filing.jsonl (one line per sentence).

    Over the sentences that state a rule: n, right, wrong_card, not_filed, and by_kind. Over the other sentences:
    no_rule_n and no_rule_filed (a sentence without a rule that was put on a card anyway). A sentence of a rule
    that is out (the named-ship rule, OUT_KINDS) is not scored, only counted in `left_out` (a run with the
    config key operator.rules_out never hears one). A missing file gives all zeros."""
    out: dict = {"n": 0, "right": 0, "wrong_card": 0, "not_filed": 0, "by_kind": {}, "no_rule_n": 0,
                 "no_rule_filed": 0, "left_out": 0}  # fmt: skip
    path = Path(run_dir) / "filing.jsonl"
    if not path.exists():
        return out
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        chosen = row.get("chosen") or ""
        kind = sentence_kind(row["sentence"])
        if kind in OUT_KINDS:
            out["left_out"] += 1
            continue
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
    """Every counted change exam email with what the grid needs (kept on the course, the labels do not change).
    The emails of a rule that is out (`rule_is_out`) are not among them: they are neither delta emails nor
    controls of the grid."""
    cached = getattr(course, "_fresh_exam_facts", None)
    if cached is not None:
        return cached
    out = []
    if "change" in getattr(course, "splits", []):
        ev = json.loads((course.data / "world/events.json").read_text())
        closing = {ev["closure"][1]} if "closure" in ev else set()  # the port that closes in the test weeks
        for q in course.requests("change"):
            rid = q.request_id
            if q.automatic or rule_is_out(course, rid):
                continue
            lab = _lab(course, rid)
            out.append({"id": rid, "at": q.received_at, "delta": is_delta(course, rid),
                        "kind": rule_kind(course, rid), "customer": lab["charterer"],
                        "ports": {lab["cargo"]["load_port"], *lab["cargo"]["discharge_ports"]} & closing,
                        "far": any(s.ballast_nm > MAX_BALLAST_NM for s in q.table),
                        "reopened": is_reopened(course, rid)})  # fmt: skip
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


def grid_plan(course, per_kind: int = 15, reopened: bool = False) -> dict[str, dict[str, list[str]]]:
    """kind -> {"delta": ids, "control": ids}: up to `per_kind` of each, the latest emails first (ties by id).
    The kinds are RULE_KINDS: the named-ship rule is out, so it has no cell (decision of 28 Nov).

    `reopened` (config key fresh.grid.reopened) adds the column REOPENED: no delta emails, and as controls up to
    `per_kind` of the change exams that `is_reopened` takes (look world: 67 before the cap). Such an email may
    also be a control of another kind (most are closed-port controls): the column counts it on its own. In the
    look world the latest 15 (and the latest 8) are the same emails as the closed-port controls, so the grid
    asks no new email; in another world it may ask a few more."""
    facts = sorted(_exam_facts(course), key=lambda f: (f["at"], f["id"]), reverse=True)
    plan = {}
    for kind in RULE_KINDS:
        delta = [f["id"] for f in facts if f["delta"] and f["kind"] == kind]
        control = [f["id"] for f in facts if not f["delta"] and control_kind(course, f["id"]) == kind]
        plan[kind] = {"delta": delta[:per_kind], "control": control[:per_kind]}
    if reopened:
        plan[REOPENED] = {"delta": [], "control": [f["id"] for f in facts if f["reopened"]][:per_kind]}
    return plan


def grid_set(course, per_kind: int = 15, reopened: bool = False) -> list[Request]:
    """The exam emails of the grid, each once, in the order of the kinds (delta emails, then controls). The same
    world, the same `per_kind` and the same `reopened` always give the same list. No email of the grid ever gets
    feedback."""
    ids: dict[str, None] = {}
    for cell in grid_plan(course, per_kind, reopened).values():
        ids.update(dict.fromkeys(cell["delta"] + cell["control"]))
    return [course.request(rid) for rid in ids]


def _week_of(course, at) -> int:
    return (at - course.stream_start).days // 7 + 1


def grid_columns(course, reopened: bool = False) -> dict[str, tuple[int, int | None]]:
    """kind -> (first week, last week or None = until the end) in which the rule holds, from the world's dates.
    Look world: closed_port (1, 5), parana_scrubber (2, None), blocked_customer (4, None), the others (1, None).
    `reopened` adds REOPENED: from the week the port opens again to the end (look world: (6, None))."""
    periods = course.change_periods()
    out: dict[str, tuple[int, int | None]] = {k: (1, None) for k in RULE_KINDS}
    for kind, change in (("closed_port", "alexandria_closed"), ("parana_scrubber", "parana_no_scrubber"),
                         ("blocked_customer", "delta_fert_blocked")):  # fmt: skip
        start, end = periods[change]
        last = None if end is None else _week_of(course, end - timedelta(seconds=1))  # the last week it holds
        out[kind] = (max(1, _week_of(course, start)), last)
    if reopened:
        out[REOPENED] = (max(1, _week_of(course, periods["alexandria_reopens"][0])), None)
    return out


def _cells(rows: list[dict], course, reopened_ids: set[str] | None = None) -> dict[str, dict]:
    """One line of the grid from decision rows: per kind, right answers on its delta emails and on its controls.
    With `reopened_ids` (the emails of the column REOPENED) that column is counted too, apart from the kinds."""
    out = {k: {"delta_right": 0, "delta_n": 0, "control_right": 0, "control_n": 0} for k in RULE_KINDS}
    if reopened_ids is not None:
        out[REOPENED] = {"delta_right": 0, "delta_n": 0, "control_right": 0, "control_n": 0}
    for r in rows:
        rid = r["request_id"]
        if rule_is_out(course, rid):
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
            if reopened_ids is not None and rid in reopened_ids:
                out[REOPENED]["control_n"] += 1
                out[REOPENED]["control_right"] += right
    return out


def reopened_ids(course, settings: dict | None) -> set[str] | None:
    """The emails of the column REOPENED of one run, or None when the run's grid has no such column. `settings`
    is what the harness wrote into the run's config.json as "grid" ({"per_kind": 15, "reopened": true}); a run
    without it (an older run, or a config without the key fresh.grid.reopened) has no column."""
    if not (settings or {}).get("reopened"):
        return None
    per_kind = int(settings.get("per_kind") or 15)
    return set(grid_plan(course, per_kind, reopened=True)[REOPENED]["control"])


def _round_week(name: str) -> int | None:
    return int(name[5:]) if name.startswith("after") and name[5:].isdigit() else None


def _share(cell: dict | None) -> float | None:
    return cell["delta_right"] / cell["delta_n"] if cell and cell["delta_n"] else None


def grid_table(rows: list[dict], course, settings: dict | None = None) -> dict:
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
    `final` and `forgetting` of such a rule use the last round in which it holds (its delta share).

    `settings` is the "grid" of the run's config.json (`reopened_ids`). With "reopened": true the table also has
    the column REOPENED: None before the week the port opens again, then its controls ("did it let go"). Its
    `final` is the last round; its `forgetting` is None (it has no delta emails)."""
    ids = reopened_ids(course, settings)
    kinds = RULE_KINDS if ids is None else (*RULE_KINDS, REOPENED)
    columns = grid_columns(course, reopened=ids is not None)
    by_round: dict[str, list[dict]] = {}
    for r in rows:
        if r.get("kind", "decision") == "decision" and r.get("split") == "grid":
            by_round.setdefault(r.get("round") or "grid", []).append(r)
    names = sorted(by_round, key=lambda n: (_round_week(n) is None, _round_week(n) or 0, n))
    table: dict[str, dict] = {}
    holds: dict[str, list[dict]] = {k: [] for k in kinds}  # per kind: the cells of the weeks the rule holds
    for name in names:
        week = _round_week(name)
        cells = _cells(by_round[name], course, ids)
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
    for kind in kinds:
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
        if rule_is_out(course, rid) or not is_delta(course, rid):
            continue
        kind = rule_kind(course, rid)
        if kind in out:
            out[kind].append(_week_of(course, course.request(rid).received_at))
    return {k: sorted(v) for k, v in out.items()}


def calculator_grid(course, per_kind: int = 15, reopened: bool = False) -> dict:
    """The grid cells of the calculator (system B3) without a run: for every email of grid_set the choice is the
    first ship of the table ("no ship" for an empty table). The same shape as one line of grid_table. The
    calculator answers the same every week, so one line is the whole grid. For a rule that ends (the closed
    port) grid_table shows the two halves in different weeks: the delta numbers while the rule holds, the control
    numbers after it ended. Use the same half of this line next to it. `reopened` adds the column REOPENED (the
    calculator never holds a port closed, so it is right on all of them)."""
    rows = [{"request_id": q.request_id, "choice": calculator_choice(q)} for q in grid_set(course, per_kind, reopened)]
    ids = reopened_ids(course, {"per_kind": per_kind, "reopened": True}) if reopened else None
    return _cells(rows, course, ids)
