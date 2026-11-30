"""Stream-watch: the counts behind the numbers marked *(computed)* in results/stream-watch/ANALYSIS.md. No model.

    .venv/bin/python scripts/sw_counts.py

Reads the answer files that the runs left in runs/stream-watch/ and writes results/stream-watch/COUNTS.md. A run
that is not there is left out. Every part names the section of ANALYSIS.md that uses it. The scores themselves
(delta right, safe broken, corrections, the cases per rule) are in REPORT.md, made by scripts/sw_report.py.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from collections.abc import Iterable, Sequence
from datetime import date
from pathlib import Path

from argo.config import REPO
from argo.eval import streamwatch as S
from argo.eval import watch as W

D = REPO / "runs" / "stream-watch"
OUT = REPO / "results" / "stream-watch"
RUNS = ("frozen", "D1-replay", "D1-norep", "D1-replay-bc", "D1-norep-bc", "A10-replay", "A-replay", "A-replay-s1",
        "A-norep", "A-norep-s1", "C-replay", "C-norep", "frozen-yesno", "A-norep-yesno", "A-replay-yesno")  # fmt: skip
PAIRS = (("A-norep", "A-norep-s1"), ("A-replay", "A-replay-s1"), ("A-replay", "A10-replay"), ("A-norep", "A-replay"),
         ("A-norep-yesno", "A-replay-yesno"), ("A-norep", "A-norep-yesno"))  # fmt: skip
FIRST_WEEK = {"closed_port": 1, "parana_scrubber": 2, "blocked_customer": 4}  # the week in which a change starts
REOPEN_WEEK = 6  # Alexandria opens again on 5 Nov
NOVEMBER_WEEK = 5  # 29 Oct to 4 Nov: the first week with November dates
CHANGE = {"closed_port": "the closed port", "parana_scrubber": "Parana's rule", "blocked_customer": "the blocked customer"}
REOPENED = "Alexandria open again"
HELD_OUT = "Wilhelmsburg"  # 18 years old and in no training (one of argo.eval.watch.HELD_OUT_SHIPS)
# the groups of the cases per rule whose answer hangs on the date, and the first week with training cases
DATED = {"scrubber": 2, "closed": 1, "blocked": 4, "deltafert_before": 4, "alex_reopened": 6}
MONTH = {"2026-10": "October", "2026-11": "November"}
SORTS = ("first week", "later", "took Wilhelmsburg", "the base has it wrong too", "other")


# ---------------------------------------------------------------------------- the counting (no files)


def wrong(mails: Iterable[dict]) -> list[dict]:
    """The corrections: counted, asked emails whose answer is not the right one (as in streamwatch.mail_scores)."""
    return [m for m in mails if m.get("counted", True) and not m["automatic"] and m["choice"] != m["correct"]]


def why(mail: dict, ship_name: dict[str, str], base_wrong: set[str]) -> str:
    """Sorts one wrong email. The first line that fits wins:

    1. "first week: <change>": the first week of a change (the closed port in week 1, Parana's rule in week 2,
       the blocked customer in week 4, Alexandria open again in week 6). A weekly training cannot know it yet;
    2. "later: week N, <change>": an email of a new rule after that rule's first week;
    3. "took Wilhelmsburg": an age email where Argo took the 18-year-old ship that is in no training;
    4. "the base has it wrong too": the base adapter, with no training in the 8 weeks, also gets it wrong;
    5. "other: week N, <kind>": anything else ("safe email" when the calculator was right)."""
    change, first = CHANGE.get(mail["kind"]), FIRST_WEEK.get(mail["kind"])
    if change is None and mail.get("reopened"):
        change, first = REOPENED, REOPEN_WEEK
    if change:
        return f"first week: {change}" if mail["week"] == first else f"later: week {mail['week']}, {change}"
    if mail["kind"] == "age_limit" and ship_name.get(mail["choice"]) == HELD_OUT:
        return "took Wilhelmsburg"
    if mail["request_id"] in base_wrong:
        return "the base has it wrong too"
    return f"other: week {mail['week']}, {mail['kind'] if mail.get('delta') else 'safe email'}"


def compare(a: Sequence[dict], b: Sequence[dict]) -> dict:
    """Two runs on the same emails: how many emails got the same answer, and how the corrections overlap."""
    ra, rb = {m["request_id"]: m for m in a}, {m["request_id"]: m for m in b}
    both = sorted(set(ra) & set(rb))
    wa, wb = {m["request_id"] for m in wrong(a)}, {m["request_id"] for m in wrong(b)}
    return {"n": len(both), "same_choice": sum(ra[i]["choice"] == rb[i]["choice"] for i in both),
            "wrong_both": len(wa & wb), "only_first": len(wa - wb), "only_second": len(wb - wa)}  # fmt: skip


def p_gap(a: Sequence[dict], b: Sequence[dict], limit: float = 0.1) -> dict:
    """P(yes) of two runs, over the ship questions that both runs asked (an email is asked ship by ship until
    the first yes, so two runs can stop at different ships)."""
    rb = {m["request_id"]: m for m in b}
    gaps = [abs(x - y) for m in a if m["request_id"] in rb
            for x, y in zip(m["p_yes"], rb[m["request_id"]]["p_yes"], strict=False)]  # fmt: skip
    return {"n": len(gaps), "mean": sum(gaps) / len(gaps) if gaps else 0.0, "over": sum(g > limit for g in gaps)}


def by_month(rows: Iterable[dict], group: str, received: dict[str, str]) -> dict[str, tuple[int, int]]:
    """The cases of one group, by the month of the case's date ("2026-10"): (refused, all)."""
    out: dict[str, list[int]] = {}
    for r in rows:
        if r["group"] == group:
            cell = out.setdefault(received[r["case_id"]][:7], [0, 0])
            cell[0] += r["p_yes"] < 0.5
            cell[1] += 1
    return {month: (no, n) for month, (no, n) in sorted(out.items())}


