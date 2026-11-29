"""The smoke step: every code path of the night once, with the real model, in a few minutes (build design 5.7 H5).

    .venv/bin/python scripts/guard.py --name fresh-smoke -- \
        .venv/bin/python scripts/fresh_smoke.py --out runs/fresh-night/smoke.json
    PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/fresh_smoke.py --out /tmp/x/smoke.json --fake

It is the first step of the real night, while a person is still awake. It answers two questions: does every
part work with the real model, and how fast is this laptop tonight? The night plans its time from the speeds.

The eight parts, in this order (a part that fails stops the smoke step):

1. tiny     10 old emails (history/dev) with operator feedback and one round of 6 exam emails without
            feedback, with F-R2, plain operator speech and filing by the model, on the untrained model.
2. train    20 made-up practice cases, 20 training steps through the real trainer. Gives an adapter.
3. adapter  load that adapter and ask 3 questions.
4. weekly   an F-R4 system with that adapter, started on the public history. One old request (from history),
            one made-up correction, then the end of week 1: one weekly training, the new adapter is loaded and
            one question is asked with it.
5. filing   the model files that correction once (file_by_model).

Parts 1 to 5 call the library. Parts 6 to 8 run the night's own scripts, as separate programs, with the same
flags as the night (only the run ids, the sizes and the tier are small), so their command-line glue (flags,
config, folders, done files, chosen.json) has run with the real model before anybody leaves:

6. practice `fresh_practice.py --round 1 --cases 20`: the wall, the token count, about 20 training steps.
7. gates    `fresh_gate.py` gate A (12 made-up cases, 4 made-up corrections), gate B (`--config
            configs/fresh_gateb.yaml --tier tiny`), gate C (`--system F-GIVEN --thresholds-from` that gate B,
            `--tier tiny`), all with the adapter of part 6; then `fresh_nightlib.py choose`, which must name that
            adapter in chosen.json. Whether a gate passes does not matter here (on 10 emails it says little).
8. run      `run.py --system F-R4 --tier tiny --config configs/fresh_look.yaml --runs-dir ...`: a learning run
            that reads chosen.json (adapter and lines) the way the night's runs do.

They are not started through scripts/guard.py: the smoke step already runs inside the guard, and a guard inside
a guard would wait for its own lock. Their folders are `scripts/runs/` and `scripts/results/` in the work folder
(the env vars FRESH_RUNS and FRESH_RESULTS point there), their output is `scripts/<name>.out`. Each call has a time
limit of SCRIPT_MAX_SEC; a call that runs over is stopped with everything it started. The tier "tiny" has no end
of a week, so the weekly training is proven by part 4, not by part 8.

Only old emails get feedback here (history/dev and one history request). No test-week email is spent (D29).

It writes one file, smoke.json:

    sec_per_question     seconds of one yes/no question (mean over every question of the smoke step)
    questions_per_email  questions per email that the system was asked (part 1)
    sec_per_train_step   seconds of one training step: the wall time of the trainer of part 2, less the
                         shortest model load seen so far (the trainer is a child process that loads the model
                         first), over the 20 steps. It is worked out again after part 3, whose load is a warm
                         one like the child's. The child's Python start and adapter save stay in, so the number
                         is a little too high rather than too low (the night then cuts a little early, it does
                         not run over). details.train has the pieces, also the upper bound with no load taken off.
    sec_model_load       seconds to load the model (mean over the loads)
    parts                {part name: seconds}
    failed               null, or "<part>: <error>" (then the exit code is 1 and the night stops). While the
                         step runs the file says "not finished ...", so a step that was killed from outside
                         also leaves a file that is not a pass.

plus a few counts under "counts" and the details of each part under "details". The work files go into the
folder `smoke/` next to smoke.json, not into runs/. At the start the step deletes only its own four folders
there (tiny/, train/, weekly/, scripts/). When the work folder holds anything else, the step stops with "setup: ..." and
deletes nothing (so `--work` on a wrong folder cannot wipe a night).

A real run loads a model and trains: start it through scripts/guard.py. `--fake` loads no model and starts no
training (for the tests; the speeds are then close to 0 and the night does not plan with them).
Never point a `--fake` run at the night folder: its smoke.json says `failed: null`, and the night would then
skip the real smoke step. The step warns on stderr when a fake run writes outside a temp folder.
"""

from __future__ import annotations

import os
import sys

if __name__ == "__main__":  # scripts/queue.py would shadow the standard library's queue (as in scripts/run.py)
    sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
