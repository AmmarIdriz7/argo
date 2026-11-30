"""The stream-watching test (docs/plans/stream-watch.md): the watching test of 28 Nov, moved into the 8 test weeks.

The idea (Ammar, 29 Nov): no notes and no rule sentence. Argo suggests a ship. The operator says "right", or names
the ship that should have been taken. Every week the model trains on these decisions. In the test weeks new rules
start (a port closes and reopens, a customer refuses scrubber ships, a customer is blocked). Does the model pick
them up from the decisions alone, how many cases does it need, and what does it forget, with and without replay?

Eval side, like argo.eval.watch: this file joins the public emails (the calculator's table, the operator's final
choice) with the answer key. The answer key gives only the reason word, as a training target and for scoring.
No prompt text contains a field of the answer key (the prompt is argo.eval.watch.render, unchanged).

What is new here, next to argo.eval.watch:
  * the cases of the test weeks for every rule, also "the customer is blocked" (reason word "blocked");
  * the week of a case, and a group for scoring (which rule a case tests);
  * how one week's training cases are picked (`weekly_new`), and the replay cases (`replay_sample`);
  * whole emails for the email-level test: every ship of the table in the calculator's order (`mails_of`), and how
    an answer is made from the yes/no answers (`decide`): the first ship with a yes wins, else "no ship".
"""

from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from datetime import date
from pathlib import Path

from argo.eval import watch as W
from argo.fresh.questions import NO, YES  # the words read after "Answer:"; no model is loaded there
from argo.schemas import NO_SHIP

BLOCKED = "blocked"  # the customer is blocked: no ship of the table is allowed (Delta Fert from 22 Oct)
REASONS = ("distance", "age", "closed", "scrubber", BLOCKED)
# The reason is read as the next token after "Answer: no,". " scrubber" is two tokens in Qwen's vocabulary
# (" scrub" + "ber"), so its first token stands for it. The other words are one token each.
REASON_TOKENS = {"distance": " distance", "age": " age", "closed": " closed", "scrubber": " scrub", BLOCKED: " blocked"}

STREAM_START = date(2026, 10, 1)
WEEKS = 8
ALEXANDRIA = "EGALY"
DELTA_FERT = "Delta Fert"
# The dates of the test weeks, the same in every world (world/events.json; scripts/sw_build.py checks each world).
EVENTS = {
    "closure": ("2026-10-02T00:00:00Z", ALEXANDRIA),
    "no_scrubber_rule": "2026-10-08T00:00:00Z",
    "blacklist": ("2026-10-22T00:00:00Z", DELTA_FERT),
    "reopen": ("2026-11-05T00:00:00Z", ALEXANDRIA),
}
ALEX_CLOSED_FROM, ALEX_OPEN_FROM = date(2026, 10, 2), date(2026, 11, 5)
PARANA_FROM = W.PARANA_RULE_FROM  # 8 Oct
BLOCKED_FROM = date(2026, 10, 22)

NO_GROUPS = REASONS
NEW_YES_GROUPS = ("parana_ok", "scrubber_other", "alex_reopened", "deltafert_before")
OLD_YES_GROUPS = ("anatolia_young", "iskenderun_open", "old_other", "near_distance", "plain")
YES_GROUPS = (*NEW_YES_GROUPS, *OLD_YES_GROUPS)


def week_of(received: str) -> int:
    """The test week of a date: 1 for 1 to 7 Oct, ... 8 for 19 to 25 Nov. 0 or less before the test weeks."""
    return (date.fromisoformat(received[:10]) - STREAM_START).days // 7 + 1


# ---------------------------------------------------------------------------- cases of the test weeks


def record_cases(world: str, req, chosen: str, label: dict) -> tuple[list[W.Case], Counter]:
    """The yes/no cases of one test-week email (argo.eval.watch.cases_of_record), plus the blocked customer:
    when the operator declined because the customer is blocked, no ship of the table was allowed."""
    if chosen == NO_SHIP and label.get("decline_reason") == "charterer_blacklisted" and req.table:
        return [W.make_case(world, req, q, BLOCKED, "stream") for q in req.table], Counter()
    return W.cases_of_record(world, req, chosen, label, period="stream")


def correct_of(label: dict) -> str:
    return label["correct_ship"] if label["correct_action"] == "offer" else NO_SHIP