def named(rows: Iterable[dict], group: str) -> tuple[int, int, int]:
    """A "no" group: (how many cases, how many refused, how many of those with the right reason word)."""
    mine = [r for r in rows if r["group"] == group]
    caught = [r for r in mine if r["p_yes"] < 0.5]
    return len(mine), len(caught), sum(r.get("reason") == r["target"] for r in caught)


def lost(rows: Iterable[dict], target: str) -> set[str]:
    """The refused cases of one reason that got a yes."""
    return {r["case_id"] for r in rows if r["target"] == target and r["p_yes"] >= 0.5}


def adam_factor(step: int, b1: float = 0.9, b2: float = 0.999) -> float:
    """How many times the learning rate Adam's step is at step `step`, for a steady gradient and with no bias
    correction: m = g (1 - b1^t), v = g^2 (1 - b2^t), step = lr m / sqrt(v)."""
    return (1 - b1**step) / math.sqrt(1 - b2**step)


def by_first_digit(per_age: dict[str, int]) -> dict[str, int]:
    """Counts per age, summed by how the age is written: "3" (the age 3 alone), "2x" (20 to 29), ..."""
    out: Counter = Counter()
    for age, n in per_age.items():
        out[age if len(age) == 1 else age[0] + "x"] += n
    return dict(sorted(out.items()))


def day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%b}"


# ---------------------------------------------------------------------------- the files


def mails_of(run: str) -> list[dict] | None:
    """The look world's emails as this run answered them (each week by last week's adapter; a frozen run: every
    week by the base adapter). The same files as scripts/sw_report.py reads."""
    ev = D / run / "eval"
    if run.startswith("frozen"):
        f = ev / "all_mails" / "week00.answers.jsonl"
        return S.read_rows(f) if f.exists() else None
    files = sorted((ev / "prequential").glob("week*.answers.jsonl")) if (ev / "prequential").exists() else []
    return [r for f in files for r in S.read_rows(f)] if len(files) == S.WEEKS else None


def rows_of(run: str, week: int, test: str) -> list[dict] | None:
    f = D / run / "eval" / f"week{week:02d}" / f"{test}.answers.jsonl"
    return S.read_rows(f) if f.exists() else None


def base_of(run: str) -> str:
    return "frozen-yesno" if run.endswith("yesno") else "frozen"


# ---------------------------------------------------------------------------- the parts of COUNTS.md


