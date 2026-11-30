"""The pre-flight (scripts/fresh_preflight.py, design 5.7 H1): every check with made-up facts, the line format,
the exit code, and --dry. No test here starts pytest, loads a model or looks at the real laptop state."""

import fcntl
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fresh_preflight as pf  # noqa: E402

GB = 1024**3


def test_power():
    on = "Now drawing from 'AC Power'\n -InternalBattery-0 (id=1)\t100%; charged; 0:00 remaining present: true\n"
    off = "Now drawing from 'Battery Power'\n -InternalBattery-0 (id=1)\t71%; discharging; 4:10 remaining\n"
    assert pf.check_power(on) == ("PASS", "power", "Now drawing from 'AC Power'")
    assert pf.check_power(off)[0] == "FAIL" and "Battery Power" in pf.check_power(off)[2]
    assert pf.check_power("")[0] == "FAIL"


def test_power_on_battery_with_a_minimum():
    off = "Now drawing from 'Battery Power'\n -InternalBattery-0 (id=1)\t59%; discharging; 7:15 remaining\n"
    assert pf.battery_percent(off) == 59
    assert pf.check_power(off, 40) == ("PASS", "power", "on battery, 59% (allowed from 40%)")
    assert pf.check_power(off, 60)[0] == "FAIL"
    assert pf.check_power(off)[0] == "FAIL"


def test_disk_and_memory():
    assert pf.check_disk(20 * GB) == ("PASS", "disk", "20.0 GB free, need 20")
    assert pf.check_disk(19 * GB) == ("FAIL", "disk", "19.0 GB free, need 20")
    assert pf.check_memory(5.0, 5.0)[0] == "PASS"
    assert pf.check_memory(4.9, 5.0) == ("FAIL", "memory", "4.9 GB free, need 5")


def make_snapshot(hub: Path, model: str, names) -> Path:
    snap = hub / ("models--" + model.replace("/", "--")) / "snapshots" / "abcdef0123"
    snap.mkdir(parents=True)
    for n in names:
        (snap / n).write_text("x")
    return snap


def test_model_files(tmp_path):
    model = "org/Tiny-4bit"
    assert pf.check_model(tmp_path, model)[0] == "FAIL"  # not in the cache at all
    snap = make_snapshot(tmp_path, model, ["config.json", "tokenizer_config.json", "tokenizer.json"])
    r = pf.check_model(tmp_path, model)
    assert r[0] == "FAIL" and "a weights file" in r[2]
    (snap / "model.safetensors.index.json").write_text("x")  # an index file is not the weights
    assert pf.check_model(tmp_path, model)[0] == "FAIL"
    (snap / "model.safetensors").write_text("x")
    assert pf.check_model(tmp_path, model)[0] == "PASS"
    (snap / "config.json").unlink()
    r = pf.check_model(tmp_path, model)
    assert r[0] == "FAIL" and "config.json" in r[2]


def test_hub_dir_from_env(tmp_path):
    assert pf.hub_dir({"HF_HUB_CACHE": "/a/b"}) == Path("/a/b")
    assert pf.hub_dir({"HF_HOME": "/h"}) == Path("/h/hub")
    assert pf.hub_dir({}).parts[-3:] == (".cache", "huggingface", "hub")


def test_imports_and_tests_checks():
    assert pf.check_imports(0) == ("PASS", "imports", "mlx.core and mlx_lm import")
    r = pf.check_imports(1, "Traceback\nModuleNotFoundError: No module named 'mlx_lm'")
    assert r[0] == "FAIL" and "No module named" in r[2]
    assert pf.check_tests(0, "460 passed in 80.1s") == ("PASS", "tests", "460 passed in 80.1s")
    assert pf.check_tests(1, "1 failed, 12 passed")[0] == "FAIL"
    assert pf.check_tests(1, "") == ("FAIL", "tests", "pytest exit 1")


