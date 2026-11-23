# Plan: one overnight run for the 3B brain

Branch `d/overnight-3b` (from `a/ext-data`, commit `6779d24`). Status: **plan only, nothing built or run yet.**
Written 22 Nov 2026. Every number comes from the file named next to it.

## The one question for the night

**Can the 3B brain learn to follow a notebook line?** That is gates R3 and R4 from `docs/plans/brain-reads-numbers.md`.

Words:
- **Obey (R3):** the brain changes its answer when a made-up note says so. Bar: at least 80%.
- **Fooled (R4):** the brain changes its answer because of a note that should not matter (a **distractor**). Bar: at most 10%.
- **Checkpoint:** an adapter saved during training. **Pick set:** 30 dev emails used to choose the checkpoint, kept apart from the test.

## Where we stand (from `a/ext-data`)

- **Reading the table works.** With shuffled rows and the money rank column, try 5 passes R1 and R2 (89.5% sorted, 88.2% shuffled, n=238; `results/brain2_try5_gates.json`).
- **Obeying does not work.** Best is try 4: obey 51.3% (40/78), fooled 15.4% (6/39), on 117 dev emails (`results/brain2_obey_compare.json`).
- **The "no ship" notes fail most.** Try 4 follows "blocked customer" 0 of 13 times. Try 5 follows "closed load port" 1 of 13 times.
- **Likely cause: the training mix.** In try 5, "blocked customer" had about 90 examples that say "answer N". The distractors used **the same sentence** with an invented customer about 135 times, and those say "ignore it" (`docs/plans/brain-reads-numbers.md`, try 5). So the model learned to ignore that sentence more often than to obey it.
- **A bigger model does not help.** On free Colab, the 7B with try 1 settings got 68.9% sorted and 73.1% shuffled (`docs/COLAB_CHECK.md` on `d/colab-check`). The laptop 3B got 71.0% and 73.1% with the same settings (`results/brain2_try1_gates.json`). So we stay with the 3B.
- **We already ran 5 tries.** That is more than the stop rule allows (4). This night is a 6th and 7th try, so **Ammar must approve it**. Write the approval in `docs/DECISIONS.md` before the start.

## The jobs, in order

All jobs run in the worktree `/Users/ammaridriz/argo-brain2` after this branch is checked out there, through `scripts/guard.py`, one model at a time, with the shared lock `runs/night/model.lock`. No job runs on the stream unless step 5 says so.

### Step 1. Checkpoint scan, no training (about 60 to 90 minutes)

Try 4 and try 5 already saved checkpoints: try 4 at steps 1263, 2526, 3789 and 5052; try 5 at 1263, 2526, 3789, 5052, 6315 and 7578 (`runs/brain2/try4/work/adapter`, `runs/brain2/try5/work/adapter`). Until now, each checkpoint was only scored on the 30 pick emails. Run the full obey test (117 emails) and dev (238) on every checkpoint.

- New: `scripts/obey_checkpoints.py`. It takes a run folder, loads each checkpoint and writes obey, fooled, per-kind counts, dev sorted and dev shuffled. It uses `obey_cases2()` and `dev_eval()` from the existing code, with the same seed as `results/brain2_obey_compare.json`.
- Output: `results/brain2_checkpoints.json`.
- Why first: it costs no training and tells us whether an earlier checkpoint already obeys more. Try 5's checkpoint list suggests this (obey on the pick set: 38.1% at step 1263, 42.9% at step 6315).
- Time: one dev and obey pass takes about 10 minutes (`docs/plans/brain-reads-numbers.md`, try 5 ideas). 10 checkpoints come to about 100 minutes. If the night is short, scan only try 4 (4 checkpoints, about 40 minutes).

### Step 2. Try 6: a fair note mix (about 85 minutes)

The same settings as try 4 (the best obey so far): shuffled rows, rank column, notebook block, lr 2e-5, 2 epochs, 900 made-up notes ×2. **Only the mix changes.**

- Change `fake2()` and the mix in `src/argo/models/train2.py`: every distractor sentence must be used **no more often** than the changing note with the same sentence. Example: "we do not offer any ship to Kestrel Trading" (a distractor) at most as often as "we do not offer any ship to <the email's customer>".
- New mix (a flag `--mix fair`, the old mix stays the default):

| Kind | Answer | Share |
|---|---|---|
| refused ship | another ship | 20% |
| age limit | another ship | 15% |
| no scrubber | another ship | 10% |
| closed load port | N | 10% |
| closed discharge port | N | 10% |
| blocked customer | N | 10% |
| distractor, split evenly over its 4 sentences | the same | 25% |

- Tests: the share of each kind, and for each sentence that distractor count ≤ changing count (hand-counted on a mix of 100).
- Time: try 4 trained for 69.5 minutes; the whole job took about 85 minutes (`runs/brain2/try4/summary.json`, `runs/brain2/guard.log`).

### Step 3. Pick the checkpoint by obeying (built into step 2)

Now `score()` in `scripts/train_brain2.py` takes any checkpoint that passes R1 first, then the best obey − fooled. Try 5 shows why this is weak: the chosen last step went back to "take rank 1". **New pick:** only checkpoints that pass R1 **and** R2; among them, the best obey − fooled on the pick set. If none passes both, take the best obey − fooled and say so in the gate file.

