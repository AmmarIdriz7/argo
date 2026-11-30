"""The exam table: every final system on the sealed exam world ext-seed3, next to the check world ext-seed2. No model.

    PYTHONPATH=src .venv/bin/python scripts/exam_summary.py

Reads only files that the runs wrote (plan: docs/plans/exam-30nov.md):
    runs/final-exam-<r>-1/fresh_scores.json   the counted test emails (scripts/fresh_scores.py --final)
    runs/final-exam-<r>-1/log.jsonl            corrections = feedback rows with accepted false
    <company weights>/eval-exam/prequential.summary.json   R7 (scripts/sw_eval.py)
and the same for the check world (final-check-*, eval-check). Writes results/exam/SUMMARY.md and
results/exam/table.json (results/exam/scores.json is the one of fresh_scores.py). A run that is missing or not finished is written as "did not run" or "not finished",
never as 0. "Right" = hard emails right + safe emails not broken, of all counted emails (as in
results/final-night/SUMMARY.md)."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
COMPANY = "runs/final-night/company-norep-yesno"
SYSTEMS = [  # (name, what, run id part); R6 and R9 (guessed notes) are left out (results/final-night/SUMMARY.md)
    ("R1", "day 0, no learning", "r1"),
    ("R2", "stated notes", "r2"),
    ("R3", "weights on corrections, replay", "r3"),
    ("R4", "stated notes + R3's weights", "r4"),
    ("R5", "weights on corrections, no replay", "r5"),
    ("R7", "company weights (40 desks, decisions only)", None),
    ("R8", "stated notes + company weights", "r8"),
]


def corrections(log: Path) -> int:
    n = 0
    for line in log.read_text().splitlines():
        if line.strip():
            row = json.loads(line)
            n += row.get("kind") == "feedback" and not row.get("accepted", True)
    return n


def fresh_row(run_dir: Path) -> dict:
    """One fresh run: right, n, hard right, hard n, safe broken, safe n, corrections; or a state."""
    f = run_dir / "fresh_scores.json"
    if not f.exists():
        return {"state": "did not run"}
    s = json.loads(f.read_text())
    st = s.get("stream") or {}
    if s.get("state") not in (None, "ok", "finished") or not st:
        return {"state": str(s.get("state") or "no scores"), "why": s.get("why", "")}
    row = {"right": st["delta_right"] + st["safe_n"] - st["safe_broken"], "n": st["n"],
           "hard_right": st["delta_right"], "hard_n": st["delta_n"],
           "safe_broken": st["safe_broken"], "safe_n": st["safe_n"],
           "corrections": corrections(run_dir / "log.jsonl")}  # fmt: skip
    if not (run_dir / "done.json").exists():
        row["state"] = "not finished"
    return row


def company_row(summary: Path) -> dict:
    if not summary.exists():
        return {"state": "did not run"}
    t = json.loads(summary.read_text())["total"]
    return {"right": t["delta_right"] + t["safe_n"] - t["safe_broken"], "n": t["delta_n"] + t["safe_n"],
            "hard_right": t["delta_right"], "hard_n": t["delta_n"], "safe_broken": t["safe_broken"],
            "safe_n": t["safe_n"], "corrections": t["corrections"]}  # fmt: skip


def table(repo: Path, world: str) -> dict[str, dict]:
    """world: 'exam' or 'check'. System name -> row."""
    out = {}
    for name, _what, rid in SYSTEMS:
        if rid is None:
            out[name] = company_row(repo / COMPANY / f"eval-{world}" / "prequential.summary.json")
        else:
            out[name] = fresh_row(repo / "runs" / f"final-{world}-{rid}-1")
    return out


def pct(row: dict) -> float | None:
    return 100 * row["right"] / row["n"] if "right" in row and row["n"] else None


def guesses(rows: dict[str, dict]) -> list[tuple[str, str]]:
    """The guesses of docs/plans/exam-30nov.md, section 3, checked on the exam rows. (guess, verdict)."""
    p = {k: pct(r) for k, r in rows.items()}
    c = {k: r.get("corrections") for k, r in rows.items()}

    def check(need: list[str], test) -> str:
        if any(p[k] is None for k in need):
            return "cannot check: " + ", ".join(k for k in need if p[k] is None) + " did not run"
        return "held" if test() else "did not hold"

    ran = [k for k in p if p[k] is not None]
    return [
        ("G1. R2 has the most right of all systems (ties count as held).",
         check(["R2"], lambda: all(p["R2"] >= p[k] for k in ran))),
        ("G2. R2 gets at least 96.0% right.", check(["R2"], lambda: p["R2"] >= 96.0)),
        ("G3. R5 has the fewest right.", check(["R5"], lambda: all(p["R5"] <= p[k] for k in ran))),
        ("G4. R7 needs fewer corrections than R3.", check(["R7", "R3"], lambda: c["R7"] < c["R3"])),
        ("G5. R8 needs more corrections than R2.", check(["R8", "R2"], lambda: c["R8"] > c["R2"])),
        ("G6. R3 and R7 each have more right than R1.",
         check(["R1", "R3", "R7"], lambda: p["R3"] > p["R1"] and p["R7"] > p["R1"])),
    ]  # fmt: skip


def cell(row: dict) -> tuple[str, str]:
    if "right" not in row:
        return row.get("state", "did not run"), ""
    mark = " (not finished)" if row.get("state") == "not finished" else ""
    few = " (n<20: too few to trust)" if row["n"] < 20 else ""
    text = (f"{row['right']}/{row['n']} = {pct(row):.1f}% (hard {row['hard_right']}/{row['hard_n']}, "
            f"safe broken {row['safe_broken']}/{row['safe_n']}){mark}{few}")  # fmt: skip
    return text, str(row["corrections"])


def render(exam: dict, check: dict, made: str) -> str:
    lines = [
        "# The exam world: results",
        "",
        f"Made {made} by `scripts/exam_summary.py`. Plan with the guesses, committed before the exam world was",
        "opened: `docs/plans/exam-30nov.md`. Log of every step: `runs/exam-night/PROGRESS.md`. Every opening of the",
        "exam world: `runs/exam_opens.log`. All data synthetic. One run per system. The systems are the ones of the",
        "check world, unchanged; nothing was tuned on the exam world.",
        "",
        '"Right" = hard requests right + safe requests not broken, of all counted requests. "Corr." = how often the',
        "operator had to name another ship. Check world numbers: `results/final-night/SUMMARY.md`.",
        "",
        "| System | Exam world (ext-seed3): right | Corr. | Check world (ext-seed2): right | Corr. |",
        "|---|---|---|---|---|",
    ]
    for name, what, _ in SYSTEMS:
        e, ec = cell(exam[name])
        k, kc = cell(check[name])
        lines.append(f"| {name} {what} | {e} | {ec} | {k} | {kc} |")
    lines += ["", "## The guesses, checked", ""]
    lines += [f"- {g} **{v}**" for g, v in guesses(exam)]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", type=Path, default=REPO)
    ap.add_argument("--out", type=Path, default=None, help="default: <repo>/results/exam")
    a = ap.parse_args(argv)
    out = a.out or a.repo / "results" / "exam"
    exam, check = table(a.repo, "exam"), table(a.repo, "check")
    made = datetime.now().strftime("%d %b %Y, %H:%M")
    out.mkdir(parents=True, exist_ok=True)
    (out / "SUMMARY.md").write_text(render(exam, check, made))
    (out / "table.json").write_text(json.dumps({"made": made, "exam": exam, "check": check}, indent=1) + "\n")
    print(f"exam_summary: wrote {out / 'SUMMARY.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
