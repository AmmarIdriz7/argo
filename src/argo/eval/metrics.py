"""Scores for one run, from runs/<run_id>/log.jsonl plus the hidden truth (docs/NIGHT_RUN.md B4.7).

Eval side only: this module may read hidden truth through argo.sim.course.Course. The answer key is built once
(`answer_key`) into plain `Key` records, so every score function below is a small pure function that tests can
feed with hand-made keys.

Every score stores its n. Percentages are rounded to one decimal, like Paul's validation report.

    python -m argo.eval.metrics runs/<run_id> [runs/<run_id> ...]       # writes scores.json in each
    python -m argo.eval.metrics --compare runs/<a> runs/<b> [--split stream]

Each run is scored against its own world: config.json names it (`data_dir`, `sim_dir`, `data_version`); runs from
before the extended worlds have no `data_dir` and use Paul's argo-sim/data (`course_for_run`).

Change exams (split "change", extended worlds only, docs/DATA_EXT.md): the two rounds ("own" = asked at its date,
"end" = asked again after the last week) are never merged. `splits` has "change@own" and "change@end" (each with
its own n and range), never "change". `change_exam_scores` gives, per change and round, top-1 with n and range on:
  decides         the emails the change decides (label control = false)
  decides_single  decides emails where this change is the only deciding change (deciding_changes == [change])
  control         all control emails of the change (label control = true)
  control_clean   control emails that no change decides at all (deciding_changes == [])
Many controls of one change are decided by another change of the stream (e.g. a Lindqvist control whose right
ship is chosen because of the EU carbon cost), so "control" alone mixes two things.
Change exam logs carry the public id (REQ-9xxxx); the key is looked up through Course.hidden_id.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np

from argo.schemas import NO_SHIP

ALARM_P = 0.05
BOOTSTRAP_B = 2000
TOO_FEW = 20  # below this n a number is "too few to trust" (B1.7)
CUSTOMER_RULES = ("customer_no_scrubber", "customer_refuses_ship", "customer_max_age_15")

# The change table of B2. `week` None = an old rule that holds all the time. The stream week of a dated change is
# read from argo-sim/data/world/events.json in `change_weeks`.
CHANGES = {
    "port_closure": "Alexandria closes",
    "no_scrubber": "Parana Grains takes no scrubber ships",
    "new_ships": "8 new ships (Lindqvist)",
    "blacklist": "Delta Fert blocked",
    "ets": "EU carbon cost",
    "port_reopen": "Alexandria reopens",
    "old_age_15": "Old: ships up to 15 years",
    "old_ballast": "Old: no ballast over 4,500 nm",
    "old_refuses_ship": "Old: customer refuses a ship",
}
CHANGE_EXAMS = {
    "alexandria_closed": "Alexandria closes",
    "parana_no_scrubber": "Parana Grains takes no scrubber ships",
    "lindqvist_ships": "8 new ships (Lindqvist)",
    "delta_fert_blocked": "Delta Fert blocked",
    "eu_ets": "EU carbon cost",
    "alexandria_reopens": "Alexandria reopens",
}
"""The changes of the change exams (names as in sim-ext labels), in time order."""
EVENT_OF_CHANGE = {"port_closure": "closure", "no_scrubber": "no_scrubber_rule", "new_ships": "acquisition",
                   "blacklist": "blacklist", "ets": "ets", "port_reopen": "reopen"}  # fmt: skip
CHANGE_OF_RULE = {"customer_no_scrubber": "no_scrubber", "ets_changes_winner": "ets",
                  "customer_max_age_15": "old_age_15", "house_max_ballast": "old_ballast",
                  "customer_refuses_ship": "old_refuses_ship"}  # fmt: skip


@dataclass
class Key:
    """The hidden answer for one request, reduced to what scoring needs."""

    correct: str
    decline_reason: str | None = None
    naive_best: str | None = None
    freight: bool = False
    ships: dict[str, dict] = field(default_factory=dict)  # vid -> {"feasible", "excluded_by", "money"}
    changes: list[str] = field(default_factory=list)  # change keys that decide this email
    exam_change: str | None = None  # change exam emails only: the change this email tests (sim-ext name)
    control: bool | None = None  # change exam emails only: True = a control email (the change does not decide)
    deciding: list[str] = field(default_factory=list)  # change exam emails only: every change that decides it


def pct(a: int, n: int) -> float | None:
    return round(100 * a / n, 1) if n else None


# ---------------------------------------------------------------- reading a run


def read_run(run_dir: Path | str) -> tuple[dict, list[dict]]:
    """config.json (empty dict if missing) and the log rows in file order."""
    run_dir = Path(run_dir)
    cfg_path = run_dir / "config.json"
    cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {}
    log_path = run_dir / "log.jsonl"
    rows = [json.loads(x) for x in log_path.read_text().splitlines() if x.strip()] if log_path.exists() else []
    return cfg, rows


def decisions(rows: list[dict], split: str | None = None) -> list[dict]:
    return [r for r in rows if r["kind"] == "decision" and (split is None or r["split"] == split)]


# ---------------------------------------------------------------- the answer key (hidden truth, eval only)


def decided_changes(lab: dict, correct: str, new_ships: set[str], reopen: tuple[str, str] | None) -> list[str]:
    """Which changes decide this email. A decline is decided by its decline reason; an offer that differs from the
    calculator's best ship is decided by the rules Paul applied. A new ship as the right answer counts for
    'new_ships'. An offer into the reopened port after the reopen date counts for 'port_reopen'."""
    out: list[str] = []
    naive = lab.get("naive_best") or NO_SHIP
    reason = lab.get("decline_reason")
    if correct == naive:
        pass  # the calculator's best is already right: no rule changed this answer
    elif reason == "port_closed":
        out.append("port_closure")
    elif reason == "charterer_blacklisted":
        out.append("blacklist")
    elif reason in (None, "no_ship_allowed_by_customer_rules"):
        out += [CHANGE_OF_RULE[r] for r in lab.get("rules_applied", []) if r in CHANGE_OF_RULE]
    if correct in new_ships:
        out.append("new_ships")
    if reopen and correct != NO_SHIP:
        when, port = reopen
        c = lab["cargo"]
        if port in [c["load_port"], *c["discharge_ports"]] and lab["received_at"] >= when:
            out.append("port_reopen")
    return sorted(set(out))


def answer_key(course, request_ids) -> dict[str, Key]:
    """Build Key records for the given request ids. `course` is an argo.sim.course.Course.

    Reads `course._lab` (the label file rows) because `Truth` has no per-ship status or hidden exclusion; this is the
    eval side of the wall, the only place besides argo.sim that may."""
    events = json.loads((course.data / "world/events.json").read_text())
    start = course.stream_start.strftime("%Y-%m-%dT%H:%M:%SZ")
    new_ships = {vid for vid, v in course.vessels.items() if v["owned_from"] >= start}
    reopen = tuple(events["reopen"]) if "reopen" in events else None
    out = {}
    for rid in dict.fromkeys(request_ids):
        lab = course._lab[getattr(course, "hidden_id", lambda x: x)(rid)]
        truth = course.truth(rid)
        freight = lab["cargo"]["freight"] is not None
        ships = {}
        for e in lab["ship_evals"]:
            ships[e["vessel_id"]] = {
                "feasible": e["status"] == "feasible",
                "excluded_by": e.get("hidden_exclusion"),
                "money": e.get("result_after_hire_usd") if freight else None,
            }
        info = course.change_info(rid) if hasattr(course, "change_info") else {}
        out[rid] = Key(correct=truth.correct, decline_reason=lab["decline_reason"], naive_best=lab["naive_best"],
                       freight=freight, ships=ships,
                       changes=decided_changes(lab, truth.correct, new_ships, reopen),
                       exam_change=info.get("change"), control=info.get("control"),
                       deciding=info.get("deciding_changes", []))  # fmt: skip
    return out


def change_weeks(course) -> dict[str, int | None]:
    """Stream week (1 = first week) in which each change happens; None for old rules."""
    events = json.loads((course.data / "world/events.json").read_text())
    start = course.stream_start
    out: dict[str, int | None] = {k: None for k in CHANGES}
    for change, ev in EVENT_OF_CHANGE.items():
        if ev in events:
            when = events[ev][0] if isinstance(events[ev], list) else events[ev]
            t = datetime.strptime(when, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=start.tzinfo)
            out[change] = (t - start).days // 7 + 1
    return out


# ---------------------------------------------------------------- scores


def accuracy(rows: list[dict], key: dict[str, Key]) -> dict:
    """Top-1 and top-3 on decision rows. Top-3: the right answer is in the first three of the ranking."""
    n = len(rows)
    right = sum(r["choice"] == key[r["request_id"]].correct for r in rows)
    top3 = sum(key[r["request_id"]].correct in r["ranking"][:3] for r in rows)
    return {"n": n, "right": right, "top1": pct(right, n), "top3": pct(top3, n), "too_few": n < TOO_FEW}


def by_week(rows: list[dict], key: dict[str, Key]) -> dict[str, dict]:
    groups: dict = defaultdict(list)
    for r in rows:
        groups[r.get("week")].append(r)
    return {str(w): accuracy(g, key) for w, g in sorted(groups.items(), key=lambda kv: (kv[0] is None, kv[0] or 0))}


def rule_mistakes(rows: list[dict], key: dict[str, Key]) -> dict:
    """Offers that break a rule. 'house_ballast' is the unwritten ballast habit; 'missed_offer' is NO_SHIP when a
    ship should go (not a rule mistake, counted for the other side of the picture)."""
    out = {"n": len(rows), "closed_port": 0, "blocked_customer": 0, "refused_ship": 0, "house_ballast": 0,
           "cannot_do": 0, "missed_offer": 0}  # fmt: skip
    for r in rows:
        k, choice = key[r["request_id"]], r["choice"]
        if choice == NO_SHIP:
            out["missed_offer"] += k.correct != NO_SHIP
            continue
        ship = k.ships.get(choice)
        if k.decline_reason == "port_closed":
            out["closed_port"] += 1
        if k.decline_reason == "charterer_blacklisted":
            out["blocked_customer"] += 1
        if ship is None or not ship["feasible"]:
            out["cannot_do"] += 1
        elif ship["excluded_by"] in CUSTOMER_RULES:
            out["refused_ship"] += 1
        elif ship["excluded_by"] == "house_max_ballast":
            out["house_ballast"] += 1
    out["total"] = out["closed_port"] + out["blocked_customer"] + out["refused_ship"] + out["cannot_do"]
    return out


def change_scores(rows: list[dict], key: dict[str, Key], weeks: dict[str, int | None]) -> dict:
    """For each change: accuracy on the emails it decides, overall, by email week, and by weeks since the change
    (0 = the week of the change). Old rules have no change week, so `by_weeks_since` is empty for them."""
    out = {}
    for change in CHANGES:
        mine = [r for r in rows if change in key[r["request_id"]].changes]
        if not mine:
            continue
        cw = weeks.get(change)
        since: dict = defaultdict(list)
        for r in mine:
            if cw is not None and r.get("week") is not None:
                since[r["week"] - cw].append(r)
        out[change] = {
            "label": CHANGES[change],
            "change_week": cw,
            "all": accuracy(mine, key),
            "by_week": by_week(mine, key),
            "by_weeks_since": {str(g): accuracy(v, key) for g, v in sorted(since.items())},
        }
    return out


def exam_round(r: dict) -> str:
    """The round of a change exam decision row ('own' when the row has none)."""
    return r.get("round") or "own"


ROUND_SPLITS = ("change", "grid")
"""Splits that are asked in rounds. Each round is its own score group, so weeks are never mixed."""


def split_keys(rows: list[dict]) -> list[str]:
    """Score groups of the decision rows: the split name, except change exams and the grid (fresh start), which
    are 'change@<round>' and 'grid@<round>'."""
    return sorted({f"{r['split']}@{exam_round(r)}" if r["split"] in ROUND_SPLITS else r["split"] for r in rows})


def rows_of(rows: list[dict], split_key: str) -> list[dict]:
    name, at, rd = split_key.partition("@")
    if at and name in ROUND_SPLITS:
        return [r for r in rows if r["split"] == name and exam_round(r) == rd]
    return [r for r in rows if r["split"] == split_key]


def accuracy_range(rows: list[dict], key: dict[str, Key], seed: int = 1) -> dict:
    return accuracy(rows, key) | {"range": bootstrap_range([r["choice"] == key[r["request_id"]].correct for r in rows], seed)}


def change_exam_scores(rows: list[dict], key: dict[str, Key], seed: int = 1) -> dict:
    """Change exams, per change and round (never merged): top-1 with n and range on 'decides', 'decides_single',
    'control' (all controls) and 'control_clean' (controls no change decides), see the module doc. 'all' per round =
    every change exam email of that round."""
    exam = [r for r in rows if r.get("split") == "change" and key[r["request_id"]].exam_change]
    if not exam:
        return {}
    rounds = sorted({exam_round(r) for r in exam}, key=lambda x: (x != "own", x))
    out: dict = {"all": {rd: accuracy_range([r for r in exam if exam_round(r) == rd], key, seed) for rd in rounds},
                 "changes": {}}  # fmt: skip
    names = [c for c in CHANGE_EXAMS if any(key[r["request_id"]].exam_change == c for r in exam)]
    names += sorted({key[r["request_id"]].exam_change for r in exam} - set(names))
    for c in names:
        mine = [r for r in exam if key[r["request_id"]].exam_change == c]
        per = {}
        for rd in rounds:
            rs = [r for r in mine if exam_round(r) == rd]
            if not rs:
                continue
            dec = [r for r in rs if not key[r["request_id"]].control]
            ctl = [r for r in rs if key[r["request_id"]].control]
            per[rd] = {
                "decides": accuracy_range(dec, key, seed),
                "decides_single": accuracy_range([r for r in dec if key[r["request_id"]].deciding == [c]], key, seed),
                "control": accuracy_range(ctl, key, seed),
                "control_clean": accuracy_range([r for r in ctl if not key[r["request_id"]].deciding], key, seed),
            }
        out["changes"][c] = {"label": CHANGE_EXAMS.get(c, c), "rounds": per}
    return out


def money_lost(rows: list[dict], key: dict[str, Key]) -> dict:
    """Rough: only emails with a stated freight where both the chosen and the right ship can do the job.
    Lost = result of the right ship minus result of the chosen ship, counted when positive."""
    n, wrong, lost = 0, 0, 0.0
    for r in rows:
        k, choice = key[r["request_id"]], r["choice"]
        a, b = k.ships.get(choice), k.ships.get(k.correct)
        if not (k.freight and a and b and a["feasible"] and b["feasible"]):
            continue
        if a["money"] is None or b["money"] is None:
            continue
        n += 1
        if choice != k.correct:
            wrong += 1
            lost += max(0.0, b["money"] - a["money"])
    return {"n": n, "wrong": wrong, "usd_lost": round(lost, 2), "usd_per_email": round(lost / n, 2) if n else None,
            "rough": True}  # fmt: skip


def notebook_sizes(rows: list[dict]) -> dict[str, int]:
    """Active notebook entries at each end of week (and 'final')."""
    active: set[str] = set()
    out: dict[str, int] = {}
    for r in rows:
        if r["kind"] == "notebook":
            eid = r["entry"]["id"]
            if r["op"] == "add":
                active.add(eid)
            else:
                active.discard(eid)
        elif r["kind"] == "end_week":
            out[str(r["week"])] = len(active)
    out["final"] = len(active)
    return out


def costs(rows: list[dict]) -> dict:
    fb = [r for r in rows if r["kind"] == "feedback"]
    trains = [r for r in rows if r["kind"] == "train"]
    asked = [r for r in decisions(rows) if not r.get("automatic")]
    secs = [r.get("seconds", 0.0) for r in asked]
    return {
        "corrections_used": sum(not r["accepted"] for r in fb),
        "feedback_n": len(fb),
        "training_minutes": round(sum(t["seconds"] for t in trains) / 60, 2),
        "training_examples": sum(t["examples"] for t in trains),
        "notebook_final": notebook_sizes(rows)["final"],
        "seconds_per_email": round(sum(secs) / len(secs), 3) if secs else None,
        "seconds_n": len(secs),
    }


def binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p)."""
    return min(1.0, sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k + 1)))


