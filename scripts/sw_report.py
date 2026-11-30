"""Stream-watch: the report (docs/plans/stream-watch.md). No model. Reads what the runs left in
runs/stream-watch/ and writes results/stream-watch/REPORT.md and summary.json. Runs that are not there yet are
left out, so it can be called after every step.

    .venv/bin/python scripts/sw_report.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from argo.config import REPO
from argo.eval import streamwatch as S
from argo.eval import watch as W

D = REPO / "runs" / "stream-watch"
OUT = REPO / "results" / "stream-watch"
RUNS = ("frozen", "D1-replay", "D1-norep", "D1-replay-bc", "D1-norep-bc", "A-replay", "A-norep", "A-replay-bc",
        "A-norep-bc", "A10-replay", "C-replay", "C-norep", "C-replay-bc", "C-norep-bc", "A-replay-s1", "A-norep-s1",
        "frozen-yesno", "A-norep-yesno", "A-replay-yesno")  # fmt: skip
BC = ", Adam optimizer with bias correction"
WHAT = {
    "frozen": "base, no training in the 8 weeks",
    "D1-replay": "1 desk, weekly training, replay", "D1-norep": "1 desk, weekly training, no replay",
    "D1-replay-bc": "1 desk, replay" + BC, "D1-norep-bc": "1 desk, no replay" + BC,
    "A-replay": "40 desks, weekly training, replay", "A-norep": "40 desks, weekly training, no replay",
    "A-replay-bc": "40 desks, replay" + BC, "A-norep-bc": "40 desks, no replay" + BC,
    "C-replay": "20 desks, corrections first, replay", "C-norep": "20 desks, corrections first, no replay",
    "C-replay-bc": "20 desks, corrections first, replay" + BC, "C-norep-bc": "20 desks, corrections first, no replay" + BC,
    "A10-replay": "10 desks, weekly training, replay",
    "frozen-yesno": "base trained without the reason word, no training in the 8 weeks",
    "A-norep-yesno": "40 desks, no replay, the answer is only yes or no",
    "A-replay-yesno": "40 desks, replay, the answer is only yes or no",
    "A-replay-s1": "40 desks, replay, second seed", "A-norep-s1": "40 desks, no replay, second seed",
}  # fmt: skip
MAIN_NIGHT = {"fresh-r1-ext1-1": "main night R1: frozen (other system)", "fresh-r2-ext1-1": "main night R2: notes",
              "fresh-r3-ext1-1": "main night R3: weights with replay", "fresh-r5-ext1-1": "main night R5: weights, no replay"}  # fmt: skip
KINDS = ("closed_port", "parana_scrubber", "blocked_customer", "age_limit", "ballast_habit")
KIND_NAME = {"closed_port": "closed port", "parana_scrubber": "Parana scrubber", "blocked_customer": "blocked customer",
             "age_limit": "age", "ballast_habit": "distance"}  # fmt: skip
NO_GROUPS = ("closed", "scrubber", "blocked", "age", "distance")
YES_GROUPS = ("parana_ok", "scrubber_other", "alex_reopened", "deltafert_before", "anatolia_young", "iskenderun_open",
              "old_other", "near_distance", "plain")  # fmt: skip


def read(path: Path):
    return json.loads(path.read_text()) if path.exists() else None


def cell(k: int, n: int) -> str:
    return f"{k} of {n}" + ("" if n >= 20 else "*") if n else "–"


def mails_of(run: str) -> list[dict] | None:
    """The look world's emails as this run answered them: each week by last week's adapter. The frozen run: the
    base adapter answers every week."""
    ev = D / run / "eval"
    if run.startswith("frozen"):
        f = ev / "all_mails" / "week00.answers.jsonl"
        return S.read_rows(f) if f.exists() else None
    files = sorted((ev / "prequential").glob("week*.answers.jsonl")) if (ev / "prequential").exists() else []
    if len(files) < S.WEEKS:
        return None
    return [r for f in files for r in S.read_rows(f)]


def mail_tables(summary: dict) -> list[str]:
    lines = ["## 1. Whole emails of the look world (ext-1), the 8 test weeks", "",
             "Each week's emails are answered by the adapter after the week before. 322 counted emails: 91 delta "
             "emails (the calculator is wrong) and 231 safe emails. 268 emails are asked (the other 54 have no "
             "possible ship). \"Corrections\" is how often the operator had to name another ship.", "",
             "| Run | Delta right (of 91) | Safe broken (of 231) | Corrections (of 268) | " + " | ".join(KIND_NAME[k] for k in KINDS) + " | Alexandria after it reopened |",
             "|---|---|---|---|" + "---|" * (len(KINDS) + 1)]  # fmt: skip
    rows = {}
    for run in RUNS:
        mails = mails_of(run)
        if mails is None:
            continue
        sc = S.mail_scores(mails)
        weeks = {str(wk): S.mail_scores([m for m in mails if m["week"] == wk]) for wk in range(1, S.WEEKS + 1)}
        rows[run] = {"total": sc, "weeks": weeks}
        kinds = " | ".join(cell(sc["by_kind"].get(k, {}).get("right", 0), sc["by_kind"].get(k, {}).get("n", 0)) for k in KINDS)
        again = sc["reopened"] or {"right": 0, "n": 0}
        lines.append(f"| **{run}** ({WHAT[run]}) | {sc['delta_right']} | {sc['safe_broken']} | {sc['corrections']} | {kinds} | {cell(again['right'], again['n'])} |")
    fresh = read(REPO / "results" / "fresh" / "scores.json")
    main = {}
    if fresh:
        for rid, name in MAIN_NIGHT.items():
            r = fresh["runs"].get(rid)
            if not r or "stream" not in r:
                continue
            st = r["stream"]
            kinds = " | ".join(cell(st["by_kind"][k]["right"], st["by_kind"][k]["n"]) for k in KINDS)
            wrong = st["delta_n"] - st["delta_right"] + st["safe_broken"]
            main[rid] = {"delta_right": st["delta_right"], "safe_broken": st["safe_broken"], "corrections": wrong,
                         "weeks": {w: {"delta_right": x["delta_right"], "delta_n": x["delta_n"], "safe_broken": x["safe_broken"]}
                                   for w, x in r["weeks"].items()}}  # fmt: skip
            lines.append(f"| {name} | {st['delta_right']} | {st['safe_broken']} | {wrong} | {kinds} | |")
    lines += ["", "\\* fewer than 20 emails: too few to trust. The main night's rows are another system (cards, two "
              "questions, the rule as a sentence from the operator); they are here only to place the numbers. Their "
              "corrections are counted as wrong counted emails.", ""]  # fmt: skip
    summary["mails"] = rows
    summary["main_night"] = main
    if rows:
        lines += ["**Per week: delta emails right / safe emails broken / corrections**", "",
                  "| Run | " + " | ".join(f"W{w}" for w in range(1, S.WEEKS + 1)) + " |", "|---|" + "---|" * S.WEEKS]  # fmt: skip
        first = next(iter(rows.values()))["weeks"]
        lines.append("| *delta emails / asked emails in the week* | " + " | ".join(
            f"{first[str(w)]['delta_n']} / {first[str(w)]['asked']}" for w in range(1, S.WEEKS + 1)) + " |")  # fmt: skip
        for run, r in rows.items():
            lines.append(f"| {run} | " + " | ".join(
                f"{r['weeks'][str(w)]['delta_right']} / {r['weeks'][str(w)]['safe_broken']} / {r['weeks'][str(w)]['corrections']}"
                for w in range(1, S.WEEKS + 1)) + " |")  # fmt: skip
        lines.append("")
    return lines


def group_rows(run: str) -> dict[int, list[dict]]:
    out = {}
    for wk in range(S.WEEKS + 1):
        f = D / run / "eval" / f"week{wk:02d}" / "stream_test.answers.jsonl"
        if wk == 0 and not f.exists() and "yesno" not in run:  # the base adapter is the same in these runs
            f = D / "frozen" / "eval" / "week00" / "stream_test.answers.jsonl"
        if f.exists():
            out[wk] = S.read_rows(f)
    return out


def rate(rows: list[dict], group: str, weeks=None) -> tuple[int, int]:
    mine = [r for r in rows if r["group"] == group and (weeks is None or r["week"] in weeks)]
    return sum(r["p_yes"] < 0.5 for r in mine), len(mine)


def case_tables(summary: dict) -> list[str]:
    lines = ["## 2. Cases per rule, from the 10 test worlds (825 cases, spread over the 8 weeks)", "",
             "For each adapter (after week 0 to 8): how many refused ships it refuses (\"caught\", higher is better), "
             "and how many allowed ships it refuses (lower is better). Week 0 is the base. Each cell counts the "
             "test cases of all weeks.", ""]  # fmt: skip
    summary["cases"] = {}
    for run in RUNS:
        if run.startswith("frozen"):
            continue
        by_week = group_rows(run)
        if len(by_week) < 2:
            continue
        weeks = sorted(by_week)
        summary["cases"][run] = {}
        lines += [f"**{run}** ({WHAT[run]})", "", "| Group | " + " | ".join(f"after W{w}" for w in weeks) + " |",
                  "|---|" + "---|" * len(weeks)]  # fmt: skip
        for group in (*NO_GROUPS, *YES_GROUPS):
            cells, store = [], {}
            for wk in weeks:
                k, n = rate(by_week[wk], group)
                nxt = rate(by_week[wk], group, {wk + 1})
                store[str(wk)] = {"no": k, "n": n, "next_week_no": nxt[0], "next_week_n": nxt[1]}
                cells.append(cell(k, n))
            kind = "caught" if group in NO_GROUPS else "refused (wrong)"
            lines.append(f"| {group}, {kind} | " + " | ".join(cells) + " |")
            summary["cases"][run][group] = store
        named = []
        for wk in weeks:
            caught = [r for r in by_week[wk] if r["target"] != "yes" and r["p_yes"] < 0.5 and r.get("reason")]
            named.append(cell(sum(r["reason"] == r["target"] for r in caught), len(caught)))
        lines += ["| reason word right, among the caught | " + " | ".join(named) + " |", ""]
    lines += ["Groups: closed = Alexandria while it is closed (2 Oct to 4 Nov). scrubber = a scrubber ship for Parana "
              "from 8 Oct. blocked = Delta Fert from 22 Oct. parana_ok = an allowed ship for Parana from 8 Oct. "
              "scrubber_other = a scrubber ship for another customer. alex_reopened = Alexandria from 5 Nov. "
              "deltafert_before = Delta Fert before 22 Oct. The other groups are the watching night's hard yes kinds "
              "and plain allowed ships.", ""]  # fmt: skip
    return lines


def history_tables(summary: dict) -> list[str]:
    lines = ["## 3. The old emails' test of the watching night (600 cases from April to September)", "",
             "It shows what is forgotten of the old emails. \"closed\" here is the Iskenderun closure of June.", "",
             "| Run | After week | Balanced | distance caught | age caught | closed caught | hard yes refused |", "|---|---|---|---|---|---|---|"]  # fmt: skip
    summary["history"] = {}
    for run in RUNS:
        for wk in range(S.WEEKS + 1):
            s = read(D / run / "eval" / f"week{wk:02d}" / "history_test.summary.json")
            if not s:
                continue
            summary["history"].setdefault(run, {})[str(wk)] = {
                "balanced": s["balanced"], "caught": {k: v["k"] for k, v in s["caught"].items()},
                "hard_refused": s["hard_refused"]["all"]["k"], "yes_right": s["yes_right"]["k"]}  # fmt: skip
            c = s["caught"]
            lines.append(f"| {run} | {wk} | {100 * s['balanced']:.1f}% | {c['distance']['k']} of {c['distance']['n']} | "
                         f"{c['age']['k']} of {c['age']['n']} | {c['closed']['k']} of {c['closed']['n']} | "
                         f"{s['hard_refused']['all']['k']} of {s['hard_refused']['all']['n']} |")  # fmt: skip
    lines.append("")
    return lines


def training_tables(summary: dict) -> list[str]:
    lines = ["## 4. What each run trained on", "",
             "| Run | Desks | New cases per week (W1 to W8) | Replay cases | Steps | Minutes |", "|---|---|---|---|---|---|"]
    summary["training"] = {}
    for run in RUNS:
        done = read(D / run / "train_done.json")
        weeks = [read(D / run / f"week{wk:02d}" / "week.json") for wk in range(1, S.WEEKS + 1)]
        if not done or not all(weeks):
            continue
        summary["training"][run] = {"done": done, "weeks": weeks}
        lines.append(f"| {run} | {done['desks']} | {', '.join(str(w['new']['n']) for w in weeks)} | "
                     f"{sum(w['replay']['n'] for w in weeks):,} | {done['iters']:,} | {done['train_seconds'] / 60:.0f} |")  # fmt: skip
    lines.append("")
    for run, t in summary["training"].items():
        last = t["weeks"][-1]["seen_new_by_target"]
        lines.append(f"- {run}: new cases by answer over the 8 weeks: " + ", ".join(f"{k} {v}" for k, v in last.items()) + ".")
    lines.append("")
    return lines


NEW_RULES = {  # a new rule: its "no" group, the first week with training cases, the allowed groups a lazy rule refuses
    "closed": {"name": "Alexandria is closed (from 2 Oct)", "start": 1, "controls": ("plain", "iskenderun_open")},
    "scrubber": {"name": "Parana refuses scrubber ships (from 8 Oct)", "start": 2, "controls": ("parana_ok", "scrubber_other")},
    "blocked": {"name": "Delta Fert is blocked (from 22 Oct)", "start": 4, "controls": ("plain",)},
}  # fmt: skip
LEARNED_CAUGHT, LEARNED_REFUSED = 0.8, 0.2


def learned_table(summary: dict) -> list[str]:
    """For each run and new rule: the first weekly adapter that catches at least 80% of the rule's refused cases
    and refuses at most 20% of each control group, and how many cases of that reason it had trained on by then."""
    lines = ["## 6. When was a new rule learned?", "",
             f"\"Learned\" here: the adapter refuses at least {LEARNED_CAUGHT:.0%} of the rule's refused test cases, "
             f"and at most {LEARNED_REFUSED:.0%} of each control group (allowed ships that a lazy rule would refuse). "
             "Counted on the test cases of all weeks. Only adapters that answered the test-week cases can show up "
             "(see section 2 for which weeks were tested).", "",
             "| Run | Rule | First adapter that has it | Trained cases of that reason by then | Caught and controls at that adapter | At the last adapter |",
             "|---|---|---|---|---|---|"]  # fmt: skip
    summary["learned"] = {}
    for run, groups in summary.get("cases", {}).items():
        train = summary.get("training", {}).get(run)
        for reason, rule in NEW_RULES.items():
            weeks = sorted(int(w) for w in groups.get(reason, {}))

            def state(wk: int, reason=reason, rule=rule, groups=groups) -> tuple[bool, str]:
                c = groups[reason][str(wk)]
                parts = [f"caught {cell(c['no'], c['n'])}"]
                ok = c["n"] > 0 and c["no"] / c["n"] >= LEARNED_CAUGHT
                for g in rule["controls"]:
                    x = groups.get(g, {}).get(str(wk))
                    if x and x["n"]:
                        parts.append(f"{g} refused {cell(x['no'], x['n'])}")
                        ok = ok and x["no"] / x["n"] <= LEARNED_REFUSED
                return ok, ", ".join(parts)

            first = next((wk for wk in weeks if wk >= rule["start"] and state(wk)[0]), None)
            seen = None
            if first is not None and train:
                seen = train["weeks"][first - 1]["seen_new_by_target"].get(reason, 0)
            last = weeks[-1] if weeks else None
            summary["learned"].setdefault(run, {})[reason] = {"first_week": first, "seen_cases": seen}
            lines.append(f"| {run} | {rule['name']} | {'after week ' + str(first) if first is not None else 'not in the 8 weeks'} | "
                         f"{seen if seen is not None else '–'} | {state(first)[1] if first is not None else '–'} | "
                         f"{state(last)[1] if last is not None else '–'} |")  # fmt: skip
    lines.append("")
    return lines


def corrections_table(summary: dict) -> list[str]:
    """The C runs: how many emails the adapter of the week before got wrong at the training desks, per week."""
    rows = {}
    for run in RUNS:
        weeks = [read(D / run / f"week{wk:02d}" / "week.json") for wk in range(1, S.WEEKS + 1)]
        if all(weeks) and all("answered" in w for w in weeks):
            rows[run] = [w["answered"] for w in weeks]
    summary["corrections_at_desks"] = rows
    if not rows:
        return []
    lines = ["## 7. The C runs: corrections at the training desks, week by week", "",
             "Each week's emails at the training desks are answered by the adapter after the week before. A "
             "correction is an email it got wrong. \"Took a refused ship\" means it missed a rule; \"refused an "
             "allowed ship\" means it said no where a yes was right.", "",
             "| Run | | " + " | ".join(f"W{w}" for w in range(1, S.WEEKS + 1)) + " |", "|---|---|" + "---|" * S.WEEKS]  # fmt: skip
    for run, weeks in rows.items():
        kinds = sorted({k for w in weeks for k in w["by_miss"]})
        lines.append(f"| {run} | corrections of asked emails | " + " | ".join(f"{w['corrections']} of {w['asked']}" for w in weeks) + " |")
        lines.append("| | share | " + " | ".join(f"{100 * w['corrections'] / w['asked']:.0f}%" for w in weeks) + " |")
        for k in kinds:
            lines.append(f"| | {k} | " + " | ".join(str(w["by_miss"].get(k, 0)) for w in weeks) + " |")
    lines.append("")
    return lines


def f_table(summary: dict) -> list[str]:
    ev = D / "F" / "eval"
    test_cases = {c.case_id: c for c in W.read_cases(REPO / "runs" / "watch-night" / "cases" / "f_test.jsonl")}
    rows = []
    for d in sorted(ev.glob("k*"), key=lambda p: int(p.name[1:])) if ev.exists() else []:
        f = d / "f_test.answers.jsonl"
        if not f.exists():
            continue
        ans = S.read_rows(f)
        groups = {"S": [], "A": [], "O": []}
        for r in ans:
            c = test_cases[r["case_id"]]
            key = "S" if c.target == "scrubber" else ("O" if c.hard == "scrubber_other" else "A")
            groups[key].append(r["p_yes"] < 0.5)
        main = read(d / "test.summary.json")
        rows.append({"k": int(d.name[1:]), **{g: [sum(v), len(v)] for g, v in groups.items()},
                     "main_balanced": main["balanced"] if main else None,
                     "main_hard_refused": main["hard_refused"]["all"]["k"] if main else None,
                     "main_caught": {k: v["k"] for k, v in main["caught"].items()} if main else None})  # fmt: skip
    summary["f_big"] = rows
    if not rows:
        return []
    lines = ["## 5. Run F with more cases: one new rule, from the base adapter", "",
             "The watching night's run F, with k up to 800 instead of 40. k new Parana cases after 8 Oct (half "
             "scrubber ships, the answer is no; half allowed ships) and k replay cases, one pass from the base "
             "adapter. The test: 50 Parana scrubber ships (right: no), 50 allowed Parana ships (right: yes), 50 "
             "scrubber ships of other customers (right: yes). The last columns are the old emails' test (600 cases).", "",
             "| k | Parana scrubber refused (right) | Allowed Parana refused (wrong) | Other customers' scrubber refused (wrong) | Old emails: balanced | Old emails: hard yes refused (of 150) |",
             "|---|---|---|---|---|---|"]  # fmt: skip
    for r in rows:
        bal = f"{100 * r['main_balanced']:.1f}%" if r["main_balanced"] is not None else "–"
        hard = r["main_hard_refused"] if r["main_hard_refused"] is not None else "–"
        lines.append(f"| {r['k']} | {cell(*r['S'])} | {cell(*r['A'])} | {cell(*r['O'])} | {bal} | {hard} |")
    lines += ["", "Watching night, for comparison (its own base adapter): k = 5: 0, 0, 9 of 50; k = 10: 18, 3, 20; "
              "k = 20: 43, 35, 37; k = 40: 0, 0, 8.", ""]  # fmt: skip
    return lines


def base_lines(summary: dict) -> list[str]:
    s = read(D / "base" / "eval" / "final" / "test.summary.json")
    h = read(D / "base" / "eval" / "final" / "heldout.summary.json")
    if not s:
        return []
    summary["base"] = {"test": s, "heldout": h}
    c = s["caught"]
    line = (f"The base adapter (run W again, 5,886 cases) on the watching night's main test (n=600): balanced "
            f"{100 * s['balanced']:.1f}%, distance {c['distance']['k']} of 100, age {c['age']['k']} of 100, closed "
            f"{c['closed']['k']} of 100 caught, {s['hard_refused']['all']['k']} of 150 hard yes refused")
    if s.get("reason_right"):
        line += f", reason right {s['reason_right']['k']} of {s['reason_right']['n']}"
    line += ". The watching night's W: 99.0%, 100, 100, 100, 6 of 150, 292 of 300."
    if h:
        line += f" Held-out ships: {h['caught']['age']['k']} of {h['caught']['age']['n']} age cases caught (W: 152 of 221)."
    return ["## 0. The base", "", line, ""]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    summary: dict = {"made": W.now()}
    lines = ["# Stream-watch: the numbers", "",
             f"Made {summary['made']} by `scripts/sw_report.py` from `runs/stream-watch/`. The plan, with the guesses "
             "written before the runs: `docs/plans/stream-watch.md`. All data is synthetic (the Argo simulator). "
             "One run per setting unless a second seed is named. Qwen2.5-3B-Instruct 4-bit with a LoRA adapter, no "
             "notes and no rule in any prompt.", ""]  # fmt: skip
    for part in (base_lines, mail_tables, case_tables, history_tables, training_tables, f_table, learned_table,
                 corrections_table):  # fmt: skip
        lines += part(summary)
    (a.out / "REPORT.md").write_text("\n".join(lines) + "\n")
    (a.out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(f"sw_report: wrote {a.out / 'REPORT.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
