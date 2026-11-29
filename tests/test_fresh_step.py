"""The step runner (scripts/fresh_step.py): the exit code goes through, and a step that runs too long is killed
together with everything it started (docs/plans/fresh-build-design.md 5.2, H2)."""

import signal
import subprocess
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
STEP = ROOT / "scripts" / "fresh_step.py"
sys.path.insert(0, str(ROOT / "scripts"))

import fresh_step  # noqa: E402

# A child that starts a grandchild in a NEW SESSION (as scripts/guard.py starts its job), writes both pids to a
# file, and then sleeps 30 seconds.
PARENT = (
    "import os, subprocess, sys, time\n"
    "g = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'], start_new_session=True)\n"
    "open(sys.argv[1], 'w').write(f'{os.getpid()} {g.pid}')\n"
    "time.sleep(30)\n"
)


def gone(pid: int, wait: float = 5.0) -> bool:
    """True when the process is gone (or only a zombie waits to be collected) within `wait` seconds."""
    end = time.time() + wait
    while time.time() < end:
        try:
            if psutil.Process(pid).status() == psutil.STATUS_ZOMBIE:
                return True
        except psutil.NoSuchProcess:
            return True
        time.sleep(0.1)
    return False


def run(args, **kw):
    return subprocess.run([sys.executable, str(STEP), *args], capture_output=True, text=True, timeout=60, **kw)


def test_exit_code_goes_through(tmp_path):
    out = tmp_path / "a.out"
    for code in (0, 3, 137):
        p = run(["--name", "a", "--out", str(out), "--", sys.executable, "-c", f"print('hi'); raise SystemExit({code})"])
        assert p.returncode == code
    text = out.read_text()
    assert text.count("\nhi\n") == 3  # appended: every try is kept
    assert "exit 137" in text and not (tmp_path / "a.timeout").exists()


def test_a_fast_step_under_a_limit_is_not_a_timeout(tmp_path):
    p = run(["--max-sec", "20", "--timeout-file", str(tmp_path / "t"), "--", sys.executable, "-c", "pass"])
    assert p.returncode == 0 and not (tmp_path / "t").exists()


def test_timeout_kills_child_and_grandchild(tmp_path):
    pids, tfile, out = tmp_path / "pids", tmp_path / "s.timeout", tmp_path / "s.out"
    t0 = time.time()
    p = run(["--name", "slow", "--max-sec", "1", "--grace", "1", "--out", str(out), "--timeout-file", str(tfile),
             "--", sys.executable, "-c", PARENT, str(pids)])  # fmt: skip
    assert p.returncode == fresh_step.TIMEOUT == 124
    assert time.time() - t0 < 15  # far below the 30 seconds of the sleep
    child, grandchild = (int(x) for x in pids.read_text().split())
    assert gone(child) and gone(grandchild)
    assert "time limit of 1 seconds" in tfile.read_text() and "slow" in tfile.read_text()
    assert "stopped by the time limit" in out.read_text()


def test_killed_by_a_signal_gives_128_plus(tmp_path):
    code = "import os, signal; os.kill(os.getpid(), signal.SIGKILL)"
    assert run(["--", sys.executable, "-c", code]).returncode == 128 + signal.SIGKILL == 137


def test_term_on_the_runner_stops_the_tree(tmp_path):
    pids = tmp_path / "pids"
    proc = subprocess.Popen([sys.executable, str(STEP), "--grace", "1", "--", sys.executable, "-c", PARENT, str(pids)])
    end = time.time() + 20
    while not (pids.exists() and len(pids.read_text().split()) == 2) and time.time() < end:
        time.sleep(0.1)
    time.sleep(0.7)  # one look at the children, so the grandchild is known
    proc.send_signal(signal.SIGTERM)
    assert proc.wait(timeout=20) == 128 + signal.SIGTERM
    child, grandchild = (int(x) for x in pids.read_text().split())
    assert gone(child) and gone(grandchild)


def test_max_sec_0_or_less_means_the_time_is_over(tmp_path):
    """The night passes "seconds left to the deadline". 0 must never mean "no limit": the command is not
    started, the timeout file is written, exit 124. The same for a number below 0."""
    for i, sec in enumerate(("0", "-5")):
        mark, tfile, out = tmp_path / f"ran{i}", tmp_path / f"z{i}.timeout", tmp_path / f"z{i}.out"
        t0 = time.time()
        p = run(["--name", "late", "--max-sec", sec, "--out", str(out), "--timeout-file", str(tfile),
                 "--", sys.executable, "-c", f"import time; open({str(mark)!r}, 'w'); time.sleep(3)"])  # fmt: skip
        assert p.returncode == 124 and time.time() - t0 < 2.5
        assert not mark.exists()  # the command never ran
        assert "late: not started" in tfile.read_text() and "not started" in out.read_text()


def test_no_limit_is_its_own_flag(tmp_path):
    tfile = tmp_path / "t"
    code = "import time; time.sleep(1.2)"
    for args in (["--no-limit"], ["--no-limit", "--max-sec", "0"], []):  # no --max-sec at all: also no limit
        p = run([*args, "--timeout-file", str(tfile), "--", sys.executable, "-c", code])
        assert p.returncode == 0 and not tfile.exists()


# A child that starts a grandchild in a new session, waits a moment (so the runner sees it) and then FAILS,
# as a guard that is killed while its model job runs.
LEAVES_ONE_BEHIND = (
    "import os, subprocess, sys, time\n"
    "g = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'], start_new_session=True,\n"
    "                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
    "open(sys.argv[1], 'w').write(f'{os.getpid()} {g.pid}')\n"
    "time.sleep(1.5)\n"
    "raise SystemExit(int(sys.argv[2]))\n"
)


def test_a_failed_step_does_not_leave_its_job_running(tmp_path):
    pids, out = tmp_path / "pids", tmp_path / "f.out"
    p = run(["--name", "f", "--grace", "1", "--out", str(out), "--", sys.executable, "-c", LEAVES_ONE_BEHIND,
             str(pids), "9"])  # fmt: skip
    assert p.returncode == 9  # the exit code still goes through
    grandchild = int(pids.read_text().split()[1])
    assert gone(grandchild)
    assert "1 processes it left behind were stopped" in out.read_text()
    assert "left behind" in p.stderr
    # a step that ended well is left alone (exit 0: nothing is killed)
    p = run(["--name", "g", "--", sys.executable, "-c", LEAVES_ONE_BEHIND, str(pids), "0"])
    grandchild = int(pids.read_text().split()[1])
    try:
        assert p.returncode == 0 and psutil.pid_exists(grandchild) and "left behind" not in p.stderr
    finally:
        psutil.Process(grandchild).kill()


def test_missing_command(tmp_path):
    assert run(["--", str(tmp_path / "no-such-program")]).returncode == 127
    assert run(["--name", "x"]).returncode == 2  # no command at all: usage error
