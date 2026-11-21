# Results

Built 2026-11-21 14:38 UTC by `python -m argo.eval.report` from the run folders in `runs/`. Top-1 = right answer first. Range = 95% bootstrap range over emails. n below 20 is marked 'too few to trust'.

| run | system | tier | model | split | n | top-1 % | range | top-3 % | top-1 without automatic % (n) | note |
|---|---|---|---|---|---:|---:|---|---:|---|---|
| b0-full | B0 | full | - | retention | 98 | 58.2 | 49.0 to 67.4 | 91.8 | 32.8 (61) |  |
| b0-full | B0 | full | - | stream | 343 | 30.6 | 25.7 to 35.3 | 57.7 | 18.5 (292) |  |
| b0-full | B0 | full | - | weekly | 197 | 26.4 | 20.3 to 32.5 | 54.8 | 16.7 (174) |  |
| b1-full | B1 | full | - | retention | 98 | 44.9 | 34.7 to 55.1 | 100.0 | 11.5 (61) |  |
| b1-full | B1 | full | - | stream | 343 | 28.3 | 23.3 to 32.9 | 98.0 | 15.8 (292) |  |
| b1-full | B1 | full | - | weekly | 197 | 28.4 | 22.3 to 35.0 | 99.0 | 19.0 (174) |  |
| b2-full | B2 | full | - | retention | 98 | 71.4 | 61.2 to 80.6 | 100.0 | 54.1 (61) |  |
| b2-full | B2 | full | - | stream | 343 | 43.7 | 38.8 to 49.0 | 88.6 | 33.9 (292) |  |
| b2-full | B2 | full | - | weekly | 197 | 38.6 | 32.0 to 45.2 | 86.3 | 30.5 (174) |  |
| b3-dev | B3 | dev | - | dev | 238 | 89.1 | 84.9 to 92.9 | 98.7 | 84.3 (166) |  |
| b3-full | B3 | full | - | retention | 98 | 88.8 | 81.6 to 94.9 | 100.0 | 82.0 (61) |  |
| b3-full | B3 | full | - | stream | 343 | 78.1 | 73.5 to 82.2 | 88.9 | 74.3 (292) |  |
| b3-full | B3 | full | - | weekly | 197 | 76.6 | 70.6 to 82.2 | 86.8 | 73.6 (174) |  |
| b4-full | B4 | full | - | retention | 98 | 92.9 | 86.7 to 98.0 | 100.0 | 88.5 (61) |  |
| b4-full | B4 | full | - | stream | 343 | 93.3 | 90.7 to 95.9 | 98.5 | 92.1 (292) |  |
| b4-full | B4 | full | - | weekly | 197 | 92.4 | 88.8 to 95.9 | 98.0 | 91.4 (174) |  |
| b5-full | B5 | full | - | retention | 98 | 100.0 | 100.0 to 100.0 | 100.0 | 100.0 (61) |  |
| b5-full | B5 | full | - | stream | 343 | 100.0 | 100.0 to 100.0 | 100.0 | 100.0 (292) |  |
| b5-full | B5 | full | - | weekly | 197 | 100.0 | 100.0 to 100.0 | 100.0 | 100.0 (174) |  |
| smoke-b3 | B3 | smoke | - | stream | 85 | 84.7 | 76.5 to 91.8 | 98.8 | 80.0 (65) |  |
| smoke-b3 | B3 | smoke | - | weekly | 46 | 80.4 | 69.6 to 91.3 | 95.7 | 77.5 (40) |  |
| smoke-v1 | V1 | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 85 | 32.9 | 23.5 to 43.5 | 57.6 | 12.3 (65) |  |
| smoke-v1 | V1 | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 46 | 32.6 | 19.6 to 47.8 | 54.3 | 22.5 (40) |  |
| v1-dev | V1 | dev | mlx-community/Qwen2.5-3B-Instruct-4bit | dev | 238 | 43.3 | 36.6 to 49.6 | 71.0 | 18.7 (166) |  |
| v1-full | V1 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | retention | 98 | 53.1 | 42.9 to 63.3 | 76.5 | 24.6 (61) |  |
| v1-full | V1 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 343 | 28.6 | 23.9 to 33.2 | 38.8 | 16.1 (292) |  |
| v1-full | V1 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 197 | 29.4 | 23.4 to 36.0 | 41.1 | 20.1 (174) |  |
| v1-shuffled-dev | V1-shuffled | dev | mlx-community/Qwen2.5-3B-Instruct-4bit | dev | 238 | 45.0 | 38.7 to 51.3 | 84.0 | 21.1 (166) |  |
| v1-smoke | V1 | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 85 | 32.9 | 23.5 to 43.5 | 57.6 | 12.3 (65) |  |
| v1-smoke | V1 | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 46 | 32.6 | 19.6 to 47.8 | 54.3 | 22.5 (40) |  |
| v2-dev | V2 | dev | mlx-community/Qwen2.5-3B-Instruct-4bit | dev | 238 | 89.1 | 84.9 to 92.9 | 99.6 | 84.3 (166) |  |
| v2-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | retention | 98 | 88.8 | 81.6 to 94.9 | 100.0 | 82.0 (61) |  |
| v2-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 343 | 78.1 | 73.5 to 82.2 | 98.0 | 74.3 (292) |  |
| v2-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 197 | 76.6 | 70.6 to 82.2 | 99.0 | 73.6 (174) |  |
| v2-shuffled-dev | V2-shuffled | dev | mlx-community/Qwen2.5-3B-Instruct-4bit | dev | 238 | 56.3 | 50.0 to 62.6 | 77.3 | 37.3 (166) |  |
| v2-shuffled-full | V2-shuffled | full | mlx-community/Qwen2.5-3B-Instruct-4bit | retention | 98 | 67.3 | 57.1 to 76.5 | 85.7 | 47.5 (61) |  |
| v2-shuffled-full | V2-shuffled | full | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 343 | 26.2 | 21.6 to 30.9 | 52.5 | 13.4 (292) |  |
| v2-shuffled-full | V2-shuffled | full | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 197 | 28.4 | 21.8 to 34.5 | 61.4 | 19.0 (174) |  |
| v3-filter-dev | V3-filter | dev | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | dev | 238 | 89.1 | 84.9 to 92.9 | 99.6 | 84.3 (166) |  |
| v3-filter-full | V3-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | retention | 98 | 88.8 | 81.6 to 94.9 | 100.0 | 82.0 (61) |  |
| v3-filter-full | V3-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | stream | 343 | 88.9 | 85.4 to 92.1 | 98.0 | 87.0 (292) |  |
| v3-filter-full | V3-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | weekly | 197 | 88.3 | 83.8 to 92.4 | 99.0 | 86.8 (174) |  |
| v3-filter-smoke | V3-filter | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | stream | 85 | 90.6 | 83.5 to 96.5 | 97.6 | 87.7 (65) |  |
| v3-filter-smoke | V3-filter | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | weekly | 46 | 87.0 | 78.3 to 95.7 | 97.8 | 85.0 (40) |  |
| v3-full | V3 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | retention | 98 | 52.0 | 42.9 to 61.2 | 77.6 | 23.0 (61) |  |
| v3-full | V3 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 343 | 28.3 | 23.6 to 32.9 | 40.5 | 15.8 (292) |  |
| v3-full | V3 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 197 | 29.9 | 23.9 to 36.5 | 43.1 | 20.7 (174) |  |
| v3-smoke | V3 | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 85 | 31.8 | 22.4 to 42.4 | 61.2 | 10.8 (65) |  |
| v3-smoke | V3 | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 46 | 32.6 | 19.6 to 47.8 | 56.5 | 22.5 (40) |  |
| v3-v2adapter-full | V3 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | retention | 98 | 88.8 | 81.6 to 94.9 | 100.0 | 82.0 (61) |  |
| v3-v2adapter-full | V3 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | stream | 343 | 78.1 | 73.5 to 82.2 | 98.0 | 74.3 (292) |  |
| v3-v2adapter-full | V3 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | weekly | 197 | 76.6 | 70.6 to 82.2 | 99.0 | 73.6 (174) |  |
| v4a-filter-dev | V4a-filter | dev | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | dev | 238 | 89.1 | 84.9 to 92.9 | 99.6 | 84.3 (166) |  |
| v4a-filter-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | retention | 98 | 88.8 | 81.6 to 94.9 | 100.0 | 82.0 (61) |  |
| v4a-filter-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | stream | 343 | 92.4 | 89.5 to 95.0 | 98.8 | 91.1 (292) |  |
| v4a-filter-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | weekly | 197 | 91.4 | 87.3 to 94.9 | 99.0 | 90.2 (174) |  |
| v4a-filter-smoke | V4a-filter | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | stream | 85 | 96.5 | 91.8 to 100.0 | 100.0 | 95.4 (65) |  |
| v4a-filter-smoke | V4a-filter | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | weekly | 46 | 91.3 | 82.6 to 97.8 | 97.8 | 90.0 (40) |  |
| v4a-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit | retention | 98 | 52.0 | 42.9 to 61.2 | 77.6 | 23.0 (61) |  |
| v4a-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 343 | 28.6 | 23.6 to 33.2 | 42.0 | 16.1 (292) |  |
| v4a-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 197 | 28.9 | 22.8 to 35.5 | 45.2 | 19.5 (174) |  |
| v4a-smoke | V4a | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 85 | 31.8 | 22.4 to 42.4 | 68.2 | 10.8 (65) |  |
| v4a-smoke | V4a | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 46 | 28.3 | 15.2 to 43.5 | 60.9 | 17.5 (40) |  |
| v4a-v2adapter-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | retention | 98 | 88.8 | 81.6 to 94.9 | 100.0 | 82.0 (61) |  |
| v4a-v2adapter-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | stream | 343 | 78.1 | 73.5 to 82.2 | 98.0 | 74.3 (292) |  |
| v4a-v2adapter-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final | weekly | 197 | 76.6 | 70.6 to 82.2 | 99.0 | 73.6 (174) |  |
| v4b-noreplay-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit | retention | 294 | 88.8 | 85.0 to 92.2 | 99.0 | 82.0 (183) |  |
| v4b-noreplay-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 343 | 78.1 | 73.5 to 82.2 | 96.8 | 74.3 (292) |  |
| v4b-noreplay-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 197 | 76.6 | 70.6 to 82.2 | 97.5 | 73.6 (174) |  |
| v4b-replay-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit | retention | 294 | 88.8 | 85.0 to 92.2 | 99.0 | 82.0 (183) |  |
| v4b-replay-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 343 | 78.1 | 73.5 to 82.2 | 98.0 | 74.3 (292) |  |
| v4b-replay-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 197 | 76.6 | 70.6 to 82.2 | 98.5 | 73.6 (174) |  |
| v4c-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final (v2 adapter (notebook adapter missing)) | retention | 294 | 88.8 | 85.0 to 92.2 | 99.0 | 82.0 (183) |  |
| v4c-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final (v2 adapter (notebook adapter missing)) | stream | 343 | 78.1 | 73.5 to 82.2 | 97.1 | 74.3 (292) |  |
| v4c-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final (v2 adapter (notebook adapter missing)) | weekly | 197 | 76.6 | 70.6 to 82.2 | 98.0 | 73.6 (174) |  |
| v4c-move-full | V4c-move | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final (v2 adapter (notebook adapter missing)) | retention | 294 | 88.4 | 84.7 to 91.8 | 100.0 | 81.4 (183) |  |
| v4c-move-full | V4c-move | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final (v2 adapter (notebook adapter missing)) | stream | 343 | 79.0 | 74.3 to 83.1 | 97.4 | 75.3 (292) |  |
| v4c-move-full | V4c-move | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final (v2 adapter (notebook adapter missing)) | weekly | 197 | 75.6 | 69.5 to 81.7 | 98.5 | 72.4 (174) |  |
| v4c-move-smoke | V4c-move | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final (v2 adapter (notebook adapter missing)) | stream | 85 | 84.7 | 76.5 to 91.8 | 97.6 | 80.0 (65) |  |
| v4c-move-smoke | V4c-move | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final (v2 adapter (notebook adapter missing)) | weekly | 46 | 80.4 | 69.6 to 91.3 | 100.0 | 77.5 (40) |  |
| v4c-smoke | V4c | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final (v2 adapter (notebook adapter missing)) | stream | 85 | 84.7 | 76.5 to 91.8 | 97.6 | 80.0 (65) |  |
| v4c-smoke | V4c | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo/runs/brain/v2-final (v2 adapter (notebook adapter missing)) | weekly | 46 | 80.4 | 69.6 to 91.3 | 97.8 | 77.5 (40) |  |