def test_lock_free_and_held(tmp_path):
    lock = tmp_path / "night" / "model.lock"
    r = pf.check_lock(lock)
    assert r[0] == "PASS" and "is free" in r[2]
    with lock.open("w") as holder:  # another program holds the lock, as scripts/guard.py does
        fcntl.flock(holder, fcntl.LOCK_EX | fcntl.LOCK_NB)
        r = pf.check_lock(lock)
        assert r[0] == "FAIL" and "held" in r[2]
    assert pf.check_lock(lock)[0] == "PASS"  # given back: free again
    # the check itself gives the lock back at once
    with lock.open("w") as again:
        fcntl.flock(again, fcntl.LOCK_EX | fcntl.LOCK_NB)


def test_stale_pid_file_is_cleared_and_logged(tmp_path):
    lock, pid_file = tmp_path / "model.lock", tmp_path / "running.pid"
    pid_file.write_text("4242\n")
    r = pf.check_lock(lock, pid_file, alive=lambda pid: False)
    assert r[0] == "PASS" and "cleared a stale running.pid" in r[2] and "4242" in r[2]
    assert not pid_file.exists()
    pid_file.write_text("not a number")
    assert pf.check_lock(lock, pid_file, alive=lambda pid: True)[0] == "PASS" and not pid_file.exists()


def test_living_pid_file(tmp_path):
    lock, pid_file = tmp_path / "model.lock", tmp_path / "running.pid"
    pid_file.write_text("4242\n")
    r = pf.check_lock(lock, pid_file, alive=lambda pid: True)
    assert r[0] == "FAIL" and "running already" in r[2] and pid_file.exists()
    # the night script that started the pre-flight wrote its own pid: that is fine
    r = pf.check_lock(lock, pid_file, alive=lambda pid: True, own=[4242])
    assert r[0] == "PASS" and pid_file.exists()


def test_model_job_words():
    job = pf.is_model_job
    assert job(["python", "scripts/mlx_lora.py", "--train"]) == "mlx_lora.py"
    assert job(["/x/.venv/bin/python", "/repo/scripts/guard.py", "--name", "a"]) == "guard.py"
    assert job(["python", "scripts/run.py", "--system", "F-R4"]) == "run.py"
    assert job(["python", "scripts/fresh_practice.py"]) == "fresh_practice.py"
    assert job(["python", "scripts/fresh_gate.py", "--gate", "A"]) == "fresh_gate.py"
    assert job(["python", "scripts/train_brain2.py"]) == "train_brain2.py"
    assert job(["python", "-m", "mlx_lm.lora", "--model", "m"]) == "mlx_lm"
    assert job(["/usr/local/bin/ollama", "serve"]) == "ollama"
    assert job(["/Applications/Ollama.app/Contents/MacOS/Ollama"]) == "ollama"
    # not model jobs: a test file with a similar name, a shell line that only mentions a script, another run.py
    assert job(["python", "-m", "pytest", "tests/test_fresh_gate.py"]) is None
    assert job(["zsh", "-c", "grep mlx_lm scripts/guard.py | head"]) is None
    assert job(["python", "other/run.py"]) is None
    assert job(["vim", "notes about ollama.txt"]) is None
    assert job([]) is None
    # code on the command line that loads the model library (a session that holds a model)
    assert job(["python", "-c", "from mlx_lm import load; m, t = load('x'); input()"]) == "mlx_lm"
    assert job(["/x/.venv/bin/python3.11", "-u", "-c", "import mlx_lm, time; time.sleep(999)"]) == "mlx_lm"
    assert job(["python", "-c", "print('mlx_lm is a library')"]) is None  # only names it
    assert job(["zsh", "-c", "grep 'import mlx_lm' scripts/*.py"]) is None  # not python
    # guard.py / run.py started from inside scripts/ (the working folder tells it)
    assert job(["python", "guard.py", "--name", "a"], cwd="/repo/scripts") == "guard.py"
    assert job(["python", "./run.py", "--system", "F-R4"], cwd="/repo/scripts/") == "run.py"
    assert job(["python", "run.py"], cwd="/repo/other") is None
    assert job(["python", "run.py"]) is None and job(["python", "run.py"], cwd=None) is None