if "--fake" in sys.argv[1:]:  # first thing, before any import that could load a model
    os.environ["ARGO_FRESH_FAKE"] = "1"

import argparse  # noqa: E402
import copy  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from dataclasses import dataclass, field  # noqa: E402
from datetime import UTC, datetime  # noqa: E402
from pathlib import Path  # noqa: E402

from argo.config import REPO, apply_sets, load_config  # noqa: E402

DEFAULT_CONFIG = REPO / "configs" / "fresh_filing.yaml"  # plain operator, filing by the model
FAKE_ENV = "ARGO_FRESH_FAKE"
PARTS = ("tiny", "train", "adapter", "weekly", "filing", "practice", "gates", "run")
TRAIN_CASES = 20  # part 2: 20 cases, one epoch = 20 training steps
WEEKLY_MAX_CASES = 20  # part 4: fresh.weekly.max_cases
ADAPTER_QUESTIONS = 3  # part 3
NOT_FINISHED = "not finished: the smoke step was still running"  # in smoke.json until the last part is done
SEED_OFFSET = 9100  # the made-up cases of the smoke step: seeds.global + 9100
OWN_FOLDERS = ("tiny", "train", "weekly", "scripts")  # what the step makes in its work folder, all it may delete
# Parts 6 to 8: the night's scripts on a few emails (night: configs/fresh_look.yaml is $CFG).
NIGHT_CONFIG = "configs/fresh_look.yaml"
GATE_B_CONFIG = "configs/fresh_gateb.yaml"
SCRIPT_TIER = "tiny"  # gates B and C and the learning run: 10 old emails with feedback, 6 exam emails without
SCRIPT_CASES = 20  # part 6: --cases 20, one epoch = about 20 training steps
GATE_A_CASES, GATE_A_FILING = 12, 4  # part 7: gate A on 12 made-up cases and 4 made-up corrections
SCRIPT_MAX_SEC = 300  # one script call; the whole smoke step has 20 minutes in the night
IDS = {"practice": "smoke-practice-1", "A": "smoke-gatea-1", "B": "smoke-gateb-1", "C": "smoke-gatec-1",
       "run": "smoke-r4-1"}  # fmt: skip
IGNORED = (".DS_Store",)  # the macOS Finder file: not ours, but no reason to stop


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def is_fake() -> bool:
    return os.environ.get(FAKE_ENV) == "1"


# ---------------------------------------------------------------------------- the stopwatch


@dataclass
class Clock:
    """Counts model loads and questions, and the seconds they took."""

    loads: int = 0
    load_sec: float = 0.0
    load_min: float | None = None  # the shortest load so far (a warm load; the first load of the night is cold)
    questions: int = 0
    question_sec: float = 0.0

    def note_load(self, sec: float) -> None:
        self.loads += 1
        self.load_sec += sec
        self.load_min = sec if self.load_min is None else min(self.load_min, sec)


class TimedModel:
    """A score model with a stopwatch on every question. Everything else goes to the model inside."""

    def __init__(self, inner, clock: Clock):
        self.inner, self.clock = inner, clock
        self.name = getattr(inner, "name", "model")

    def p_first(self, prompt: str, cont: str, a: str, b: str) -> float:
        t0 = time.perf_counter()
        try:
            return self.inner.p_first(prompt, cont, a, b)
        finally:
            self.clock.questions += 1
            self.clock.question_sec += time.perf_counter() - t0

    def count_tokens(self, prompt: str, answer: str = " yes") -> int:
        return self.inner.count_tokens(prompt, answer)

    def close(self) -> None:
        self.inner.close()


def timed_factory(factory, clock: Clock):
    """Wrap a model factory (adapter -> model): each call is one counted model load."""

    def load(adapter):
        t0 = time.perf_counter()
        model = factory(adapter)
        clock.note_load(time.perf_counter() - t0)
        return TimedModel(model, clock)

    return load


def free_memory() -> None:
    """One model at a time: drop the MLX buffers of a closed model. Not needed (and not called) in a dry run."""
    if not is_fake():
        from argo.models.brain import free_model

        free_model()


# ---------------------------------------------------------------------------- what the parts share