## Against the calculator (B3) on the same stream emails

| run | system | tier | n | points better than B3 | range | share of resamples not better |
|---|---|---|---:|---:|---|---:|
| b0-full | B0 | full | 343 | -47.5 | -53.6 to -41.4 | 1.0 |
| b1-full | B1 | full | 343 | -49.9 | -57.4 to -42.6 | 1.0 |
| b2-full | B2 | full | 343 | -34.4 | -39.1 to -29.2 | 1.0 |
| b4-full | B4 | full | 343 | 15.2 | 11.4 to 19.0 | 0.0 |
| b5-full | B5 | full | 343 | 21.9 | 17.8 to 26.5 | 0.0 |
| smoke-v1 | V1 | smoke | 85 | -51.8 | -64.7 to -37.6 | 1.0 |
| v1-dev | V1 | dev | 0 (too few to trust) | - | - | - |
| v1-full | V1 | full | 343 | -49.6 | -57.4 to -42.0 | 1.0 |
| v1-shuffled-dev | V1-shuffled | dev | 0 (too few to trust) | - | - | - |
| v1-smoke | V1 | smoke | 85 | -51.8 | -64.7 to -37.6 | 1.0 |
| v2-dev | V2 | dev | 0 (too few to trust) | - | - | - |
| v2-full | V2 | full | 343 | 0.0 | 0.0 to 0.0 | 1.0 |
| v2-shuffled-dev | V2-shuffled | dev | 0 (too few to trust) | - | - | - |
| v2-shuffled-full | V2-shuffled | full | 343 | -51.9 | -56.9 to -46.9 | 1.0 |
| v3-filter-dev | V3-filter | dev | 0 (too few to trust) | - | - | - |
| v3-filter-full | V3-filter | full | 343 | 10.8 | 7.6 to 14.3 | 0.0 |
| v3-filter-smoke | V3-filter | smoke | 85 | 5.9 | 1.2 to 11.8 | 0.004 |
| v3-full | V3 | full | 343 | -49.9 | -57.4 to -42.6 | 1.0 |
| v3-smoke | V3 | smoke | 85 | -52.9 | -65.9 to -38.8 | 1.0 |
| v3-v2adapter-full | V3 | full | 343 | 0.0 | 0.0 to 0.0 | 1.0 |
| v4a-filter-dev | V4a-filter | dev | 0 (too few to trust) | - | - | - |
| v4a-filter-full | V4a-filter | full | 343 | 14.3 | 10.8 to 18.1 | 0.0 |
| v4a-filter-smoke | V4a-filter | smoke | 85 | 11.8 | 5.9 to 18.8 | 0.0 |
| v4a-full | V4a | full | 343 | -49.6 | -57.4 to -42.3 | 1.0 |
| v4a-smoke | V4a | smoke | 85 | -52.9 | -65.9 to -38.8 | 1.0 |
| v4a-v2adapter-full | V4a | full | 343 | 0.0 | 0.0 to 0.0 | 1.0 |
| v4b-noreplay-full | V4b-no-replay | full | 343 | 0.0 | 0.0 to 0.0 | 1.0 |
| v4b-replay-full | V4b-replay | full | 343 | 0.0 | 0.0 to 0.0 | 1.0 |
| v4c-full | V4c | full | 343 | 0.0 | 0.0 to 0.0 | 1.0 |
| v4c-move-full | V4c-move | full | 343 | 0.9 | 0.0 to 2.0 | 0.048 |
| v4c-move-smoke | V4c-move | smoke | 85 | 0.0 | 0.0 to 0.0 | 1.0 |
| v4c-smoke | V4c | smoke | 85 | 0.0 | 0.0 to 0.0 | 1.0 |