def alarm(rows: list[dict], p_limit: float = ALARM_P) -> dict[str, dict]:
    """Share of accepted suggestions per stream week. A week is flagged when, with the accepted share of all earlier
    weeks as p0, seeing this few accepted is unlikely: P(X <= accepted | n, p0) < p_limit (one-sided binomial)."""
    week_of = {r["request_id"]: r.get("week") for r in decisions(rows, "stream")}
    per: dict = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["kind"] == "feedback" and week_of.get(r["request_id"]) is not None:
            w = week_of[r["request_id"]]
            per[w][0] += bool(r["accepted"])
            per[w][1] += 1
    out, acc_before, n_before = {}, 0, 0
    for w in sorted(per):
        a, n = per[w]
        p = None
        if n_before and n:
            p0 = acc_before / n_before
            p = round(binom_cdf(a, n, p0), 4) if p0 < 1 else (0.0 if a < n else 1.0)
        out[str(w)] = {"accepted": a, "n": n, "share": pct(a, n), "p": p, "flag": p is not None and p < p_limit}
        acc_before, n_before = acc_before + a, n_before + n
    return out


# ---------------------------------------------------------------- noise


def bootstrap_range(hits: list[bool], seed: int = 1, b: int = BOOTSTRAP_B) -> list[float] | None:
    """95% percentile range of the top-1 percent, resampling emails with replacement."""
    if not hits:
        return None
    x = np.asarray(hits, dtype=float)
    rng = np.random.default_rng(seed)
    means = x[rng.integers(0, len(x), size=(b, len(x)))].mean(axis=1) * 100
    return [round(float(np.percentile(means, 2.5)), 1), round(float(np.percentile(means, 97.5)), 1)]


