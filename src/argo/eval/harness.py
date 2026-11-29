"""The loop: play a split day by day in time order and write the shared run format (docs/NIGHT_RUN.md P3, B4.7).

    runs/<run_id>/config.json   what ran (system, tier, git commit, config hash, model, data version, splits, times)
    runs/<run_id>/log.jsonl     one JSON object per line, in time order: decision, feedback, notebook, train, end_week
    runs/<run_id>/done.json     written last; scripts/queue.py skips a job whose done.json or scores.json exists

Order of calls (argo.interfaces.System):
    start(handbook, history train, documents and news before the first day)
    retention round 0 (full tier)
    per day: begin_day -> per email in received_at order: decide -> log -> (stream only) operator -> learn
             -> end_day; after the last day of a week: end_week, then retention after weeks 4 and 8
             (only for systems with brain_changes = True)
    full tier on a world with change exams (docs/DATA_EXT.md): every change exam email is asked on its own date,
             in time order with the stream and weekly emails (round "own"); after the last week, the emails of the
             changes that still hold at the end are asked once more (round "end"). Alexandria closed is not
             asked again: the port reopens in week 6, so its old answer no longer holds.
             The system and the log see only the public id of a change exam email (REQ-9xxxx, never the file id
             CHG-xxxx, which would tell it is an exam); the eval side maps it back with Course.hidden_id.

Visibility (lead decision): a news item or document is visible to an email when available_at <= received_at.
So begin_day can be called more than once per date: first before the day's first email with the items available
by then (and the day's request lists), then again with only the newly available items (empty request lists) just
before the first email that may see them, and once more before end_day for items after the last email.

An email with no feasible ship is answered NO_SHIP by the harness, the system is not asked (automatic=true), and
there is no feedback. Exams (weekly, retention, change, dev) never get feedback and never reach learn(). The hidden reason code never leaves the
operator wrapper: only accepted, final choice and message are logged and passed on.

Fresh start (docs/plans/fresh-build-design.md 1.8):
    tier "gate"  stream and weekly probes of the 8 weeks, no change exams and no retention (gate C).
    tier "tiny"  the smoke step: history/dev in time order, WITH operator feedback (old emails, so no test-week
                 email is spent), stopped after 10 emails that were really asked; then one grid round "smoke" on 6
                 exam emails, without feedback.
    grid round   full tier, world with change exams, system with grid_after_week = True: after every week the
                 same small set of exam emails (argo.eval.fresh_eval.grid_set) is asked again, split "grid", round
                 "after<week>", never with feedback. The log clock is put back after the round.
    rules out    a course made with the config key operator.rules_out (PLAN_ABLATION.md change 8, decision of
                 28 Nov): EU carbon and the named-ship rule are out. An email that one of them decides
                 (fresh_eval.rule_is_out) is asked and logged as always, but gets no feedback, like an exam email:
                 no feedback row and no learn(). The same for a reply that would state such a rule
                 (fresh_eval.says_out_rule: a system offers Elbe Trader to Maghreb Milling on another email). So
                 no note about them reaches a card. config.json gets "rules_out": true and, at the end,
                 "no_feedback": the ids of these emails. The course also hands over no EU ETS memo
                 (argo.sim.course.Course.is_out_memo). Without the key nothing changes.

Optional system hooks, read with getattr so that simple systems need nothing:
    set_run_dir(run_dir)                 called once, right after the run folder is made, before start()
    grid_after_week: bool                ask the grid after every week (full tier)
    grid_per_kind: int                   emails per kind of rule in the grid (default 15)
    grid_reopened: bool                  the grid also has the column "Alexandria after it reopens"
                                         (fresh_eval.REOPENED, config key fresh.grid.reopened; default False).
                                         config.json then gets "grid": {"per_kind", "reopened"}, so the scores
                                         know the column's emails
    brain_changes: bool                  retention after weeks 4 and 8 too
    last_notebook_ids: list[str]         notebook entries the last decide used
    notebook_events() -> list[dict]      {"op": "add"|"retire", "entry": {...}} since the last call
    train_events() -> list[dict]         {"week", "examples", "seconds", "adapter"} since the last call
"""

