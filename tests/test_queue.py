"""scripts/queue.py: order, skip on done, done marker, failures, the guard in front, and no shadowing of `queue`."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys

from argo.config import REPO

spec = importlib.util.spec_from_file_location("argo_job_queue", REPO / "scripts" / "queue.py")
jq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jq)


def write_jobs(path, jobs: list[dict]) -> None:
    path.write_text(json.dumps({"jobs": jobs}))  # JSON is valid YAML


def test_run_jobs_in_order_skip_done_and_mark(tmp_path):
    runs, log, jobs = tmp_path / "runs", tmp_path / "queue.log", tmp_path / "jobs.yaml"
    (runs / "old").mkdir(parents=True)
    (runs / "old" / "scores.json").write_text("{}")
    write_jobs(jobs, [
        {"id": "old", "cmd": ["-c", "raise SystemExit(5)"]},
        {"id": "ok", "cmd": ["-c", "print('hi')"]},
        {"id": "bad", "cmd": ["-c", "raise SystemExit(3)"]},
    ])  # fmt: skip
    results = jq.run_queue(jobs, runs, log, {"guard_max_gb": 8, "guard_min_free_gb": 0.1},
                           guard_log=tmp_path / "guard.log", lock=tmp_path / "m.lock")  # fmt: skip
    assert results == [("ok", 0), ("bad", 3)]
    assert (runs / "ok" / "done.json").exists() and not (runs / "bad" / "done.json").exists()
    assert "hi" in (runs / "ok" / "stdout.log").read_text()
    assert [json.loads(x)["event"] for x in (tmp_path / "guard.log").read_text().splitlines()] == ["start", "end"] * 2
    events = [json.loads(line) for line in log.read_text().splitlines()]
    assert [(e["event"], e.get("id")) for e in events] == [
        ("queue_start", None), ("skip", "old"), ("start", "ok"), ("end", "ok"), ("start", "bad"), ("end", "bad"),
        ("queue_end", None),
    ]  # fmt: skip
    # a second start skips both done jobs and tries the failed one again
    assert jq.run_queue(jobs, runs, log, {}, dry_run=True) == [("bad", 0)]


def test_every_job_goes_through_the_guard():
    cmd = jq.guard_command({"id": "v1-dev", "system": "V1", "tier": "dev", "model": "m"},
                           {"guard_max_gb": 8.0, "guard_min_free_gb": 1.5})  # fmt: skip
    assert cmd[1] == "scripts/guard.py" and cmd[cmd.index("--max-gb") + 1] == "8.0"
    run = cmd[cmd.index("--") + 1 :]
    assert run[1:] == ["scripts/run.py", "--system", "V1", "--tier", "dev", "--run-id", "v1-dev", "--model", "m"]


def test_the_real_jobs_file_loads():
    jobs = jq.load_jobs(REPO / "configs" / "jobs.yaml")
    assert jobs and all("cmd" in j or {"system", "tier"} <= set(j) for j in jobs)


def test_scripts_queue_does_not_shadow_the_standard_library():
    """Scripts run from scripts/ put it first on sys.path; `import queue` must still give the stdlib module."""
    code = "import sys; sys.path.insert(0, 'scripts'); import queue, concurrent.futures; print(queue.Queue.__module__)"
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "queue"
    assert "lib/python" in subprocess.run([sys.executable, "-c", code.replace("Queue.__module__", "__file__")],
                                          cwd=REPO, capture_output=True, text=True).stdout  # fmt: skip