@dataclass
class Smoke:
    cfg: dict
    cfg_path: Path
    course: object
    work: Path
    clock: Clock = field(default_factory=Clock)
    details: dict = field(default_factory=dict)  # part name -> what it saw
    measured: dict = field(default_factory=dict)  # the speed keys of smoke.json that are known so far
    cases: list = field(default_factory=list)  # the practice cases of part 2
    adapter: str | None = None  # the adapter of part 2
    system: object = None  # the F-R4 system of part 4 (part 5 uses its model and its names)
    request: object = None  # the history request of part 4
    feedback: object = None  # the made-up correction of part 4
    proposed: str = ""  # what the system answered for that request
    script_adapter: str | None = None  # the adapter that fresh_practice.py made in part 6

    @property
    def runs(self) -> Path:
        """FRESH_RUNS of the scripts of parts 6 to 8."""
        return self.work / "scripts" / "runs"

    @property
    def results(self) -> Path:
        """FRESH_RESULTS of the scripts of parts 6 to 8."""
        return self.work / "scripts" / "results"

    @property
    def seed(self) -> int:
        return int((self.cfg.get("seeds") or {}).get("global", 0)) + SEED_OFFSET

    def with_fresh(self, **keys) -> dict:
        """A copy of the config with some keys of the `fresh` section replaced ("weekly" is merged)."""
        cfg = copy.deepcopy(self.cfg)
        fresh = cfg.setdefault("fresh", {})
        for key, value in keys.items():
            if key == "weekly":
                fresh["weekly"] = {**(fresh.get("weekly") or {}), **value}
            else:
                fresh[key] = value
        return cfg


def read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def tiny_counts(run_dir: Path) -> dict:
    """What part 1 did, from its log files: emails the system was asked (old ones and grid ones), feedback
    lines, questions really asked. Also the ids of every email that got feedback and of every old email."""
    log = read_jsonl(run_dir / "log.jsonl")
    asked = [r for r in log if r["kind"] == "decision" and not r["automatic"]]
    old_ids = {r["request_id"] for r in log if r["kind"] == "decision" and r["split"] == "dev"}
    feedback_ids = [r["request_id"] for r in log if r["kind"] == "feedback"]
    questions = [q for q in read_jsonl(run_dir / "questions.jsonl") if q.get("asked")]
    return {
        "emails": len(asked),
        "old_emails": sum(r["split"] == "dev" for r in asked),
        "grid_emails": sum(r["split"] == "grid" for r in asked),
        "feedback": len(feedback_ids),
        "corrections": sum(r["kind"] == "feedback" and not r["accepted"] for r in log),
        "questions": len(questions),
        "filing_lines": len(read_jsonl(run_dir / "filing.jsonl")),
        "feedback_not_old": sorted(set(feedback_ids) - old_ids),
    }


def pick_request(history) -> object:
    """The first history request with at least two ships in its table (the correction needs two)."""
    for record in history:
        if len(record.request.table) >= 2:
            return record.request
    raise RuntimeError("no history request with two ships in its table")


def made_up_correction(request, proposed: str):
    """The correction of part 4: "Customer rule for <customer>: they do not take <bad>. Take <good>."
    `bad` is the ship the system answered (the first table ship when it answered no ship), `good` is the
    first other ship of the table. So the correction always fits the answer it corrects."""
    from argo.schemas import Feedback

    bad = next((q for q in request.table if q.vessel_id == proposed), request.table[0])
    good = next(q for q in request.table if q.vessel_id != bad.vessel_id)
    message = f"Customer rule for {request.customer}: they do not take {bad.name}. Take {good.name}."
    return Feedback(request_id=request.request_id, accepted=False, correct=good.vessel_id, message=message)


def train_step_speed(seconds: float, iters: int, load: float) -> float:
    """Seconds of one training step: the trainer's wall time less one model load, over the steps. When the
    load is as long as the whole time (it cannot be right then), the whole time is used."""
    net = seconds - load if seconds - load > 0 else seconds
    return round(net / max(iters, 1), 4)


def set_train_speed(s: Smoke) -> None:
    """Work out sec_per_train_step from the numbers of part 2 and the shortest model load seen so far.

    The trainer is a child process that loads the model first (a warm load: part 1 had the model in memory just
    before). The only load known right after part 2 is the cold first load of the night, which can be much
    longer. So this is called again after part 3, whose load is warm. (The training log has no usable speed:
    this mlx_lm prints tokens per second as a whole number and the token count in steps of 100.)"""
    train = s.details.get("train")
    if not train:
        return
    load = s.clock.load_min or 0.0
    s.measured["sec_per_train_step"] = train_step_speed(train["seconds"], train["iters"], load)
    train["load_taken_off"] = round(load, 2)
    train["sec_per_step_whole"] = train_step_speed(train["seconds"], train["iters"], 0.0)  # upper bound


# ---------------------------------------------------------------------------- the five parts


