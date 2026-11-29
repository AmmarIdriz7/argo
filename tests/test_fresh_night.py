"""The night script (scripts/fresh_night.sh, build design section 5): the dry-run branches of 5.6, H2 to H8.

Every test runs the real script with the fake model (FRESH_FAKE=1), the short tier and 120 practice cases, with
the results root, the runs root and the night folder in a temp folder. No model is loaded, nothing is trained,
and the memory guard is not used (one test runs one fake step through the guard to check that command line).

One dry night takes about 20 seconds, so all nights are started together, once, and each test looks at its own.
"""

import json
import os
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fresh_nightlib as nl  # noqa: E402

SCRIPT = "scripts/fresh_night.sh"
BASH = "/bin/bash"  # the bash 3.2 of macOS: the night must run with it
REAL_FOLDERS = (ROOT / "results" / "fresh", ROOT / "runs" / "fresh-night")
DONE = ("done", "retried")

# name -> the dry-run switches of that night (design 5.6; the numbers are the lines of its test table)
SWITCHES = {
    "plain": {"ARGO_FRESH_FAKE": "0"},  # 1 (a wrong value from outside: the script must set it to 1 itself)
    "untrained": {"FRESH_FAKE_UNTRAINED": "pass"},  # 2
    "c_pass": {"FRESH_FAKE_GATES": "c,pass"},  # 3
    "ccc": {"FRESH_FAKE_GATES": "c,c,c"},  # 4
    "aba": {"FRESH_FAKE_GATES": "a,b,a"},  # 5
    "timeout": {"FRESH_FAKE_TIMEOUT": "fresh-r3-ext1-1"},  # 6
    "kill": {"FRESH_FAKE_KILL": "fresh-practice-ext1-1"},  # 7
    "crash1": {"FRESH_FAKE_CRASH": "fresh-r1-ext1-1"},  # 8, once
    "crash2": {"FRESH_FAKE_CRASH": "fresh-r5-ext1-1:2"},  # 8, twice
    "deadline": {"FRESH_FAKE_DEADLINE": "fresh-r5-ext1-1"},  # 9
    "budget": {"FRESH_FAKE_BUDGET": "1", "FRESH_FAKE_GATES": "c,pass"},  # 10
    "kill_run": {"FRESH_FAKE_KILL": "fresh-r4-ext1-1"},  # a guard kill of a learning run
    "kill_gateb": {"FRESH_FAKE_KILL": "fresh-gateb-ext1-1"},  # a guard kill of gate B
    "guard": {"FRESH_FAKE_GUARD": "1", "FRESH_FAKE_DEADLINE": "fresh-gatec-ext1-0"},  # one fake step through the guard
    "kill247": {"FRESH_FAKE_KILL": "fresh-r3-ext1-1:247"},  # macOS itself killed the job (the guard passes on -9)
}
SLOW_SMOKE = {"sec_per_question": 5.0, "questions_per_email": 2.0, "sec_per_train_step": 5.0, "sec_model_load": 20.0,
              "failed": None}  # fmt: skip


