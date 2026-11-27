# Delta score and safe score, world argo-ext-1.0-seed20261202

Written by `scripts/delta_scores.py`. Delta = the emails where the calculator's first ship is wrong (calculator = 0 there). Safe = the other emails (calculator = 100 there). In brackets: right / n. "vs seed2-v2r-full": paired difference in points on the same emails, with a 95% range. ⚠ = n below 20.

## all test emails (stream)

| Run | System | All | Delta | Safe | Delta vs seed2-v2r-full | Safe vs seed2-v2r-full |
|---|---|---:|---:|---:|---:|---:|
| `seed2-b3-full` | B3 | 76.6 (236/308) | 0.0 (0/72) | 100.0 (236/236) | +0.0 (+0.0 to +0.0) | +2.1 (+0.4 to +4.2) |
| `seed2-b4-full` | B4 | 86.7 (267/308) | 43.1 (31/72) | 100.0 (236/236) | +43.1 (+31.9 to +54.2) | +2.1 (+0.4 to +4.2) |
| `seed2-v2r-full` | V2 | 75.0 (231/308) | 0.0 (0/72) | 97.9 (231/236) | - | - |
| `seed2-v4a-filter-r-full` | V4a-filter | 80.5 (248/308) | 45.8 (33/72) | 91.1 (215/236) | +45.8 (+34.7 to +56.9) | -6.8 (-11.0 to -3.0) |
| `seed2-v4a-n6b-full` | V4a | 41.6 (128/308) | 55.6 (40/72) | 37.3 (88/236) | +55.6 (+44.4 to +66.7) | -60.6 (-67.4 to -54.2) |
| `seed2-v4a-r-full` | V4a | 72.4 (223/308) | 20.8 (15/72) | 88.1 (208/236) | +20.8 (+12.5 to +31.9) | -9.7 (-14.4 to -5.5) |
| `seed2-v4a-rules-calc-full` | V4a-rules | 99.4 (306/308) | 97.2 (70/72) | 100.0 (236/236) | +97.2 (+93.1 to +100.0) | +2.1 (+0.4 to +4.2) |
| `seed2-v4b-noreplay-r-full` | V4b-no-replay | 76.0 (234/308) | 4.2 (3/72) | 97.9 (231/236) | +4.2 (+0.0 to +9.7) | +0.0 (-2.5 to +2.1) |
| `seed2-v4b-replay-r-full` | V4b-replay | 76.6 (236/308) | 1.4 (1/72) | 99.6 (235/236) | +1.4 (+0.0 to +4.2) | +1.7 (+0.4 to +3.4) |
| `seed2-v4b-replay-s10-full` | V4b-replay | 76.0 (234/308) | 18.1 (13/72) | 93.6 (221/236) | +18.1 (+9.7 to +27.8) | -4.2 (-7.6 to -0.8) |
| `seed2-v4c-r-full` | V4c | 76.0 (234/308) | 11.1 (8/72) | 95.8 (226/236) | +11.1 (+4.2 to +19.4) | -2.1 (-5.1 to +0.8) |

## just after a change (change exams, round own)

| Run | System | All | Delta | Safe | Delta vs seed2-v2r-full | Safe vs seed2-v2r-full |
|---|---|---:|---:|---:|---:|---:|
| `seed2-b3-full` | B3 | 59.8 (359/600) | 0.0 (0/241) | 100.0 (359/359) | -0.4 (-1.2 to +0.0) | +2.2 (+0.8 to +3.9) |
| `seed2-b4-full` | B4 | 85.8 (515/600) | 65.1 (157/241) | 99.7 (358/359) | +64.7 (+58.5 to +71.0) | +1.9 (+0.6 to +3.6) |
| `seed2-v2r-full` | V2 | 58.7 (352/600) | 0.4 (1/241) | 97.8 (351/359) | - | - |
| `seed2-v4a-filter-r-full` | V4a-filter | 72.7 (436/600) | 48.1 (116/241) | 89.1 (320/359) | +47.7 (+41.5 to +54.4) | -8.6 (-12.3 to -5.0) |
| `seed2-v4a-n6b-full` | V4a | 23.5 (141/600) | 47.3 (114/241) | 7.5 (27/359) | +46.9 (+40.7 to +53.5) | -90.3 (-93.3 to -86.9) |
| `seed2-v4a-r-full` | V4a | 56.7 (340/600) | 11.6 (28/241) | 86.9 (312/359) | +11.2 (+7.1 to +15.4) | -10.9 (-14.5 to -7.2) |
| `seed2-v4a-rules-calc-full` | V4a-rules | 90.3 (542/600) | 75.9 (183/241) | 100.0 (359/359) | +75.5 (+70.1 to +80.9) | +2.2 (+0.8 to +3.9) |
| `seed2-v4b-noreplay-r-full` | V4b-no-replay | 60.2 (361/600) | 2.5 (6/241) | 98.9 (355/359) | +2.1 (+0.0 to +4.6) | +1.1 (-0.8 to +3.1) |
| `seed2-v4b-replay-r-full` | V4b-replay | 59.0 (354/600) | 0.4 (1/241) | 98.3 (353/359) | +0.0 (-1.2 to +1.2) | +0.6 (-1.4 to +2.5) |
| `seed2-v4b-replay-s10-full` | V4b-replay | 59.7 (358/600) | 10.8 (26/241) | 92.5 (332/359) | +10.4 (+6.2 to +14.5) | -5.3 (-8.4 to -2.2) |
| `seed2-v4c-r-full` | V4c | 60.5 (363/600) | 5.8 (14/241) | 97.2 (349/359) | +5.4 (+2.5 to +8.3) | -0.6 (-2.8 to +1.9) |

## Stream delta by the rule that decides it (right / n)

| Run | Parana rule | age limit | ballast habit | blocked customer | closed port | named-ship refusal |
|---|---:|---:|---:|---:|---:|---:|
| `seed2-b3-full` | 0/29 | 0/5 | 0/10 | 0/9 | 0/17 | 0/2 |
| `seed2-b4-full` | 0/29 | 5/5 | 0/10 | 9/9 | 17/17 | 0/2 |
| `seed2-v2r-full` | 0/29 | 0/5 | 0/10 | 0/9 | 0/17 | 0/2 |
| `seed2-v4a-filter-r-full` | 3/29 | 2/5 | 1/10 | 9/9 | 17/17 | 1/2 |
| `seed2-v4a-n6b-full` | 7/29 | 1/5 | 4/10 | 9/9 | 17/17 | 2/2 |
| `seed2-v4a-r-full` | 4/29 | 0/5 | 1/10 | 1/9 | 8/17 | 1/2 |
| `seed2-v4a-rules-calc-full` | 27/29 | 5/5 | 10/10 | 9/9 | 17/17 | 2/2 |
| `seed2-v4b-noreplay-r-full` | 1/29 | 0/5 | 0/10 | 0/9 | 2/17 | 0/2 |
| `seed2-v4b-replay-r-full` | 0/29 | 0/5 | 0/10 | 0/9 | 1/17 | 0/2 |
| `seed2-v4b-replay-s10-full` | 5/29 | 0/5 | 4/10 | 0/9 | 4/17 | 0/2 |
| `seed2-v4c-r-full` | 0/29 | 0/5 | 1/10 | 0/9 | 6/17 | 1/2 |
