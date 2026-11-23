# Colab check: can Google Colab run the brain faster, or with a bigger model?

Written 21 Nov 2026 on branch `d/colab-check`. One builder (Ammar) with Claude.
Question: for the plan in `docs/plans/brain-reads-numbers.md`, should we use the laptop, free Colab, or neither?

Some words first:
- **Colab:** Google's hosted notebooks. You get a computer in Google's cloud (a **runtime**) with a GPU.
- **Free tier:** Colab without paying. No guarantees: GPUs may be missing, and the runtime can be stopped.
- **GPU:** the chip that runs the model. The free one is an **NVIDIA T4** (2018, 16 GB on paper).
- **MLX:** Apple's machine learning library. Our code uses it. It now also has a **CUDA backend** (CUDA = NVIDIA's GPU software), so it can run on NVIDIA GPUs.
- **Hugging Face (HF) transformers + peft:** the usual library for NVIDIA GPUs, and its LoRA add-on. We use it as a second way to run the same thing (the **port**).
- **fp16 / 4-bit:** how many bits each model weight has. 4-bit is 4 times smaller than fp16, a bit less exact.
- **QLoRA:** LoRA training on a 4-bit model.
- **s/email:** seconds to rank one email (one forward pass). **s/step:** seconds for one LoRA training step (batch 1).
- **3B / 7B:** Qwen2.5 Instruct with 3 or 7 billion weights.
- **Adapter:** the small LoRA weights that training makes. The base model stays as it is.
- **Checkpoint:** an adapter (plus the training state) saved in the middle of a training, so it can go on later.
- **Kernel:** the Python process behind a Colab notebook. A cell is code sent to it.
- **venv:** a separate Python install in one folder, so packages do not mix.
- **top-1:** the brain's first choice is the operator's final choice. **N:** the answer "no ship".
- **R1, R2:** gates (pass bars) from the plan `docs/plans/brain-reads-numbers.md`: R1 = dev with the normal sorted
  table, R2 = dev with the rows shuffled.
- **SM 7.5:** NVIDIA's number for the chip generation (the T4 is 7.5).

Every number below comes from a file in `runs/colab/results/` (downloaded from Colab), from `results/speed.json` or
`runs/brain/v2/summary.json` (laptop), or from an official doc named next to it. A few numbers were only seen in the
terminal and not saved to a file; they are marked "(terminal)".

---

## 1. In three sentences

Colab's free T4 runs our code and gives exactly the laptop's answers (V2 on dev: 89.1%, n=238). For the 3B model
it is **not faster than the MacBook**: training 0.75 to 0.93 s/step against 0.71, ranking about the same.
What Colab adds is the **7B model** (4-bit QLoRA, 2.5 to 3.35 s/step, 10.1 GB, about 1 to 1.4 hours per training).
The free tier is unreliable (stopped runtimes, no GPU for 12 hours), but with checkpoints the 7B try finished on 22 Nov.
Try 1 of the plan (shuffled rows) **fails R1 and R2 with the 3B and with the 7B** (on all 238 dev emails: 3B 57.6%
and 63.4%, 7B 68.9% and 73.1%; bars 87.1% and 85%).

---

## 2. The tool and how to set it up