## Alarm (share of suggestions the person accepted, per stream week)

A week is flagged (!) when it is clearly below the weeks before (one-sided binomial, p < 0.05).

- b0-full: w1 30.0% (n=30), w2 25.7% (n=35), w3 16.7% (n=36), w4 15.9% (n=44), w5 22.7% (n=44), w6 16.1% (n=31), w7 10.0% (n=40), w8 12.5% (n=32)
- b1-full: w1 13.3% (n=30), w2 8.6% (n=35), w3 13.9% (n=36), w4 22.7% (n=44), w5 18.2% (n=44), w6 29.0% (n=31), w7 7.5% (n=40), w8 12.5% (n=32)
- b2-full: w1 30.0% (n=30), w2 62.9% (n=35), w3 41.7% (n=36), w4 38.6% (n=44), w5 20.5% (n=44) !, w6 19.4% (n=31) !, w7 37.5% (n=40), w8 18.8% (n=32) !
- b3-full: w1 70.0% (n=30), w2 88.6% (n=35), w3 80.6% (n=36), w4 75.0% (n=44), w5 72.7% (n=44), w6 51.6% (n=31) !, w7 82.5% (n=40), w8 68.8% (n=32)
- b4-full: w1 96.7% (n=30), w2 97.1% (n=35), w3 94.4% (n=36), w4 97.7% (n=44), w5 100.0% (n=44), w6 74.2% (n=31) !, w7 90.0% (n=40), w8 81.2% (n=32) !
- b5-full: w1 100.0% (n=30), w2 100.0% (n=35), w3 100.0% (n=36), w4 100.0% (n=44), w5 100.0% (n=44), w6 100.0% (n=31), w7 100.0% (n=40), w8 100.0% (n=32)
- smoke-b3: w1 70.0% (n=30), w2 88.6% (n=35)
- smoke-v1: w1 16.7% (n=30), w2 8.6% (n=35)
- v1-full: w1 16.7% (n=30), w2 8.6% (n=35), w3 11.1% (n=36), w4 25.0% (n=44), w5 18.2% (n=44), w6 29.0% (n=31), w7 7.5% (n=40), w8 12.5% (n=32)
- v1-smoke: w1 16.7% (n=30), w2 8.6% (n=35)
- v2-full: w1 70.0% (n=30), w2 88.6% (n=35), w3 80.6% (n=36), w4 75.0% (n=44), w5 72.7% (n=44), w6 51.6% (n=31) !, w7 82.5% (n=40), w8 68.8% (n=32)
- v2-shuffled-full: w1 13.3% (n=30), w2 37.1% (n=35), w3 8.3% (n=36) !, w4 11.4% (n=44), w5 4.5% (n=44) !, w6 3.2% (n=31), w7 10.0% (n=40), w8 21.9% (n=32)
- v3-filter-full: w1 76.7% (n=30), w2 97.1% (n=35), w3 94.4% (n=36), w4 97.7% (n=44), w5 90.9% (n=44), w6 61.3% (n=31) !, w7 87.5% (n=40), w8 81.2% (n=32)
- v3-filter-smoke: w1 76.7% (n=30), w2 97.1% (n=35)
- v3-full: w1 13.3% (n=30), w2 8.6% (n=35), w3 11.1% (n=36), w4 25.0% (n=44), w5 18.2% (n=44), w6 29.0% (n=31), w7 7.5% (n=40), w8 12.5% (n=32)
- v3-smoke: w1 13.3% (n=30), w2 8.6% (n=35)
- v3-v2adapter-full: w1 70.0% (n=30), w2 88.6% (n=35), w3 80.6% (n=36), w4 75.0% (n=44), w5 72.7% (n=44), w6 51.6% (n=31) !, w7 82.5% (n=40), w8 68.8% (n=32)
- v4a-filter-full: w1 93.3% (n=30), w2 97.1% (n=35), w3 94.4% (n=36), w4 97.7% (n=44), w5 100.0% (n=44), w6 71.0% (n=31) !, w7 87.5% (n=40), w8 81.2% (n=32) !
- v4a-filter-smoke: w1 93.3% (n=30), w2 97.1% (n=35)
- v4a-full: w1 13.3% (n=30), w2 8.6% (n=35), w3 13.9% (n=36), w4 25.0% (n=44), w5 18.2% (n=44), w6 29.0% (n=31), w7 7.5% (n=40), w8 12.5% (n=32)
- v4a-smoke: w1 13.3% (n=30), w2 8.6% (n=35)
- v4a-v2adapter-full: w1 70.0% (n=30), w2 88.6% (n=35), w3 80.6% (n=36), w4 75.0% (n=44), w5 72.7% (n=44), w6 51.6% (n=31) !, w7 82.5% (n=40), w8 68.8% (n=32)
- v4b-noreplay-full: w1 70.0% (n=30), w2 88.6% (n=35), w3 80.6% (n=36), w4 75.0% (n=44), w5 72.7% (n=44), w6 51.6% (n=31) !, w7 82.5% (n=40), w8 68.8% (n=32)
- v4b-replay-full: w1 70.0% (n=30), w2 88.6% (n=35), w3 80.6% (n=36), w4 75.0% (n=44), w5 72.7% (n=44), w6 51.6% (n=31) !, w7 82.5% (n=40), w8 68.8% (n=32)
- v4c-full: w1 70.0% (n=30), w2 88.6% (n=35), w3 80.6% (n=36), w4 75.0% (n=44), w5 72.7% (n=44), w6 51.6% (n=31) !, w7 82.5% (n=40), w8 68.8% (n=32)
- v4c-move-full: w1 70.0% (n=30), w2 88.6% (n=35), w3 80.6% (n=36), w4 75.0% (n=44), w5 72.7% (n=44), w6 58.1% (n=31) !, w7 82.5% (n=40), w8 71.9% (n=32)
- v4c-move-smoke: w1 70.0% (n=30), w2 88.6% (n=35)
- v4c-smoke: w1 70.0% (n=30), w2 88.6% (n=35)

