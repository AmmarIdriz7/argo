"""Extra analyses the paper cites, recomputed from the run files (re-grade 22 Nov, point 4). No model; eval side only.

    PYTHONPATH=src .venv/bin/python scripts/extra_analyses.py
    PYTHONPATH=src .venv/bin/python scripts/extra_analyses.py --worlds ext1 seed2 --runs-dir runs --out x.json

Reads, for every world prefix (ext1 = data/worlds/ext-1, seed2 = data/worlds/ext-seed2), the runs
`runs/<prefix>-<suffix>` named in SYSTEMS: their log.jsonl, scores.json and config.json, plus the hidden labels of the
world (through argo.sim.course.Course, via argo.eval.metrics.answer_key). A run without done.json or scores.json is
skipped and listed under `skipped` (it may still be running; its folder is not read). So the same script also covers
runs/seed2-v4b-*-r-full once they exist.

What it computes (all top-1 values in percent, differences in points, n always stored):

    backward_transfer   per change exam: round `end` minus round `own` top-1, on decides and on clean controls
                        (paper Table C5); recomputed from log.jsonl and checked against scores.json
    parana_split        Parana decides emails by answer type: right "no ship" answers among the decline emails, and
                        right ships among the emails where another ship is right, per round
    line_by_week        per split and week: how often the first choice is table line A / line B, how many right, and
                        which line the right answer is on (non-automatic emails only)
    alarm               the label-free alarm (argo.eval.metrics.alarm) recomputed from the feedback rows
    moves               V4c-move: notes checked and moved to the brain, by note type (log `train` rows, `moves`)
    training_examples   training examples summed over the log `train` rows
    same_choices        two runs: identical first choices on the old-skills exam (same email, same week)
    paired              paired bootstrap (argo.eval.metrics.paired_bootstrap, seed 1) for the pairs in PAIRS, on
                        stream, weekly, change@own, change@end, retention@<week> and parana@<round> (Parana decides)

`numbers` is the flat list the paper points to: each number with its value, n, source files, a short definition,
where the paper or docs/STATUS_EXT.md cites it (`cited`), and whether the value equals the cited one (`matches`).
Writes results/extra_analyses.json.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from argo.eval import metrics  # noqa: E402
from argo.schemas import NO_SHIP  # noqa: E402

WORLDS = {"ext1": "ext-1", "seed2": "ext-seed2"}
SYSTEMS = {  # paper name -> run id suffix (run id = <world prefix>-<suffix>)
    "B1": "b1-full",
    "B3": "b3-full",
    "B4": "b4-full",
    "V1": "v1-full",
    "V2-r": "v2r-full",
    "V2-r shuffled": "v2r-shuffled-full",
    "V3-r": "v3r-full",
    "V3-filter-r": "v3-filter-r-full",
    "V4a-r": "v4a-r-full",
    "V4a-filter-r": "v4a-filter-r-full",
    "V4b replay": "v4b-replay-r-full",
    "V4b no replay": "v4b-noreplay-r-full",
    "V4c-r": "v4c-r-full",
    "V4c-move-r": "v4c-move-r-full",
}
PAIRS = [  # docs/STATUS_EXT.md section 4 (both worlds; a pair with a missing run is skipped)
    ("V2-r", "B3"), ("V2-r", "V1"), ("V2-r", "V2-r shuffled"), ("V4a-r", "V2-r"), ("V4a-r", "B3"), ("V3-r", "B3"),
    ("V4c-r", "V4a-r"), ("V4c-r", "B3"), ("V4c-r", "V2-r"), ("V4c-move-r", "V4c-r"), ("V4b replay", "V4b no replay"),
    ("V4b replay", "B3"), ("V4b no replay", "B3"), ("V4b replay", "V2-r"), ("V4b no replay", "V2-r"),
    ("V4a-filter-r", "B3"), ("V4a-filter-r", "B4"), ("V3-filter-r", "B3"), ("V4a-filter-r", "V3-filter-r"),
]  # fmt: skip
PARANA = "parana_no_scrubber"
SPLITS = ("stream", "weekly", "change")


@dataclass
class Run:
    name: str
    run_id: str
    dir: Path
    cfg: dict
    rows: list[dict]
    dec: list[dict]
    key: dict
    scores: dict

    def sources(self, *files: str) -> list[str]:
        return [rel(self.dir / f) for f in files]


def rel(p: Path) -> str:
    p = Path(p).resolve()
    return str(p.relative_to(REPO)) if p.is_relative_to(REPO) else str(p)


def round_half_up(x: float) -> int:
    """Whole points as printed in the paper (half away from zero, not Python's half to even)."""
    return int(math.copysign(math.floor(abs(x) + 0.5), x))


# ---------------------------------------------------------------- loading


def load_runs(runs_dir: Path, prefix: str, systems: dict[str, str] = SYSTEMS) -> tuple[dict[str, Run], list[dict]]:
    """The finished runs of one world prefix, by paper name, and the skipped ones with a reason."""
    runs, skipped = {}, []
    for name, suffix in systems.items():
        d = runs_dir / f"{prefix}-{suffix}"
        missing = [f for f in ("done.json", "scores.json", "log.jsonl", "config.json") if not (d / f).exists()]
        if missing:
            why = "no folder" if not d.exists() else f"missing {', '.join(missing)} (not finished, not read)"
            skipped.append({"system": name, "run_id": d.name, "reason": why})
            continue
        cfg, rows = metrics.read_run(d)
        course = metrics.course_for_run(cfg)
        dec = metrics.decisions(rows)
        key = metrics.answer_key(course, [r["request_id"] for r in dec])
        scores = json.loads((d / "scores.json").read_text())
        runs[name] = Run(name, d.name, d, cfg, rows, dec, key, scores)
    return runs, skipped


# ---------------------------------------------------------------- one run


def backward_transfer(run: Run) -> dict:
    """Per change with both rounds: top-1 at `own` and `end`, and end minus own, on decides and clean controls."""
    ex = metrics.change_exam_scores(run.dec, run.key)
    stored = run.scores.get("change_exams", {}).get("changes", {})
    out = {}
    for change, v in ex.get("changes", {}).items():
        rd = v["rounds"]
        if "own" not in rd or "end" not in rd:
            continue
        cell = {}
        for kind in ("decides", "control_clean"):
            own, end = rd["own"][kind], rd["end"][kind]
            s = stored.get(change, {}).get("rounds", {})
            same = all(s.get(r, {}).get(kind, {}).get("top1") == rd[r][kind]["top1"] for r in ("own", "end"))
            # from the counts, not from the rounded percentages (97.1 -> 67.6 is -29.4 points, not -29.5)
            diff = (round(100 * (end["right"] / end["n"] - own["right"] / own["n"]), 1)
                    if own["n"] and end["n"] else None)  # fmt: skip
            cell[kind] = {"own": own["top1"], "end": end["top1"], "n_own": own["n"], "n_end": end["n"],
                          "right_own": own["right"], "right_end": end["right"], "diff": diff,
                          "diff_whole": None if diff is None else round_half_up(diff),
                          "matches_scores_json": same}  # fmt: skip
        out[change] = cell
    return out


def parana_split(run: Run, change: str = PARANA) -> dict:
    """Decides emails of one change exam by answer type, per round: decline (right answer "no ship") and ship."""
    out: dict = {}
    for r in run.dec:
        k = run.key[r["request_id"]]
        if r["split"] != "change" or k.exam_change != change or k.control:
            continue
        typ = "decline" if k.correct == NO_SHIP else "ship"
        cell = out.setdefault(metrics.exam_round(r), {"decline": {"right": 0, "n": 0}, "ship": {"right": 0, "n": 0}})
        cell[typ]["n"] += 1
        cell[typ]["right"] += r["choice"] == k.correct
    return dict(sorted(out.items(), key=lambda kv: (kv[0] != "own", kv[0])))


def line_of(vid: str, table: list[str]) -> str:
    """'A', 'B', ... for a ship on the table, 'no ship', or 'off table'."""
    if vid == NO_SHIP:
        return "no ship"
    return chr(ord("A") + table.index(vid)) if vid in table else "off table"


def line_by_week(run: Run) -> dict:
    """Per split and week: all emails (n, right) and the non-automatic ones (first-choice line, right-answer line)."""
    out: dict = {}
    for split in SPLITS:
        weeks: dict = defaultdict(list)
        for r in run.dec:
            if r["split"] == split:
                weeks[r.get("week")].append(r)
        per = {}
        for w, rs in sorted(weeks.items(), key=lambda kv: (kv[0] is None, kv[0] or 0)):
            asked = [r for r in rs if not r.get("automatic")]
            per[str(w)] = {
                "n": len(rs),
                "right": sum(r["choice"] == run.key[r["request_id"]].correct for r in rs),
                "asked_n": len(asked),
                "asked_right": sum(r["choice"] == run.key[r["request_id"]].correct for r in asked),
                "choice_line": dict(Counter(line_of(r["choice"], r["table"]) for r in asked)),
                "right_answer_line": dict(Counter(line_of(run.key[r["request_id"]].correct, r["table"]) for r in asked)),
            }
        if per:
            out[split] = per
    return out


def alarm(run: Run) -> dict:
    weeks = metrics.alarm(run.rows)
    return {"weeks": weeks, "flagged": [int(w) for w, v in weeks.items() if v["flag"]],
            "matches_scores_json": weeks == run.scores.get("alarm")}  # fmt: skip


def moves(run: Run) -> dict | None:
    ms = [m for r in run.rows if r["kind"] == "train" for m in r.get("moves", [])]
    if not ms:
        return None
    moved = [m for m in ms if m["result"] == "moved to brain"]
    return {
        "checked": len(ms),
        "distinct_notes": len({m["entry"] for m in ms}),
        "moved": len(moved),
        "moved_by_type": dict(Counter(m["type"] for m in moved)),
        "not_moved_by_result": dict(Counter(f"{m['type']}: {m['result']}" for m in ms if m not in moved)),
    }


def training_examples(run: Run) -> dict | None:
    trains = [r for r in run.rows if r["kind"] == "train"]
    if not trains:
        return None
    n = sum(t["examples"] for t in trains)
    return {"examples": n, "retrains": len(trains),
            "matches_scores_json": n == run.scores.get("costs", {}).get("training_examples")}  # fmt: skip


# ---------------------------------------------------------------- two runs


def same_choices(a: Run, b: Run, split: str = "retention") -> dict:
    """Identical first choices of two runs on the same emails (same request id and week)."""
    ca = {(r["request_id"], r.get("week")): r["choice"] for r in a.dec if r["split"] == split}
    cb = {(r["request_id"], r.get("week")): r["choice"] for r in b.dec if r["split"] == split}
    common = set(ca) & set(cb)
    right = {}
    for run, ch in ((a, ca), (b, cb)):
        per: dict = defaultdict(lambda: [0, 0])
        for (rid, w), c in ch.items():
            per[str(w)][0] += c == run.key[rid].correct
            per[str(w)][1] += 1
        right[run.name] = {w: {"right": v[0], "n": v[1]} for w, v in sorted(per.items())}
    return {"same": sum(ca[c] == cb[c] for c in common), "n": len(common), "right_by_week": right}


def rows_for(run: Run, split_key: str) -> list[dict]:
    """Decision rows of a score group: stream, weekly, change@<round>, retention@<week>, parana@<round>."""
    if split_key.startswith("retention@"):
        w = int(split_key.split("@", 1)[1])
        return [r for r in run.dec if r["split"] == "retention" and r.get("week") == w]
    if split_key.startswith("parana@"):
        rd = split_key.split("@", 1)[1]
        return [r for r in metrics.rows_of(run.dec, f"change@{rd}")
                if run.key[r["request_id"]].exam_change == PARANA and not run.key[r["request_id"]].control]  # fmt: skip
    return metrics.rows_of(run.dec, split_key)


def paired(a: Run, b: Run, split_key: str) -> dict:
    return metrics.paired_bootstrap(rows_for(a, split_key), rows_for(b, split_key), a.key | b.key)


def group_keys(runs: dict[str, Run]) -> list[str]:
    keys = ["stream", "weekly"]
    if any(r["split"] == "change" for run in runs.values() for r in run.dec):
        keys += ["change@own", "change@end", "parana@own", "parana@end"]
    weeks = sorted({r.get("week") for run in runs.values() for r in run.dec if r["split"] == "retention"})
    return keys + [f"retention@{w}" for w in weeks]


# ---------------------------------------------------------------- one world


def analyse_world(runs_dir: Path, prefix: str, pairs=PAIRS, systems: dict[str, str] = SYSTEMS) -> dict:
    runs, skipped = load_runs(runs_dir, prefix, systems)
    out: dict = {
        "world": WORLDS.get(prefix, prefix),
        "runs": {n: {"run_id": r.run_id, "git_commit": r.cfg.get("git_commit"), "data_dir": r.cfg.get("data_dir")}
                 for n, r in runs.items()},
        "skipped": skipped,
        "per_run": {},
        "same_choices": {},
        "paired": {},
        "pairs_skipped": [],
    }  # fmt: skip
    for n, run in runs.items():
        one = {"backward_transfer": backward_transfer(run), "parana_split": parana_split(run),
               "line_by_week": line_by_week(run), "alarm": alarm(run)}  # fmt: skip
        for name, f in (("moves", moves), ("training_examples", training_examples)):
            if (v := f(run)) is not None:
                one[name] = v
        out["per_run"][n] = one
    keys = group_keys(runs)
    for a, b in pairs:
        if a not in runs or b not in runs:
            out["pairs_skipped"].append(f"{a} vs {b}")
            continue
        res = {}
        for k in keys:
            p = paired(runs[a], runs[b], k)
            if p["n"]:
                res[k] = p
        out["paired"][f"{a} vs {b}"] = res
    if "V4b replay" in runs and "V4b no replay" in runs:
        out["same_choices"]["V4b replay vs V4b no replay"] = same_choices(runs["V4b replay"], runs["V4b no replay"])
    out["_runs"] = runs  # removed before writing; used to build `numbers`
    return out


# ---------------------------------------------------------------- the numbers the paper cites

PAPER = "docs/writeup/PAPER_DRAFT.md"
STATUS = "docs/STATUS_EXT.md"
C5_CHANGES = ["parana_no_scrubber", "lindqvist_ships", "delta_fert_blocked", "eu_ets", "alexandria_reopens"]
C5_CITED = {  # paper Table C5: decides / clean control, whole points
    "B3": [(0, 0)] * 5,
    "V2-r": [(0, 0)] * 5,
    "V4a-r": [(-4, 9), (0, 2), (-8, 0), (-2, 0), (0, 0)],
    "V4b replay": [(-6, 0), (6, 0), (-16, 0), (0, 0), (6, 8)],
    "V4b no replay": [(-2, 21), (14, 11), (0, 19), (-28, 16), (34, 25)],
    "V4c-r": [(28, -18), (0, 2), (-2, -10), (0, -8), (0, -8)],
    "V4c-move-r": [(32, -29), (-4, 4), (-2, 0), (0, -8), (-4, -8)],
    "V4a-filter-r": [(-2, 3), (2, 2), (0, 0), (0, 0), (0, 0)],
}
PARANA_CITED = {  # paper Appendix C5 text and section 6.3: (round, system) -> (decline right/n, ship right/n)
    ("own", "B1"): ((24, 24), (0, 26)), ("end", "B1"): ((24, 24), (0, 26)),
    ("own", "V1"): ((24, 24), (0, 26)), ("end", "V1"): ((24, 24), (0, 26)),
    ("own", "B3"): ((0, 24), (0, 26)), ("end", "B3"): ((0, 24), (0, 26)),
    ("own", "V4c-r"): ((3, 24), (3, 26)), ("end", "V4c-r"): ((20, 24), (0, 26)),
    ("end", "V4c-move-r"): ((19, 24), (0, 26)),
}  # fmt: skip
PAIRED_CITED = {  # docs/STATUS_EXT.md section 4 (and the paper where it repeats them): (diff, low, high)
    "ext1": {
        ("V2-r vs B3", "change@own"): (0.0, -0.7, 0.7), ("V2-r vs B3", "change@end"): (0.2, -0.4, 1.0),
        ("V2-r vs V1", "change@own"): (38.8, 32.3, 45.2), ("V2-r vs V1", "change@end"): (48.2, 41.4, 54.6),
        ("V2-r vs V2-r shuffled", "change@own"): (3.8, 1.5, 6.2),
        ("V2-r vs V2-r shuffled", "change@end"): (4.4, 1.6, 7.2),
        ("V4a-r vs V2-r", "change@own"): (-1.0, -4.0, 2.0), ("V4a-r vs V2-r", "change@end"): (-2.2, -4.8, 0.4),
        ("V4a-r vs B3", "change@own"): (-1.0, -3.8, 1.8), ("V4a-r vs B3", "change@end"): (-2.0, -4.6, 0.6),
        ("V4c-r vs V4a-r", "change@own"): (1.7, -1.5, 5.0), ("V4c-r vs V4a-r", "change@end"): (0.6, -2.8, 3.8),
        ("V4c-r vs B3", "change@own"): (0.7, -1.7, 3.0), ("V4c-r vs B3", "change@end"): (-1.4, -4.2, 1.2),
        ("V4c-move-r vs V4c-r", "change@own"): (1.0, -0.5, 2.7),
        ("V4c-move-r vs V4c-r", "change@end"): (-0.2, -2.2, 1.8),
        ("V4b replay vs V4b no replay", "change@own"): (7.0, 3.5, 10.5),
        ("V4b replay vs V4b no replay", "change@end"): (0.0, 0.0, 0.0),
        ("V4b replay vs V2-r", "change@own"): (-1.8, -3.7, 0.0), ("V4b replay vs V2-r", "change@end"): (-0.2, -1.0, 0.4),
        ("V4b no replay vs V2-r", "change@own"): (-8.8, -11.8, -5.5),
        ("V4b no replay vs V2-r", "change@end"): (-0.2, -1.0, 0.4),
        ("V4a-filter-r vs B3", "change@own"): (15.8, 12.0, 19.7),
        ("V4a-filter-r vs B3", "change@end"): (10.2, 6.8, 14.0),
        ("V4a-filter-r vs B4", "change@own"): (-11.8, -14.7, -9.0),
        ("V4a-filter-r vs B4", "change@end"): (-13.2, -16.4, -10.2),
        ("V3-filter-r vs B3", "change@own"): (13.0, 9.3, 16.8), ("V3-filter-r vs B3", "change@end"): (10.8, 7.8, 13.8),
        ("V4b replay vs V4b no replay", "retention@0"): (0.0, 0.0, 0.0),
        ("V4b replay vs V4b no replay", "retention@4"): (0.0, 0.0, 0.0),
        ("V4b replay vs V4b no replay", "retention@8"): (0.0, 0.0, 0.0),
        ("V4c-move-r vs V4c-r", "retention@0"): (0.0, 0.0, 0.0),
        ("V4c-move-r vs V4c-r", "retention@4"): (-1.0, -5.1, 4.1),
        ("V4c-move-r vs V4c-r", "retention@8"): (-10.2, -18.4, -3.1),
        ("V2-r vs V2-r shuffled", "retention@0"): (4.1, 1.0, 8.2),
        ("V4c-r vs B3", "parana@own"): (12.0, 4.0, 22.0), ("V4c-r vs B3", "parana@end"): (40.0, 26.0, 54.0),
        ("V4b replay vs B3", "parana@own"): (6.0, 0.0, 12.0), ("V4b no replay vs B3", "parana@own"): (2.0, 0.0, 6.0),
    },
    "seed2": {
        ("V2-r vs B3", "change@own"): (-1.2, -2.2, -0.2), ("V2-r vs B3", "change@end"): (-1.4, -2.6, -0.2),
        ("V4a-r vs B3", "change@own"): (-3.2, -6.0, -0.5), ("V4a-r vs B3", "change@end"): (-3.6, -6.0, -1.2),
        ("V4c-r vs V4a-r", "change@own"): (3.8, 1.0, 6.7), ("V4c-r vs V4a-r", "change@end"): (1.0, -2.0, 4.0),
        ("V4c-r vs B3", "change@own"): (0.7, -1.0, 2.2), ("V4c-r vs B3", "change@end"): (-2.6, -5.0, -0.4),
        ("V4a-filter-r vs B3", "change@own"): (12.8, 9.0, 16.7),
        ("V4a-filter-r vs B3", "change@end"): (6.8, 3.2, 10.6),
        ("V4a-filter-r vs B4", "change@own"): (-13.2, -16.5, -10.0),
        ("V4a-filter-r vs B4", "change@end"): (-14.4, -18.0, -11.0),
        # forgetting replication (runs/seed2-v4b-*-r-full, configs/jobs_seed2_v4b.yaml; no registered prediction)
        ("V4b replay vs V4b no replay", "stream"): (0.6, -1.3, 2.3),
        ("V4b replay vs V4b no replay", "weekly"): (1.4, -1.9, 4.7),
        ("V4b replay vs V4b no replay", "change@own"): (-1.2, -2.5, 0.0),
        ("V4b replay vs V4b no replay", "change@end"): (0.0, -0.6, 0.6),
        ("V4b replay vs V4b no replay", "retention@0"): (0.0, 0.0, 0.0),
        ("V4b replay vs V4b no replay", "retention@4"): (3.4, 0.0, 7.9),
        ("V4b replay vs V4b no replay", "retention@8"): (4.5, 1.1, 9.0),
        ("V4b replay vs B3", "stream"): (0.0, -1.0, 1.0),
        ("V4b no replay vs B3", "stream"): (-0.6, -2.6, 1.0),
    },
}  # fmt: skip
SEED2_V4B_CITED = {  # docs/STATUS_EXT.md sections 4 and 6, paper 6.3: the ext-seed2 V4b pair
    "stream_week6_right": 31, "stream_week6_line_b": 0, "weekly_week6_line_b": 0, "change_week6_line_b": 0,
    "alarm_week6": [24, False], "stream_week2_right": 22, "stream_week2_line_b": 3, "alarm_flagged_weeks_noreplay": [2],
    "retention_same_choices": 260,
    "retention_right_by_week": {"V4b replay": {"0": {"right": 78, "n": 89}, "4": {"right": 81, "n": 89},
                                               "8": {"right": 82, "n": 89}},
                                "V4b no replay": {w: {"right": 78, "n": 89} for w in ("0", "4", "8")}},
    "training_examples.V4b replay": 723, "training_examples.V4b no replay": 241,
}  # fmt: skip


def entry(nid: str, value, n, sources: list[str], definition: str, cited_in: str, cited=None) -> dict:
    e = {"id": nid, "value": value, "n": n, "sources": sorted(set(sources)), "definition": definition,
         "cited_in": cited_in}  # fmt: skip
    if cited is not None:
        e["cited"] = cited
        e["matches"] = value == cited
    return e


def world_numbers(prefix: str, w: dict) -> list[dict]:
    """The numbers of one world that the paper and STATUS_EXT cite (only those whose runs exist)."""
    runs: dict[str, Run] = w["_runs"]
    per = w["per_run"]
    labels = f"data/worlds/{w['world']}/probes/change_labels.jsonl"
    out: list[dict] = []

    # Table C5: backward transfer
    rows, ns, srcs, cited = {}, {}, [labels], {}
    for name in C5_CITED if prefix == "ext1" else runs:
        if name not in runs or not per[name]["backward_transfer"]:
            continue
        bt = per[name]["backward_transfer"]
        rows[name] = [[bt[c]["decides"]["diff_whole"], bt[c]["control_clean"]["diff_whole"]] if c in bt else None
                      for c in C5_CHANGES]  # fmt: skip
        ns |= {c: {"decides": bt[c]["decides"]["n_own"], "control_clean": bt[c]["control_clean"]["n_own"]}
               for c in C5_CHANGES if c in bt}  # fmt: skip
        srcs += runs[name].sources("log.jsonl", "scores.json")
        if prefix == "ext1":
            cited[name] = [list(x) for x in C5_CITED[name]]
    if rows:
        out.append(entry(f"{prefix}.table_c5_backward_transfer", {"changes": C5_CHANGES, "rows": rows}, ns, srcs,
                         "Change exams: top-1 at round `end` minus top-1 at round `own`, whole points, as "
                         "[decides, clean control] per change (same emails in both rounds).",
                         f"{PAPER} Table C5; {STATUS} section 9" if prefix == "ext1" else "not cited yet",
                         {"changes": C5_CHANGES, "rows": cited} if cited else None))  # fmt: skip

    # Parana split by answer type
    table = {name: per[name]["parana_split"] for name in runs if per[name]["parana_split"]}
    if table:
        some = next(iter(table.values()))
        n = {rd: {t: v[t]["n"] for t in ("decline", "ship")} for rd, v in some.items()}
        srcs = [labels] + [s for name in table for s in runs[name].sources("log.jsonl")]
        out.append(entry(f"{prefix}.parana_split", table, n, srcs,
                         "Parana decides emails (change exam parana_no_scrubber, control false) per round: right "
                         "answers among the emails whose right answer is 'no ship' (decline) and among those where "
                         "another ship is right (ship).",
                         f"{PAPER} 6.3 and Appendix C5; {STATUS} sections 5 and 9"))  # fmt: skip
        if prefix == "ext1":
            for (rd, name), ((dr, dn), (sr, sn)) in PARANA_CITED.items():
                if name in table and rd in table[name]:
                    v = table[name][rd]
                    out.append(entry(f"ext1.parana_split.{name}.{rd}",
                                     [[v["decline"]["right"], v["decline"]["n"]], [v["ship"]["right"], v["ship"]["n"]]],
                                     {"decline": v["decline"]["n"], "ship": v["ship"]["n"]},
                                     runs[name].sources("log.jsonl") + [labels],
                                     "[[decline right, decline n], [ship right, ship n]] on Parana decides.",
                                     f"{PAPER} 6.3 and Appendix C5; {STATUS} section 5",
                                     [[dr, dn], [sr, sn]]))  # fmt: skip
            def top(names):
                return [max(table[n][rd]["decline"]["right"] for n in names for rd in table[n]),
                        max(table[n][rd]["ship"]["right"] for n in names for rd in table[n])]  # fmt: skip

            others = [n for n in table if n in ("B4", *C5_CITED) and n not in ("V4c-r", "V4c-move-r")]
            if others:
                out.append(entry("ext1.parana_split.max_other_systems", top(others), {"decline": 24, "ship": 26},
                                 [s for n in others for s in runs[n].sources("log.jsonl")] + [labels],
                                 "Highest [decline right, ship right] over both rounds for B4 and the Table C5 "
                                 f"systems other than V4c-r and V4c-move-r ({', '.join(others)}).",
                                 f"{PAPER} Appendix C5", [3, 1]))  # fmt: skip
            for name, cite in (("V3-r", [7, 1]), ("V3-filter-r", [7, 1]), ("V2-r shuffled", [5, 3])):
                if name in table:
                    out.append(entry(f"ext1.parana_split.max.{name}", top([name]), {"decline": 24, "ship": 26},
                                     runs[name].sources("log.jsonl") + [labels],
                                     "Highest [decline right, ship right] over both rounds.",
                                     f"{PAPER} Appendix C5", cite))  # fmt: skip
            own_ship = {n: table[n]["own"]["ship"]["right"] for n in table if "own" in table[n]}
            if own_ship:
                best = max(own_ship.values())
                out.append(entry("ext1.parana_split.highest_ship_own",
                                 [sorted(n for n, v in own_ship.items() if v == best), best], 26,
                                 [s for n in table for s in runs[n].sources("log.jsonl")] + [labels],
                                 "Systems with the most right ships on the 26 Parana 'another ship' emails, round "
                                 "own, and that count (every ext-1 run).",
                                 f"{STATUS} sections 5 and 9", [["V2-r shuffled", "V4c-r"], 3]))  # fmt: skip
                out.append(entry("ext1.parana_split.max_ship_any_round", top(list(table))[1], 26,
                                 [s for n in table for s in runs[n].sources("log.jsonl")] + [labels],
                                 "Most right ships on the 26 Parana 'another ship' emails, any system, any round.",
                                 f"{STATUS} section 5 ('0 to 3 for every system on ext-1')", 3))  # fmt: skip
        if prefix == "seed2":
            for name, cite in (("V4a-r", 8), ("V4a-filter-r", 6)):
                if name in table:
                    v = table[name]["own"]["ship"]
                    out.append(entry(f"seed2.parana_split.{name}.own.ship", v["right"], v["n"],
                                     runs[name].sources("log.jsonl") + [labels],
                                     "Right ships on the Parana decides emails where another ship is right, round own.",
                                     f"{STATUS} section 5 (ext-seed2)", cite))  # fmt: skip

    # the week-6 collapse of V4b no replay (and the same counts for any other world that has the run)
    if "V4b no replay" in runs:
        lw = per["V4b no replay"]["line_by_week"]
        src = runs["V4b no replay"].sources("log.jsonl") + [f"data/worlds/{w['world']}/stream", labels]
        cite = prefix == "ext1"
        s2 = prefix == "seed2"
        where = f"{PAPER} 6.3; {STATUS} sections 4 and 6 (ext-seed2)"

        def add(nid, cell, part, line, definition, cited):
            if cell is None:
                return
            if s2 and nid in SEED2_V4B_CITED:
                val = {"right": cell["right"], "choice": cell["choice_line"].get(line, 0),
                       "answer": cell["right_answer_line"].get(line, 0)}[part]  # fmt: skip
                n = cell["n"] if part == "right" else cell["asked_n"]
                out.append(entry(f"{prefix}.v4b_noreplay.{nid}", val, n, src, definition, where,
                                 SEED2_V4B_CITED[nid]))  # fmt: skip
                return
            if part == "right":
                val, n = cell["right"], cell["n"]
            elif part == "choice":
                val, n = cell["choice_line"].get(line, 0), cell["asked_n"]
            else:
                val, n = cell["right_answer_line"].get(line, 0), cell["asked_n"]
            out.append(entry(f"{prefix}.v4b_noreplay.{nid}", val, n, src, definition,
                             f"{PAPER} 6.3; {STATUS} summary and section 4" if cite else "not cited yet",
                             cited if cite else None))  # fmt: skip

        s = lw.get("stream", {})
        add("stream_week6_right", s.get("6"), "right", None, "Stream week 6: right first choices of all emails.", 6)
        add("stream_week6_line_b", s.get("6"), "choice", "B",
            "Stream week 6, non-automatic emails: first choice is table line B.", 29)
        if s2:
            add("stream_week2_right", s.get("2"), "right", None, "Stream week 2: right first choices of all emails.",
                None)
            add("stream_week2_line_b", s.get("2"), "choice", "B",
                "Stream week 2, non-automatic emails: first choice is table line B.", None)
        add("stream_week7_line_a", s.get("7"), "choice", "A",
            "Stream week 7 (after the next retrain), non-automatic emails: first choice is table line A.", None)
        add("weekly_week6_line_b", lw.get("weekly", {}).get("6"), "choice", "B",
            "Weekly exam week 6, non-automatic emails: first choice is table line B.", 21)
        add("change_week6_line_b", lw.get("change", {}).get("6"), "choice", "B",
            "Change exams asked in week 6 (round own), non-automatic emails: first choice is table line B.", 110)
        add("stream_week5_answer_line_a", s.get("5"), "answer", "A",
            "Stream week 5, non-automatic emails (the feedback the week-6 brain was trained on): right answer is "
            "table line A.", 18)
        add("stream_week5_answer_line_b", s.get("5"), "answer", "B",
            "Stream week 5, non-automatic emails: right answer is table line B.", 6)
        a = per["V4b no replay"]["alarm"]["weeks"].get("6")
        if a:
            out.append(entry(f"{prefix}.v4b_noreplay.alarm_week6", [a["accepted"], a["flag"]], a["n"],
                             runs["V4b no replay"].sources("log.jsonl", "scores.json"),
                             "Label-free alarm, stream week 6: [suggestions the operator accepted, flagged].",
                             f"{PAPER} 6.3 and 7.5" if cite else (where if s2 else "not cited yet"),
                             [0, True] if cite else (SEED2_V4B_CITED["alarm_week6"] if s2 else None)))  # fmt: skip
        if s2:
            out.append(entry("seed2.v4b_noreplay.alarm_flagged_weeks", per["V4b no replay"]["alarm"]["flagged"],
                             sum(v["n"] for v in per["V4b no replay"]["alarm"]["weeks"].values()),
                             runs["V4b no replay"].sources("log.jsonl", "scores.json"),
                             "Stream weeks where the label-free alarm fires for V4b no replay on ext-seed2.", where,
                             SEED2_V4B_CITED["alarm_flagged_weeks_noreplay"]))  # fmt: skip

    # alarm table: flagged weeks per system
    flags = {n: per[n]["alarm"]["flagged"] for n in runs}
    if flags:
        out.append(entry(f"{prefix}.alarm_flagged_weeks", flags, {n: sum(v["n"] for v in per[n]["alarm"]["weeks"].values())
                                                                     for n in runs},
                         [s for n in runs for s in runs[n].sources("log.jsonl", "scores.json")],
                         "Stream weeks where the label-free alarm fires (one-sided binomial, p < 0.05 against the "
                         "accepted share of all earlier weeks; argo.eval.metrics.alarm). n = feedback rows.",
                         f"{PAPER} 7.5"))  # fmt: skip

    if prefix == "ext1" and flags:
        by_week = {w2: sorted(n for n, f in flags.items() if w2 in f) for w2 in (4, 6, 7, 8)}
        for w2, cite in ((4, ["B3", "B4", "V2-r", "V2-r shuffled", "V3-r", "V4b no replay", "V4b replay", "V4c-r"]),
                         (6, ["V4b no replay"]), (7, ["B4"]), (8, ["B4", "V4a-filter-r", "V4b replay"])):  # fmt: skip
            out.append(entry(f"ext1.alarm_week{w2}_systems", by_week[w2], len(flags),
                             [s for n in runs for s in runs[n].sources("log.jsonl")],
                             f"ext-1 systems whose label-free alarm fires in stream week {w2} (n = runs looked at).",
                             f"{PAPER} 7.5", cite))  # fmt: skip

    # moves and training examples
    if "V4c-move-r" in runs and "moves" in per["V4c-move-r"]:
        m = per["V4c-move-r"]["moves"]
        src = runs["V4c-move-r"].sources("log.jsonl")
        cite = prefix == "ext1"
        out.append(entry(f"{prefix}.v4c_move.moves", {"checked": m["checked"], "moved": m["moved"],
                         "moved_by_type": m["moved_by_type"], "not_moved": m["not_moved_by_result"]}, m["checked"], src,
                         "Notes the move step checked (log `train` rows, `moves`) and how many it moved to the brain, "
                         "by note type.", f"{PAPER} 6.3; {STATUS} section 4" if cite else "not cited yet",
                         {"checked": 41, "moved": 39, "moved_by_type": {"rule": 23, "example": 11, "fact": 5},
                          "not_moved": {"fact: kept": 2}} if cite else None))  # fmt: skip
    for name, cite in (("V4c-move-r", 1985), ("V4c-r", 585), ("V4b replay", 831), ("V4b no replay", 277)):
        if name in runs and "training_examples" in per[name]:
            t = per[name]["training_examples"]
            s2c = SEED2_V4B_CITED.get(f"training_examples.{name}") if prefix == "seed2" else None
            out.append(entry(f"{prefix}.training_examples.{name}", t["examples"], t["retrains"],
                             runs[name].sources("log.jsonl", "scores.json"),
                             "Training examples summed over all weekly retrains (n = retrains).",
                             f"{PAPER} 6.3; {STATUS} section 2" if prefix == "ext1"
                             else (f"{STATUS} section 4 (ext-seed2)" if s2c is not None else "not cited yet"),
                             cite if prefix == "ext1" else s2c))  # fmt: skip

    # old-skills exam: replay vs no replay
    sc = w["same_choices"].get("V4b replay vs V4b no replay")
    if sc:
        src = runs["V4b replay"].sources("log.jsonl") + runs["V4b no replay"].sources("log.jsonl")
        cite = prefix == "ext1"
        out.append(entry(f"{prefix}.v4b.retention_same_choices", sc["same"], sc["n"], src,
                         "Old-skills exam: email-round pairs where replay and no replay give the same first choice.",
                         f"{PAPER} 6.3" if cite else f"{PAPER} 6.3; {STATUS} section 4 (ext-seed2)",
                         294 if cite else SEED2_V4B_CITED["retention_same_choices"]))  # fmt: skip
        out.append(entry(f"{prefix}.v4b.retention_right_by_week", sc["right_by_week"],
                         {k: {w2: v["n"] for w2, v in d.items()} for k, d in sc["right_by_week"].items()}, src,
                         "Old-skills exam: right first choices per exam week, for both runs.",
                         f"{PAPER} 6.3; {STATUS} section 4" + ("" if cite else " (ext-seed2)"),
                         {k: {w2: {"right": 87, "n": 98} for w2 in ("0", "4", "8")} for k in sc["right_by_week"]}
                         if cite else SEED2_V4B_CITED["retention_right_by_week"]))  # fmt: skip

    # paired comparisons
    cited = PAIRED_CITED.get(prefix, {})
    for pair, res in w["paired"].items():
        a_name, b_name = pair.split(" vs ")
        for k, p in res.items():
            c = cited.get((pair, k))
            out.append(entry(f"{prefix}.paired.{pair}.{k}", [p["diff"], *(p["range"] or [None, None])], p["n"],
                             runs[a_name].sources("log.jsonl") + runs[b_name].sources("log.jsonl"),
                             f"Paired bootstrap (2,000 resamples, seed 1) of top-1, {a_name} minus {b_name}, on "
                             f"{k}: [difference, low, high] in points.",
                             f"{STATUS} section 4 (and {PAPER} where repeated)" if c else "not cited",
                             list(c) if c else None))  # fmt: skip
    # ext-seed2 old skills: the widest pair
    if prefix == "seed2":
        ret = [(p["diff"], p["range"], pair, k, p["n"]) for pair, res in w["paired"].items() for k, p in res.items()
               if k.startswith("retention@") and p["diff"] is not None]  # fmt: skip
        if ret:
            logs = [s for n in runs for s in runs[n].sources("log.jsonl")]
            d, r, pair, k, n = min(ret)
            out.append(entry("seed2.paired.retention_lowest", [d, *r], n, logs,
                             f"Old skills on ext-seed2: the lowest paired difference over all pairs and rounds ({pair}, "
                             f"{k}); 'none clear' means no range excludes 0.",
                             f"{STATUS} section 4 (ext-seed2)", [-3.4, -9.0, 1.1]))  # fmt: skip
            vs_b3 = [x for x in ret if x[2].endswith(" vs B3")]
            if vs_b3:
                d, r, pair, k, n = min(vs_b3)
                out.append(entry("seed2.paired.retention_lowest_vs_B3", [d, *r], n, logs,
                                 f"Old skills on ext-seed2: the lowest paired difference of the pairs against B3 "
                                 f"({pair}, {k}).", f"{STATUS} section 4 (ext-seed2)", [-2.2, -6.7, 2.2]))  # fmt: skip
            out.append(entry("seed2.paired.retention_any_clear",
                             any(x[1] and (x[1][0] > 0 or x[1][1] < 0) for x in ret), len(ret), logs,
                             "Whether any old-skills paired comparison on ext-seed2 has a range that excludes 0 "
                             "(true since the V4b pair: replay vs no replay, week 8).",
                             f"{STATUS} section 4 (ext-seed2)", True))  # fmt: skip
            clear = sorted(f"{x[2]} {x[3]}" for x in ret if x[1] and (x[1][0] > 0 or x[1][1] < 0))
            out.append(entry("seed2.paired.retention_clear_list", clear, len(ret), logs,
                             "The old-skills paired comparisons on ext-seed2 whose range excludes 0.",
                             f"{STATUS} section 4 (ext-seed2)", ["V4b replay vs V4b no replay retention@8"]))  # fmt: skip
    return out


def build(runs_dir: Path, prefixes: list[str], pairs=PAIRS, systems: dict[str, str] = SYSTEMS) -> dict:
    worlds, numbers = {}, []
    for prefix in prefixes:
        w = analyse_world(runs_dir, prefix, pairs, systems)
        numbers += world_numbers(prefix, w)
        w.pop("_runs")
        worlds[prefix] = w
    checked = [e for e in numbers if "cited" in e]
    return {
        "about": "Extra analyses cited by docs/writeup/PAPER_DRAFT.md and docs/STATUS_EXT.md, recomputed by "
                 "scripts/extra_analyses.py from runs/*/log.jsonl, runs/*/scores.json and data/worlds/*/.",
        "runs_dir": rel(runs_dir),
        "cited_checked": len(checked),
        "cited_mismatches": [e["id"] for e in checked if not e["matches"]],
        "numbers": numbers,
        "worlds": worlds,
    }  # fmt: skip


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs-dir", default=str(REPO / "runs"))
    ap.add_argument("--worlds", nargs="*", default=list(WORLDS), help="run id prefixes (default: ext1 seed2)")
    ap.add_argument("--out", default=str(REPO / "results" / "extra_analyses.json"))
    a = ap.parse_args(argv)
    res = build(Path(a.runs_dir), a.worlds)
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
    for prefix, w in res["worlds"].items():
        for s in w["skipped"]:
            print(f"{prefix}: skipped {s['run_id']} ({s['reason']})")
    print(f"{len(res['numbers'])} numbers, {res['cited_checked']} checked against the text, "
          f"{len(res['cited_mismatches'])} differ: {res['cited_mismatches']}")  # fmt: skip
    print(f"wrote {rel(Path(a.out))}")


if __name__ == "__main__":
    main()