def corrections_part(mails: dict[str, list[dict]], ship_name: dict[str, str]) -> list[str]:
    lines = ["## 1. The corrections of each run, sorted (ANALYSIS 2a, 2i, 2j, 2k, 2m)", "",
             "A correction is a counted, asked email that Argo answered wrong. Each one is sorted by the first "
             "line that fits: (1) the first week of a change (the closed port in week 1, Parana's rule in week 2, "
             "the blocked customer in week 4, Alexandria open again in week 6); (2) an email of a new rule after "
             "its first week; (3) an age email where Argo took Wilhelmsburg, the 18-year-old ship that is in no "
             "training; (4) an email the base adapter also gets wrong with no training in the 8 weeks (the yes/no "
             "base for the yes/no runs); (5) other.", "",
             "| Run | Corrections | First week of a change | A new rule, later | Took Wilhelmsburg | The base has it wrong too | Other |",
             "|---|---|---|---|---|---|---|"]  # fmt: skip
    detail = []
    for run, ms in mails.items():
        if run.startswith("frozen"):
            continue
        base_wrong = {m["request_id"] for m in wrong(mails.get(base_of(run), []))}
        sorted_mails = [(why(m, ship_name, base_wrong), m) for m in wrong(ms)]
        kinds = Counter(k for k, _ in sorted_mails)
        total = {s: sum(v for k, v in kinds.items() if k.startswith(s)) for s in SORTS}
        lines.append(f"| {run} | {sum(kinds.values())} | " + " | ".join(str(total[s]) for s in SORTS) + " |")
        first = ", ".join(f"{k.removeprefix('first week: ')} {v}" for k, v in sorted(kinds.items()) if k.startswith("first week"))
        later = "; ".join(f"{k.removeprefix('later: ')} {v} ({', '.join(day(m['received']) for kk, m in sorted_mails if kk == k)})"
                          for k, v in sorted(kinds.items()) if k.startswith("later"))  # fmt: skip
        other = "; ".join(f"{k.removeprefix('other: ')} {v}" for k, v in sorted(kinds.items()) if k.startswith("other"))
        detail.append(f"- **{run}.** First week: {first or 'none'}. Later: {later or 'none'}. Other: {other or 'none'}.")
    lines += ["", *detail, "", "**Wrong age emails, and in how many of them Argo took Wilhelmsburg**", ""]
    for run, ms in mails.items():
        base_wrong = set() if run.startswith("frozen") else {m["request_id"] for m in wrong(mails.get(base_of(run), []))}
        age = [m for m in wrong(ms) if m["kind"] == "age_limit"]
        took = [m for m in age if ship_name.get(m["choice"]) == HELD_OUT]
        line = (f"- {run}: {len(age)} wrong age emails. Argo took Wilhelmsburg in {len(took)}. Wilhelmsburg is the "
                f"calculator's first ship in {sum(ship_name.get(m['calculator']) == HELD_OUT for m in age)}.")  # fmt: skip
        if not run.startswith("frozen"):
            line += f" The base has {sum(m['request_id'] in base_wrong for m in took)} of the {len(took)} wrong too."
        lines.append(line)
    lines += ["", f"**Week {NOVEMBER_WEEK}, the first week with November dates: its emails of a new rule, by the month "
              "of their date** (wrong, of all asked emails of the closed port, Parana's rule and the blocked customer)", ""]  # fmt: skip
    for run, ms in mails.items():
        mine = [m for m in ms if m.get("counted", True) and not m["automatic"] and m["week"] == NOVEMBER_WEEK and m["kind"] in CHANGE]
        cells = []
        for month in sorted({m["received"][:7] for m in mine}):
            of = [m for m in mine if m["received"][:7] == month]
            cells.append(f"{MONTH.get(month, month)} {sum(m['choice'] != m['correct'] for m in of)} of {len(of)}")
        lines.append(f"- {run}: {', '.join(cells)}.")
    lines.append("")
    return lines


