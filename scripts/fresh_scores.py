"""All scores of the fresh night (docs/plans/fresh-start-27nov.md 9.1 and 9.2; build design 1.10). No model.

    PYTHONPATH=src .venv/bin/python scripts/fresh_scores.py                     # every fresh-* run under RUNS
    PYTHONPATH=src .venv/bin/python scripts/fresh_scores.py --dry               # a dry night: every dry-fresh-* run
    PYTHONPATH=src .venv/bin/python scripts/fresh_scores.py --runs fresh-r4-ext1-1 fresh-r1-ext1-1
    PYTHONPATH=src .venv/bin/python scripts/fresh_scores.py --note fresh-r4-ext1-1   # one line for STATUS.md

Writes RESULTS/scores.json (RESULTS = env FRESH_RESULTS, default results/fresh; RUNS = env FRESH_RUNS, default
runs) and, next to each run's log, RUNS/<id>/fresh_scores.json with the same numbers of that one run.

This script is on the eval side: it reads the hidden labels through argo.eval.fresh_eval. It never loads a model.

Per run, all from the run's own files (log.jsonl, questions.jsonl, filing.jsonl, repeats.jsonl, fresh.json):

    stream          the counted test emails: delta right, safe broken, n (the emails of the two rules that are
                    out, EU carbon and the named-ship rule, are left out everywhere: fresh_eval.rule_is_out)
    weeks           the same per test week
    by kind         delta right per kind of rule, and what the system did on the wrong ones
    before / after  per kind: right before the first correction of that kind, and right after it; also for
                    the reopening ("reopened": Alexandria after it reopens, fresh_eval.is_reopened)
    let go          right on the emails to Alexandria after it reopens: stream (9), change exams own and end (67)
    operator_only   the delta emails that only the operator can teach (37 in the look world: Parana 28, ballast 9)
    exams           weekly exam emails, change exams at their own date ("own") and after the last week ("end")
    questions       how often each question was asked or skipped, questions with a title-only card, tokens
    grid            the forgetting grid (fresh_eval.grid_table), with the column "reopened" when the run's
                    config.json has "grid": {"reopened": true} (config key fresh.grid.reopened)
    filing          did each operator sentence go on the right card (fresh_eval.filing_scores)
    repeats         repeat mistakes per week and per kind, every kind of rule and the reopening listed ("the
                    loop that practices the hard cases"; PLAN_CENTRAL.md: "does it learn?")
    works           "it works" by the bar of plan 5 (config key fresh.gates.works)

The three rules that the operator teaches in the 8 weeks (PLAN_CENTRAL.md section 4: closed_port, parana_scrubber,
blocked_customer) and the reopening are in before / after, in repeats and in the grid under these names. The
operator's sentence of the reopening is "reopened_port" in filing (fresh_eval.sentence_kind); repeats count it
under "reopened", the same name as in before / after and the grid.

Rules of this script:
    - A missing run is written as "did not run", never as 0 and never as an error.
    - A half-finished run is scored as far as it got and marked "not finished". One part that cannot be
      computed (a half-written filing.jsonl, ...) costs only that part: it is None and "errors" says why.
    - Dry runs and real runs are never mixed. A real night scores only fresh-* folders, a dry night (FRESH_FAKE=1
      or --dry) only dry-fresh-* folders. A leftover dry run can so never stand in for a real run.
    - A number with n below 20 carries "too_few": true ("too few to trust").
    - Systems B4 and B5 are left out (fresh_eval.EXCLUDED_SYSTEMS).
    - The calculator row is the old run runs/ext1-b3-full, counted the same way. Its grid cells need no run:
      the calculator always takes the first ship of the table (fresh_eval.calculator_grid).
    - Exit code 0, unless the output folder cannot be written.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
if __name__ == "__main__":  # scripts/queue.py would shadow the standard library's queue (as in scripts/run.py)
    sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != str(SCRIPTS)]
sys.path.insert(0, str(REPO / "src"))  # so the script also runs without PYTHONPATH=src

from argo.config import load_config, results_root, runs_root  # noqa: E402
from argo.eval import fresh_eval as fe  # noqa: E402
from argo.eval import metrics  # noqa: E402
from argo.schemas import NO_SHIP  # noqa: E402

TOO_FEW = metrics.TOO_FEW  # below this n a number is "too few to trust"
CALCULATOR_RUN = REPO / "runs" / "ext1-b3-full"
DEFAULT_CONFIG = REPO / "configs" / "fresh_look.yaml"
# "It works" (plan 5): half of the delta emails, at most 6 safe emails broken, half of the operator-only emails.
# Since 28 Nov (the named-ship rule is out) that is 46 of 91 and 19 of 37 in the look world. The config wins.
WORKS_BAR = {"delta_min": 46, "safe_broken_max": 6, "operator_min": 19}
GATE_C_BAR = {"delta_min": 59, "safe_broken_max": 6}  # gate C; the config wins when it loads
REAL_PREFIX, DRY_PREFIX = "fresh-", "dry-fresh-"  # a dry run puts "dry-" in front of every run id
COULD_NOT = "could not be scored"
DID_NOT_RUN = "did not run"
NOT_FINISHED = "not finished"
FINISHED = "finished"
FILING_LABELS = {"key": "filing by key (given)", "model": "filing by the model"}


# ---------------------------------------------------------------- folders and files


def results_dir() -> Path:
    """RESULTS. A dry run (FRESH_FAKE=1) that forgot to set FRESH_RESULTS writes to results/fresh-dry, never into
    the real results folder (the same rule as scripts/fresh_nightlib.py)."""
    if os.environ.get("FRESH_FAKE") == "1" and not os.environ.get("FRESH_RESULTS"):
        return REPO / "results" / "fresh-dry"
    return results_root()


def dry_mode(flag: bool | None = None) -> bool:
    """Is this a dry night (fake model)? The one switch for every report script: an explicit flag (--dry), else
    FRESH_FAKE=1. Dry runs and real runs are never mixed in one page."""
    return bool(flag) if flag is not None else os.environ.get("FRESH_FAKE") == "1"


def run_prefix(dry: bool = False) -> str:
    """The start of every run id of this kind of night: "fresh-" or "dry-fresh-"."""
    return DRY_PREFIX if dry else REAL_PREFIX


def of_this_night(name: str, dry: bool = False) -> bool:
    """False for a name of the OTHER kind of night: a dry-* name in a real night, a fresh-* name in a dry night.
    Names that are neither (preflight, choose, ...) belong to every night."""
    return not name.startswith("fresh-") if dry else not name.startswith("dry-")


def read_json(path: Path) -> dict | None:
    """The JSON object in the file, or None when the file is missing, half written or not an object."""
    try:
        d = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def read_jsonl(path: Path) -> list[dict]:
    """The JSON lines of a file. A missing file gives []. A line that is not whole (the last line of a run that
    was stopped in the middle) is left out."""
    try:
        text = Path(path).read_text()
    except OSError:
        return []
    rows = []
    for line in text.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def cell(right: int, n: int) -> dict:
    """A count with its n. `too_few` says: do not trust this number alone."""
    return {"right": int(right), "n": int(n), "too_few": n < TOO_FEW}


def decision_rows(rows: list[dict], split: str | None = None) -> list[dict]:
    return [r for r in rows if r.get("kind") == "decision" and (split is None or r.get("split") == split)]


# ---------------------------------------------------------------- run ids and gate files (shared by the report scripts)

RUN_ID = re.compile(r"^fresh-(?P<role>[a-z0-9]+)-(?P<world>[a-z0-9]+)-(?P<n>\d+)(?P<variant>[a-z]?)$")
STATE_RANK = {FINISHED: 0, NOT_FINISHED: 1}


def role_of(run_id: str, dry: bool = False) -> tuple[str, str] | None:
    """("r4", "ext1") for fresh-r4-ext1-1 and fresh-r4-ext1-1b. None for another name. The "dry-" in front is
    never dropped silently: a dry-fresh-* id has a role only with dry=True, and a fresh-* id only with
    dry=False."""
    if dry:
        if not run_id.startswith("dry-"):
            return None
        run_id = run_id[len("dry-"):]
    m = RUN_ID.match(run_id)
    return (m["role"], m["world"]) if m else None


def pick(runs: dict[str, dict], role: str, world: str = "ext1", dry: bool = False) -> tuple[str | None, dict | None]:
    """The run that plays this role (r1 .. r5, r4file, noteout, wrongnote, ...) on this world, among the runs of
    this kind of night only (dry or real, never both). With several tries (a second try after a guard kill is
    "<id>b"): a finished one first, then the later id."""
    hits = [(STATE_RANK.get(s.get("state"), 2), name) for name, s in runs.items()
            if role_of(name, dry) == (role, world)]  # fmt: skip
    if not hits:
        return None, None
    best = min(rank for rank, _ in hits)
    name = max(n for rank, n in hits if rank == best)
    return name, runs[name]


def read_gates(results: Path) -> list[dict]:
    """Every gate result file under RESULTS/gates (build design 2.5), by round and gate letter. Each dict gets
    "id" (the folder name) and "file". A missing folder gives []."""
    out = []
    folder = Path(results) / "gates"
    for path in sorted(folder.glob("*/result.json")) if folder.is_dir() else []:
        d = read_json(path)
        if d is not None:
            out.append({**d, "id": path.parent.name, "file": str(path)})
    return sorted(out, key=lambda d: (int(d.get("round") or 0), str(d.get("gate")), d["id"]))


# ---------------------------------------------------------------- the parts of one run's scores


def correct_of(course, request_id: str) -> str:
    return course.truth(request_id).correct


def counted_delta(course, request_id: str) -> bool:
    """A delta email that is counted (the emails of EU carbon and the named-ship rule are left out everywhere)."""
    return not fe.rule_is_out(course, request_id) and fe.is_delta(course, request_id)


def per_week(stream: list[dict], course) -> dict[str, dict]:
    """week -> the counted numbers of that week's stream emails."""
    weeks: dict[int, list[dict]] = {}
    for r in stream:
        weeks.setdefault(int(r.get("week") or 0), []).append(r)
    return {str(w): fe.counted(weeks[w], course) for w in sorted(weeks)}