def _hit_map(rows: list[dict], key: dict[str, Key]) -> dict[tuple, bool]:
    """Emails by (split, request id, week, change exam round): the same email asked in two rounds counts twice."""
    return {(r["split"], r["request_id"], r.get("week"), r.get("round")): r["choice"] == key[r["request_id"]].correct
            for r in rows}  # fmt: skip


def paired_bootstrap(rows_a: list[dict], rows_b: list[dict], key: dict[str, Key], seed: int = 1,
                     b: int = BOOTSTRAP_B) -> dict:  # fmt: skip
    """Top-1 of A minus top-1 of B on the emails both answered (same split, request id and week), in points.
    `p_a_not_better` is the share of resamples where A is not better than B."""
    ha, hb = _hit_map(rows_a, key), _hit_map(rows_b, key)
    common = sorted(set(ha) & set(hb), key=str)
    n = len(common)
    if not n:
        return {"n": 0, "diff": None, "range": None, "p_a_not_better": None, "too_few": True}
    d = np.array([float(ha[c]) - float(hb[c]) for c in common])
    rng = np.random.default_rng(seed)
    means = d[rng.integers(0, n, size=(b, n))].mean(axis=1) * 100
    return {
        "n": n,
        "diff": round(float(d.mean() * 100), 1),
        "range": [round(float(np.percentile(means, 2.5)), 1), round(float(np.percentile(means, 97.5)), 1)],
        "p_a_not_better": round(float((means <= 0).mean()), 4),
        "too_few": n < TOO_FEW,
    }