def stream_cases(course, labels: dict[str, dict], world: str) -> tuple[list[W.Case], Counter]:
    """Every case of one world's test weeks, with the operator's final choice, and what was left out and why."""
    out: list[W.Case] = []
    skipped: Counter = Counter()
    for req in course.requests("stream"):
        lab = labels[course.hidden_id(req.request_id)]
        cases, why = record_cases(world, req, correct_of(lab), lab)
        out += cases
        skipped += why
    return out, skipped


def group_of(c: W.Case) -> str:
    """Which rule a case tests. A "no" case: its reason word. A "yes" case: the lazy rule that would refuse it,
    the new rules first (first match wins), else "plain"."""
    if c.target != "yes":
        return c.target
    day = date.fromisoformat(c.received)
    if c.customer == W.PARANA and day >= PARANA_FROM:
        return "parana_ok"  # an allowed ship for Parana after the rule started ("Parana means no" would refuse it)
    if c.scrubber and c.customer != W.PARANA:
        return "scrubber_other"  # a scrubber ship for another customer ("scrubber means no" would refuse it)
    if ALEXANDRIA in c.ports and day >= ALEX_OPEN_FROM:
        return "alex_reopened"  # Alexandria after it opened again ("Alexandria means no" would refuse it)
    if c.customer == DELTA_FERT and day < BLOCKED_FROM:
        return "deltafert_before"  # Delta Fert before it was blocked
    return W.hard_tag(c.customer, c.age, c.ballast_nm, c.ports, day) or "plain"


# ---------------------------------------------------------------------------- one week's training cases


def weekly_new(cases: Sequence[W.Case], cap: int, seed: int) -> list[W.Case]:
    """The new training cases of one week, from all decisions of that week.

    Every refused ship of the week, but at most `cap` per reason word (a random draw). Then as many allowed ships:
    for each refused ship one allowed ship of the same customer when the week has one left, else any allowed ship.
    So the week is half yes and half no, and a customer's name alone does not give the answer where the week
    allows it. Shuffled. Seeded: the same cases, cap and seed give the same list."""
    rng = random.Random(seed)
    no: list[W.Case] = []
    for reason in REASONS:
        pool = sorted((c for c in cases if c.target == reason), key=lambda c: c.case_id)
        no += rng.sample(pool, min(cap, len(pool)))
    by_customer: dict[str, list[W.Case]] = defaultdict(list)
    for c in sorted((c for c in cases if c.target == "yes"), key=lambda c: c.case_id):
        by_customer[c.customer].append(c)
    for pool in by_customer.values():
        rng.shuffle(pool)
    yes: list[W.Case] = []
    unmatched = 0
    for c in no:
        pool = by_customer.get(c.customer)
        if pool:
            yes.append(pool.pop())
        else:
            unmatched += 1
    rest = [c for pool in by_customer.values() for c in pool]
    rest.sort(key=lambda c: c.case_id)
    yes += rng.sample(rest, min(unmatched, len(rest)))
    out = no + yes
    rng.shuffle(out)
    return out


def matched(anchors: Sequence[W.Case], pool: Sequence[W.Case], n: int, rng: random.Random) -> list[W.Case]:
    """n cases of `pool`: for each anchor one case of the same customer while the pool has one, then any case."""
    by_customer: dict[str, list[W.Case]] = defaultdict(list)
    for c in sorted(pool, key=lambda c: c.case_id):
        by_customer[c.customer].append(c)
    for mine in by_customer.values():
        rng.shuffle(mine)
    out: list[W.Case] = []
    for a in anchors:
        if len(out) >= n:
            break
        mine = by_customer.get(a.customer)
        if mine:
            out.append(mine.pop())
    rest = sorted((c for mine in by_customer.values() for c in mine), key=lambda c: c.case_id)
    return out + rng.sample(rest, min(n - len(out), len(rest)))


def corrections_new(corrected: Sequence[W.Case], confirmed: Sequence[W.Case], cap: int, seed: int) -> list[W.Case]:
    """The new training cases of one week when the corrections come first ("whenever Argo was wrong").

    `corrected`: the cases of the emails Argo answered wrong (the operator named another ship, or said "no ship").
    `confirmed`: the cases of the emails Argo answered right. Every allowed ship of the corrected emails is taken,
    and every refused ship, at most `cap` per reason word. Then the smaller side is filled from the confirmed
    emails until yes and no are equal (same customer first), as far as the week allows. A week without a
    correction trains nothing."""
    rng = random.Random(seed)
    no: list[W.Case] = []
    for reason in REASONS:
        pool = sorted((c for c in corrected if c.target == reason), key=lambda c: c.case_id)
        no += rng.sample(pool, min(cap, len(pool)))
    yes = sorted((c for c in corrected if c.target == "yes"), key=lambda c: c.case_id)
    if not no and not yes:
        return []
    if len(no) > len(yes):
        yes += matched(no, [c for c in confirmed if c.target == "yes"], len(no) - len(yes), rng)
    elif len(yes) > len(no):
        no += matched(yes, [c for c in confirmed if c.target != "yes"], len(yes) - len(no), rng)
    out = no + yes
    rng.shuffle(out)
    return out


