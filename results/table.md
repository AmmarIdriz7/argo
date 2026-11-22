# Results

Built 2026-11-22 14:17 UTC by `python -m argo.eval.report` from the run folders in `runs/`. Top-1 = right answer first. Range = 95% bootstrap range over emails. n below 20 is marked 'too few to trust'.

| run | system | tier | model | split | n | top-1 % | range | top-3 % | top-1 without automatic % (n) | note |
|---|---|---|---|---|---:|---:|---|---:|---|---|
| ext1-b0-full | B0 | full | - | change@end | 500 | 13.6 | 10.8 to 16.6 | 44.8 | 13.6 (500) | world argo-ext-1.0 |
| ext1-b0-full | B0 | full | - | change@own | 600 | 14.0 | 11.3 to 17.0 | 45.2 | 14.0 (600) | world argo-ext-1.0 |
| ext1-b0-full | B0 | full | - | retention | 98 | 58.2 | 49.0 to 67.4 | 91.8 | 32.8 (61) | world argo-ext-1.0 |
| ext1-b0-full | B0 | full | - | stream | 331 | 31.1 | 26.0 to 36.3 | 56.2 | 17.7 (277) | world argo-ext-1.0 |
| ext1-b0-full | B0 | full | - | weekly | 189 | 27.0 | 20.6 to 33.3 | 58.7 | 17.4 (167) | world argo-ext-1.0 |
| ext1-b1-full | B1 | full | - | change@end | 500 | 14.8 | 11.8 to 18.0 | 95.0 | 14.8 (500) | world argo-ext-1.0 |
| ext1-b1-full | B1 | full | - | change@own | 600 | 20.7 | 17.7 to 24.0 | 95.7 | 20.7 (600) | world argo-ext-1.0 |
| ext1-b1-full | B1 | full | - | retention | 98 | 44.9 | 34.7 to 55.1 | 100.0 | 11.5 (61) | world argo-ext-1.0 |
| ext1-b1-full | B1 | full | - | stream | 331 | 32.3 | 27.2 to 37.5 | 96.7 | 19.1 (277) | world argo-ext-1.0 |
| ext1-b1-full | B1 | full | - | weekly | 189 | 32.8 | 26.5 to 39.7 | 96.8 | 24.0 (167) | world argo-ext-1.0 |
| ext1-b2-full | B2 | full | - | change@end | 500 | 33.2 | 29.2 to 37.4 | 84.6 | 33.2 (500) | world argo-ext-1.0 |
| ext1-b2-full | B2 | full | - | change@own | 600 | 30.7 | 27.0 to 34.5 | 79.2 | 30.7 (600) | world argo-ext-1.0 |
| ext1-b2-full | B2 | full | - | retention | 98 | 71.4 | 61.2 to 80.6 | 100.0 | 54.1 (61) | world argo-ext-1.0 |
| ext1-b2-full | B2 | full | - | stream | 331 | 42.0 | 36.9 to 47.1 | 87.6 | 30.7 (277) | world argo-ext-1.0 |
| ext1-b2-full | B2 | full | - | weekly | 189 | 36.0 | 29.1 to 42.3 | 86.2 | 27.5 (167) | world argo-ext-1.0 |
| ext1-b3-full | B3 | full | - | change@end | 500 | 62.8 | 58.2 to 67.0 | 85.2 | 62.8 (500) | world argo-ext-1.0 |
| ext1-b3-full | B3 | full | - | change@own | 600 | 59.5 | 55.5 to 63.5 | 79.7 | 59.5 (600) | world argo-ext-1.0 |
| ext1-b3-full | B3 | full | - | retention | 98 | 88.8 | 81.6 to 94.9 | 100.0 | 82.0 (61) | world argo-ext-1.0 |
| ext1-b3-full | B3 | full | - | stream | 331 | 69.8 | 64.7 to 74.6 | 88.2 | 63.9 (277) | world argo-ext-1.0 |
| ext1-b3-full | B3 | full | - | weekly | 189 | 68.8 | 61.9 to 75.1 | 86.8 | 64.7 (167) | world argo-ext-1.0 |
| ext1-b3-smoke | B3 | smoke | - | stream | 85 | 77.6 | 69.4 to 85.9 | 92.9 | 69.8 (63) | world argo-ext-1.0 |
| ext1-b3-smoke | B3 | smoke | - | weekly | 47 | 76.6 | 63.8 to 87.2 | 91.5 | 71.8 (39) | world argo-ext-1.0 |
| ext1-b4-full | B4 | full | - | change@end | 500 | 86.2 | 83.0 to 89.0 | 95.8 | 86.2 (500) | world argo-ext-1.0 |
| ext1-b4-full | B4 | full | - | change@own | 600 | 87.2 | 84.3 to 89.8 | 96.5 | 87.2 (600) | world argo-ext-1.0 |
| ext1-b4-full | B4 | full | - | retention | 98 | 92.9 | 86.7 to 98.0 | 100.0 | 88.5 (61) | world argo-ext-1.0 |
| ext1-b4-full | B4 | full | - | stream | 331 | 87.0 | 83.4 to 90.6 | 97.3 | 84.5 (277) | world argo-ext-1.0 |
| ext1-b4-full | B4 | full | - | weekly | 189 | 85.2 | 79.9 to 89.9 | 96.3 | 83.2 (167) | world argo-ext-1.0 |
| ext1-b4-smoke | B4 | smoke | - | stream | 85 | 95.3 | 90.6 to 98.8 | 100.0 | 93.7 (63) | world argo-ext-1.0 |
| ext1-b4-smoke | B4 | smoke | - | weekly | 47 | 89.4 | 78.7 to 97.9 | 97.9 | 87.2 (39) | world argo-ext-1.0 |
| ext1-b5-full | B5 | full | - | change@end | 500 | 100.0 | 100.0 to 100.0 | 100.0 | 100.0 (500) | world argo-ext-1.0 |
| ext1-b5-full | B5 | full | - | change@own | 600 | 100.0 | 100.0 to 100.0 | 100.0 | 100.0 (600) | world argo-ext-1.0 |
| ext1-b5-full | B5 | full | - | retention | 98 | 100.0 | 100.0 to 100.0 | 100.0 | 100.0 (61) | world argo-ext-1.0 |
| ext1-b5-full | B5 | full | - | stream | 331 | 100.0 | 100.0 to 100.0 | 100.0 | 100.0 (277) | world argo-ext-1.0 |
| ext1-b5-full | B5 | full | - | weekly | 189 | 100.0 | 100.0 to 100.0 | 100.0 | 100.0 (167) | world argo-ext-1.0 |
| ext1-v1-full | V1 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | change@end | 500 | 14.8 | 11.8 to 18.0 | 24.8 | 14.8 (500) | world argo-ext-1.0 |
| ext1-v1-full | V1 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | change@own | 600 | 20.7 | 17.5 to 24.0 | 31.2 | 20.7 (600) | world argo-ext-1.0 |
| ext1-v1-full | V1 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | retention | 98 | 53.1 | 42.9 to 63.3 | 76.5 | 24.6 (61) | world argo-ext-1.0 |
| ext1-v1-full | V1 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 331 | 32.6 | 27.5 to 37.8 | 42.6 | 19.5 (277) | world argo-ext-1.0 |
| ext1-v1-full | V1 | full | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 189 | 32.3 | 25.9 to 38.6 | 45.0 | 23.4 (167) | world argo-ext-1.0 |
| ext1-v2r-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@end | 500 | 63.0 | 58.4 to 67.2 | 92.0 | 63.0 (500) | world argo-ext-1.0 |
| ext1-v2r-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@own | 600 | 59.5 | 55.5 to 63.5 | 93.0 | 59.5 (600) | world argo-ext-1.0 |
| ext1-v2r-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | retention | 98 | 88.8 | 81.6 to 94.9 | 96.9 | 82.0 (61) | world argo-ext-1.0 |
| ext1-v2r-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | stream | 331 | 69.5 | 64.4 to 74.6 | 94.3 | 63.5 (277) | world argo-ext-1.0 |
| ext1-v2r-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | weekly | 189 | 68.8 | 61.9 to 75.1 | 95.2 | 64.7 (167) | world argo-ext-1.0 |
| ext1-v2r-shuffled-full | V2-shuffled | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@end | 500 | 58.6 | 54.2 to 62.8 | 84.2 | 58.6 (500) | world argo-ext-1.0 |
| ext1-v2r-shuffled-full | V2-shuffled | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@own | 600 | 55.7 | 51.7 to 59.8 | 84.5 | 55.7 (600) | world argo-ext-1.0 |
| ext1-v2r-shuffled-full | V2-shuffled | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | retention | 98 | 84.7 | 76.5 to 91.8 | 95.9 | 75.4 (61) | world argo-ext-1.0 |
| ext1-v2r-shuffled-full | V2-shuffled | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | stream | 331 | 65.6 | 60.4 to 70.4 | 88.2 | 58.8 (277) | world argo-ext-1.0 |
| ext1-v2r-shuffled-full | V2-shuffled | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | weekly | 189 | 65.6 | 58.7 to 72.0 | 93.1 | 61.1 (167) | world argo-ext-1.0 |
| ext1-v2r-smoke | V2 | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | stream | 85 | 75.3 | 65.9 to 83.5 | 97.6 | 66.7 (63) | world argo-ext-1.0 |
| ext1-v2r-smoke | V2 | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit | weekly | 47 | 74.5 | 61.7 to 85.2 | 97.9 | 69.2 (39) | world argo-ext-1.0 |
| ext1-v3-filter-r-full | V3-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | change@end | 500 | 73.6 | 69.6 to 77.4 | 94.8 | 73.6 (500) | world argo-ext-1.0 |
| ext1-v3-filter-r-full | V3-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | change@own | 600 | 72.5 | 69.0 to 76.0 | 95.3 | 72.5 (600) | world argo-ext-1.0 |
| ext1-v3-filter-r-full | V3-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | retention | 98 | 87.8 | 80.6 to 93.9 | 99.0 | 80.3 (61) | world argo-ext-1.0 |
| ext1-v3-filter-r-full | V3-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | stream | 331 | 75.8 | 71.3 to 80.4 | 95.2 | 71.1 (277) | world argo-ext-1.0 |
| ext1-v3-filter-r-full | V3-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | weekly | 189 | 76.2 | 70.4 to 82.0 | 96.8 | 73.1 (167) | world argo-ext-1.0 |
| ext1-v3r-full | V3 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | change@end | 500 | 63.6 | 59.0 to 67.6 | 94.4 | 63.6 (500) | world argo-ext-1.0 |
| ext1-v3r-full | V3 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | change@own | 600 | 58.5 | 54.5 to 62.5 | 95.2 | 58.5 (600) | world argo-ext-1.0 |
| ext1-v3r-full | V3 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | retention | 98 | 87.8 | 80.6 to 93.9 | 99.0 | 80.3 (61) | world argo-ext-1.0 |
| ext1-v3r-full | V3 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | stream | 331 | 66.5 | 61.3 to 71.3 | 95.2 | 59.9 (277) | world argo-ext-1.0 |
| ext1-v3r-full | V3 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | weekly | 189 | 68.3 | 61.4 to 74.1 | 96.3 | 64.1 (167) | world argo-ext-1.0 |
| ext1-v4a-filter-r-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | change@end | 500 | 73.0 | 69.0 to 77.0 | 95.8 | 73.0 (500) | world argo-ext-1.0 |
| ext1-v4a-filter-r-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | change@own | 600 | 75.3 | 72.0 to 78.8 | 96.3 | 75.3 (600) | world argo-ext-1.0 |
| ext1-v4a-filter-r-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | retention | 98 | 87.8 | 80.6 to 93.9 | 99.0 | 80.3 (61) | world argo-ext-1.0 |
| ext1-v4a-filter-r-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | stream | 331 | 81.3 | 77.0 to 85.2 | 97.6 | 77.6 (277) | world argo-ext-1.0 |
| ext1-v4a-filter-r-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | weekly | 189 | 83.1 | 77.8 to 88.4 | 97.4 | 80.8 (167) | world argo-ext-1.0 |
| ext1-v4a-r-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | change@end | 500 | 60.8 | 56.2 to 65.2 | 94.0 | 60.8 (500) | world argo-ext-1.0 |
| ext1-v4a-r-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | change@own | 600 | 58.5 | 54.3 to 62.2 | 94.5 | 58.5 (600) | world argo-ext-1.0 |
| ext1-v4a-r-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | retention | 98 | 87.8 | 80.6 to 93.9 | 99.0 | 80.3 (61) | world argo-ext-1.0 |
| ext1-v4a-r-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | stream | 331 | 64.4 | 59.2 to 69.8 | 95.8 | 57.4 (277) | world argo-ext-1.0 |
| ext1-v4a-r-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | weekly | 189 | 64.6 | 57.1 to 71.4 | 96.3 | 59.9 (167) | world argo-ext-1.0 |
| ext1-v4a-r-smoke | V4a | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | stream | 85 | 68.2 | 58.8 to 77.6 | 98.8 | 57.1 (63) | world argo-ext-1.0 |
| ext1-v4a-r-smoke | V4a | smoke | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | weekly | 47 | 70.2 | 57.4 to 83.0 | 100.0 | 64.1 (39) | world argo-ext-1.0 |
| ext1-v4b-noreplay-r-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@end | 500 | 62.8 | 58.2 to 67.0 | 95.0 | 62.8 (500) | world argo-ext-1.0 |
| ext1-v4b-noreplay-r-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@own | 600 | 50.7 | 46.8 to 54.7 | 91.8 | 50.7 (600) | world argo-ext-1.0 |
| ext1-v4b-noreplay-r-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | retention | 294 | 88.8 | 85.0 to 92.2 | 99.0 | 82.0 (183) | world argo-ext-1.0 |
| ext1-v4b-noreplay-r-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | stream | 331 | 61.3 | 55.9 to 66.5 | 91.2 | 53.8 (277) | world argo-ext-1.0 |
| ext1-v4b-noreplay-r-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | weekly | 189 | 60.8 | 53.4 to 67.7 | 92.6 | 55.7 (167) | world argo-ext-1.0 |
| ext1-v4b-replay-r-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@end | 500 | 62.8 | 58.2 to 67.0 | 93.8 | 62.8 (500) | world argo-ext-1.0 |
| ext1-v4b-replay-r-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@own | 600 | 57.7 | 53.7 to 61.7 | 89.7 | 57.7 (600) | world argo-ext-1.0 |
| ext1-v4b-replay-r-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | retention | 294 | 88.8 | 85.0 to 92.2 | 99.0 | 82.0 (183) | world argo-ext-1.0 |
| ext1-v4b-replay-r-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | stream | 331 | 67.7 | 62.5 to 72.5 | 92.7 | 61.4 (277) | world argo-ext-1.0 |
| ext1-v4b-replay-r-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | weekly | 189 | 67.2 | 60.3 to 73.5 | 93.1 | 62.9 (167) | world argo-ext-1.0 |
| ext1-v4c-move-r-full | V4c-move | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | change@end | 500 | 61.2 | 56.6 to 65.4 | 95.0 | 61.2 (500) | world argo-ext-1.0 |
| ext1-v4c-move-r-full | V4c-move | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | change@own | 600 | 61.2 | 57.2 to 65.2 | 94.0 | 61.2 (600) | world argo-ext-1.0 |
| ext1-v4c-move-r-full | V4c-move | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | retention | 294 | 85.4 | 81.0 to 89.5 | 99.7 | 76.5 (183) | world argo-ext-1.0 |
| ext1-v4c-move-r-full | V4c-move | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | stream | 331 | 67.7 | 62.5 to 72.5 | 94.9 | 61.4 (277) | world argo-ext-1.0 |
| ext1-v4c-move-r-full | V4c-move | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | weekly | 189 | 68.8 | 62.4 to 75.1 | 94.7 | 64.7 (167) | world argo-ext-1.0 |
| ext1-v4c-r-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | change@end | 500 | 61.4 | 57.0 to 65.6 | 95.0 | 61.4 (500) | world argo-ext-1.0 |
| ext1-v4c-r-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | change@own | 600 | 60.2 | 56.3 to 64.0 | 95.2 | 60.2 (600) | world argo-ext-1.0 |
| ext1-v4c-r-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | retention | 294 | 89.1 | 85.4 to 92.5 | 99.7 | 82.5 (183) | world argo-ext-1.0 |
| ext1-v4c-r-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | stream | 331 | 67.4 | 62.2 to 72.5 | 95.8 | 61.0 (277) | world argo-ext-1.0 |
| ext1-v4c-r-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | weekly | 189 | 68.3 | 61.9 to 74.6 | 96.3 | 64.1 (167) | world argo-ext-1.0 |
| seed2-b3-full | B3 | full | - | change@end | 500 | 62.2 | 57.8 to 66.2 | 85.4 | 62.2 (500) | world argo-ext-1.0-seed20261202 |
| seed2-b3-full | B3 | full | - | change@own | 600 | 59.8 | 56.0 to 63.7 | 80.8 | 59.8 (600) | world argo-ext-1.0-seed20261202 |
| seed2-b3-full | B3 | full | - | retention | 89 | 87.6 | 79.8 to 94.4 | 97.8 | 82.3 (62) | world argo-ext-1.0-seed20261202 |
| seed2-b3-full | B3 | full | - | stream | 308 | 76.6 | 71.8 to 81.2 | 88.0 | 70.1 (241) | world argo-ext-1.0-seed20261202 |
| seed2-b3-full | B3 | full | - | weekly | 214 | 68.7 | 62.1 to 74.8 | 84.1 | 63.2 (182) | world argo-ext-1.0-seed20261202 |
| seed2-b4-full | B4 | full | - | change@end | 500 | 83.4 | 80.0 to 86.6 | 95.6 | 83.4 (500) | world argo-ext-1.0-seed20261202 |
| seed2-b4-full | B4 | full | - | change@own | 600 | 85.8 | 83.0 to 88.5 | 96.3 | 85.8 (600) | world argo-ext-1.0-seed20261202 |
| seed2-b4-full | B4 | full | - | retention | 89 | 88.8 | 82.0 to 94.4 | 97.8 | 83.9 (62) | world argo-ext-1.0-seed20261202 |
| seed2-b4-full | B4 | full | - | stream | 308 | 86.7 | 82.8 to 90.3 | 95.1 | 83.0 (241) | world argo-ext-1.0-seed20261202 |
| seed2-b4-full | B4 | full | - | weekly | 214 | 85.0 | 80.4 to 89.7 | 93.5 | 82.4 (182) | world argo-ext-1.0-seed20261202 |
| seed2-v2r-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@end | 500 | 60.8 | 56.4 to 65.0 | 90.2 | 60.8 (500) | world argo-ext-1.0-seed20261202 |
| seed2-v2r-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@own | 600 | 58.7 | 54.8 to 62.5 | 91.5 | 58.7 (600) | world argo-ext-1.0-seed20261202 |
| seed2-v2r-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | retention | 89 | 87.6 | 79.8 to 94.4 | 98.9 | 82.3 (62) | world argo-ext-1.0-seed20261202 |
| seed2-v2r-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | stream | 308 | 75.0 | 70.1 to 79.9 | 97.4 | 68.0 (241) | world argo-ext-1.0-seed20261202 |
| seed2-v2r-full | V2 | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | weekly | 214 | 68.2 | 62.1 to 74.3 | 94.4 | 62.6 (182) | world argo-ext-1.0-seed20261202 |
| seed2-v4a-filter-r-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | change@end | 500 | 69.0 | 64.6 to 73.0 | 95.0 | 69.0 (500) | world argo-ext-1.0-seed20261202 |
| seed2-v4a-filter-r-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | change@own | 600 | 72.7 | 69.0 to 76.2 | 95.8 | 72.7 (600) | world argo-ext-1.0-seed20261202 |
| seed2-v4a-filter-r-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | retention | 89 | 85.4 | 77.5 to 92.1 | 98.9 | 79.0 (62) | world argo-ext-1.0-seed20261202 |
| seed2-v4a-filter-r-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | stream | 308 | 80.5 | 76.3 to 84.7 | 96.1 | 75.1 (241) | world argo-ext-1.0-seed20261202 |
| seed2-v4a-filter-r-full | V4a-filter | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | weekly | 214 | 75.2 | 69.2 to 81.3 | 94.9 | 70.9 (182) | world argo-ext-1.0-seed20261202 |
| seed2-v4a-r-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | change@end | 500 | 58.6 | 54.2 to 62.8 | 91.2 | 58.6 (500) | world argo-ext-1.0-seed20261202 |
| seed2-v4a-r-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | change@own | 600 | 56.7 | 52.8 to 60.7 | 92.5 | 56.7 (600) | world argo-ext-1.0-seed20261202 |
| seed2-v4a-r-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | retention | 89 | 85.4 | 77.5 to 92.1 | 98.9 | 79.0 (62) | world argo-ext-1.0-seed20261202 |
| seed2-v4a-r-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | stream | 308 | 72.4 | 67.2 to 77.3 | 96.1 | 64.7 (241) | world argo-ext-1.0-seed20261202 |
| seed2-v4a-r-full | V4a | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best | weekly | 214 | 63.1 | 56.5 to 69.6 | 95.3 | 56.6 (182) | world argo-ext-1.0-seed20261202 |
| seed2-v4b-noreplay-r-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@end | 500 | 62.2 | 57.8 to 66.2 | 91.6 | 62.2 (500) | world argo-ext-1.0-seed20261202 |
| seed2-v4b-noreplay-r-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@own | 600 | 60.2 | 56.3 to 64.2 | 95.3 | 60.2 (600) | world argo-ext-1.0-seed20261202 |
| seed2-v4b-noreplay-r-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | retention | 267 | 87.6 | 83.5 to 91.4 | 98.9 | 82.3 (186) | world argo-ext-1.0-seed20261202 |
| seed2-v4b-noreplay-r-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | stream | 308 | 76.0 | 71.1 to 80.8 | 97.4 | 69.3 (241) | world argo-ext-1.0-seed20261202 |
| seed2-v4b-noreplay-r-full | V4b-no-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | weekly | 214 | 67.3 | 60.7 to 73.8 | 95.8 | 61.5 (182) | world argo-ext-1.0-seed20261202 |
| seed2-v4b-replay-r-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@end | 500 | 62.2 | 57.8 to 66.2 | 88.8 | 62.2 (500) | world argo-ext-1.0-seed20261202 |
| seed2-v4b-replay-r-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | change@own | 600 | 59.0 | 55.2 to 62.8 | 91.2 | 59.0 (600) | world argo-ext-1.0-seed20261202 |
| seed2-v4b-replay-r-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | retention | 267 | 90.3 | 86.5 to 93.6 | 99.3 | 86.0 (186) | world argo-ext-1.0-seed20261202 |
| seed2-v4b-replay-r-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | stream | 308 | 76.6 | 72.1 to 81.2 | 96.1 | 70.1 (241) | world argo-ext-1.0-seed20261202 |
| seed2-v4b-replay-r-full | V4b-replay | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try5/best | weekly | 214 | 68.7 | 62.1 to 75.2 | 90.2 | 63.2 (182) | world argo-ext-1.0-seed20261202 |
| seed2-v4c-r-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | change@end | 500 | 59.6 | 55.2 to 63.8 | 93.4 | 59.6 (500) | world argo-ext-1.0-seed20261202 |
| seed2-v4c-r-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | change@own | 600 | 60.5 | 56.8 to 64.2 | 93.2 | 60.5 (600) | world argo-ext-1.0-seed20261202 |
| seed2-v4c-r-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | retention | 267 | 86.5 | 82.4 to 90.3 | 98.9 | 80.6 (186) | world argo-ext-1.0-seed20261202 |
| seed2-v4c-r-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | stream | 308 | 76.0 | 71.1 to 80.5 | 94.8 | 69.3 (241) | world argo-ext-1.0-seed20261202 |
| seed2-v4c-r-full | V4c | full | mlx-community/Qwen2.5-3B-Instruct-4bit+/Users/ammaridriz/argo-brain2/runs/brain2/try4/best (notebook adapter) | weekly | 214 | 68.2 | 62.1 to 74.8 | 93.9 | 62.6 (182) | world argo-ext-1.0-seed20261202 |