def part_tiny(s: Smoke) -> None:
    """10 old emails with feedback and 6 grid emails without, F-R2 on the untrained model."""
    from argo.eval.harness import play
    from argo.fresh.system import make_fresh_system
    from argo.sim.operator import OperatorDoor

    cfg = s.with_fresh(adapter_override="none")  # the untrained base model, whatever chosen.json says
    cfg["_sets"] = [*(s.cfg.get("_sets") or []), "fresh.adapter_override=none"]
    operator = OperatorDoor.for_course(s.course, explain=(cfg.get("operator") or {}).get("explain", False))
    system = make_fresh_system("F-R2", cfg)
    system.model_factory = timed_factory(system.model_factory, s.clock)
    run_dir = s.work / "tiny"
    try:
        play(system, s.course, operator, run_dir, "tiny", "smoke-tiny", model=system.model_desc,
             cfg_path=s.cfg_path, cfg=cfg)  # fmt: skip
    finally:
        system.close_model()
        free_memory()
    c = tiny_counts(run_dir)
    s.details["tiny"] = {**c, "filing": system.fc.filing, "run_dir": str(run_dir)}
    if c["feedback_not_old"]:  # must never happen: only history/dev emails may get feedback here
        raise RuntimeError(f"feedback on emails that are not old emails: {c['feedback_not_old'][:3]}")
    if not c["old_emails"]:
        raise RuntimeError("no old email was asked")
    s.measured["questions_per_email"] = round(c["questions"] / c["emails"], 4)


def part_train(s: Smoke) -> None:
    """20 made-up practice cases, 20 training steps. Gives the adapter of parts 3 and 4."""
    from argo.fresh import practice
    from argo.fresh.cases import write_cases
    from argo.fresh.system import make_trainer
    from argo.models.brain import LoraSettings, has_adapter

    fresh = s.cfg.get("fresh") or {}
    p = fresh.get("practice") or {}
    s.cases = practice.make_cases(TRAIN_CASES, s.seed, filing_share=float(p.get("filing_share", 0.0)),
                                  shapes_out=tuple(p.get("shapes_out") or ()))  # as in the practice rounds
    if not s.cases:
        raise RuntimeError("no practice case was made")
    work = s.work / "train"
    write_cases(work / "cases.jsonl", s.cases)
    brain = s.cfg.get("brain") or {}
    settings = LoraSettings.from_config(brain, model=str(fresh.get("model") or brain.get("model")))
    out = make_trainer()([c.example() for c in s.cases], work, settings, epochs=1.0, resume_from=None)
    if out.get("exit", 0) != 0:
        raise RuntimeError(f"the trainer ended with exit {out.get('exit')}")
    if not is_fake() and not has_adapter(out.get("adapter")):
        raise RuntimeError(f"the training gave no adapter: {out}")
    s.adapter = str(out["adapter"])
    iters, seconds = int(out.get("iters") or len(s.cases)), float(out.get("seconds") or 0.0)
    s.details["train"] = {"cases": len(s.cases), "iters": iters, "seconds": seconds, "adapter": s.adapter}
    set_train_speed(s)  # a first number (with the cold load of part 1); part 3 works it out again


def part_adapter(s: Smoke) -> None:
    """Load the adapter of part 2 and ask 3 questions."""
    from argo.fresh.questions import make_score_model, p_yes
    from argo.fresh.system import fresh_config

    fc = fresh_config(s.cfg)
    model = timed_factory(lambda adapter: make_score_model(fc, adapter), s.clock)(s.adapter)
    try:
        answers = [round(p_yes(model, c.prompt), 4) for c in s.cases[:ADAPTER_QUESTIONS]]
    finally:
        model.close()
        free_memory()
    set_train_speed(s)  # now with a warm load, like the one the trainer child paid
    if not answers:
        raise RuntimeError("no question was asked")
    s.details["adapter"] = {"adapter": s.adapter, "p_yes": answers}


