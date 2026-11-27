# The funnel: where the delta emails are lost, world argo-ext-1.0-seed20261202

Written by `scripts/funnel.py` (`src/argo/eval/funnel.py`). The delta = the emails where the calculator's first ship is wrong. Every column counts emails.

## Could Argo know? (the same for every system)

An *earlier email* is an email of history or of the stream before this one where the same rule decided the answer. The operator's choice on it is public, so it is evidence, with or without a reason. *Could not know* = the rule is written nowhere and there is no earlier email.

**All test emails (stream)**

| Kind of rule | Written in | Delta emails | No earlier email | 1 earlier | 2 or more | Could not know | Replies with no reason |
|---|---|---:|---:|---:|---:|---:|---:|
| Parana rule | only the operator's choices | 29 | 1 | 1 | 27 | 1 | 29 of 29 |
| closed port | news | 17 | 0 | 0 | 17 | 0 | 0 of 17 |
| ballast habit | only the operator's choices | 10 | 0 | 0 | 10 | 0 | 6 of 10 |
| blocked customer | memo | 9 | 1 | 1 | 7 | 0 | 0 of 9 |
| age limit | handbook | 5 | 0 | 0 | 5 | 0 | 1 of 5 |
| named-ship refusal | only the operator's choices | 2 | 0 | 0 | 2 | 0 | 2 of 2 |
| **All** | | **72** | 2 | 2 | 68 | **1** | |

**Just after a change (change exams, round own)**

| Kind of rule | Written in | Delta emails | No earlier email | 1 earlier | 2 or more | Could not know | Replies with no reason |
|---|---|---:|---:|---:|---:|---:|---:|
| Parana rule | only the operator's choices | 66 | 2 | 2 | 62 | 2 | - |
| closed port | news | 50 | 0 | 0 | 50 | 0 | - |
| blocked customer | memo | 50 | 4 | 3 | 43 | 0 | - |
| EU carbon cost | memo | 47 | 47 | 0 | 0 | 0 | - |
| named-ship refusal | only the operator's choices | 16 | 0 | 0 | 16 | 0 | - |
| age limit | handbook | 10 | 0 | 0 | 10 | 0 | - |
| ballast habit | only the operator's choices | 2 | 0 | 0 | 2 | 0 | - |
| **All** | | **241** | 53 | 5 | 183 | **2** | |

## Train, dev and test side by side

Emails with a ship table; the delta = the right answer is not the first row. A kind with 0 in training cannot be learned by the weights from history: the rule starts in the test weeks.

| Split | Emails | Delta | Share | ballast habit | Parana rule | age limit | closed port | named-ship refusal | blocked customer |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| history train (training) | 842 | 168 | 20% | 139 | 0 | 17 | 6 | 6 | 0 |
| history dev (picking the model) | 128 | 14 | 11% | 6 | 0 | 7 | 0 | 1 | 0 |
| test weeks (stream) | 241 | 72 | 30% | 10 | 29 | 5 | 17 | 2 | 9 |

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
| `seed2-b3-full` | 72 | 71 | 0 | 0 | 0 | 236 | 0 | 0 | 0 | 0 / 0 |
| `seed2-v2r-full` | 72 | 71 | 0 | 0 | 0 | 236 | 0 | 0 | 5 | 0 / 0 |
| `seed2-v4a-r-full` | 72 | 71 | 29 | 28 | 15 | 236 | 0 | 0 | 28 | 105 / 884 |
| `seed2-v4a-n6b-full` | 72 | 71 | 27 | 26 | 40 | 236 | 0 | 0 | 148 | 107 / 748 |
| `seed2-v4a-filter-r-full` | 72 | 71 | 29 | 29 | 33 | 236 | 0 | 0 | 21 | 111 / 736 |
| `seed2-v4a-rules-calc-full` | 72 | 71 | 70 | 70 | 70 | 236 | 0 | 0 | 0 | 182 / 889 |

**Just after a change (change exams, round own)**

| Run | Delta | Could know | In the notebook | Reached the decision | Right | Safe | Harmful note in notebook | Harmful note reached | Wrong | Lines cut / shown |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `seed2-b3-full` | 241 | 239 | 0 | 0 | 0 | 359 | 0 | 0 | 0 | 0 / 0 |
| `seed2-v2r-full` | 241 | 239 | 0 | 0 | 1 | 359 | 0 | 0 | 8 | 0 / 0 |
| `seed2-v4a-r-full` | 241 | 239 | 105 | 104 | 28 | 359 | 0 | 0 | 47 | 192 / 2218 |
| `seed2-v4a-n6b-full` | 241 | 239 | 105 | 102 | 114 | 359 | 0 | 0 | 332 | 237 / 1965 |
| `seed2-v4a-filter-r-full` | 241 | 239 | 105 | 105 | 116 | 359 | 0 | 0 | 39 | 238 / 1718 |
| `seed2-v4a-rules-calc-full` | 241 | 239 | 183 | 183 | 183 | 359 | 0 | 0 | 0 | 529 / 2192 |
