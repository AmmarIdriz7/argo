"""Error analysis of the stream misses (docs/writeup/INSTRUCTOR_CRITIQUE.md, item 4). No model; eval side only.

    PYTHONPATH=src .venv/bin/python scripts/error_analysis.py
    PYTHONPATH=src .venv/bin/python scripts/error_analysis.py --runs /path/to/run-a /path/to/run-b --out x.json --md x.md

Reads the night runs (read only, default /Users/ammaridriz/argo/runs/{v2-full,v4a-filter-full,b4-full}) and sorts
every stream miss (first choice != right answer) by the hidden rule that decided the right answer. One cause per
email, first match wins:

    closed_port       the right answer is "no ship" because a port on the voyage is closed (decline_reason)
    blocked_customer  the right answer is "no ship" because the customer is blocked (decline_reason)
    age_limit         the calculator's best ship is excluded by the customer's age limit (customer_max_age_15)
    ballast_habit     ... by the unwritten house habit: no ballast over 4,500 nm (house_max_ballast)
    maghreb_elbe      ... by a customer that refuses a named ship (customer_refuses_ship; Maghreb / Elbe Trader)
    parana_scrubber   ... by the silent Parana rule: no scrubber ships (customer_no_scrubber)
    ets               the EU carbon cost changes the winner (rules_applied has ets_changes_winner)
    new_ships         no rule changes the calculator's answer, and the right ship is a new (Lindqvist) ship
    pure_calculator   no rule changes the calculator's answer (the right answer is table line A)
    automatic         no ship can do the job; the harness answers "no ship" without asking (never a miss)

"Excluded" is the label's `hidden_exclusion` of the calculator's best ship (`naive_best`, which is table line A for
every stream email of Paul's world). For a "no ship" answer with decline_reason no_ship_allowed_by_customer_rules
the same exclusion of the calculator's ship decides. `deciding_changes` (argo.eval.metrics.decided_changes, from
rules_applied) is kept per miss as a cross-check.

Writes results/error_analysis.json and docs/writeup/sections/error_analysis.md (table and 3 worked examples).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from argo.eval import metrics  # noqa: E402
from argo.schemas import NO_SHIP  # noqa: E402

NIGHT = Path("/Users/ammaridriz/argo/runs")
DEFAULT_RUNS = {"V2": NIGHT / "v2-full", "V4a-filter": NIGHT / "v4a-filter-full", "B4": NIGHT / "b4-full"}
CAUSES = {
    "closed_port": ("Closed port (Alexandria)", "news item"),
    "blocked_customer": ("Blocked customer (Delta Fert)", "memo"),
    "age_limit": ("Customer age limit (15 years)", "handbook DOC-001"),
    "ballast_habit": ("Ballast habit (no ballast over 4,500 nm)", "no document; history operator notes only"),
    "maghreb_elbe": ("Customer refuses a named ship (Maghreb / Elbe Trader)", "no"),
    "parana_scrubber": ("Parana Grains: no scrubber ships", "no (silent)"),
    "ets": ("EU carbon cost changes the winner", "memo"),
    "new_ships": ("New ship is right, no rule involved", "fleet packet"),
    "pure_calculator": ("Pure calculator (line A is right)", "table"),
    "automatic": ("No ship can do it (answered automatically)", "table is empty"),
}
SHORT = {"closed_port": "closed port", "blocked_customer": "blocked customer", "age_limit": "age limit",
         "ballast_habit": "ballast habit", "maghreb_elbe": "named-ship refusal", "parana_scrubber": "Parana rule",
         "ets": "EU carbon cost", "new_ships": "new ship", "pure_calculator": "pure calculator",
         "automatic": "automatic"}  # fmt: skip
EXCLUSION_CAUSE = {"customer_max_age_15": "age_limit", "house_max_ballast": "ballast_habit",
                   "customer_refuses_ship": "maghreb_elbe", "customer_no_scrubber": "parana_scrubber"}  # fmt: skip


def new_ship_ids(course) -> set[str]:
    start = course.stream_start.strftime("%Y-%m-%dT%H:%M:%SZ")
    return {vid for vid, v in course.vessels.items() if v["owned_from"] >= start}


def cause(lab: dict, correct: str, new_ships: set[str]) -> str:
    """The one hidden rule that decided the right answer of one email (see the module docstring)."""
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


def action(choice: str, request) -> str:
    """What the system did, in words: took line A, said no ship, or took another row."""
    if choice == NO_SHIP:
        return "no ship"
    if request.table and choice == request.table[0].vessel_id:
        return "line A"
    return "another ship"


def filters_by_request(rows: list[dict]) -> dict[str, list[str]]:
    """Stream emails where a notebook filter fired (V3-/V4a-filter logs), filter names per request id."""
    out: dict[str, list[str]] = {}
    for r in rows:
        if r["kind"] == "notebook" and r["op"] == "add" and r["entry"].get("type") == "filter":
            out[r["entry"]["source"]] = sorted({f["filter"] for f in r["entry"].get("filters", [])})
    return out


def analyze(runs: dict[str, Path], course=None) -> dict:
    """Misses per cause for each run, plus every stream email's cause (so a class can be read as k of n)."""
    loaded = {name: metrics.read_run(d) for name, d in runs.items()}
    cfg0 = next(iter(loaded.values()))[0]
    course = metrics.course_for_run(cfg0, course)
    new_ships = new_ship_ids(course)
    stream_ids = sorted({r["request_id"] for _, rows in loaded.values() for r in metrics.decisions(rows, "stream")})
    key = metrics.answer_key(course, stream_ids)
    causes = {rid: cause(course._lab[course.hidden_id(rid)], key[rid].correct, new_ships) for rid in stream_ids}
    asked = {rid for rid in stream_ids if not course.request(rid).automatic}
    all_n = Counter(causes[r] for r in stream_ids)
    out: dict = {"n_stream": len(stream_ids), "n_asked": len(asked), "stream_by_cause": dict(all_n),
                 "closed_port_automatic": sum(causes[r] == "closed_port" and r not in asked for r in stream_ids),
                 "runs": {}}  # fmt: skip
    for name, (cfg, rows) in loaded.items():
        if cfg.get("data_version") != cfg0.get("data_version"):
            raise ValueError(f"{name}: other world ({cfg.get('data_version')} vs {cfg0.get('data_version')})")
        dec = metrics.decisions(rows, "stream")
        fired = filters_by_request(rows)
        misses = []
        for r in dec:
            rid, choice = r["request_id"], r["choice"]
            k = key[rid]
            if choice == k.correct:
                continue
            req = course.request(rid)
            chosen = k.ships.get(choice, {})
            misses.append({"request_id": rid, "week": r.get("week"), "cause": causes[rid], "choice": choice,
                           "correct": k.correct, "did": action(choice, req), "right_is": action(k.correct, req),
                           "choice_broke": chosen.get("excluded_by"), "deciding_changes": k.changes,
                           "filters_fired": fired.get(rid, [])})  # fmt: skip
        by = Counter(m["cause"] for m in misses)
        out["runs"][name] = {
            "run_dir": str(runs[name]), "system": cfg.get("system"), "git_commit": cfg.get("git_commit"),
            "n": len(dec), "right": len(dec) - len(misses), "misses": len(misses),
            "misses_by_cause": {c: by.get(c, 0) for c in [*CAUSES, "other"] if by.get(c, 0) or c in CAUSES},
            "did_by_cause": {c: dict(Counter(m["did"] for m in misses if m["cause"] == c)) for c in by},
            "miss_list": misses,
        }  # fmt: skip
    return out