def part_weekly(s: Smoke) -> None:
    """F-R4 with the adapter of part 2: one old request, one made-up correction, one weekly training, then
    one question with the new adapter."""
    from argo.fresh.cases import read_cases
    from argo.fresh.questions import p_yes
    from argo.fresh.system import make_fresh_system
    from argo.schemas import Day

    # The made-up correction carries the key ("Customer rule for ..."), so it is filed by the key here.
    cfg = s.with_fresh(adapter_override=s.adapter, filing="key", weekly={"max_cases": WEEKLY_MAX_CASES})
    system = make_fresh_system("F-R4", cfg)
    system.model_factory = timed_factory(system.model_factory, s.clock)
    calls: list[int] = []
    real_trainer = system.trainer

    def counted_trainer(examples, *args, **kw):
        calls.append(len(examples))
        return real_trainer(examples, *args, **kw)

    system.trainer = counted_trainer
    s.system = system
    run_dir = s.work / "weekly"
    system.set_run_dir(run_dir)
    history = s.course.history("train")
    docs, news = s.course.before_stream()
    system.start(s.course.handbook, history, docs, news)

    request = pick_request(history)
    day = Day(date=request.received_at.date(), week=1, news=[], documents=[], requests=[request], probes=[])
    system.begin_day(day)
    s.proposed = system.decide(request).ranking[0]
    s.request, s.feedback = request, made_up_correction(request, s.proposed)
    system.learn(request, s.feedback)
    system.end_day(day.date)
    before = system.adapter
    system.end_week(1)
    events = system.train_events()
    event = events[-1] if events else {}
    s.details["weekly"] = {
        "request_id": request.request_id, "message": s.feedback.message, "proposed": s.proposed,
        "trainer_calls": len(calls), "examples": event.get("examples"), "new": event.get("new"),
        "seconds": event.get("seconds"), "cards": event.get("cards"), "adapter": system.adapter,
        "error": event.get("error"), "skipped": event.get("skipped"),
    }  # fmt: skip
    if event.get("error"):
        raise RuntimeError(f"the weekly training failed: {event['error']}")
    if len(calls) != 1 or not calls[0]:
        raise RuntimeError(f"the weekly trainer ran {len(calls)} times, it must run once ({event})")
    if not system.adapter or system.adapter == before:
        raise RuntimeError("the weekly training gave no new adapter")
    cases = read_cases(run_dir / "weekly" / "week01" / "cases.jsonl")
    if not cases:
        raise RuntimeError("the weekly training wrote no case")
    asked = round(p_yes(system.ensure_model(), cases[0].prompt), 4)  # loads the NEW adapter
    s.details["weekly"] |= {"p_yes_after": asked, "cases": len(cases)}


def part_filing(s: Smoke) -> None:
    """The model files the made-up correction once. A wrong card is reported, it does not fail the part."""
    from argo.fresh.cards import card_key
    from argo.fresh.filing import file_by_model

    system = s.system
    log: list[dict] = []
    try:
        filings = file_by_model(system.ensure_model(), s.request, s.feedback, s.proposed, system.index,
                                system.fc.filing_min, log=log)  # fmt: skip
    finally:
        system.close_model()
        free_memory()
    if not filings:
        raise RuntimeError("the correction gave no sentence to file")
    want = card_key("customer", s.request.customer)
    s.details["filing"] = {"chosen": filings[0].card, "p_yes": filings[0].p_yes, "right_card": want,
                           "right": filings[0].card == want, "candidates": log[0]["candidates"] if log else []}  # fmt: skip


# ---------------------------------------------------------------------------- parts 6 to 8: the night's scripts


def script_env(s: Smoke) -> dict[str, str]:
    """The environment of a script call: as the night's (PYTHONPATH=src, offline), with the run and result
    roots in the work folder. The dry-run switches FRESH_FAKE_* are left out: they must not force a gate here."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("FRESH_FAKE_")}
    env |= {"PYTHONPATH": "src", "HF_HUB_OFFLINE": "1", "FRESH_RUNS": str(s.runs), "FRESH_RESULTS": str(s.results)}
    if is_fake():
        env[FAKE_ENV] = "1"
    else:
        env.pop(FAKE_ENV, None)
    return env


def fake_flag() -> list[str]:
    return ["--fake"] if is_fake() else []


def practice_cmd(s: Smoke) -> list[str]:
    """As the night's practice round 1, with 20 cases."""
    return [sys.executable, "scripts/fresh_practice.py", *fake_flag(), "--run-id", IDS["practice"], "--round", "1",
            "--cases", str(SCRIPT_CASES)]  # fmt: skip