# ---------------------------------------------------------------- one run


def score_rows(cfg: dict, rows: list[dict], key: dict[str, Key], weeks: dict[str, int | None], seed: int = 1) -> dict:
    dec = decisions(rows)
    out: dict = {k: cfg.get(k) for k in ("run_id", "system", "tier", "model", "git_commit", "config_hash", "data_version")}
    out["finished"] = cfg.get("finished")
    out["n_decisions"] = len(dec)
    out["splits"] = {}
    for s in split_keys(dec):  # change exams: "change@own" and "change@end", never one merged "change"
        rs = rows_of(dec, s)
        asked = [r for r in rs if not r.get("automatic")]
        out["splits"][s] = {
            "all": accuracy_range(rs, key, seed),
            "without_automatic": accuracy(asked, key),
            "by_week": by_week(rs, key),
            "rule_mistakes": rule_mistakes(rs, key),
            "changes": change_scores(rs, key, weeks),
            "money_lost": money_lost(rs, key),
        }
    exams = change_exam_scores(dec, key, seed)
    if exams:
        out["change_exams"] = exams
    out["change_weeks"] = weeks
    out["costs"] = costs(rows)
    out["notebook_by_week"] = notebook_sizes(rows)
    out["alarm"] = alarm(rows)
    return out


_COURSES: dict[str, object] = {}