# ---------------------------------------------------------------- the section text


def row_text(q) -> str:
    money = f"result USD {q.result_after_hire_usd:,.0f}" if q.result_after_hire_usd is not None else \
        f"break-even USD {q.break_even_usd_t:.2f}/t"  # fmt: skip
    return (f"{q.label}: {q.name}, built {q.build_year}, scrubber {'yes' if q.scrubber else 'no'}, "
            f"ballast {q.ballast_nm:,.0f} nm, {money}")  # fmt: skip


def ship_name(vid: str, request) -> str:
    if vid == NO_SHIP:
        return "no ship"
    for q in request.table:
        if q.vessel_id == vid:
            return f"{q.name} (line {q.label})"
    return vid


def pick_examples(result: dict) -> list[tuple[str, str]]:
    """Three worked examples: (request id, why chosen). Prefer (1) an age-limit miss of V2 that V4a-filter fixes,
    (2) a ballast-habit miss of all three, (3) a Parana miss of all three (else any miss of all three)."""
    miss = {name: {m["request_id"]: m for m in r["miss_list"]} for name, r in result["runs"].items()}
    names = list(miss)
    v2, filt = names[0], names[1] if len(names) > 1 else names[0]
    all3 = set.intersection(*(set(m) for m in miss.values()))
    out: list[tuple[str, str]] = []

    def first(ids, cause_name):
        return next((rid for rid in sorted(ids) if miss[v2][rid]["cause"] == cause_name
                     and rid not in [x for x, _ in out]), None)  # fmt: skip

    fixed = set(miss[v2]) - set(miss[filt])
    for ids, c, why in ((fixed, "age_limit", f"missed by {v2}, fixed by {filt}"),
                        (all3, "ballast_habit", "missed by all three systems"),
                        (all3, "parana_scrubber", "missed by all three systems"),
                        (all3, "maghreb_elbe", "missed by all three systems")):  # fmt: skip
        rid = first(ids, c)
        if rid and len(out) < 3:
            out.append((rid, why))
    return out