def pairs_part(mails: dict[str, list[dict]]) -> list[str]:
    lines = ["## 2. Two runs side by side (ANALYSIS 2k, 2m)", "",
             "| First run | Second run | Same answer (of the emails) | Wrong in both | Wrong only in the first | Wrong only in the second | Ship questions both asked | Mean gap in P(yes) | Gap over 0.1 |",
             "|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for a, b in PAIRS:
        if a not in mails or b not in mails:
            continue
        c, g = compare(mails[a], mails[b]), p_gap(mails[a], mails[b])
        lines.append(f"| {a} | {b} | {c['same_choice']} of {c['n']} | {c['wrong_both']} | {c['only_first']} | "
                     f"{c['only_second']} | {g['n']} | {g['mean']:.3f} | {g['over']} |")  # fmt: skip
    lines += ["", "**The same training cases in two seeds** (the new cases of a week, by their id)", ""]
    for a, b in (("A-norep", "A-norep-s1"), ("A-replay", "A-replay-s1")):
        cells = []
        for wk in range(1, S.WEEKS + 1):
            fa, fb = (D / r / f"week{wk:02d}" / "new_cases.jsonl" for r in (a, b))
            if fa.exists() and fb.exists():
                ia, ib = ({r["case_id"] for r in S.read_rows(f)} for f in (fa, fb))
                cells.append(f"W{wk} {len(ia & ib)} of {len(ia)}")
        if cells:
            lines.append(f"- {a} and {b}: {', '.join(cells)}.")
    lines.append("")
    return lines


def month_part() -> list[str]:
    lines = ["## 3. The cases per rule, by the month of the case's date (ANALYSIS 2d, 2m)", "",
             "The test on the cases per rule again (825 cases from the 10 test worlds), for the groups whose answer "
             "hangs on the date. A prompt shows the date as \"Received 2 November 2026\". Each cell: how many cases "
             "with a date in that month the adapter refused. For scrubber, closed and blocked a refusal is right. "
             "For deltafert_before and alex_reopened it is wrong.", ""]  # fmt: skip
    test = D / "cases" / "stream_test.jsonl"
    if not test.exists():
        return [*lines, f"`{test.relative_to(REPO)}` is not here, so this part is left out.", ""]
    received = {c["case_id"]: c["received"] for c in S.read_rows(test)}
    for group, start in DATED.items():
        weeks = list(range(start, S.WEEKS + 1))
        lines += [f"**{group}** (adapters from week {start} on, the first week with training cases)", "",
                  "| Run | Dates | " + " | ".join(f"after W{w}" for w in weeks) + " |", "|---|---|" + "---|" * len(weeks)]  # fmt: skip
        for run in RUNS:
            cells = {wk: by_month(rows, group, received) for wk in weeks if (rows := rows_of(run, wk, "stream_test")) is not None}
            for month in sorted({m for c in cells.values() for m in c}):
                n = next(c[month][1] for c in cells.values() if month in c)
                lines.append(f"| {run} | {MONTH.get(month, month)} ({n}) | "
                             + " | ".join(str(cells[wk][month][0]) if wk in cells else "–" for wk in weeks) + " |")  # fmt: skip
        lines.append("")
    lines += ["**The reason word at the last adapter** (after week 8; the yes/no runs train no reason word)", "",
              "| Run | closed: refused, and named \"closed\" | scrubber: refused, and named \"scrubber\" | blocked: refused, and named \"blocked\" |",
              "|---|---|---|---|"]  # fmt: skip
    for run in RUNS:
        rows = rows_of(run, S.WEEKS, "stream_test")
        if rows is None or run.endswith("yesno"):
            continue
        cells = []
        for group in ("closed", "scrubber", "blocked"):
            n, caught, right = named(rows, group)
            cells.append(f"{caught} of {n}, {right} named")
        lines.append(f"| {run} | " + " | ".join(cells) + " |")
    lines.append("")
    return lines


def history_part() -> list[str]:
    lines = ["## 4. The June closure in the old emails' test (ANALYSIS 2d, 2k, 2m)", "",
             "The old emails' test has 100 refused cases of the June closure of Iskenderun. \"Lost\" is a case that "
             "got a yes from the adapter after week 8.", ""]  # fmt: skip
    groups: dict[frozenset, list[str]] = {}
    for run in RUNS:
        rows = rows_of(run, S.WEEKS, "history_test")
        if rows is not None:
            groups.setdefault(frozenset(lost(rows, "closed")), []).append(run)
    for ids, runs in sorted(groups.items(), key=lambda kv: (-len(kv[0]), kv[1])):
        same = " (the same cases in each of these runs)" if len(runs) > 1 and ids else ""
        lines.append(f"- {len(ids)} lost: {', '.join(runs)}{same}.")
    cases = REPO / "runs" / "watch-night" / "cases" / "test.jsonl"
    shared = [ids for ids, runs in groups.items() if ids and len(runs) > 1]
    if cases.exists() and shared:
        big = max(shared, key=lambda ids: len(groups[ids]))
        closed = [c for c in W.read_cases(cases) if c.target == "closed"]
        gone = [c for c in closed if c.case_id in big]
        lines += ["", f"The {len(gone)} cases that are lost in {', '.join(groups[big])}, of all {len(closed)} (lost of all):", ""]
        for name, key in (("ship", lambda c: c.ship), ("scrubber", lambda c: "scrubber" if c.scrubber else "no scrubber"),
                          ("age", lambda c: "11 years or younger" if c.age <= 11 else "13 years or older"),
                          ("customer", lambda c: c.customer), ("month", lambda c: c.received[:7])):  # fmt: skip
            a, b = Counter(key(c) for c in gone), Counter(key(c) for c in closed)
            lines.append(f"- by {name}: " + ", ".join(f"{k} {a[k]} of {b[k]}" for k in sorted(b)) + ".")
    lines.append("")
    return lines


def f_part() -> list[str]:
    cases = REPO / "runs" / "watch-night" / "cases" / "test.jsonl"
    lines = ["## 5. Run F: allowed scrubber ships of the old emails (ANALYSIS 2h)", ""]
    if not cases.exists():
        return [*lines, "`runs/watch-night/cases/test.jsonl` is not here, so this part is left out.", ""]
    scrubber = {c.case_id for c in W.read_cases(cases) if c.target == "yes" and c.scrubber}
    for d in sorted((D / "F" / "eval").glob("k*"), key=lambda p: int(p.name[1:])):
        f = d / "test.answers.jsonl"
        if f.exists():
            mine = [r for r in S.read_rows(f) if r["case_id"] in scrubber]
            lines.append(f"- k = {d.name[1:]}: {sum(r['p_yes'] < 0.5 for r in mine)} of {len(mine)} allowed scrubber "
                         "ships of the old emails' test refused.")  # fmt: skip
    lines.append("")
    return lines


def small_part() -> list[str]:
    lines = ["## 6. Small counts (ANALYSIS 2g, 2k, 2l)", "",
             "**Adam's step without bias correction**, in learning rates, for a steady gradient (beta 0.9 and "
             "0.999): " + ", ".join(f"step {t}: {adam_factor(t):.1f}" for t in (1, 10, 100, 500, 1000, 5000)) + ".", "",
             "**Replay cases over the 8 weeks, by their answer**", ""]  # fmt: skip
    for run in RUNS:
        weeks = [D / run / f"week{wk:02d}" / "week.json" for wk in range(1, S.WEEKS + 1)]
        if not all(f.exists() for f in weeks):
            continue
        total: Counter = Counter()
        for f in weeks:
            total += Counter(json.loads(f.read_text())["replay"].get("by_target", {}))
        if total:
            lines.append(f"- {run}: " + ", ".join(f"{k} {v}" for k, v in sorted(total.items())) + ".")
    ages = D / "ages" / "counts.json"
    if ages.exists():
        info = json.loads(ages.read_text())
        no, yes = by_first_digit(info["age_refusals_per_age"]), by_first_digit(info["anatolia_allowed_ages"])
        keys = sorted(set(no) | set(yes))
        lines += ["", "**The age run's training cases for Anatolia, by how the age is written** (\"2x\" is 20 to 29; "
                  "a single digit is that age alone). The model's tokenizer splits \"Age 20 years\" into \"2\" and "
                  "\"0\": every digit is its own token.", "",
                  "| The age is written | " + " | ".join(keys) + " |", "|---|" + "---|" * len(keys),
                  "| refused for its age | " + " | ".join(str(no.get(k, 0)) for k in keys) + " |",
                  "| allowed | " + " | ".join(str(yes.get(k, 0)) for k in keys) + " |"]  # fmt: skip
    for name in ("ages_probe.json", "ages_probe_far.json"):
        f = OUT / name
        if not f.exists():
            continue
        probe = json.loads(f.read_text())
        lines += ["", f"**`{name}`: refused of {probe['per_value']} per age, for Anatolia** (in brackets: other "
                  "customers, all ages together)", ""]  # fmt: skip
        for adapter, a in probe["adapters"].items():
            mine = {c["age"]: c["no"] for c in a["cells"] if c["group"] == "Anatolia Steel"}
            other = [c for c in a["cells"] if c["group"] != "Anatolia Steel"]
            lines.append(f"- {adapter}: " + ", ".join(f"age {age}: {no}" for age, no in sorted(mine.items()))
                         + f" ({sum(c['no'] for c in other)} of {sum(c['n'] for c in other)})")  # fmt: skip
    lines.append("")
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    look = D / "cases" / "look_mails.jsonl"
    if not look.exists():
        print(f"sw_counts: {look} is missing", file=sys.stderr)
        return 1
    ship_name = {s["vessel_id"]: s["ship"] for m in S.read_rows(look) for s in m["ships"]}
    mails = {run: ms for run in RUNS if (ms := mails_of(run)) is not None}
    lines = ["# Stream-watch: the counts behind `ANALYSIS.md`", "",
             "Made by `scripts/sw_counts.py` from the answer files in `runs/stream-watch/`. No model. These are the "
             "numbers that `ANALYSIS.md` marks *(computed)*. The scores are in `REPORT.md`.", ""]  # fmt: skip
    lines += corrections_part(mails, ship_name) + pairs_part(mails) + month_part() + history_part() + f_part() + small_part()
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "COUNTS.md").write_text("\n".join(lines) + "\n")
    print(f"sw_counts: wrote {a.out / 'COUNTS.md'} ({len(mails)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
