"""The test emails of one world for the R7 email test (scripts/sw_eval.py --mails), like look_mails.jsonl of
scripts/sw_build.py, but for any world that is not sealed. No model. Eval side: reads the answer key.

    PYTHONPATH=src .venv/bin/python scripts/final_mails.py --world ext-seed2 --out runs/final-night/cases

The sealed exam world is refused here, unless --final is given (only for the exam runs, docs/plans/exam-30nov.md;
every opening goes to runs/exam_opens.log)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from argo.config import REPO
from argo.eval import streamwatch as S

sys.path.insert(0, str(REPO / "scripts"))
from sw_build import STREAM_LABELS, WORLDS, check_events, look_meta  # noqa: E402

from argo.eval import watch as W  # noqa: E402
from argo.sim.course import FINAL_ENV, Course  # noqa: E402

SEALED = ("ext-seed3",)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--world", required=True)
    ap.add_argument("--out", type=Path, default=REPO / "runs" / "final-night" / "cases")
    ap.add_argument("--final", action="store_true", help="allow the sealed exam world (only for the exam runs)")
    a = ap.parse_args(argv)
    if a.final:
        os.environ[FINAL_ENV] = "1"
    elif a.world in SEALED:
        print(f"final_mails: {a.world} is sealed. Stopped.", file=sys.stderr)
        return 2
    world = WORLDS / a.world
    check_events(world)
    course, labels = Course.from_world(world), W.read_labels(world, STREAM_LABELS)
    mails = [S.mail_row(a.world, req, labels[course.hidden_id(req.request_id)], **look_meta(course, req.request_id))
             for req in course.requests("stream")]  # fmt: skip
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / f"{a.world}_mails.jsonl"
    S.write_rows(path, mails)
    counted = [m for m in mails if m["counted"]]
    calc = S.mail_scores([m | {"choice": m["calculator"]} for m in mails])
    print(f"final_mails: {path}: {len(mails)} emails, {len(counted)} counted; the calculator: {json.dumps(calc)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
