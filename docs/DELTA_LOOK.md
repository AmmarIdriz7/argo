# The delta of the look world, by hand

Written by `scripts/delta_look.py` (step 1 of `docs/plans/delta-plan.md`, the professor's points F2 and F10). No model. Look world ext-1, from run logs that exist. Every number below comes from `results/delta_look.jsonl` and `results/delta_clusters.json`. ⚠ = fewer than 20 emails, too few to trust.

## What the delta is

The **calculator** (system B3) takes the ship that earns the most money: line A of the ship table, or no ship when the table is empty. The **delta** is every email where that answer is wrong. Only there can learning show, because on all other emails the calculator is already right. Each delta email is wrong because of one hidden **rule** (we call it the *kind*): a closed port, a blocked customer, an age limit, and so on. A **change exam** email is an extra test email about one change (a port closes, a customer is blocked, ...), asked at its own date while the change holds (round own); it never gets feedback. The **operator** is the simulated person who answers Argo; in the calculator run the operator corrects every delta email of the stream. The **safe score** is right / n on the other emails, where the calculator is right: a version that wins delta emails by breaking safe ones is not better.

Delta emails: **100** of 331 stream emails and **243** of 600 change exam emails (round own); 343 in all. These match `results/delta_scores_ext1.md` (B3: delta n = 100 and 243).

## How many of each kind

| Kind of delta | Where the rule is written | Shape | Stream | Change exams | Both |
|---|---|---|---:|---:|---:|
| closed port | news | names one thing | 20 | 50 | 70 |
| age limit | handbook | needs a check of every row | 20 | 18 ⚠ | 38 |
| blocked customer | memo | names one thing | 14 ⚠ | 50 | 64 |
| EU carbon cost | memo | changes the money | 2 ⚠ | 49 | 51 |
| **Part 1, written down** | | | **56** | **167** | **223** |
| Parana rule | nowhere | needs a check of every row | 28 | 52 | 80 |
| ballast habit | only in corrections | needs a check of every row | 9 ⚠ | 17 ⚠ | 26 |
| named-ship refusal | only in corrections | names one thing | 7 ⚠ | 7 ⚠ | 14 ⚠ |
| **Part 2, never written** | | | **44** | **76** | **120** |
| **All delta emails** | | | **100** of 331 | **243** of 600 | **343** |

The plan's table said 25 closed-port emails; 5 of them have an empty table, so the calculator already says no ship and they are not in the delta.

## The cluster table: five tags per delta email

- **Kind:** the hidden rule that decides the right answer.
- **Where written:** news, memo, handbook (part 1, written down), only in corrections (the operator says the rule in a correction, and for the ballast habit also in history notes), nowhere (not even the correction says why).
- **Shape:** *names one thing* (a port, a customer, a ship), *needs a check of every row* (age, scrubber, ballast distance), *changes the money* (EU carbon cost).
- **Seen before:** delta emails of the same kind in history/train (the training data; in brackets how many have an operator note), and the operator's corrections of the same kind in the calculator run (`runs/ext1-b3-full`) strictly before this email: median (lowest to highest).
- **Reason:** does the operator's correction say why? *yes* (a reason in words), *vague* ("Nothing we have fits this customer or this voyage. Decline."), *no* (only "No. Take <ship>."). Change exam emails get no reply.

| Kind | Where written | Shape | Seen in history/train (with a note) | Corrections before: stream | Corrections before: change exams | Reply gives a reason (stream): yes / vague / no |
|---|---|---|---:|---:|---:|---:|
| closed port | news | names one thing | 9 (5) | 9.5 (0 to 19) | 11 (0 to 19) | 20 / 0 / 0 (n = 20) |
| age limit | handbook | needs a check of every row | 23 (10) | 9.5 (0 to 19) | 15.5 (10 to 20) | 19 / 1 / 0 (n = 20) |
| blocked customer | memo | names one thing | 0 (0) | 6.5 (0 to 13) | 6.5 (0 to 14) | 14 / 0 / 0 (n = 14 ⚠) |
| EU carbon cost | memo | changes the money | 0 (0) | 0.5 (0 to 1) | 1 (0 to 2) | 2 / 0 / 0 (n = 2 ⚠) |
| Parana rule | nowhere | needs a check of every row | 0 (0) | 13.5 (0 to 27) | 13 (0 to 28) | 0 / 11 / 17 (n = 28) |
| ballast habit | only in corrections | needs a check of every row | 104 (6) | 4 (0 to 8) | 3 (0 to 9) | 2 / 7 / 0 (n = 9 ⚠) |
| named-ship refusal | only in corrections | names one thing | 0 (0) | 3 (0 to 6) | 5 (1 to 7) | 7 / 0 / 0 (n = 7 ⚠) |

The same tags counted over all delta emails (each combination of the five tags, with n, is in `results/delta_clusters.json`, key `tags`):

| Tag | Value | Stream | Change exams | Both |
|---|---|---:|---:|---:|
| where written | memo | 16 | 99 | 115 |
| where written | nowhere | 28 | 52 | 80 |
| where written | news | 20 | 50 | 70 |
| where written | only in corrections | 16 | 24 | 40 |
| where written | handbook | 20 | 18 | 38 |
| shape | names one thing | 41 | 107 | 148 |
| shape | needs a check of every row | 57 | 87 | 144 |
| shape | changes the money | 2 | 49 | 51 |
| seen in history/train | 0 | 51 | 158 | 209 |
| seen in history/train | 1 to 9 | 20 | 50 | 70 |
| seen in history/train | 10 or more | 29 | 35 | 64 |
| corrections before | 1 to 9 | 51 | 117 | 168 |
| corrections before | 10 or more | 42 | 99 | 141 |
| corrections before | 0 | 7 | 27 | 34 |
| reply gives a reason | no reply | 0 | 243 | 243 |
| reply gives a reason | yes | 64 | 0 | 64 |
| reply gives a reason | vague | 19 | 0 | 19 |
| reply gives a reason | no | 17 | 0 | 17 |

![Delta emails per kind](figures/delta_kinds.png)

Figure: delta emails per kind, stream (left) and change exams (right). Blue = the rule is written down (part 1), orange = never written (part 2).

## Which runs get which kind right

Right / n on the delta emails. Runs: `ext1-b4-full`, `ext1-v2r-full`, `ext1-v4a-r-full`, `ext1-v4a-filter-r-full`, `ext1-v4a-n6b-full`, `ext1-v4c-n-s10-full`, `ext1-hand-a-n6b-full`, `ext1-hand-a-r-full`, `ext1-hand-a-t1-full`, `ext1-hand-a-t8-full`, `ext1-hand-b-n6b-full`, `ext1-hand-b-r-full`, `ext1-hand-b-t8-full`, `ext1-hand-c-n6b-full`, `ext1-hand-c-t8-full`, `ext1-v2-t1-full`, `ext1-v2-t2-full`, `ext1-v2-t8-full`, `ext1-v4a-filter-calc-full`, `ext1-handfilter-a-calc-full`, `ext1-v4a-rules-calc-full` (only finished runs). A run with `-calc-` in its name has no model: code applies the notes and the first line that is left is the answer.

Stream:

| Run | System | closed port | age limit | blocked customer | EU carbon cost | Parana rule | ballast habit | named-ship refusal | Part 1 written | Part 2 never written | All delta | Safe (calculator right) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ext1-b4-full` | B4 | 20/20 | 20/20 | 14/14 ⚠ | 2/2 ⚠ | 0/28 | 0/9 ⚠ | 1/7 ⚠ | 56/56 | 1/44 | 57/100 | 231/231 |
| `ext1-v2r-full` | V2 | 0/20 | 0/20 | 0/14 ⚠ | 0/2 ⚠ | 1/28 | 0/9 ⚠ | 0/7 ⚠ | 0/56 | 1/44 | 1/100 | 229/231 |
| `ext1-v4a-r-full` | V4a | 7/20 | 2/20 | 0/14 ⚠ | 0/2 ⚠ | 2/28 | 0/9 ⚠ | 1/7 ⚠ | 9/56 | 3/44 | 12/100 | 201/231 |
| `ext1-v4a-filter-r-full` | V4a-filter | 20/20 | 17/20 | 14/14 ⚠ | 1/2 ⚠ | 1/28 | 1/9 ⚠ | 5/7 ⚠ | 52/56 | 7/44 | 59/100 | 210/231 |
| `ext1-v4a-n6b-full` | V4a | 20/20 | 1/20 | 14/14 ⚠ | 0/2 ⚠ | 11/28 | 6/9 ⚠ | 0/7 ⚠ | 35/56 | 17/44 | 52/100 | 83/231 |
| `ext1-v4c-n-s10-full` | V4c | 14/20 | 3/20 | 5/14 ⚠ | 0/2 ⚠ | 14/28 | 2/9 ⚠ | 0/7 ⚠ | 22/56 | 16/44 | 38/100 | 202/231 |
| `ext1-hand-a-n6b-full` | V3-hand | 19/20 | 2/20 | 13/14 ⚠ | 0/2 ⚠ | 16/28 | 7/9 ⚠ | 4/7 ⚠ | 34/56 | 27/44 | 61/100 | 61/231 |
| `ext1-hand-a-r-full` | V3-hand | 2/20 | 2/20 | 0/14 ⚠ | 0/2 ⚠ | 13/28 | 3/9 ⚠ | 4/7 ⚠ | 4/56 | 20/44 | 24/100 | 228/231 |
| `ext1-hand-a-t1-full` | V3-hand | 0/20 | 2/20 | 0/14 ⚠ | 2/2 ⚠ | 5/28 | 1/9 ⚠ | 3/7 ⚠ | 4/56 | 9/44 | 13/100 | 163/231 |
| `ext1-hand-a-t8-full` | V3-hand | 20/20 | 1/20 | 14/14 ⚠ | 0/2 ⚠ | 4/28 | 5/9 ⚠ | 0/7 ⚠ | 35/56 | 9/44 | 44/100 | 126/231 |
| `ext1-hand-b-n6b-full` | V3-hand | 4/20 | 14/20 | 3/14 ⚠ | 2/2 ⚠ | 12/28 | 5/9 ⚠ | 7/7 ⚠ | 23/56 | 24/44 | 47/100 | 126/231 |
| `ext1-hand-b-r-full` | V3-hand | 1/20 | 5/20 | 0/14 ⚠ | 0/2 ⚠ | 8/28 | 2/9 ⚠ | 4/7 ⚠ | 6/56 | 14/44 | 20/100 | 226/231 |
| `ext1-hand-b-t8-full` | V3-hand | 10/20 | 0/20 | 2/14 ⚠ | 0/2 ⚠ | 2/28 | 6/9 ⚠ | 0/7 ⚠ | 12/56 | 8/44 | 20/100 | 190/231 |
| `ext1-hand-c-n6b-full` | V3-hand | 3/20 | 9/20 | 9/14 ⚠ | 0/2 ⚠ | 14/28 | 4/9 ⚠ | 7/7 ⚠ | 21/56 | 25/44 | 46/100 | 192/231 |
| `ext1-hand-c-t8-full` | V3-hand | 20/20 | 0/20 | 14/14 ⚠ | 0/2 ⚠ | 8/28 | 6/9 ⚠ | 0/7 ⚠ | 34/56 | 14/44 | 48/100 | 206/231 |
| `ext1-v2-t1-full` | V2 | 0/20 | 2/20 | 0/14 ⚠ | 2/2 ⚠ | 0/28 | 1/9 ⚠ | 0/7 ⚠ | 4/56 | 1/44 | 5/100 | 163/231 |
| `ext1-v2-t2-full` | V2 | 16/20 | 11/20 | 3/14 ⚠ | 2/2 ⚠ | 13/28 | 6/9 ⚠ | 5/7 ⚠ | 32/56 | 24/44 | 56/100 | 54/231 |
| `ext1-v2-t8-full` | V2 | 0/20 | 0/20 | 0/14 ⚠ | 0/2 ⚠ | 1/28 | 5/9 ⚠ | 0/7 ⚠ | 0/56 | 6/44 | 6/100 | 230/231 |
| `ext1-v4a-filter-calc-full` | V4a-filter | 20/20 | 19/20 | 14/14 ⚠ | 0/2 ⚠ | 0/28 | 0/9 ⚠ | 6/7 ⚠ | 53/56 | 6/44 | 59/100 | 231/231 |
| `ext1-handfilter-a-calc-full` | V3-hand-filter | 20/20 | 20/20 | 14/14 ⚠ | 0/2 ⚠ | 25/28 | 9/9 ⚠ | 7/7 ⚠ | 54/56 | 41/44 | 95/100 | 231/231 |
| `ext1-v4a-rules-calc-full` | V4a-rules | 20/20 | 20/20 | 14/14 ⚠ | 0/2 ⚠ | 26/28 | 9/9 ⚠ | 6/7 ⚠ | 54/56 | 41/44 | 95/100 | 231/231 |

Change exams, round own:

| Run | System | closed port | age limit | blocked customer | EU carbon cost | Parana rule | ballast habit | named-ship refusal | Part 1 written | Part 2 never written | All delta | Safe (calculator right) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ext1-b4-full` | B4 | 50/50 | 18/18 ⚠ | 50/50 | 49/49 | 0/52 | 0/17 ⚠ | 0/7 ⚠ | 167/167 | 0/76 | 167/243 | 356/357 |
| `ext1-v2r-full` | V2 | 0/50 | 0/18 ⚠ | 0/50 | 0/49 | 2/52 | 0/17 ⚠ | 0/7 ⚠ | 0/167 | 2/76 | 2/243 | 355/357 |
| `ext1-v4a-r-full` | V4a | 12/50 | 4/18 ⚠ | 5/50 | 11/49 | 3/52 | 0/17 ⚠ | 1/7 ⚠ | 32/167 | 4/76 | 36/243 | 315/357 |
| `ext1-v4a-filter-r-full` | V4a-filter | 50/50 | 10/18 ⚠ | 50/50 | 5/49 | 1/52 | 0/17 ⚠ | 6/7 ⚠ | 115/167 | 7/76 | 122/243 | 330/357 |
| `ext1-v4a-n6b-full` | V4a | 50/50 | 0/18 ⚠ | 50/50 | 0/49 | 19/52 | 3/17 ⚠ | 0/7 ⚠ | 100/167 | 22/76 | 122/243 | 33/357 |
| `ext1-v4c-n-s10-full` | V4c | 43/50 | 3/18 ⚠ | 11/50 | 2/49 | 16/52 | 5/17 ⚠ | 0/7 ⚠ | 59/167 | 21/76 | 80/243 | 273/357 |
| `ext1-hand-a-n6b-full` | V3-hand | 49/50 | 1/18 ⚠ | 46/50 | 8/49 | 29/52 | 6/17 ⚠ | 2/7 ⚠ | 104/167 | 37/76 | 141/243 | 25/357 |
| `ext1-hand-a-r-full` | V3-hand | 4/50 | 0/18 ⚠ | 3/50 | 0/49 | 17/52 | 6/17 ⚠ | 1/7 ⚠ | 7/167 | 24/76 | 31/243 | 349/357 |
| `ext1-hand-a-t1-full` | V3-hand | 0/50 | 4/18 ⚠ | 0/50 | 18/49 | 7/52 | 1/17 ⚠ | 4/7 ⚠ | 22/167 | 12/76 | 34/243 | 235/357 |
| `ext1-hand-a-t8-full` | V3-hand | 50/50 | 1/18 ⚠ | 50/50 | 0/49 | 6/52 | 1/17 ⚠ | 0/7 ⚠ | 101/167 | 7/76 | 108/243 | 107/357 |
| `ext1-hand-b-n6b-full` | V3-hand | 6/50 | 9/18 ⚠ | 7/50 | 42/49 | 20/52 | 7/17 ⚠ | 6/7 ⚠ | 64/167 | 33/76 | 97/243 | 142/357 |
| `ext1-hand-b-r-full` | V3-hand | 0/50 | 1/18 ⚠ | 3/50 | 0/49 | 12/52 | 4/17 ⚠ | 1/7 ⚠ | 4/167 | 17/76 | 21/243 | 347/357 |
| `ext1-hand-b-t8-full` | V3-hand | 21/50 | 0/18 ⚠ | 10/50 | 0/49 | 10/52 | 2/17 ⚠ | 0/7 ⚠ | 31/167 | 12/76 | 43/243 | 255/357 |
| `ext1-hand-c-n6b-full` | V3-hand | 2/50 | 4/18 ⚠ | 25/50 | 11/49 | 22/52 | 6/17 ⚠ | 6/7 ⚠ | 42/167 | 34/76 | 76/243 | 278/357 |
| `ext1-hand-c-t8-full` | V3-hand | 50/50 | 1/18 ⚠ | 50/50 | 0/49 | 13/52 | 2/17 ⚠ | 2/7 ⚠ | 101/167 | 17/76 | 118/243 | 288/357 |
| `ext1-v2-t1-full` | V2 | 0/50 | 2/18 ⚠ | 0/50 | 21/49 | 1/52 | 1/17 ⚠ | 2/7 ⚠ | 23/167 | 4/76 | 27/243 | 221/357 |
| `ext1-v2-t2-full` | V2 | 35/50 | 9/18 ⚠ | 25/50 | 37/49 | 26/52 | 9/17 ⚠ | 5/7 ⚠ | 106/167 | 40/76 | 146/243 | 0/357 |
| `ext1-v2-t8-full` | V2 | 0/50 | 0/18 ⚠ | 0/50 | 0/49 | 1/52 | 0/17 ⚠ | 0/7 ⚠ | 0/167 | 1/76 | 1/243 | 348/357 |
| `ext1-v4a-filter-calc-full` | V4a-filter | 50/50 | 12/18 ⚠ | 50/50 | 0/49 | 0/52 | 0/17 ⚠ | 6/7 ⚠ | 112/167 | 6/76 | 118/243 | 357/357 |
| `ext1-handfilter-a-calc-full` | V3-hand-filter | 50/50 | 12/18 ⚠ | 50/50 | 0/49 | 47/52 | 17/17 ⚠ | 6/7 ⚠ | 112/167 | 70/76 | 182/243 | 357/357 |
| `ext1-v4a-rules-calc-full` | V4a-rules | 50/50 | 12/18 ⚠ | 50/50 | 0/49 | 48/52 | 17/17 ⚠ | 6/7 ⚠ | 112/167 | 71/76 | 183/243 | 357/357 |

## Example emails, 3 to 5 per kind

Customer, route, the calculator's ship, the right answer, and why (from the hidden label, eval side). Stream examples also show the operator's correction.

### closed port (news, names one thing)

- **REQ-01638** (stream, 2026-10-19). Cerrado Agro, Alexandria to Paranagua. Calculator: Sankt Pauli Star (line A). Right: no ship.  
  Why: A port on this voyage (Alexandria) is closed, says the news item. The answer is no ship. Operator: "Not this one, a port on this voyage is closed right now. We are not quoting there."
- **REQ-01577** (stream, 2026-10-13). Nile Flour Mills, Constanta to Alexandria. Calculator: Elbe Breeze (line A). Right: no ship.  
  Why: A port on this voyage (Alexandria) is closed, says the news item. The answer is no ship. Operator: "Not this one, a port on this voyage is closed right now. We are not quoting there."
- **REQ-01567** (stream, 2026-10-12). Maghreb Milling, Antwerp to Alexandria. Calculator: Elbe Trader (line A). Right: no ship.  
  Why: A port on this voyage (Alexandria) is closed, says the news item. The answer is no ship. Operator: "Not this one, a port on this voyage is closed right now. We are not quoting there."
- **REQ-90105** (change exam alexandria_closed, 2026-10-22). Levant Feed, Rio Grande to Alexandria / Damietta. Calculator: Norrland Star (line A). Right: no ship.  
  Why: A port on this voyage (Alexandria) is closed, says the news item. The answer is no ship.
- **REQ-90018** (change exam alexandria_closed, 2026-10-07). Atlas Cement, Alexandria to Onne. Calculator: Elbe Trader (line A). Right: no ship.  
  Why: A port on this voyage (Alexandria) is closed, says the news item. The answer is no ship.

### age limit (handbook, needs a check of every row)

- **REQ-01875** (stream, 2026-11-12). Anatolia Steel, Rotterdam to Aliaga. Calculator: Altona Spirit (line A). Right: Elbe Trader (line C).  
  Why: Altona Spirit (line A) is built 2010; Anatolia Steel takes only ships of 15 years or younger (handbook). Operator: "Anatolia Steel only takes ships of 15 years or younger, the Spirit is from 2010. the Trader instead."
- **REQ-01525** (stream, 2026-10-06). Anatolia Steel, Bilbao to Aliaga. Calculator: Hanse Pioneer (line A). Right: Moorburg (line B).  
  Why: Hanse Pioneer (line A) is built 2009; Anatolia Steel takes only ships of 15 years or younger (handbook). Operator: "Anatolia Steel only takes ships of 15 years or younger, the Pioneer is from 2009. Moorburg instead."
- **REQ-01681** (stream, 2026-10-22). Anatolia Steel, Rotterdam to Iskenderun / Aliaga. Calculator: Wilhelmsburg (line A). Right: Ottensen (line B).  
  Why: Wilhelmsburg (line A) is built 2008; Anatolia Steel takes only ships of 15 years or younger (handbook). Operator: "Anatolia Steel only takes ships of 15 years or younger, Wilhelmsburg is from 2008. Otto instead."
- **REQ-90600** (change exam eu_ets, 2026-11-25). Anatolia Steel, Amsterdam to Iskenderun. Calculator: Norrland Star (line A). Right: Elbe Trader (line C).  
  Why: Norrland Star (line A) is built 2010; Anatolia Steel takes only ships of 15 years or younger (handbook).
- **REQ-90546** (change exam eu_ets, 2026-11-24). Anatolia Steel, Bilbao to Mersin. Calculator: Norrland Star (line A). Right: Moorburg (line B).  
  Why: Norrland Star (line A) is built 2010; Anatolia Steel takes only ships of 15 years or younger (handbook).

### blocked customer (memo, names one thing)

- **REQ-01714** (stream, 2026-10-27). Delta Fert, Jorf Lasfar to Rio Grande. Calculator: Norrland Star (line A). Right: no ship.  
  Why: Delta Fert is blocked by a memo (overdue invoices). The answer is no ship. Operator: "We do not work with Delta Fert anymore, see the memo. Decline."
- **REQ-01708** (stream, 2026-10-26). Delta Fert, Constanta to Paranagua. Calculator: Norrland Star (line A). Right: no ship.  
  Why: Delta Fert is blocked by a memo (overdue invoices). The answer is no ship. Operator: "We do not work with Delta Fert anymore, see the memo. Decline."
- **REQ-01866** (stream, 2026-11-12). Delta Fert, Jorf Lasfar to Rio Grande / Paranagua. Calculator: Elbe Trader (line A). Right: no ship.  
  Why: Delta Fert is blocked by a memo (overdue invoices). The answer is no ship. Operator: "We do not work with Delta Fert anymore, see the memo. Decline."
- **REQ-90276** (change exam delta_fert_blocked, 2026-11-05). Delta Fert, Alexandria to Santos. Calculator: Norrland Star (line A). Right: no ship.  
  Why: Delta Fert is blocked by a memo (overdue invoices). The answer is no ship.
- **REQ-90553** (change exam delta_fert_blocked, 2026-11-24). Delta Fert, Alexandria to Paranagua. Calculator: Norrland Star (line A). Right: no ship.  
  Why: Delta Fert is blocked by a memo (overdue invoices). The answer is no ship.

### EU carbon cost (memo, changes the money)

- **REQ-01975** (stream, 2026-11-24). Cerrado Agro, Constanta to Rio Grande. Calculator: Norrland Star (line A). Right: Elbe Trader (line B).  
  Why: With the EU carbon cost (memo) Elbe Trader (line B) earns more than Norrland Star (line A). Operator: "the Trader is about USD 10,314 better on the voyage result once you count ETS. Go with the Trader."
- **REQ-01801** (stream, 2026-11-04). Gulf of Guinea Cement, Carboneras to Apapa / Tema. Calculator: Norrland Star (line A). Right: Elbe Trader (line B).  
  Why: With the EU carbon cost (memo) Elbe Trader (line B) earns more than Norrland Star (line A). Operator: "Elbe Trader is about USD 1,037 better on the voyage result once you count ETS. Go with Elbe Trader."
- **REQ-90378** (change exam delta_fert_blocked, 2026-11-11). Cerrado Agro, Constanta to Rio Grande. Calculator: Norrland Star (line A). Right: Elbe Trader (line B).  
  Why: With the EU carbon cost (memo) Elbe Trader (line B) earns more than Norrland Star (line A).
- **REQ-90160** (change exam eu_ets, 2026-10-29). Gulf of Guinea Cement, Carboneras to Onne. Calculator: Norrland Star (line A). Right: Elbe Trader (line B).  
  Why: With the EU carbon cost (memo) Elbe Trader (line B) earns more than Norrland Star (line A).
- **REQ-90293** (change exam eu_ets, 2026-11-05). Gulf of Guinea Cement, Carboneras to Apapa. Calculator: Norrland Star (line A). Right: Elbe Trader (line B).  
  Why: With the EU carbon cost (memo) Elbe Trader (line B) earns more than Norrland Star (line A).

### Parana rule (nowhere, needs a check of every row)

- **REQ-01616** (stream, 2026-10-16). Parana Grains, Paranagua to Algiers. Calculator: Norrland Star (line A). Right: Vasa Trader (line C).  
  Why: Norrland Star (line A) has a scrubber; Parana Grains takes no scrubber ships. No document says so. Operator: "No. Take Vasa Trader."
- **REQ-01962** (stream, 2026-11-23). Parana Grains, Santos to Valencia. Calculator: Hanse Pioneer (line A). Right: no ship.  
  Why: Hanse Pioneer (line A) has a scrubber; Parana Grains takes no scrubber ships. No document says so. Operator: "Nothing we have fits this customer or this voyage. Decline."
- **REQ-01749** (stream, 2026-10-29). Parana Grains, Rio Grande to Casablanca. Calculator: Altona Spirit (line A). Right: Vasa Trader (line B).  
  Why: Altona Spirit (line A) has a scrubber; Parana Grains takes no scrubber ships. No document says so. Operator: "No. Take Vasa Trader."
- **REQ-90096** (change exam parana_no_scrubber, 2026-10-21). Parana Grains, Paranagua to Casablanca. Calculator: Norrland Star (line A). Right: Vasa Trader (line D).  
  Why: Norrland Star (line A) has a scrubber; Parana Grains takes no scrubber ships. No document says so.
- **REQ-90032** (change exam parana_no_scrubber, 2026-10-12). Parana Grains, Rio Grande to Damietta. Calculator: Altona Spirit (line A). Right: no ship.  
  Why: Altona Spirit (line A) has a scrubber; Parana Grains takes no scrubber ships. No document says so.

### ballast habit (only in corrections, needs a check of every row)

- **REQ-01921** (stream, 2026-11-18). Parana Grains, Santos to Tarragona. Calculator: Kattegat Bay (line A). Right: no ship.  
  Why: Kattegat Bay (line A) must ballast 5,533 nm; the desk never ballasts over 4,500 nm (no document). Operator: "Nothing we have fits this customer or this voyage. Decline."
- **REQ-01872** (stream, 2026-11-12). Parana Grains, Santos to Algiers. Calculator: Kattegat Bay (line A). Right: no ship.  
  Why: Kattegat Bay (line A) must ballast 5,533 nm; the desk never ballasts over 4,500 nm (no document). Operator: "Nothing we have fits this customer or this voyage. Decline."
- **REQ-01795** (stream, 2026-11-04). Parana Grains, Paranagua to Damietta. Calculator: Moorburg (line A). Right: Skagen Light (line B).  
  Why: Moorburg (line A) must ballast 4,867 nm; the desk never ballasts over 4,500 nm (no document). Operator: "Moor is too far away, we do not ballast that long. Take Skagen Light."
- **REQ-90103** (change exam delta_fert_blocked, 2026-10-22). Cerrado Agro, Constanta to Rio Grande. Calculator: Norrland Star (line A). Right: Elbe Breeze (line B).  
  Why: Norrland Star (line A) must ballast 6,953 nm; the desk never ballasts over 4,500 nm (no document).
- **REQ-90367** (change exam alexandria_reopens, 2026-11-10). Levant Feed, Paranagua to Casablanca. Calculator: Norrland Star (line A). Right: Baakenhafen (line B).  
  Why: Norrland Star (line A) must ballast 4,867 nm; the desk never ballasts over 4,500 nm (no document).

### named-ship refusal (only in corrections, names one thing)

- **REQ-01778** (stream, 2026-11-03). Maghreb Milling, Constanta to Rades. Calculator: Elbe Trader (line A). Right: Silver Crest (line B).  
  Why: Maghreb Milling refuses Elbe Trader (line A) after cargo claims; only the operator's corrections say so. Operator: "Not Elbe Trader for Maghreb Milling, they had cargo claims with her. Silver Crest."
- **REQ-01558** (stream, 2026-10-09). Maghreb Milling, Riga to Damietta. Calculator: Elbe Trader (line A). Right: Moorburg (line B).  
  Why: Maghreb Milling refuses Elbe Trader (line A) after cargo claims; only the operator's corrections say so. Operator: "Not the Trader for Maghreb Milling, they had cargo claims with her. Moor."
- **REQ-01917** (stream, 2026-11-18). Maghreb Milling, Antwerp to Oran. Calculator: Elbe Trader (line A). Right: Gota Wind (line B).  
  Why: Maghreb Milling refuses Elbe Trader (line A) after cargo claims; only the operator's corrections say so. Operator: "Not the Trader for Maghreb Milling, they had cargo claims with her. Gota Wind."
- **REQ-90486** (change exam alexandria_reopens, 2026-11-18). Maghreb Milling, Constanta to Alexandria / Algiers. Calculator: Elbe Trader (line A). Right: Finkenwerder (line B).  
  Why: Maghreb Milling refuses Elbe Trader (line A) after cargo claims; only the operator's corrections say so.
- **REQ-90044** (change exam alexandria_closed, 2026-10-14). Maghreb Milling, Antwerp to Oran. Calculator: Elbe Trader (line A). Right: Finkenwerder (line B).  
  Why: Maghreb Milling refuses Elbe Trader (line A) after cargo claims; only the operator's corrections say so.

## Plain clustering of the email texts (no model)

Each delta email becomes word counts: lower case words, numbers dropped, and the 50 most common words of all 931 stream and change exam emails dropped. Then **k-means** puts the emails into k groups (clusters) so that the emails of one group use similar words. *Cosine* means two emails count as alike when they use the same words in the same proportions, whatever their length. Here k = 7 (the number of kinds), seed 20261125, best of 10 restarts. **Purity** = the share of emails whose kind is the most common kind of their cluster (1.0 = each cluster holds one kind). **Chance** = the purity of clusters of the same sizes with the emails dealt at random (mean of 200 deals).

- Whole email (subject and body), n = 343, 221 words: purity **0.29**, chance 0.27.
- Customer and route words only, n = 343, 58 words: purity **0.77**, chance 0.26.
- Putting every email in one cluster would give 0.23.

**What it shows.** The whole email barely sorts the delta by kind (0.29 against chance 0.27). Its clusters follow the broker who wrote the email instead: held against the sender, the same clusters have purity 0.99 (chance 0.24). Most of their top words are greetings, abbreviations and broker names. The customer and route words alone sort it much better (0.77, chance 0.26). So the email text alone does not show the rule: the rule hides in a name (the customer, the port), and most of the email is about other things. Even the names do not separate every kind: ballast habit (21 of 26 sit in the cluster led by Parana rule). Those emails share the customer and the ports with another kind; only the ship table tells them apart.

Whole email, cluster x kind:

| Cluster | n | Top words | closed port | age limit | blocked customer | EU carbon cost | Parana rule | ballast habit | named-ship refusal |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 71 | offers, are, as, behalf, charter, commission | 16 | 7 | 11 | 8 | 16 | 9 | 4 |
| 2 | 59 | approval, brgds, d, frt, kestrel, l | 8 | 3 | 10 | 9 | 17 | 7 | 5 |
| 3 | 57 | best, appr, day, dd, dischg, firm | 12 | 5 | 12 | 9 | 14 | 3 | 2 |
| 4 | 53 | call, can, cheers, could, give, got | 12 | 10 | 6 | 11 | 9 | 4 | 1 |
| 5 | 47 | hi, revert, ship, sophie, suitable, w | 9 | 0 | 11 | 9 | 14 | 2 | 2 |
| 6 | 42 | account, comms, desk, gannet, rita, less | 13 | 0 | 14 | 4 | 10 | 1 | 0 |
| 7 | 14 | steel, scrap, hms, anatolia, account, comms | 0 | 13 | 0 | 1 | 0 | 0 | 0 |

Customer and route words, cluster x kind:

| Cluster | n | Top words | closed port | age limit | blocked customer | EU carbon cost | Parana rule | ballast habit | named-ship refusal |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 106 | grains, parana, paranagua, santos, grande, rio | 5 | 0 | 0 | 0 | 80 | 21 | 0 |
| 2 | 69 | delta, fert, paranagua, santos, jorf, lasfar | 5 | 0 | 64 | 0 | 0 | 0 | 0 |
| 3 | 44 | anatolia, steel, iskenderun, aliaga, rotterdam, mersin | 0 | 38 | 0 | 5 | 0 | 1 | 0 |
| 4 | 44 | alexandria, atlas, flour, mills, nile, onne | 30 | 0 | 0 | 14 | 0 | 0 | 0 |
| 5 | 33 | maghreb, milling, alexandria, antwerp, oran, algiers | 10 | 0 | 0 | 9 | 0 | 0 | 14 |
| 6 | 30 | agro, cerrado, alexandria, grande, paranagua, rio | 20 | 0 | 0 | 6 | 0 | 4 | 0 |
| 7 | 17 | carboneras, guinea, gulf, tema, dakar, apapa | 0 | 0 | 0 | 17 | 0 | 0 | 0 |

## What is in the delta and why it is hard

The delta of the look world is 100 of 331 stream emails and 243 of 600 change exam emails (round own). Every one of them is decided by one of 7 rules. In the stream, 56 of 100 are part 1: the rule is written in a news item, a memo or the handbook. The other 44 are part 2: no document states the rule. Three things make the delta hard. First, for most delta emails the rule cannot be seen in the email alone. 57 of 100 stream delta emails need a check of every row of the ship table (age, scrubber, ballast distance), and 2 need the money done again (EU carbon cost); only 41 name one thing (a port, a customer, a ship). The plain clustering agrees: the email words give clusters with purity 0.29 (chance 0.27), the customer and route words 0.77 (chance 0.26). Second, there is almost nothing to learn from. History/train (the past emails the brain is trained on) has 136 delta emails, and 4 of the 7 kinds (blocked customer, EU carbon cost, Parana rule, named-ship refusal) never occur there; these kinds hold 209 of 343 delta emails (stream and change exams). In the change exams, 27 of 243 delta emails come before the operator corrected even one email of their kind. Third, the operator often does not say why: of the 100 stream corrections, 64 give a reason, 19 only say "Nothing we have fits" and 17 say only "No. Take <ship>."; for the Parana rule it is 0 of 28 with a reason. The result on the stream: the limit B4 (the calculator plus every written rule) gets 56/56 of part 1 and 1/44 of part 2; the trained model V2-r gets 0/56 and 1/44: it copies the calculator. The most part 2 emails right of the runs above: `ext1-handfilter-a-calc-full` with 41/44; its safe score is 231/231 (the calculator: all of them).

## For Paul and Anton: read 10 delta emails each

Print one email with its ship table, the calculator's ship and the right answer (no model, no kind shown):

    PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/delta_look.py --show REQ-01479

Write in a few lines why the calculator was wrong. Only then look at the kind in `results/delta_look.jsonl`. The ids are spread over the kinds (seed 20261125).

**Paul:**

1. `REQ-01579`: why was the calculator wrong? ...
2. `REQ-01904`: why was the calculator wrong? ...
3. `REQ-01873`: why was the calculator wrong? ...
4. `REQ-01960`: why was the calculator wrong? ...
5. `REQ-01854`: why was the calculator wrong? ...
6. `REQ-90520`: why was the calculator wrong? ...
7. `REQ-01696`: why was the calculator wrong? ...
8. `REQ-01595`: why was the calculator wrong? ...
9. `REQ-01798`: why was the calculator wrong? ...
10. `REQ-01695`: why was the calculator wrong? ...

**Anton:**

1. `REQ-01508`: why was the calculator wrong? ...
2. `REQ-90345`: why was the calculator wrong? ...
3. `REQ-01933`: why was the calculator wrong? ...
4. `REQ-01536`: why was the calculator wrong? ...
5. `REQ-01775`: why was the calculator wrong? ...
6. `REQ-01973`: why was the calculator wrong? ...
7. `REQ-01572`: why was the calculator wrong? ...
8. `REQ-01718`: why was the calculator wrong? ...
9. `REQ-90430`: why was the calculator wrong? ...
10. `REQ-01820`: why was the calculator wrong? ...