def test_no_model_process():
    procs = [(10, ["zsh"]), (11, ["python", "scripts/guard.py", "--name", "x"]), (12, ["python", "-m", "mlx_lm.lora"])]
    r = pf.check_no_model_process(procs)
    assert r[0] == "FAIL" and "guard.py (pid 11)" in r[2] and "mlx_lm (pid 12)" in r[2]
    assert pf.check_no_model_process(procs, ignore=[11, 12])[0] == "PASS"
    assert pf.check_no_model_process([(10, ["zsh"])]) == ("PASS", "no-model-process", "no other model job is running")
    # with the working folder as a third field (what process_list() gives)
    r = pf.check_no_model_process([(13, ["python", "guard.py"], "/repo/scripts"), (14, ["python", "guard.py"], None)])
    assert r[0] == "FAIL" and "guard.py (pid 13)" in r[2] and "pid 14" not in r[2]
    assert all(len(p) == 3 for p in pf.process_list()[:5])


def make_world(folder: Path, emails: int, counted: int | None = None) -> Path:
    (folder / "stream").mkdir(parents=True)
    manifest = {"version": "argo-ext-1.0", "counts": {"stream/stream": emails if counted is None else counted}}
    (folder / "manifest.json").write_text(json.dumps(manifest))
    rows = [json.dumps({"request_id": f"REQ-{i:05d}"}) for i in range(emails)]
    (folder / "stream" / "stream_requests.jsonl").write_text("\n".join(rows) + "\n")
    return folder


def test_look_world(tmp_path):
    good = make_world(tmp_path / "ext-1", 331)
    r = pf.check_look_world(good)
    assert r[0] == "PASS" and "331 emails" in r[2]
    r = pf.check_look_world(make_world(tmp_path / "short", 330))
    assert r[0] == "FAIL" and "330" in r[2]
    assert pf.check_look_world(make_world(tmp_path / "lie", 331, counted=300))[0] == "FAIL"
    assert pf.check_look_world(tmp_path / "missing")[0] == "FAIL"
    (good / "stream" / "stream_requests.jsonl").write_text("{not json\n")
    r = pf.check_look_world(good)
    assert r[0] == "FAIL" and "does not load" in r[2]


def test_exam_world(tmp_path):
    log = tmp_path / "exam_opens.log"
    look = {"fresh_look.yaml": {"data": {"dir": "data/worlds/ext-1", "version": "argo-ext-1.0"}}}
    assert pf.check_exam_world(log, {}, look) == ("PASS", "exam-world", "ext-seed3 is untouched")  # no log
    log.write_text("\n")
    assert pf.check_exam_world(log, {}, look)[0] == "PASS"  # an empty log
    log.write_text("2026-11-28T20:00:00+00:00\targo-ext-1.0-seed20261203\tscripts/run.py --final\n")
    r = pf.check_exam_world(log, {}, look)
    assert r[0] == "FAIL" and "was opened" in r[2]
    log.unlink()
    r = pf.check_exam_world(log, {"ARGO_FINAL": "1"}, look)
    assert r[0] == "FAIL" and "ARGO_FINAL" in r[2]
    for data in ({"dir": "data/worlds/ext-seed3"}, {"dir": "x", "version": "argo-ext-1.0-seed20261203"}):
        r = pf.check_exam_world(log, {}, {**look, "fresh_bad.yaml": {"data": data}})
        assert r[0] == "FAIL" and "fresh_bad.yaml points at the exam world" in r[2]


def test_the_real_fresh_configs_do_not_point_at_the_exam_world():
    configs = pf.fresh_configs(ROOT / "configs")
    assert "fresh_look.yaml" in configs and "unreadable" not in configs["fresh_look.yaml"]
    assert pf.check_exam_world(Path("/no/such/log"), {}, configs)[0] == "PASS"