from __future__ import annotations

import json
import subprocess
import time
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

from argo.config import DEFAULT_CONFIG, REPO, config_hash, merged_hash
from argo.eval import fresh_eval
from argo.schemas import NO_SHIP, Day, Decision, Document, NewsItem, Request
from argo.sim.course import ts

TIERS = {
    "smoke": {"splits": ["stream", "weekly"], "weeks": 2},
    "dev": {"splits": ["dev"], "weeks": 0},
    "full": {"splits": ["stream", "weekly", "retention"], "weeks": 8},
    "gate": {"splits": ["stream", "weekly"], "weeks": 8},  # gate C and the untrained test: no change exams
    "tiny": {"splits": ["dev"], "weeks": 0, "max_emails": 10, "grid_max": 6},  # the smoke step
}
CHANGE_TIERS = ("full",)
"""Tiers that ask the change exams when the world has them (B4.7)."""
RETENTION_AFTER = (4, 8)
TRAIN_EXTRA = ("new", "routed_copies", "replay", "train_seconds", "error", "moved_examples", "moves", "dropped_long", "notebook_size", "surprise_copies")


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def git_commit() -> str:
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True,
                             check=True).stdout.strip()  # fmt: skip
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "scripts", "configs"], cwd=REPO,
                               capture_output=True, text=True).stdout.strip()  # fmt: skip
        return sha + ("+dirty" if dirty else "")
    except (OSError, subprocess.SubprocessError):
        return "unknown"


class RunLog:
    """Appends JSON lines to runs/<id>/log.jsonl and remembers the simulated clock for notebook events."""

    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")
        self.clock: datetime | None = None
        self.lines = 0

    def write(self, record: dict) -> None:
        with self.path.open("a") as f:
            f.write(json.dumps(record) + "\n")
        self.lines += 1


