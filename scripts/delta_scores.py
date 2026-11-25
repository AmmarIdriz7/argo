"""Delta score and safe score for every finished run of one world (docs/plans/delta-plan.md). No model; eval side.

    PYTHONPATH=src .venv/bin/python scripts/delta_scores.py                       # every finished ext1-* run
    PYTHONPATH=src .venv/bin/python scripts/delta_scores.py --runs ext1-b3-full ext1-v2r-full

Delta = the emails where the calculator's first ship is wrong (argo.eval.delta). For each run and the two score
groups of the slides (stream = all test emails, change@own = just after a change): all, delta and safe, each with
n and a 95% range, and the paired difference against a reference run (default: the trained model, ext1-v2r-full)
on the same delta and safe emails. On the stream the delta is also split by the rule that decides it (the causes
of scripts/error_analysis.py). Writes results/delta_scores_<prefix>.json and .md.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(1, str(REPO / "scripts"))

from error_analysis import SHORT, cause, new_ship_ids  # noqa: E402

from argo.eval import metrics  # noqa: E402
from argo.eval.delta import delta_safe, in_delta, paired  # noqa: E402

GROUPS = ("stream", "change@own")


def finished_runs(prefix: str) -> list[str]:
    return sorted(p.name for p in (REPO / "runs").glob(f"{prefix}-*") if (p / "done.json").exists()
                  and not p.name.endswith("-smoke"))  # fmt: skip


def kinds(rows: list[dict], key, course) -> dict[str, dict]:
    """Delta rows of one run by the rule that decides them: right / n per kind."""
    new = new_ship_ids(course)
    out: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in rows:
        if not in_delta(r, key):
            continue
        rid = r["request_id"]
        lab = course._lab[getattr(course, "hidden_id", lambda x: x)(rid)]
        k = SHORT.get(cause(lab, key[rid].correct, new), "other")
        out[k][0] += r["choice"] == key[rid].correct
        out[k][1] += 1
    return {k: {"right": v[0], "n": v[1]} for k, v in sorted(out.items(), key=lambda kv: -kv[1][1])}


def score(run_ids: list[str], reference: str | None, seed: int = 1) -> dict:
    loaded = {rid: metrics.read_run(REPO / "runs" / rid) for rid in run_ids}
    first_cfg = next(iter(loaded.values()))[0]
    course = metrics.course_for_run(first_cfg)
    ids = [r["request_id"] for _, rows in loaded.values() for r in metrics.decisions(rows)]
    key = metrics.answer_key(course, ids)
    ref_rows = metrics.decisions(loaded[reference][1]) if reference in loaded else None
    out = {"world": course.manifest.get("version"), "reference": reference, "runs": {}}
    for rid, (cfg, rows) in loaded.items():
        if cfg.get("data_version") != first_cfg.get("data_version"):
            raise SystemExit(f"{rid} is on another world ({cfg.get('data_version')}): one world per call")
        dec = metrics.decisions(rows)
        res = {"system": cfg.get("system"), "groups": {}}
        for g in GROUPS:
            rs = metrics.rows_of(dec, g)
            if not rs:
                continue
            res["groups"][g] = delta_safe(rs, key, seed)
            if ref_rows is not None and rid != reference:
                res["groups"][g]["vs_reference"] = paired(rs, metrics.rows_of(ref_rows, g), key, seed)
        res["stream_delta_by_kind"] = kinds(metrics.rows_of(dec, "stream"), key, course)
        out["runs"][rid] = res
    return out


def cell(p: dict) -> str:
    if not p or p["n"] == 0:
        return "-"
    mark = " ⚠" if p["too_few"] else ""
    return f"{p['pct']} ({p['right']}/{p['n']}){mark}"


def diff(p: dict | None) -> str:
    if not p or p.get("diff") is None:
        return "-"
    return f"{p['diff']:+.1f} ({p['range'][0]:+.1f} to {p['range'][1]:+.1f})"


def markdown(res: dict) -> str:
    ref = res["reference"]
    lines = [f"# Delta score and safe score, world {res['world']}", "",
             "Written by `scripts/delta_scores.py`. Delta = the emails where the calculator's first ship is wrong "
             "(calculator = 0 there). Safe = the other emails (calculator = 100 there). In brackets: right / n. "
             f"\"vs {ref}\": paired difference in points on the same emails, with a 95% range. ⚠ = n below 20.", ""]  # fmt: skip
    for g in GROUPS:
        name = "all test emails (stream)" if g == "stream" else "just after a change (change exams, round own)"
        lines += [f"## {name}", "", f"| Run | System | All | Delta | Safe | Delta vs {ref} | Safe vs {ref} |",
                  "|---|---|---:|---:|---:|---:|---:|"]  # fmt: skip
        for rid, r in res["runs"].items():
            gr = r["groups"].get(g)
            if not gr:
                continue
            vs = gr.get("vs_reference", {})
            lines.append(f"| `{rid}` | {r['system']} | {cell(gr['all'])} | {cell(gr['delta'])} | {cell(gr['safe'])} "
                         f"| {diff(vs.get('delta'))} | {diff(vs.get('safe'))} |")  # fmt: skip
        lines.append("")
    kinds_all = sorted({k for r in res["runs"].values() for k in r["stream_delta_by_kind"]})
    lines += ["## Stream delta by the rule that decides it (right / n)", "",
              "| Run | " + " | ".join(kinds_all) + " |", "|---|" + "---:|" * len(kinds_all)]  # fmt: skip
    for rid, r in res["runs"].items():
        by = r["stream_delta_by_kind"]
        lines.append(f"| `{rid}` | " + " | ".join(f"{by[k]['right']}/{by[k]['n']}" if k in by else "-"
                                                 for k in kinds_all) + " |")  # fmt: skip
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prefix", default="ext1", help="run id prefix of one world (ext1, seed2)")
    ap.add_argument("--runs", nargs="*", default=None, help="run ids (default: every finished <prefix>-* run)")
    ap.add_argument("--reference", default=None, help="paired reference run (default: <prefix>-v2r-full)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    runs = a.runs or finished_runs(a.prefix)
    reference = a.reference or f"{a.prefix}-v2r-full"
    if not runs:
        raise SystemExit(f"no finished runs with prefix {a.prefix}")
    res = score(runs, reference if reference in runs else None)
    out = Path(a.out) if a.out else REPO / "results" / f"delta_scores_{a.prefix}.json"
    out.write_text(json.dumps(res, indent=1))
    out.with_suffix(".md").write_text(markdown(res))
    print(f"wrote {out.relative_to(REPO)} and {out.with_suffix('.md').relative_to(REPO)} ({len(runs)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
