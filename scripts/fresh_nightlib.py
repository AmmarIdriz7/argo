"""The night library: the small tools the fresh night script calls (docs/plans/fresh-build-design.md 5.2 to 5.7).

No model is loaded here. Everything is read from files, by the formats of section 2 of the design.

    python scripts/fresh_nightlib.py steps [--prefix dry-]
        prints every step of the night: name, time limit in minutes, what it is (tab separated)
    python scripts/fresh_nightlib.py status NAME STATE MINUTES [--note TEXT]
        adds one table line to NIGHT/STATUS.md: time | step | state | minutes | main number
    python scripts/fresh_nightlib.py heartbeat
        rewrites NIGHT/heartbeat.txt: time, the step in NIGHT/current_step, minutes it has run, its progress
    python scripts/fresh_nightlib.py passed GATE_ID
        prints "yes" or "no" from RESULTS/gates/GATE_ID/result.json ("no" when the file is missing)
    python scripts/fresh_nightlib.py choose [--config configs/fresh_look.yaml]
        reads the gate results and writes RESULTS/chosen.json: adapter, thresholds, mode and WHY (5.4)
    python scripts/fresh_nightlib.py chosen KEY
        prints one field of RESULTS/chosen.json (empty line for null or a missing file), e.g. mode, gate_b_run
    python scripts/fresh_nightlib.py project --smoke NIGHT/smoke.json --hours 10 --gate-hours 4 [--used-min 12]
        writes NIGHT/plan.json: projected minutes per step and the steps that are cut (5.5); prints the cut steps.
        Call it only after a real smoke step: without measured speeds nothing is cut (the deadline still holds).
    python scripts/fresh_nightlib.py is-cut NAME
        prints "yes" when NAME is in the cut list of NIGHT/plan.json, else "no"
    python scripts/fresh_nightlib.py fallback-report [--force]
        writes RESULTS/REPORT.md from NIGHT/STATUS.md alone, when the real report scripts all failed (H4)
    python scripts/fresh_nightlib.py stop-orphan
        a new start of the night: stops the step an earlier start left running (NIGHT/step.pid), prints its name

Folders: NIGHT = env FRESH_NIGHT_DIR (default runs/fresh-night), RESULTS = env FRESH_RESULTS (default
results/fresh), RUNS = env FRESH_RUNS (default runs). With FRESH_FAKE=1 the defaults are runs/fresh-night-dry and
results/fresh-dry, so a dry run never writes into the real folders even when the env vars are forgotten.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))  # so the script also runs without PYTHONPATH=src

from argo import config as argo_config  # noqa: E402

DEFAULT_CONFIG = REPO / "configs" / "fresh_look.yaml"
REPORT_MINUTES = 20  # the last minutes of the night belong to the report (5.5)
FALLBACK_MARK = "<!-- fallback report: written from STATUS.md alone -->"


# ------------------------------------------------------------------------------------------------- folders


def fake() -> bool:
    return os.environ.get("FRESH_FAKE") == "1"


def night_dir() -> Path:
    return Path(os.environ.get("FRESH_NIGHT_DIR") or REPO / "runs" / ("fresh-night-dry" if fake() else "fresh-night"))


def results_dir() -> Path:
    if fake() and not os.environ.get("FRESH_RESULTS"):
        return REPO / "results" / "fresh-dry"
    return argo_config.results_root()


def runs_dir() -> Path:
    return argo_config.runs_root()


def read_json(path: Path) -> dict | None:
    """The JSON object in the file, or None when the file is missing, half written or not an object."""
    try:
        d = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def write_json(path: Path, d: dict) -> None:
    """Write the whole file or nothing (first a temp file, then a rename), so no reader sees half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(d, indent=1) + "\n")
    tmp.replace(path)


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


# --------------------------------------------------------------------------------------------------- steps