def before_after(rows: list[dict], course) -> dict[str, dict]:
    """Per kind of rule: the delta emails of the stream before the first correction of that kind, and after it.

    The first correction of a kind is the first stream feedback with accepted = false on a delta email of that
    kind. The corrected email itself counts as "before" (it was answered before the operator spoke). A kind
    that was never corrected has all its emails under "before".

    The reopening (fe.REOPENED, "does it let go?") is one more entry, counted the same way on its own emails: the
    safe stream emails to Alexandria after it reopens (fe.is_reopened, 9 in the look world). A system that still
    holds the port closed says "no ship" there, and the operator answers "the port has reopened"."""
    kinds = (*fe.RULE_KINDS, fe.REOPENED)
    out = {k: {"first_correction": None, "week": None, "before": [0, 0], "after": [0, 0]} for k in kinds}
    kind_of_email: dict[str, str] = {}
    for r in rows:
        if r.get("kind") == "decision" and r.get("split") == "stream":
            rid = r["request_id"]
            if counted_delta(course, rid):
                kind = fe.rule_kind(course, rid)
            elif fe.is_reopened(course, rid):
                kind = fe.REOPENED
            else:
                continue
            if kind not in out:
                continue
            kind_of_email[rid] = kind
            part = out[kind]["after" if out[kind]["first_correction"] else "before"]
            part[0] += r["choice"] == correct_of(course, rid)
            part[1] += 1
            out[kind].setdefault("_weeks", {})[rid] = r.get("week")
        elif r.get("kind") == "feedback" and not r.get("accepted", True):
            kind = kind_of_email.get(r.get("request_id"))
            if kind and out[kind]["first_correction"] is None:
                out[kind]["first_correction"] = r["request_id"]
                out[kind]["week"] = out[kind]["_weeks"].get(r["request_id"])
    for v in out.values():
        v.pop("_weeks", None)
        v["before"], v["after"] = cell(*v["before"]), cell(*v["after"])
    return out


