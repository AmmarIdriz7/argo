# Results

Built 2026-11-21 08:54 UTC by `python -m argo.eval.report` from the run folders in `runs/`. Top-1 = right answer first. Range = 95% bootstrap range over emails. n below 20 is marked 'too few to trust'.

| run | system | tier | model | split | n | top-1 % | range | top-3 % | top-1 without automatic % (n) | note |
|---|---|---|---|---|---:|---:|---|---:|---|---|
| b3-full | B3 | full | - | retention | 98 | 88.8 | 81.6 to 94.9 | 100.0 | 82.0 (61) |  |
| b3-full | B3 | full | - | stream | 343 | 78.1 | 73.5 to 82.2 | 88.9 | 74.3 (292) |  |
| b3-full | B3 | full | - | weekly | 197 | 76.6 | 70.6 to 82.2 | 86.8 | 73.6 (174) |  |
| smoke-b3 | B3 | smoke | - | stream | 85 | 84.7 | 76.5 to 91.8 | 98.8 | 80.0 (65) |  |
| smoke-b3 | B3 | smoke | - | weekly | 46 | 80.4 | 69.6 to 91.3 | 95.7 | 77.5 (40) |  |
| v1-smoke | V1 | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 85 | 32.9 | 23.5 to 43.5 | 57.6 | 12.3 (65) |  |
| v1-smoke | V1 | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 46 | 32.6 | 19.6 to 47.8 | 54.3 | 22.5 (40) |  |

## Against the calculator (B3) on the same stream emails

| run | system | tier | n | points better than B3 | range | share of resamples not better |
|---|---|---|---:|---:|---|---:|
| v1-smoke | V1 | smoke | 85 | -51.8 | -64.7 to -37.6 | 1.0 |

## Alarm (share of suggestions the person accepted, per stream week)

A week is flagged (!) when it is clearly below the weeks before (one-sided binomial, p < 0.05).

- b3-full: w1 70.0% (n=30), w2 88.6% (n=35), w3 80.6% (n=36), w4 75.0% (n=44), w5 72.7% (n=44), w6 51.6% (n=31) !, w7 82.5% (n=40), w8 68.8% (n=32)
- smoke-b3: w1 70.0% (n=30), w2 88.6% (n=35)
- v1-smoke: w1 16.7% (n=30), w2 8.6% (n=35)

## Costs

| run | corrections used | training minutes | notebook entries at the end | seconds per email (n) |
|---|---:|---:|---:|---|
| b3-full | 75 | 0.0 | 0 | 0.0 (527) |
| smoke-b3 | 13 | 0.0 | 0 | 0.0 (105) |
| v1-smoke | 57 | 0.0 | 0 | 0.359 (105) |

## Skipped

- smoke-v1: not finished, skipped
