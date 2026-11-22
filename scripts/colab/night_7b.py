"""Colab check, night job: run try 1 with Qwen 7B (4-bit) on a free Colab T4 and survive Colab stops.

Runs ON THE LAPTOP, but loads no model here: it only calls the official Colab CLI (docs/COLAB_CHECK.md).

    nice python3 scripts/colab/night_7b.py --until 2026-11-22T09:30

What it does, in a loop until all results are on the laptop or the deadline is reached:
  1. ask for a free T4 (`colab new --gpu T4`); if there is none, wait 20 minutes and ask again;
  2. set up the runtime (bitsandbytes, no torchao) and upload only the approved files: brain_check.py and the
     rendered history prompts (train_shuffled, dev_sorted, dev_shuffled), plus checkpoints made on Colab;
  3. run the steps that have no result on the laptop yet, inside the kernel (run_steps_cell.py);
  4. every 10 minutes: copy new checkpoints and results to the laptop. If Colab stops the runtime, the next
     runtime goes on from the last checkpoint (brain_check.py train --resume);
  5. at the end (also after a crash): stop the runtime.
Free tier only: `colab new` is only called with --gpu T4, never with a paid accelerator or --high-mem.
Python 3.9 is enough (macOS system python3).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
COLAB = str(Path.home() / ".local/colab-cli/bin/colab")
UPLOAD = REPO / "runs/colab/upload"
LOCAL = REPO / "runs/colab/results"
CELL = REPO / "scripts/colab/run_steps_cell.py"
FILES = ["train_shuffled.jsonl", "dev_sorted.jsonl", "dev_shuffled.jsonl"]  # approved upload, history only
M7 = ["--backend", "hf", "--load-4bit", "--model", "Qwen/Qwen2.5-7B-Instruct"]
TRAIN = "try1-hf4-7b"
ADAPTER_FILES = ["adapter_config.json", "adapter_model.safetensors"]
CKPT_FILES = [*ADAPTER_FILES, "optimizer.pt", "state.json"]  # state.json last: it marks a whole checkpoint
TEST_A, TEST_B = "resume-test-a/losses.json", "resume-test-b/losses.json"
OPTIONAL = {TEST_A, TEST_B}  # nice to have, never keeps the loop going
WAIT_NO_GPU = 20 * 60
WATCH = 10 * 60


class Gone(Exception):
    """The runtime does not exist any more (Colab stopped it)."""


class Flaky(Exception):
    """A CLI call failed, but the runtime may still be there: try again later."""


def steps_wanted() -> list[tuple[str, list[str]]]:
    """(result file under runs/colab/results, brain_check.py args). A step whose file is here already is skipped.
    The train step's result is train.json, which sync() saves only after the trained adapter is here."""
    rt = ["--train-file", "train_shuffled.jsonl", "--epochs", "1", "--max-iters", "8"]
    return [
        # resume check: 8 steps in one go (a), and 4 + 4 with a stop in between (b). Same losses = resume works.
        (TEST_A, ["train", *M7, *rt, "--save-every", "4", "--out", "out/resume-test-a"]),
        (TEST_B, ["train", *M7, *rt, "--resume", "out/resume-test-a/checkpoint-00004", "--out", "out/resume-test-b"]),
        (f"{TRAIN}/train.json", ["train", *M7, "--train-file", "train_shuffled.jsonl", "--epochs", "1",
                                 "--save-every", "100", "--out", f"out/{TRAIN}"]),  # fmt: skip
        (f"{TRAIN}/dev_sorted.json", ["eval", *M7, "--adapter", f"out/{TRAIN}/adapter", "--dev-file",
                                      "dev_sorted.jsonl", "--out", f"out/{TRAIN}/dev_sorted.json"]),  # fmt: skip
        (f"{TRAIN}/dev_shuffled.json", ["eval", *M7, "--adapter", f"out/{TRAIN}/adapter", "--dev-file",
                                        "dev_shuffled.jsonl", "--out", f"out/{TRAIN}/dev_shuffled.json"]),  # fmt: skip
        # the untrained 7B on all dev emails (so far only 40): the fair "before" number for the 7B
        ("v1-hf4-7b/dev_sorted.json", ["eval", *M7, "--dev-file", "dev_sorted.jsonl",
                                       "--out", "out/v1-hf4-7b/dev_sorted.json"]),  # fmt: skip
        ("v1-hf4-7b/dev_shuffled.json", ["eval", *M7, "--dev-file", "dev_shuffled.jsonl",
                                         "--out", "out/v1-hf4-7b/dev_shuffled.json"]),  # fmt: skip
    ]


