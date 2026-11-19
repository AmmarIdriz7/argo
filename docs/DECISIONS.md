# Decisions

Short log of choices that affect more than one workstream. New entries at the bottom. Change a decision by adding a new entry, not by editing an old one.

## Proposed on 19 Nov, to confirm at the kickoff on 20 Nov

| ID | Decision | Proposed default | Why | Owner |
|---|---|---|---|---|
| D1 | What every system sees | The request and the candidate ships with live position and free date. The fleet table is input, not learned memory. | Without it the task is impossible, and it would turn V1 into a memory test instead of a decision test | Ammar |
| D2 | What V3 adds | Handbook rules, current news, lexicon. Facts update at once. No learning from corrections. | Separates "has the facts" from "learns from feedback" | Ammar |
| D3 | The world follows the operator | The ship that goes is always the oracle's pick | Every system then answers the same requests on the same fleet | Paul |
| D4 | Right means exactly the oracle's pick | No "close enough" set. Near-ties are filtered out when requests are generated. | Keeps the metric simple and the world identical across systems | Paul |
| D5 | How the model answers | Log-probability over option labels, not free text | Top-1 and top-3 without parsing. The reason is generated separately, for the demo only. | Anton |
| D6 | Model | A 1.5 to 4 billion parameter open instruct model, 4-bit, run and fine-tuned with MLX on our laptops. Exact model after the speed test (D0). | Free, local, fits 16 GB | Anton |
| D7 | Blacklisting in week 7 | Learned only through corrections, not announced | Gives a second stated rule and matches how it happens in practice | Paul |
| D8 | News is free text | No structured payload on news items | The system has to read, as a real one would | Paul |

## Open

| ID | Question | Needed by | Who decides |
|---|---|---|---|
| O1 | Which day do we present, 1 or 3 Dec? | 24 Nov | whoever hears first |
| O2 | The second pattern in week 4: what is it? | 23 Nov, or drop it | Paul, with the expert if possible |
| O3 | Does the instructor expect a particular writeup format or length? | 24 Nov, ask at the studio | Ammar |
| O4 | Is the `full` tier affordable, or do we report `dev` with three seeds? | 25 Nov, after D0 and D3 | Anton |
| O5 | Who presents which slide? | 29 Nov | all |

## Log

- **19 Nov.** Repo, contracts and plan created. Roles as on the proposal deck, with Ammar as tech lead for integration.
