"""Colab check: run a list of brain_check.py steps as one Jupyter cell (colab exec -f scripts/colab/run_steps_cell.py).

It runs inside the kernel on purpose: Colab keeps a runtime alive while the kernel is busy, and a process started
with nohup outside the kernel may count as idle. It prints a line every 60 s so the CLI does not time out.

The steps come from /content/steps.json: {"name": ..., "steps": [[brain_check.py args], ...]}. The files used are
in scripts/colab/steps/. Example (the full V2 job): steps/v2_mlx_3b.json.
"""

import json
import subprocess
import sys
import time

JOB = json.load(open("/content/steps.json"))
STEPS = JOB["steps"]


def tail(path, n=200):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - n))
            return f.read().decode(errors="ignore").replace("\r", "\n").strip().splitlines()[-1:]
    except OSError:
        return []


t0 = time.time()
for i, args in enumerate(STEPS):
    log = f"/content/out/{JOB['name']}_step{i}.log"
    with open(log, "w") as f:
        p = subprocess.Popen([sys.executable, "brain_check.py", *args], cwd="/content", stdout=f, stderr=subprocess.STDOUT)
        while p.poll() is None:
            time.sleep(60)
            print(f"[{(time.time() - t0) / 60:.1f} min] step {i} {args[0]}: {tail(log)}", flush=True)
    print(f"step {i} exit {p.returncode} after {(time.time() - t0) / 60:.1f} min", flush=True)
    if p.returncode != 0:
        print(open(log).read()[-3000:], flush=True)
        if not JOB.get("keep_going"):  # independent steps (speed tests) set keep_going
            break
open(f"/content/out/{JOB['name']}.done", "w").write("done")  # the laptop side (night_7b.py) looks for this
print("done", flush=True)
