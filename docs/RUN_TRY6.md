# Run try 6 or try 6b on your laptop

Written 23 Nov 2026. Plan and background: `docs/plans/overnight-3b.md`.

## What this is

Our model (the "brain") reads the ship table well. The version in our runs (try 4) follows a note in its notebook only about half the time (51.3%, 40 of 78). The goal is 80%. Two training runs test why. **try6b has run (23 Nov): it follows 71 of 78 notes, but also 36 of 39 notes it should ignore. try6 has not run yet.**

| Run | Training notes | Question it answers |
|---|---|---|
| **try6** | A fair mix. Notes that must be ignored ("distractors") come up no more often than the real note with the same sentence. | Does a fair mix make the model obey? This is the real candidate. |
| **try6b** | No distractors at all, only real notes. | What is the most obeying we can get? If even this stays far under 80%, the small model cannot learn it, and we stop tuning. It will probably be fooled more often, so it cannot pass all gates. It is a test run only. |

Both use only the history data (the 6 months before the test). They never touch the test stream.

## Results so far

| | try 4 (in our runs) | try6b (ran 23 Nov, second laptop, 105 minutes) | try6 | Bar |
|---|---|---|---|---|
| Follows a note that changes the answer | 40 of 78 (51.3%) | 71 of 78 (91.0%) | not run | at least 80% |
| Fooled by a note that should not matter | 6 of 39 (15.4%) | 36 of 39 (92.3%) | not run | at most 10% |
| Right ship, sorted table (238 dev emails) | 88.7 | 88.2 | not run | at least 87.1 |
| Right ship, shuffled table | 81.1 | 82.8 | not run | at least 85 |

So the small model can learn to follow notes. As expected, try6b is fooled much more, so it cannot be used as it is (`results/brain2_try6b_gates.json`, `docs/plans/overnight-3b.md`).

## What you need

- A **Mac with Apple silicon** (M1 or newer) and **16 GB** of memory. Windows or Intel Macs do not work: the model runs with MLX, which is Apple only.
- Python 3.11 (`brew install python@3.11`).
- About **2 GB** of disk for the model, and **1.5 to 3 hours** with the charger plugged in.
- No account, no cloud, nothing to pay.

## Steps

```
unzip argo-try6.zip && cd argo-try6

# 1. Install (once)
python3.11 -m venv .venv
.venv/bin/pip install -q -U pip
.venv/bin/pip install -q -e ".[dev]" -r requirements-try6.txt

# 2. Download the model (once, about 2 GB, public, no login)
.venv/bin/hf download mlx-community/Qwen2.5-3B-Instruct-4bit

# 3. Check that everything works (about 1 minute, no model)
make check
bash scripts/run_try.sh try6 --dry-run    # must say "kept": 2527 and "dropped_for_length": 0

# 4. Close Chrome and other big apps, plug in the charger, then start ONE of the two:
bash scripts/run_try.sh try6
bash scripts/run_try.sh try6b
```

Only one run per laptop at a time. The script checks free memory first (it needs 6.5 GB) and keeps the Mac awake while it runs. Do not close the lid.

## Who runs what

- Laptop 1: `try6`
- Laptop 2: `try6b`
- Ammar's laptop: the checkpoint scan of tries 4 and 5 (it needs the old adapters, which are only there)

## When it is done

At the end the script prints the gate file. Send these **three small files** to Ammar:

- `runs/brain2/<try6 or try6b>/gates.json`
- `runs/brain2/<try6 or try6b>/summary.json`
- `runs/brain2/<try6 or try6b>.out`

Do not send the folder `runs/brain2/<name>/work` (several GB). Keep `runs/brain2/<name>/best` (the chosen adapter, about 50 MB). Ammar asks for it only if the gates pass.

How to read `gates.json`:

| Field | Meaning | Bar |
|---|---|---|
| `R1_dev_sorted` | right ship, sorted table | ≥ 87.1 |
| `R2_dev_shuffled` | right ship, shuffled table | ≥ 85 |
| `R3_obey` (`R3_n`, `R3_range95`) | follows a note that changes the answer | ≥ 80 |
| `R4_fooled` (`R4_n`, `R4_range95`) | fooled by a note that should not matter | ≤ 10 |

## If something goes wrong

- **Exit 137:** the memory guard stopped the job because memory ran low. Do not start it again with the same settings. Write to Ammar.
- **"Not enough free memory":** close apps and try again.
- **The model is not found:** step 2 did not finish. Run it again.
- Numbers can differ a little from laptop to laptop (different chips). That is fine. Every run records its settings in `summary.json`.