def example_md(course, result: dict, rid: str, why: str, i: int) -> str:
    req = course.request(rid)
    key = metrics.answer_key(course, [rid])[rid]
    c = cause(course._lab[course.hidden_id(rid)], key.correct, new_ship_ids(course))
    body = "\n".join("> " + line if line.strip() else ">" for line in req.email.body.strip().splitlines())
    rows = [q for q in req.table if q.label == "A" or q.vessel_id == key.correct]
    lines = [f"**Example {i}: {rid} ({req.received_at:%d %b %Y}, stream week {req.week}; {why}).** "
             f"Cause (eval side, hidden label): {CAUSES[c][0]}.", "",
             f"> Subject: {req.email.subject}", ">", body, "",
             f"Table ({len(req.table)} rows; the relevant ones):", ""]  # fmt: skip
    lines += [f"- {row_text(q)}" for q in rows]
    lines.append("")
    did = []
    for name, r in result["runs"].items():
        m = next((m for m in r["miss_list"] if m["request_id"] == rid), None)
        choice = m["choice"] if m else key.correct
        extra = f"; filters fired: {', '.join(m['filters_fired'])}" if m and m["filters_fired"] else ""
        did.append(f"{name}: {ship_name(choice, req)} ({'wrong' if m else 'right'}{extra})")
    lines.append("What the systems did: " + "; ".join(did) + ".")
    lines.append(f"What was right (eval side, hidden label): {ship_name(key.correct, req)}.")
    return "\n".join(lines)


def write_md(result: dict, course, path: Path) -> None:
    names = list(result["runs"])
    n_by = result["stream_by_cause"]
    head = "| Cause of the right answer | Written down? | Stream emails | " + " | ".join(
        f"{n} misses" for n in names) + " |"  # fmt: skip
    sep = "|---|---|---:|" + "---:|" * len(names)
    body = []
    for c, (label, written) in CAUSES.items():
        cells = [str(result["runs"][n]["misses_by_cause"].get(c, 0)) for n in names]
        body.append(f"| {label} | {written} | {n_by.get(c, 0)} | " + " | ".join(cells) + " |")
    if any(r["misses_by_cause"].get("other") for r in result["runs"].values()):
        body.append("| Other | | | " + " | ".join(str(result["runs"][n]["misses_by_cause"].get("other", 0))
                                                   for n in names) + " |")  # fmt: skip
    body.append("| **All** | | " + f"{result['n_stream']} | " + " | ".join(
        f"**{result['runs'][n]['misses']}**" for n in names) + " |")  # fmt: skip
    ex = [example_md(course, result, rid, why, i + 1) for i, (rid, why) in enumerate(pick_examples(result))]
    text = SECTION.format(table="\n".join([head, sep, *body]), examples="\n\n".join(ex), **section_numbers(result))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def section_numbers(result: dict) -> dict:
    r = result["runs"]
    get = lambda n, c: r[n]["misses_by_cause"].get(c, 0)  # noqa: E731
    hidden = ("ballast_habit", "maghreb_elbe", "parana_scrubber")
    written = ("closed_port", "blocked_customer", "age_limit", "ets")
    v2, f, b4 = (r.get(n) for n in ("V2", "V4a-filter", "B4"))
    out = {"n": result["n_stream"]}
    for tag, run in (("v2", v2), ("f", f), ("b4", b4)):
        name = {"v2": "V2", "f": "V4a-filter", "b4": "B4"}[tag]
        out[f"{tag}_miss"] = run["misses"] if run else 0
        out[f"{tag}_hidden"] = sum(get(name, c) for c in hidden) if run else 0
        out[f"{tag}_written"] = sum(get(name, c) for c in written) if run else 0
        out[f"{tag}_calc"] = (get(name, "pure_calculator") + get(name, "new_ships")) if run else 0
    by = result["stream_by_cause"]
    out["n_hidden"] = sum(by.get(c, 0) for c in hidden)
    big = max(hidden, key=lambda c: by.get(c, 0))
    out["hidden_big"], out["hidden_big_n"] = SHORT[big], by.get(big, 0)
    out["n_closed_auto"] = result.get("closed_port_automatic", 0)
    left = [m for m in (f or {}).get("miss_list", []) if m["cause"] in written]
    out["f_written_ids"] = ", ".join(f"{m['request_id']} ({SHORT[m['cause']]})" for m in left) or "none"
    if b4 and out["b4_written"] == 0 and out["b4_calc"] == 0:
        out["b4_reading"] = ("So in Paul's world the whole gap from B4 to 100% comes from the unwritten rules, as the "
                             "draft states.")  # fmt: skip
    else:
        out["b4_reading"] = "So the gap from B4 to 100% comes mostly, but not only, from the unwritten rules."
    return out