class Harness:
    def __init__(self, system, course, operator=None, log: RunLog | None = None):
        self.system = system
        self.course = course
        self.operator = operator
        self.log = log
        self.feedback_splits: tuple[str, ...] = ("stream",)  # the splits whose emails get operator feedback
        self.max_asked: int | None = None  # tier "tiny": stop after this many emails that were really asked
        self.asked = 0  # feedback-split emails the system was asked so far (automatic ones do not count)
        self.rules_out = bool(getattr(course, "rules_out", False))  # operator.rules_out: see the module text
        self.no_feedback: list[str] = []  # with rules_out: the emails that got no feedback (stream_email)

    def full(self) -> bool:
        return self.max_asked is not None and self.asked >= self.max_asked

    # ------------------------------------------------------------------ hooks
    def _drain(self) -> None:
        for ev in getattr(self.system, "notebook_events", lambda: [])() or []:
            at = self.log.clock.isoformat() if self.log.clock else None
            rec = {"kind": "notebook", "op": ev["op"], "entry": ev["entry"], "at": at}
            if ev.get("reason"):  # e.g. "moved to brain" (V4c-move)
                rec["reason"] = ev["reason"]
            self.log.write(rec)
        for ev in getattr(self.system, "train_events", lambda: [])() or []:
            extra = {k: ev[k] for k in TRAIN_EXTRA if k in ev}  # optional details (V4b, V4c)
            self.log.write({"kind": "train", "week": ev["week"], "examples": ev["examples"],
                            "seconds": ev["seconds"], "adapter": ev["adapter"], **extra})  # fmt: skip

    # ------------------------------------------------------------------ one email
    def ask(self, request: Request, split: str, week: int | None, round_: str | None = None) -> Decision:
        """Decide one email and log the decision. The system is not asked when no ship can do it."""
        self.log.clock = request.received_at
        t0 = time.perf_counter()
        if request.automatic:
            decision = Decision(request_id=request.request_id, system=self.system.name, ranking=[NO_SHIP])
            notebook_ids: list[str] = []
        else:
            decision = self.system.decide(request)
            notebook_ids = list(getattr(self.system, "last_notebook_ids", []) or [])
            if decision.request_id != request.request_id:
                raise ValueError(f"{self.system.name} answered {decision.request_id} for {request.request_id}")
        seconds = time.perf_counter() - t0
        rec = {
            "kind": "decision", "split": split, "request_id": request.request_id,
            "received_at": request.received_at.isoformat(), "week": week, "choice": decision.ranking[0],
            "ranking": list(decision.ranking), "table": [q.vessel_id for q in request.table],
            "automatic": request.automatic, "seconds": round(seconds, 4), "notebook_ids": notebook_ids,
        }  # fmt: skip
        if round_ is not None:  # change exams: "own" (at its date) or "end" (after the last week)
            rec["round"] = round_
        self.log.write(rec)
        self._drain()
        return decision

    def stream_email(self, request: Request, split: str = "stream", week: int | None = None) -> None:
        """Ask, save the answer, and only then let the operator reply (score before feedback). With `rules_out`
        an email of a rule that is out, or a reply about such a rule, gives no feedback (see the module text)."""
        decision = self.ask(request, split, request.week if split == "stream" else week)
        if request.automatic:
            return
        self.asked += 1
        if self.rules_out and fresh_eval.rule_is_out(self.course, request.request_id):
            self.no_feedback.append(request.request_id)
            return
        record = self.operator.feedback(decision)  # the reason code stays in the FeedbackRecord, here
        if self.rules_out and fresh_eval.says_out_rule(record.feedback.message, record.reason_code):
            self.no_feedback.append(request.request_id)
            return
        fb = record.feedback
        self.log.write({"kind": "feedback", "request_id": fb.request_id, "accepted": fb.accepted,
                        "final": fb.correct, "message": fb.message})  # fmt: skip
        self.system.learn(request, fb)
        self._drain()

    # ------------------------------------------------------------------ one day
    def play_day(self, day: Day, stream_split: str | None, probe_split: str | None,
                 changes: Sequence[Request] = ()) -> None:  # fmt: skip
        """Emails of the day in received_at order (stream, then probe, then change exam at the same second), items
        released by available_at <= received_at. `changes` are this day's change exam emails (round "own"); they
        are not in the Day the system gets, so systems see them only through decide()."""
        emails = [(q.received_at, 0, i, q, stream_split) for i, q in enumerate(day.requests)]
        emails += [(q.received_at, 1, i, q, probe_split) for i, q in enumerate(day.probes)]
        emails += [(q.received_at, 2, i, q, "change") for i, q in enumerate(changes)]
        emails.sort(key=lambda e: e[:3])
        news: list[NewsItem] = sorted(day.news, key=lambda n: n.available_at)
        docs: list[Document] = sorted(day.documents, key=lambda d: d.available_at)
        first = True
        start = datetime.combine(day.date, datetime.min.time(), UTC)

        def release(at: datetime | None) -> None:
            nonlocal news, docs, first
            n = [x for x in news if at is None or x.available_at <= at]
            d = [x for x in docs if at is None or x.available_at <= at]
            if not (first or n or d):
                return
            news = [x for x in news if x not in n]
            docs = [x for x in docs if x not in d]
            self.log.clock = max([start, *(x.available_at for x in n + d)])
            self.system.begin_day(Day(date=day.date, week=day.week, news=n, documents=d,
                                      requests=day.requests if first else [], probes=day.probes if first else []))  # fmt: skip
            first = False
            self._drain()

        for at, _, _, q, split in emails:
            if self.full():
                break
            release(at)
            if split in self.feedback_splits:
                self.stream_email(q, split)
            elif split == "change":
                self.ask(q, "change", day.week, "own")
            else:
                self.ask(q, split, day.week if split == "weekly" else None)
        release(None)
        self.log.clock = start + timedelta(days=1)
        self.system.end_day(day.date)
        self._drain()

    def exam(self, requests: Sequence[Request], split: str, week: int | None, round_: str | None = None) -> None:
        for r in requests:
            self.ask(r, split, week, round_)


