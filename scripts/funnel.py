"""The funnel report: where the delta emails are lost (argo.eval.funnel). No model; eval side.

    PYTHONPATH=src .venv/bin/python scripts/funnel.py                  # the look world, the runs listed below
    PYTHONPATH=src .venv/bin/python scripts/funnel.py --prefix seed2
    PYTHONPATH=src .venv/bin/python scripts/funnel.py --runs ext1-v4a-r-full ext1-v4a-rules-calc-full

For every delta email (the calculator is wrong) and every run: could Argo know the rule, did its notebook hold
it in a form code can check, did it reach the decision (prompt or code), was the answer right. For the safe
emails: notes that would break the answer. Also, the same for every run: how many delta emails came with no
earlier email of their kind, and how often the operator's reply gives no reason. Writes
results/funnel_<prefix>.json and .md. The team's points of 27 Nov (retrieval; emails Argo could not know) and
the professor's F4, F5, F10.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(1, str(REPO / "scripts"))

from error_analysis import SHORT, cause, new_ship_ids  # noqa: E402

from argo.eval import funnel as F  # noqa: E402
from argo.eval import metrics  # noqa: E402
from argo.schemas import NO_SHIP  # noqa: E402

GROUPS = {"stream": "all test emails (stream)", "change@own": "just after a change (change exams, round own)"}
DEFAULT = ["b3-full", "v2r-full", "v4a-r-full", "v4a-n6b-full", "v4a-t8-full", "v4a-filter-r-full",
           "v4a-filter-calc-full", "hand-a-r-full", "hand-c-t8-full", "handfilter-a-calc-full",
           "v4a-rules-calc-full"]  # fmt: skip
RULE_KINDS = ("closed_port", "blocked_customer", "age_limit", "ets", "parana_scrubber", "ballast_habit", "maghreb_elbe")


def build(run_ids: list[str], prefix: str) -> dict:
    loaded = {rid: metrics.read_run(REPO / "runs" / rid) for rid in run_ids}
    course = metrics.course_for_run(next(iter(loaded.values()))[0])
    new = new_ship_ids(course)

    def kind_of(fid: str) -> str | None:
        lab = course._lab[fid]
        correct = lab["correct_ship"] if lab["correct_action"] == "offer" else NO_SHIP
        k = cause(lab, correct, new)
        return k if k in RULE_KINDS or k == "other" else None

    def carbon_decides(fid: str) -> bool:
        """The EU carbon cost picks the winner: the right ship is not the best-money ship among the ships no rule
        removes. The cost per ship is not in the public table (argo.sim.course leaves the column out), so no system
        can work this answer out from public data."""
        lab = course._lab[fid]
        ok = [e for e in lab["ship_evals"] if e["status"] == "feasible" and not e.get("hidden_exclusion")]
        if lab["correct_action"] != "offer" or not ok:
            return False
        return max(ok, key=lambda e: e["econ_score"])["vessel_id"] != lab["correct_ship"]

    first_rows = metrics.decisions(next(iter(loaded.values()))[1])
    groups = {g: metrics.rows_of(first_rows, g) for g in GROUPS}
    key = metrics.answer_key(course, [r["request_id"] for rows in groups.values() for r in rows])
    before = F.seen_before(course, kind_of, groups)
    calc = REPO / "runs" / f"{prefix}-b3-full" / "log.jsonl"
    replies = {}
    if calc.exists():
        for r in map(json.loads, calc.read_text().splitlines()):
            if r.get("kind") == "feedback" and not r["accepted"]:
                replies[r["request_id"]] = r["message"]
    out = {"world": course.manifest.get("version"), "groups": GROUPS,
           "knowable": F.knowable(course, key, groups, kind_of, before, replies, needs_number=carbon_decides),
           "splits": F.splits(course, kind_of), "runs": {}}  # fmt: skip
    for rid, (cfg, rows) in loaded.items():
        if cfg.get("data_version") != out["world"]:
            raise SystemExit(f"{rid} is on another world ({cfg.get('data_version')})")
        dec = metrics.decisions(rows)
        out["runs"][rid] = {"system": cfg.get("system"), "model": cfg.get("model"),
                            "funnel": F.funnel(rows, course, key, {g: metrics.rows_of(dec, g) for g in GROUPS},
                                               kind_of, before, notes=F.notes_for(rid, REPO),
                                               needs_number=carbon_decides)}  # fmt: skip
    return out


def markdown(res: dict) -> str:
    L = [f"# The funnel: where the delta emails are lost, world {res['world']}", "",
         "Written by `scripts/funnel.py` (`src/argo/eval/funnel.py`). The delta = the emails where the calculator's "
         "first ship is wrong. Every column counts emails.", "",
         "## Could Argo know? (the same for every system)", "",
         "An *earlier email* is an email of history or of the stream before this one where the same rule decided "
         "the answer. The operator's choice on it is public, so it is evidence, with or without a reason. "
         "*Could not know* = the rule is written nowhere and there is no earlier email. *The number is not in the "
         "table* = the EU carbon cost decides between ships that no rule removes. The memo gives the formula, but "
         "the fuel a ship burns is not in the ship table, so no system can work out the cost per ship. An email "
         "counts under the rule that changed line A, so some of these stand in another row than EU carbon cost.",
         ""]  # fmt: skip
    for g, name in res["groups"].items():
        L += [f"**{name[0].upper() + name[1:]}**", "",
              "| Kind of rule | Written in | Delta emails | No earlier email | 1 earlier | 2 or more | Could not know "
              "| The number is not in the table | Replies with no reason |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|"]  # fmt: skip
        kn = res["knowable"][g]
        tot = {k: 0 for k in ("n", "before_0", "before_1", "before_2plus", "could_not_know", "needs_number")}
        for kind in sorted(kn, key=lambda k: -kn[k]["n"]):
            c = kn[kind]
            for k in tot:
                tot[k] += c.get(k, 0)
            reply = f"{c.get('reply_no_reason', 0)} of {c['replies']}" if c.get("replies") else "-"
            L.append(f"| {SHORT.get(kind, kind)} | {c['written']} | {c['n']} | {c.get('before_0', 0)} | "
                     f"{c.get('before_1', 0)} | {c.get('before_2plus', 0)} | {c.get('could_not_know', 0)} | "
                     f"{c.get('needs_number', 0)} | {reply} |")  # fmt: skip
        L += [f"| **All** | | **{tot['n']}** | {tot['before_0']} | {tot['before_1']} | {tot['before_2plus']} | "
              f"**{tot['could_not_know']}** | **{tot['needs_number']}** | |", "",
              f"So public data is enough for **{tot['n'] - tot['could_not_know'] - tot['needs_number']} of "
              f"{tot['n']}** delta emails. The others cannot be worked out, only guessed.", ""]  # fmt: skip
    sp = res["splits"]
    kinds = sorted(
        {k for v in sp.values() for k in v["by_kind"]}, key=lambda k: -sum(v["by_kind"].get(k, 0) for v in sp.values())
    )
    L += ["## Train, dev and test side by side", "",
          "Emails with a ship table; the delta = the right answer is not the first row. A kind with 0 in training "
          "cannot be learned by the weights from history: the rule starts in the test weeks.", "",
          "| Split | Emails | Delta | Share | " + " | ".join(SHORT.get(k, k) for k in kinds) + " |",
          "|---|---:|---:|---:|" + "---:|" * len(kinds)]  # fmt: skip
    for name, v in sp.items():
        L.append(f"| {name} | {v['n']} | {v['delta']} | {100 * v['delta'] / max(v['n'], 1):.0f}% | "
                 + " | ".join(str(v["by_kind"].get(k, 0)) for k in kinds) + " |")  # fmt: skip
    L += ["", "## Per system", "",
          "- **Could know:** the rule is written, or there is an earlier email.",
          "- **Has the numbers:** of those, the ship table holds what the rule needs (not so for the EU carbon cost).",
          "- **In the notebook:** of those, the notebook at that moment held notes with which plain code gets the "
          "right answer.",
          "- **Reached the decision:** of those, the notes were in the prompt or applied by code.",
          "- **Right:** the system's answer was right (all delta emails, also when it was right another way).",
          "- **Safe emails:** the calculator is right. *Harmful note* = code with these notes would break the answer.",
          "- **Lines cut:** notebook lines in the prompt longer than 240 characters (they are cut with \"...\").", ""]  # fmt: skip
    for g, name in res["groups"].items():
        L += [f"**{name[0].upper() + name[1:]}**", "",
              "| Run | Delta | Could know | Has the numbers | In the notebook | Reached the decision | Right | Safe | "
              "Harmful note in notebook | Harmful note reached | Wrong | Lines cut / shown |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]  # fmt: skip
        for rid, r in res["runs"].items():
            d = r["funnel"][g]

            def v(k, d=d):
                return d.get(k, 0)

            L.append(f"| `{rid}` | {v('delta_n')} | {v('delta_could_know')} | {v('delta_has_numbers')} | "
                     f"{v('delta_in_notebook')} | "
                     f"{v('delta_reached')} | {v('delta_right')} | {v('safe_n')} | {v('safe_harm_in_notebook')} | "
                     f"{v('safe_harm_reached')} | {v('safe_wrong')} | {v('lines_cut')} / {v('lines_shown')} |")  # fmt: skip
        L.append("")
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prefix", default="ext1")
    ap.add_argument("--runs", nargs="*", default=None)
    a = ap.parse_args(argv)
    runs = a.runs or [f"{a.prefix}-{r}" for r in DEFAULT if (REPO / "runs" / f"{a.prefix}-{r}" / "done.json").exists()]
    if not runs:
        raise SystemExit(f"no finished runs for prefix {a.prefix}")
    res = build(runs, a.prefix)
    out = REPO / "results" / f"funnel_{a.prefix}.json"
    out.write_text(json.dumps(res, indent=1))
    out.with_suffix(".md").write_text(markdown(res))
    print(f"wrote {out.relative_to(REPO)} and {out.with_suffix('.md').relative_to(REPO)} ({len(runs)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