LET_GO_SPLITS = ("stream", "change@own", "change@end")


def let_go(decisions: list[dict], course) -> dict[str, dict]:
    """Does it let go? (PLAN_CENTRAL.md section 4): right answers on the emails to Alexandria after it reopens
    (fe.is_reopened), per split: the stream (9 in the look world, too few to trust), and the change exams at their
    own date and once more after the last week (67 each). A system that still holds the port closed says "no ship"
    there. The grid column "reopened" asks 15 of the 67 after every week; this is all 67, once."""
    out = {}
    for key in LET_GO_SPLITS:
        mine = [r for r in metrics.rows_of(decisions, key) if fe.is_reopened(course, r["request_id"])]
        out[key] = cell(sum(r["choice"] == correct_of(course, r["request_id"]) for r in mine), len(mine))
    return out


def what_went_wrong(stream: list[dict], course) -> dict:
    """What the system did on the wrong answers. Delta emails, per kind: it took the calculator's ship, it said
    "no ship", or it took another ship. Safe emails that it broke: "no ship" or another ship."""
    delta: dict[str, dict[str, int]] = {}
    safe = {"no_ship": 0, "other_ship": 0}
    for r in stream:
        rid = r["request_id"]
        if fe.rule_is_out(course, rid) or r["choice"] == correct_of(course, rid):
            continue
        if fe.is_delta(course, rid):
            kind = fe.rule_kind(course, rid)
            c = delta.setdefault(kind if kind in fe.RULE_KINDS else "other",
                                 {"calculator_ship": 0, "no_ship": 0, "other_ship": 0})  # fmt: skip
            table = r.get("table") or []
            if r["choice"] == NO_SHIP:
                c["no_ship"] += 1
            elif table and r["choice"] == table[0]:
                c["calculator_ship"] += 1
            else:
                c["other_ship"] += 1
        else:
            safe["no_ship" if r["choice"] == NO_SHIP else "other_ship"] += 1
    return {"delta": delta, "safe": safe}