def log(msg: str) -> None:
    print(f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}", flush=True)


def colab(*args, stdin: str | None = None, timeout: float = 300) -> tuple[int, str]:
    """One CLI call with a hard timeout. Output goes to a file, not a pipe, and on timeout the whole process group
    is killed: with subprocess.run(capture_output=True) a child the CLI left behind kept the pipe open, and the
    script hung for 2 h 20 min on 22 Nov (no sync, no log) until Colab stopped the runtime."""
    import os
    import signal
    import tempfile

    with tempfile.TemporaryFile("w+") as out, tempfile.TemporaryFile("w+") as inp:
        if stdin is not None:
            inp.write(stdin)
            inp.seek(0)
        p = subprocess.Popen([COLAB, *args], stdin=inp if stdin is not None else subprocess.DEVNULL, stdout=out,
                             stderr=subprocess.STDOUT, text=True, start_new_session=True)  # fmt: skip
        try:
            code = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
            code = 124
        out.seek(0)
        text = out.read()
    return code, text + ("timeout" if code == 124 else "")


def session_line(out: str, s: str) -> str | None:
    """`colab sessions` prints '[NAME] id | Hardware: GPU | ...' per session, or 'No active sessions ...'."""
    return next((line for line in out.splitlines() if line.startswith(f"[{s}]")), None)


def state(s: str, tries: int = 3) -> str:
    """'up', 'gone' or 'unknown' (the CLI itself failed: never take that as gone)."""
    for i in range(tries):
        code, out = colab("sessions", timeout=90)
        if code == 0 and ("No active sessions" in out or "[" in out):
            return "up" if session_line(out, s) else "gone"
        time.sleep(30 * (i + 1))
    return "unknown"


def check_up(s: str) -> None:
    st = state(s)
    if st == "gone":
        raise Gone(s)
    if st == "unknown":
        raise Flaky("colab sessions failed")


def ssh(s: str, cmd: str, timeout: float = 180) -> str:
    """Run a short command on the runtime. Never on a missing session (a bare ssh would create a new one)."""
    out = ""
    for i in range(4):
        check_up(s)
        code, out = colab("ssh", "-s", s, "--", cmd, timeout=timeout)
        if code == 0:
            return out
        time.sleep(20 * (i + 1))  # 429 (another ssh still open), timeout, lost connection
    raise Flaky(f"ssh failed: {out.strip()[-200:]}")


def upload(s: str, src: Path, dst: str) -> None:
    out = ""
    for i in range(3):
        check_up(s)
        code, out = colab("upload", "-s", s, str(src), dst, timeout=900)
        if code == 0:
            return
        time.sleep(20 * (i + 1))
    raise Flaky(f"upload {src.name} failed: {out.strip()[-200:]}")


def py(s: str, code: str) -> str:
    check_up(s)
    rc, out = colab("exec", "-s", s, "--timeout", "600", stdin=code, timeout=1200)
    if rc != 0:
        raise Flaky(f"exec failed: {out.strip()[-200:]}")
    return out


def fetch(s: str, remote: str, local: Path) -> bool:
    """Download one file. A missing remote file may give an empty folder: only a real file counts."""
    local.parent.mkdir(parents=True, exist_ok=True)
    tmp = local.with_name(local.name + ".part")
    check_up(s)
    code, _ = colab("download", "-s", s, remote, str(tmp), timeout=900)
    if code == 0 and tmp.is_file():
        tmp.replace(local)
        return True
    if tmp.is_dir():
        shutil.rmtree(tmp, ignore_errors=True)
    elif tmp.exists():
        tmp.unlink()
    return False


def latest_local_ckpt() -> Path | None:
    done = sorted(p for p in (LOCAL / TRAIN).glob("checkpoint-*") if (p / "state.json").is_file())
    return done[-1] if done else None


def pending(optional: bool = False) -> list[tuple[str, list[str]]]:
    return [(f, a) for f, a in steps_wanted() if not (LOCAL / f).is_file() and (optional or f not in OPTIONAL)]


def job_steps() -> list[list[str]]:
    ck = latest_local_ckpt()
    todo = dict(pending(optional=True))
    if not {TEST_A, TEST_B} <= todo.keys() or ck:
        todo.pop(TEST_A, None)  # the test runs only as a pair, and only before the real run
        todo.pop(TEST_B, None)
    steps = []
    for f, a in todo.items():
        if f == f"{TRAIN}/train.json" and ck:
            a = [*a, "--resume", f"out/{TRAIN}/{ck.name}"]
        steps.append(a)
    return steps