def gate_cmds(s: Smoke, adapter: str) -> list[tuple[str, list[str]]]:
    """As the night's gates A, B and C of round 1, on a few cases and emails."""
    gate = [sys.executable, "scripts/fresh_gate.py", *fake_flag()]
    return [
        ("A", [*gate, "--run-id", IDS["A"], "--gate", "A", "--round", "1", "--adapter", adapter,
               "--set", f"fresh.gates.a.cases={GATE_A_CASES}", "--set", f"fresh.gates.a.filing_cases={GATE_A_FILING}"]),
        ("B", [*gate, "--run-id", IDS["B"], "--gate", "B", "--round", "1", "--adapter", adapter,
               "--config", GATE_B_CONFIG, "--tier", SCRIPT_TIER]),
        ("C", [*gate, "--run-id", IDS["C"], "--gate", "C", "--round", "1", "--system", "F-GIVEN", "--adapter", adapter,
               "--thresholds-from", IDS["B"], "--tier", SCRIPT_TIER]),
    ]  # fmt: skip


def choose_cmd(s: Smoke) -> list[str]:
    """The night's choose step: it writes chosen.json from the gate results."""
    return [sys.executable, "scripts/fresh_nightlib.py", "choose", "--config", NIGHT_CONFIG]


def run_cmd(s: Smoke) -> list[str]:
    """As the night's learning run R4, on the tier "tiny"."""
    return [sys.executable, "scripts/run.py", "--system", "F-R4", "--tier", SCRIPT_TIER, "--run-id", IDS["run"],
            "--config", NIGHT_CONFIG, "--runs-dir", str(s.runs), "--set", f"fresh.weekly.max_cases={WEEKLY_MAX_CASES}"]  # fmt: skip


def stop_tree(pid: int) -> None:
    """Stop a script and everything it started (the trainer is a child of the practice script)."""
    import psutil

    try:
        root = psutil.Process(pid)
        family = [*root.children(recursive=True), root]
    except psutil.NoSuchProcess:
        return
    for p in family:
        try:
            p.kill()
        except psutil.NoSuchProcess:
            pass
    psutil.wait_procs(family, timeout=10)


def tail(path: Path, n: int = 6) -> str:
    lines = path.read_text(errors="replace").splitlines() if path.is_file() else []
    return " | ".join(line.strip() for line in lines[-n:] if line.strip())[-600:]


def run_script(s: Smoke, name: str, cmd: list[str], max_sec: float | None = None) -> dict:
    """Run one of the night's scripts from the repo folder. Not through the guard: the smoke step is inside it,
    and the script stays in the smoke step's process group, so a guard kill stops it too. A non-zero exit or a
    time-out fails the part, with the last lines of the script's output."""
    max_sec = SCRIPT_MAX_SEC if max_sec is None else max_sec
    (s.work / "scripts").mkdir(parents=True, exist_ok=True)
    out = s.work / "scripts" / f"{name}.out"
    shown = " ".join(c if c != sys.executable else "$PY" for c in cmd)
    record = {"cmd": shown, "out": str(out), "exit": None, "seconds": None}
    s.details.setdefault("scripts", {})[name] = record
    t0 = time.time()
    with out.open("w") as f:
        f.write(f"$ {shown}\n")
        f.flush()
        proc = subprocess.Popen(cmd, cwd=REPO, env=script_env(s), stdout=f, stderr=subprocess.STDOUT)
        try:
            code = proc.wait(timeout=max_sec)
        except subprocess.TimeoutExpired:
            stop_tree(proc.pid)
            proc.wait()
            record["seconds"] = round(time.time() - t0, 1)
            raise RuntimeError(f"{name} ran over its limit of {max_sec:g} s and was stopped; see {out}") from None
    record |= {"exit": code, "seconds": round(time.time() - t0, 1)}
    if code != 0:
        raise RuntimeError(f"{name} ended with exit {code}: {tail(out)} (see {out})")
    return record


def read_done(path: Path, what: str) -> dict:
    """A json file a script must have written; a missing or broken one fails the part."""
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError) as err:
        raise RuntimeError(f"{what}: {path} is missing or not json ({err!r})") from None


def same_path(a, b) -> bool:
    return bool(a) and bool(b) and Path(str(a)).resolve() == Path(str(b)).resolve()


def no_test_week_feedback(run_dir: Path, what: str) -> dict:
    """The counts of a tiny run (tiny_counts), after the check that only old emails got feedback (D29)."""
    c = tiny_counts(run_dir)
    if c["feedback_not_old"]:
        raise RuntimeError(f"{what}: feedback on emails that are not old emails: {c['feedback_not_old'][:3]}")
    if not c["old_emails"]:
        raise RuntimeError(f"{what}: no old email was asked")
    return c


