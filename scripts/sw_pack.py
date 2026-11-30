"""Stream-watch: packs the hand-over folder for the team as one zip file. No model.

    .venv/bin/python scripts/sw_pack.py [--out /path/to/argo-stream-watch-for-ammar.zip] [--suite "…"]

What goes in:

    START_HERE.md         results/stream-watch/START_HERE.md, with the table of the runs and the state filled in
    AI_USE_LOG_LINES.md   the lines this checkout added to docs/AI_USE_LOG.md (from `git diff`)
    repo/…                the new files at their paths in the repo: the code, the plan, the results and the run
                          records of runs/stream-watch/

What stays out: every model weight (*.safetensors), the lock file, and the trainer's copy of its training data
(work/data/). In the run records and results the path of this checkout is written as <repo> and the home folder as
~, so the records do not carry the name of the machine's user. Nothing else is changed. The code is copied as it is.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

from argo.config import REPO

TOP = "argo-stream-watch-for-ammar"
RES = REPO / "results" / "stream-watch"
RUNS_DIR = REPO / "runs" / "stream-watch"
CODE = ("src/argo/eval/streamwatch.py", "tests/test_streamwatch.py", "tests/test_sw_pack.py", "tests/test_sw_counts.py",
        "docs/plans/stream-watch.md")  # fmt: skip
CODE_GLOBS = ("scripts/sw_*.py", "scripts/sw_queue_*.sh")
ROWS = (
    ("frozen", "the base, no training in the 8 weeks"),
    ("D1-replay", "1 desk, replay"),
    ("D1-norep", "1 desk, no replay"),
    ("D1-replay-bc", "1 desk, replay, Adam optimizer with bias correction"),
    ("D1-norep-bc", "1 desk, no replay, Adam optimizer with bias correction"),
    ("A10-replay", "10 desks, replay"),
    ("A-replay", "40 desks, replay"),
    ("A-replay-s1", "40 desks, replay, second seed"),
    ("A-norep", "40 desks, no replay"),
    ("A-norep-s1", "40 desks, no replay, second seed"),
    ("C-replay", "20 desks, the mistakes come first, replay"),
    ("C-norep", "20 desks, the mistakes come first, no replay"),
    ("frozen-yesno", "the yes/no base (no reason word), no training in the 8 weeks"),
    ("A-norep-yesno", "40 desks, no replay, yes/no answers only"),
    ("A-replay-yesno", "40 desks, replay, yes/no answers only"),
)
MAIN_NIGHT = (
    ("fresh-r2-ext1-1", "main night R2: notes"),
    ("fresh-r3-ext1-1", "main night R3: weights with replay"),
    ("fresh-r5-ext1-1", "main night R5: weights, no replay"),
    ("fresh-r1-ext1-1", "main night R1: frozen"),
)
# steps of the queues that may still be running when the folder is packed: (marker in done/, what it is)
LATE = (
    ("ages-eval", "the ship-age test"),
    ("A-replay-s1-eval-quick", "A-replay with a second seed"),
    ("A-replay-yesno-eval-quick", "the 40-desk run with replay and yes/no answers only"),
    ("ages-probe-far", "the second age probe (ages that no training case shows)"),
)
LONG_TESTS = ("A-replay-s1-eval-full", "A-norep-s1-eval-full", "A10-replay-eval-full", "A-norep-yesno-eval-full",
              "A-replay-yesno-eval-full")  # fmt: skip


def runs_table(summary: dict) -> tuple[str, int]:
    """The table of START_HERE.md, from results/stream-watch/summary.json. Returns the text and the number of
    stream-watch runs in it."""
    lines = ["| Run | What | Hard emails right (of 91) | Safe emails broken (of 231) | Corrections (of 268) | Old emails' test after week 8 |",
             "|---|---|---|---|---|---|"]  # fmt: skip
    n = 0
    for run, what in ROWS:
        row = summary.get("mails", {}).get(run)
        if not row:
            continue
        n += 1
        t = row["total"]
        hist = summary.get("history", {}).get(run, {})
        last = hist.get("8") or hist.get("0")
        old = f"{last['balanced'] * 100:.1f}%" if last else "–"
        lines.append(f"| **{run}** | {what} | {t['delta_right']} | {t['safe_broken']} | {t['corrections']} | {old} |")
    for rid, what in MAIN_NIGHT:
        r = summary.get("main_night", {}).get(rid)
        if r:
            lines.append(f"| {what} | another system | {r['delta_right']} | {r['safe_broken']} | {r['corrections']} | – |")
    return "\n".join(lines), n


def state_text(n_runs: int, done: set[str], now: datetime) -> str:
    late = [what for marker, what in LATE if marker not in done]
    if any(m not in done for m in LONG_TESTS):
        late.append("the long test (the cases per rule, for every weekly adapter) of the extra runs")
    text = (f"**State of this package.** Packed on {now.strftime('%d %b %Y, %H:%M')} (the clock of the second Mac). "
            f"{n_runs} runs on the test weeks are done and in the table below.")  # fmt: skip
    if late:
        text += (" Still running or queued when this was packed: " + "; ".join(late) + ". When they are done, a "
                 "newer package replaces this one.")  # fmt: skip
    else:
        text += " Every planned step is done."
    return text


def log_lines() -> str:
    """The lines this checkout added to docs/AI_USE_LOG.md."""
    try:
        diff = subprocess.run(["git", "diff", "--unified=0", "--", "docs/AI_USE_LOG.md"], cwd=REPO, text=True,
                              capture_output=True, check=True).stdout  # fmt: skip
    except (OSError, subprocess.CalledProcessError):
        return ""
    return "\n".join(line[1:] for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++"))


def start_here(summary: dict, done: set[str], now: datetime, suite: str) -> str:
    text = (RES / "START_HERE.md").read_text()
    table, n = runs_table(summary)
    text = text.replace("<!-- TABLE -->", table).replace("<!-- STATE -->", state_text(n, done, now))
    return text.replace("<!-- SUITE -->\n", f"- {suite}\n" if suite else "")


def record_files() -> list[Path]:
    out = []
    for p in sorted(RUNS_DIR.rglob("*")):
        if not p.is_file() or p.suffix == ".safetensors" or p.name == "model.lock":
            continue
        rel = p.relative_to(RUNS_DIR).parts
        if "data" in rel and "work" in rel:  # the trainer's own copy of its training data
            continue
        out.append(p)
    return out


def clean(data: bytes) -> bytes:
    """A run record without the machine's paths."""
    return data.replace(str(REPO).encode(), b"<repo>").replace(str(Path.home()).encode(), b"~")


