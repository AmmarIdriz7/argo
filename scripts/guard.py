"""Memory guard for model jobs (docs/NIGHT_RUN.md, B1a).

Runs one command as a child process and kills it before the laptop runs out of memory.
Every 2 seconds it checks:
  - memory of the child and all its children (resident set), kill above --max-gb
  - free memory of the whole Mac, kill below --min-free-gb
  - macOS memory pressure level, kill when it is "critical"

    python scripts/guard.py --name v1-dev -- python scripts/some_job.py --flag

Exit code: the child's exit code, or 137 when the guard killed it.
Each start and end is one JSON line in runs/night/guard.log.
"""

from __future__ import annotations

import argparse
import ctypes
import fcntl
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LOG = ROOT / "runs" / "night" / "guard.log"
DEFAULT_LOCK = ROOT / "runs" / "night" / "model.lock"
KILLED = 137
GB = 1024**3


def pressure_level() -> int:
    """macOS memory pressure: 1 normal, 2 warning, 4 critical. 0 if unknown."""
    try:
        out = subprocess.run(
            ["sysctl", "-n", "kern.memorystatus_vm_pressure_level"], capture_output=True, text=True, timeout=5
        )
        return int(out.stdout.strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0


class _RusageInfo(ctypes.Structure):
    # rusage_info_v2: a 16-byte uuid, then uint64 fields; index 7 is ri_phys_footprint.
    _fields_ = [("uuid", ctypes.c_uint8 * 16)] + [(f"f{i}", ctypes.c_uint64) for i in range(40)]


try:
    _LIBPROC = ctypes.CDLL("/usr/lib/libproc.dylib")
except OSError:
    _LIBPROC = None


def footprint(pid: int, fallback_rss: int) -> int:
    """Memory macOS charges to the process, GPU (Metal) buffers included.

    Plain RSS misses MLX's GPU memory on Apple silicon (measured: 1.5 GB array, RSS 0.03 GB),
    so the guard uses phys_footprint, the number macOS itself uses when it runs out of memory.
    """
    if _LIBPROC is not None:
        info = _RusageInfo()
        if _LIBPROC.proc_pid_rusage(pid, 2, ctypes.byref(info)) == 0:
            return max(int(info.f7), fallback_rss)
    return fallback_rss


def tree_rss(proc: psutil.Process) -> int:
    """Footprint of the job and all its children, in bytes."""
    total = 0
    for p in [proc, *proc.children(recursive=True)]:
        try:
            total += footprint(p.pid, p.memory_info().rss)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return total


def check(rss: int, available: int, pressure: int, max_gb: float, min_free_gb: float) -> str | None:
    """The reason to kill, or None. Pure function, tested in tests/test_guard.py."""
    if rss > max_gb * GB:
        return f"job uses {rss / GB:.2f} GB > limit {max_gb} GB"
    if available < min_free_gb * GB:
        return f"free memory {available / GB:.2f} GB < {min_free_gb} GB"
    if pressure >= 4:
        return "macOS memory pressure is critical"
    return None


def kill_tree(proc: psutil.Process) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        for p in [*proc.children(recursive=True), proc]:
            try:
                p.kill()
            except psutil.NoSuchProcess:
                pass


def log_line(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"time": datetime.now().isoformat(timespec="seconds"), **record}
    with path.open("a") as f:
        f.write(json.dumps(record) + "\n")


def run(cmd: list[str], name: str, max_gb: float, min_free_gb: float, interval: float, log: Path,
        lock: Path | None = DEFAULT_LOCK) -> int:  # fmt: skip
    """Run cmd under the guard. With a lock file, only one guarded job runs at a time on the laptop
    (B1 rule 10): a second job waits here until the first one ends."""
    if lock is not None:
        lock.parent.mkdir(parents=True, exist_ok=True)
        handle = lock.open("w")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log_line(log, {"event": "waiting", "name": name})
            print(f"[guard] {name} waits for the running model job to end", file=sys.stderr)
            fcntl.flock(handle, fcntl.LOCK_EX)
    log_line(log, {"event": "start", "name": name, "cmd": cmd, "max_gb": max_gb, "min_free_gb": min_free_gb})
    child = subprocess.Popen(cmd, start_new_session=True)
    proc = psutil.Process(child.pid)
    peak = 0
    reason = None
    while child.poll() is None:
        rss = tree_rss(proc)
        peak = max(peak, rss)
        reason = check(rss, psutil.virtual_memory().available, pressure_level(), max_gb, min_free_gb)
        if reason:
            kill_tree(proc)
            child.wait()
            break
        time.sleep(interval)
    code = KILLED if reason else child.returncode
    log_line(
        log,
        {"event": "killed" if reason else "end", "name": name, "reason": reason, "exit": code, "peak_gb": round(peak / GB, 2)},
    )
    if reason:
        print(f"[guard] killed {name}: {reason} (peak {peak / GB:.2f} GB)", file=sys.stderr)
    return code


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", default="job")
    ap.add_argument("--max-gb", type=float, default=8.0)
    ap.add_argument("--min-free-gb", type=float, default=1.5)
    ap.add_argument("--interval", type=float, default=2.0)
    ap.add_argument("--log", type=Path, default=DEFAULT_LOG)
    ap.add_argument("--lock", type=Path, default=DEFAULT_LOCK, help="one guarded job at a time")
    ap.add_argument("--no-lock", action="store_true")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not cmd:
        ap.error("no command given after --")
    sys.exit(run(cmd, a.name, a.max_gb, a.min_free_gb, a.interval, a.log, None if a.no_lock else a.lock))


if __name__ == "__main__":
    main()