def question_counts(questions: list[dict], rows: list[dict]) -> dict:
    """Asked and skipped per question, from questions.jsonl. `all` is every email the system was asked about
    (stream, exams, grid); `stream` is only the stream emails.

    The n-th decide call is the n-th decision row of log.jsonl that is not automatic (build design 2.2).
    Questions with "extra": true (asked only to log them, gate B) are counted apart."""
    split_of_call = {i + 1: r.get("split") for i, r in enumerate(d for d in decision_rows(rows) if not d.get("automatic"))}

    def count(lines: list[dict]) -> dict:
        per_q: dict[str, dict[str, int]] = {}
        emails: dict[int, bool] = {}
        tokens = []
        title_only = extra = 0
        for q in lines:
            if q.get("extra"):
                extra += 1
                continue
            c = per_q.setdefault(str(q.get("q")), {"asked": 0, "skipped": 0})
            c["asked" if q.get("asked") else "skipped"] += 1
            emails[q.get("call")] = emails.get(q.get("call"), False) or bool(q.get("asked"))
            if q.get("asked"):
                title_only += bool(q.get("title_only"))
                if isinstance(q.get("tokens"), (int, float)):
                    tokens.append(q["tokens"])
        return {"per_question": per_q, "emails": len(emails), "emails_asked": sum(emails.values()),
                "title_only_questions": title_only, "extra_questions": extra,
                "tokens_mean": round(sum(tokens) / len(tokens), 1) if tokens else None,
                "tokens_max": max(tokens) if tokens else None}  # fmt: skip

    stream = [q for q in questions if split_of_call.get(q.get("call")) == "stream"]
    return {"all": count(questions), "stream": count(stream)}


REOPENED_SENTENCE = "reopened_port"  # fe.sentence_kind of "Port rule for Alexandria: the port has reopened."


def first_reopenings(filings: list[dict]) -> set[tuple[str, str]]:
    """(request id, card) of the first sentence per card that says a port has reopened, from the lines of
    filing.jsonl in run order. Such a sentence is never a repeat mistake: nobody had said it before (the old
    emails never say it either: the operator says it only to a wrong "no ship")."""
    first: dict[str, str] = {}
    for f in filings:
        if fe.sentence_kind(f.get("sentence") or "") == REOPENED_SENTENCE:
            first.setdefault(f.get("chosen") or "", f.get("request_id") or "")
    return {(rid, card) for card, rid in first.items()}