# What each kind of step costs (5.5). These are guesses, kept in this one table. "emails" are emails the model is
# asked about (times the measured questions per email), "questions" are single questions, "train_steps" are
# training steps, "loads" is how often the model is loaded.
COUNTS: dict[str, dict[str, int]] = {
    "gate_b": {"emails": 166, "questions": 1500, "loads": 1},  # 166 asked dev emails + every ship (about 9 more each)
    "gate_c": {"emails": 520, "loads": 1},  # tier "gate": stream and weekly emails
    "practice_1": {"train_steps": 6000, "loads": 1},
    "practice_n": {"train_steps": 3000, "loads": 1},  # rounds 2 and 3
    "gate_a": {"questions": 800, "loads": 1},  # 600 cases + 200 filings
    "run_train": {"emails": 3060, "train_steps": 2400, "loads": 9},  # R4, R3, R4file (1,700 + 8 grid rounds)
    "run_r5": {"emails": 3060, "train_steps": 1000, "loads": 9},  # no replay
    "run_plain": {"emails": 3060, "loads": 1},  # R1, R2, noteout, wrongnote
    "s2_practice": {"train_steps": 3000, "loads": 1},
    "s2_gatec": {"emails": 520, "loads": 2},
}
# Used when smoke.json is missing or lacks a key (then plan.json says "measured": false).
DEFAULT_SPEED = {"sec_per_question": 0.4, "questions_per_email": 2.0, "sec_per_train_step": 0.7, "sec_model_load": 20.0}

# Steps that may be cut when the night is too short, in this fixed order (5.5, D24). R4, R1 and the gate loop
# have no group: they are never cut.
CUT_ORDER = ("bonus", "solution2", "r2", "r5", "r3", "r4file")
ROUNDS = (1, 2, 3)
PROJECTED_ROUNDS = (1, 2)  # the gate loop is counted as the untrained test plus two rounds


def step(name: str, kind: str, max_min: int, what: str, group: str = "") -> dict:
    return {"name": name, "kind": kind, "max_min": max_min, "what": what, "group": group}


def steps(prefix: str = "") -> list[dict]:
    """Every step of the night in run order (5.3). `prefix` is "" or "dry-"."""
    p = prefix
    out = [
        step("preflight", "", 20, "checks before anything starts; a FAIL stops the night"),
        step("smoke", "", 20, "every code path and the night's scripts once with the real model; a failure stops the night"),
        step(f"{p}fresh-gateb-ext1-0", "gate_b", 45, "gate B, untrained model: picks the sure-enough lines"),
        step(f"{p}fresh-gatec-ext1-0", "gate_c", 60, "gate C, untrained model: the untrained test"),
    ]
    for r in ROUNDS:
        out += [
            step(f"{p}fresh-practice-ext1-{r}", "practice_1" if r == 1 else "practice_n", 120, f"practice round {r}"),
            step(f"{p}fresh-gatea-ext1-{r}", "gate_a", 30, f"gate A round {r}: made-up cases"),
            step(f"{p}fresh-gateb-ext1-{r}", "gate_b", 45, f"gate B round {r}: old emails, picks the lines"),
            step(f"{p}fresh-gatec-ext1-{r}", "gate_c", 60, f"gate C round {r}: test weeks with given rules"),
        ]
    out += [
        step("choose", "", 1, "writes chosen.json: adapter, thresholds, mode, why"),
        step(f"{p}fresh-r4-ext1-1", "run_train", 150, "F-R4, both memories: the main system"),
        step(f"{p}fresh-r1-ext1-1", "run_plain", 90, "F-R1, cards from documents and news only"),
        step(f"{p}fresh-r4file-ext1-1", "run_train", 150, "F-R4 with filing by the model, plain operator", "r4file"),
        step(f"{p}fresh-r3-ext1-1", "run_train", 150, "F-R3, weekly training with replay, no notes kept", "r3"),
        step(f"{p}fresh-r5-ext1-1", "run_r5", 150, "F-R5, weekly training without replay", "r5"),
        step(f"{p}fresh-r2-ext1-1", "run_plain", 90, "F-R2, corrections on cards, no training", "r2"),
        step(f"{p}fresh-s2practice-ext1-1", "s2_practice", 90, "solution 2: practice", "solution2"),
        step(f"{p}fresh-s2gatec-ext1-1", "s2_gatec", 90, "solution 2: gate C", "solution2"),
        step(f"{p}fresh-noteout-ext1-1", "run_plain", 120, "bonus: take the note away", "bonus"),
        step(f"{p}fresh-wrongnote-ext1-1", "run_plain", 120, "bonus: a wrong note in", "bonus"),
        step(f"{p}fresh-r4-seed2-1", "run_train", 120, "bonus: F-R4 on the second world", "bonus"),
        step("report", "", 15, "scores, funnel, figures, REPORT.md (never skipped for time)"),
    ]
    return out


# ------------------------------------------------------------------------------------- project and cuts (5.5)