## Against the calculator (B3) on the same stream emails

| run | system | tier | n | points better than B3 | range | share of resamples not better |
|---|---|---|---:|---:|---|---:|
| ext1-b0-full | B0 | full | 331 | -38.7 | -45.0 to -32.3 | 1.0 |
| ext1-b1-full | B1 | full | 331 | -37.5 | -45.3 to -29.0 | 1.0 |
| ext1-b2-full | B2 | full | 331 | -27.8 | -32.9 to -22.7 | 1.0 |
| ext1-b4-full | B4 | full | 331 | 17.2 | 13.3 to 21.2 | 0.0 |
| ext1-b4-smoke | B4 | smoke | 85 | 17.6 | 10.6 to 25.9 | 0.0 |
| ext1-b5-full | B5 | full | 331 | 30.2 | 25.4 to 35.3 | 0.0 |
| ext1-v1-full | V1 | full | 331 | -37.2 | -45.0 to -28.7 | 1.0 |
| ext1-v2r-full | V2 | full | 331 | -0.3 | -1.5 to 0.6 | 0.818 |
| ext1-v2r-shuffled-full | V2-shuffled | full | 331 | -4.2 | -7.3 to -1.2 | 1.0 |
| ext1-v2r-smoke | V2 | smoke | 85 | -2.4 | -5.9 to 0.0 | 1.0 |
| ext1-v3-filter-r-full | V3-filter | full | 331 | 6.0 | 1.8 to 10.6 | 0.0025 |
| ext1-v3r-full | V3 | full | 331 | -3.3 | -6.3 to -0.6 | 0.9945 |
| ext1-v4a-filter-r-full | V4a-filter | full | 331 | 11.5 | 6.3 to 16.6 | 0.0 |
| ext1-v4a-r-full | V4a | full | 331 | -5.4 | -9.4 to -1.5 | 0.9975 |
| ext1-v4a-r-smoke | V4a | smoke | 85 | -9.4 | -17.6 to -1.2 | 0.993 |
| ext1-v4b-noreplay-r-full | V4b-no-replay | full | 331 | -8.5 | -11.5 to -5.7 | 1.0 |
| ext1-v4b-replay-r-full | V4b-replay | full | 331 | -2.1 | -3.6 to -0.6 | 1.0 |
| ext1-v4c-move-r-full | V4c-move | full | 331 | -2.1 | -4.8 to 0.6 | 0.955 |
| ext1-v4c-r-full | V4c | full | 331 | -2.4 | -5.1 to 0.3 | 0.973 |
| seed2-b4-full | B4 | full | 308 | 10.1 | 6.8 to 13.6 | 0.0 |
| seed2-v2r-full | V2 | full | 308 | -1.6 | -3.2 to -0.3 | 1.0 |
| seed2-v4a-filter-r-full | V4a-filter | full | 308 | 3.9 | -0.6 to 8.4 | 0.0565 |
| seed2-v4a-r-full | V4a | full | 308 | -4.2 | -8.4 to -0.3 | 0.986 |
| seed2-v4b-noreplay-r-full | V4b-no-replay | full | 308 | -0.6 | -2.6 to 1.0 | 0.804 |
| seed2-v4b-replay-r-full | V4b-replay | full | 308 | 0.0 | -1.0 to 1.0 | 0.6675 |
| seed2-v4c-r-full | V4c | full | 308 | -0.6 | -3.2 to 1.9 | 0.7125 |

