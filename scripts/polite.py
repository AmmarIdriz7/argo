"""Share the laptop with a model job that another session runs (docs/plans/demo-map.md, rule 13).

    scripts/polite.py --ready            is the laptop ready for the night? one line per check, exit 0 if all pass
    scripts/polite.py -- <command ...>   wait until enough memory is free, then run the command

Why: scripts/guard.py kills a model job when the Mac has less than 1.5 GB of free memory. The demo build runs
tests and headless Chrome next to such a job and must never be the reason for a kill. So every heavy command of
the demo build waits here until --min-free-gb is free (default 2.5 GB).

This script loads no model and holds no lock.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from collections.abc import Callable

import psutil

GB = 1024**3
GUARD_LINE_GB = 1.5  # Makefile: scripts/guard.py --min-free-gb 1.5
MODEL_PEAK_GB = 4.75  # highest memory peak of a 3B model job so far (docs/STATUS_EXT.md, section 1)
DEMO_GB = 1.5  # our estimate for the demo build: one Claude session, pytest, one headless Chrome
NIGHT_FREE_GB = 8.0  # MODEL_PEAK_GB + GUARD_LINE_GB + DEMO_GB = 7.75, rounded up: needed before a model job starts
BESIDE_MODEL_GB = 3.0  # GUARD_LINE_GB + DEMO_GB: needed when the model job is already running
TEMPFAIL = 75  # exit code when we gave up waiting (the command was not run)


def available_gb() -> float:
    """Free memory, measured the same way as scripts/guard.py does."""
    return psutil.virtual_memory().available / GB


def wait_for_memory(min_free_gb: float, max_wait_s: float, read: Callable[[], float] = available_gb,
                    sleep: Callable[[float], None] = time.sleep, step_s: float = 30.0) -> float | None:  # fmt: skip
    """Seconds waited until `read()` is at least `min_free_gb`. None if `max_wait_s` passed first."""
    waited = 0.0
    while read() < min_free_gb:
        if waited >= max_wait_s:
            return None
        sleep(step_s)
        waited += step_s
    return waited


def power(pmset_text: str) -> tuple[bool, int | None]:
    """(on the charger, battery percent) from the output of `pmset -g batt`."""
    m = re.search(r"(\d+)%", pmset_text)
    return "AC Power" in pmset_text, int(m.group(1)) if m else None


def running(pattern: str) -> bool:
    """True if a process with this text in its command line runs (pgrep never matches itself)."""
    return subprocess.run(["pgrep", "-f", pattern], capture_output=True).returncode == 0


def ready_lines(free_gb: float, on_ac: bool, percent: int | None, awake: bool, model_job: bool) -> list[tuple[bool, str]]:
    """The checks for the night as (passed, text). The last line is information only."""
    need = BESIDE_MODEL_GB if model_job else NIGHT_FREE_GB
    why = "a model job is running already" if model_job else "a model job and the demo build together"
    return [
        (free_gb >= need, f"memory: {free_gb:.1f} GB free, need {need:.1f} GB ({why})"),
        (on_ac, f"power: {'on the charger' if on_ac else 'ON BATTERY, plug in the strong charger'}"
                + (f", battery {percent}%" if percent is not None else "")),  # fmt: skip
        (awake, "keep-awake: caffeinate is running" if awake else "keep-awake: no caffeinate, the Mac may sleep"),
        (True, f"model job: {'running (scripts/guard.py)' if model_job else 'none running now'}"),
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ready", action="store_true", help="print the checks for the night and exit")
    ap.add_argument("--min-free-gb", type=float, default=2.5)
    ap.add_argument("--max-wait", type=float, default=1800, help="seconds to wait for memory before giving up")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    if a.ready:
        batt = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True).stdout
        lines = ready_lines(available_gb(), *power(batt), running("caffeinate"), running("scripts/guard.py"))
        for ok, text in lines:
            print(("OK  " if ok else "NO  ") + text)
        good = all(ok for ok, _ in lines)
        print("READY" if good else "NOT READY")
        return 0 if good else 1
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not cmd:
        ap.error("give --ready or a command after --")
    waited = wait_for_memory(a.min_free_gb, a.max_wait)
    if waited is None:
        print(f"polite: still under {a.min_free_gb} GB free after {a.max_wait:.0f} s, not running: {' '.join(cmd)}",
              file=sys.stderr)  # fmt: skip
        return TEMPFAIL
    if waited:
        print(f"polite: waited {waited:.0f} s for memory", file=sys.stderr)
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
