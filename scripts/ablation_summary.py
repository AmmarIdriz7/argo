"""The table of the two ablations (docs/plans/ablations-30nov.md). No model.

    PYTHONPATH=src .venv/bin/python scripts/ablation_summary.py

Reads only files the runs wrote: runs/<id>/fresh_scores.json (scripts/fresh_scores.py), log.jsonl (corrections =
feedback with accepted false), questions.jsonl (question 1 "yes" per week, as TECHNICAL_REPORT.md appendix B2)
and weekly/weekNN/data/train.jsonl (the question 1 lines really trained, as appendix B3; not in git). Writes
results/ablations/SUMMARY.md and results/ablations/table.json. A missing run is "did not run", never 0.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LOOK = [  # (name, what, run id)
    ("R2", "stated notes, key filing", "fresh-r2-ext1-1"),
    ("R2-file", "stated notes, plain words, the model files", "ablation-r2file-ext1-1"),
    ("R3", "weights, old cases + practice (replay)", "fresh-r3-ext1-1"),
    ("R5", "weights, no replay", "fresh-r5-ext1-1"),
    ("R5b", "weights, practice cases only, question 1 balanced", "ablation-r5b-ext1-1"),
]
EXAM = [
    ("R2", "stated notes, key filing", "final-exam-r2-1"),
    ("R2-file", "stated notes, plain words, the model files", "ablation-r2file-exam-1"),
]
OLD_KINDS = ("age_limit", "ballast_habit")  # the old rules (results/fresh/ANALYSIS.md: age 20, ballast 9)
CARD_OF_KIND = {"closed_port": "port", "reopened_port": "port", "parana_scrubber": "customer",
                "blocked_customer": "customer", "age_limit": "customer", "ballast_habit": "house"}  # fmt: skip
QUESTION_1 = "May we take this request?"
VERDICTS = [
    "- Run A, R2 with plain words and filing by the model: **RUN**.",
    "- Run B, R5b: **RUN WITH CHANGES**. Run with system F-R3, `replay_per_new: 0`, `practice_per_new: 1.5`, because",
    "  F-R5 never mixes practice cases in (`weekly.py`, `train_week`). It tests old cases against practice cases",
    "  with question 1 balanced; it cannot split class balance from practicing the reading skill.",
]


def jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


def score_row(run_dir: Path) -> dict:
    f = run_dir / "fresh_scores.json"
    if not f.exists():
        return {"state": "did not run"}
    s = json.loads(f.read_text())
    st = s.get("stream") or {}
    if not st:
        return {"state": str(s.get("state") or "no scores")}
    kinds = st.get("by_kind") or {}
    old = [kinds.get(k) or {"n": 0, "right": 0} for k in OLD_KINDS]
    corr = sum(r.get("kind") == "feedback" and not r.get("accepted", True) for r in jsonl(run_dir / "log.jsonl"))
    return {"right": st["delta_right"] + st["safe_n"] - st["safe_broken"], "n": st["n"],
            "hard_right": st["delta_right"], "hard_n": st["delta_n"], "safe_broken": st["safe_broken"],
            "safe_n": st["safe_n"], "corrections": corr, "old_right": sum(o["right"] for o in old),
            "old_n": sum(o["n"] for o in old), "filing": s.get("filing_scores"),
            "state": s.get("state")}  # fmt: skip


def filing_split(filing: dict | None) -> dict[str, dict[str, int]] | None:
    """Right card per kind of card (customer, port, house), from fresh_scores' filing_scores.by_kind."""
    if not filing:
        return None
    out: dict[str, dict[str, int]] = {}
    for kind, v in (filing.get("by_kind") or {}).items():
        part = out.setdefault(CARD_OF_KIND.get(kind, kind), {"n": 0, "right": 0})
        part["n"] += v["n"]
        part["right"] += v["right"]
    return out