def step_minutes(kind: str, speed: dict) -> float:
    """Projected minutes of one step: questions x seconds per question + training steps x seconds per training
    step + model loads x load seconds."""
    c = COUNTS.get(kind)
    if not c:
        return 0.0
    questions = c.get("emails", 0) * speed["questions_per_email"] + c.get("questions", 0)
    sec = (questions * speed["sec_per_question"] + c.get("train_steps", 0) * speed["sec_per_train_step"]
           + c.get("loads", 0) * speed["sec_model_load"])  # fmt: skip
    return sec / 60


def read_speed(smoke: dict | None) -> tuple[dict, bool]:
    """The four speeds of smoke.json. A missing or bad number falls back to DEFAULT_SPEED; the flag says whether
    all four were really measured."""
    speed, measured = {}, True
    for key, default in DEFAULT_SPEED.items():
        v = (smoke or {}).get(key)
        ok = isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0
        speed[key] = float(v) if ok else default
        measured = measured and ok
    return speed, measured


def cut_plan(group_minutes: dict[str, float], fixed_min: float, available_min: float) -> tuple[list[str], bool]:
    """Which groups are cut. `fixed_min` are the steps that are never cut. Groups go in CUT_ORDER, one after the
    other, until the rest fits into `available_min`. Returns (cut groups, fits)."""
    left = fixed_min + sum(group_minutes.values())
    cut: list[str] = []
    for g in CUT_ORDER:
        if left <= available_min:
            break
        if g in group_minutes:
            left -= group_minutes[g]
            cut.append(g)
    return cut, left <= available_min


def project(smoke: dict | None, hours: float, gate_hours: float, used_min: float = 0.0, prefix: str = "") -> dict:
    """The plan of the night from the measured speeds: minutes per step, and what is cut so the rest fits."""
    speed, measured = read_speed(smoke)
    all_steps = steps(prefix)
    minutes = {s["name"]: round(step_minutes(s["kind"], speed), 1) for s in all_steps if s["kind"]}
    by_name = {s["name"]: s for s in all_steps}

    def in_loop(name: str) -> bool:  # gate loop steps: names end with -ext1-<round>, kinds practice_* / gate_*
        return by_name[name]["kind"].startswith(("gate_", "practice_"))

    loop_rounds = {0, *PROJECTED_ROUNDS}
    loop_raw = sum(m for n, m in minutes.items() if in_loop(n) and int(n.rsplit("-", 1)[1]) in loop_rounds)
    loop = min(loop_raw, gate_hours * 60)
    fixed = loop + sum(m for n, m in minutes.items() if not in_loop(n) and not by_name[n]["group"])
    groups: dict[str, float] = {}
    for n, m in minutes.items():
        g = by_name[n]["group"]
        if g:
            groups[g] = groups.get(g, 0.0) + m
    available = hours * 60 - REPORT_MINUTES - used_min
    cut_groups, fits = cut_plan(groups, fixed, available)
    note = "minutes are projections from the smoke step; R4, R1 and the gate loop are never cut"
    if not measured:
        # No real speeds (no smoke.json, a half one, or a dry run): the minutes are only guesses, and a guess
        # must never drop a run. The deadline of the night script still stops the night in time.
        cut_groups, fits = [], fixed + sum(groups.values()) <= available
        note = "no smoke numbers, nothing cut; the deadline still holds (the minutes are guesses)"
    cut = [s["name"] for s in all_steps if s["group"] in cut_groups]
    total_before = fixed + sum(groups.values())
    return {
        "at": now_iso(),
        "measured": measured,
        "speed": speed,
        "hours": hours,
        "gate_hours": gate_hours,
        "used_min": round(used_min, 1),
        "available_min": round(available, 1),
        "steps": minutes,
        "gate_loop_min": round(loop, 1),
        "gate_loop_uncapped_min": round(loop_raw, 1),
        "total_before_cuts_min": round(total_before, 1),
        "total_min": round(total_before - sum(groups[g] for g in cut_groups), 1),
        "cut_groups": cut_groups,
        "cut": cut,
        "fits": fits,
        "note": note,
    }


def is_cut(name: str, night: Path) -> bool:
    plan = read_json(night / "plan.json") or {}
    return name in (plan.get("cut") or [])


# -------------------------------------------------------------------------------------------- gate results


def share(right, n) -> float:
    """A share from a count and n, or from a share that is already one. (Gate files may hold either.)"""
    if not isinstance(right, (int, float)) or isinstance(right, bool):
        return 0.0
    if isinstance(right, float) and right <= 1.0:
        return right
    return right / n if n else 0.0