## Change exams

Each change exam email is asked on its own date (round own) and, for changes that still hold at the end, once more after week 8 (round end). The two rounds are never added together. No feedback, no learning. Decides = the change decides the answer. Decides, only this change = no other change also decides it. Clean control = a similar email that no change decides (compare this with decides). All controls = every control email, including the ones another change of the stream decides.

| run | system | world | change | round | decides % (n) | decides, only this change % (n) | clean control % (n) | all controls % (n) |
|---|---|---|---|---|---|---|---|---|
| ext1-b0-full | B0 | argo-ext-1.0 | all change exam emails | own | 14.0 (600) | | | |
| ext1-b0-full | B0 | argo-ext-1.0 | all change exam emails | end | 13.6 (500) | | | |
| ext1-b0-full | B0 | argo-ext-1.0 | Alexandria closes | own | 10.0 (50) | 10.0 (50) | 21.9 (32) | 22.0 (50) |
| ext1-b0-full | B0 | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 18.0 (50) | 17.2 (29) | 17.6 (34) | 22.0 (50) |
| ext1-b0-full | B0 | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 18.0 (50) | 17.2 (29) | 17.6 (34) | 22.0 (50) |
| ext1-b0-full | B0 | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 10.0 (50) | 9.5 (42) | 17.8 (45) | 16.0 (50) |
| ext1-b0-full | B0 | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 10.0 (50) | 9.5 (42) | 17.8 (45) | 16.0 (50) |
| ext1-b0-full | B0 | argo-ext-1.0 | Delta Fert blocked | own | 8.0 (50) | 8.0 (50) | 9.5 (21) | 12.0 (50) |
| ext1-b0-full | B0 | argo-ext-1.0 | Delta Fert blocked | end | 8.0 (50) | 8.0 (50) | 9.5 (21) | 12.0 (50) |
| ext1-b0-full | B0 | argo-ext-1.0 | EU carbon cost | own | 16.0 (50) | 15.2 (33) | 4.0 (25) | 4.0 (50) |
| ext1-b0-full | B0 | argo-ext-1.0 | EU carbon cost | end | 16.0 (50) | 15.2 (33) | 4.0 (25) | 4.0 (50) |
| ext1-b0-full | B0 | argo-ext-1.0 | Alexandria reopens | own | 18.0 (50) | 18.8 (32) | 4.2 (24) | 12.0 (50) |
| ext1-b0-full | B0 | argo-ext-1.0 | Alexandria reopens | end | 18.0 (50) | 18.8 (32) | 4.2 (24) | 12.0 (50) |
| ext1-b1-full | B1 | argo-ext-1.0 | all change exam emails | own | 20.7 (600) | | | |
| ext1-b1-full | B1 | argo-ext-1.0 | all change exam emails | end | 14.8 (500) | | | |
| ext1-b1-full | B1 | argo-ext-1.0 | Alexandria closes | own | 100.0 (50) | 100.0 (50) | 0.0 (32) | 0.0 (50) |
| ext1-b1-full | B1 | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 48.0 (50) | 82.8 (29) | 0.0 (34) | 0.0 (50) |
| ext1-b1-full | B1 | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 48.0 (50) | 82.8 (29) | 0.0 (34) | 0.0 (50) |
| ext1-b1-full | B1 | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 0.0 (50) | 0.0 (42) | 0.0 (45) | 0.0 (50) |
| ext1-b1-full | B1 | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 0.0 (50) | 0.0 (42) | 0.0 (45) | 0.0 (50) |
| ext1-b1-full | B1 | argo-ext-1.0 | Delta Fert blocked | own | 100.0 (50) | 100.0 (50) | 0.0 (21) | 0.0 (50) |
| ext1-b1-full | B1 | argo-ext-1.0 | Delta Fert blocked | end | 100.0 (50) | 100.0 (50) | 0.0 (21) | 0.0 (50) |
| ext1-b1-full | B1 | argo-ext-1.0 | EU carbon cost | own | 0.0 (50) | 0.0 (33) | 0.0 (25) | 0.0 (50) |
| ext1-b1-full | B1 | argo-ext-1.0 | EU carbon cost | end | 0.0 (50) | 0.0 (33) | 0.0 (25) | 0.0 (50) |
| ext1-b1-full | B1 | argo-ext-1.0 | Alexandria reopens | own | 0.0 (50) | 0.0 (32) | 0.0 (24) | 0.0 (50) |
| ext1-b1-full | B1 | argo-ext-1.0 | Alexandria reopens | end | 0.0 (50) | 0.0 (32) | 0.0 (24) | 0.0 (50) |
| ext1-b2-full | B2 | argo-ext-1.0 | all change exam emails | own | 30.7 (600) | | | |
| ext1-b2-full | B2 | argo-ext-1.0 | all change exam emails | end | 33.2 (500) | | | |
| ext1-b2-full | B2 | argo-ext-1.0 | Alexandria closes | own | 0.0 (50) | 0.0 (50) | 37.5 (32) | 36.0 (50) |
| ext1-b2-full | B2 | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 6.0 (50) | 3.4 (29) | 35.3 (34) | 34.0 (50) |
| ext1-b2-full | B2 | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 6.0 (50) | 3.4 (29) | 35.3 (34) | 34.0 (50) |
| ext1-b2-full | B2 | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 30.0 (50) | 33.3 (42) | 44.4 (45) | 44.0 (50) |
| ext1-b2-full | B2 | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 30.0 (50) | 33.3 (42) | 44.4 (45) | 44.0 (50) |
| ext1-b2-full | B2 | argo-ext-1.0 | Delta Fert blocked | own | 0.0 (50) | 0.0 (50) | 52.4 (21) | 60.0 (50) |
| ext1-b2-full | B2 | argo-ext-1.0 | Delta Fert blocked | end | 0.0 (50) | 0.0 (50) | 52.4 (21) | 60.0 (50) |
| ext1-b2-full | B2 | argo-ext-1.0 | EU carbon cost | own | 50.0 (50) | 69.7 (33) | 32.0 (25) | 42.0 (50) |
| ext1-b2-full | B2 | argo-ext-1.0 | EU carbon cost | end | 50.0 (50) | 69.7 (33) | 32.0 (25) | 42.0 (50) |
| ext1-b2-full | B2 | argo-ext-1.0 | Alexandria reopens | own | 36.0 (50) | 40.6 (32) | 37.5 (24) | 30.0 (50) |
| ext1-b2-full | B2 | argo-ext-1.0 | Alexandria reopens | end | 36.0 (50) | 40.6 (32) | 37.5 (24) | 30.0 (50) |
| ext1-b3-full | B3 | argo-ext-1.0 | all change exam emails | own | 59.5 (600) | | | |
| ext1-b3-full | B3 | argo-ext-1.0 | all change exam emails | end | 62.8 (500) | | | |
| ext1-b3-full | B3 | argo-ext-1.0 | Alexandria closes | own | 0.0 (50) | 0.0 (50) | 87.5 (32) | 86.0 (50) |
| ext1-b3-full | B3 | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 0.0 (50) | 0.0 (29) | 100.0 (34) | 86.0 (50) |
| ext1-b3-full | B3 | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 0.0 (50) | 0.0 (29) | 100.0 (34) | 86.0 (50) |
| ext1-b3-full | B3 | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 84.0 (50) | 88.1 (42) | 93.3 (45) | 90.0 (50) |
| ext1-b3-full | B3 | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 84.0 (50) | 88.1 (42) | 93.3 (45) | 90.0 (50) |
| ext1-b3-full | B3 | argo-ext-1.0 | Delta Fert blocked | own | 0.0 (50) | 0.0 (50) | 95.2 (21) | 92.0 (50) |
| ext1-b3-full | B3 | argo-ext-1.0 | Delta Fert blocked | end | 0.0 (50) | 0.0 (50) | 95.2 (21) | 92.0 (50) |
| ext1-b3-full | B3 | argo-ext-1.0 | EU carbon cost | own | 0.0 (50) | 0.0 (33) | 88.0 (25) | 88.0 (50) |
| ext1-b3-full | B3 | argo-ext-1.0 | EU carbon cost | end | 0.0 (50) | 0.0 (33) | 88.0 (25) | 88.0 (50) |
| ext1-b3-full | B3 | argo-ext-1.0 | Alexandria reopens | own | 96.0 (50) | 96.9 (32) | 95.8 (24) | 92.0 (50) |
| ext1-b3-full | B3 | argo-ext-1.0 | Alexandria reopens | end | 96.0 (50) | 96.9 (32) | 95.8 (24) | 92.0 (50) |
| ext1-b4-full | B4 | argo-ext-1.0 | all change exam emails | own | 87.2 (600) | | | |
| ext1-b4-full | B4 | argo-ext-1.0 | all change exam emails | end | 86.2 (500) | | | |
| ext1-b4-full | B4 | argo-ext-1.0 | Alexandria closes | own | 100.0 (50) | 100.0 (50) | 87.5 (32) | 84.0 (50) |
| ext1-b4-full | B4 | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 0.0 (50) | 0.0 (29) | 100.0 (34) | 86.0 (50) |
| ext1-b4-full | B4 | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 0.0 (50) | 0.0 (29) | 100.0 (34) | 86.0 (50) |
| ext1-b4-full | B4 | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 92.0 (50) | 97.6 (42) | 97.8 (45) | 96.0 (50) |
| ext1-b4-full | B4 | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 92.0 (50) | 97.6 (42) | 97.8 (45) | 96.0 (50) |
| ext1-b4-full | B4 | argo-ext-1.0 | Delta Fert blocked | own | 100.0 (50) | 100.0 (50) | 95.2 (21) | 98.0 (50) |
| ext1-b4-full | B4 | argo-ext-1.0 | Delta Fert blocked | end | 100.0 (50) | 100.0 (50) | 95.2 (21) | 98.0 (50) |
| ext1-b4-full | B4 | argo-ext-1.0 | EU carbon cost | own | 98.0 (50) | 100.0 (33) | 100.0 (25) | 100.0 (50) |
| ext1-b4-full | B4 | argo-ext-1.0 | EU carbon cost | end | 98.0 (50) | 100.0 (33) | 100.0 (25) | 100.0 (50) |
| ext1-b4-full | B4 | argo-ext-1.0 | Alexandria reopens | own | 98.0 (50) | 96.9 (32) | 95.8 (24) | 94.0 (50) |
| ext1-b4-full | B4 | argo-ext-1.0 | Alexandria reopens | end | 98.0 (50) | 96.9 (32) | 95.8 (24) | 94.0 (50) |
| ext1-b5-full | B5 | argo-ext-1.0 | all change exam emails | own | 100.0 (600) | | | |
| ext1-b5-full | B5 | argo-ext-1.0 | all change exam emails | end | 100.0 (500) | | | |
| ext1-b5-full | B5 | argo-ext-1.0 | Alexandria closes | own | 100.0 (50) | 100.0 (50) | 100.0 (32) | 100.0 (50) |
| ext1-b5-full | B5 | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 100.0 (50) | 100.0 (29) | 100.0 (34) | 100.0 (50) |
| ext1-b5-full | B5 | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 100.0 (50) | 100.0 (29) | 100.0 (34) | 100.0 (50) |
| ext1-b5-full | B5 | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 100.0 (50) | 100.0 (42) | 100.0 (45) | 100.0 (50) |
| ext1-b5-full | B5 | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 100.0 (50) | 100.0 (42) | 100.0 (45) | 100.0 (50) |
| ext1-b5-full | B5 | argo-ext-1.0 | Delta Fert blocked | own | 100.0 (50) | 100.0 (50) | 100.0 (21) | 100.0 (50) |
| ext1-b5-full | B5 | argo-ext-1.0 | Delta Fert blocked | end | 100.0 (50) | 100.0 (50) | 100.0 (21) | 100.0 (50) |
| ext1-b5-full | B5 | argo-ext-1.0 | EU carbon cost | own | 100.0 (50) | 100.0 (33) | 100.0 (25) | 100.0 (50) |
| ext1-b5-full | B5 | argo-ext-1.0 | EU carbon cost | end | 100.0 (50) | 100.0 (33) | 100.0 (25) | 100.0 (50) |
| ext1-b5-full | B5 | argo-ext-1.0 | Alexandria reopens | own | 100.0 (50) | 100.0 (32) | 100.0 (24) | 100.0 (50) |
| ext1-b5-full | B5 | argo-ext-1.0 | Alexandria reopens | end | 100.0 (50) | 100.0 (32) | 100.0 (24) | 100.0 (50) |
| ext1-v1-full | V1 | argo-ext-1.0 | all change exam emails | own | 20.7 (600) | | | |
| ext1-v1-full | V1 | argo-ext-1.0 | all change exam emails | end | 14.8 (500) | | | |
| ext1-v1-full | V1 | argo-ext-1.0 | Alexandria closes | own | 100.0 (50) | 100.0 (50) | 0.0 (32) | 0.0 (50) |
| ext1-v1-full | V1 | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 48.0 (50) | 82.8 (29) | 0.0 (34) | 0.0 (50) |
| ext1-v1-full | V1 | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 48.0 (50) | 82.8 (29) | 0.0 (34) | 0.0 (50) |
| ext1-v1-full | V1 | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 0.0 (50) | 0.0 (42) | 0.0 (45) | 0.0 (50) |
| ext1-v1-full | V1 | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 0.0 (50) | 0.0 (42) | 0.0 (45) | 0.0 (50) |
| ext1-v1-full | V1 | argo-ext-1.0 | Delta Fert blocked | own | 98.0 (50) | 98.0 (50) | 0.0 (21) | 0.0 (50) |
| ext1-v1-full | V1 | argo-ext-1.0 | Delta Fert blocked | end | 98.0 (50) | 98.0 (50) | 0.0 (21) | 0.0 (50) |
| ext1-v1-full | V1 | argo-ext-1.0 | EU carbon cost | own | 0.0 (50) | 0.0 (33) | 0.0 (25) | 0.0 (50) |
| ext1-v1-full | V1 | argo-ext-1.0 | EU carbon cost | end | 0.0 (50) | 0.0 (33) | 0.0 (25) | 0.0 (50) |
| ext1-v1-full | V1 | argo-ext-1.0 | Alexandria reopens | own | 2.0 (50) | 3.1 (32) | 0.0 (24) | 0.0 (50) |
| ext1-v1-full | V1 | argo-ext-1.0 | Alexandria reopens | end | 2.0 (50) | 3.1 (32) | 0.0 (24) | 0.0 (50) |
| ext1-v2r-full | V2 | argo-ext-1.0 | all change exam emails | own | 59.5 (600) | | | |
| ext1-v2r-full | V2 | argo-ext-1.0 | all change exam emails | end | 63.0 (500) | | | |
| ext1-v2r-full | V2 | argo-ext-1.0 | Alexandria closes | own | 0.0 (50) | 0.0 (50) | 84.4 (32) | 84.0 (50) |
| ext1-v2r-full | V2 | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 4.0 (50) | 6.9 (29) | 100.0 (34) | 86.0 (50) |
| ext1-v2r-full | V2 | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 4.0 (50) | 6.9 (29) | 100.0 (34) | 86.0 (50) |
| ext1-v2r-full | V2 | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 84.0 (50) | 88.1 (42) | 93.3 (45) | 90.0 (50) |
| ext1-v2r-full | V2 | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 84.0 (50) | 88.1 (42) | 93.3 (45) | 90.0 (50) |
| ext1-v2r-full | V2 | argo-ext-1.0 | Delta Fert blocked | own | 0.0 (50) | 0.0 (50) | 95.2 (21) | 92.0 (50) |
| ext1-v2r-full | V2 | argo-ext-1.0 | Delta Fert blocked | end | 0.0 (50) | 0.0 (50) | 95.2 (21) | 92.0 (50) |
| ext1-v2r-full | V2 | argo-ext-1.0 | EU carbon cost | own | 0.0 (50) | 0.0 (33) | 88.0 (25) | 88.0 (50) |
| ext1-v2r-full | V2 | argo-ext-1.0 | EU carbon cost | end | 0.0 (50) | 0.0 (33) | 88.0 (25) | 88.0 (50) |
| ext1-v2r-full | V2 | argo-ext-1.0 | Alexandria reopens | own | 94.0 (50) | 93.8 (32) | 95.8 (24) | 92.0 (50) |
| ext1-v2r-full | V2 | argo-ext-1.0 | Alexandria reopens | end | 94.0 (50) | 93.8 (32) | 95.8 (24) | 92.0 (50) |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | all change exam emails | own | 55.7 (600) | | | |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | all change exam emails | end | 58.6 (500) | | | |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | Alexandria closes | own | 0.0 (50) | 0.0 (50) | 87.5 (32) | 82.0 (50) |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 16.0 (50) | 24.1 (29) | 88.2 (34) | 80.0 (50) |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 16.0 (50) | 24.1 (29) | 88.2 (34) | 80.0 (50) |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 70.0 (50) | 69.0 (42) | 88.9 (45) | 86.0 (50) |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 70.0 (50) | 69.0 (42) | 88.9 (45) | 86.0 (50) |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | Delta Fert blocked | own | 2.0 (50) | 2.0 (50) | 85.7 (21) | 84.0 (50) |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | Delta Fert blocked | end | 2.0 (50) | 2.0 (50) | 85.7 (21) | 84.0 (50) |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | EU carbon cost | own | 6.0 (50) | 6.1 (33) | 68.0 (25) | 74.0 (50) |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | EU carbon cost | end | 6.0 (50) | 6.1 (33) | 68.0 (25) | 74.0 (50) |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | Alexandria reopens | own | 84.0 (50) | 81.2 (32) | 87.5 (24) | 84.0 (50) |
| ext1-v2r-shuffled-full | V2-shuffled | argo-ext-1.0 | Alexandria reopens | end | 84.0 (50) | 81.2 (32) | 87.5 (24) | 84.0 (50) |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | all change exam emails | own | 72.5 (600) | | | |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | all change exam emails | end | 73.6 (500) | | | |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | Alexandria closes | own | 100.0 (50) | 100.0 (50) | 75.0 (32) | 72.0 (50) |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 16.0 (50) | 24.1 (29) | 85.3 (34) | 72.0 (50) |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 12.0 (50) | 17.2 (29) | 97.1 (34) | 84.0 (50) |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 78.0 (50) | 81.0 (42) | 84.4 (45) | 82.0 (50) |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 84.0 (50) | 88.1 (42) | 91.1 (45) | 88.0 (50) |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | Delta Fert blocked | own | 100.0 (50) | 100.0 (50) | 71.4 (21) | 78.0 (50) |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | Delta Fert blocked | end | 100.0 (50) | 100.0 (50) | 95.2 (21) | 92.0 (50) |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | EU carbon cost | own | 0.0 (50) | 0.0 (33) | 92.0 (25) | 86.0 (50) |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | EU carbon cost | end | 0.0 (50) | 0.0 (33) | 92.0 (25) | 90.0 (50) |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | Alexandria reopens | own | 98.0 (50) | 96.9 (32) | 91.7 (24) | 88.0 (50) |
| ext1-v3-filter-r-full | V3-filter | argo-ext-1.0 | Alexandria reopens | end | 98.0 (50) | 96.9 (32) | 91.7 (24) | 88.0 (50) |
| ext1-v3r-full | V3 | argo-ext-1.0 | all change exam emails | own | 58.5 (600) | | | |
| ext1-v3r-full | V3 | argo-ext-1.0 | all change exam emails | end | 63.6 (500) | | | |
| ext1-v3r-full | V3 | argo-ext-1.0 | Alexandria closes | own | 16.0 (50) | 16.0 (50) | 75.0 (32) | 72.0 (50) |
| ext1-v3r-full | V3 | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 16.0 (50) | 24.1 (29) | 85.3 (34) | 72.0 (50) |
| ext1-v3r-full | V3 | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 12.0 (50) | 17.2 (29) | 97.1 (34) | 84.0 (50) |
| ext1-v3r-full | V3 | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 78.0 (50) | 81.0 (42) | 84.4 (45) | 82.0 (50) |
| ext1-v3r-full | V3 | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 84.0 (50) | 88.1 (42) | 91.1 (45) | 88.0 (50) |
| ext1-v3r-full | V3 | argo-ext-1.0 | Delta Fert blocked | own | 16.0 (50) | 16.0 (50) | 71.4 (21) | 78.0 (50) |
| ext1-v3r-full | V3 | argo-ext-1.0 | Delta Fert blocked | end | 0.0 (50) | 0.0 (50) | 95.2 (21) | 92.0 (50) |
| ext1-v3r-full | V3 | argo-ext-1.0 | EU carbon cost | own | 0.0 (50) | 0.0 (33) | 92.0 (25) | 86.0 (50) |
| ext1-v3r-full | V3 | argo-ext-1.0 | EU carbon cost | end | 0.0 (50) | 0.0 (33) | 92.0 (25) | 90.0 (50) |
| ext1-v3r-full | V3 | argo-ext-1.0 | Alexandria reopens | own | 98.0 (50) | 96.9 (32) | 91.7 (24) | 88.0 (50) |
| ext1-v3r-full | V3 | argo-ext-1.0 | Alexandria reopens | end | 98.0 (50) | 96.9 (32) | 91.7 (24) | 88.0 (50) |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | all change exam emails | own | 75.3 (600) | | | |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | all change exam emails | end | 73.0 (500) | | | |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | Alexandria closes | own | 100.0 (50) | 100.0 (50) | 87.5 (32) | 82.0 (50) |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 2.0 (50) | 3.4 (29) | 91.2 (34) | 78.0 (50) |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 0.0 (50) | 0.0 (29) | 94.1 (34) | 80.0 (50) |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 90.0 (50) | 97.6 (42) | 86.7 (45) | 84.0 (50) |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 92.0 (50) | 100.0 (42) | 88.9 (45) | 86.0 (50) |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | Delta Fert blocked | own | 100.0 (50) | 100.0 (50) | 90.5 (21) | 86.0 (50) |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | Delta Fert blocked | end | 100.0 (50) | 100.0 (50) | 90.5 (21) | 88.0 (50) |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | EU carbon cost | own | 8.0 (50) | 12.1 (33) | 84.0 (25) | 86.0 (50) |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | EU carbon cost | end | 8.0 (50) | 12.1 (33) | 84.0 (25) | 88.0 (50) |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | Alexandria reopens | own | 96.0 (50) | 96.9 (32) | 95.8 (24) | 92.0 (50) |
| ext1-v4a-filter-r-full | V4a-filter | argo-ext-1.0 | Alexandria reopens | end | 96.0 (50) | 96.9 (32) | 95.8 (24) | 92.0 (50) |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | all change exam emails | own | 58.5 (600) | | | |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | all change exam emails | end | 60.8 (500) | | | |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | Alexandria closes | own | 24.0 (50) | 24.0 (50) | 71.9 (32) | 68.0 (50) |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 6.0 (50) | 10.3 (29) | 85.3 (34) | 72.0 (50) |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 2.0 (50) | 3.4 (29) | 94.1 (34) | 78.0 (50) |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 80.0 (50) | 85.7 (42) | 84.4 (45) | 82.0 (50) |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 80.0 (50) | 85.7 (42) | 86.7 (45) | 84.0 (50) |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | Delta Fert blocked | own | 10.0 (50) | 10.0 (50) | 90.5 (21) | 88.0 (50) |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | Delta Fert blocked | end | 2.0 (50) | 2.0 (50) | 90.5 (21) | 90.0 (50) |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | EU carbon cost | own | 20.0 (50) | 21.2 (33) | 88.0 (25) | 80.0 (50) |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | EU carbon cost | end | 18.0 (50) | 21.2 (33) | 88.0 (25) | 82.0 (50) |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | Alexandria reopens | own | 94.0 (50) | 93.8 (32) | 87.5 (24) | 78.0 (50) |
| ext1-v4a-r-full | V4a | argo-ext-1.0 | Alexandria reopens | end | 94.0 (50) | 93.8 (32) | 87.5 (24) | 78.0 (50) |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | all change exam emails | own | 50.7 (600) | | | |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | all change exam emails | end | 62.8 (500) | | | |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | Alexandria closes | own | 0.0 (50) | 0.0 (50) | 84.4 (32) | 84.0 (50) |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 2.0 (50) | 3.4 (29) | 79.4 (34) | 72.0 (50) |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 0.0 (50) | 0.0 (29) | 100.0 (34) | 86.0 (50) |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 70.0 (50) | 81.0 (42) | 82.2 (45) | 80.0 (50) |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 84.0 (50) | 88.1 (42) | 93.3 (45) | 90.0 (50) |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | Delta Fert blocked | own | 0.0 (50) | 0.0 (50) | 76.2 (21) | 76.0 (50) |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | Delta Fert blocked | end | 0.0 (50) | 0.0 (50) | 95.2 (21) | 92.0 (50) |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | EU carbon cost | own | 28.0 (50) | 30.3 (33) | 72.0 (25) | 76.0 (50) |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | EU carbon cost | end | 0.0 (50) | 0.0 (33) | 88.0 (25) | 88.0 (50) |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | Alexandria reopens | own | 62.0 (50) | 75.0 (32) | 70.8 (24) | 58.0 (50) |
| ext1-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0 | Alexandria reopens | end | 96.0 (50) | 96.9 (32) | 95.8 (24) | 92.0 (50) |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | all change exam emails | own | 57.7 (600) | | | |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | all change exam emails | end | 62.8 (500) | | | |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | Alexandria closes | own | 0.0 (50) | 0.0 (50) | 84.4 (32) | 84.0 (50) |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 6.0 (50) | 10.3 (29) | 100.0 (34) | 86.0 (50) |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 0.0 (50) | 0.0 (29) | 100.0 (34) | 86.0 (50) |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 78.0 (50) | 83.3 (42) | 93.3 (45) | 90.0 (50) |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 84.0 (50) | 88.1 (42) | 93.3 (45) | 90.0 (50) |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | Delta Fert blocked | own | 16.0 (50) | 16.0 (50) | 95.2 (21) | 80.0 (50) |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | Delta Fert blocked | end | 0.0 (50) | 0.0 (50) | 95.2 (21) | 92.0 (50) |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | EU carbon cost | own | 0.0 (50) | 0.0 (33) | 88.0 (25) | 86.0 (50) |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | EU carbon cost | end | 0.0 (50) | 0.0 (33) | 88.0 (25) | 88.0 (50) |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | Alexandria reopens | own | 90.0 (50) | 93.8 (32) | 87.5 (24) | 76.0 (50) |
| ext1-v4b-replay-r-full | V4b-replay | argo-ext-1.0 | Alexandria reopens | end | 96.0 (50) | 96.9 (32) | 95.8 (24) | 92.0 (50) |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | all change exam emails | own | 61.2 (600) | | | |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | all change exam emails | end | 61.2 (500) | | | |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | Alexandria closes | own | 34.0 (50) | 34.0 (50) | 78.1 (32) | 74.0 (50) |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 6.0 (50) | 10.3 (29) | 97.1 (34) | 82.0 (50) |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 38.0 (50) | 65.5 (29) | 67.6 (34) | 52.0 (50) |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 84.0 (50) | 88.1 (42) | 86.7 (45) | 84.0 (50) |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 80.0 (50) | 83.3 (42) | 91.1 (45) | 88.0 (50) |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | Delta Fert blocked | own | 2.0 (50) | 2.0 (50) | 95.2 (21) | 92.0 (50) |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | Delta Fert blocked | end | 0.0 (50) | 0.0 (50) | 95.2 (21) | 92.0 (50) |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | EU carbon cost | own | 0.0 (50) | 0.0 (33) | 88.0 (25) | 88.0 (50) |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | EU carbon cost | end | 0.0 (50) | 0.0 (33) | 80.0 (25) | 82.0 (50) |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | Alexandria reopens | own | 96.0 (50) | 96.9 (32) | 95.8 (24) | 92.0 (50) |
| ext1-v4c-move-r-full | V4c-move | argo-ext-1.0 | Alexandria reopens | end | 92.0 (50) | 93.8 (32) | 87.5 (24) | 88.0 (50) |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | all change exam emails | own | 60.2 (600) | | | |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | all change exam emails | end | 61.4 (500) | | | |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | Alexandria closes | own | 32.0 (50) | 32.0 (50) | 78.1 (32) | 74.0 (50) |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | Parana Grains takes no scrubber ships | own | 12.0 (50) | 10.3 (29) | 85.3 (34) | 68.0 (50) |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | Parana Grains takes no scrubber ships | end | 40.0 (50) | 69.0 (29) | 67.6 (34) | 54.0 (50) |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | 8 new ships (Lindqvist) | own | 84.0 (50) | 88.1 (42) | 88.9 (45) | 86.0 (50) |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | 8 new ships (Lindqvist) | end | 84.0 (50) | 88.1 (42) | 91.1 (45) | 88.0 (50) |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | Delta Fert blocked | own | 6.0 (50) | 6.0 (50) | 95.2 (21) | 90.0 (50) |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | Delta Fert blocked | end | 4.0 (50) | 4.0 (50) | 85.7 (21) | 86.0 (50) |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | EU carbon cost | own | 0.0 (50) | 0.0 (33) | 88.0 (25) | 88.0 (50) |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | EU carbon cost | end | 0.0 (50) | 0.0 (33) | 80.0 (25) | 84.0 (50) |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | Alexandria reopens | own | 90.0 (50) | 90.6 (32) | 95.8 (24) | 92.0 (50) |
| ext1-v4c-r-full | V4c | argo-ext-1.0 | Alexandria reopens | end | 90.0 (50) | 90.6 (32) | 87.5 (24) | 84.0 (50) |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | all change exam emails | own | 59.8 (600) | | | |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | all change exam emails | end | 62.2 (500) | | | |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | Alexandria closes | own | 0.0 (50) | 0.0 (50) | 93.1 (29) | 96.0 (50) |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | own | 0.0 (50) | 0.0 (40) | 100.0 (34) | 100.0 (50) |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | end | 0.0 (50) | 0.0 (40) | 100.0 (34) | 100.0 (50) |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | own | 84.0 (50) | 88.6 (44) | 97.7 (43) | 86.0 (50) |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | end | 84.0 (50) | 88.6 (44) | 97.7 (43) | 86.0 (50) |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | Delta Fert blocked | own | 0.0 (50) | 0.0 (50) | 100.0 (21) | 96.0 (50) |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | Delta Fert blocked | end | 0.0 (50) | 0.0 (50) | 100.0 (21) | 96.0 (50) |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | EU carbon cost | own | 0.0 (50) | 0.0 (27) | 95.5 (22) | 88.0 (50) |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | EU carbon cost | end | 0.0 (50) | 0.0 (27) | 95.5 (22) | 88.0 (50) |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | Alexandria reopens | own | 86.0 (50) | 97.2 (36) | 96.6 (29) | 82.0 (50) |
| seed2-b3-full | B3 | argo-ext-1.0-seed20261202 | Alexandria reopens | end | 86.0 (50) | 97.2 (36) | 96.6 (29) | 82.0 (50) |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | all change exam emails | own | 85.8 (600) | | | |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | all change exam emails | end | 83.4 (500) | | | |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | Alexandria closes | own | 100.0 (50) | 100.0 (50) | 93.1 (29) | 96.0 (50) |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | own | 0.0 (50) | 0.0 (40) | 100.0 (34) | 100.0 (50) |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | end | 0.0 (50) | 0.0 (40) | 100.0 (34) | 100.0 (50) |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | own | 94.0 (50) | 97.7 (44) | 100.0 (43) | 90.0 (50) |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | end | 94.0 (50) | 97.7 (44) | 100.0 (43) | 90.0 (50) |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | Delta Fert blocked | own | 100.0 (50) | 100.0 (50) | 100.0 (21) | 100.0 (50) |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | Delta Fert blocked | end | 100.0 (50) | 100.0 (50) | 100.0 (21) | 100.0 (50) |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | EU carbon cost | own | 94.0 (50) | 100.0 (27) | 95.5 (22) | 88.0 (50) |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | EU carbon cost | end | 94.0 (50) | 100.0 (27) | 95.5 (22) | 88.0 (50) |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | Alexandria reopens | own | 86.0 (50) | 97.2 (36) | 96.6 (29) | 82.0 (50) |
| seed2-b4-full | B4 | argo-ext-1.0-seed20261202 | Alexandria reopens | end | 86.0 (50) | 97.2 (36) | 96.6 (29) | 82.0 (50) |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | all change exam emails | own | 58.7 (600) | | | |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | all change exam emails | end | 60.8 (500) | | | |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | Alexandria closes | own | 0.0 (50) | 0.0 (50) | 93.1 (29) | 96.0 (50) |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | own | 2.0 (50) | 2.5 (40) | 100.0 (34) | 100.0 (50) |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | end | 2.0 (50) | 2.5 (40) | 100.0 (34) | 100.0 (50) |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | own | 84.0 (50) | 88.6 (44) | 93.0 (43) | 82.0 (50) |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | end | 84.0 (50) | 88.6 (44) | 93.0 (43) | 82.0 (50) |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | Delta Fert blocked | own | 0.0 (50) | 0.0 (50) | 95.2 (21) | 94.0 (50) |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | Delta Fert blocked | end | 0.0 (50) | 0.0 (50) | 95.2 (21) | 94.0 (50) |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | EU carbon cost | own | 0.0 (50) | 0.0 (27) | 90.9 (22) | 86.0 (50) |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | EU carbon cost | end | 0.0 (50) | 0.0 (27) | 90.9 (22) | 86.0 (50) |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | Alexandria reopens | own | 82.0 (50) | 91.7 (36) | 89.7 (29) | 78.0 (50) |
| seed2-v2r-full | V2 | argo-ext-1.0-seed20261202 | Alexandria reopens | end | 82.0 (50) | 91.7 (36) | 89.7 (29) | 78.0 (50) |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | all change exam emails | own | 72.7 (600) | | | |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | all change exam emails | end | 69.0 (500) | | | |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | Alexandria closes | own | 100.0 (50) | 100.0 (50) | 72.4 (29) | 82.0 (50) |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | own | 16.0 (50) | 20.0 (40) | 88.2 (34) | 90.0 (50) |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | end | 10.0 (50) | 12.5 (40) | 94.1 (34) | 94.0 (50) |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | own | 82.0 (50) | 86.4 (44) | 93.0 (43) | 82.0 (50) |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | end | 82.0 (50) | 86.4 (44) | 93.0 (43) | 82.0 (50) |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | Delta Fert blocked | own | 100.0 (50) | 100.0 (50) | 85.7 (21) | 86.0 (50) |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | Delta Fert blocked | end | 100.0 (50) | 100.0 (50) | 85.7 (21) | 88.0 (50) |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | EU carbon cost | own | 0.0 (50) | 0.0 (27) | 90.9 (22) | 86.0 (50) |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | EU carbon cost | end | 0.0 (50) | 0.0 (27) | 90.9 (22) | 86.0 (50) |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | Alexandria reopens | own | 72.0 (50) | 80.6 (36) | 89.7 (29) | 76.0 (50) |
| seed2-v4a-filter-r-full | V4a-filter | argo-ext-1.0-seed20261202 | Alexandria reopens | end | 72.0 (50) | 80.6 (36) | 89.7 (29) | 76.0 (50) |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | all change exam emails | own | 56.7 (600) | | | |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | all change exam emails | end | 58.6 (500) | | | |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | Alexandria closes | own | 30.0 (50) | 30.0 (50) | 69.0 (29) | 72.0 (50) |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | own | 20.0 (50) | 22.5 (40) | 94.1 (34) | 88.0 (50) |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | end | 14.0 (50) | 12.5 (40) | 97.1 (34) | 96.0 (50) |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | own | 74.0 (50) | 77.3 (44) | 83.7 (43) | 74.0 (50) |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | end | 80.0 (50) | 84.1 (44) | 86.0 (43) | 76.0 (50) |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | Delta Fert blocked | own | 2.0 (50) | 2.0 (50) | 90.5 (21) | 88.0 (50) |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | Delta Fert blocked | end | 0.0 (50) | 0.0 (50) | 90.5 (21) | 88.0 (50) |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | EU carbon cost | own | 2.0 (50) | 3.7 (27) | 86.4 (22) | 84.0 (50) |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | EU carbon cost | end | 2.0 (50) | 3.7 (27) | 86.4 (22) | 84.0 (50) |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | Alexandria reopens | own | 72.0 (50) | 80.6 (36) | 86.2 (29) | 74.0 (50) |
| seed2-v4a-r-full | V4a | argo-ext-1.0-seed20261202 | Alexandria reopens | end | 72.0 (50) | 80.6 (36) | 86.2 (29) | 74.0 (50) |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | all change exam emails | own | 60.2 (600) | | | |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | all change exam emails | end | 62.2 (500) | | | |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | Alexandria closes | own | 6.0 (50) | 6.0 (50) | 89.7 (29) | 92.0 (50) |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | own | 6.0 (50) | 7.5 (40) | 100.0 (34) | 96.0 (50) |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | end | 0.0 (50) | 0.0 (40) | 100.0 (34) | 100.0 (50) |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | own | 84.0 (50) | 88.6 (44) | 97.7 (43) | 86.0 (50) |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | end | 84.0 (50) | 88.6 (44) | 97.7 (43) | 86.0 (50) |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | Delta Fert blocked | own | 0.0 (50) | 0.0 (50) | 100.0 (21) | 96.0 (50) |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | Delta Fert blocked | end | 0.0 (50) | 0.0 (50) | 100.0 (21) | 96.0 (50) |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | EU carbon cost | own | 0.0 (50) | 0.0 (27) | 95.5 (22) | 88.0 (50) |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | EU carbon cost | end | 0.0 (50) | 0.0 (27) | 95.5 (22) | 88.0 (50) |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | Alexandria reopens | own | 86.0 (50) | 97.2 (36) | 96.6 (29) | 82.0 (50) |
| seed2-v4b-noreplay-r-full | V4b-no-replay | argo-ext-1.0-seed20261202 | Alexandria reopens | end | 86.0 (50) | 97.2 (36) | 96.6 (29) | 82.0 (50) |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | all change exam emails | own | 59.0 (600) | | | |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | all change exam emails | end | 62.2 (500) | | | |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | Alexandria closes | own | 2.0 (50) | 2.0 (50) | 89.7 (29) | 92.0 (50) |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | own | 0.0 (50) | 0.0 (40) | 97.1 (34) | 92.0 (50) |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | end | 2.0 (50) | 2.5 (40) | 100.0 (34) | 98.0 (50) |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | own | 84.0 (50) | 88.6 (44) | 97.7 (43) | 86.0 (50) |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | end | 84.0 (50) | 88.6 (44) | 97.7 (43) | 86.0 (50) |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | Delta Fert blocked | own | 0.0 (50) | 0.0 (50) | 100.0 (21) | 96.0 (50) |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | Delta Fert blocked | end | 0.0 (50) | 0.0 (50) | 100.0 (21) | 96.0 (50) |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | EU carbon cost | own | 0.0 (50) | 0.0 (27) | 95.5 (22) | 88.0 (50) |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | EU carbon cost | end | 0.0 (50) | 0.0 (27) | 95.5 (22) | 88.0 (50) |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | Alexandria reopens | own | 86.0 (50) | 97.2 (36) | 96.6 (29) | 82.0 (50) |
| seed2-v4b-replay-r-full | V4b-replay | argo-ext-1.0-seed20261202 | Alexandria reopens | end | 86.0 (50) | 97.2 (36) | 96.6 (29) | 82.0 (50) |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | all change exam emails | own | 60.5 (600) | | | |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | all change exam emails | end | 59.6 (500) | | | |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | Alexandria closes | own | 26.0 (50) | 26.0 (50) | 86.2 (29) | 90.0 (50) |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | own | 0.0 (50) | 0.0 (40) | 91.2 (34) | 94.0 (50) |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | Parana Grains takes no scrubber ships | end | 14.0 (50) | 15.0 (40) | 76.5 (34) | 68.0 (50) |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | own | 82.0 (50) | 88.6 (44) | 95.3 (43) | 84.0 (50) |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | 8 new ships (Lindqvist) | end | 80.0 (50) | 84.1 (44) | 93.0 (43) | 82.0 (50) |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | Delta Fert blocked | own | 0.0 (50) | 0.0 (50) | 95.2 (21) | 94.0 (50) |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | Delta Fert blocked | end | 2.0 (50) | 2.0 (50) | 100.0 (21) | 94.0 (50) |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | EU carbon cost | own | 2.0 (50) | 3.7 (27) | 95.5 (22) | 88.0 (50) |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | EU carbon cost | end | 0.0 (50) | 0.0 (27) | 90.9 (22) | 88.0 (50) |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | Alexandria reopens | own | 86.0 (50) | 97.2 (36) | 96.6 (29) | 80.0 (50) |
| seed2-v4c-r-full | V4c | argo-ext-1.0-seed20261202 | Alexandria reopens | end | 84.0 (50) | 97.2 (36) | 96.6 (29) | 84.0 (50) |

