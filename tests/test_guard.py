"""The memory guard (scripts/guard.py) must kill a job that grows, and leave a small job alone."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "scripts" / "guard.py"
sys.path.insert(0, str(ROOT / "scripts"))

import guard  # noqa: E402

GB = 1024**3


def test_check_reasons():
    assert guard.check(1 * GB, 8 * GB, 1, max_gb=8, min_free_gb=1.5) is None
    assert "limit" in guard.check(9 * GB, 8 * GB, 1, max_gb=8, min_free_gb=1.5)
    assert "free memory" in guard.check(1 * GB, 1 * GB, 1, max_gb=8, min_free_gb=1.5)
    assert "critical" in guard.check(1 * GB, 8 * GB, 4, max_gb=8, min_free_gb=1.5)


GROW = "import time\nx=[]\nfor _ in range(400):\n    x.append(bytearray(10*1024*1024)); time.sleep(0.02)\n"


def test_guard_kills_growing_job(tmp_path):
    log = tmp_path / "guard.log"
    cmd = [sys.executable, str(GUARD), "--name", "grow", "--max-gb", "0.3", "--min-free-gb", "0",
           "--interval", "0.1", "--log", str(log), "--lock", str(tmp_path / "m.lock"), "--", sys.executable, "-c", GROW]  # fmt: skip
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    assert proc.returncode == guard.KILLED
    last = json.loads(log.read_text().splitlines()[-1])
    assert last["event"] == "killed" and last["peak_gb"] < 1.5


MLX_GROW = (
    "import mlx.core as mx, time\nxs=[]\n"
    "for _ in range(60):\n    a=mx.zeros((25_000_000,)); mx.eval(a); xs.append(a); time.sleep(0.05)\n"
)


def test_guard_sees_gpu_memory(tmp_path):
    """MLX arrays live in GPU memory that RSS does not show. The guard must still kill the job."""
    pytest.importorskip("mlx.core")
    log = tmp_path / "guard.log"
    cmd = [sys.executable, str(GUARD), "--name", "mlx-grow", "--max-gb", "0.8", "--min-free-gb", "0",
           "--interval", "0.1", "--log", str(log), "--lock", str(tmp_path / "m.lock"), "--", sys.executable, "-c", MLX_GROW]  # fmt: skip
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    assert proc.returncode == guard.KILLED, proc.stderr
    assert json.loads(log.read_text().splitlines()[-1])["peak_gb"] >= 0.8  # the log rounds to 2 places, so a kill at 0.801 GB reads 0.8


def test_guard_passes_small_job(tmp_path):
    log = tmp_path / "guard.log"
    cmd = [sys.executable, str(GUARD), "--max-gb", "2", "--min-free-gb", "0", "--interval", "0.1",
           "--log", str(log), "--lock", str(tmp_path / "m.lock"), "--", sys.executable, "-c", "print('hi')"]  # fmt: skip
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0
    assert json.loads(log.read_text().splitlines()[-1])["event"] == "end"


def test_lock_runs_jobs_one_after_another(tmp_path):
    """Two guarded jobs with the same lock never overlap."""
    log, lock, out = tmp_path / "guard.log", tmp_path / "m.lock", tmp_path / "order.txt"
    code = f"import time; open({str(out)!r},'a').write('s'); time.sleep(0.6); open({str(out)!r},'a').write('e')"
    base = [sys.executable, str(GUARD), "--min-free-gb", "0", "--interval", "0.1", "--log", str(log), "--lock", str(lock), "--"]
    procs = [subprocess.Popen([*base, sys.executable, "-c", code]) for _ in range(2)]
    assert [p.wait(timeout=60) for p in procs] == [0, 0]
    assert out.read_text() == "sese"