def add(zf: zipfile.ZipFile, name: str, data: bytes, mtime: float, mode: int = 0o644) -> None:
    info = zipfile.ZipInfo(f"{TOP}/{name}", date_time=time.localtime(mtime)[:6])
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (0o100000 | mode) << 16
    zf.writestr(info, data, compresslevel=9)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=REPO.parent / f"{TOP}.zip")
    ap.add_argument("--suite", default="", help="one line for START_HERE.md: how the repo's whole test suite went")
    a = ap.parse_args(argv)
    summary = json.loads((RES / "summary.json").read_text())
    done = {p.name for p in (RUNS_DIR / "done").iterdir()} if (RUNS_DIR / "done").exists() else set()
    now = datetime.now()
    cover = start_here(summary, done, now, a.suite).encode()
    code = [REPO / c for c in CODE] + [p for g in CODE_GLOBS for p in sorted(REPO.glob(g))]
    results = [p for p in sorted(RES.iterdir()) if p.is_file() and p.name != "START_HERE.md"]
    records = record_files()
    home = str(Path.home()).encode()
    for p in code:  # the code is copied as it is, so it must not name this machine
        if home in p.read_bytes():
            print(f"sw_pack: {p.relative_to(REPO)} names the home folder; not packed", file=sys.stderr)
            return 1
    tmp = a.out.with_suffix(".zip.part")
    with zipfile.ZipFile(tmp, "w") as zf:
        stamp = now.timestamp()
        add(zf, "START_HERE.md", cover, stamp)
        add(zf, "repo/results/stream-watch/START_HERE.md", cover, stamp)
        lines = log_lines()
        if lines:
            add(zf, "AI_USE_LOG_LINES.md", ("# Lines for `docs/AI_USE_LOG.md`\n\nThat checkout added these lines "
                "at the end of the file. They are not in the repo.\n\n" + lines + "\n").encode(), stamp)  # fmt: skip
        for p in code:
            add(zf, f"repo/{p.relative_to(REPO)}", p.read_bytes(), p.stat().st_mtime, 0o755 if p.suffix == ".sh" else 0o644)
        for p in results + records:
            add(zf, f"repo/{p.relative_to(REPO)}", clean(p.read_bytes()), p.stat().st_mtime)
    tmp.replace(a.out)
    raw = sum(p.stat().st_size for p in code + results + records)
    print(f"sw_pack: {a.out} ({a.out.stat().st_size / 1e6:.1f} MB): {len(code)} code and plan files, {len(results)} "
          f"result files, {len(records)} run records ({raw / 1e6:.1f} MB before packing), no weights")  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