def part_practice(s: Smoke) -> None:
    """fresh_practice.py round 1 with 20 cases: the wall, the token count, the trainer, done.json."""
    from argo.models.brain import has_adapter

    run_script(s, "practice", practice_cmd(s))
    done = read_done(s.runs / IDS["practice"] / "done.json", "practice")
    adapter = done.get("adapter")
    if not adapter or (not is_fake() and not has_adapter(adapter)):
        raise RuntimeError(f"practice: done.json names no adapter that is there ({adapter!r})")
    s.script_adapter = str(adapter)
    s.details["practice"] = {k: done.get(k) for k in ("cases", "iters", "seconds", "history", "dropped_long", "adapter")}


def part_gates(s: Smoke) -> None:
    """Gates A, B and C with the adapter of part 6, then the night's choose step. A gate that is not passed is
    fine here; a gate that crashes, or a chosen.json without that adapter, fails the part."""
    if not s.script_adapter:
        raise RuntimeError("no adapter from the practice part")
    gates: dict[str, dict] = {}
    for gate, cmd in gate_cmds(s, s.script_adapter):
        run_script(s, f"gate{gate}", cmd)
        folder = s.results / "gates" / IDS[gate]
        read_done(folder / "done.json", f"gate {gate}")
        r = read_done(folder / "result.json", f"gate {gate}")
        if not same_path(r.get("adapter"), s.script_adapter):
            raise RuntimeError(f"gate {gate} ran with the adapter {r.get('adapter')!r}, not {s.script_adapter!r}")
        n = r.get("numbers") or {}
        gates[gate] = {"passed": r.get("passed"), "tier": r.get("tier"), "seconds": r.get("seconds"),
                       **{k: n[k] for k in ("catch", "false_no", "delta_right", "delta_n", "safe_broken") if k in n}}  # fmt: skip
        if gate == "A":
            gates[gate]["filing"] = {k: (r.get("filing") or {}).get(k) for k in ("n", "right")}
        if gate == "B":
            gates[gate]["thresholds"] = r.get("thresholds")
        if gate in ("B", "C"):
            gates[gate]["emails"] = no_test_week_feedback(s.runs / IDS[gate], f"gate {gate}")["emails"]
    run_script(s, "choose", choose_cmd(s))
    chosen = read_done(s.results / "chosen.json", "choose")
    if not same_path(chosen.get("adapter"), s.script_adapter):
        raise RuntimeError(f"chosen.json names the adapter {chosen.get('adapter')!r}, not the practice adapter")
    s.details["gates"] = {**gates, "chosen": {k: chosen.get(k) for k in ("mode", "round", "thresholds", "why")}}


def part_run(s: Smoke) -> None:
    """run.py with F-R4 on the tier "tiny": it must read the adapter and the lines from chosen.json."""
    run_script(s, "run", run_cmd(s))
    run_dir = s.runs / IDS["run"]
    read_done(run_dir / "done.json", "run")
    used = read_done(run_dir / "fresh.json", "run")
    if used.get("adapter_from") != "chosen" or not same_path(used.get("adapter"), s.script_adapter):
        raise RuntimeError(f"the run did not take the adapter of chosen.json: {used.get('adapter')!r} "
                           f"from {used.get('adapter_from')!r}")  # fmt: skip
    c = no_test_week_feedback(run_dir, "run")
    s.details["run"] = {"emails": c["emails"], "feedback": c["feedback"], "corrections": c["corrections"],
                        "questions": c["questions"], "adapter_from": used.get("adapter_from"),
                        "thresholds_from": used.get("thresholds_from")}  # fmt: skip


# ---------------------------------------------------------------------------- the result file


def result(s: Smoke | None, parts: dict[str, float], failed: str | None, fake: bool, started: str) -> dict:
    """The content of smoke.json. Every key is always there; a speed that was not measured is null."""
    clock = s.clock if s else Clock()
    measured = dict(s.measured) if s else {}
    if clock.questions:
        measured["sec_per_question"] = round(clock.question_sec / clock.questions, 4)
    if clock.loads:
        measured["sec_model_load"] = round(clock.load_sec / clock.loads, 2)
    return {
        "sec_per_question": measured.get("sec_per_question"),
        "questions_per_email": measured.get("questions_per_email"),
        "sec_per_train_step": measured.get("sec_per_train_step"),
        "sec_model_load": measured.get("sec_model_load"),
        "parts": {name: round(sec, 2) for name, sec in parts.items()},
        "failed": failed,
        "counts": {"questions": clock.questions, "model_loads": clock.loads},
        "details": dict(s.details) if s else {},
        "emails": "old emails only (history/dev with feedback, 6 exam emails without, one history request; "
                  "the scripts of parts 6 to 8 the same)",
        "fake": fake,
        "started": started,
        "finished": now_iso(),
    }


