"""Pause model jobs when the battery is nearly empty (the laptop hibernated once on 21 Nov at 1%).

With a weak charger (27 W) the battery drains slowly under GPU load even on AC power. Every 60 s this reads
`pmset -g batt`. At or below --low percent it sends SIGSTOP to the running job processes (scripts/run.py,
scripts/train_brain2.py, scripts/obey_compare.py, scripts/obey_checkpoints.py and their children), so the idle laptop can charge. At or above
--high percent it sends SIGCONT. A paused job loses nothing; it continues where it stopped. Logs to
runs/ext/battery.log.

    nohup .venv/bin/python scripts/battery_pause.py &
"""

from __future__ import annotations

import argparse
import json
import re
import signal
import subprocess
import time
from datetime import datetime
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
JOB_MARKERS = ("scripts/run.py", "scripts/train_brain2.py", "scripts/obey_compare.py", "scripts/obey_checkpoints.py",
               "scripts/obey_rule.py",
               "mlx_lora.py")


def battery() -> tuple[int, bool]:
    """(percent, on AC)."""
    out = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True).stdout
    m = re.search(r"(\d+)%", out)
    return (int(m.group(1)) if m else 100), "AC Power" in out


def job_processes() -> list[psutil.Process]:
    procs = []
    for p in psutil.process_iter(["pid", "cmdline"]):
        cmd = " ".join(p.info["cmdline"] or [])
        if any(mark in cmd for mark in JOB_MARKERS) and "guard.py" not in cmd:
            procs.append(p)
    return procs


def send(procs: list[psutil.Process], sig: int) -> list[int]:
    done = []
    for p in procs:
        try:
            p.send_signal(sig)
            done.append(p.pid)
        except psutil.NoSuchProcess:
            pass
    return done


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--low", type=int, default=3)
    ap.add_argument("--high", type=int, default=12)
    ap.add_argument("--log", type=Path, default=ROOT / "runs" / "ext" / "battery.log")
    a = ap.parse_args()
    a.log.parent.mkdir(parents=True, exist_ok=True)
    paused = False
    while True:
        pct, ac = battery()
        event = None
        if not paused and pct <= a.low:
            pids, paused, event = send(job_processes(), signal.SIGSTOP), True, "pause"
        elif paused and pct >= a.high:
            pids, paused, event = send(job_processes(), signal.SIGCONT), False, "resume"
        if event:
            with a.log.open("a") as f:
                f.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"), "event": event,
                                    "battery": pct, "ac": ac, "pids": pids}) + "\n")  # fmt: skip
        time.sleep(60)


if __name__ == "__main__":
    main()
