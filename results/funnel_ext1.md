# The funnel: where the delta emails are lost, world argo-ext-1.0

Written by `scripts/funnel.py` (`src/argo/eval/funnel.py`). The delta = the emails where the calculator's first ship is wrong. Every column counts emails.

## Could Argo know? (the same for every system)

An *earlier email* is an email of history or of the stream before this one where the same rule decided the answer. The operator's choice on it is public, so it is evidence, with or without a reason. *Could not know* = the rule is written nowhere and there is no earlier email.

**All test emails (stream)**

| Kind of rule | Written in | Delta emails | No earlier email | 1 earlier | 2 or more | Could not know | Replies with no reason |
|---|---|---:|---:|---:|---:|---:|---:|
| Parana rule | only the operator's choices | 28 | 1 | 1 | 26 | 1 | 28 of 28 |
| age limit | handbook | 20 | 0 | 0 | 20 | 0 | 1 of 20 |
| closed port | news | 20 | 0 | 0 | 20 | 0 | 0 of 20 |
| blocked customer | memo | 14 | 1 | 1 | 12 | 0 | 0 of 14 |
| ballast habit | only the operator's choices | 9 | 0 | 0 | 9 | 0 | 7 of 9 |
| named-ship refusal | only the operator's choices | 7 | 1 | 1 | 5 | 1 | 0 of 7 |
| EU carbon cost | memo | 2 | 1 | 1 | 0 | 0 | 0 of 2 |
| **All** | | **100** | 4 | 4 | 92 | **2** | |

**Just after a change (change exams, round own)**

| Kind of rule | Written in | Delta emails | No earlier email | 1 earlier | 2 or more | Could not know | Replies with no reason |
|---|---|---:|---:|---:|---:|---:|---:|
| Parana rule | only the operator's choices | 52 | 3 | 1 | 48 | 3 | - |
| closed port | news | 50 | 0 | 0 | 50 | 0 | - |
| blocked customer | memo | 50 | 2 | 1 | 47 | 0 | - |
| EU carbon cost | memo | 49 | 13 | 32 | 4 | 0 | - |
| age limit | handbook | 18 | 0 | 0 | 18 | 0 | - |
| ballast habit | only the operator's choices | 17 | 0 | 0 | 17 | 0 | - |
| named-ship refusal | only the operator's choices | 7 | 0 | 1 | 6 | 0 | - |
| **All** | | **243** | 18 | 35 | 190 | **3** | |

## Train, dev and test side by side

Emails with a ship table; the delta = the right answer is not the first row. A kind with 0 in training cannot be learned by the weights from history: the rule starts in the test weeks.

| Split | Emails | Delta | Share | ballast habit | age limit | closed port | Parana rule | blocked customer | named-ship refusal | EU carbon cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| history train (training) | 727 | 136 | 19% | 104 | 23 | 9 | 0 | 0 | 0 | 0 |
| history dev (picking the model) | 166 | 26 | 16% | 18 | 8 | 0 | 0 | 0 | 0 | 0 |
| test weeks (stream) | 277 | 100 | 36% | 9 | 20 | 20 | 28 | 14 | 7 | 2 |

## Per system

- **Could know:** the rule is written, or there is an earlier email.
- **In the notebook:** of those, the notebook at that moment held notes with which plain code gets the right answer.
- **Reached the decision:** of those, the notes were in the prompt or applied by code.
- **Right:** the system's answer was right (all delta emails, also when it was right another way).
- **Safe emails:** the calculator is right. *Harmful note* = code with these notes would break the answer.
- **Lines cut:** notebook lines in the prompt longer than 240 characters (they are cut with "...").

**All test emails (stream)**

| Run | Delta | Could know | In the notebook | Reached the decision | Right | Safe | Harmful note in notebook | Harmful note reached | Wrong | Lines cut / shown |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ext1-b3-full` | 100 | 98 | 0 | 0 | 0 | 231 | 0 | 0 | 0 | 0 / 0 |
| `ext1-v2r-full` | 100 | 98 | 0 | 0 | 1 | 231 | 0 | 0 | 2 | 0 / 0 |
| `ext1-v4a-r-full` | 100 | 98 | 59 | 57 | 12 | 231 | 0 | 0 | 30 | 78 / 1030 |
| `ext1-v4a-n6b-full` | 100 | 98 | 53 | 42 | 52 | 231 | 0 | 0 | 148 | 98 / 800 |
| `ext1-v4a-t8-full` | 100 | 98 | 58 | 43 | 42 | 231 | 0 | 0 | 70 | 89 / 720 |
| `ext1-v4a-filter-r-full` | 100 | 98 | 59 | 59 | 59 | 231 | 0 | 0 | 21 | 64 / 870 |
| `ext1-v4a-filter-calc-full` | 100 | 98 | 59 | 59 | 59 | 231 | 0 | 0 | 0 | 90 / 876 |
| `ext1-hand-a-r-full` | 100 | 98 | 94 | 94 | 24 | 231 | 0 | 0 | 3 | 0 / 472 |
| `ext1-hand-c-t8-full` | 100 | 98 | 85 | 85 | 48 | 231 | 0 | 0 | 25 | 0 / 140 |
| `ext1-handfilter-a-calc-full` | 100 | 98 | 94 | 94 | 95 | 231 | 0 | 0 | 0 | 0 / 73 |
| `ext1-v4a-rules-calc-full` | 100 | 98 | 95 | 95 | 95 | 231 | 0 | 0 | 0 | 155 / 952 |

**Just after a change (change exams, round own)**

| Run | Delta | Could know | In the notebook | Reached the decision | Right | Safe | Harmful note in notebook | Harmful note reached | Wrong | Lines cut / shown |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ext1-b3-full` | 243 | 240 | 0 | 0 | 0 | 357 | 0 | 0 | 0 | 0 / 0 |
| `ext1-v2r-full` | 243 | 240 | 0 | 0 | 2 | 357 | 0 | 0 | 2 | 0 / 0 |
| `ext1-v4a-r-full` | 243 | 240 | 118 | 117 | 36 | 357 | 0 | 0 | 42 | 153 / 2281 |
| `ext1-v4a-n6b-full` | 243 | 240 | 112 | 102 | 122 | 357 | 0 | 0 | 324 | 248 / 1884 |
| `ext1-v4a-t8-full` | 243 | 240 | 117 | 109 | 102 | 357 | 0 | 0 | 167 | 219 / 1714 |
| `ext1-v4a-filter-r-full` | 243 | 240 | 118 | 118 | 122 | 357 | 0 | 0 | 27 | 141 / 1779 |
| `ext1-v4a-filter-calc-full` | 243 | 240 | 118 | 118 | 118 | 357 | 0 | 0 | 0 | 216 / 1849 |
| `ext1-hand-a-r-full` | 243 | 240 | 182 | 180 | 31 | 357 | 0 | 0 | 8 | 0 / 1065 |
| `ext1-hand-c-t8-full` | 243 | 240 | 167 | 167 | 118 | 357 | 0 | 0 | 69 | 0 / 289 |
| `ext1-handfilter-a-calc-full` | 243 | 240 | 182 | 182 | 182 | 357 | 0 | 0 | 0 | 0 / 226 |
| `ext1-v4a-rules-calc-full` | 243 | 240 | 183 | 183 | 183 | 357 | 0 | 0 | 0 | 423 / 2092 |