def write_result(out: Path, data: dict) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1) + "\n")
    tmp.replace(out)  # never a half-written smoke.json


def work_dir(a) -> Path:
    """The folder of the work files, as an absolute path. The trainer child runs in the repo folder and the
    system reads adapter paths from the repo folder, so a relative path would point to two places."""
    return Path(a.work).resolve() if a.work else Path(a.out).resolve().parent / "smoke"


def clean_work(work: Path) -> None:
    """Empty the work folder of an earlier try, so that old files are not mixed in. Only the step's own three
    folders are deleted. Anything else in there means this is not a smoke folder: stop and delete nothing."""
    if work.exists():
        if not work.is_dir():
            raise RuntimeError(f"the work folder {work} is a file, not a folder")
        foreign = sorted(p.name for p in work.iterdir() if p.name not in OWN_FOLDERS + IGNORED)
        if foreign:
            raise RuntimeError(f"the work folder {work} holds things that are not from a smoke step "
                               f"({foreign[:5]}); nothing was deleted, give another --work")  # fmt: skip
        for name in OWN_FOLDERS:
            if (work / name).is_symlink() or (work / name).is_file():
                (work / name).unlink()
            elif (work / name).exists():
                shutil.rmtree(work / name)
    work.mkdir(parents=True, exist_ok=True)


def in_temp(path: Path) -> bool:
    """Is this path inside a temp folder (where a fake run belongs)?"""
    roots = {Path(tempfile.gettempdir()).resolve(), Path("/tmp").resolve()}
    return any(Path(path).resolve().is_relative_to(root) for root in roots)


def setup(a) -> Smoke:
    from argo.sim.course import Course

    cfg = apply_sets(load_config(a.config), a.sets)
    cfg["_sets"] = list(a.sets)
    work = work_dir(a)
    clean_work(work)
    return Smoke(cfg=cfg, cfg_path=Path(a.config), course=Course.from_config(cfg), work=work)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True, help="the result file, e.g. runs/fresh-night/smoke.json")
    ap.add_argument("--work", default=None, help="folder for the work files (default: smoke/ next to --out)")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", dest="sets")
    ap.add_argument("--fake", action="store_true", help="dry run for the tests: no model, no training")
    a = ap.parse_args(argv)
    if a.fake:
        os.environ[FAKE_ENV] = "1"
    fake = is_fake()
    out = Path(a.out).resolve()
    if fake and not in_temp(out):
        print(f"fresh_smoke: !!! WARNING: a FAKE run writes {out}, which is not in a temp folder. Its "
              f"smoke.json is not a real pass. If this is the night folder, delete the file before the real "
              f"night, or the night skips the real smoke step.", file=sys.stderr, flush=True)  # fmt: skip
    started = now_iso()
    todo = [("tiny", part_tiny), ("train", part_train), ("adapter", part_adapter), ("weekly", part_weekly),
            ("filing", part_filing), ("practice", part_practice), ("gates", part_gates), ("run", part_run)]  # fmt: skip

    parts: dict[str, float] = {}
    failed: str | None = None
    s: Smoke | None = None
    try:
        s = setup(a)
    except Exception as err:  # noqa: BLE001 - the night must get a smoke.json that says what went wrong
        failed = f"setup: {err!r}"
    write_result(out, result(s, parts, failed or NOT_FINISHED, fake, started))
    for name, part in todo if s is not None else []:
        t0 = time.time()
        print(f"fresh_smoke: part {name} ...", flush=True)
        try:
            part(s)
        except Exception as err:  # noqa: BLE001 - any error of a part fails the smoke step, with its name
            failed = f"{name}: {err!r}"
        parts[name] = time.time() - t0
        if failed:
            break
        write_result(out, result(s, parts, NOT_FINISHED, fake, started))  # a kill from outside leaves this
    if s is not None and getattr(s.system, "close_model", None):  # also after a failed part: no model stays loaded
        try:
            s.system.close_model()
        except Exception:  # noqa: BLE001
            pass
    data = result(s, parts, failed, fake, started)
    write_result(out, data)
    if failed:
        print(f"fresh_smoke: FAILED, {failed}", file=sys.stderr, flush=True)
        return 1
    print(json.dumps({k: data[k] for k in ("sec_per_question", "questions_per_email", "sec_per_train_step",
                                           "sec_model_load", "parts")}))  # fmt: skip
    return 0


if __name__ == "__main__":
    sys.exit(main())