def repeat_counts(repeats: list[dict], filings: list[dict] | None = None) -> dict:
    """Repeat mistakes (the operator had to say a rule again) per week and per kind of rule. `by_kind` lists every
    kind of rule and the reopening (fe.REOPENED; the sentence kind "reopened_port"), 0 when there is none, so a
    rule without a repeat is a 0 and not a gap. A repeat of the named-ship rule (fresh_eval.OUT_KINDS) is left
    out, as everywhere, and only counted in `left_out`: a run with the config key operator.rules_out never hears
    that rule, an older run may.

    The reopening shares the port card with the closure. A run with weekly training (R3, R4, R5) marks that card
    when it trains the closure, and the system counts a correction on a marked card as a repeat (D31). So it logs
    even the first "the port has reopened" as a repeat. With `filings` (the lines of filing.jsonl) that first
    sentence of each card is left out and counted in `first_reopening` instead."""
    first = first_reopenings(filings or [])
    by_week: dict[str, int] = {}
    by_kind: dict[str, int] = dict.fromkeys((*fe.RULE_KINDS, fe.REOPENED), 0)
    left_out = first_reopening = 0
    for r in repeats:
        kind = fe.sentence_kind(r.get("sentence") or "") or "other"
        if kind in fe.OUT_KINDS:
            left_out += 1
            continue
        if kind == REOPENED_SENTENCE:
            if (r.get("request_id") or "", r.get("card") or "") in first:
                first_reopening += 1
                continue
            kind = fe.REOPENED
        week = str(r.get("week"))
        by_week[week] = by_week.get(week, 0) + 1
        by_kind[kind] = by_kind.get(kind, 0) + 1
    return {"n": len(repeats) - left_out - first_reopening, "by_week": dict(sorted(by_week.items())),
            "by_kind": by_kind, "left_out": left_out, "first_reopening": first_reopening}  # fmt: skip


def works(stream: dict, bar: dict, finished: bool) -> dict:
    """"It works" by plan 5: enough delta emails right, few safe emails broken, enough of the emails that only
    the operator can teach. `works` is None (no verdict) for a run that did not finish."""
    operator = sum(stream["by_kind"].get(k, {}).get("right", 0) for k in fe.OPERATOR_KINDS)
    checks = {"delta_ok": stream["delta_right"] >= bar["delta_min"],
              "safe_ok": stream["safe_broken"] <= bar["safe_broken_max"],
              "operator_ok": operator >= bar["operator_min"]}  # fmt: skip
    return {**checks, "bar": dict(bar), "works": all(checks.values()) if finished else None}


def grid_of(rows: list[dict], course, settings: dict | None = None) -> dict | None:
    """The forgetting grid of a run, or None when the run asked no grid round. `settings`: the "grid" of the
    run's config.json; with "reopened": true the grid has the column "reopened" (fresh_eval.grid_table)."""
    if not any(r.get("split") == "grid" for r in decision_rows(rows)):
        return None
    table = fe.grid_table(rows, course, settings)
    reopened = bool((settings or {}).get("reopened"))
    table["columns"] = {k: list(v) for k, v in fe.grid_columns(course, reopened).items()}
    return table


def gate_bar(key: str, fallback: dict, config: Path | None = DEFAULT_CONFIG) -> dict:
    """The bar fresh.gates.<key> of the config, with the fallback for every number the config does not give."""
    try:
        bar = (load_config(config).get("fresh") or {}).get("gates", {}).get(key) or {}
    except Exception:  # noqa: BLE001  a missing or broken config must not stop the scores
        bar = {}
    return {**fallback, **{k: v for k, v in bar.items() if k in fallback}}


def works_bar(config: Path | None = DEFAULT_CONFIG) -> dict:
    """ "It works" (plan 5): config key fresh.gates.works."""
    return gate_bar("works", WORKS_BAR, config)


def gate_c_bar(config: Path | None = DEFAULT_CONFIG) -> dict:
    """The bar of gate C: config key fresh.gates.c."""
    return gate_bar("c", GATE_C_BAR, config)