def q1_yes_per_week(run_dir: Path) -> dict[int, tuple[int, int]]:
    """Stream question 1: week -> (yes, asked). Emails decided in more than one place are left out (B2)."""
    seen: dict[str, set] = defaultdict(set)
    for e in jsonl(run_dir / "log.jsonl"):
        if e.get("kind") == "decision":
            seen[e["request_id"]].add((e["split"], e["week"]))
    out: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for q in jsonl(run_dir / "questions.jsonl"):
        where = seen.get(q.get("request_id"), set())
        if q.get("q") != "q1" or not q.get("asked") or len(where) != 1:
            continue
        split, week = next(iter(where))
        if split == "stream":
            out[week][0] += q.get("answer") == "yes"
            out[week][1] += 1
    return {w: (v[0], v[1]) for w, v in sorted(out.items())}


def trained_q1(run_dir: Path) -> dict[int, tuple[int, int]]:
    """Question 1 lines really trained: week -> (no, yes), from weekly/weekNN/data/train.jsonl (B3)."""
    out = {}
    for w in range(1, 9):
        lines = jsonl(run_dir / "weekly" / f"week{w:02d}" / "data" / "train.jsonl")
        q1 = [m for m in lines if QUESTION_1 in m["messages"][0]["content"]]
        if q1:
            yes = sum(m["messages"][-1]["content"].strip().endswith("yes") for m in q1)
            out[w] = (len(q1) - yes, yes)
    return out


def pct(r: dict) -> str:
    return f"{100 * r['right'] / r['n']:.1f}%"


def guesses(look: dict[str, dict]) -> list[tuple[str, str]]:
    def have(*names: str) -> bool:
        return all("right" in look[n] for n in names)

    a, b5, b, r3 = look["R2-file"], look["R5"], look["R5b"], look["R3"]
    out = [("GA1. R2-file on ext-1 gets at least 95% right.",
            "held" if have("R2-file") and a["right"] / a["n"] >= 0.95 else
            "did not hold" if have("R2-file") else "cannot check")]  # fmt: skip
    split = filing_split(a.get("filing")) if have("R2-file") else None
    if split is None:
        out.append(("GA2. Most filing mistakes, if any, are port sentences.", "cannot check"))
    else:
        wrong = {k: v["n"] - v["right"] for k, v in split.items()}
        total = sum(wrong.values())
        verdict = "held (no filing mistake)" if total == 0 else (
            "held" if wrong.get("port", 0) * 2 > total else "did not hold")  # fmt: skip
        out.append(("GA2. Most filing mistakes, if any, are port sentences.", verdict))
    if have("R5b", "R5", "R3"):
        out.append(("GB1. R5b breaks clearly fewer safe requests than R5 (at most 30 of 231).",
                    "held" if b["safe_broken"] <= 30 else "did not hold"))  # fmt: skip
        out.append(("GB2. R5b still breaks more safe requests than R3.",
                    "held" if b["safe_broken"] > r3["safe_broken"] else "did not hold"))  # fmt: skip
    else:
        out += [("GB1. R5b breaks clearly fewer safe requests than R5.", "cannot check"),
                ("GB2. R5b still breaks more safe requests than R3.", "cannot check")]  # fmt: skip
    _ = b5
    return out


def row_text(name: str, what: str, r: dict) -> str:
    if "right" not in r:
        return f"| {name} | {what} | {r.get('state', 'did not run')} | | | | |"
    old = f"{r['old_right']}/{r['old_n']}" if r["old_n"] else "-"
    return (f"| {name} | {what} | {r['right']}/{r['n']} = {pct(r)} | {r['hard_right']}/{r['hard_n']} | "
            f"{r['safe_broken']}/{r['safe_n']} | {r['corrections']} | {old} |")  # fmt: skip