**Tool:** the **Colab CLI** (command line interface), package `google-colab-cli`, command `colab`, version 0.8.0
(10 Nov 2026). Published by Google: GitHub org `googlecolab`, Apache 2.0 licence, announced on the Google Developers
Blog. Docs: the README and `docs/` folder of https://github.com/googlecolab/google-colab-cli.
(There is also a Colab REST API, but it is beta and only for allowlisted accounts:
https://developers.google.com/colab/api/reference/rest. Third-party tools exist too, e.g. `colabsh`; we did not use them.)

Steps (macOS):

1. The CLI needs Python 3.12 or newer. `brew install python@3.12`
2. Put it in its own venv, outside the repo:
   `/opt/homebrew/bin/python3.12 -m venv ~/.local/colab-cli && ~/.local/colab-cli/bin/pip install google-colab-cli`
3. Log in (each person once, in a normal Terminal window, because it asks you to paste a code):
   `~/.local/colab-cli/bin/colab sessions`
   It prints a Google sign-in link. Sign in, allow access, paste the code back. The token is stored in the macOS
   keychain, not in the repo. It asks for these permissions: `colaboratory`, `cloud-platform`, `userinfo`, and
   `drive.file` (only files the CLI itself makes, not your whole Drive). Undo: delete `google-colab-cli` in Keychain
   Access, or remove the app at myaccount.google.com → Security → third-party connections.
4. Check the account is free: `colab usage` must say `Current balance: 0.00 compute units`.
5. Build the upload files on the laptop (no model, history only):
   `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/colab/export_prompts.py --out runs/colab/upload`
6. Start a free T4 and upload: `colab new -s argo --gpu T4`, then `colab upload -s argo <file> /content/<file>` for
   `scripts/colab/brain_check.py`, the four `.jsonl` files and `manifest.json`. (Or let
   `scripts/colab/night_7b.py` do steps 6 to 9 for the 7B try, see section 9.)
7. Install on the runtime (once per runtime):
   `pip install "mlx[cuda13]==0.32.4" "mlx-lm==0.32.2"` (same versions as the laptop), `pip install bitsandbytes`
   (only for 7B in 4-bit), `pip uninstall -y torchao` (see section 6).
8. Run a job: put its steps in `/content/steps.json` (examples in `scripts/colab/steps/`), then
   `colab exec -s argo -f scripts/colab/run_steps_cell.py --timeout 600`.
9. Get results: `colab download -s argo /content/out/<file> runs/colab/results/<file>`. Stop: `colab stop -s argo`.

What we uploaded (approved by Ammar): only rendered history prompts (`train_sorted.jsonl` 727 examples,
`train_shuffled.jsonl` 1,454, `dev_sorted.jsonl` and `dev_shuffled.jsonl` 238 each, `manifest.json`), the script
`brain_check.py`, the job lists (`steps.json`), and `run_steps_cell.py` (sent as a cell, not stored as a file). In
the night retry also: adapters and checkpoints that Colab itself made, uploaded again to a new runtime. Not uploaded: `argo-sim/`, the rest of the repo, the stream, the probes, `.env`, `data/expert/`. The
checksums on Colab matched the laptop. The models were downloaded by the Colab runtime from Hugging Face.

---

## 3. Free-tier limits

From the official Colab FAQ (https://research.google.com/colaboratory/faq.html):
- A free runtime runs **at most 12 hours**, "depending on availability and your usage patterns".
- Runtimes **time out when idle**. Resources are **not guaranteed**, limits change over time.
- Free tier gets the standard memory size only ("high RAM" needs Pro).

What we saw on a real free runtime (`runs/colab/results/hw.json`, 21 Nov):

| Thing | Value |
|---|---|
| GPU | Tesla T4, 15,360 MiB (PyTorch sees 14.56 GiB), driver 580.82, CUDA 13.0 |
| RAM | 12 GB (11 GB available, 8 GB free) |
| Disk | 113 GB |
| CPU | 2 cores |
| System | Ubuntu (glibc 2.39-0ubuntu8), Python 3.13 |
| Start time | 3.5 s from `colab new` to ready (terminal) |
| Cost | balance 0.00 compute units all the time (terminal, `colab usage`; also saved in section 9). `colab usage` showed a rate of 1.15 units/hour while a T4 ran (terminal); that is what the T4 would cost when paid, nothing was charged |

**Does a 2 to 3 hour job survive?** Not reliably. What happened (times Pacific, 21 Nov):

| Runtime | Start | End | What we saw |
|---|---|---|---|
| 1 | about 11:38 | between 15:25 and 20:14 | Busy for almost 4 hours without a problem, including one job of 84 minutes (terminal). Then the laptop went to sleep (our mistake, section 6), nobody collected the 7B results, the kernel became idle, and Colab removed the runtime with all its files. |
| 2 | 20:15 | about 21:31 | **Stopped while busy**, 76 minutes into the job list. The 7B training (the 4th step) had run about 51 minutes and was at step 1,050 of 1,454 (`rerun.out`). No error message. The laptop was awake. |
| 3 | 21:3x | – | Not given: `Service Unavailable` when asking for a T4. |

So: about 5 hours of free T4 on one day, then Colab stopped us. Colab does not say why; the FAQ only says limits
"depend on availability and your usage patterns". Long jobs must run inside the notebook kernel (that keeps the
runtime "active"), print something at least every 30 seconds, save checkpoints, and the laptop must download every
result at once.

---

## 4. Does the code work on NVIDIA? (step 4)

Official MLX install docs (https://github.com/ml-explore/mlx/blob/main/docs/src/install.rst, section CUDA): MLX has a
CUDA backend, `pip install mlx[cuda12]` or `mlx[cuda13]`, for NVIDIA cards SM 7.5 or newer (the T4 is SM 7.5),
Linux only. The mlx-lm docs do not say whether LoRA runs on it, so we tried it.

**It works.** mlx-lm LoRA ran with exactly the laptop's flags. And the answers are the same:

| Check on dev (238 emails, 166 not automatic) | Laptop | Colab, MLX on CUDA |
|---|---:|---:|
| Base 3B, no training: top-1 on the 166 | 18.7% (31) | **18.7% (31)** |
| Base 3B: top-1 on all 238 | 43.3% | **43.3%** |

Sources: `runs/v1-dev/scores.json`, `runs/colab/results/v1-mlx-3b/dev_sorted.json`.

The **HF port** (`scripts/colab/brain_check.py --backend hf`) uses the same prompt text (rendered by
`src/argo/models/prompt.py` on the laptop), the same "Answer: X" scoring, and the same LoRA settings: rank 8, scale 20
(peft `lora_alpha` = 160, because scale = alpha / rank), dropout 0, all linear layers of the last 8 blocks, Adam
lr 2e-5, batch 1, max length 1024, loss only on the answer tokens. It is not the same model file: the laptop uses
4-bit MLX weights, the HF port uses fp16 (or 4-bit bitsandbytes for 7B). So the base model answers differ a little:
base 3B in fp16 gets 30.1% (50/166) instead of 18.7% (`runs/colab/results/v1-hf-3b/dev_sorted.json`).

---

## 5. Measurements

### Sanity: V2 training on Colab (step 6a)

Same data, same code (MLX), same settings as the laptop's V2. Score: top-1 against the operator's final choice on
history/dev, as `scripts/train_v2.py` does.

| | Laptop (`runs/brain/v2/summary.json`) | Colab T4, MLX (`runs/colab/results/v2-mlx-3b/`) |
|---|---:|---:|
| top-1, non-automatic (n=166) | 84.3% (140) | **83.7% (139)** |
| top-1, all (n=238) | 89.1% | **88.7%** |
| picks | A 166 | A 165, N 1 |
| same brain, shuffled table, non-automatic (n=166) | 37.3% (62)* | 36.7% (61) |
| training time (1,454 steps) | 15.5 min | 71.7 min |

\* laptop number from the harness run `runs/v2-shuffled-dev/scores.json`, same shuffle seed.

One email apart. **The sanity check passes.** The laptop's checkpoint choice saw the same score at all four
checkpoints, so we only scored the final adapter on Colab.

**Control for the HF port.** The same V2 training through the HF port (fp16, on a second runtime,
`runs/colab/results/v2-hf-3b/`): **84.3% (140/166), 89.1% on all 238, picks A 166**, and 37.3% (62/166) on the
shuffled table. That is exactly the laptop. So the port is right, and the try-1 numbers below are real, not a bug.
Training took 18.1 min (0.745 s/step); the 60-step test on the first runtime had 0.93 s/step, so speed varies
between runtimes by about 25%.

### Speed and memory

| Machine | Model | Way | s/email | s/LoRA step | Full V2 training (1,454 steps) | Memory (peak) | Finished? |
|---|---|---|---:|---:|---:|---:|---|
| Laptop (M-series, 16 GB) | 3B 4-bit | MLX | 0.35 | 0.71 (50-step test; the full V2 run: 0.64) | 15.5 min (measured) | 4.1 GB (whole process) | yes |
| Laptop | 7B 4-bit | MLX | – | – | – | – | not run: breaks the memory rules (`docs/MEMORY_INCIDENT.md`) |
| Colab T4 | 3B 4-bit | MLX on CUDA | 2.09 | 2.96 | 71.7 min (measured) | 3.0 GB GPU (ranking) | yes |
| Colab T4 | 3B fp16 | HF + peft | **0.26 to 0.35** (5 runs) | 0.75 to 0.93 | 18.1 and 22.2 min (two measured runs) | 8.0 GB GPU (training), 6.5 GB (ranking) | yes |
| Colab T4 | 7B 4-bit | MLX on CUDA | 4.39 | about 9.7 (30 steps in 290 s, with loading) | about 4 h | 5.4 GB GPU (ranking) | yes (30-step test) |
| Colab T4 | 7B 4-bit | HF + QLoRA | 0.86 | **2.5 to 3.35** | about 60 to 81 min | 10.1 GB GPU (training), 6.1 GB (ranking) | 30-step test yes; full run **stopped by Colab at step 1,050** |
| Colab T4 | 7B fp16 | HF | – | – | – | – | **no: CUDA out of memory** (14.39 GiB in use of 14.56 GiB) |

Sources: laptop `results/speed.json`, `runs/brain/v2/summary.json`; Colab `runs/colab/results/*/train.json` and
`*/dev*.json`; the 7B full-run speed (2.47 to 2.65 s/step over steps 550 to 1,050) from `runs/colab/results/rerun.out`. "About" = the measured s/step times 1,454, not a measured full run. Memory on the laptop is the whole
process (guard), on Colab it is GPU memory only, so the two are not exactly the same measure.

Base models, no training, top-1 on dev: 3B 4-bit MLX 18.7% (n=166). 7B 4-bit MLX 65.0% and 7B 4-bit HF 60.0%, but only
on the **first 40** non-automatic dev emails (n=40), so not directly comparable with the 166.

### Try 1 of the plan (shuffled rows), gates R1 and R2 (step 6c)

Training data: history/train with the ship rows in a new random order per email and per epoch, labels A to H in the
new order, N last, header without "best money first" (`scripts/colab/export_prompts.py`; the plan's change to
`prompt.py` is not made, the export does the same on the text). 2 epochs, 1,454 steps, plain prompt, lr 2e-5.
Gates from `docs/plans/brain-reads-numbers.md`, measured on all 238 dev emails (as the laptop's 89.1%).
Score = top-1 against the operator's final choice.

| Model | dev, sorted table: all 238 (166) | R1 (≥ 87.1%) | dev, shuffled table: all 238 (166) | R2 (≥ 85%) | Training | Files |
|---|---|---|---|---|---|---|
| V2 (sorted training), laptop, for comparison | 89.1% (84.3%) | | 56.3% (37.3%) | | 15.5 min | `runs/brain/v2`, `runs/v2-shuffled-dev` |
| 3B fp16, HF | 57.6% (39.2%, 65 right) | **fail** | 63.4% (47.6%, 79 right) | **fail** | 22.2 min | `runs/colab/results/try1-hf-3b/` |
| 7B 4-bit, HF QLoRA (22 Nov) | 68.9% (55.4%, 92 right) | **fail** | 73.1% (61.4%, 102 right) | **fail** | 79.1 min | `runs/colab/results/try1-hf4-7b/` |
| 7B 4-bit, HF, untrained, for comparison | 59.7% (42.2%) | | 58.4% (40.4%) | | – | `runs/colab/results/v1-hf4-7b/` |

What the 3B did: on the sorted table it picked A 70, B 91, D 5 times, on the shuffled table A 54, B 93, C 5, D 12,
F 2. It **never picked N**, although N was the answer in 198 of the 1,454 training examples (and in 19 of the 166 dev
emails). The training loss fell from 1.35 to 0.21 (mean of the first and last 50 steps), so it learned something, but
not to read the money column. Shuffling did what it should (the brain no longer only takes A, and it is better on the
shuffled table than V2: 47.6% against 37.3%), but it lost 31.5 points on the sorted table (89.1% to 57.6% on all
238; 45 points on the 166 not automatic). This is the plan's case
"try 1 fails R2: the 3B cannot read the table well".

**7B try 1 (finished 22 Nov, section 9): also fails R1 and R2.** It beats the Colab 3B (HF fp16): 68.9%
against 57.6% on the sorted table, 73.1% against 63.4% on the shuffled table (all 238). **But it does not beat the
laptop 3B** with the same try 1 settings (MLX 4-bit): 71.0% sorted and 73.1% shuffled (branch `a/ext-data`,
`results/brain2_try1_gates.json`). So the HF port of the 3B trains worse than MLX, and the 7B brings nothing over
the laptop. Training helped the 7B: +9.2
points sorted and +14.7 points shuffled against the untrained 7B (59.7% and 58.4%). It is still 20 points under V2
on the sorted table (89.1%). Like the 3B, the trained 7B **never picked N** (sorted: A 112, B 41, C 7, D 5, E 1;
shuffled: A 71, B 44, C 32, D 14, E 3, F 2); the untrained 7B did pick N (18 and 10 times). Training loss fell from
1.02 to 0.18 (mean of the first and last 50 steps). Earlier attempts on 21 Nov did not finish (lost files, a stopped
runtime, no GPU).

---

## 6. What did not work, with the errors

1. **The CLI needs Python 3.12+.** `pip install google-colab-cli` on Python 3.11: `ERROR: No matching distribution
   found for google-colab-cli` (every version says `Requires-Python >=3.12`). Fix: Homebrew `python@3.12`.
2. **The CLI stops waiting after 30 s of silence.** `TimeoutError: Timeout waiting for output: no message from the
   kernel for 30s. Use --timeout to allow longer silences.` The job itself kept running. Fix: `--timeout 600` and a
   cell that prints every 60 s (`scripts/colab/run_steps_cell.py`).
3. **Only one `colab ssh` at a time.** `Already-active SSH session (HTTP 429)`. A background job started over ssh
   kept the connection open. Fix: run jobs inside the kernel, use ssh only for short looks.
4. **Colab's pre-installed packages clash with peft.** `ImportError: Found an incompatible version of torchao. Found
   version 0.10.0, but only versions above 0.16.0 are supported`. Fix: `pip uninstall -y torchao` (we do not use it).
5. **My own bug, fixed:** in transformers 5, `apply_chat_template(tokenize=True)` returns a dict, not a list
   (`ValueError: too many dimensions 'str'`). Now the port renders text and encodes it, like the ranker.
6. **Lost connections.** `RuntimeError: Connection was lost.` Twice. Once right when a cell was sent: the cell
   never ran, and we noticed only after an hour (terminal, no log saved). Once in the middle of a job (`try1.out`
   ends at step 850): there the job went on and finished (`try1-hf-3b/train.json`: 1,454 steps). Fix: after sending
   a job, check over ssh that its log file appears, and judge by the result files, not by the CLI output.
7. **7B in fp16 does not fit** on the T4 (out of memory, see the table).
8. **Our mistake: the laptop went to sleep.** `caffeinate` was not started (the plan says to). macOS slept from
   about 15:30 to 20:13, the session stopped, and runtime 1 was removed while idle, with the finished 7B try-1 files.
   Fix: `caffeinate -dimsu` before any long job, checked with `pgrep -fl "caffeinate -dimsu"`, and download each
   result the moment it exists.
9. **Runtime 2 stopped while busy**, no message (section 3).
10. **No GPU after that:** `ColabRequestError: Failed to issue request POST https://colab.research.google.com/tun/m/assign?...&variant=GPU&accelerator=T4: Service Unavailable`.
11. **A download quirk:** `colab download` of a file that does not exist yet can leave an empty *folder* with the
    file's name. Check with `[ -f file ]`, not `[ -s file ]`.

---

## 7. Advice (for `docs/plans/brain-reads-numbers.md`)

**Laptop for everything with the 3B:** it is about as fast as the free T4 (training 0.71 s/step against 0.75 to 0.93;
ranking 0.35 s/email against 0.26 to 0.35), gives the same numbers, and has no quota; but try 1 already shows the 3B fails R1 and R2, so tries 2 to 4 on the 3B are
unlikely to pass. **The 7B does not rescue try 1 either** (68.9% and 73.1%, bars 87.1% and 85%; the laptop 3B got 71.0% and
73.1%), so a bigger model alone is not the fix; the prompt or the training target has to change (tries 2 to 4 of the plan). Only Colab can run
the 7B (about 1.3 hours per training in 4-bit), and the free tier gives about one such job per day, if any. With
`scripts/colab/night_7b.py` (checkpoints, resume, downloads) one 7B try per day is possible. More than that needs
paid compute units (a T4 showed 1.15 units/hour, about 0.12 USD), which changes the "no paid, no cloud" rule and is
the team's decision.

---

## 8. What cost money, what needed approval, what we did not do

- **Cost: nothing.** Free tier only, balance 0.00 compute units the whole time. No Colab Pro, no pay-as-you-go, no
  compute units bought. For later: Google sold 100 compute units for 9.99 USD (TensorFlow blog, Sept 2022; check the
  current price on colab.research.google.com/signup). The T4 showed 1.15 units/hour, so a paid T4 hour would be about
  0.12 USD.
- **Needed Ammar's approval, and got it:** installing Python 3.12 (Homebrew) and the CLI; logging in (done by Ammar,
  not by Claude); uploading the rendered history prompts; the Colab runtime downloading Qwen 3B and 7B from Hugging Face.
- **Project rule:** `CLAUDE.md` says "No paid API, no cloud sign-up. Models run locally." This check was asked for
  by Ammar. Using Colab for real results is a change to that rule and needs a team decision in `docs/DECISIONS.md`
  first. Licence: Qwen2.5-3B-Instruct is research only (qwen-research), Qwen2.5-7B-Instruct is Apache 2.0.
- **Not done:** nothing on the stream or the probes; no upload of `argo-sim/`, the repo, `.env` or `data/expert/`;
  no third-party tool; no change to `night/2026-11-20` or `d/brain-reads-numbers`; nothing pushed. Tries 2 to 4 of the
  plan (new notebook lines) were not run. R3 and R4 were not measured (they need try 2's new notebook lines, which
  are built on the other branch). The laptop's memory guard does not exist on
  Colab; it is not needed there (nothing else runs on that machine).

---

## 9. Night 21 to 22 Nov: the 7B try 1 again

**Result (22 Nov, 15:59): the 7B try 1 finished and fails R1 and R2** (68.9% and 73.1% on all 238 dev emails,
section 5). No T4 all night; a T4 came at 11:46, and the run that counts went from 14:09 to 15:59.

What is ready (commit `f41f22a`):
- `brain_check.py train --save-every N --resume DIR`: saves the adapter, the Adam state and the step number every
  N steps. `--resume` goes on from there with the same data order. It first checks that the checkpoint is whole and
  that the run settings match (file, steps, lr, seed, model).
- `scripts/colab/night_7b.py` (runs on the laptop, loads no model): asks for a free T4 every 20 minutes. When it
  gets one, it sets the runtime up, uploads only the approved files, and runs these steps: a small resume test
  (8 steps in one go against 4 + 4 with a stop, same losses expected), the 7B try 1 training with a checkpoint
  every 100 steps, dev sorted and dev shuffled with that adapter, and the untrained 7B on all 238 dev emails. Every
  10 minutes it copies new checkpoints and results to `runs/colab/results/`. If Colab stops the runtime, the next
  runtime goes on from the last checkpoint. At the end it always stops the runtime. Log:
  `runs/colab/results/night7b.log`.
- Checked: unit tests (`tests/test_colab_night.py`), and a full rehearsal on a free CPU runtime (setup, upload, job
  start, the `.done` marker, download, stop) with a dummy step (`hw`, no model).

What happened in the night (`runs/colab/results/night7b.log`): 24 requests for a T4 from 23:34 to 07:08, all
refused: `ColabRequestError: ... &variant=GPU&accelerator=T4: Service Unavailable` (once `connection without
response`). Balance 0.00 compute units, 0 active assignments (`colab usage`, 04:42). Our guess, not confirmed by
Google: the free quota comes back about a day after the first use (runtime 1 started 21 Nov 11:38). The script asks
until 22 Nov 18:00.

Also: the laptop slept from 06:31 to 08:00 (`pmset -g log`: `Idle Sleep`), because the `caffeinate -dimsu` from the
evening was gone (ended by someone else, not by the night script). This did not cost a Colab result (no GPU was
given), but the job on the other branch may have paused. Now `caffeinate -dimsu -w <pid>` is tied to the night
script, so the laptop stays awake as long as it runs.

What happened on 22 Nov (`runs/colab/results/night7b.log`):
- 11:46: a free T4 again (runtime 3), about 24 hours after the first use on 21 Nov. Setup and job start worked.
- 11:48 to 14:09: **our laptop script hung** inside one `colab` call, so it copied nothing and logged nothing. Our
  guess: the `colab` tool left a child process that kept the output pipe open, and Python's `timeout` waits for the
  pipe. At 14:09 Colab stopped the runtime (about 2 h 20 min after it started) and its files were lost. Fix (commit
  `0fb011b`): every call writes its output to a file, runs in its own process group, and the whole group is killed
  on timeout; the log gets a "look" line every 10 minutes.
- 14:09: Colab gave the next T4 at once (runtime 4). The script sent the job again; it started from step 0, because
  no checkpoint had reached the laptop.
- Resume test (8 steps in one go against 4 steps, stop, resume, 4 steps): losses of steps 1 to 5 equal, steps 6 to 8
  differ by at most 0.0014 (`resume-test-a/losses.json`, `resume-test-b/losses.json`). That is normal GPU noise in
  4-bit. So resume works; it was not needed in the end.
- About 14:11 to 15:31 (from the 79.1 min in `train.json`, not logged to the minute): 7B training, 1,454 steps, 79.1 min, 3.26 s/step, 10.1 GB GPU (`try1-hf4-7b/train.json`).
  Checkpoints every 100 steps were copied to the laptop.
- About 15:31 to 15:59: four rankings, 0.73 to 0.92 s/email (`try1-hf4-7b/dev_*.json`, `v1-hf4-7b/dev_*.json`). Then the
  script stopped the runtime. Cost: 0.00 compute units.

What this means: the 7B learns more than the 3B from the shuffled training (+9 to +15 points over the untrained 7B),
but it is still far from V2 on the sorted table, and neither model ever answers N after training. The bigger model
is not the missing piece for try 1. R3 and R4 need try 2 (other branch) and were not run here.
