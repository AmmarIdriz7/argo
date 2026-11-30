# Stream-watch: the counts behind `ANALYSIS.md`

Made by `scripts/sw_counts.py` from the answer files in `runs/stream-watch/`. No model. These are the numbers that `ANALYSIS.md` marks *(computed)*. The scores are in `REPORT.md`.

## 1. The corrections of each run, sorted (ANALYSIS 2a, 2i, 2j, 2k, 2m)

A correction is a counted, asked email that Argo answered wrong. Each one is sorted by the first line that fits: (1) the first week of a change (the closed port in week 1, Parana's rule in week 2, the blocked customer in week 4, Alexandria open again in week 6); (2) an email of a new rule after its first week; (3) an age email where Argo took Wilhelmsburg, the 18-year-old ship that is in no training; (4) an email the base adapter also gets wrong with no training in the 8 weeks (the yes/no base for the yes/no runs); (5) other.

| Run | Corrections | First week of a change | A new rule, later | Took Wilhelmsburg | The base has it wrong too | Other |
|---|---|---|---|---|---|---|
| D1-replay | 58 | 9 | 28 | 1 | 2 | 18 |
| D1-norep | 54 | 10 | 21 | 5 | 1 | 17 |
| D1-replay-bc | 57 | 10 | 34 | 0 | 1 | 12 |
| D1-norep-bc | 56 | 10 | 38 | 0 | 2 | 6 |
| A10-replay | 24 | 10 | 7 | 5 | 1 | 1 |
| A-replay | 26 | 10 | 10 | 5 | 1 | 0 |
| A-replay-s1 | 21 | 10 | 6 | 4 | 1 | 0 |
| A-norep | 15 | 10 | 0 | 4 | 1 | 0 |
| A-norep-s1 | 15 | 10 | 0 | 4 | 1 | 0 |
| C-replay | 37 | 10 | 19 | 5 | 1 | 2 |
| C-norep | 46 | 10 | 22 | 1 | 3 | 10 |
| A-norep-yesno | 22 | 10 | 0 | 9 | 1 | 2 |
| A-replay-yesno | 23 | 10 | 1 | 9 | 2 | 1 |

- **D1-replay.** First week: Alexandria open again 3, the blocked customer 4, the closed port 2. Later: week 2, the closed port 1 (12 Oct); week 3, Parana's rule 5 (15 Oct, 16 Oct, 16 Oct, 19 Oct, 20 Oct); week 3, the closed port 2 (19 Oct, 20 Oct); week 4, Parana's rule 2 (26 Oct, 27 Oct); week 5, Parana's rule 1 (30 Oct); week 5, the blocked customer 1 (2 Nov); week 7, Alexandria open again 2 (12 Nov, 16 Nov); week 7, Parana's rule 2 (12 Nov, 13 Nov); week 7, the blocked customer 3 (12 Nov, 12 Nov, 17 Nov); week 8, Parana's rule 9 (19 Nov, 19 Nov, 20 Nov, 23 Nov, 23 Nov, 24 Nov, 24 Nov, 25 Nov, 25 Nov). Other: week 2, safe email 7; week 4, age_limit 1; week 4, safe email 1; week 5, safe email 2; week 6, safe email 1; week 7, age_limit 1; week 7, safe email 3; week 8, age_limit 2.
- **D1-norep.** First week: Alexandria open again 4, the blocked customer 4, the closed port 2. Later: week 2, the closed port 7 (8 Oct, 12 Oct, 13 Oct, 13 Oct, 13 Oct, 14 Oct, 14 Oct); week 3, Parana's rule 5 (15 Oct, 16 Oct, 16 Oct, 19 Oct, 20 Oct); week 4, Parana's rule 3 (23 Oct, 26 Oct, 27 Oct); week 5, Parana's rule 1 (30 Oct); week 7, Parana's rule 3 (12 Nov, 13 Nov, 13 Nov); week 8, Parana's rule 2 (24 Nov, 25 Nov). Other: week 4, age_limit 1; week 4, ballast_habit 1; week 5, age_limit 1; week 5, ballast_habit 1; week 5, safe email 4; week 6, age_limit 2; week 6, ballast_habit 2; week 7, age_limit 2; week 8, age_limit 2; week 8, safe email 1.
- **D1-replay-bc.** First week: Alexandria open again 4, the blocked customer 4, the closed port 2. Later: week 2, the closed port 7 (8 Oct, 12 Oct, 13 Oct, 13 Oct, 13 Oct, 14 Oct, 14 Oct); week 3, Parana's rule 5 (15 Oct, 16 Oct, 16 Oct, 19 Oct, 20 Oct); week 3, the closed port 2 (19 Oct, 20 Oct); week 4, the closed port 2 (26 Oct, 26 Oct); week 5, Parana's rule 1 (30 Oct); week 5, the blocked customer 2 (2 Nov, 4 Nov); week 5, the closed port 2 (4 Nov, 4 Nov); week 7, Alexandria open again 3 (12 Nov, 12 Nov, 16 Nov); week 7, Parana's rule 4 (12 Nov, 13 Nov, 13 Nov, 17 Nov); week 8, Parana's rule 6 (19 Nov, 20 Nov, 23 Nov, 24 Nov, 25 Nov, 25 Nov). Other: week 2, safe email 1; week 3, age_limit 1; week 3, safe email 1; week 4, safe email 2; week 5, safe email 1; week 6, safe email 5; week 8, safe email 1.
- **D1-norep-bc.** First week: Alexandria open again 4, the blocked customer 4, the closed port 2. Later: week 2, the closed port 7 (8 Oct, 12 Oct, 13 Oct, 13 Oct, 13 Oct, 14 Oct, 14 Oct); week 3, Parana's rule 5 (15 Oct, 16 Oct, 16 Oct, 19 Oct, 20 Oct); week 4, Parana's rule 6 (22 Oct, 23 Oct, 26 Oct, 27 Oct, 28 Oct, 28 Oct); week 4, the closed port 5 (22 Oct, 22 Oct, 22 Oct, 26 Oct, 26 Oct); week 5, Parana's rule 1 (30 Oct); week 5, the blocked customer 1 (2 Nov); week 6, the blocked customer 1 (6 Nov); week 7, Parana's rule 4 (12 Nov, 13 Nov, 13 Nov, 17 Nov); week 8, Parana's rule 8 (19 Nov, 19 Nov, 20 Nov, 23 Nov, 24 Nov, 24 Nov, 25 Nov, 25 Nov). Other: week 2, safe email 1; week 3, age_limit 1; week 3, safe email 2; week 4, safe email 1; week 5, safe email 1.
- **A10-replay.** First week: Alexandria open again 4, the blocked customer 4, the closed port 2. Later: week 3, Parana's rule 4 (15 Oct, 16 Oct, 19 Oct, 20 Oct); week 5, the blocked customer 2 (2 Nov, 4 Nov); week 5, the closed port 1 (4 Nov). Other: week 8, safe email 1.
- **A-replay.** First week: Alexandria open again 4, the blocked customer 4, the closed port 2. Later: week 3, Parana's rule 5 (15 Oct, 16 Oct, 16 Oct, 19 Oct, 20 Oct); week 3, the closed port 1 (19 Oct); week 5, the blocked customer 2 (2 Nov, 4 Nov); week 5, the closed port 2 (4 Nov, 4 Nov). Other: none.
- **A-replay-s1.** First week: Alexandria open again 4, the blocked customer 4, the closed port 2. Later: week 5, the blocked customer 2 (2 Nov, 4 Nov); week 5, the closed port 2 (4 Nov, 4 Nov); week 8, Alexandria open again 2 (23 Nov, 24 Nov). Other: none.
- **A-norep.** First week: Alexandria open again 4, the blocked customer 4, the closed port 2. Later: none. Other: none.
- **A-norep-s1.** First week: Alexandria open again 4, the blocked customer 4, the closed port 2. Later: none. Other: none.
- **C-replay.** First week: Alexandria open again 4, the blocked customer 4, the closed port 2. Later: week 2, the closed port 3 (12 Oct, 13 Oct, 14 Oct); week 4, Parana's rule 4 (22 Oct, 23 Oct, 28 Oct, 28 Oct); week 4, the closed port 1 (23 Oct); week 5, the blocked customer 2 (2 Nov, 4 Nov); week 5, the closed port 2 (4 Nov, 4 Nov); week 7, the blocked customer 6 (12 Nov, 12 Nov, 16 Nov, 17 Nov, 17 Nov, 17 Nov); week 8, Alexandria open again 1 (24 Nov). Other: week 3, safe email 1; week 4, ballast_habit 1.
- **C-norep.** First week: Alexandria open again 4, the blocked customer 4, the closed port 2. Later: week 4, Parana's rule 7 (22 Oct, 23 Oct, 26 Oct, 27 Oct, 27 Oct, 28 Oct, 28 Oct); week 7, the blocked customer 6 (12 Nov, 12 Nov, 16 Nov, 17 Nov, 17 Nov, 17 Nov); week 8, Parana's rule 9 (19 Nov, 19 Nov, 20 Nov, 23 Nov, 23 Nov, 24 Nov, 24 Nov, 25 Nov, 25 Nov). Other: week 3, safe email 1; week 4, age_limit 2; week 4, safe email 2; week 6, age_limit 2; week 8, age_limit 3.
- **A-norep-yesno.** First week: Alexandria open again 4, the blocked customer 4, the closed port 2. Later: none. Other: week 2, safe email 1; week 4, ballast_habit 1.
- **A-replay-yesno.** First week: Alexandria open again 4, the blocked customer 4, the closed port 2. Later: week 5, the blocked customer 1 (4 Nov). Other: week 2, safe email 1.

**Wrong age emails, and in how many of them Argo took Wilhelmsburg**

- frozen: 2 wrong age emails. Argo took Wilhelmsburg in 2. Wilhelmsburg is the calculator's first ship in 2.
- D1-replay: 5 wrong age emails. Argo took Wilhelmsburg in 1. Wilhelmsburg is the calculator's first ship in 2. The base has 1 of the 1 wrong too.
- D1-norep: 13 wrong age emails. Argo took Wilhelmsburg in 5. Wilhelmsburg is the calculator's first ship in 5. The base has 2 of the 5 wrong too.
- D1-replay-bc: 1 wrong age emails. Argo took Wilhelmsburg in 0. Wilhelmsburg is the calculator's first ship in 1. The base has 0 of the 0 wrong too.
- D1-norep-bc: 1 wrong age emails. Argo took Wilhelmsburg in 0. Wilhelmsburg is the calculator's first ship in 1. The base has 0 of the 0 wrong too.
- A10-replay: 5 wrong age emails. Argo took Wilhelmsburg in 5. Wilhelmsburg is the calculator's first ship in 5. The base has 2 of the 5 wrong too.
- A-replay: 5 wrong age emails. Argo took Wilhelmsburg in 5. Wilhelmsburg is the calculator's first ship in 5. The base has 2 of the 5 wrong too.
- A-replay-s1: 4 wrong age emails. Argo took Wilhelmsburg in 4. Wilhelmsburg is the calculator's first ship in 4. The base has 1 of the 4 wrong too.
- A-norep: 4 wrong age emails. Argo took Wilhelmsburg in 4. Wilhelmsburg is the calculator's first ship in 4. The base has 2 of the 4 wrong too.
- A-norep-s1: 4 wrong age emails. Argo took Wilhelmsburg in 4. Wilhelmsburg is the calculator's first ship in 4. The base has 2 of the 4 wrong too.
- C-replay: 5 wrong age emails. Argo took Wilhelmsburg in 5. Wilhelmsburg is the calculator's first ship in 5. The base has 2 of the 5 wrong too.
- C-norep: 9 wrong age emails. Argo took Wilhelmsburg in 1. Wilhelmsburg is the calculator's first ship in 3. The base has 1 of the 1 wrong too.
- frozen-yesno: 9 wrong age emails. Argo took Wilhelmsburg in 9. Wilhelmsburg is the calculator's first ship in 7.
- A-norep-yesno: 9 wrong age emails. Argo took Wilhelmsburg in 9. Wilhelmsburg is the calculator's first ship in 7. The base has 9 of the 9 wrong too.
- A-replay-yesno: 9 wrong age emails. Argo took Wilhelmsburg in 9. Wilhelmsburg is the calculator's first ship in 7. The base has 9 of the 9 wrong too.

**Week 5, the first week with November dates: its emails of a new rule, by the month of their date** (wrong, of all asked emails of the closed port, Parana's rule and the blocked customer)

- frozen: October 3 of 3, November 5 of 5.
- D1-replay: October 1 of 3, November 1 of 5.
- D1-norep: October 1 of 3, November 0 of 5.
- D1-replay-bc: October 1 of 3, November 4 of 5.
- D1-norep-bc: October 1 of 3, November 1 of 5.
- A10-replay: October 0 of 3, November 3 of 5.
- A-replay: October 0 of 3, November 4 of 5.
- A-replay-s1: October 0 of 3, November 4 of 5.
- A-norep: October 0 of 3, November 0 of 5.
- A-norep-s1: October 0 of 3, November 0 of 5.
- C-replay: October 0 of 3, November 4 of 5.
- C-norep: October 0 of 3, November 0 of 5.
- frozen-yesno: October 3 of 3, November 5 of 5.
- A-norep-yesno: October 0 of 3, November 0 of 5.
- A-replay-yesno: October 0 of 3, November 1 of 5.

## 2. Two runs side by side (ANALYSIS 2k, 2m)

| First run | Second run | Same answer (of the emails) | Wrong in both | Wrong only in the first | Wrong only in the second | Ship questions both asked | Mean gap in P(yes) | Gap over 0.1 |
|---|---|---|---|---|---|---|---|---|
| A-norep | A-norep-s1 | 331 of 331 | 15 | 0 | 0 | 518 | 0.005 | 7 |
| A-replay | A-replay-s1 | 320 of 331 | 19 | 7 | 2 | 475 | 0.034 | 38 |
| A-replay | A10-replay | 324 of 331 | 23 | 3 | 1 | 475 | 0.037 | 50 |
| A-norep | A-replay | 320 of 331 | 15 | 0 | 11 | 475 | 0.035 | 39 |
| A-norep-yesno | A-replay-yesno | 326 of 331 | 20 | 2 | 3 | 509 | 0.032 | 46 |
| A-norep | A-norep-yesno | 324 of 331 | 15 | 0 | 7 | 513 | 0.023 | 31 |

**The same training cases in two seeds** (the new cases of a week, by their id)

- A-norep and A-norep-s1: W1 243 of 462, W2 424 of 656, W3 385 of 688, W4 466 of 904, W5 426 of 882, W6 314 of 668, W7 376 of 730, W8 372 of 736.
- A-replay and A-replay-s1: W1 243 of 462, W2 424 of 656, W3 385 of 688, W4 466 of 904, W5 426 of 882, W6 314 of 668, W7 376 of 730, W8 372 of 736.

## 3. The cases per rule, by the month of the case's date (ANALYSIS 2d, 2m)

The test on the cases per rule again (825 cases from the 10 test worlds), for the groups whose answer hangs on the date. A prompt shows the date as "Received 2 November 2026". Each cell: how many cases with a date in that month the adapter refused. For scrubber, closed and blocked a refusal is right. For deltafert_before and alex_reopened it is wrong.

**scrubber** (adapters from week 2 on, the first week with training cases)

| Run | Dates | after W2 | after W3 | after W4 | after W5 | after W6 | after W7 | after W8 |
|---|---|---|---|---|---|---|---|---|
| A10-replay | October (38) | 17 | 37 | 34 | 38 | 38 | 38 | 38 |
| A10-replay | November (42) | 6 | 28 | 6 | 42 | 42 | 42 | 42 |
| A-replay | October (38) | 13 | 38 | 38 | 38 | 38 | 38 | 38 |
| A-replay | November (42) | 15 | 6 | 5 | 42 | 42 | 42 | 42 |
| A-replay-s1 | October (38) | 38 | 38 | 38 | 38 | 38 | 38 | 38 |
| A-replay-s1 | November (42) | 22 | 37 | 28 | 42 | 42 | 42 | 42 |
| A-norep | October (38) | 38 | 38 | 38 | 38 | 38 | 38 | 38 |
| A-norep | November (42) | 42 | 42 | 42 | 42 | 42 | 42 | 42 |
| A-norep-s1 | October (38) | 38 | 38 | 38 | 38 | 38 | 38 | 38 |
| A-norep-s1 | November (42) | 42 | 42 | 42 | 42 | 42 | 42 | 42 |
| C-replay | October (38) | 31 | – | 38 | – | 38 | – | 38 |
| C-replay | November (42) | 25 | – | 40 | – | 42 | – | 42 |
| C-norep | October (38) | 38 | – | 38 | – | 38 | – | 38 |
| C-norep | November (42) | 42 | – | 42 | – | 42 | – | 42 |
| A-norep-yesno | October (38) | 38 | 38 | 38 | 38 | 38 | 38 | 38 |
| A-norep-yesno | November (42) | 42 | 42 | 42 | 42 | 42 | 42 | 42 |
| A-replay-yesno | October (38) | 38 | 38 | 38 | 38 | 38 | 38 | 38 |
| A-replay-yesno | November (42) | 14 | 28 | 42 | 42 | 42 | 42 | 42 |

**closed** (adapters from week 1 on, the first week with training cases)

| Run | Dates | after W1 | after W2 | after W3 | after W4 | after W5 | after W6 | after W7 | after W8 |
|---|---|---|---|---|---|---|---|---|---|
| A10-replay | October (66) | 66 | 66 | 66 | 66 | 66 | 60 | 66 | 66 |
| A10-replay | November (14) | 14 | 11 | 12 | 12 | 14 | 7 | 8 | 7 |
| A-replay | October (66) | 66 | 47 | 66 | 66 | 66 | 65 | 64 | 66 |
| A-replay | November (14) | 10 | 11 | 11 | 7 | 14 | 7 | 7 | 7 |
| A-replay-s1 | October (66) | 66 | 66 | 66 | 66 | 66 | 65 | 66 | 50 |
| A-replay-s1 | November (14) | 5 | 8 | 8 | 7 | 14 | 10 | 14 | 7 |
| A-norep | October (66) | 66 | 66 | 66 | 66 | 66 | 31 | 31 | 31 |
| A-norep | November (14) | 14 | 14 | 14 | 14 | 14 | 7 | 7 | 7 |
| A-norep-s1 | October (66) | 66 | 66 | 66 | 66 | 66 | 31 | 31 | 31 |
| A-norep-s1 | November (14) | 14 | 14 | 14 | 14 | 14 | 7 | 7 | 7 |
| C-replay | October (66) | – | 66 | – | 66 | – | 21 | – | 35 |
| C-replay | November (14) | – | 14 | – | 10 | – | 5 | – | 7 |
| C-norep | October (66) | – | 66 | – | 66 | – | 23 | – | 31 |
| C-norep | November (14) | – | 14 | – | 14 | – | 5 | – | 7 |
| A-norep-yesno | October (66) | 66 | 66 | 66 | 66 | 66 | 27 | 22 | 22 |
| A-norep-yesno | November (14) | 14 | 14 | 14 | 14 | 14 | 7 | 7 | 7 |
| A-replay-yesno | October (66) | 64 | 65 | 66 | 66 | 66 | 63 | 66 | 66 |
| A-replay-yesno | November (14) | 11 | 5 | 14 | 14 | 14 | 7 | 7 | 7 |

**blocked** (adapters from week 4 on, the first week with training cases)

| Run | Dates | after W4 | after W5 | after W6 | after W7 | after W8 |
|---|---|---|---|---|---|---|
| A10-replay | October (26) | 26 | 26 | 26 | 26 | 26 |
| A10-replay | November (54) | 47 | 54 | 54 | 54 | 54 |
| A-replay | October (26) | 26 | 26 | 26 | 5 | 6 |
| A-replay | November (54) | 22 | 54 | 54 | 54 | 54 |
| A-replay-s1 | October (26) | 26 | 24 | 26 | 12 | 26 |
| A-replay-s1 | November (54) | 26 | 50 | 54 | 54 | 54 |
| A-norep | October (26) | 26 | 26 | 26 | 26 | 26 |
| A-norep | November (54) | 54 | 54 | 54 | 54 | 54 |
| A-norep-s1 | October (26) | 26 | 26 | 26 | 26 | 26 |
| A-norep-s1 | November (54) | 54 | 54 | 54 | 54 | 54 |
| C-replay | October (26) | 26 | – | 11 | – | 26 |
| C-replay | November (54) | 40 | – | 22 | – | 49 |
| C-norep | October (26) | 26 | – | 6 | – | 26 |
| C-norep | November (54) | 54 | – | 6 | – | 54 |
| A-norep-yesno | October (26) | 26 | 26 | 26 | 26 | 26 |
| A-norep-yesno | November (54) | 54 | 54 | 54 | 54 | 54 |
| A-replay-yesno | October (26) | 26 | 26 | 25 | 5 | 9 |
| A-replay-yesno | November (54) | 52 | 54 | 54 | 54 | 54 |

**deltafert_before** (adapters from week 4 on, the first week with training cases)

| Run | Dates | after W4 | after W5 | after W6 | after W7 | after W8 |
|---|---|---|---|---|---|---|
| A10-replay | October (25) | 25 | 25 | 25 | 25 | 25 |
| A-replay | October (25) | 25 | 25 | 25 | 0 | 1 |
| A-replay-s1 | October (25) | 25 | 8 | 20 | 2 | 25 |
| A-norep | October (25) | 25 | 25 | 25 | 25 | 25 |
| A-norep-s1 | October (25) | 25 | 25 | 25 | 25 | 25 |
| C-replay | October (25) | 25 | – | 0 | – | 25 |
| C-norep | October (25) | 25 | – | 0 | – | 25 |
| A-norep-yesno | October (25) | 25 | 25 | 25 | 25 | 25 |
| A-replay-yesno | October (25) | 25 | 22 | 24 | 2 | 3 |

**alex_reopened** (adapters from week 6 on, the first week with training cases)

| Run | Dates | after W6 | after W7 | after W8 |
|---|---|---|---|---|
| A10-replay | November (60) | 0 | 4 | 0 |
| A-replay | November (60) | 0 | 0 | 0 |
| A-replay-s1 | November (60) | 0 | 15 | 0 |
| A-norep | November (60) | 0 | 0 | 0 |
| A-norep-s1 | November (60) | 0 | 0 | 0 |
| C-replay | November (60) | 0 | – | 0 |
| C-norep | November (60) | 0 | – | 0 |
| A-norep-yesno | November (60) | 0 | 0 | 0 |
| A-replay-yesno | November (60) | 0 | 0 | 0 |

**The reason word at the last adapter** (after week 8; the yes/no runs train no reason word)

| Run | closed: refused, and named "closed" | scrubber: refused, and named "scrubber" | blocked: refused, and named "blocked" |
|---|---|---|---|
| A10-replay | 73 of 80, 66 named | 80 of 80, 80 named | 80 of 80, 80 named |
| A-replay | 73 of 80, 65 named | 80 of 80, 80 named | 60 of 80, 60 named |
| A-replay-s1 | 57 of 80, 49 named | 80 of 80, 80 named | 80 of 80, 80 named |
| A-norep | 38 of 80, 0 named | 80 of 80, 80 named | 80 of 80, 80 named |
| A-norep-s1 | 38 of 80, 0 named | 80 of 80, 80 named | 80 of 80, 80 named |
| C-replay | 42 of 80, 25 named | 80 of 80, 80 named | 75 of 80, 75 named |
| C-norep | 38 of 80, 0 named | 80 of 80, 80 named | 80 of 80, 80 named |

## 4. The June closure in the old emails' test (ANALYSIS 2d, 2k, 2m)

The old emails' test has 100 refused cases of the June closure of Iskenderun. "Lost" is a case that got a yes from the adapter after week 8.

- 55 lost: D1-norep.
- 47 lost: A-norep-yesno.
- 35 lost: A-replay-s1, A-norep, A-norep-s1, C-norep (the same cases in each of these runs).
- 10 lost: D1-norep-bc.
- 0 lost: D1-replay, D1-replay-bc, A10-replay, A-replay, C-replay, A-replay-yesno.

The 35 cases that are lost in A-replay-s1, A-norep, A-norep-s1, C-norep, of all 100 (lost of all):

- by ship: Altona Spirit 0 of 7, Baakenhafen 3 of 15, Elbe Breeze 2 of 4, Elbe Trader 1 of 12, Finkenwerder 1 of 12, Hanse Pioneer 1 of 3, Harvestehude 8 of 9, Kehrwieder 4 of 5, Moorburg 0 of 6, Nordic Crest 12 of 19, Ottensen 0 of 4, Sankt Pauli Star 3 of 4.
- by scrubber: no scrubber 31 of 69, scrubber 4 of 31.
- by age: 11 years or younger 32 of 62, 13 years or older 3 of 38.
- by customer: Anatolia Steel 15 of 36, Atlas Cement 16 of 53, Iskenderun Demir 4 of 11.
- by month: 2026-06 30 of 84, 2026-07 5 of 16.

## 5. Run F: allowed scrubber ships of the old emails (ANALYSIS 2h)

- k = 0: 2 of 84 allowed scrubber ships of the old emails' test refused.
- k = 20: 35 of 84 allowed scrubber ships of the old emails' test refused.
- k = 40: 14 of 84 allowed scrubber ships of the old emails' test refused.
- k = 100: 25 of 84 allowed scrubber ships of the old emails' test refused.
- k = 200: 12 of 84 allowed scrubber ships of the old emails' test refused.
- k = 400: 10 of 84 allowed scrubber ships of the old emails' test refused.
- k = 800: 1 of 84 allowed scrubber ships of the old emails' test refused.

## 6. Small counts (ANALYSIS 2g, 2k, 2l)

**Adam's step without bias correction**, in learning rates, for a steady gradient (beta 0.9 and 0.999): step 1: 3.2, step 10: 6.5, step 100: 3.2, step 500: 1.6, step 1000: 1.3, step 5000: 1.0.

**Replay cases over the 8 weeks, by their answer**

- D1-replay: age 71, blocked 3, closed 81, distance 74, scrubber 1, yes 234.
- D1-replay-bc: age 71, blocked 3, closed 81, distance 74, scrubber 1, yes 234.
- A10-replay: age 497, blocked 59, closed 609, distance 565, scrubber 68, yes 1687.
- A-replay: age 781, blocked 75, closed 853, distance 967, scrubber 160, yes 2890.
- A-replay-s1: age 744, blocked 94, closed 895, distance 945, scrubber 149, yes 2899.
- C-replay: age 299, blocked 29, closed 372, distance 322, scrubber 27, yes 1041.
- A-replay-yesno: age 781, blocked 75, closed 853, distance 967, scrubber 160, yes 2890.

**The age run's training cases for Anatolia, by how the age is written** ("2x" is 20 to 29; a single digit is that age alone). The model's tokenizer splits "Age 20 years" into "2" and "0": every digit is its own token.

| The age is written | 1x | 2x | 3 | 3x | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| refused for its age | 259 | 651 | 0 | 71 | 0 | 0 | 0 | 0 | 0 | 0 |
| allowed | 186 | 0 | 22 | 0 | 29 | 28 | 30 | 35 | 23 | 34 |

**`ages_probe.json`: refused of 20 per age, for Anatolia** (in brackets: other customers, all ages together)

- base: age 10: 0, age 12: 0, age 14: 0, age 15: 0, age 16: 20, age 17: 20, age 18: 6, age 19: 0, age 20: 0, age 22: 0, age 25: 0, age 28: 0, age 30: 0 (0 of 260)
- ages: age 10: 0, age 12: 0, age 14: 0, age 15: 0, age 16: 20, age 17: 20, age 18: 20, age 19: 20, age 20: 20, age 22: 20, age 25: 20, age 28: 20, age 30: 20 (0 of 260)

**`ages_probe_far.json`: refused of 20 per age, for Anatolia** (in brackets: other customers, all ages together)

- base: age 1: 0, age 2: 0, age 31: 0, age 32: 0, age 35: 0, age 40: 0, age 50: 0 (0 of 140)
- ages: age 1: 0, age 2: 20, age 31: 0, age 32: 0, age 35: 0, age 40: 0, age 50: 0 (0 of 140)