### Step 4. Try 7, only if try 6 obeys more than try 4 (about 85 minutes)

Same as try 6, with 3 epochs instead of 2. In try 4, obeying still rose at the last checkpoint (`runs/brain2/try4.out`). If try 6 does not beat 51.3% obey, skip try 7: the mix was not the problem, and more epochs will not fix it.

### Step 5. Stream runs, only if R1 to R4 all pass

Before any stream run, write a prediction (number and range) in `docs/writeup/PREDICTIONS_EXT.md` and commit it. Then one run each of V2-r and V4a-r with the new adapter on ext-1 (about 20 minutes each, `docs/STATUS_EXT.md` section 1). If any gate fails: **no stream runs.**

**Use new run ids:** `ext1-v2r-try6-full` and `ext1-v4a-r-try6-full` (or `-try7-`). **Never reuse `ext1-v2r-full` or `ext1-v4a-r-full`.** The harness writes into a run folder that already exists (`src/argo/eval/harness.py`, `mkdir(..., exist_ok=True)`), and those two folders hold the results that were predicted before they ran. The paper and the demo are built on them. (Added 22 Nov, 23:55.)

## Time

| Step | Minutes |
|---|---|
| 1. Checkpoint scan (10 checkpoints) | about 100 |
| 2. Try 6 | about 85 |
| 4. Try 7 (maybe) | about 85 |
| 5. Two stream runs (maybe) | about 40 |
| **All** | **about 5 hours** |

## Before the start (check list)

- [ ] Ammar approves tries 6 and 7 (`docs/DECISIONS.md`).
- [ ] Code for steps 1 to 3 built, tests pass, `make check` passes, committed.
- [ ] A dry run of each job (`--dry-run`) shows the right number of examples and 0 dropped for length.
- [ ] The **strong charger** is plugged in. The 27 W charger let the battery run down once (`docs/STATUS_EXT.md` section 11).
- [ ] `caffeinate -dimsu -w <queue pid>` is tied to the queue, checked with `pgrep -fl caffeinate`.
- [ ] Nothing else holds `runs/night/model.lock`, and no other model job is running.
- [ ] Memory rules as in `CLAUDE.md`. The earlier tries peaked at 4.19 to 4.28 GB (`runs/brain2/guard.log`).
- [ ] **Enough free memory, on the charger, Mac kept awake:** `/Users/ammaridriz/argo/.venv/bin/python /Users/ammaridriz/argo-demo/scripts/polite.py --ready` says READY. It wants 8 GB free before the first model job (see the next section).
- [ ] The battery guard runs: `nohup .venv/bin/python scripts/battery_pause.py &`. Add `scripts/obey_checkpoints.py` to its `JOB_MARKERS` first, or it will not pause the new job.

## Sharing the laptop with the demo build (added 22 Nov, 23:55)

In the same night a second Claude session builds the clickable demo in `/Users/ammaridriz/argo-demo` (branch `e/demo-map`, plan `docs/plans/demo-map.md` there). Both can run together. This is how they stay out of each other's way:

- **The demo loads no model and takes no lock.** It only runs Python tests and a headless Chrome for screenshots.
- **The demo has its own copy of the runs it reads** (`argo-demo/runs`, 13 folders). It does not read or write `argo-brain2`. So this run can write into `runs/` and `results/` here freely, except for the two run ids named in step 5.
- **The demo waits when memory is low.** Every heavy command there goes through `scripts/polite.py`, which waits until 2.5 GB is free. Our guard kills a model job under 1.5 GB free. So the demo should never be the reason for a kill.
- **Memory needed before the first model job: 8 GB free** (measured like the guard: `psutil.virtual_memory().available`). That is 4.75 GB for the model (highest peak so far, `docs/STATUS_EXT.md` section 1) + 1.5 GB guard line + about 1.5 GB for the demo session (an estimate). On 22 Nov at 23:50 only 5.0 GB was free, with 15 Claude sessions and Chrome open. **With 5 GB the first model job would be killed, with or without the demo.** Ammar closes sessions until the check says READY.
- **For this session:** no helper agents while a model job runs (now two main sessions share the 16 GB). Do not touch `argo-demo`, and do not stop a `caffeinate` you did not start: the demo needs the Mac awake longer than this queue.
- **Times will be longer** than in the table above. They were measured on a free laptop.
- **If the guard kills a job for low free memory:** stop, write it down here, do not start the same job again (`CLAUDE.md`). Ammar decides in the morning.

## What we want in the morning

- `results/brain2_checkpoints.json`, `results/brain2_try6_gates.json` (and `_try7_` if it ran).
- A short "Results" section at the end of this page, in the same form as `docs/plans/brain-reads-numbers.md`.
- Every obey number with n and its Wilson range.

## Stop rule

If neither try 6 nor try 7 reaches 80% obey, **stop tuning the 3B brain.** In the paper we then report: the brain reads the table (R1 and R2 pass), it does not follow notes (R3 fails), and the notebook works as a code filter (92.4% on Paul's stream, `runs/v4a-filter-full`).

## Not in this plan

- No 7B (see the Colab check).
- No change to the router, the librarian or the filter.
- No new data worlds.
