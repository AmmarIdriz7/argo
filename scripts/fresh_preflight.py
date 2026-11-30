"""Pre-flight of the fresh night: eleven checks before anything starts (docs/plans/fresh-build-design.md 5.7, H1).

    .venv/bin/python scripts/fresh_preflight.py [--night-dir NIGHT] [--dry]

One line per check: `PASS <check>: <detail>`, `FAIL <check>: <detail>` or `SKIP <check>: <detail>`. The lines are
printed and written to NIGHT/preflight.txt. Exit code 0 only when no check fails. A failed pre-flight stops the
night at once (a person is still awake then).

`--dry` prints SKIP for the checks that need the real laptop state or start other programs: power, memory,
model, imports, lock, no-model-process and tests. The dry run and the tests use it.

No model is loaded here: the model check only looks whether the files are on the disk.

Each check is a small function that gets its facts handed in (the battery text, the free bytes, a process list),
so the tests can call it with made-up facts. `collect()` gets the real facts.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

import psutil

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))  # so the script also runs without PYTHONPATH=src

from argo import config as argo_config  # noqa: E402

PY = REPO / ".venv" / "bin" / "python"
GB = 1024**3
NEED_DISK_GB = 20.0
STREAM_EMAILS = 331  # the look world ext-1
SHARED_LOCK = Path("/Users/ammaridriz/argo/runs/night/model.lock")  # the laptop's one model lock (design 5.1)
EXAM_MARKS = ("ext-seed3", "seed20261203")  # the sealed exam world: its folder and its version
FINAL_ENV = "ARGO_FINAL"  # the env switch for final runs (src/argo/sim/course.py)
DRY_SKIPS = ("power", "memory", "model", "imports", "lock", "no-model-process", "tests")
# A process counts as a model job when one of its arguments is one of these scripts ...
MODEL_SCRIPTS = ("mlx_lora.py", "guard.py", "run.py", "fresh_practice.py", "fresh_gate.py", "train_brain2.py")
# ... or names the mlx_lm module, or the program is ollama.
Result = tuple[str, str, str]  # (PASS | FAIL | SKIP, check name, detail)


def line(result: Result) -> str:
    state, name, detail = result
    return f"{state} {name}: {detail}"


def ok(good: bool, name: str, detail: str) -> Result:
    return ("PASS" if good else "FAIL", name, detail)


# ---------------------------------------------------------------------------------------------- the checks


def battery_percent(batt_text: str) -> int | None:
    """The battery level in `pmset -g batt`, e.g. 59 for '59%; discharging'. None when there is none."""
    m = re.search(r"(\d+)%", batt_text)
    return int(m.group(1)) if m else None


def check_power(batt_text: str, min_battery: int | None = None) -> Result:
    """1. `pmset -g batt` must say "AC Power". With `min_battery` (env ARGO_MIN_BATTERY, set by the exam run of
    30 Nov when the laptop is away from the charger), a battery at or above that level passes too."""
    first = (batt_text.strip().splitlines() or ["no answer from pmset"])[0].strip()
    if "AC Power" in batt_text:
        return ok(True, "power", first)
    level = battery_percent(batt_text)
    if min_battery is not None and level is not None and level >= min_battery:
        return ok(True, "power", f"on battery, {level}% (allowed from {min_battery}%)")
    return ok(False, "power", f"not on the charger: {first}")


def check_disk(free_bytes: int, need_gb: float = NEED_DISK_GB) -> Result:
    """2. At least 20 GB free on the disk of the repo."""
    free = free_bytes / GB
    return ok(free >= need_gb, "disk", f"{free:.1f} GB free, need {need_gb:g}")


def check_memory(free_gb: float, need_gb: float) -> Result:
    """3. Free memory at least FRESH_NEED_GB."""
    return ok(free_gb >= need_gb, "memory", f"{free_gb:.1f} GB free, need {need_gb:g}")


def check_model(hub_dir: Path, model: str) -> Result:
    """4. The model's files are in the offline cache: config.json, the tokenizer files and one weights file in a
    snapshot folder. Only file names are looked at."""
    snaps = sorted((hub_dir / ("models--" + model.replace("/", "--")) / "snapshots").glob("*"))
    if not snaps:
        return ok(False, "model", f"{model} is not in {hub_dir}")
    missing: list[str] = []
    for snap in snaps:
        names = {p.name for p in snap.iterdir()}
        missing = [n for n in ("config.json", "tokenizer_config.json") if n not in names]
        if not names & {"tokenizer.json", "vocab.json", "tokenizer.model"}:
            missing.append("tokenizer.json")
        if not any(n.endswith((".safetensors", ".npz")) and "index" not in n for n in names):
            missing.append("a weights file")
        if not missing:
            return ok(True, "model", f"{model}: files are in the cache ({snap.name[:8]})")
    return ok(False, "model", f"{model}: missing {', '.join(missing)}")


def check_imports(exit_code: int, error: str = "") -> Result:
    """5. `python -c "import mlx.core, mlx_lm"` ended with 0."""
    tail = (error.strip().splitlines() or [""])[-1][:120]
    return ok(exit_code == 0, "imports", "mlx.core and mlx_lm import" if exit_code == 0 else f"exit {exit_code}: {tail}")


def check_lock(lock: Path, pid_file: Path | None = None, alive: Callable[[int], bool] = psutil.pid_exists,
               own: Iterable[int] = ()) -> Result:  # fmt: skip
    """6. The shared lock can be taken without waiting and is given back at once, so no living process holds it.
    A running.pid of an earlier night whose process is dead is removed (and said in the detail). A running.pid
    of a living process that is not this night itself (`own` pids) is a FAIL: a night is running already."""
    notes = []
    if pid_file is not None and pid_file.exists():
        try:
            pid = int(pid_file.read_text().split()[0])
        except (ValueError, IndexError, OSError):
            pid = 0
        if pid and pid in set(own):
            notes.append(f"running.pid {pid} is this night")
        elif pid and alive(pid):
            return ok(False, "lock", f"a night is running already (pid {pid} in {pid_file})")
        else:
            pid_file.unlink(missing_ok=True)
            notes.append(f"cleared a stale running.pid (pid {pid or 'unreadable'} is not running)")
    try:
        lock.parent.mkdir(parents=True, exist_ok=True)
        with lock.open("a") as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return ok(False, "lock", "; ".join([f"{lock} is held by a running model job", *notes]))
            fcntl.flock(handle, fcntl.LOCK_UN)
    except OSError as e:
        return ok(False, "lock", f"cannot open {lock}: {e}")
    return ok(True, "lock", "; ".join([f"{lock} is free", *notes]))


def is_model_job(cmdline: Sequence[str], cwd: str | None = None) -> str | None:
    """The word that makes this command line a model job, or None. Whole arguments are compared, so a test file
    like tests/test_fresh_gate.py or a shell line that only mentions a script does not count.
    Two wider cases: `python -c "... import mlx_lm ..."` (code given on the command line that loads the model
    library), and `python guard.py` / `python run.py` started from inside a scripts/ folder (`cwd`)."""
    python = bool(cmdline) and cmdline[0].rsplit("/", 1)[-1].lower().startswith("python")
    in_scripts = bool(cwd) and str(cwd).rstrip("/").endswith("/scripts")
    for i, arg in enumerate(cmdline):
        base = arg.rsplit("/", 1)[-1]
        if base in MODEL_SCRIPTS and (base not in ("guard.py", "run.py") or arg.endswith(f"scripts/{base}")):
            return base
        if in_scripts and arg in ("guard.py", "run.py", "./guard.py", "./run.py"):
            return base
        if arg == "mlx_lm" or arg.startswith("mlx_lm.") or base.startswith("mlx_lm."):
            return "mlx_lm"
        if python and i > 0 and cmdline[i - 1] == "-c" and "mlx_lm" in arg and ("import" in arg or "load(" in arg):
            return "mlx_lm"
        if base.lower() == "ollama" and i < 2:
            return "ollama"
    return None


def check_no_model_process(procs: Iterable[tuple], ignore: Iterable[int] = ()) -> Result:
    """7. No other process runs a model job. `procs` is (pid, command line) or (pid, command line, working
    folder); `ignore` are our own pids."""
    skip = set(ignore)
    hits = [(p[0], word) for p in procs if p[0] not in skip and (word := is_model_job(p[1], *p[2:3]))]
    if hits:
        return ok(False, "no-model-process", ", ".join(f"{word} (pid {pid})" for pid, word in hits[:5]))
    return ok(True, "no-model-process", "no other model job is running")


def check_look_world(world: Path, emails: int = STREAM_EMAILS) -> Result:
    """8. The look world has its manifest, the stream file reads as JSON lines, and the stream has 331 emails."""
    name = "look-world"
    try:
        manifest = json.loads((world / "manifest.json").read_text())
    except (OSError, ValueError) as e:
        return ok(False, name, f"{world}: no readable manifest.json ({type(e).__name__})")
    try:
        rows = [json.loads(x) for x in (world / "stream" / "stream_requests.jsonl").read_text().splitlines() if x]
    except (OSError, ValueError) as e:
        return ok(False, name, f"{world}: the stream does not load ({type(e).__name__})")
    counted = (manifest.get("counts") or {}).get("stream/stream")
    if len(rows) != emails or counted != emails:
        return ok(False, name, f"{world.name}: the stream has {len(rows)} emails (manifest says {counted}), need {emails}")
    return ok(True, name, f"{world.name} version {manifest.get('version')}: the stream has {emails} emails")


def check_exam_world(opens_log: Path, env: dict, configs: dict[str, dict]) -> Result:
    """9. The exam world ext-seed3 is untouched: the log of openings is missing or empty, the switch for final
    runs is not set, and no fresh config points at it. `configs` is name -> merged config."""
    problems = []
    try:
        if opens_log.read_text().strip():
            problems.append(f"{opens_log} is not empty: the exam world was opened")
    except OSError:
        pass  # a missing log is the good case
    if env.get(FINAL_ENV):
        problems.append(f"the env switch {FINAL_ENV} is set")
    for cfg_name, cfg in configs.items():
        if any(mark in json.dumps(cfg, default=str) for mark in EXAM_MARKS):
            problems.append(f"{cfg_name} points at the exam world")
    return ok(not problems, "exam-world", "; ".join(problems) or "ext-seed3 is untouched")


def check_folders(folders: Sequence[Path]) -> Result:
    """10. Every folder can be written: it is made when missing, and a temp file is made and removed in it."""
    for folder in folders:
        try:
            folder.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=folder, prefix=".preflight-"):
                pass
        except OSError as e:
            return ok(False, "folders", f"cannot write in {folder}: {e.strerror or e}")
    return ok(True, "folders", "can write: " + ", ".join(str(f) for f in folders))


def check_tests(exit_code: int, last_line: str = "") -> Result:
    """11. `python -m pytest -q -x` is green."""
    return ok(exit_code == 0, "tests", last_line.strip()[:120] or f"pytest exit {exit_code}")


# ------------------------------------------------------------------------------------ getting the real facts


def hub_dir(env: dict) -> Path:
    if env.get("HF_HUB_CACHE"):
        return Path(env["HF_HUB_CACHE"])
    return Path(env.get("HF_HOME") or Path.home() / ".cache" / "huggingface") / "hub"


def default_lock(night: Path) -> Path:
    return SHARED_LOCK if SHARED_LOCK.parent.is_dir() else night / "model.lock"


def own_pids() -> set[int]:
    """This process and everything above it (the night script that started us)."""
    me = psutil.Process()
    return {me.pid, *(p.pid for p in me.parents())}


def process_list() -> list[tuple[int, list[str], str | None]]:
    """(pid, command line, working folder) of every process. The folder is None when we may not read it."""
    out = []
    for p in psutil.process_iter(["pid", "cmdline", "cwd"]):
        try:
            out.append((p.info["pid"], list(p.info["cmdline"] or []), p.info.get("cwd")))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return out


def fresh_configs(folder: Path) -> dict[str, dict]:
    out = {}
    for f in sorted(folder.glob("fresh_*.yaml")):
        try:
            out[f.name] = argo_config.load_config(f)
        except Exception as e:  # noqa: BLE001  a config that cannot be read is reported by the world check below
            out[f.name] = {"unreadable": str(e)}
    return out


def run_cmd(cmd: list[str], timeout: int) -> tuple[int, str]:
    """Exit code and output of a command; a missing program or a timeout counts as a failure.
    The child gets a plain environment: the night's own switches (FRESH_..., ARGO_FRESH_...) are taken out, so
    the test suite runs the same way as by hand."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("FRESH_", "ARGO_FRESH_"))}
    env.update(PYTHONPATH=str(REPO / "src"), HF_HUB_OFFLINE="1")
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=REPO, env=env)
        return p.returncode, (p.stdout + p.stderr)
    except subprocess.TimeoutExpired:
        return 1, f"no answer after {timeout} seconds"
    except OSError as e:
        return 1, str(e)