## Costs

| run | corrections used | training minutes | notebook entries at the end | seconds per email (n) |
|---|---:|---:|---:|---|
| b0-full | 238 | 0.0 | 0 | 0.0 (527) |
| b1-full | 246 | 0.0 | 0 | 0.0 (527) |
| b2-full | 193 | 0.0 | 0 | 0.0 (527) |
| b3-dev | 0 | 0.0 | 0 | 0.0 (166) |
| b3-full | 75 | 0.0 | 0 | 0.0 (527) |
| b4-full | 23 | 0.0 | 0 | 0.0 (527) |
| b5-full | 0 | 0.0 | 0 | 0.0 (527) |
| smoke-b3 | 13 | 0.0 | 0 | 0.0 (105) |
| smoke-v1 | 57 | 0.0 | 0 | 0.36 (105) |
| v1-dev | 0 | 0.0 | 0 | 0.343 (166) |
| v1-full | 245 | 0.0 | 0 | 0.399 (527) |
| v1-shuffled-dev | 0 | 0.0 | 0 | 0.428 (166) |
| v1-smoke | 57 | 0.0 | 0 | 0.359 (105) |
| v2-dev | 0 | 0.0 | 0 | 0.382 (166) |
| v2-full | 75 | 0.0 | 0 | 0.441 (527) |
| v2-shuffled-dev | 0 | 0.0 | 0 | 0.38 (166) |
| v2-shuffled-full | 253 | 0.0 | 0 | 0.548 (527) |
| v3-filter-dev | 0 | 0.0 | 1 | 0.485 (166) |
| v3-filter-full | 38 | 0.0 | 8 | 0.501 (527) |
| v3-filter-smoke | 8 | 0.0 | 2 | 0.482 (105) |
| v3-full | 246 | 0.0 | 8 | 0.469 (527) |
| v3-smoke | 58 | 0.0 | 2 | 0.397 (105) |
| v3-v2adapter-full | 75 | 0.0 | 8 | 0.509 (527) |
| v4a-filter-dev | 0 | 0.0 | 1 | 0.48 (166) |
| v4a-filter-full | 26 | 0.0 | 32 | 0.489 (527) |
| v4a-filter-smoke | 3 | 0.0 | 5 | 0.479 (105) |
| v4a-full | 245 | 0.0 | 252 | 0.486 (527) |
| v4a-smoke | 58 | 0.0 | 60 | 0.456 (105) |
| v4a-v2adapter-full | 75 | 0.0 | 62 | 0.556 (527) |
| v4b-noreplay-full | 75 | 4.0 | 0 | 0.428 (649) |
| v4b-replay-full | 75 | 10.24 | 0 | 0.431 (649) |
| v4c-full | 75 | 9.87 | 62 | 0.61 (649) |
| v4c-move-full | 72 | 46.16 | 26 | 0.602 (649) |
| v4c-move-smoke | 13 | 3.08 | 14 | 0.451 (105) |
| v4c-smoke | 13 | 2.31 | 15 | 0.465 (105) |
