"""Backstop for the whole laptop during the night run (B1a).

scripts/guard.py protects each model job. This one protects against a job that was started
without the guard: every 30 seconds it logs free memory and pressure to runs/night/mem.log,
and kills any python process whose footprint is above --kill-gb.

    nohup .venv/bin/python scripts/memwatch.py &
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard import GB, footprint, pressure_level  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kill-gb", type=float, default=9.0)
    ap.add_argument("--interval", type=float, default=30.0)
    ap.add_argument("--log", type=Path, default=ROOT / "runs" / "night" / "mem.log")
    a = ap.parse_args()
    a.log.parent.mkdir(parents=True, exist_ok=True)
    while True:
        biggest = []
        for p in psutil.process_iter(["pid", "name"]):
            try:
                fp = footprint(p.pid, p.memory_info().rss)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
            biggest.append((fp, p.pid, p.info["name"]))
            if "python" in (p.info["name"] or "").lower() and fp > a.kill_gb * GB:
                p.kill()
                with a.log.open("a") as f:
                    f.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"), "event": "killed",
                                        "pid": p.pid, "gb": round(fp / GB, 2)}) + "\n")  # fmt: skip
        biggest.sort(reverse=True)
        rec = {
            "time": datetime.now().isoformat(timespec="seconds"),
            "available_gb": round(psutil.virtual_memory().available / GB, 2),
            "pressure": pressure_level(),
            "top": [[n, round(fp / GB, 2)] for fp, _, n in biggest[:4]],
        }
        with a.log.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