## Alarm (share of suggestions the person accepted, per stream week)

A week is flagged (!) when it is clearly below the weeks before (one-sided binomial, p < 0.05).

- ext1-b0-full: w1 30.0% (n=30), w2 18.2% (n=33), w3 24.2% (n=33), w4 21.3% (n=47), w5 13.3% (n=30), w6 6.7% (n=30) !, w7 14.3% (n=35), w8 12.8% (n=39)
- ext1-b1-full: w1 13.3% (n=30), w2 21.2% (n=33), w3 12.1% (n=33), w4 23.4% (n=47), w5 16.7% (n=30), w6 13.3% (n=30), w7 25.7% (n=35), w8 23.1% (n=39)
- ext1-b2-full: w1 30.0% (n=30), w2 45.5% (n=33), w3 18.2% (n=33) !, w4 17.0% (n=47) !, w5 33.3% (n=30), w6 40.0% (n=30), w7 22.9% (n=35), w8 43.6% (n=39)
- ext1-b3-full: w1 70.0% (n=30), w2 69.7% (n=33), w3 72.7% (n=33), w4 51.1% (n=47) !, w5 60.0% (n=30), w6 80.0% (n=30), w7 54.3% (n=35), w8 61.5% (n=39)
- ext1-b3-smoke: w1 70.0% (n=30), w2 69.7% (n=33)
- ext1-b4-full: w1 96.7% (n=30), w2 90.9% (n=33), w3 84.8% (n=33), w4 80.9% (n=47) !, w5 86.7% (n=30), w6 93.3% (n=30), w7 77.1% (n=35) !, w8 71.8% (n=39) !
- ext1-b4-smoke: w1 96.7% (n=30), w2 90.9% (n=33)
- ext1-b5-full: w1 100.0% (n=30), w2 100.0% (n=33), w3 100.0% (n=33), w4 100.0% (n=47), w5 100.0% (n=30), w6 100.0% (n=30), w7 100.0% (n=35), w8 100.0% (n=39)
- ext1-v1-full: w1 16.7% (n=30), w2 21.2% (n=33), w3 12.1% (n=33), w4 23.4% (n=47), w5 16.7% (n=30), w6 13.3% (n=30), w7 25.7% (n=35), w8 23.1% (n=39)
- ext1-v2r-full: w1 63.3% (n=30), w2 69.7% (n=33), w3 72.7% (n=33), w4 51.1% (n=47) !, w5 60.0% (n=30), w6 80.0% (n=30), w7 54.3% (n=35), w8 64.1% (n=39)
- ext1-v2r-shuffled-full: w1 66.7% (n=30), w2 66.7% (n=33), w3 66.7% (n=33), w4 44.7% (n=47) !, w5 56.7% (n=30), w6 60.0% (n=30), w7 51.4% (n=35), w8 64.1% (n=39)
- ext1-v2r-smoke: w1 63.3% (n=30), w2 69.7% (n=33)
- ext1-v3-filter-r-full: w1 60.0% (n=30), w2 87.9% (n=33), w3 75.8% (n=33), w4 63.8% (n=47), w5 63.3% (n=30), w6 86.7% (n=30), w7 71.4% (n=35), w8 64.1% (n=39)
- ext1-v3r-full: w1 53.3% (n=30), w2 66.7% (n=33), w3 72.7% (n=33), w4 46.8% (n=47) !, w5 46.7% (n=30), w6 80.0% (n=30), w7 54.3% (n=35), w8 64.1% (n=39)
- ext1-v4a-filter-r-full: w1 66.7% (n=30), w2 75.8% (n=33), w3 84.8% (n=33), w4 80.9% (n=47), w5 70.0% (n=30), w6 93.3% (n=30), w7 82.9% (n=35), w8 66.7% (n=39) !
- ext1-v4a-r-full: w1 50.0% (n=30), w2 63.6% (n=33), w3 72.7% (n=33), w4 51.1% (n=47), w5 46.7% (n=30), w6 73.3% (n=30), w7 48.6% (n=35), w8 56.4% (n=39)
- ext1-v4a-r-smoke: w1 50.0% (n=30), w2 63.6% (n=33)
- ext1-v4b-noreplay-r-full: w1 63.3% (n=30), w2 69.7% (n=33), w3 66.7% (n=33), w4 51.1% (n=47) !, w5 60.0% (n=30), w6 0.0% (n=30) !, w7 54.3% (n=35), w8 61.5% (n=39)
- ext1-v4b-replay-r-full: w1 63.3% (n=30), w2 69.7% (n=33), w3 72.7% (n=33), w4 51.1% (n=47) !, w5 60.0% (n=30), w6 80.0% (n=30), w7 54.3% (n=35), w8 48.7% (n=39) !
- ext1-v4c-move-r-full: w1 50.0% (n=30), w2 66.7% (n=33), w3 66.7% (n=33), w4 53.2% (n=47), w5 56.7% (n=30), w6 80.0% (n=30), w7 57.1% (n=35), w8 64.1% (n=39)
- ext1-v4c-r-full: w1 50.0% (n=30), w2 69.7% (n=33), w3 72.7% (n=33), w4 48.9% (n=47) !, w5 63.3% (n=30), w6 70.0% (n=30), w7 54.3% (n=35), w8 64.1% (n=39)
- seed2-b3-full: w1 75.9% (n=29), w2 60.0% (n=25), w3 66.7% (n=33), w4 68.4% (n=38), w5 63.0% (n=27), w6 82.8% (n=29), w7 70.0% (n=20), w8 72.5% (n=40)
- seed2-b4-full: w1 82.8% (n=29), w2 80.0% (n=25), w3 90.9% (n=33), w4 89.5% (n=38), w5 70.4% (n=27) !, w6 93.1% (n=29), w7 75.0% (n=20), w8 77.5% (n=40)
- seed2-v2r-full: w1 72.4% (n=29), w2 60.0% (n=25), w3 66.7% (n=33), w4 68.4% (n=38), w5 63.0% (n=27), w6 82.8% (n=29), w7 65.0% (n=20), w8 65.0% (n=40)
- seed2-v4a-filter-r-full: w1 72.4% (n=29), w2 76.0% (n=25), w3 66.7% (n=33), w4 84.2% (n=38), w5 63.0% (n=27), w6 89.7% (n=29), w7 75.0% (n=20), w8 72.5% (n=40)
- seed2-v4a-r-full: w1 72.4% (n=29), w2 64.0% (n=25), w3 51.5% (n=33) !, w4 71.1% (n=38), w5 51.9% (n=27), w6 75.9% (n=29), w7 70.0% (n=20), w8 62.5% (n=40)
- seed2-v4b-noreplay-r-full: w1 72.4% (n=29), w2 52.0% (n=25) !, w3 66.7% (n=33), w4 71.1% (n=38), w5 63.0% (n=27), w6 82.8% (n=29), w7 70.0% (n=20), w8 72.5% (n=40)
- seed2-v4b-replay-r-full: w1 72.4% (n=29), w2 60.0% (n=25), w3 69.7% (n=33), w4 68.4% (n=38), w5 63.0% (n=27), w6 82.8% (n=29), w7 70.0% (n=20), w8 72.5% (n=40)
- seed2-v4c-r-full: w1 72.4% (n=29), w2 60.0% (n=25), w3 66.7% (n=33), w4 76.3% (n=38), w5 51.9% (n=27) !, w6 82.8% (n=29), w7 65.0% (n=20), w8 72.5% (n=40)

