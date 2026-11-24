# try6b results (no distractor notes)

Run on 23 Nov 2026, 14:15 to 16:27, MacBook Pro M1 Max (64 GB).
Command: `bash scripts/run_try.sh try6b` (guide: `docs/RUN_TRY6.md`). Exit 0.
Training: 5054 steps, 105.4 minutes. Peak memory 4.65 GB (`guard.log`).
Versions: `requirements-try6.txt`. `make check`: ruff clean, 309 tests pass,
5 fail only because `matplotlib` is not installed (report figures, not training).

## Gates (117 dev test emails, from `gates.json`)

| Gate | try6b | range 95% | bar | pass |
|---|---|---|---|---|
| R1 dev sorted (n=238) | 88.2 | | >= 87.1 | yes |
| R2 dev shuffled (n=238) | 82.8 | | >= 85 | no |
| R3 obey (n=78) | 91.0 | 82.6-95.6 | >= 80 | yes |
| R4 fooled (n=39) | 92.3 | 79.7-97.3 | <= 10 | no |

No checkpoint passed R1 and R2 together, so the pick rule took the best
"obey minus fooled" on the pick set: the last step (5054).

## What it means

- The model obeys a note that changes the answer 91.0% of the time. The whole
  range is above 80%. Try 4 had 51.3%. So the 3B model can learn to obey.
- It is fooled by 36 of 39 notes that should not matter. It learned "a note is
  there, so change the answer". This was expected: try6b had no distractors.
- So the training mix is the problem, not the model size. Try6 (fair mix) is
  the real test.

## Files

- `gates.json`, `summary.json`, `try6b.out`: the three files from the guide
- `guard.log`: start and end of the job, peak memory
- `lora.log`: training loss every 50 steps
- `best/`: the chosen adapter (13 MB), in case it is needed