def course_for_run(cfg: dict, course=None):
    """The world a run was played on. `course` is used when it is that world (same data version), else the world
    is loaded from config.json `data_dir`/`sim_dir`, else found by `data_version`; runs without either are
    Paul's argo-sim/data. Loaded worlds are kept for the next run."""
    from argo.config import REPO
    from argo.sim.course import Course, find_world

    version = cfg.get("data_version")
    if course is not None and (version is None or course.manifest.get("version") == version):
        return course
    if version is None and not cfg.get("data_dir"):
        version = "course-1.0"
    if version in _COURSES:
        return _COURSES[version]
    if cfg.get("data_dir"):
        loaded = Course(REPO / cfg["sim_dir"] if cfg.get("sim_dir") else None, data_dir=REPO / cfg["data_dir"])
    else:
        world = find_world(version)
        if world is None:
            raise ValueError(f"no world with data version {version!r} (argo-sim/data or data/worlds/*)")
        loaded = Course.from_world(world)
    if version is not None and loaded.manifest.get("version") != version:
        raise ValueError(f"run says data version {version!r}, but {loaded.data} has {loaded.manifest.get('version')!r}")
    _COURSES[loaded.manifest.get("version")] = loaded
    return loaded


def score_run(run_dir: Path | str, course=None, seed: int = 1) -> dict:
    """Score one run folder against its own world (`course_for_run`) and write scores.json next to its log."""
    run_dir = Path(run_dir)
    cfg, rows = read_run(run_dir)
    course = course_for_run(cfg, course)
    key = answer_key(course, [r["request_id"] for r in decisions(rows)])
    scores = score_rows(cfg, rows, key, change_weeks(course), seed)
    (run_dir / "scores.json").write_text(json.dumps(scores, indent=1))
    return scores