def miss_kind(mail: dict, choice: str) -> str:
    """Why an answer was wrong, from the email's own cases: "took a refused ship: <reason>" when Argo's ship was
    one the operator refused, else "refused an allowed ship" (Argo passed the right ship and took a later one or
    none). "right" when the answer was right."""
    if choice == mail["correct"]:
        return "right"
    target = {c["vessel_id"]: c["target"] for c in mail.get("cases", [])}
    if choice != NO_SHIP and target.get(choice, "yes") != "yes":
        return f"took a refused ship: {target[choice]}"
    if choice != NO_SHIP and mail["correct"] == NO_SHIP:
        return "took a refused ship: other"
    order = [s["vessel_id"] for s in mail["ships"]]
    if choice != NO_SHIP and mail["correct"] in order and order.index(choice) < order.index(mail["correct"]):
        return "took a refused ship: other"  # a ship above the right one whose reason is not kept (a rule that is out)
    return "refused an allowed ship"


def replay_sample(old: Sequence[W.Case], n: int, seed: int) -> list[W.Case]:
    """n random old cases (the old emails' training cases and the new cases of earlier weeks), without repeats."""
    rng = random.Random(seed)
    return rng.sample(list(old), min(n, len(old)))


def mix_counts(cases: Iterable[W.Case]) -> dict:
    cases = list(cases)
    return {"n": len(cases), "by_target": dict(sorted(Counter(c.target for c in cases).items())),
            "by_group": dict(sorted(Counter(group_of(c) for c in cases).items()))}  # fmt: skip


# ---------------------------------------------------------------------------- the fixed test of the test weeks


def spread(cases: Sequence[W.Case], n: int, rng: random.Random) -> list[W.Case]:
    """n cases spread over the weeks: one week after the other in turn, so every week keeps its share."""
    by_week: dict[int, list[W.Case]] = defaultdict(list)
    for c in sorted(cases, key=lambda c: c.case_id):
        by_week[week_of(c.received)].append(c)
    for pool in by_week.values():
        rng.shuffle(pool)
    out: list[W.Case] = []
    while len(out) < n and any(by_week.values()):
        for wk in sorted(by_week):
            if by_week[wk] and len(out) < n:
                out.append(by_week[wk].pop())
    return out


def stream_test(cases: Sequence[W.Case], quota: dict[str, int], seed: int) -> list[W.Case]:
    """The fixed test of the test weeks: for each group at most quota[group] cases, spread over the weeks."""
    rng = random.Random(seed)
    out: list[W.Case] = []
    for group, n in quota.items():
        out += spread([c for c in cases if group_of(c) == group], n, rng)
    return out


# ---------------------------------------------------------------------------- whole emails


def mail_row(world: str, req, label: dict, **meta) -> dict:
    """One test-week email for the email-level test: every ship of the table in the calculator's order, as cases
    without an answer (target "?"), and the right answer for scoring. "cases" are the email's training cases
    (`record_cases`): what the operator's final choice says about its ships."""
    ships = [W.make_case(world, req, q, "?", "stream").to_dict() for q in req.table]
    cases = [c.to_dict() for c in record_cases(world, req, correct_of(label), label)[0]]
    return {"world": world, "request_id": req.request_id, "week": week_of(req.received_at.date().isoformat()),
            "received": req.received_at.date().isoformat(), "customer": req.customer, "automatic": req.automatic,
            "correct": correct_of(label), "calculator": req.table[0].vessel_id if req.table else NO_SHIP,
            "ships": ships, "cases": cases, **meta}  # fmt: skip


def decide(p_yes: Sequence[float], vessel_ids: Sequence[str]) -> str:
    """Argo's answer for one email: the first ship of the table with a yes (P(yes) at least 0.5), else no ship."""
    for p, vid in zip(p_yes, vessel_ids, strict=True):
        if p >= 0.5:
            return vid
    return NO_SHIP