def night_env(base: Path, **more: str) -> dict:
    """The env of one dry night. Every FRESH_ and ARGO_FRESH_ switch of the caller is taken out first."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("FRESH_", "ARGO_FRESH_"))}
    env.update(FRESH_FAKE="1", FRESH_TIER="smoke", FRESH_PRACTICE_CASES="120", FRESH_HOURS="2",
               FRESH_RESULTS=str(base / "results"), FRESH_RUNS=str(base / "runs"),
               FRESH_NIGHT_DIR=str(base / "night"))  # fmt: skip
    env.update(more)
    return env


def start(base: Path, **more: str) -> subprocess.CompletedProcess:
    return subprocess.run([BASH, SCRIPT, "--inner"], cwd=ROOT, env=night_env(base, **more), capture_output=True,
                          text=True, timeout=900)  # fmt: skip


@dataclass
class Night:
    base: Path
    code: int
    output: str
    extra: dict = field(default_factory=dict)

    @property
    def night(self) -> Path:
        return self.base / "night"

    @property
    def results(self) -> Path:
        return self.base / "results"

    @property
    def runs(self) -> Path:
        return self.base / "runs"

    def rows(self) -> list[dict]:
        return nl.read_status(self.night / "STATUS.md")

    def state(self, step: str) -> str:
        """The last state of a step ("" when it has no line). `step` is given without the "dry-" in front."""
        states = [r["state"] for r in self.rows() if r["step"] in (step, "dry-" + step)]
        return states[-1] if states else ""

    def ran(self, step: str) -> bool:
        """The step finished in one of the starts of this night."""
        return any(r["state"].split(" ")[0] in DONE for r in self.rows() if r["step"] in (step, "dry-" + step))

    def chosen(self) -> dict:
        return json.loads((self.results / "chosen.json").read_text())

    def report(self) -> str:
        return (self.results / "REPORT.md").read_text()

    def command(self, step: str) -> str:
        """The command line of a step: the first line the step runner wrote into NIGHT/<step>.out."""
        return (self.night / f"dry-{step}.out").read_text().splitlines()[0]

    def tries(self, step: str) -> list[str]:
        """The exit codes of every try of a step, from state.tsv."""
        lines = (self.night / "state.tsv").read_text().splitlines()
        return [x.split("\t")[2] for x in lines if x.split("\t")[1] == "dry-" + step]


def run_plain(base: Path, name: str) -> Night:
    p = start(base, **SWITCHES[name])
    return Night(base, p.returncode, p.stdout + p.stderr)


def run_restart(base: Path, name: str) -> Night:
    """Test 12: a full night, then the same night started again."""
    first = start(base)
    tsv = (base / "night" / "state.tsv").read_text()
    report = base / "results" / "REPORT.md"
    extra = {"first_code": first.returncode, "tsv": tsv, "first_rows": nl.read_status(base / "night" / "STATUS.md"),
             "first_report": report.read_text() if report.exists() else None}  # fmt: skip
    p = start(base)
    return Night(base, p.returncode, p.stdout + p.stderr, extra)


def run_cut(base: Path, name: str) -> Night:
    """A smoke.json with very slow speeds is in the night folder: the plan must cut steps."""
    (base / "night").mkdir(parents=True)
    (base / "night" / "smoke.json").write_text(json.dumps(SLOW_SMOKE))
    first = start(base)
    plan = json.loads((base / "night" / "plan.json").read_text())
    p = start(base)  # a new start: the steps that are done need no time any more
    return Night(base, p.returncode, p.stdout + p.stderr, {"first_code": first.returncode, "first_plan": plan})


def run_fallback(base: Path, name: str) -> Night:
    """The report script cannot write its file (a folder is in the way): the fallback report must be there.
    The deadline switch makes this a night in which no step runs."""
    (base / "results" / "REPORT.md.tmp").mkdir(parents=True)
    p = start(base, FRESH_FAKE_DEADLINE="fresh-gateb-ext1-0")
    return Night(base, p.returncode, p.stdout + p.stderr)


def run_term(base: Path, name: str) -> Night:
    """Test 11: a TERM signal to the script while a step runs. Then the night is started again."""
    step = "dry-fresh-r1-ext1-1"
    proc = subprocess.Popen([BASH, SCRIPT, "--inner"], cwd=ROOT, env=night_env(base, FRESH_FAKE_SLOW="fresh-r1-ext1-1:300"),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)  # fmt: skip
    current = base / "night" / "current_step"
    seen = False
    end = time.time() + 600
    while time.time() < end and proc.poll() is None:
        if current.exists() and current.read_text().split("\n")[0] == step:
            seen = True
            break
        time.sleep(0.2)
    time.sleep(1.0)  # the step runner has started the step by now
    t0 = time.time()
    proc.send_signal(signal.SIGTERM)
    out, _ = proc.communicate(timeout=600)
    extra = {"seen": seen, "code": proc.returncode, "seconds": time.time() - t0,
             "rows": nl.read_status(base / "night" / "STATUS.md"),
             "report": (base / "results" / "REPORT.md").exists(),
             "pid_file": (base / "night" / "running.pid").exists()}  # fmt: skip
    p = start(base)  # a new start, without the slow switch
    return Night(base, p.returncode, out + p.stdout + p.stderr, extra)


def run_redo_gates(base: Path, name: str) -> Night:
    """The practice round crashes twice, so the first start ends in limited mode. Then a new start without the
    crash: the gate loop must run again."""
    first = start(base, FRESH_FAKE_CRASH="fresh-practice-ext1-1:2")
    extra = {"first_code": first.returncode, "first_chosen": json.loads((base / "results" / "chosen.json").read_text()),
             "first_rows": nl.read_status(base / "night" / "STATUS.md"),
             "open": (base / "night" / "gateloop.open").exists()}  # fmt: skip
    p = start(base)
    return Night(base, p.returncode, first.stdout + p.stdout + p.stderr, extra)


def run_limited_restart(base: Path, name: str) -> Night:
    """Three practice rounds miss gate C (a gate loop that got through, mode limited). Then a new start: the
    loop is over and must not run again. The deadline switch stops both starts after the loop (R1 is the first
    learning run since 29 Nov)."""
    switches = {"FRESH_FAKE_GATES": "c,c,c", "FRESH_FAKE_DEADLINE": "fresh-r1-ext1-1"}
    first = start(base, **switches)
    extra = {"first_code": first.returncode, "tsv": (base / "night" / "state.tsv").read_text(),
             "first_rows": nl.read_status(base / "night" / "STATUS.md")}  # fmt: skip
    p = start(base, **switches)
    return Night(base, p.returncode, p.stdout + p.stderr, extra)


def run_report_term(base: Path, name: str) -> Night:
    """A TERM signal while the report step runs (the old report is put aside by then). No other step runs."""
    (base / "results").mkdir(parents=True)
    (base / "results" / "REPORT.md").write_text("the report of an earlier start\n")
    proc = subprocess.Popen([BASH, SCRIPT, "--inner"], cwd=ROOT, env=night_env(base, FRESH_FAKE_DEADLINE="fresh-gateb-ext1-0"),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)  # fmt: skip
    log = base / "night" / "night.log"
    seen = False
    end = time.time() + 600
    while time.time() < end and proc.poll() is None:
        if log.exists() and "report: scores" in log.read_text():
            seen = True
            break
        time.sleep(0.05)
    proc.send_signal(signal.SIGTERM)
    out, _ = proc.communicate(timeout=600)
    return Night(base, proc.returncode, out, {"seen": seen})


def run_smoke_kill(base: Path, name: str) -> Night:
    """The smoke step (a fake one, FRESH_FAKE_SMOKE=1) is stopped for memory: the night stops. Then a new start:
    the smoke step must run again. The deadline switch ends the second start right after it."""
    first = start(base, FRESH_FAKE_SMOKE="1", FRESH_FAKE_KILL="smoke")
    extra = {"first_code": first.returncode, "first_out": first.stdout + first.stderr,
             "first_rows": nl.read_status(base / "night" / "STATUS.md"),
             "marker": (base / "night" / "smoke.killed").exists()}  # fmt: skip
    p = start(base, FRESH_FAKE_SMOKE="1", FRESH_FAKE_DEADLINE="fresh-gateb-ext1-0")
    return Night(base, p.returncode, p.stdout + p.stderr, extra)


def run_hard_kill(base: Path, name: str) -> Night:
    """H6: the night script is killed hard (kill -9) while a step runs. Its trap cannot run, so the step and the
    heartbeat loop are left behind. Then the night is started again: it must stop the old step first."""
    import psutil

    step = "dry-fresh-r1-ext1-1"
    env = night_env(base, FRESH_FAKE_SLOW="fresh-r1-ext1-1:300", FRESH_HEARTBEAT_SEC="1")
    proc = subprocess.Popen([BASH, SCRIPT, "--inner"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)  # fmt: skip
    pid_file = base / "night" / "step.pid"
    end = time.time() + 600
    while time.time() < end and proc.poll() is None and not (pid_file.exists() and step in pid_file.read_text()):
        time.sleep(0.2)
    time.sleep(1.0)  # the step runner has started the step by now
    family = psutil.Process(proc.pid).children(recursive=True)
    proc.kill()
    proc.wait()
    runner = int(pid_file.read_text().split()[0])
    extra = {"family": len(family), "runner_alive_after_kill": psutil.pid_exists(runner),
             "report_after_kill": (base / "results" / "REPORT.md").exists()}  # fmt: skip
    p = start(base)  # a new start, without the slow switch
    _, alive = psutil.wait_procs(family, timeout=10)  # the heartbeat loop ends by itself within a few seconds
    extra["left"] = [" ".join(x.cmdline()) for x in alive if x.is_running()]
    for x in alive:  # never leave a process behind, also when the test fails
        x.kill()
    return Night(base, p.returncode, p.stdout + p.stderr, extra)


RUNNERS = {**dict.fromkeys(SWITCHES, run_plain), "hard_kill": run_hard_kill, "restart": run_restart, "cut": run_cut, "term": run_term,
           "fallback": run_fallback, "redo_gates": run_redo_gates, "limited_restart": run_limited_restart,
           "report_term": run_report_term, "smoke_kill": run_smoke_kill}  # fmt: skip


def snapshot() -> dict[str, tuple[int, int]]:
    """Every file of the real results folder and the real night folder: path -> (size, change time)."""
    out = {}
    for folder in REAL_FOLDERS:
        for path in sorted(folder.rglob("*")) if folder.is_dir() else []:
            if path.is_file():
                st = path.stat()
                out[str(path)] = (st.st_size, st.st_mtime_ns)
    return out


def real_night_runs() -> bool:
    """A real night is running right now (its pre-flight runs this test file): its folders change by themselves."""
    try:
        os.kill(int((REAL_FOLDERS[1] / "running.pid").read_text().split()[0]), 0)
        return True
    except (OSError, ValueError, IndexError):
        return False


@pytest.fixture(scope="module")
def nights(tmp_path_factory) -> dict[str, Night]:
    """Every dry night of this file, started together. Also keeps what the real folders looked like before."""
    base = tmp_path_factory.mktemp("nights")
    before, busy = snapshot(), real_night_runs()
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 2)) as pool:
        jobs = {name: pool.submit(fn, base / name, name) for name, fn in RUNNERS.items()}
        out = {name: job.result() for name, job in jobs.items()}
    out["_real"] = Night(base, 0, "", {"before": before, "after": snapshot(), "busy": busy or real_night_runs()})
    return out


def all_steps() -> list[str]:
    return [s["name"] for s in nl.steps("dry-")]


def check(n: Night, every_step: bool = True) -> None:
    """What every dry night must show: exit 0, a real report, a status line per step, nothing left behind."""
    assert n.code == 0, n.output[-3000:]
    assert (n.results / "REPORT.md").exists()
    assert nl.FALLBACK_MARK not in n.report()  # the real report script wrote it
    assert "## 8. What ran and what did not" in n.report()
    assert not (n.night / "running.pid").exists()
    assert (n.night / "heartbeat.txt").exists()
    if every_step:
        have = {r["step"] for r in n.rows()}
        assert [s for s in all_steps() if s not in have] == []
    # every step that started was a dry step: no model, no memory guard
    for out in n.night.glob("dry-*.out"):
        first = out.read_text().splitlines()[0]
        if "fresh_gate.py" in first or "fresh_practice.py" in first:
            assert " --fake " in first, first
        if "FRESH_FAKE_GUARD" not in str(SWITCHES.get(n.base.name)):
            assert "guard.py" not in first, first


# ------------------------------------------------------------------------------------- without a night


def test_bash_syntax():
    assert subprocess.run([BASH, "-n", SCRIPT], cwd=ROOT).returncode == 0


def test_plan_only_prints_the_steps_and_runs_nothing(tmp_path):
    env = night_env(tmp_path, FRESH_PLAN_ONLY="1")
    for args in ([], ["--inner"]):  # also without --inner: the check comes before the restart in the background
        p = subprocess.run([BASH, SCRIPT, *args], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
        assert p.returncode == 0, p.stderr
        for step in all_steps():
            assert step in p.stdout
        assert "The night is started" not in p.stdout
    assert list(tmp_path.iterdir()) == []  # no folder was made, nothing ran


def test_plan_only_of_the_real_night_has_no_dry_names(tmp_path):
    env = night_env(tmp_path, FRESH_PLAN_ONLY="1")
    del env["FRESH_FAKE"]
    p = subprocess.run([BASH, SCRIPT], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
    assert p.returncode == 0 and "fresh-r4-ext1-1" in p.stdout and "dry-" not in p.stdout
    assert list(tmp_path.iterdir()) == []


def test_a_real_night_refuses_the_fake_model_switch(tmp_path):
    """ARGO_FRESH_FAKE=1 without FRESH_FAKE=1 would give fake numbers that look real. (FRESH_PLAN_ONLY is the
    safety net of this test: if the check were gone, the script would only print its plan.)"""
    env = night_env(tmp_path, FRESH_PLAN_ONLY="1", ARGO_FRESH_FAKE="1")
    del env["FRESH_FAKE"]
    p = subprocess.run([BASH, SCRIPT, "--inner"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
    assert p.returncode == 2 and "ARGO_FRESH_FAKE" in p.stderr
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "key, folder",
    [
        ("FRESH_RESULTS", str(REAL_FOLDERS[0])),
        ("FRESH_NIGHT_DIR", str(REAL_FOLDERS[1])),
        ("FRESH_RESULTS", "results/fresh"),  # a relative path: the script works from the repo folder
        ("FRESH_NIGHT_DIR", "runs/fresh-night"),
        ("FRESH_RESULTS", "results/fresh-dry/../fresh"),
        ("FRESH_NIGHT_DIR", "./runs/../runs/fresh-night/sub"),
    ],
)
def test_a_dry_night_refuses_the_real_folders(tmp_path, key, folder):
    env = night_env(tmp_path, FRESH_PLAN_ONLY="1", **{key: folder})
    p = subprocess.run([BASH, SCRIPT, "--inner"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
    assert p.returncode == 2 and "dry run must not use the real" in p.stderr


def test_a_dry_night_refuses_a_symlink_to_the_real_results(tmp_path):
    link = tmp_path / "link"
    link.symlink_to(REAL_FOLDERS[0], target_is_directory=True)  # the target need not be there
    env = night_env(tmp_path, FRESH_PLAN_ONLY="1", FRESH_RESULTS=str(link))
    p = subprocess.run([BASH, SCRIPT, "--inner"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
    assert p.returncode == 2 and "dry run must not use the real" in p.stderr


@pytest.mark.parametrize("value", ["true", "yes", "2", "0", " 1"])
def test_only_fresh_fake_1_is_a_dry_run(tmp_path, value):
    """Any other value would silently be a real night. (FRESH_PLAN_ONLY is the safety net of this test.)"""
    env = night_env(tmp_path, FRESH_PLAN_ONLY="1", FRESH_FAKE=value)
    for args in ([], ["--inner"]):
        p = subprocess.run([BASH, SCRIPT, *args], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
        assert p.returncode == 2 and "FRESH_FAKE" in p.stderr and "fresh-r4-ext1-1" not in p.stdout
    assert list(tmp_path.iterdir()) == []


def test_the_background_start_tells_the_person_to_stay(tmp_path):
    """The start without --inner returns at once. Its message must say that pre-flight and smoke can still stop
    the night. (A dry night in which no step runs; the test waits until it has ended.)"""
    env = night_env(tmp_path, FRESH_FAKE_DEADLINE="fresh-gateb-ext1-0")
    p = subprocess.run([BASH, SCRIPT], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
    try:
        assert p.returncode == 0 and "The night is started" in p.stdout
        assert "Stay until" in p.stdout and "preflight" in p.stdout and "smoke" in p.stdout
        assert "Only these two steps can stop the night" in p.stdout
    finally:
        log = tmp_path / "night" / "night.log"
        end = time.time() + 300
        while time.time() < end and not (log.exists() and "=== night end" in log.read_text()):
            time.sleep(0.5)
    assert "=== night end (exit code 0)" in log.read_text()


# ------------------------------------------------------------------------------------- the branches of 5.6


def test_1_plain_night_walks_every_step(nights):
    n = nights["plain"]
    check(n)
    gates = n.results / "gates"
    assert json.loads((gates / "dry-fresh-gatec-ext1-0" / "result.json").read_text())["passed"] is False
    assert json.loads((gates / "dry-fresh-gatec-ext1-1" / "result.json").read_text())["passed"] is True
    assert n.ran("fresh-practice-ext1-1") and n.state("fresh-practice-ext1-2").startswith("skipped (round 1 passed")
    c = n.chosen()
    assert (c["mode"], c["round"]) == ("full", 1) and c["adapter"].endswith("dry-fresh-practice-ext1-1/work/adapter")
    # the learning runs of PLAN_CENTRAL.md section 6, change 6, in this order: R1, R2, R3, R5, then R4
    learning = ["r1-ext1", "r2-ext1", "r3-ext1", "r5-ext1", "r4-ext1"]
    for step in learning:
        assert n.state(f"fresh-{step}-1") == "done", step
        assert f"dry-fresh-{step}-1" in n.report()
    assert [r["step"] for r in n.rows() if r["step"].startswith("dry-fresh-r")] == [f"dry-fresh-{s}-1" for s in learning]
    for system, step in zip(("F-R1", "F-R2", "F-R3", "F-R5", "F-R4"), learning, strict=True):
        cmd = n.command(f"fresh-{step}-1")
        assert f"--system {system} " in cmd and "--config configs/fresh_look.yaml" in cmd, step
    # R4file, solution 2, the bonus runs and the check-world run are not part of the night (PLAN_CENTRAL.md 9)
    for step in ("r4file-ext1", "s2practice-ext1", "s2gatec-ext1", "noteout-ext1", "wrongnote-ext1", "r4-seed2"):
        assert n.state(f"fresh-{step}-1") == "" and not (n.runs / f"dry-fresh-{step}-1").exists(), step
    assert not (n.results / "gates" / "dry-fresh-s2gatec-ext1-1").exists()
    # the main number of a learning run in STATUS.md is delta right and safe broken
    r4 = [r for r in n.rows() if r["step"] == "dry-fresh-r4-ext1-1"][-1]
    assert r4["number"].startswith("delta ") and "safe broken" in r4["number"]


def test_a_dry_night_cannot_load_a_model(nights):
    """The night was started with ARGO_FRESH_FAKE=0 from outside. The script set it to 1 for every step: the
    weekly training inside scripts/run.py (which has no --fake flag) used the fake trainer."""
    n = nights["plain"]
    assert "ARGO_FRESH_FAKE=1" in (n.night / "night.log").read_text()
    made = json.loads(
        (n.runs / "dry-fresh-r4-ext1-1" / "weekly" / "week01" / "adapter" / "adapter_config.json").read_text()
    )
    assert made["fake"] is True
    assert json.loads((n.runs / "dry-fresh-practice-ext1-1" / "work" / "adapter" / "adapter_config.json").read_text())[
        "fake"
    ]


def test_2_untrained_passes_no_practice(nights):
    n = nights["untrained"]
    check(n)
    for r in (1, 2, 3):
        assert n.state(f"fresh-practice-ext1-{r}").startswith("skipped (the untrained model passed gate C")
    assert list(n.runs.glob("dry-fresh-practice-*")) == []
    c = n.chosen()
    assert (c["adapter"], c["round"], c["mode"]) == (None, 0, "full")
    assert n.ran("fresh-r3-ext1-1") and n.ran("fresh-r4-ext1-1")


def test_3_second_round_resumes_with_weak_shapes(nights):
    n = nights["c_pass"]
    check(n)
    assert n.ran("fresh-practice-ext1-1") and n.ran("fresh-practice-ext1-2")
    assert n.state("fresh-practice-ext1-3").startswith("skipped (round 2 passed gate C")
    cmd = n.command("fresh-practice-ext1-2")
    assert f"--resume {n.runs}/dry-fresh-practice-ext1-1/work/adapter" in cmd
    assert f"--weak {n.results}/gates/dry-fresh-gatec-ext1-1/result.json" in cmd
    assert "--resume" not in n.command("fresh-practice-ext1-1")
    c = n.chosen()
    assert (c["round"], c["mode"]) == (2, "full") and c["practice_run"] == "dry-fresh-practice-ext1-2"


def test_4_three_failed_rounds_give_limited_mode(nights):
    n = nights["ccc"]
    check(n)
    assert all(n.ran(f"fresh-practice-ext1-{r}") and n.ran(f"fresh-gatec-ext1-{r}") for r in (1, 2, 3))
    assert n.chosen()["mode"] == "limited"
    # the bar was missed, and the five learning runs happen anyway (decision 14 of 28 Nov, PLAN_ABLATION.md 10)
    for step in ("r1-ext1", "r2-ext1", "r3-ext1", "r5-ext1", "r4-ext1"):
        assert n.state(f"fresh-{step}-1") == "done", step
    assert "bar missed" in n.report() and "limited" in n.report()


def test_5_no_gate_c_after_round_0(nights):
    n = nights["aba"]
    check(n)
    assert [p.name for p in sorted((n.results / "gates").glob("dry-fresh-gatec-*"))] == ["dry-fresh-gatec-ext1-0"]
    assert n.state("fresh-gateb-ext1-1").startswith("skipped (gate A of round 1 was not passed")
    assert n.state("fresh-gatec-ext1-2").startswith("skipped (gate B of round 2 was not passed")
    c = n.chosen()
    assert (c["round"], c["adapter"], c["mode"]) == (0, None, "limited") and c["why"].startswith("best gate C")
    assert n.ran("fresh-r4-ext1-1") and n.ran("fresh-r1-ext1-1")


def test_6_a_step_over_its_time_limit_is_stopped(nights):
    n = nights["timeout"]
    check(n)
    assert (n.night / "dry-fresh-r3-ext1-1.timeout").exists()
    assert n.state("fresh-r3-ext1-1") == "timeout" and n.tries("fresh-r3-ext1-1") == ["exit 124"]  # no second try
    assert n.ran("fresh-r2-ext1-1") and n.ran("fresh-r5-ext1-1") and n.ran("fresh-r4-ext1-1")  # before and after it
    assert "`dry-fresh-r3-ext1-1`: timeout" in n.report()


def test_7_guard_kill_of_practice_runs_again_with_half_the_cases(nights):
    n = nights["kill"]
    check(n)
    assert (n.night / "dry-fresh-practice-ext1-1.killed").exists()
    assert n.state("fresh-practice-ext1-1") == "killed" and n.tries("fresh-practice-ext1-1") == ["exit 137"]
    assert n.state("fresh-practice-ext1-1b").startswith("done (changed second try after a guard kill: --cases 60")
    assert json.loads((n.runs / "dry-fresh-practice-ext1-1b" / "done.json").read_text())["cases"] == 60
    adapter = f"{n.runs}/dry-fresh-practice-ext1-1b/work/adapter"
    for g in "abc":
        assert (
            json.loads((n.results / "gates" / f"dry-fresh-gate{g}-ext1-1" / "result.json").read_text())["adapter"]
            == adapter
        )
    assert n.chosen()["practice_run"] == "dry-fresh-practice-ext1-1b"
    assert "dry-fresh-practice-ext1-1b" in n.report()


def test_7b_guard_kill_of_a_learning_run(nights):
    n = nights["kill_run"]
    check(n)
    assert n.state("fresh-r4-ext1-1") == "killed" and (n.night / "dry-fresh-r4-ext1-1.killed").exists()
    assert n.state("fresh-r4-ext1-1b").startswith("done (changed second try")
    cmd = n.command("fresh-r4-ext1-1b")
    assert "--set fresh.weekly.max_cases=300 --set fresh.grid.per_kind=8" in cmd
    assert all(n.ran(f"fresh-{s}-ext1-1") for s in ("r1", "r2", "r3", "r5"))  # R4 runs last: the others are done


def test_7c_guard_kill_of_gate_b(nights):
    n = nights["kill_gateb"]
    check(n)
    assert n.state("fresh-gateb-ext1-1") == "killed"
    assert "--set fresh.log_prompts=false" in n.command("fresh-gateb-ext1-1b")
    assert "--thresholds-from dry-fresh-gateb-ext1-1b" in n.command("fresh-gatec-ext1-1")
    assert n.chosen()["gate_b_run"] == "dry-fresh-gateb-ext1-1b" and n.chosen()["mode"] == "full"


def test_8_a_crash_runs_once_more(nights):
    n = nights["crash1"]
    check(n)
    assert n.tries("fresh-r1-ext1-1") == ["exit 1", "exit 0"]
    assert n.state("fresh-r1-ext1-1") == "retried"
    assert not (n.night / "dry-fresh-r1-ext1-1.failed").exists()


def test_8_two_crashes_skip_the_step_and_the_night_goes_on(nights):
    n = nights["crash2"]
    check(n)
    assert n.tries("fresh-r5-ext1-1") == ["exit 1", "exit 1"]
    assert n.state("fresh-r5-ext1-1") == "failed" and (n.night / "dry-fresh-r5-ext1-1.failed").exists()
    assert n.ran("fresh-r2-ext1-1") and n.ran("fresh-r4-ext1-1")  # R4 comes after R5: the night went on
    assert "`dry-fresh-r5-ext1-1`: failed" in n.report()


def test_9_past_the_deadline_only_the_report_runs(nights):
    n = nights["deadline"]
    check(n)
    assert n.ran("fresh-r1-ext1-1") and n.ran("fresh-r2-ext1-1") and n.ran("fresh-r3-ext1-1")  # before R5
    for step in ("r5-ext1", "r4-ext1"):
        assert n.state(f"fresh-{step}-1") == "skipped (time limit of the night)", step
        assert not (n.runs / f"dry-fresh-{step}-1").exists()
    assert n.state("report") == "done" and "skipped (time limit of the night)" in n.report()


def test_10_gate_budget_used_up_takes_the_best_round(nights):
    n = nights["budget"]
    check(n)
    assert n.ran("fresh-practice-ext1-1") and n.ran("fresh-gatec-ext1-1")
    assert n.state("fresh-practice-ext1-2").startswith("skipped (gate budget used up")
    assert list(n.runs.glob("dry-fresh-practice-ext1-2*")) == []
    c = n.chosen()
    assert (c["mode"], c["round"]) == ("limited", 1)  # rounds 0 and 1 are equal at gate C: the later one
    assert n.ran("fresh-r3-ext1-1") and n.ran("fresh-r4-ext1-1")  # limited mode: the runs happen anyway


def test_11_a_stop_signal_still_gives_a_report(nights):
    n = nights["term"]
    x = n.extra
    assert x["seen"], "the slow step never started"
    assert x["code"] == 143  # stopped by TERM
    assert x["seconds"] < 60  # the 300-second step was stopped, not waited for
    assert x["report"] and not x["pid_file"]
    stopped = [r for r in x["rows"] if r["step"] == "dry-fresh-r1-ext1-1"]
    assert len(stopped) == 1 and stopped[0]["state"].startswith("failed (the night got a stop signal")
    assert [r for r in x["rows"] if r["step"] == "report"][-1]["state"] == "done"
    assert not any(r["step"] == "dry-fresh-r3-ext1-1" for r in x["rows"])  # the night did not go on
    # the new start: what was done is skipped, the stopped step runs from zero (its half folder is moved away).
    # R1 is the first learning run, so no learning run was done before it: the four after it run in the new start
    check(n)
    assert n.state("fresh-r1-ext1-1") == "done" and n.state("choose") == "skipped (done)"
    assert n.state("fresh-r3-ext1-1") == "done" and n.state("fresh-r4-ext1-1") == "done"


def test_11b_a_hard_kill_leaves_a_step_behind_and_the_new_start_stops_it(nights):
    n = nights["hard_kill"]
    x = n.extra
    assert x["family"] >= 2  # the step runner and the heartbeat loop were running
    assert x["runner_alive_after_kill"]  # kill -9: no trap, the step lived on
    assert not x["report_after_kill"]
    assert x["left"] == []  # the new start stopped the old step; the heartbeat loop ended by itself
    check(n)
    states = [r["state"] for r in n.rows() if r["step"] == "dry-fresh-r1-ext1-1"]
    assert states == ["failed (the night was killed while this step ran)", "done"]
    assert n.tries("fresh-r1-ext1-1") == ["exit 0"]  # it ran once, from zero, in the new start
    assert n.state("fresh-r3-ext1-1") == "done" and n.state("fresh-r4-ext1-1") == "done"  # R1 is the first run
    assert not (n.night / "step.pid").exists()
    assert "was still running" in (n.night / "night.log").read_text()


def test_an_old_pid_file_of_another_program_does_not_block_a_start(tmp_path):
    """running.pid names a living process that is not a night script (the pid was given to another program)."""
    (tmp_path / "night").mkdir()
    (tmp_path / "night" / "running.pid").write_text(f"{os.getpid()}\n")  # this test process: alive, not a night
    p = start(tmp_path, FRESH_FAKE_DEADLINE="fresh-gateb-ext1-0")
    assert p.returncode == 0, (p.stdout + p.stderr)[-2000:]
    assert "running already" not in p.stdout + p.stderr
    assert (tmp_path / "results" / "REPORT.md").exists()


def test_a_failed_preflight_stops_the_night_at_once_with_a_report(tmp_path):
    """H1: a FAIL in the pre-flight stops the night before any step. STATUS.md names the failed check, and a
    report is still written (the fallback report: there is nothing to score)."""
    p = start(tmp_path, FRESH_FAKE_PREFLIGHT="fail")
    assert p.returncode == 2, (p.stdout + p.stderr)[-2000:]
    rows = nl.read_status(tmp_path / "night" / "STATUS.md")
    assert [r["step"] for r in rows] == ["preflight", "report"]  # no other step started
    assert rows[0]["state"] == "failed" and "FAIL disk" in rows[0]["number"]
    assert "PRE-FLIGHT FAILED" in (tmp_path / "night" / "night.log").read_text()
    assert not list((tmp_path / "night").glob("dry-*.out")) and not (tmp_path / "results" / "chosen.json").exists()
    report = (tmp_path / "results" / "REPORT.md").read_text()
    assert "preflight" in report and "FAIL disk" in report
    assert not (tmp_path / "night" / "running.pid").exists()
    # a new start without the switch goes on as a normal night (stopped here by the deadline switch)
    p = start(tmp_path, FRESH_FAKE_DEADLINE="fresh-gateb-ext1-0")
    assert p.returncode == 0
    assert [r["state"] for r in nl.read_status(tmp_path / "night" / "STATUS.md") if r["step"] == "preflight"][-1] == "done"


def test_12_a_second_start_skips_what_is_done(nights):
    n = nights["restart"]
    assert n.extra["first_code"] == 0
    check(n)
    assert (n.night / "state.tsv").read_text() == n.extra["tsv"]  # no step ran a second time
    first = n.extra["first_rows"]
    again = n.rows()[len(first) :]
    for r in first:
        if r["state"] == "done" and r["step"] not in ("preflight", "choose", "report") and "gate" not in r["step"] \
                and "practice-ext1" not in r["step"]:  # fmt: skip
            assert [a["state"] for a in again if a["step"] == r["step"]] == ["skipped (done)"], r["step"]
    # chosen.json is there: the gate loop is over and does not run again
    assert [a["state"] for a in again if a["step"] == "choose"] == ["skipped (done)"]
    assert not any("gate" in a["step"] and "s2" not in a["step"] for a in again)
    # the report is written again; the one of the first start is kept beside it
    assert [a["state"] for a in again if a["step"] == "report"] == ["done"]
    assert (n.results / "REPORT.prev.md").exists()
    assert "dry-fresh-r4-ext1-1" in n.report() and "delta" in n.report()


def test_a_new_start_runs_a_gate_loop_again_that_was_cut_short(nights):
    """H6: the practice round crashed twice, the first start chose limited mode. The new start must not keep that:
    the practice round gets its new try, the loop is chosen again, and the runs of the old choice are moved away."""
    n = nights["redo_gates"]
    x = n.extra
    assert x["first_code"] == 0
    assert (x["first_chosen"]["mode"], x["first_chosen"]["round"]) == ("limited", 0)
    assert x["open"]  # the first start wrote down that its loop was cut short
    first = {r["step"]: r["state"] for r in x["first_rows"]}
    assert first["dry-fresh-practice-ext1-1"] == "failed" and first["dry-fresh-r4-ext1-1"] == "done"
    assert first["dry-fresh-r3-ext1-1"] == "done"  # limited mode: the five runs happen anyway
    check(n)
    again = n.rows()[len(x["first_rows"]) :]
    states = {r["step"]: r["state"] for r in again}
    assert n.tries("fresh-practice-ext1-1") == ["exit 1", "exit 1", "exit 0"]
    assert states["dry-fresh-practice-ext1-1"] == "done" and states["dry-fresh-gatec-ext1-1"] == "done"
    assert states["dry-fresh-gatec-ext1-0"] == "skipped (done)"  # what was done is not done again
    assert states["choose"] == "done"
    c = n.chosen()
    assert (c["mode"], c["round"]) == ("full", 1) and c["adapter"].endswith("dry-fresh-practice-ext1-1/work/adapter")
    assert not (n.night / "gateloop.open").exists()
    # the five runs of the first start used the untrained model: they are in old/ and ran again with the new choice
    for step in ("r1-ext1", "r2-ext1", "r3-ext1", "r5-ext1", "r4-ext1"):
        assert list((n.night / "old").glob(f"dry-fresh-{step}-1-*")), step
        assert states[f"dry-fresh-{step}-1"] == "done", step
    assert "the choice changed since the earlier start" in (n.night / "night.log").read_text()


def test_a_new_start_keeps_a_limited_gate_loop_that_got_through(nights):
    """Three rounds missed the bar: that loop is over. A new start does not run it again and names the switch."""
    n = nights["limited_restart"]
    assert n.extra["first_code"] == 0 and n.code == 0, n.output[-3000:]
    assert n.chosen()["mode"] == "limited" and not (n.night / "gateloop.open").exists()
    assert (n.night / "state.tsv").read_text() == n.extra["tsv"]  # no step ran a second time
    again = n.rows()[len(n.extra["first_rows"]) :]
    assert [a["state"] for a in again if a["step"] == "choose"] == ["skipped (done)"]
    assert not any("gate" in a["step"] and "s2" not in a["step"] for a in again)
    assert "FRESH_REDO_GATES=1" in (n.night / "night.log").read_text()


def test_a_stop_signal_during_the_report_still_gives_a_report(nights):
    """H4: the signal comes after the old report was put aside. The report is finished first, then exit 143."""
    n = nights["report_term"]
    assert n.extra["seen"], "the report step never started"
    assert n.code == 143, n.output[-3000:]
    assert (n.results / "REPORT.md").exists() and "the report of an earlier start" not in n.report()
    assert "What ran and what did not" in n.report() or nl.FALLBACK_MARK in n.report()
    assert (n.results / "REPORT.prev.md").read_text() == "the report of an earlier start\n"
    assert n.state("report") == "done"
    assert not (n.night / "running.pid").exists()
    assert "=== night end (exit code 143)" in (n.night / "night.log").read_text()


def test_a_memory_kill_of_the_smoke_step_does_not_block_the_next_start(nights):
    n = nights["smoke_kill"]
    x = n.extra
    assert x["first_code"] == 3 and x["marker"]
    assert [r["state"] for r in x["first_rows"] if r["step"] == "smoke"] == ["killed"]
    assert "THE SMOKE STEP FAILED" in x["first_out"] and "Reason: memory" in x["first_out"]
    assert "guard.log" in x["first_out"] and "start the night again" in x["first_out"]
    assert not any(r["step"].startswith("dry-fresh-") for r in x["first_rows"])  # the night stopped there
    # the new start: the marker is moved away and the smoke step runs
    assert n.code == 0, n.output[-3000:]
    assert n.state("smoke") == "done" and n.state("project") == "done"
    assert not (n.night / "smoke.killed").exists() and list((n.night / "old").glob("smoke.killed-*"))
    assert "fresh_smoke.py" not in (n.night / "smoke.out").read_text()  # the fake command, never the real smoke script
    assert (n.results / "REPORT.md").exists()


def test_a_macos_memory_kill_counts_like_a_guard_kill(nights):
    """Exit 247 (scripts/guard.py passes on the -9 of a job that macOS killed): never the same settings again."""
    n = nights["kill247"]
    check(n)
    assert n.tries("fresh-r3-ext1-1") == ["exit 247"]  # no second try with the same settings
    assert n.state("fresh-r3-ext1-1") == "killed" and (n.night / "dry-fresh-r3-ext1-1.killed").exists()
    assert n.state("fresh-r3-ext1-1b").startswith("done (changed second try after a guard kill")
    assert "--set fresh.weekly.max_cases=300 --set fresh.grid.per_kind=8" in n.command("fresh-r3-ext1-1b")


def test_the_plan_cuts_steps_when_the_night_is_too_short(nights):
    """Design 5.5: with measured speeds (a smoke.json) the steps that do not fit are cut, in the fixed order.
    Since 29 Nov (PLAN_CENTRAL.md section 6, change 6) only R4 may be cut: R1, R2, R3, R5 and the gate loop
    never, so none of them is cut before R4."""
    n = nights["cut"]
    check(n)
    assert n.extra["first_code"] == 0
    plan = n.extra["first_plan"]
    assert plan["measured"] is True and plan["cut"] == ["dry-fresh-r4-ext1-1"] and not plan["fits"]
    assert n.state("project") == "done"
    assert all(n.ran(f"fresh-{s}-ext1-1") for s in ("r1", "r2", "r3", "r5")) and n.ran("fresh-gatec-ext1-1")
    for step in plan["cut"]:
        assert n.state(step).startswith("cut ("), step
        assert not (n.runs / step).exists()
    assert "cut (" in n.report()
    # the second start: the gate loop, R1, R2, R3 and R5 are done, their minutes are taken off the plan
    again = json.loads((n.night / "plan.json").read_text())
    assert again["used_min"] < 0 and again["available_min"] > plan["available_min"]
    assert again["cut"] == plan["cut"]  # R4 alone is still too slow for 2 hours
    assert n.state("fresh-r1-ext1-1") == "skipped (done)" and n.state("fresh-r4-ext1-1").startswith("cut (")


def test_the_fallback_report_when_the_report_script_fails(nights):
    n = nights["fallback"]
    assert n.code == 0, n.output[-3000:]
    assert nl.FALLBACK_MARK in n.report()
    assert "dry-fresh-r4-ext1-1" in n.report() and "time limit of the night" in n.report()
    assert n.state("report") == "done" and n.state("fresh-gateb-ext1-0") == "skipped (time limit of the night)"
    assert list(n.runs.glob("dry-*")) == []  # no step ran


def test_the_guard_command_line(nights):
    """One fake step through scripts/guard.py (not a model job), to check the command line the real night uses.
    The guard may stop the step when this Mac is short of memory right now: then the state is `killed`."""
    n = nights["guard"]
    check(n)
    cmd = n.command("fresh-gateb-ext1-0")
    assert f"scripts/guard.py --max-gb 8 --min-free-gb 1.5 --lock {n.night}/model.lock --log {n.night}/guard.log" in cmd
    assert (
        "--name dry-fresh-gateb-ext1-0 -- env PYTHONPATH=src HF_HUB_OFFLINE=1" in cmd and "fresh_gate.py --fake" in cmd
    )
    assert n.state("fresh-gateb-ext1-0").split(" ")[0] in ("done", "killed", "retried", "failed")
    assert (n.night / "guard.log").exists()
    assert n.state("fresh-r4-ext1-1") == "skipped (time limit of the night)"


def test_nothing_was_written_to_the_real_folders(nights):
    x = nights["_real"].extra
    for folder in REAL_FOLDERS:  # no dry name ever lands in a real folder
        assert [str(p) for p in folder.rglob("dry-*")] == [] if folder.is_dir() else True
    if x["busy"]:
        pytest.skip("a real night is running: its own folders change while this test runs")
    assert x["after"] == x["before"]