def change_exam_plan(course, days: Sequence[Day]) -> tuple[dict, list[Request]]:
    """The change exam emails by date (round "own") and the ones asked again after the last week (round "end":
    changes whose period has no end, from Course.change_periods). Eval side: reads the hidden change names."""
    if "change" not in getattr(course, "splits", []):
        return {}, []
    played = {d.date: d.week for d in days}
    holds_at_end = {name for name, (_, end) in course.change_periods().items() if end is None}
    by_date: dict = {}
    end_round = []
    for q in course.requests("change"):
        d = q.received_at.date()
        if d not in played:
            raise ValueError(f"{q.request_id}: change exam on {d}, outside the played stream days")
        if q.week != played[d]:
            raise ValueError(f"{q.request_id}: week {q.week} but day {d} is week {played[d]}")
        by_date.setdefault(d, []).append(q)
        if course.change_info(q.request_id)["change"] in holds_at_end:
            end_round.append(q)
    return by_date, end_round


def dev_days(course) -> list[Day]:
    """history/dev as days (week 0), with the news and documents of the dev month by date."""
    start, end = (ts(x) for x in course.manifest["periods"]["history_dev"])
    reqs = course.requests("dev")
    far = ts("2100-01-01T00:00:00Z")
    all_news, all_docs = course.news_at(far), course.documents_at(far)
    out, d = [], start
    while d < end:
        nxt = d + timedelta(days=1)
        out.append(Day(date=d.date(), week=0, requests=[q for q in reqs if d <= q.received_at < nxt], probes=[],
                       news=[n for n in all_news if d <= n.available_at < nxt],
                       documents=[x for x in all_docs if d <= x.available_at < nxt]))  # fmt: skip
        d = nxt
    return out


def grid_round(h: Harness, grid: Sequence[Request], week: int, round_: str) -> None:
    """Ask the grid emails once, without feedback, and put the log clock back (D13): the grid emails carry their
    own dates, and what comes after the round must not be dated by them."""
    saved = h.log.clock
    h.exam(grid, "grid", week, round_)
    h.log.clock = saved