def answer_mail(model, mail: dict, variant: str = "W") -> dict:
    """Argo's answer for one email. `model` is a score model (argo.fresh.questions.ScoreModel). The ships are asked
    in the calculator's order until the first "yes"; an email without a possible ship is not asked at all."""
    p: list[float] = []
    if not mail["automatic"]:
        for ship in mail["ships"]:
            p.append(round(model.p_first(W.render(W.Case.from_dict(ship), variant), "", YES, NO), 5))
            if p[-1] >= 0.5:
                break
    choice = decide(p, [s["vessel_id"] for s in mail["ships"]][: len(p)]) if p else NO_SHIP
    keep = ("request_id", "week", "received", "customer", "automatic", "correct", "calculator", "counted", "delta",
            "kind", "reopened")  # fmt: skip
    return {k: mail[k] for k in keep if k in mail} | {"choice": choice, "p_yes": p}


def answer_case(model, case: W.Case, variant: str = "W") -> dict:
    """One case: P(yes), and for a "no" the reason word (the most likely of REASON_TOKENS after "Answer: no,")."""
    prompt = W.render(case, variant)
    p_yes = model.p_first(prompt, "", YES, NO)
    with_reason = variant != "yesno"  # the yes/no variant trains no reason word, so none is read
    probs = model.p_words(prompt, NO + ",", tuple(REASON_TOKENS[r] for r in REASONS)) if with_reason and p_yes < 0.5 else None
    reason = REASONS[max(range(len(probs)), key=probs.__getitem__)] if probs else None
    return {"case_id": case.case_id, "target": case.target, "group": group_of(case), "hard": case.hard,
            "week": week_of(case.received) if case.period == "stream" else 0, "customer": case.customer,
            "p_yes": round(p_yes, 5), "reason": reason}  # fmt: skip


def mail_scores(rows: Sequence[dict]) -> dict:
    """rows: one per email, {"choice", "correct", "calculator", "counted", "kind", "week", "automatic", "reopened"}.
    Delta emails: the calculator is wrong. Safe emails: the calculator is right. Only counted emails."""
    rows = [r for r in rows if r.get("counted", True)]
    delta = [r for r in rows if r["calculator"] != r["correct"]]
    safe = [r for r in rows if r["calculator"] == r["correct"]]
    asked = [r for r in rows if not r["automatic"]]
    out = {
        "n": len(rows), "delta_n": len(delta), "delta_right": sum(r["choice"] == r["correct"] for r in delta),
        "safe_n": len(safe), "safe_broken": sum(r["choice"] != r["correct"] for r in safe),
        "asked": len(asked), "corrections": sum(r["choice"] != r["correct"] for r in asked),
        "by_kind": {}, "reopened": None,
    }  # fmt: skip
    for kind in sorted({r["kind"] for r in delta}):
        mine = [r for r in delta if r["kind"] == kind]
        out["by_kind"][kind] = {"n": len(mine), "right": sum(r["choice"] == r["correct"] for r in mine)}
    again = [r for r in rows if r.get("reopened")]
    if again:
        out["reopened"] = {"n": len(again), "right": sum(r["choice"] == r["correct"] for r in again)}
    return out


# ---------------------------------------------------------------------------- scores of a case set


def group_scores(rows: Sequence[dict]) -> dict:
    """rows: {"group", "target", "p_yes", "reason"}. Per group: how many cases, how many got a "no". For a "no"
    group that is "caught" (right); for a "yes" group it is "refused" (wrong). Also the reason word among the
    caught "no" cases."""
    out: dict[str, dict] = {}
    for group in sorted({r["group"] for r in rows}):
        mine = [r for r in rows if r["group"] == group]
        said_no = [r for r in mine if r["p_yes"] < 0.5]
        cell = {"n": len(mine), "no": len(said_no), "is_no_group": group in NO_GROUPS, "trust": len(mine) >= 20}
        if group in NO_GROUPS:
            named = [r for r in said_no if r.get("reason")]
            cell["reason_right"] = sum(r["reason"] == r["target"] for r in named)
            cell["reason_n"] = len(named)
        out[group] = cell
    return out


def write_rows(path: Path, rows: Iterable[dict]) -> int:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(r) for r in rows]
    path.write_text("\n".join(lines) + ("\n" if lines else ""))
    return len(lines)


def read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