def frac(right, n) -> str:
    """"61/98" for a count, "0.62 of 98" for a share, "?" when the number is missing."""
    if not isinstance(right, (int, float)) or isinstance(right, bool):
        return "?"
    if isinstance(right, float) and not right.is_integer():
        return f"{right:.2f} of {n}" if n is not None else f"{right:.2f}"
    return f"{int(right)}/{n}" if n is not None else f"{int(right)}"


def read_gates(results: Path) -> dict[str, dict[int, dict]]:
    """Every gate result of solution 1: gate letter -> round -> the content of result.json.
    Solution 2 results are left out. When a round has two results (a retry with a new id), the later one wins."""
    out: dict[str, dict[int, dict]] = {"A": {}, "B": {}, "C": {}}
    for f in sorted((results / "gates").glob("*/result.json")):
        d = read_json(f)
        if not d or d.get("system") == "F-S2" or "-s2" in f.parent.name:
            continue
        gate = str(d.get("gate", "")).upper()
        try:
            rnd = int(d.get("round"))
        except (TypeError, ValueError):
            continue
        if gate not in out:
            continue
        d.setdefault("run_id", f.parent.name)
        old = out[gate].get(rnd)
        if old is None or str(d.get("at", "")) >= str(old.get("at", "")):
            out[gate][rnd] = d
    return out


def passed(gate_id: str, results: Path) -> bool:
    d = read_json(results / "gates" / gate_id / "result.json")
    return bool(d and d.get("passed") is True)


def practice_run_of(adapter: str | None) -> str | None:
    """"<RUNS>/fresh-practice-ext1-2/work/adapter" -> "fresh-practice-ext1-2"."""
    if not adapter:
        return None
    p = Path(adapter)
    return p.parent.parent.name if p.name == "adapter" and p.parent.name == "work" else None


def config_thresholds(config: Path | None) -> dict:
    try:
        th = (argo_config.load_config(config or DEFAULT_CONFIG).get("fresh") or {}).get("thresholds") or {}
        return {"q1": float(th.get("q1", 0.5)), "q2": float(th.get("q2", 0.5))}
    except Exception:  # noqa: BLE001  the night must get a chosen.json even when the config cannot be read
        return {"q1": 0.5, "q2": 0.5}


def choose(results: Path, config: Path | None = None) -> dict:
    """What the learning runs use: the first row of the table in 5.4 that applies. Always returns a full dict
    with a `why`, so the runs never fall back silently to the config defaults."""
    gates = read_gates(results)
    a, b, c = gates["A"], gates["B"], gates["C"]

    def lines(rnd: int) -> tuple[dict, str | None, str]:
        """Thresholds for a round: its own gate B, else gate B of round 0, else the config's."""
        for r in dict.fromkeys((rnd, 0)):
            th = (b.get(r) or {}).get("thresholds")
            if isinstance(th, dict) and "q1" in th and "q2" in th:
                return {"q1": th["q1"], "q2": th["q2"]}, b[r].get("run_id"), f"gate B round {r}"
        return config_thresholds(config), None, "config"

    def num(d: dict, key: str, default=0):
        v = (d.get("numbers") or {}).get(key)
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else default

    c_pass = [r for r, d in c.items() if d.get("passed") is True]
    if 0 in c_pass:
        rnd, adapter, mode, c_run, why = 0, None, "full", c[0].get("run_id"), "the untrained model passed gate C"
    elif c_pass:
        rnd = max(c_pass)
        adapter, mode, c_run, why = c[rnd].get("adapter"), "full", c[rnd].get("run_id"), f"passed gate C in round {rnd}"
    elif c:
        rnd = max(c, key=lambda r: (num(c[r], "delta_right"), -num(c[r], "safe_broken"), r))
        adapter, mode, c_run = (None if rnd == 0 else c[rnd].get("adapter")), "limited", c[rnd].get("run_id")
        n = (c[rnd].get("numbers") or {}).get("delta_n")
        why = (f"best gate C (round {rnd}, {frac(num(c[rnd], 'delta_right', None), n)} delta emails right), "
               f"bar missed")  # fmt: skip
    elif any(r >= 1 for r in b):
        rnd = max((r for r in b if r >= 1), key=lambda r: (share(num(b[r], "delta_right"), num(b[r], "delta_n")), r))
        adapter, mode, c_run, why = b[rnd].get("adapter"), "limited", None, f"no gate C result; best gate B (round {rnd})"
    elif any(r >= 1 for r in a):
        rnd = max((r for r in a if r >= 1), key=lambda r: (num(a[r], "catch"), r))
        adapter, mode, c_run = a[rnd].get("adapter"), "limited", None
        why = f"no gate B or C result; best gate A (round {rnd})"
    else:
        rnd, adapter, mode, c_run, why = 0, None, "limited", None, "no practice round finished"
    thresholds, b_run, lines_from = lines(rnd)
    return {
        "adapter": adapter,
        "thresholds": thresholds,
        "practice_run": practice_run_of(adapter),
        "gate_b_run": b_run,
        "gate_c_run": c_run,
        "round": rnd,
        "mode": mode,
        "why": why,
        "thresholds_from": lines_from,
        "at": now_iso(),
    }