def setup(s: str) -> None:
    """Install, upload the approved files, and put a checkpoint or the trained adapter back. Idempotent."""
    out = py(s, "!pip install -q bitsandbytes 2>&1 | tail -1\n!pip uninstall -y -q torchao 2>&1 | tail -1\n"
                "import os; os.makedirs('/content/out', exist_ok=True); print('setup ok')")  # fmt: skip
    log(f"setup: {out.strip()[-200:]}")
    upload(s, REPO / "scripts/colab/brain_check.py", "/content/brain_check.py")
    for f in FILES:
        upload(s, UPLOAD / f, f"/content/{f}")
    ck = latest_local_ckpt()
    if ck and not (LOCAL / f"{TRAIN}/train.json").is_file():  # go on where the last runtime stopped
        py(s, f"import os; os.makedirs('/content/out/{TRAIN}/{ck.name}', exist_ok=True)")
        for f in CKPT_FILES:
            upload(s, ck / f, f"/content/out/{TRAIN}/{ck.name}/{f}")
        log(f"uploaded {ck.name}")
    if (LOCAL / f"{TRAIN}/train.json").is_file():  # training done, an eval is not: the evals need the adapter
        py(s, f"import os; os.makedirs('/content/out/{TRAIN}/adapter', exist_ok=True)")
        for f in ADAPTER_FILES:
            upload(s, LOCAL / TRAIN / "adapter" / f, f"/content/out/{TRAIN}/adapter/{f}")
        log("uploaded the trained adapter")
    py(s, "open('/content/.setup_ok', 'w').write('ok')")


def is_set_up(s: str) -> bool:
    return "SETUP_OK" in ssh(s, "test -f /content/.setup_ok && test -f /content/brain_check.py && echo SETUP_OK; true")


def running(s: str) -> bool:
    """A brain_check step is running. The [b] keeps pgrep from matching its own shell's command line."""
    return "RUNNING" in ssh(s, 'pgrep -f "[b]rain_check.py" >/dev/null && echo RUNNING || echo IDLE')


def sync(s: str) -> None:
    """Copy new results and the newest checkpoint to the laptop. Only files that exist on the runtime."""
    names = set(ssh(s, "cd /content/out && ls -d */checkpoint-[0-9]* */*.json */adapter/* 2>/dev/null; true").split())
    for f, _ in steps_wanted():
        if (LOCAL / f).is_file() or f not in names:
            continue
        if f == f"{TRAIN}/train.json":  # the adapter first: train.json here means "the trained adapter is here"
            ok = all(f"{TRAIN}/adapter/{a}" in names and fetch(s, f"/content/out/{TRAIN}/adapter/{a}",
                                                                LOCAL / TRAIN / "adapter" / a) for a in ADAPTER_FILES)  # fmt: skip
            if not ok:
                log("adapter download failed; train.json not saved yet")
                continue
        log(f"result {f}: {'ok' if fetch(s, f'/content/out/{f}', LOCAL / f) else 'download failed'}")
    cks = sorted(n.rstrip("/") for n in names if n.startswith(f"{TRAIN}/checkpoint-") and ".tmp" not in n)
    have = latest_local_ckpt()
    if cks and not (LOCAL / f"{TRAIN}/train.json").is_file() and (have is None or Path(cks[-1]).name > have.name):
        dst = LOCAL / cks[-1]
        ok = all(fetch(s, f"/content/out/{cks[-1]}/{f}", dst / f) for f in CKPT_FILES)  # state.json last
        log(f"checkpoint {cks[-1]}: {'ok' if ok else 'download failed'}")
        if ok and have:
            shutil.rmtree(have)  # keep only the newest whole one on the laptop
        elif not ok:
            shutil.rmtree(dst, ignore_errors=True)
    for name in ssh(s, "cd /content/out && ls night7b-*_step*.log 2>/dev/null; true").split():  # step logs, small
        fetch(s, f"/content/out/{name}", LOCAL / "night7b" / name)