## Costs

| run | corrections used | training minutes | notebook entries at the end | seconds per email (n) |
|---|---:|---:|---:|---|
| ext1-b0-full | 228 | 0.0 | 0 | 0.0 (1605) |
| ext1-b1-full | 224 | 0.0 | 0 | 0.0 (1605) |
| ext1-b2-full | 192 | 0.0 | 0 | 0.0 (1605) |
| ext1-b3-full | 100 | 0.0 | 0 | 0.0 (1605) |
| ext1-b3-smoke | 19 | 0.0 | 0 | 0.0 (102) |
| ext1-b4-full | 43 | 0.0 | 0 | 0.001 (1605) |
| ext1-b4-smoke | 4 | 0.0 | 0 | 0.001 (102) |
| ext1-b5-full | 0 | 0.0 | 0 | 0.0 (1605) |
| ext1-v1-full | 223 | 0.0 | 0 | 0.516 (1605) |
| ext1-v2r-full | 101 | 0.0 | 0 | 0.638 (1605) |
| ext1-v2r-shuffled-full | 114 | 0.0 | 0 | 0.577 (1605) |
| ext1-v2r-smoke | 21 | 0.0 | 0 | 0.884 (102) |
| ext1-v3-filter-r-full | 80 | 0.0 | 8 | 0.531 (1605) |
| ext1-v3r-full | 111 | 0.0 | 8 | 0.655 (1605) |
| ext1-v4a-filter-r-full | 62 | 0.0 | 60 | 0.635 (1605) |
| ext1-v4a-r-full | 118 | 0.0 | 94 | 0.731 (1605) |
| ext1-v4a-r-smoke | 27 | 0.0 | 25 | 0.961 (102) |
| ext1-v4b-noreplay-r-full | 128 | 4.74 | 0 | 0.591 (1727) |
| ext1-v4b-replay-r-full | 107 | 12.2 | 0 | 0.604 (1727) |
| ext1-v4c-move-r-full | 107 | 34.37 | 59 | 0.671 (1727) |
| ext1-v4c-r-full | 108 | 8.5 | 91 | 0.652 (1727) |
| seed2-b3-full | 72 | 0.0 | 0 | 0.0 (1585) |
| seed2-b4-full | 41 | 0.0 | 0 | 0.001 (1585) |
| seed2-v2r-full | 77 | 0.0 | 0 | 0.611 (1585) |
| seed2-v4a-filter-r-full | 60 | 0.0 | 56 | 0.543 (1585) |
| seed2-v4a-r-full | 85 | 0.0 | 69 | 0.715 (1585) |
| seed2-v4b-noreplay-r-full | 74 | 3.42 | 0 | 0.464 (1709) |
| seed2-v4b-replay-r-full | 72 | 9.24 | 0 | 0.468 (1709) |
| seed2-v4c-r-full | 74 | 9.18 | 70 | 0.671 (1709) |