def collect(night: Path, results: Path, runs: Path, dry: bool = False, need_gb: float = 5.0,
            lock: Path | None = None, env: dict | None = None, need_disk_gb: float = NEED_DISK_GB) -> list[Result]:  # fmt: skip
    """Run the eleven checks in order with the real facts of this laptop. In a dry run the DRY_SKIPS are SKIP."""
    env = dict(os.environ) if env is None else env
    try:
        cfg = argo_config.load_config(REPO / "configs" / "fresh_look.yaml")
    except Exception as e:  # noqa: BLE001
        cfg = {"_error": str(e)}
    model = (cfg.get("fresh") or {}).get("model") or "mlx-community/Qwen2.5-3B-Instruct-4bit"
    world = REPO / ((cfg.get("data") or {}).get("dir") or "data/worlds/ext-1")
    own = own_pids()

    def power() -> Result:
        low = os.environ.get("ARGO_MIN_BATTERY")
        return check_power(run_cmd(["pmset", "-g", "batt"], 20)[1], int(low) if low else None)

    def imports() -> Result:
        return check_imports(*run_cmd([str(PY), "-c", "import mlx.core, mlx_lm"], 120))

    def tests() -> Result:
        code, out = run_cmd([str(PY), "-m", "pytest", "-q", "-x"], 15 * 60)
        return check_tests(code, (out.strip().splitlines() or [""])[-1])

    checks: list[tuple[str, Callable[[], Result]]] = [
        ("power", power),
        ("disk", lambda: check_disk(shutil.disk_usage(REPO).free, need_disk_gb)),
        ("memory", lambda: check_memory(psutil.virtual_memory().available / GB, need_gb)),
        ("model", lambda: check_model(hub_dir(env), model)),
        ("imports", imports),
        ("lock", lambda: check_lock(lock or default_lock(night), night / "running.pid", own=own)),
        ("no-model-process", lambda: check_no_model_process(process_list(), own)),
        ("look-world", lambda: check_look_world(world)),
        ("exam-world", lambda: check_exam_world(REPO / "runs" / "exam_opens.log", env, fresh_configs(REPO / "configs"))),
        ("folders", lambda: check_folders([results, runs, night])),
        ("tests", tests),
    ]
    out: list[Result] = []
    for name, fn in checks:
        if dry and name in DRY_SKIPS:
            out.append(("SKIP", name, "not checked in a dry run"))
            continue
        try:
            out.append(fn())
        except Exception as e:  # noqa: BLE001  a check that breaks is a failed check, never a crash of the pre-flight
            out.append(("FAIL", name, f"the check itself broke: {type(e).__name__}: {e}"))
    return out