def start_job(s: str, name: str) -> subprocess.Popen | None:
    steps = job_steps()
    jf = LOCAL / "night7b" / f"{name}.json"
    jf.write_text(json.dumps({"name": name, "keep_going": True, "steps": steps}, indent=1))  # failed test: go on
    upload(s, jf, "/content/steps.json")
    log(f"send job {name}: {len(steps)} steps: {[a[-1] for a in steps]}")
    out = open(LOCAL / "night7b" / f"{name}.out", "a")
    proc = subprocess.Popen([COLAB, "exec", "-s", s, "-f", str(CELL), "--timeout", "900"], stdin=subprocess.DEVNULL,
                            stdout=out, stderr=subprocess.STDOUT, start_new_session=True)  # fmt: skip
    for _ in range(6):  # the first log file must appear (once a sent cell never ran: COLAB_CHECK.md section 6)
        time.sleep(60)
        if f"{name}_step0.log" in ssh(s, "ls /content/out"):
            log(f"job {name} started")
            return proc
    log(f"job {name} did not start in 6 min")
    proc.kill()
    return None


def watch(s: str, name: str, proc: subprocess.Popen | None, until: dt.datetime) -> None:
    """Until the job ends or the deadline: copy files every 10 min. Gone goes up to the caller."""
    while dt.datetime.now() < until:
        time.sleep(WATCH)
        log("look")  # a heartbeat: a missing line means a call hangs
        try:
            sync(s)
            done = f"{name}.done" in ssh(s, "ls /content/out")
            busy = running(s)
            tail = ssh(s, "tail -c 200 $(ls -t /content/out/*_step*.log | head -1) 2>/dev/null; true")
        except Flaky as e:
            log(f"look failed, try again in 10 min: {e}")
            continue
        cell = "none" if proc is None else ("running" if proc.poll() is None else "ended")
        log(f"pending {len(pending(optional=True))}; cell {cell}; step running: {busy}; "
            f"{tail.replace(chr(13), ' ').strip()[-150:]}")  # fmt: skip
        if done or (not busy and (proc is None or proc.poll() is not None)):
            sync(s)
            return


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--until", required=True, help="stop at this local time, e.g. 2026-11-22T09:30")
    ap.add_argument("--session", default="argo3")
    a = ap.parse_args()
    until = dt.datetime.fromisoformat(a.until)
    s = a.session
    (LOCAL / "night7b").mkdir(parents=True, exist_ok=True)
    jobs = stuck = 0
    try:
        while pending() and dt.datetime.now() < until:
            try:
                st = state(s)
                if st == "unknown":
                    log("colab sessions fails; wait")
                    time.sleep(WAIT_NO_GPU)
                    continue
                if st == "gone":
                    code, out = colab("new", "-s", s, "--gpu", "T4", timeout=300)
                    if code != 0 or state(s) != "up":
                        last = out.strip().splitlines()[-1][-150:] if out.strip() else f"exit {code}"
                        log(f"no free T4: {last}")
                        time.sleep(WAIT_NO_GPU)
                        continue
                    line = session_line(colab("sessions", timeout=90)[1], s) or ""
                    log(f"runtime up: {line}")
                    if "Hardware: CPU" in line:
                        log("got a CPU runtime, not a T4: stop it")
                        colab("stop", "-s", s)
                        time.sleep(WAIT_NO_GPU)
                        continue
                    log(ssh(s, "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader").strip())
                if running(s):
                    log("a step is still running on the runtime: watch it, do not send a second job")
                    watch(s, f"night7b-{jobs}", None, until)
                    continue
                if not is_set_up(s):
                    setup(s)
                sync(s)
                if not pending():
                    break
                before = len(pending(optional=True))
                jobs += 1
                name = f"night7b-{jobs}"
                proc = start_job(s, name)
                if proc is None:
                    stuck += 1
                else:
                    watch(s, name, proc, until)
                    if proc.poll() is None:
                        proc.kill()
                    stuck = stuck + 1 if len(pending(optional=True)) == before else 0
                if stuck >= 3:
                    log("three jobs in a row without a new result: stop (see runs/colab/results/night7b/)")
                    break
            except Gone:
                log("runtime gone (Colab stopped it); the next runtime goes on from the last checkpoint")
            except Flaky as e:
                log(f"CLI trouble, wait 5 min: {e}")
                time.sleep(300)
    finally:
        try:
            if state(s) == "up":
                sync(s)
        except (Gone, Flaky) as e:
            log(f"last sync failed: {e}")
        log(f"stop runtime: {colab('stop', '-s', s)[1].strip()[-120:]}")
        log(f"end: pending {[f for f, _ in pending(optional=True)]}")
    return 0 if not pending() else 1


if __name__ == "__main__":
    sys.exit(main())
