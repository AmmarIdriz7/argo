"""Stream-watch: tests the weekly adapters of one run (docs/plans/stream-watch.md, section 5). Run it through
the guard:

    .venv/bin/python scripts/guard.py --name sw-A-replay-eval --lock runs/stream-watch/model.lock -- \
        .venv/bin/python scripts/sw_eval.py --run A-replay --dir runs/stream-watch/A-replay

Three tests. The adapter "after week N" is <dir>/weekNN/adapter (week00 is the base).
  1. Whole emails of the look world, week by week: the emails of week N are answered by the adapter after week
     N-1 (<out>/prequential/weekNN.answers.jsonl). For each email every ship of the table is asked in the
     calculator's order, the first "yes" wins, else "no ship". With --all-mails-weeks, an adapter also answers
     all 331 emails (<out>/all_mails/weekNN.answers.jsonl): week 0 gives the frozen baseline.
  2. The fixed cases of the test weeks (<out>/weekNN/stream_test.*), for every adapter in --stream-weeks.
  3. The old emails' test of the watching night (<out>/weekNN/history_test.*), for the adapters in --history-weeks.

How an answer is read, as in the watching night: P(yes), " yes" against " no" right after "Answer:"; the answer is
no below 0.5. Then the reason word: the next token after "Answer: no," among the reason words.
The base model is loaded once; the weekly adapters are swapped in (they have the same LoRA shape). A file that
exists is skipped, so a stopped test can go on.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from argo.config import REPO
from argo.eval import streamwatch as S
from argo.eval import watch as W

MODEL = "mlx-community/Qwen2.5-3B-Instruct-4bit"
VARIANT = "W"
CASES = REPO / "runs" / "stream-watch" / "cases"


def progress(path: Path | None, line: str) -> None:
    stamp = time.strftime("%H:%M")
    print(f"{stamp} {line}", flush=True)
    if path:
        with Path(path).open("a") as f:
            f.write(f"- {stamp} {line}\n")


def weeks_arg(spec: str, last: int) -> list[int]:
    """ "all", "" (none) or "0,4,8" -> the list of weeks."""
    if spec == "all":
        return list(range(last + 1))
    return sorted({int(x) for x in spec.split(",") if x.strip()})


def run_cases(model, cases: list[W.Case], out_stem: Path, summarize, variant: str = VARIANT) -> dict | None:
    """Answer a case set with the current adapter, unless its summary is there already."""
    summary_file = out_stem.with_suffix(".summary.json")
    if summary_file.exists():
        return None
    t0 = time.time()
    ordered = sorted(cases, key=lambda c: (c.request_id, c.world, c.vessel_id))  # same request in a row: shared prefix
    rows = [S.answer_case(model, c, variant) for c in ordered]
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    S.write_rows(out_stem.with_suffix(".answers.jsonl"), rows)
    summary = summarize(rows) | {"n_cases": len(rows), "seconds": round(time.time() - t0, 1), "finished": W.now()}
    summary_file.write_text(json.dumps(summary, indent=1) + "\n")
    return summary


def stream_summary(rows: list[dict]) -> dict:
    return {"groups": S.group_scores(rows)}


def run_mails(model, mails: list[dict], out_file: Path, variant: str = VARIANT) -> dict:
    rows = [S.answer_mail(model, m, variant) for m in mails]
    out_file.parent.mkdir(parents=True, exist_ok=True)
    S.write_rows(out_file, rows)
    return S.mail_scores(rows)


def short(scores: dict) -> str:
    kinds = ", ".join(f"{k} {v['right']}/{v['n']}" for k, v in scores["by_kind"].items())
    return (f"delta {scores['delta_right']}/{scores['delta_n']}, safe broken {scores['safe_broken']}/"
            f"{scores['safe_n']}, corrections {scores['corrections']}/{scores['asked']} ({kinds})")  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--dir", type=Path, required=True, help="the run folder with weekNN/adapter")
    ap.add_argument("--out", type=Path, default=None, help="default: <dir>/eval")
    ap.add_argument("--weeks", type=int, default=S.WEEKS)
    ap.add_argument("--mails", type=Path, default=CASES / "look_mails.jsonl")
    ap.add_argument("--stream-test", type=Path, default=CASES / "stream_test.jsonl")
    ap.add_argument("--history-test", type=Path, default=REPO / "runs" / "watch-night" / "cases" / "test.jsonl")
    ap.add_argument("--stream-weeks", default="all", help='adapters that answer the fixed cases: "all" or "0,4,8"')
    ap.add_argument("--history-weeks", default="0,4,8", help="adapters that answer the old emails' test")
    ap.add_argument("--all-mails-weeks", default="8", help="adapters that answer all emails of the look world")
    ap.add_argument("--no-prequential", action="store_true")
    ap.add_argument("--variant", default=VARIANT, choices=["W", "yesno"], help="the prompt variant the run was trained with")
    ap.add_argument("--progress", type=Path, default=REPO / "runs" / "stream-watch" / "PROGRESS.md")
    a = ap.parse_args(argv)
    out = a.out or a.dir / "eval"

    from argo.models.mlx_safe import apply_limits

    apply_limits()
    from argo.fresh.questions import MlxScoreModel
    from argo.models.brain import free_model, has_adapter

    mails = S.read_rows(a.mails)
    stream_test = W.read_cases(a.stream_test)
    history_test = W.read_cases(a.history_test)
    stream_weeks = weeks_arg(a.stream_weeks, a.weeks)
    history_weeks = weeks_arg(a.history_weeks, a.weeks)
    all_weeks = weeks_arg(a.all_mails_weeks, a.weeks)

    model = None
    t0 = time.time()
    try:
        for wk in range(a.weeks + 1):
            adapter = a.dir / f"week{wk:02d}" / "adapter"
            if not has_adapter(adapter):
                continue
            here = out / f"week{wk:02d}"
            next_mails = out / "prequential" / f"week{wk + 1:02d}.answers.jsonl"
            all_mails = out / "all_mails" / f"week{wk:02d}.answers.jsonl"
            jobs = []  # what this adapter still has to answer
            if not a.no_prequential and wk < a.weeks and not next_mails.exists():
                jobs.append("next week's emails")
            if wk in all_weeks and not all_mails.exists():
                jobs.append("all emails")
            if wk in stream_weeks and not (here / "stream_test.summary.json").exists():
                jobs.append("test-week cases")
            if wk in history_weeks and not (here / "history_test.summary.json").exists():
                jobs.append("old emails' test")
            if not jobs:
                continue
            if model is None:
                model = MlxScoreModel(MODEL, str(adapter), reuse_prefix=True)
            else:
                model.ranker.load_adapter_weights(adapter)
                model.adapter_path = str(adapter)
            for name in jobs:
                t1 = time.time()
                line = ""
                if name == "next week's emails":
                    result = run_mails(model, [m for m in mails if m["week"] == wk + 1], next_mails, a.variant)
                    line = f". Week {wk + 1}: {short(result)}"
                elif name == "all emails":
                    line = f". {short(run_mails(model, mails, all_mails, a.variant))}"
                elif name == "test-week cases":
                    run_cases(model, stream_test, here / "stream_test", stream_summary, a.variant)
                else:
                    result = run_cases(model, history_test, here / "history_test", W.summarize, a.variant)
                    if result and result.get("balanced") is not None:
                        line = f". Balanced {100 * result['balanced']:.1f}%"
                progress(a.progress, f"{a.run}, adapter after week {wk}, {name}: done in {time.time() - t1:.0f} s{line}")
    finally:
        if model is not None:
            model.close()
            del model
            free_model()

    files = sorted((out / "prequential").glob("week*.answers.jsonl")) if (out / "prequential").exists() else []
    if len(files) == a.weeks:
        rows = [r for f in files for r in S.read_rows(f)]
        total = S.mail_scores(rows)
        per_week = {str(wk): S.mail_scores([r for r in rows if r["week"] == wk]) for wk in range(1, a.weeks + 1)}
        (out / "prequential.summary.json").write_text(json.dumps({"run": a.run, "total": total, "weeks": per_week,
                                                                  "finished": W.now()}, indent=1) + "\n")  # fmt: skip
        progress(a.progress, f"**{a.run}, the look world's 8 weeks, each week answered by last week's adapter:** "
                             f"{short(total)}")  # fmt: skip
    (out / "eval_done.json").write_text(json.dumps({"run": a.run, "seconds": round(time.time() - t0, 1),
                                                    "finished": W.now()}, indent=1) + "\n")  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
