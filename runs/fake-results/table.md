# Results

Built 2026-11-21 08:54 UTC by `python -m argo.eval.report` from the run folders in `runs/`. Top-1 = right answer first. Range = 95% bootstrap range over emails. n below 20 is marked 'too few to trust'.

| run | system | tier | model | split | n | top-1 % | range | top-3 % | top-1 without automatic % (n) | note |
|---|---|---|---|---|---:|---:|---|---:|---|---|
| b3-full | B3 | full | - | retention | 98 | 88.8 | 81.6 to 94.9 | 100.0 | 82.0 (61) |  |
| b3-full | B3 | full | - | stream | 343 | 78.1 | 73.5 to 82.2 | 88.9 | 74.3 (292) |  |
| b3-full | B3 | full | - | weekly | 197 | 76.6 | 70.6 to 82.2 | 86.8 | 73.6 (174) |  |
| fake-calc | FAKE-B3 | smoke | - | stream | 343 | 78.1 | 73.5 to 82.2 | 88.9 | 74.3 (292) |  |
| fake-calc | FAKE-B3 | smoke | - | weekly | 197 | 76.6 | 70.6 to 82.2 | 86.8 | 73.6 (174) |  |
| fake-learner | FAKE-learner | smoke | - | retention | 294 | 93.5 | 90.5 to 96.3 | 100.0 | 89.6 (183) |  |
| fake-learner | FAKE-learner | smoke | - | stream | 343 | 89.8 | 86.6 to 92.7 | 95.3 | 88.0 (292) |  |
| fake-learner | FAKE-learner | smoke | - | weekly | 197 | 88.3 | 83.8 to 92.4 | 94.4 | 86.8 (174) |  |
| v1-smoke | V1 | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 85 | 32.9 | 23.5 to 43.5 | 57.6 | 12.3 (65) |  |
| v1-smoke | V1 | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 46 | 32.6 | 19.6 to 47.8 | 54.3 | 22.5 (40) |  |

## Alarm (share of suggestions the person accepted, per stream week)

A week is flagged (!) when it is clearly below the weeks before (one-sided binomial, p < 0.05).

- b3-full: w1 70.0% (n=30), w2 88.6% (n=35), w3 80.6% (n=36), w4 75.0% (n=44), w5 72.7% (n=44), w6 51.6% (n=31) !, w7 82.5% (n=40), w8 68.8% (n=32)
- fake-calc: w1 70.0% (n=30), w2 88.6% (n=35), w3 80.6% (n=36), w4 75.0% (n=44), w5 72.7% (n=44), w6 51.6% (n=31) !, w7 82.5% (n=40), w8 68.8% (n=32)
- fake-learner: w1 73.3% (n=30), w2 94.3% (n=35), w3 91.7% (n=36), w4 84.1% (n=44), w5 88.6% (n=44), w6 80.6% (n=31), w7 92.5% (n=40), w8 96.9% (n=32)
- v1-smoke: w1 16.7% (n=30), w2 8.6% (n=35)

## Costs

| run | corrections used | training minutes | notebook entries at the end | seconds per email (n) |
|---|---:|---:|---:|---|
| b3-full | 75 | 0.0 | 0 | 0.0 (527) |
| fake-calc | 75 | 0.0 | 0 | 0.0 (466) |
| fake-learner | 35 | 11.68 | 37 | 0.287 (649) |
| v1-smoke | 57 | 0.0 | 0 | 0.359 (105) |