def report(results: list[Result], night: Path | None) -> int:
    """Print the lines, write them to NIGHT/preflight.txt, and return the exit code (0 only without a FAIL)."""
    text = "\n".join(line(r) for r in results) + "\n"
    print(text, end="")
    if night is not None:
        try:
            night.mkdir(parents=True, exist_ok=True)
            (night / "preflight.txt").write_text(text)
        except OSError as e:
            print(f"FAIL preflight-file: cannot write {night / 'preflight.txt'}: {e}")
            return 1
    return 1 if any(r[0] == "FAIL" for r in results) else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Checks before the fresh night starts.")
    ap.add_argument("--night-dir", type=Path, default=None)
    ap.add_argument("--dry", action="store_true", help="SKIP the checks of the real laptop state and of pytest")
    ap.add_argument("--lock", type=Path, default=None)
    ap.add_argument("--need-gb", type=float, default=float(os.environ.get("FRESH_NEED_GB") or 5.0))
    ap.add_argument("--need-disk-gb", type=float, default=NEED_DISK_GB,
                    help="free disk needed; the dry night gives a huge number to test a failed pre-flight")
    a = ap.parse_args(argv)
    # A dry run never touches the real folders, also when the env vars were forgotten (design 5.1).
    dry = a.dry or os.environ.get("FRESH_FAKE") == "1"
    env = os.environ
    night = a.night_dir or Path(env.get("FRESH_NIGHT_DIR") or REPO / "runs" / ("fresh-night-dry" if dry else "fresh-night"))
    if env.get("FRESH_RESULTS"):
        results = Path(env["FRESH_RESULTS"])
    else:
        results = REPO / "results" / "fresh-dry" if dry else argo_config.results_root()
    checks = collect(night, results, argo_config.runs_root(), dry, a.need_gb, a.lock, need_disk_gb=a.need_disk_gb)
    return report(checks, night)


if __name__ == "__main__":
    sys.exit(main())