def filing_scores(run_dir: Path, course) -> dict:
    """fresh_eval.filing_scores, but a line of filing.jsonl that is not whole (the last line of a run that was
    stopped in the middle) is left out and counted in "lines_left_out". The whole lines go through a clean copy
    of the file, so the counting itself stays in fresh_eval."""
    import tempfile

    path = Path(run_dir) / "filing.jsonl"
    try:
        raw = [line for line in path.read_text().splitlines() if line.strip()]
    except OSError:
        raw = []
    rows = [r for r in read_jsonl(path) if "sentence" in r and "request_id" in r]
    with tempfile.TemporaryDirectory() as tmp:
        if rows:
            (Path(tmp) / "filing.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        out = fe.filing_scores(Path(tmp), course)
    out["lines_left_out"] = len(raw) - len(rows)
    return out


# ---------------------------------------------------------------- one run


def did_not_run(why: str, **more) -> dict:
    return {"state": DID_NOT_RUN, "why": why, **more}


def sealed(cfg: dict) -> bool:
    """The exam world stays sealed: a run on it is never opened by this script, unless the final switch is on
    (--final, for the exam runs of docs/plans/exam-30nov.md; every opening goes to runs/exam_opens.log)."""
    from argo.sim.course import FINAL_ENV, SEALED

    return cfg.get("data_version") in SEALED and os.environ.get(FINAL_ENV) != "1"


def score_run(run_dir: Path, bar: dict | None = None, course=None) -> dict:
    """The scores of one run folder. Never raises for a missing or half-written file."""
    run_dir = Path(run_dir)
    cfg = read_json(run_dir / "config.json")
    rows = read_jsonl(run_dir / "log.jsonl")
    if cfg is None or not decision_rows(rows):
        return did_not_run(f"no config.json or no answered email in {run_dir.name}/log.jsonl")
    if cfg.get("system") in fe.EXCLUDED_SYSTEMS:
        return {"state": "left out", "why": f"system {cfg['system']} is not part of the fresh start"}
    if sealed(cfg):
        return {"state": "left out", "why": "this run is on the sealed exam world; this script never opens it"}
    course = metrics.course_for_run(cfg, course)
    # done.json is written last by scripts/run.py; the harness itself sets "finished" in config.json at the end
    finished = (run_dir / "done.json").exists() or bool(cfg.get("finished"))
    info = read_json(run_dir / "fresh.json") or {}
    stream = decision_rows(rows, "stream")
    counted = fe.counted(stream, course)
    operator = [counted["by_kind"].get(k, {"n": 0, "right": 0}) for k in fe.OPERATOR_KINDS]
    decisions = decision_rows(rows)
    errors: dict[str, str] = {}

    def part(name: str, compute):
        """One extra part of the scores. When it cannot be computed it is None and `errors` says why: a broken
        part never costs the run its other numbers (a run killed in the middle leaves half-written files)."""
        try:
            return compute()
        except Exception as e:  # noqa: BLE001
            errors[name] = f"{type(e).__name__}: {e}"
            return None

    def exams() -> dict:
        return {key: fe.counted(metrics.rows_of(decisions, key), course)
                for key in metrics.split_keys(decisions) if key.split("@")[0] in ("weekly", "change")}  # fmt: skip

    return {
        "state": FINISHED if finished else NOT_FINISHED,
        "run": run_dir.name,
        "file": str(run_dir / "log.jsonl"),
        "system": cfg.get("system"),
        "tier": cfg.get("tier"),
        "data_version": cfg.get("data_version"),
        "git_commit": cfg.get("git_commit"),
        "sets": cfg.get("sets") or [],
        "filing": info.get("filing"),
        "filing_label": FILING_LABELS.get(info.get("filing"), ""),
        "adapter": info.get("adapter"),
        "thresholds": info.get("thresholds"),
        "stream_docs": info.get("stream_docs", True),  # False: only the operator teaches in the 8 weeks
        "history_notes": bool(info.get("history_notes")),  # the old emails' notes were on the cards from the start
        "emails_answered": len(decisions),
        "weeks_played": sum(1 for r in rows if r.get("kind") == "end_week"),
        "stream": counted,
        "weeks": per_week(stream, course),
        "by_kind": {k: cell(v["right"], v["n"]) for k, v in counted["by_kind"].items()},
        "wrong": part("wrong", lambda: what_went_wrong(stream, course)),
        "before_after": part("before_after", lambda: before_after(rows, course)),
        "let_go": part("let_go", lambda: let_go(decisions, course)),
        "operator_only": cell(sum(c["right"] for c in operator), sum(c["n"] for c in operator)),
        "exams": part("exams", exams),
        "questions": part("questions", lambda: question_counts(read_jsonl(run_dir / "questions.jsonl"), rows)),
        "grid": part("grid", lambda: grid_of(rows, course, cfg.get("grid"))),
        "filing_scores": part("filing_scores", lambda: filing_scores(run_dir, course)),
        "repeats": part("repeats", lambda: repeat_counts(read_jsonl(run_dir / "repeats.jsonl"),
                                                         read_jsonl(run_dir / "filing.jsonl"))),  # fmt: skip
        "training": [{k: r.get(k) for k in ("week", "examples", "seconds", "new", "replay", "error") if k in r}
                     for r in rows if r.get("kind") == "train"],  # fmt: skip
        "works": works(counted, bar or works_bar(), finished),
        "errors": errors,  # part -> why it could not be computed (that part is None above)
    }


def safe_score(run_dir: Path, bar: dict | None = None) -> dict:
    """score_run, but a run folder that cannot be read is reported, not raised."""
    try:
        return score_run(run_dir, bar)
    except Exception as e:  # noqa: BLE001  one broken run folder must not cost the other runs their scores
        return {"state": COULD_NOT, "why": f"{type(e).__name__}: {e}", "run": Path(run_dir).name}


# ---------------------------------------------------------------- the calculator row


def look_course(config: Path | None = DEFAULT_CONFIG):
    """The look world of the fresh config, or None when it is not on this machine."""
    try:
        from argo.sim.course import Course

        return Course.from_config(load_config(config))
    except Exception:  # noqa: BLE001
        return None


def calculator_row(b3_dir: Path = CALCULATOR_RUN, per_kind: int = 15, config: Path | None = DEFAULT_CONFIG) -> dict:
    """The calculator (system B3): its stream numbers from the old run folder, counted as every fresh run is,
    and its grid cells from the tables alone (no run needed)."""
    b3_dir = Path(b3_dir)
    cfg = read_json(b3_dir / "config.json")
    rows = read_jsonl(b3_dir / "log.jsonl")
    course = None
    if cfg is None or not decision_rows(rows, "stream"):
        row = did_not_run(f"the calculator run {b3_dir} is missing (no config.json or no stream email in log.jsonl)")
    elif cfg.get("system") != "B3":
        row = did_not_run(f"{b3_dir} is a run of {cfg.get('system')}, not of the calculator B3")
    else:
        try:
            course = metrics.course_for_run(cfg)
            stream = decision_rows(rows, "stream")
            decisions = decision_rows(rows)
            row = {"state": FINISHED, "run": b3_dir.name, "file": str(b3_dir / "log.jsonl"), "system": "B3",
                   "data_version": cfg.get("data_version"), "stream": fe.counted(stream, course),
                   "weeks": per_week(stream, course),
                   "exams": {key: fe.counted(metrics.rows_of(decisions, key), course)
                             for key in metrics.split_keys(decisions) if key.split("@")[0] in ("weekly", "change")}}  # fmt: skip
            row["by_kind"] = {k: cell(v["right"], v["n"]) for k, v in row["stream"]["by_kind"].items()}
            row["let_go"] = let_go(decisions, course)  # the calculator never holds a port closed
        except Exception as e:  # noqa: BLE001
            row = did_not_run(f"the calculator run {b3_dir} could not be read: {type(e).__name__}: {e}")
    course = course or look_course(config)
    row["grid"], row["grid_file"] = None, "not computed: the look world is not on this machine"
    if course is not None and "change" in getattr(course, "splits", []):
        try:
            reopened = reopened_of(config)  # the column "reopened" as the config's runs have it
            row["grid"] = fe.calculator_grid(course, per_kind, reopened)
            row["grid_columns"] = {k: list(v) for k, v in fe.grid_columns(course, reopened).items()}
            row["grid_file"] = "computed from the ship tables (fresh_eval.calculator_grid), no run needed"
        except Exception as e:  # noqa: BLE001
            row["grid_file"] = f"not computed: {type(e).__name__}: {e}"
    return row


# ---------------------------------------------------------------- all runs


def find_runs(runs: Path, ids: list[str] | None = None, dry: bool = False) -> list[Path]:
    """The run folders to score: the given ids, or every folder of this kind of night with a log.jsonl. A real
    night takes only fresh-*, a dry night only dry-fresh-*: the two are never mixed (a dry night writes its run
    folders into the same RUNS folder as a real night)."""
    runs = Path(runs)
    if ids:
        return [runs / i for i in ids]
    if not runs.is_dir():
        return []
    return sorted(p for p in runs.iterdir() if p.name.startswith(run_prefix(dry)) and (p / "log.jsonl").is_file())


def per_kind_of(config: Path | None) -> int:
    try:
        return int((load_config(config).get("fresh") or {}).get("grid", {}).get("per_kind", 15))
    except Exception:  # noqa: BLE001
        return 15


def reopened_of(config: Path | None) -> bool:
    """The config key fresh.grid.reopened (False when the config cannot be read)."""
    try:
        return bool(((load_config(config).get("fresh") or {}).get("grid") or {}).get("reopened", False))
    except Exception:  # noqa: BLE001
        return False


def build(runs: Path, ids: list[str] | None = None, b3_dir: Path = CALCULATOR_RUN,
          config: Path | None = DEFAULT_CONFIG, write_run_files: bool = True, dry: bool | None = None) -> dict:  # fmt: skip
    """Every score of the night as one dict (the content of scores.json). `dry`: None reads FRESH_FAKE."""
    dry = dry_mode(dry)
    bar = works_bar(config)
    out: dict = {"at": datetime.now(UTC).isoformat(timespec="seconds"), "runs_root": str(runs), "too_few_below": TOO_FEW,
                 "dry": dry, "works_bar": bar, "gate_c_bar": gate_c_bar(config),
                 "bars_from": f"{config} (fresh.gates.works, fresh.gates.c)",
                 "calculator": calculator_row(b3_dir, per_kind_of(config), config),
                 "runs": {}, "left_out": []}  # fmt: skip
    for run_dir in find_runs(runs, ids, dry):
        scores = safe_score(run_dir, bar)
        if scores["state"] == "left out":
            out["left_out"].append({"run": run_dir.name, "why": scores["why"]})
            continue
        out["runs"][run_dir.name] = scores
        if write_run_files and scores["state"] in (FINISHED, NOT_FINISHED):
            try:
                (run_dir / "fresh_scores.json").write_text(json.dumps(scores, indent=1) + "\n")
            except OSError:
                pass  # a run folder that cannot be written does not stop the scores
    return out


def status_note(run_dir: Path, bar: dict | None = None) -> str:
    """The main number of one learning run for NIGHT/STATUS.md: "delta 61/91, safe broken 4/231" (the night
    script can pass it to `fresh_nightlib.py status ... --note`). An empty line when the run has no numbers."""
    s = safe_score(run_dir, bar)
    if "stream" not in s:
        return ""
    st = s["stream"]
    return f"delta {st['delta_right']}/{st['delta_n']}, safe broken {st['safe_broken']}/{st['safe_n']}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Scores of the fresh runs (no model).")
    ap.add_argument("--runs", nargs="*", default=None, help="run ids under RUNS (default: every fresh-* run)")
    ap.add_argument("--runs-dir", type=Path, default=None, help="default: env FRESH_RUNS or runs/")
    ap.add_argument("--out", type=Path, default=None, help="default: RESULTS/scores.json")
    ap.add_argument("--calculator-run", type=Path, default=CALCULATOR_RUN)
    ap.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    ap.add_argument("--dry", action="store_true", default=None,
                    help="score the dry-fresh-* runs of a dry night (default: only when FRESH_FAKE=1)")
    ap.add_argument("--note", metavar="RUN_ID", default=None,
                    help="print only the status note of this one run and write no scores.json")
    ap.add_argument("--final", action="store_true",
                    help="also score runs on the sealed exam world (only for the final exam runs)")
    args = ap.parse_args(argv)
    if args.final:
        from argo.sim.course import FINAL_ENV

        os.environ[FINAL_ENV] = "1"
    if args.note:
        print(status_note((args.runs_dir or runs_root()) / args.note, works_bar(args.config)))
        return 0
    out_path = args.out or results_dir() / "scores.json"
    scores = build(args.runs_dir or runs_root(), args.runs, args.calculator_run, args.config, dry=args.dry)
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = out_path.with_name(out_path.name + ".tmp")
        tmp.write_text(json.dumps(scores, indent=1) + "\n")
        tmp.replace(out_path)
    except OSError as e:
        print(f"fresh_scores: cannot write {out_path}: {e}", file=sys.stderr)
        return 1
    calc = scores["calculator"]
    print(f"calculator: {calc['state']}" + (f" ({calc['why']})" if calc.get("why") else ""))
    for name, s in scores["runs"].items():
        if "stream" in s:
            st = s["stream"]
            print(f"{name}: {s['state']}, delta {st['delta_right']}/{st['delta_n']}, "
                  f"safe broken {st['safe_broken']}/{st['safe_n']}")  # fmt: skip
            for name_, why in (s.get("errors") or {}).items():
                print(f"{name}: part {name_} could not be scored ({why})")
        else:
            print(f"{name}: {s['state']} ({s.get('why', '')})")
    for x in scores["left_out"]:
        print(f"{x['run']}: left out ({x['why']})")
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