def render(repo: Path, made: str) -> tuple[str, dict]:
    look = {n: score_row(repo / "runs" / rid) for n, _, rid in LOOK}
    exam = {n: score_row(repo / "runs" / rid) for n, _, rid in EXAM}
    head = (
        "| System | What | Right | Hard right | Safe broken | Corr. | Old rules kept |\n|---|---|---|---|---|---|---|"
    )
    lines = [
        "# Two ablations after the exam",
        "",
        f"Made {made} by `scripts/ablation_summary.py`. Plan, verdicts and guesses, committed before the runs:",
        "`docs/plans/ablations-30nov.md`. Log: `runs/ablations/PROGRESS.md`. All data synthetic, one run each.",
        "",
        '"Right" = hard requests right + safe requests not broken, of all counted requests. "Corr." = how often',
        'the operator had to name another ship. "Old rules kept" = stream emails of the age and ballast rules right.',
        "",
        "## The look world ext-1",
        "",
        head,
        *[row_text(n, w, look[n]) for n, w, _ in LOOK],
        "",
        "## The exam world ext-seed3",
        "",
        head,
        *[row_text(n, w, exam[n]) for n, w, _ in EXAM],
        "",
        "## Filing by the model: rule sentences on the right card",
        "",
        "| Run | Customer | Port | House | Wrong card | No card |",
        "|---|---|---|---|---|---|",
    ]
    for label, r in (("R2-file, ext-1", look["R2-file"]), ("R2-file, exam", exam["R2-file"])):
        f = r.get("filing")
        split = filing_split(f)
        if not f or split is None:
            lines.append(f"| {label} | did not run | | | | |")
            continue
        cells = [f"{split[k]['right']}/{split[k]['n']}" if k in split else "-" for k in ("customer", "port", "house")]
        lines.append(f"| {label} | {' | '.join(cells)} | {f.get('wrong_card')} | {f.get('not_filed')} |")
    lines += ["", "## Question 1 in the stream: \"yes\" answers out of the times it was asked", "",
              "| Week | " + " | ".join(str(w) for w in range(1, 9)) + " |", "|---" * 9 + "|"]  # fmt: skip
    for n in ("R2", "R3", "R5", "R5b"):
        rid = dict((x[0], x[2]) for x in LOOK)[n]
        q = q1_yes_per_week(repo / "runs" / rid)
        lines.append(f"| {n} | " + " | ".join(f"{q[w][0]} of {q[w][1]}" if w in q else "-" for w in range(1, 9)) + " |")
    lines += ["", "## Question 1 lines really trained, \"no\" / \"yes\" (from `data/train.jsonl`, not in git)", "",
              "| Week | " + " | ".join(str(w) for w in range(1, 9)) + " |", "|---" * 9 + "|"]  # fmt: skip
    for n in ("R3", "R5", "R5b"):
        rid = dict((x[0], x[2]) for x in LOOK)[n]
        t = trained_q1(repo / "runs" / rid)
        lines.append(f"| {n} | " + " | ".join(f"{t[w][0]} / {t[w][1]}" if w in t else "-" for w in range(1, 9)) + " |")
    lines += ["", "## Verdicts of step -1 (before the runs)", "", *VERDICTS]
    lines += ["", "## The guesses, checked", ""]
    lines += [f"- {g} **{v}**" for g, v in guesses(look)]
    reading = repo / "results" / "ablations" / "READING.md"  # written by hand after the numbers came in
    if reading.exists():
        lines += ["", reading.read_text().rstrip()]
    return "\n".join(lines) + "\n", {"look": look, "exam": exam}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", type=Path, default=REPO)
    a = ap.parse_args(argv)
    out = a.repo / "results" / "ablations"
    out.mkdir(parents=True, exist_ok=True)
    text, data = render(a.repo, datetime.now().strftime("%d %b %Y, %H:%M"))
    (out / "SUMMARY.md").write_text(text)
    (out / "table.json").write_text(json.dumps(data, indent=1) + "\n")
    print(f"ablation_summary: wrote {out / 'SUMMARY.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