def test_folders(tmp_path):
    a, b = tmp_path / "results" / "fresh", tmp_path / "runs"
    r = pf.check_folders([a, b])
    assert r[0] == "PASS" and a.is_dir() and b.is_dir() and list(a.iterdir()) == []  # the temp file is gone
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(stat.S_IRUSR | stat.S_IXUSR)  # read-only
    try:
        if os.access(locked, os.W_OK):
            pytest.skip("this user can write everywhere (root)")
        r = pf.check_folders([a, locked])
        assert r[0] == "FAIL" and str(locked) in r[2]
        assert pf.check_folders([locked / "below"])[0] == "FAIL"  # cannot be made either
    finally:
        locked.chmod(stat.S_IRWXU)


def test_line_format():
    assert pf.line(("PASS", "disk", "82.4 GB free, need 20")) == "PASS disk: 82.4 GB free, need 20"
    assert pf.line(("FAIL", "power", "not on the charger")) == "FAIL power: not on the charger"
    assert pf.line(("SKIP", "tests", "not checked in a dry run")) == "SKIP tests: not checked in a dry run"


def test_report_exit_code_and_file(tmp_path, capsys):
    night = tmp_path / "night"
    good = [("PASS", "disk", "ok"), ("SKIP", "tests", "not checked in a dry run")]
    assert pf.report(good, night) == 0
    assert (night / "preflight.txt").read_text() == "PASS disk: ok\nSKIP tests: not checked in a dry run\n"
    assert pf.report([*good, ("FAIL", "power", "not on the charger")], night) == 1
    assert "FAIL power: not on the charger" in (night / "preflight.txt").read_text()
    assert "FAIL power: not on the charger" in capsys.readouterr().out


def test_a_check_that_breaks_is_a_fail_not_a_crash(tmp_path, monkeypatch):
    def boom(_world):
        raise RuntimeError("disk on fire")

    monkeypatch.setattr(pf, "check_look_world", boom)
    results = pf.collect(tmp_path / "n", tmp_path / "r", tmp_path / "runs", dry=True)
    broken = [r for r in results if r[1] == "look-world"][0]
    assert broken[0] == "FAIL" and "disk on fire" in broken[2]


def dry_env(tmp_path) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("FRESH_", "ARGO_"))}
    env.update(FRESH_RESULTS=str(tmp_path / "results"), FRESH_RUNS=str(tmp_path / "runs"))
    return env


def test_dry_run_prints_skip_for_the_model_checks(tmp_path):
    """The whole script with --dry: SKIP for the seven checks of the laptop state, the others really run.
    It is started without PYTHONPATH, as the design's done-check starts it."""
    night = tmp_path / "night"
    env = dry_env(tmp_path)
    env.pop("PYTHONPATH", None)
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "fresh_preflight.py"), "--dry", "--night-dir", str(night)],
                       capture_output=True, text=True, timeout=120, env=env, cwd=tmp_path)  # fmt: skip
    lines = p.stdout.splitlines()
    assert [x.split(":")[0] for x in lines] == [
        "SKIP power", "PASS disk", "SKIP memory", "SKIP model", "SKIP imports", "SKIP lock",
        "SKIP no-model-process", "PASS look-world", "PASS exam-world", "PASS folders", "SKIP tests",
    ], p.stdout + p.stderr  # fmt: skip
    assert p.returncode == 0
    assert (night / "preflight.txt").read_text() == p.stdout
    assert (tmp_path / "results").is_dir() and (tmp_path / "runs").is_dir()  # the folders check made them
    assert {x.split()[1].rstrip(":") for x in lines if x.startswith("SKIP")} == set(pf.DRY_SKIPS)


def test_exit_code_1_when_a_check_fails(tmp_path):
    """A results root that cannot be made (its parent is a file) fails the folders check: exit code 1."""
    (tmp_path / "file").write_text("x")
    env = dry_env(tmp_path)
    env["FRESH_RESULTS"] = str(tmp_path / "file" / "results")
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "fresh_preflight.py"), "--dry", "--night-dir",
                        str(tmp_path / "night")], capture_output=True, text=True, timeout=120, env=env)  # fmt: skip
    assert p.returncode == 1
    assert any(x.startswith("FAIL folders: cannot write in") for x in p.stdout.splitlines())
    assert "FAIL folders" in (tmp_path / "night" / "preflight.txt").read_text()