def compare_runs(dir_a: Path | str, dir_b: Path | str, split: str = "stream", course=None, seed: int = 1) -> dict:
    """Paired bootstrap of two runs on the same world (ValueError when their data versions differ)."""
    ca, ra = read_run(dir_a)
    cb, rb = read_run(dir_b)
    va, vb = ca.get("data_version"), cb.get("data_version")
    if va and vb and va != vb:
        raise ValueError(f"cannot compare runs on different worlds: {va!r} vs {vb!r}")
    course = course_for_run(ca or cb, course)
    ra, rb = rows_of(decisions(ra), split), rows_of(decisions(rb), split)  # rows_of handles change@own / change@end
    key = answer_key(course, [r["request_id"] for r in ra + rb])
    return paired_bootstrap(ra, rb, key, seed)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("runs", nargs="*", help="run folders to score")
    ap.add_argument("--compare", nargs=2, metavar=("A", "B"))
    ap.add_argument("--split", default="stream")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args(argv)
    course = None
    for r in a.runs:
        s = score_run(r, course, a.seed)
        for split, v in s["splits"].items():
            print(f"{s.get('run_id') or r} {split}: top-1 {v['all']['top1']}% n={v['all']['n']} range {v['all']['range']}")
    if a.compare:
        print(json.dumps(compare_runs(*a.compare, a.split, course, a.seed)))


if __name__ == "__main__":
    main()