def play(system, course, operator, run_dir: Path, tier: str, run_id: str, model: str | None = None,
         cfg_path: Path = DEFAULT_CONFIG, cfg: dict | None = None) -> dict:  # fmt: skip
    """Play one tier with one system and write config.json and log.jsonl. Returns the config dict.
    `cfg` is the merged config the run really used (after `extends` and --set); its hash goes into config.json."""
    if tier not in TIERS:
        raise ValueError(f"tier must be one of {sorted(TIERS)}")
    spec = TIERS[tier]
    splits = list(spec["splits"])
    if tier in CHANGE_TIERS and "change" in getattr(course, "splits", []):
        splits.append("change")
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    hook = getattr(system, "set_run_dir", None)  # once, before any start(): the system may write its own files
    if callable(hook):
        hook(run_dir)
    config = {
        "run_id": run_id, "system": system.name, "tier": tier, "git_commit": git_commit(),
        "config_hash": config_hash(cfg_path), "model": model, "data_version": course.manifest["version"],
        "splits": splits, "started": now_iso(), "finished": None,
    }  # fmt: skip
    if cfg is not None:  # config_hash sees only the last file; this one sees the whole merged config
        config["config_merged_hash"] = merged_hash({k: v for k, v in cfg.items() if not k.startswith("_")})
        config["sets"] = list(cfg.get("_sets") or [])
        config["sets_new_keys"] = list(cfg.get("_new_keys") or [])  # keys a --set had to make: maybe a typo
    if getattr(course, "rules_out", False):  # operator.rules_out: EU carbon and the named-ship rule are out
        config["rules_out"] = True
    has_changes = "change" in getattr(course, "splits", [])
    want_grid = has_changes and bool(getattr(system, "grid_after_week", False))
    grid_per_kind = getattr(system, "grid_per_kind", 15)
    grid_reopened = bool(getattr(system, "grid_reopened", False))
    if tier in CHANGE_TIERS and want_grid and grid_reopened:  # the scores rebuild the column from these two
        config["grid"] = {"per_kind": grid_per_kind, "reopened": True}
    describe = getattr(course, "describe", None)
    if callable(describe):  # which world: argo.eval.metrics scores the run against this same world
        d = describe()
        config["data_dir"], config["sim_dir"] = d["data_dir"], d["sim_dir"]
    (run_dir / "config.json").write_text(json.dumps(config, indent=1))
    log = RunLog(run_dir / "log.jsonl")
    h = Harness(system, course, operator, log)

    if tier in ("dev", "tiny"):
        first = ts(course.manifest["periods"]["history_dev"][0])
        docs = [d for d in course.documents_at(first) if d.available_at < first]
        news = [n for n in course.news_at(first) if n.available_at < first]
        system.start(course.handbook, course.history("train"), docs, news)
        h._drain()
        if tier == "tiny":  # old emails with feedback, then stop early
            h.feedback_splits = ("stream", "dev")
            h.max_asked = spec["max_emails"]
        for day in dev_days(course):
            if h.full():
                break
            h.play_day(day, stream_split="dev", probe_split=None)
        if tier == "tiny" and want_grid:
            grid_round(h, fresh_eval.grid_set(course, 1)[: spec["grid_max"]], 0, "smoke")
    else:
        docs, news = course.before_stream()
        system.start(course.handbook, course.history("train"), docs, news)
        h._drain()
        retention = course.requests("retention") if "retention" in spec["splits"] else []
        if retention:
            h.exam(retention, "retention", 0)
        days = [d for d in course.days() if d.week <= spec["weeks"]]
        changes, change_end = change_exam_plan(course, days) if "change" in splits else ({}, [])
        grid: list[Request] = []
        if tier in CHANGE_TIERS and want_grid:  # built once; the same emails after every week
            grid = fresh_eval.grid_set(course, grid_per_kind, reopened=grid_reopened)
        for i, day in enumerate(days):
            h.play_day(day, stream_split="stream", probe_split="weekly", changes=changes.get(day.date, []))
            last_of_week = i + 1 == len(days) or days[i + 1].week != day.week
            if last_of_week:
                system.end_week(day.week)
                h._drain()
                log.write({"kind": "end_week", "week": day.week, "at": log.clock.isoformat()})
                if grid:
                    grid_round(h, grid, day.week, f"after{day.week}")
                if retention and day.week in RETENTION_AFTER and getattr(system, "brain_changes", False):
                    h.exam(retention, "retention", day.week)
        if change_end:
            h.exam(change_end, "change", days[-1].week, "end")

    if h.rules_out:
        config["no_feedback"] = list(h.no_feedback)
    config["finished"] = now_iso()
    (run_dir / "config.json").write_text(json.dumps(config, indent=1))
    return config


def quick_scores(run_dir: Path, course) -> dict:
    """Top-1 percent right per split (and retention round), from log.jsonl plus the hidden truth. Eval side only;
    the full scores are argo.eval.metrics. Used for gate checks and the done marker."""
    hits: dict[str, list[int]] = {}
    for line in (Path(run_dir) / "log.jsonl").read_text().splitlines():
        rec = json.loads(line)
        if rec["kind"] != "decision":
            continue
        key = rec["split"]
        if key == "retention":
            key = f"retention@{rec['week']}"
        elif key in ("change", "grid"):
            key = f"{key}@{rec.get('round')}"
        a = hits.setdefault(key, [0, 0])
        a[0] += rec["choice"] == course.truth(rec["request_id"]).correct
        a[1] += 1
    return {k: {"n": n, "right": r, "pct": round(100 * r / n, 1)} for k, (r, n) in sorted(hits.items())}
