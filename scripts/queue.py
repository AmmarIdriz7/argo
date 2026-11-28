"""Run the night's jobs one after another, each through scripts/guard.py (docs/NIGHT_RUN.md B1a, B6).

    PYTHONPATH=src nohup .venv/bin/python scripts/queue.py > /dev/null 2>&1 &

A plain loop of subprocesses, so it keeps running when Claude stops. One job at a time (one model on the laptop).

Jobs file (configs/jobs.yaml), in order:

    jobs:
      - {id: b3-full, system: B3, tier: full}               # -> scripts/run.py --system B3 --tier full --run-id b3-full
      - {id: v1-full, system: V1, tier: full, model: mlx-community/Qwen2.5-3B-Instruct-4bit}
      - {id: v2-train, cmd: [scripts/some_job.py, --flag]}  # any repo script, run with .venv/bin/python

A job is skipped when runs/<id>/scores.json or runs/<id>/done.json exists, so a restart costs nothing.
After a `cmd` job exits 0 the queue writes runs/<id>/done.json itself if the job did not.
The jobs file is read again after every job, so jobs can be appended while the queue runs.
Each job is tried once per queue start (a failed or killed job is not retried; B1a rule 8: change it first).
Every start, end and skip is one JSON line in runs/night/queue.log.
"""

from __future__ import annotations

import os
import sys

if __name__ == "queue":
    # This file shadows the standard library's `queue` for every script run from scripts/ (sys.path[0] is
    # scripts/), and mlx_lm, transformers and concurrent.futures import `queue`. Hand over the real module.
    _here = os.path.dirname(os.path.abspath(__file__))
    sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _here]
    del sys.modules["queue"]
    import importlib

    sys.modules["queue"] = importlib.import_module("queue")
    globals().update(sys.modules["queue"].__dict__)

import argparse
import json
import subprocess
import time
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
_venv_python = ROOT / ".venv" / "bin" / "python"
PY = str(_venv_python if _venv_python.exists() else sys.executable)
DEFAULT_JOBS = ROOT / "configs" / "jobs.yaml"
DEFAULT_LOG = ROOT / "runs" / "night" / "queue.log"


def log_line(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps({"time": datetime.now().isoformat(timespec="seconds"), **record}) + "\n")


def load_jobs(path: Path) -> list[dict]:
    jobs = (yaml.safe_load(path.read_text()) or {}).get("jobs") or []
    ids = [j["id"] for j in jobs]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate job ids in {path}")
    return jobs


def is_done(job_id: str, runs: Path) -> bool:
    return (runs / job_id / "scores.json").exists() or (runs / job_id / "done.json").exists()


def job_command(job: dict) -> list[str]:
    """The command the guard runs for one job."""
    if "cmd" in job:
        return [PY, *[str(x) for x in job["cmd"]]]
    cmd = [PY, "scripts/run.py", "--system", job["system"], "--tier", job["tier"], "--run-id", job["id"]]
    if job.get("model"):
        cmd += ["--model", job["model"]]
    return cmd


def guard_command(job: dict, memory: dict, guard_log: Path | None = None, lock: Path | None = None) -> list[str]:
    cmd = [PY, "scripts/guard.py", "--name", job["id"],
           "--max-gb", str(memory.get("guard_max_gb", 8.0)),
           "--min-free-gb", str(memory.get("guard_min_free_gb", 1.5))]  # fmt: skip
    if guard_log is not None:
        cmd += ["--log", str(guard_log)]
    if lock is not None:
        cmd += ["--lock", str(lock)]
    return [*cmd, "--", *job_command(job)]


def next_job(jobs: list[dict], tried: set[str], runs: Path, log: Path) -> dict | None:
    for job in jobs:
        if job["id"] in tried:
            continue
        tried.add(job["id"])
        if is_done(job["id"], runs):
            log_line(log, {"event": "skip", "id": job["id"], "why": "done"})
            continue
        return job
    return None


def run_queue(jobs_path: Path, runs: Path, log: Path, memory: dict, dry_run: bool = False,
              guard_log: Path | None = None, lock: Path | None = None) -> list[tuple[str, int]]:  # fmt: skip
    tried: set[str] = set()
    results = []
    env = os.environ | {"PYTHONPATH": str(ROOT / "src"), "HF_HUB_OFFLINE": "1"}
    log_line(log, {"event": "queue_start", "jobs": str(jobs_path), "pid": os.getpid()})
    while (job := next_job(load_jobs(jobs_path), tried, runs, log)) is not None:
        cmd = guard_command(job, memory, guard_log, lock)
        log_line(log, {"event": "start", "id": job["id"], "cmd": cmd})
        if dry_run:
            results.append((job["id"], 0))
            continue
        t0 = time.time()
        out = runs / job["id"]
        out.mkdir(parents=True, exist_ok=True)
        with (out / "stdout.log").open("a") as f:
            code = subprocess.run(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
        seconds = round(time.time() - t0, 1)
        if code == 0 and "cmd" in job and not is_done(job["id"], runs):
            (out / "done.json").write_text(json.dumps({"run_id": job["id"], "seconds": seconds, "by": "queue"}))
        log_line(log, {"event": "end", "id": job["id"], "exit": code, "seconds": seconds,
                       "killed_by_guard": code == 137})  # fmt: skip
        results.append((job["id"], code))
    log_line(log, {"event": "queue_end", "ran": len(results)})
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--jobs", type=Path, default=DEFAULT_JOBS)
    ap.add_argument("--runs", type=Path, default=ROOT / "runs")
    ap.add_argument("--log", type=Path, default=DEFAULT_LOG)
    ap.add_argument("--dry-run", action="store_true", help="log what would run, run nothing")
    a = ap.parse_args()
    memory = yaml.safe_load((ROOT / "configs" / "night.yaml").read_text()).get("memory", {})
    results = run_queue(a.jobs, a.runs, a.log, memory, a.dry_run)
    for job_id, code in results:
        print(f"{job_id}: exit {code}")
    return 0 if all(code == 0 for _, code in results) else 1


if __name__ == "__main__":
    sys.exit(main())
