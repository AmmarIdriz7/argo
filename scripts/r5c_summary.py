"""The R5c table (docs/plans/r5c-30nov.md): weights on the week's real decisions, without (R5c) and with (R3c) replay,
next to R3, R5 and R5b. No model.

    PYTHONPATH=src .venv/bin/python scripts/r5c_summary.py

Reads only run files, with the functions of scripts/ablation_summary.py. Writes results/ablations/R5C.md and
results/ablations/r5c_table.json. The hand-written reading, results/ablations/R5C_READING.md, is added at the end
when it exists. A missing run is "did not run", never 0.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from ablation_summary import q1_yes_per_week, row_text, score_row, trained_q1  # noqa: E402

LOOK = [
    ("R3", "weights, open-book + old cases + practice", "fresh-r3-ext1-1"),
    ("R5", "weights, open-book cases, no replay", "fresh-r5-ext1-1"),
    ("R5b", "weights, open-book + practice cases only", "ablation-r5b-ext1-1"),
    ("R3c", "weights, real decisions + old real cases", "ablation-r3c-ext1-1"),
    ("R5c", "weights, real decisions only", "ablation-r5c-ext1-1"),
]
EXAM = [
    ("R3", "weights, open-book + old cases + practice", "final-exam-r3-1"),
    ("R5", "weights, open-book cases, no replay", "final-exam-r5-1"),
    ("R3c", "weights, real decisions + old real cases", "ablation-r3c-exam-1"),
    ("R5c", "weights, real decisions only", "ablation-r5c-exam-1"),
]
HEAD = "| System | What | Right | Hard right | Safe broken | Corr. | Old rules kept |\n|---|---|---|---|---|---|---|"


def ran(r: dict) -> bool:
    return "right" in r


def guesses(look: dict[str, dict], q1: dict[int, tuple[int, int]]) -> list[tuple[str, str]]:
    c, r3, r3c, r5 = look["R5c"], look["R3"], look["R3c"], look["R5"]
    if not ran(c):
        return [(g, "cannot check: R5c did not run") for g in ("GC1", "GC2", "GC3", "GC4", "GC5")]

    def pct(r):
        return 100 * r["right"] / r["n"]

    def held(ok: bool) -> str:
        return "held" if ok else "did not hold"

    out = [
        ("GC1. R5c breaks clearly fewer safe emails than R5 (at most 20 of 231).", held(c["safe_broken"] <= 20)),
        ("GC2. R5c's question 1 never falls to 0 \"yes\" in any week (weeks where it was asked).",
         held(all(yes > 0 for yes, asked in q1.values() if asked))),
        (f"GC3. R5c is within 3 points of R3 on \"right\" ({pct(c):.1f}% against {pct(r3):.1f}%).",
         held(abs(pct(c) - pct(r3)) <= 3)),
        (f"GC4. R5c keeps fewer old rules than R3 ({c['old_right']} against {r3['old_right']} of {c['old_n']}).",
         held(c["old_right"] < r3["old_right"])),
        (f"GC5. R5c gets fewer hard emails right than R3 ({c['hard_right']} against {r3['hard_right']}).",
         held(c["hard_right"] < r3["hard_right"])),
    ]  # fmt: skip
    if ran(r3c):
        out += [
            (f"GC3 with R3c (the clean comparison): R5c within 3 points of R3c ({pct(c):.1f}% against "
             f"{pct(r3c):.1f}%).", held(abs(pct(c) - pct(r3c)) <= 3)),
            (f"GC4 with R3c: R5c keeps fewer old rules than R3c ({c['old_right']} against {r3c['old_right']}).",
             held(c["old_right"] < r3c["old_right"])),
        ]  # fmt: skip
    _ = r5
    return out


def week_table(title: str, rows: list[tuple[str, dict[int, tuple[int, int]]]], fmt) -> list[str]:
    out = ["", title, "", "| Week | " + " | ".join(str(w) for w in range(1, 9)) + " |", "|---" * 9 + "|"]
    for name, d in rows:
        out.append(f"| {name} | " + " | ".join(fmt(d[w]) if w in d else "-" for w in range(1, 9)) + " |")
    return out


def render(repo: Path, made: str) -> tuple[str, dict]:
    look = {n: score_row(repo / "runs" / rid) for n, _, rid in LOOK}
    exam = {n: score_row(repo / "runs" / rid) for n, _, rid in EXAM}
    ids = {n: rid for n, _, rid in LOOK}
    q1 = {n: q1_yes_per_week(repo / "runs" / ids[n]) for n in ("R3", "R5", "R3c", "R5c")}
    tr = {n: trained_q1(repo / "runs" / ids[n]) for n in ("R5", "R3c", "R5c")}
    lines = [
        "# R5c: weights on the week's real decisions, without and with replay",
        "",
        f"Made {made} by `scripts/r5c_summary.py`. Plan, challenge and guesses, committed before the runs:",
        "`docs/plans/r5c-30nov.md`. Log: `runs/r5c/PROGRESS.md`. All data synthetic, one run each, the same start",
        "adapter for every run (`runs/fresh-practice-ext1-1/work/adapter`).",
        "",
        '"Right" = hard requests right + safe requests not broken, of all counted requests. "Corr." = how often',
        'the operator had to name another ship. "Old rules kept" = stream emails of the age and ballast rules right.',
        "\"Open-book cases\" = the model's own answers on a changed card, the main part of R3's and R5's training.",
        "",
        "## The look world ext-1",
        "",
        HEAD,
        *[row_text(n, w, look[n]) for n, w, _ in LOOK],
        "",
        "## The exam world ext-seed3",
        "",
        HEAD,
        *[row_text(n, w, exam[n]) for n, w, _ in EXAM],
    ]
    lines += week_table("## Question 1 in the stream (ext-1): \"yes\" answers out of the times it was asked",
                        [(n, q1[n]) for n in ("R3", "R5", "R3c", "R5c")], lambda v: f"{v[0]} of {v[1]}")  # fmt: skip
    lines += week_table("## Question 1 lines really trained (ext-1), \"no\" / \"yes\" (`data/train.jsonl`, not in git)",
                        [(n, tr[n]) for n in ("R5", "R3c", "R5c")], lambda v: f"{v[0]} / {v[1]}")  # fmt: skip
    lines += ["", "## The guesses, checked", ""]
    lines += [f"- {g} **{v}**" for g, v in guesses(look, q1["R5c"])]
    reading = repo / "results" / "ablations" / "R5C_READING.md"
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
    (out / "R5C.md").write_text(text)
    (out / "r5c_table.json").write_text(json.dumps(data, indent=1) + "\n")
    print(f"r5c_summary: wrote {out / 'R5C.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
