"""The step runner of the fresh night: one command with a time limit (docs/plans/fresh-build-design.md 5.2, H2).

    python scripts/fresh_step.py --name NAME --max-sec 3600 --out NIGHT/NAME.out \
        --timeout-file NIGHT/NAME.timeout -- python scripts/guard.py ... -- python scripts/run.py ...

It starts the command in a new session and waits. It is the watchdog of the night:

- The command ends in time      -> this script ends with the command's exit code (137 stays 137). When the
                                   code is not 0, processes the command left behind are stopped too.
- The time limit is over        -> the command AND every process it started are killed, the timeout file is
                                   written with the reason, exit code 124.
- This script gets TERM/INT/HUP -> it kills the same process tree and ends with 128 + the signal number.
- `--max-sec` is 0 or less      -> the time is over already: the command is NOT started, the timeout file is
                                   written, exit code 124. (The night computes the limit as "seconds left to the
                                   deadline"; a 0 from that sum must never mean "no limit".)

No time limit at all is only for calls by hand: leave `--max-sec` out, or say `--no-limit`.

Why "every process it started" needs care: scripts/guard.py starts its job in a new session, so killing only the
command (or only its process group) would leave the model job alive. So while the command runs, this script
looks at its children every half second and remembers them all. At the end of the time it kills the deepest ones
first.

No model is loaded here and nothing of argo is imported.
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import psutil

TIMEOUT = 124  # exit code when the time limit stopped the step (the same number the `timeout` tool uses)
POLL_SEC = 0.5  # how often we look for new children
GRACE_SEC = 5.0  # time between the polite stop (TERM) and the hard stop (KILL)


def seen_tree(root: psutil.Process, seen: dict[int, psutil.Process]) -> None:
    """Add every living child, grandchild, ... of `root` to `seen` (pid -> process). Old entries stay, so a
    grandchild whose parent already ended is still known."""
    try:
        for p in root.children(recursive=True):
            seen.setdefault(p.pid, p)
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass


def kill_tree(root: psutil.Process, seen: dict[int, psutil.Process], grace: float = GRACE_SEC) -> int:
    """Stop `root` and everything in `seen`: first TERM (children before parents), then KILL after `grace` seconds
    for whatever is still alive. Returns how many processes were alive at the start."""
    seen_tree(root, seen)
    procs = [*reversed(list(seen.values())), root]  # children were found parent first, so reversed = deepest first
    alive = [p for p in procs if _running(p)]
    for p in alive:
        _signal(p, signal.SIGTERM)
    _, still = psutil.wait_procs(alive, timeout=grace)
    for p in still:
        _signal(p, signal.SIGKILL)
    psutil.wait_procs(still, timeout=3)
    return len(alive)


def _running(p: psutil.Process) -> bool:
    # psutil compares the start time too, so a pid that was given to a new process does not count.
    try:
        return p.is_running() and p.status() != psutil.STATUS_ZOMBIE
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False


def _signal(p: psutil.Process, sig: int) -> None:
    try:
        p.send_signal(sig)
    except (psutil.NoSuchProcess, psutil.AccessDenied, ProcessLookupError):
        pass


def run_step(cmd: list[str], name: str = "step", max_sec: float | None = None, out: Path | None = None,
             timeout_file: Path | None = None, grace: float = GRACE_SEC, poll: float = POLL_SEC) -> int:  # fmt: skip
    """Run `cmd` and return the exit code as described at the top. max_sec None means no time limit; 0 or less
    means the time is over already (the command is not started, exit 124)."""
    handle = None
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        handle = out.open("a")  # append: a second try of the same step keeps the output of the first
    if max_sec is not None and max_sec <= 0:
        reason = (f"{name}: not started, the time limit of {max_sec:g} seconds was over already "
                  f"at {datetime.now():%d %b %H:%M:%S}. 0 processes were stopped.")  # fmt: skip
        return _timed_out(reason, timeout_file, handle)
    if handle:
        limit = "no limit" if max_sec is None else f"limit {max_sec:g} s"
        handle.write(f"=== {name}: start {datetime.now():%d %b %H:%M:%S}, {limit}: {' '.join(cmd)}\n")
        handle.flush()
    try:
        child = subprocess.Popen(cmd, stdout=handle, stderr=subprocess.STDOUT if handle else None,
                                 start_new_session=True)  # fmt: skip
    except OSError as e:
        print(f"fresh_step {name}: cannot start the command: {e}", file=sys.stderr)
        if handle:
            handle.write(f"=== {name}: cannot start: {e}\n")
            handle.close()
        return 127
    root = psutil.Process(child.pid)
    seen: dict[int, psutil.Process] = {}

    def stop(signum, _frame):
        kill_tree(root, seen, grace)
        if handle:
            handle.write(f"=== {name}: stopped by signal {signum}\n")
            handle.close()
        sys.exit(128 + signum)

    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, stop)

    t0 = time.monotonic()
    code: int | None = None
    while code is None:
        seen_tree(root, seen)
        if max_sec is not None and time.monotonic() - t0 >= max_sec:
            break
        wait = poll if max_sec is None else max(0.01, min(poll, max_sec - (time.monotonic() - t0)))
        try:
            code = child.wait(timeout=wait)
        except subprocess.TimeoutExpired:
            pass

    if code is None:  # the time is over
        n = kill_tree(root, seen, grace)
        child.wait()
        reason = (f"{name}: stopped by the time limit of {max_sec:g} seconds "
                  f"at {datetime.now():%d %b %H:%M:%S}. {n} processes were stopped.")  # fmt: skip
        return _timed_out(reason, timeout_file, handle)
    left = 0
    if code != 0:
        # The command failed. Something it started may live on in another session (the guard was killed, its
        # model job was not). Such a job would keep the model in memory and block every later step.
        left = kill_tree(root, seen, grace)
    if handle:
        handle.write(f"=== {name}: exit {code} after {time.monotonic() - t0:.0f} s\n")
        if left:
            handle.write(f"=== {name}: {left} processes it left behind were stopped\n")
        handle.close()
    if left:
        print(f"fresh_step {name}: {left} processes it left behind were stopped", file=sys.stderr)
    return code if code >= 0 else 128 - code  # ended by a signal: 128 + the signal number, as a shell reports it


def _timed_out(reason: str, timeout_file: Path | None, handle) -> int:
    """Write the reason to the timeout file, the output file and stderr; return the timeout exit code."""
    if timeout_file is not None:
        timeout_file.parent.mkdir(parents=True, exist_ok=True)
        timeout_file.write_text(reason + "\n")
    if handle:
        handle.write(f"=== {reason}\n")
        handle.close()
    print(f"fresh_step {reason}", file=sys.stderr)
    return TIMEOUT


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run one night step with a time limit.")
    ap.add_argument("--name", default="step")
    ap.add_argument("--max-sec", type=float, default=None,
                    help="time limit in seconds; 0 or less = the time is over, the command is not started")
    ap.add_argument("--no-limit", action="store_true", help="no time limit at all (for calls by hand)")
    ap.add_argument("--out", type=Path, help="file for the command's output (appended)")
    ap.add_argument("--timeout-file", type=Path, help="written when the time limit stopped the step")
    ap.add_argument("--grace", type=float, default=GRACE_SEC, help="seconds between TERM and KILL")
    ap.add_argument("cmd", nargs=argparse.REMAINDER, help="-- command ...")
    a = ap.parse_args(argv)
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not cmd:
        ap.error("no command given (put it after --)")
    return run_step(cmd, a.name, None if a.no_limit else a.max_sec, a.out, a.timeout_file, a.grace)


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUNBUFFERED", "1")  # so NAME.out shows progress while the step runs
    sys.exit(main())