SECTION = """### Error analysis: what the remaining misses are made of

*Generated by `scripts/error_analysis.py` from the night runs (`/Users/ammaridriz/argo/runs/v2-full`,
`v4a-filter-full`, `b4-full`; Paul's world, stream, n = {n} each); numbers in `results/error_analysis.json`.
V4a-filter is the post-hoc extra (built after seeing the results, not tuned, one run).*

Each stream miss (first choice differs from the right answer) is assigned to the one hidden rule that decided the
right answer, read from the eval-side labels: the decline reason for "no ship" answers, otherwise the hidden
exclusion of the calculator's best ship (which is table line A for every stream email), then the EU carbon cost
(`rules_applied`), then whether the right ship is one of the new ships. One cause per email; the classes add up to
the misses of each system.

{table}

V2 misses {v2_miss} of {n} emails. {v2_written} of its misses are decided by a rule that is written down
somewhere in the public data (closure news, blocking memo, handbook age limit, carbon-cost memo), {v2_hidden} by a
rule that is not (ballast habit, named-ship refusal, Parana) and {v2_calc} by no rule at all. V2 always takes line A,
so it misses every email where any rule moves the answer away from line A, and none where no rule does.
V4a-filter removes almost all written-rule misses ({f_written} left) and keeps {f_hidden} hidden-rule misses, out of
{f_miss}. B4, which applies the written rules from the hidden truth, has {b4_miss} misses, of which {b4_hidden} are
hidden-rule misses and {b4_written} written-rule misses. {b4_reading} The written-rule misses V4a-filter keeps are
{f_written_ids}. Of the {n_hidden} stream emails decided by an unwritten rule, the largest group is the
{hidden_big} ({hidden_big_n} emails); this habit also appears in the history operator notes, so it was in principle
learnable from history, yet V2 learned none of it. Two notes on the counts: the closed-port row includes
{n_closed_auto} emails with no feasible ship at all (answered automatically, so never a miss), and these
per-cause counts are smaller than the `rules_applied` counts in `docs/STATUS.md` (section 4) for the ballast rule,
because `rules_applied` also lists rules that did not change the answer.

Worked examples (public email text, the relevant table rows as the system saw them, what each system answered, and
the cause and the right answer from the eval-side hidden label, marked "eval side"):

{examples}
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", nargs="+", default=None, help="run folders (default: the night V2, V4a-filter, B4)")
    ap.add_argument("--names", nargs="+", default=None, help="display names for --runs")
    ap.add_argument("--out", default=str(REPO / "results" / "error_analysis.json"))
    ap.add_argument("--md", default=str(REPO / "docs" / "writeup" / "sections" / "error_analysis.md"))
    a = ap.parse_args(argv)
    if a.runs:
        names = a.names or [Path(r).name for r in a.runs]
        runs = dict(zip(names, (Path(r) for r in a.runs), strict=True))
    else:
        runs = DEFAULT_RUNS
    result = analyze(runs)
    result = {"what": "stream misses by the hidden rule that decided the right answer", "script":
              "scripts/error_analysis.py", "causes": {c: {"label": lab, "written_down": w} for c, (lab, w) in
                                                      CAUSES.items()}, **result}  # fmt: skip
    course = metrics.course_for_run(metrics.read_run(next(iter(runs.values())))[0])
    result["examples"] = [{"request_id": rid, "why": why} for rid, why in pick_examples(result)]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(result, indent=1))
    write_md(result, course, Path(a.md))
    for name, r in result["runs"].items():
        print(name, r["misses"], {k: v for k, v in r["misses_by_cause"].items() if v})
    print(a.out, a.md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