# ----------------------------------------------------------------------------------- STATUS.md and heartbeat

STATUS_HEAD = "# Night status\n\n| time | step | state | minutes | main number |\n|---|---|---|---|---|\n"


def cell(text) -> str:
    return " ".join(str(text).replace("|", "/").split())


def step_kind(name: str) -> str:
    """The kind of step, read from its name: preflight, smoke, choose, project, report, gate, practice or run."""
    base = name[4:] if name.startswith("dry-") else name
    if base in ("preflight", "smoke", "choose", "project", "report"):
        return base
    if "practice" in base:
        return "practice"
    return "gate" if "gate" in base else "run"


def gate_number(d: dict) -> str:
    """Gate A: catch and wrong no. Gate B: delta, safe and the lines. Gate C: delta right and safe broken."""
    n = d.get("numbers") or {}
    gate = str(d.get("gate", "")).upper()
    if gate == "A":
        parts = [f"catch {n.get('catch', '?')}", f"wrong no {n.get('false_no', '?')}", f"n {n.get('n', '?')}"]
        f = d.get("filing") or {}
        if f:
            parts.append(f"filing {frac(f.get('right'), f.get('n'))}")
    elif gate == "B":
        th = d.get("thresholds") or {}
        parts = [f"delta {frac(n.get('delta_right'), n.get('delta_n'))}",
                 f"safe {frac(n.get('safe_right'), n.get('safe_n'))}",
                 f"lines q1 {th.get('q1', '?')} q2 {th.get('q2', '?')}"]  # fmt: skip
    else:
        parts = [f"delta {frac(n.get('delta_right'), n.get('delta_n'))}",
                 f"safe broken {frac(n.get('safe_broken'), n.get('safe_n'))}"]  # fmt: skip
    word = "passed" if d.get("passed") is True else "not passed"
    if d.get("forced"):
        word += f" (forced {d['forced']})"
    return ", ".join([*parts, word])


def run_number(done: dict) -> str:
    """A learning run: delta right and safe broken of the stream when done.json has them, else the stream's
    right answers (the quick numbers scripts/run.py writes)."""
    for holder in (done, done.get("counted") or {}, done.get("stream") or {}):
        if isinstance(holder, dict) and "delta_right" in holder:
            return (f"delta {frac(holder.get('delta_right'), holder.get('delta_n'))}, "
                    f"safe broken {frac(holder.get('safe_broken'), holder.get('safe_n'))}")  # fmt: skip
    s = (done.get("quick_top1") or {}).get("stream")
    if isinstance(s, dict):
        return f"stream right {frac(s.get('right'), s.get('n'))} (all emails; delta numbers are in scores.json)"
    return "finished"


RUNNER_MARK = "=== "  # lines scripts/fresh_step.py writes into NAME.out itself (start, exit code, timeout)


