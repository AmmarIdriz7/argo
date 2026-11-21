# Memory incident, 20 Nov 2026

Short version: a model test filled all the memory of Ammar's laptop and it froze. We found why, and the run now has guardrails. After that, no job came close to the limit.

Some words first:
- **Memory (RAM):** the fast working space of the laptop. This Mac has 16 GB. The CPU and the GPU share it.
- **GPU memory ("wired"):** memory that macOS reserves for the graphics chip. The model (MLX) uses the GPU. Wired memory cannot be moved away while it is in use.
- **Jetsam:** the macOS part that kills apps when memory is full. If it cannot free enough, the laptop freezes.
- **LoRA:** a cheap way to train a model. Only a few small extra weights are trained.
- **Batch, sequence length, layers:** how many emails per step, how many tokens (word pieces) per email, how many model layers get LoRA weights. More of each means more memory.

## What happened

On **20 Nov at 23:44**, 8 minutes into the speed test (phase P2), the laptop froze and needed a hard restart. macOS jetsam had run out of memory.

At that moment (source: `docs/NIGHT_RUN.md`, B1a):
- one Python process with MLX used **11.4 GB**,
- about **6.5 GB** more was wired for the GPU,
- about **8 Claude agents** used about 3 GB more,
- on a laptop with **16 GB** in total.

The inference part of the test had finished before the crash: Qwen 1.5B 4-bit, 2.43 s per email, peak 1.72 GB (`runs/night/STATE.md`). So the model itself is small. The problem was the training test.

## Why (root cause)

1. **The LoRA test was far too big:** batch 4, sequence length 4096, 16 layers, and no memory limit (`runs/night/STATE.md`). Our real prompts are about 667 tokens on average (`results/speed.json`), so 4096 was never needed.
2. **mlx-lm raises the GPU limit by itself.** At the start of every LoRA run, mlx-lm (version 0.32.2) sets the wired limit to the "recommended" size of this Mac, **11.8 GB** (`src/argo/models/mlx_safe.py`). So even a limit we set would have been undone.
3. **The normal memory number lies for MLX.** RSS (the usual "memory used" number) does not show GPU memory. We measured it: a 1.5 GB MLX array showed only 0.03 GB RSS (`runs/night/STATE.md`). A watcher that looks at RSS sees nothing.
4. **The MLX memory limit is soft.** A 1.5 GB array was still allowed under a 0.5 GB limit. The limit only makes MLX free its cache earlier (`runs/night/STATE.md`).
5. **Too many agents** ran at the same time and also used memory.
6. The test script was in `/tmp` and was lost in the crash.

## Guardrails now in place

| Guardrail | What it does | File |
|---|---|---|
| The guard | Every model job runs as its child. Every 2 seconds it measures the job with `phys_footprint` (the number macOS itself uses, GPU memory included). It kills the job above 8 GB, or when free memory is below 1.5 GB, or when macOS memory pressure is critical. It logs the reason and the peak. | `scripts/guard.py`, log in `runs/night/guard.log` |
| The lock | The guard holds one lock file. Only one model job runs at a time on the laptop, from any agent. | `runs/night/model.lock` |
| Limits inside the job | Before the model loads: MLX memory limit 7 GB, wired (GPU) limit 6 GB, cache 1 GB. It also replaces the mlx-lm helper that raised the wired limit to 11.8 GB, so our 6 GB stays. | `src/argo/models/mlx_safe.py` |
| Safe LoRA | The only way to train. It refuses batch above 1, sequence length above 1024 and more than 8 layers. | `scripts/mlx_lora.py` |
| Backstop | A second watcher for the whole laptop. Every 30 seconds it logs free memory and pressure, and kills any Python process above 9 GB (in case a job was started without the guard). | `scripts/memwatch.py`, log in `runs/night/mem.log` |
| Few agents | At most 2 helper agents while a model runs, 3 without. | `docs/NIGHT_RUN.md`, B1a |
| Tests | A fake job that grows step by step must be killed by the guard. A test also checks that the guard sees GPU memory. | `tests/test_guard.py` |
| Grow step by step | Speed test: 1 email, then 5, then 20, then 50 LoRA steps. Go on only if the peak is below 5 GB. | `scripts/bench_speed.py` |

## What happened after the restart (numbers)

From the logs, up to 04:37 on 21 Nov, when this page was written:

| What | Number | Source |
|---|---|---|
| Model jobs started through the guard | 48 | `runs/night/guard.log` |
| Jobs killed by the guard | 0 | `runs/night/guard.log` |
| Highest peak of any job | 4.54 GB (`v4b-replay-full`, weekly retrain with replay) | `runs/night/guard.log` |
| Lowest free memory on the laptop | 4.2 GB (02:12) | `runs/night/mem.log` (447 checks, 00:03 to 04:37) |
| macOS memory pressure | "normal" in all 447 checks | `runs/night/mem.log` |
| Kills by the backstop | 0 | `runs/night/mem.log` |
| Speed test peaks, 3B model | 3.66 GB for 20 emails, 4.08 GB for 50 LoRA steps | `results/speed.json` |
| Speed test peaks, 1.5B model | 2.79 GB for 20 emails, 3.33 GB for 50 LoRA steps | `results/speed.json` |

Two more notes from `runs/night/guard.log`: one LoRA speed test (1.5B, 00:08) stopped with an error, not a memory kill (peak 3.37 GB). It ran fine one minute later. Two jobs named `bad` were tests that fail on purpose.

Later jobs (after 04:37) are in the same two log files.

## What a person should remember

- Never start a model script by hand. Use `make run`, `make smoke` or `make queue`.
- Close heavy apps (Chrome, Teams, Figma) before long model runs.
- If the guard kills a job: make it smaller (half the batch or sequence, or the 1.5B model). Do not just run it again.