def last_line(path: Path, width: int = 110, runner_lines: bool = False) -> str:
    """The last line of the file that is not empty. The step runner's own lines (`=== NAME: exit 1 ...`) are
    left out, so the last thing the step itself said (the error) is shown; `runner_lines=True` keeps them."""
    try:
        with path.open("rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 4000))
            lines = [x for x in f.read().decode("utf-8", "replace").splitlines() if x.strip()]
    except OSError:
        return ""
    if not runner_lines:
        lines = [x for x in lines if not x.startswith(RUNNER_MARK)]
    return lines[-1].strip()[:width] if lines else ""


def main_number(name: str, state: str, night: Path, results: Path, runs: Path) -> str:
    """The one number (or reason) that says most about this step. Never invents one: "-" when there is none."""
    word = state.split()[0] if state.split() else ""
    kind = step_kind(name)
    if word == "timeout":
        return last_line(night / f"{name}.timeout") or "stopped by the time limit"
    if word == "killed":
        return "the memory guard stopped it (exit 137)"
    if word == "failed":
        out = night / f"{name}.out"  # the error itself; when the step said nothing, the runner's last line
        return last_line(out) or last_line(out, runner_lines=True).removeprefix(RUNNER_MARK) or "it crashed twice"
    if word in ("cut", "skipped"):
        return "-"  # the reason is in the state
    if kind == "preflight":
        lines = _lines(night / "preflight.txt")
        counts = {w: sum(x.startswith(w + " ") for x in lines) for w in ("PASS", "FAIL", "SKIP")}
        return ", ".join(f"{counts[w]} {w}" for w in ("PASS", "FAIL", "SKIP")) if lines else "-"
    if kind == "smoke":
        d = read_json(night / "smoke.json")
        if not d:
            return "-"
        if d.get("failed"):
            return f"failed: {d['failed']}"
        return (f"{d.get('sec_per_question', '?')} s per question, {d.get('sec_per_train_step', '?')} s per "
                f"training step, model load {d.get('sec_model_load', '?')} s")  # fmt: skip
    if kind == "choose":
        d = read_json(results / "chosen.json")
        return f"mode {d.get('mode')}, round {d.get('round')}: {d.get('why')}" if d else "-"
    if kind == "project":
        d = read_json(night / "plan.json")
        if not d:
            return "-"
        cut = ", ".join(d.get("cut") or []) or "nothing"
        return f"projected {d.get('total_min')} of {d.get('available_min')} min; cut: {cut}"
    if kind == "report":
        return "REPORT.md is there" if (results / "REPORT.md").exists() else "REPORT.md is missing"
    if kind == "gate":
        d = read_json(results / "gates" / name / "result.json")
        return gate_number(d) if d else "-"
    done = read_json(runs / name / "done.json")
    if not done:
        return "-"
    if kind == "practice":
        sec = done.get("seconds")
        mins = f", {sec / 60:.0f} min training" if isinstance(sec, (int, float)) else ""
        return f"{done.get('cases', '?')} cases{mins}, {done.get('dropped_long', 0)} dropped as too long"
    return run_number(done)


def _lines(path: Path) -> list[str]:
    try:
        return path.read_text().splitlines()
    except OSError:
        return []


def status_line(name: str, state: str, minutes, number: str, when: datetime | None = None) -> str:
    when = when or datetime.now()
    return f"| {when:%d %b %H:%M} | {cell(name)} | {cell(state)} | {cell(minutes)} | {cell(number) or '-'} |"


def add_status(night: Path, name: str, state: str, minutes, results: Path, runs: Path, note: str | None = None) -> str:
    """Append one line to NIGHT/STATUS.md (the table head is written first when the file is new)."""
    number = note if note else main_number(name, state, night, results, runs)
    line = status_line(name, state, minutes, number)
    night.mkdir(parents=True, exist_ok=True)
    path = night / "STATUS.md"
    new = not path.exists() or not path.read_text().strip()
    with path.open("a") as f:
        f.write((STATUS_HEAD if new else "") + line + "\n")
    return line


def read_status(path: Path) -> list[dict]:
    """The table lines of STATUS.md as dicts: time, step, state, minutes, number."""
    rows = []
    for line in _lines(path):
        parts = [x.strip() for x in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(parts) < 5 or parts[0] in ("time", "") or set(parts[0]) <= {"-"}:
            continue
        rows.append(dict(zip(("time", "step", "state", "minutes", "number"), parts[:5], strict=True)))
    return rows


def heartbeat_text(night: Path, runs: Path, now: float | None = None) -> str:
    """The content of heartbeat.txt. NIGHT/current_step holds the step name on its first line (a second line may
    hold the start time in epoch seconds; without it the file's change time counts as the start)."""
    now = time.time() if now is None else now
    lines = [f"time: {datetime.fromtimestamp(now):%d %b %H:%M:%S}"]
    cur = night / "current_step"
    parts = [x.strip() for x in _lines(cur) if x.strip()]
    if not parts:
        return "\n".join([*lines, "step: none (between steps, or the night is over)"]) + "\n"
    name = parts[0]
    try:
        start = float(parts[1])
    except (IndexError, ValueError):
        start = cur.stat().st_mtime
    lines += [f"step: {name}", f"minutes in the step: {max(0, int((now - start) // 60))}"]
    lines.append(f"progress: {last_line(night / f'{name}.out') or 'no output yet'}")
    log = runs / name / "log.jsonl"
    if log.exists():
        with log.open("rb") as f:
            n = sum(1 for row in f if b'"kind": "decision"' in row)
        lines.append(f"decisions so far: {n}")
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------------------- fallback report

STATE_WORDS = {"done": "Ran", "retried": "Ran after a second try", "skipped": "Skipped", "cut": "Cut",
               "killed": "Killed by the memory guard", "timeout": "Stopped by the time limit", "failed": "Failed"}  # fmt: skip


def fallback_report(night: Path, results: Path) -> str:
    """REPORT.md from STATUS.md alone. Used only when the real report scripts did not write one. It lists what
    ran, what did not and why, and copies the main number of each step. It computes no new number."""
    rows = read_status(night / "STATUS.md")
    last: dict[str, dict] = {}
    for r in rows:  # a step may have several lines (first try, second try): the last one counts ...
        if r["step"] in last and r["state"].startswith("skipped (done)"):
            continue  # ... but not the "skipped (done)" of a restart: the earlier line holds the number
        last[r["step"]] = r
    out = [
        FALLBACK_MARK,
        "# Fresh night: fallback report",
        "",
        f"Written {datetime.now():%d %b %Y %H:%M} by `scripts/fresh_nightlib.py fallback-report`.",
        "",
        "The normal report scripts did not write a report, so this page was made from the night's status file "
        f"alone (`{night / 'STATUS.md'}`). It only says what ran and what did not. Every number below is copied "
        "from that file; nothing was computed again. Run `scripts/fresh_scores.py` and `scripts/fresh_report.py` "
        "by hand for the full report.",
        "",
    ]
    if not rows:
        out += ["**The status file is missing or empty: no step of the night wrote a line.** Look at "
                f"`{night / 'night.log'}` to see where the night stopped.", ""]  # fmt: skip
        return "\n".join(out) + "\n"
    for word, title in STATE_WORDS.items():
        hits = [r for r in last.values() if (r["state"].split() or [""])[0] == word]
        if not hits:
            continue
        out += [f"## {title} ({len(hits)})", ""]
        for r in hits:
            why = r["state"][len(word):].strip()
            number = "" if r["number"] in ("-", "") else f": {r['number']}"
            out.append(f"- `{r['step']}`{' ' + why if why else ''}{number} ({r['minutes']} min)")
        out.append("")
    known = set(STATE_WORDS)
    other = [r for r in last.values() if (r["state"].split() or [""])[0] not in known]
    if other:
        out += ["## Other states", ""] + [f"- `{r['step']}`: {r['state']}: {r['number']}" for r in other] + [""]
    out += ["## Every status line, in time order", "", STATUS_HEAD.split("\n\n", 1)[1].rstrip()]
    out += [status_row(r) for r in rows]
    return "\n".join(out) + "\n"


def status_row(r: dict) -> str:
    return f"| {r['time']} | {r['step']} | {r['state']} | {r['minutes']} | {r['number']} |"


def write_fallback_report(night: Path, results: Path, force: bool = False) -> Path | None:
    """Write RESULTS/REPORT.md. A report made by the real report script is never overwritten (without force);
    an older fallback report is."""
    path = results / "REPORT.md"
    if path.exists() and not force and FALLBACK_MARK not in path.read_text():
        return None
    results.mkdir(parents=True, exist_ok=True)
    path.write_text(fallback_report(night, results))
    return path


# ------------------------------------------------------------------------------- a step left running (H6)

STEP_RUNNER = "fresh_step.py"  # the watchdog that runs every step; NIGHT/step.pid holds its pid


def stop_orphan(night: Path, wait_sec: float = 20.0) -> str:
    """A new start of the night. When the night script itself was killed hard (kill -9, a crash of the shell), its
    trap did not run, so the step it was running lives on: it would write into the same run folder as the new
    start and keep the model in memory. NIGHT/step.pid holds "pid" and "step name" of that step runner. When
    that pid is still a step runner, it gets TERM (it then stops everything it started); after `wait_sec` it and
    its children are killed. Returns the step name when something was stopped, else "". The file is removed."""
    import psutil

    path = night / "step.pid"
    parts = [x.strip() for x in _lines(path) if x.strip()]
    path.unlink(missing_ok=True)
    try:
        proc = psutil.Process(int(parts[0]))
        if STEP_RUNNER not in " ".join(proc.cmdline()):
            return ""  # the pid belongs to another program now
        family = [*proc.children(recursive=True), proc]
        proc.terminate()
        _, alive = psutil.wait_procs(family, timeout=wait_sec)
        for p in alive:
            p.kill()
        psutil.wait_procs(alive, timeout=3)
    except (IndexError, ValueError, psutil.Error):
        return ""  # no file, a bad file, or the process is gone
    return parts[1] if len(parts) > 1 else "a step"


# ---------------------------------------------------------------------------------------------------- main


def env_hours(key: str, default: float) -> float:
    """Hours from an env var. Empty, not a number or not above 0 -> the default (said on stderr). Read only by
    `project`, so a bad value can never break `status`, `heartbeat` or the fallback report."""
    text = os.environ.get(key) or ""
    try:
        v = float(text)
        if v > 0 and v != float("inf"):
            return v
    except ValueError:
        pass
    if text:
        print(f"{key}={text!r} is not a number of hours: using {default:g}", file=sys.stderr)
    return float(default)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Small tools of the fresh night (no model).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("steps")
    p.add_argument("--prefix", default=None)
    p = sub.add_parser("status")
    p.add_argument("name")
    p.add_argument("state")
    p.add_argument("minutes", nargs="?", default="0")
    p.add_argument("--note", default=None, help="use this text as the main number")
    sub.add_parser("heartbeat")
    p = sub.add_parser("passed")
    p.add_argument("gate_id")
    p = sub.add_parser("choose")
    p.add_argument("--config", type=Path, default=None)
    p = sub.add_parser("chosen")
    p.add_argument("key")
    p = sub.add_parser("project")
    p.add_argument("--smoke", type=Path, default=None)
    p.add_argument("--hours", type=float, default=None, help="default: env FRESH_HOURS, else 10")
    p.add_argument("--gate-hours", type=float, default=None, help="default: env FRESH_GATE_HOURS, else 4")
    p.add_argument("--used-min", type=float, default=0.0, help="minutes of the night that are already gone")
    p.add_argument("--prefix", default=None)
    p.add_argument("--out", type=Path, default=None)
    p = sub.add_parser("is-cut")
    p.add_argument("name")
    p = sub.add_parser("fallback-report")
    p.add_argument("--force", action="store_true")
    sub.add_parser("stop-orphan")
    a = ap.parse_args(argv)
    night, results, runs = night_dir(), results_dir(), runs_dir()
    prefix = getattr(a, "prefix", None)
    prefix = ("dry-" if fake() else "") if prefix is None else prefix

    if a.cmd == "steps":
        for s in steps(prefix):
            print(f"{s['name']}\t{s['max_min']}\t{s['what']}")
    elif a.cmd == "status":
        print(add_status(night, a.name, a.state, a.minutes, results, runs, a.note))
    elif a.cmd == "heartbeat":
        night.mkdir(parents=True, exist_ok=True)
        tmp = night / "heartbeat.txt.tmp"
        tmp.write_text(heartbeat_text(night, runs))
        tmp.replace(night / "heartbeat.txt")
    elif a.cmd == "passed":
        print("yes" if passed(a.gate_id, results) else "no")
    elif a.cmd == "choose":
        d = choose(results, a.config)
        write_json(results / "chosen.json", d)
        print(f"mode={d['mode']} round={d['round']} adapter={d['adapter'] or 'none'} why={d['why']}")
    elif a.cmd == "chosen":
        v = (read_json(results / "chosen.json") or {}).get(a.key)
        print("" if v is None else (json.dumps(v) if isinstance(v, (dict, list)) else v))
    elif a.cmd == "project":
        hours = env_hours("FRESH_HOURS", 10) if a.hours is None else a.hours
        gate_hours = env_hours("FRESH_GATE_HOURS", 4) if a.gate_hours is None else a.gate_hours
        d = project(read_json(a.smoke or night / "smoke.json"), hours, gate_hours, a.used_min, prefix)
        write_json(a.out or night / "plan.json", d)
        for name in d["cut"]:
            print(name)
        print(f"projected {d['total_min']} of {d['available_min']} minutes, fits: {d['fits']}, "
              f"measured: {d['measured']} ({d['note']})", file=sys.stderr)  # fmt: skip
    elif a.cmd == "is-cut":
        print("yes" if is_cut(a.name, night) else "no")
    elif a.cmd == "fallback-report":
        path = write_fallback_report(night, results, a.force)
        print(path if path else f"{results / 'REPORT.md'} is there already (not a fallback report): left as it is")
    elif a.cmd == "stop-orphan":
        name = stop_orphan(night)
        if name:
            print(name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
