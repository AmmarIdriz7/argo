# The final night: results (30 Nov 2026, 02:10 to 08:22)

Plan with the guesses written before the night: `docs/plans/final-night-30nov.md` (committed in `7f8abe6` before any
result). Log of every step: `runs/final-night/PROGRESS.md`. All data synthetic. One run per setting unless named.
The exam world `ext-seed3` was not opened.

"Right" = hard requests right + safe requests not broken, of all counted requests. "Corr." = how often the operator
had to name another ship (fresh runs: replies with accepted false in `log.jsonl`; R7: asked emails answered
wrong, `sw_eval.py`). Look world `ext-1`: rows R1 to R5 are the runs of 29 Nov, unchanged. Check world
`ext-seed2`: every row is new tonight. Numbers from `runs/<id>/fresh_scores.json` and
`runs/final-night/company-norep-yesno/eval*/prequential.summary.json`.

| System | Look world: right | Corr. | Check world: right | Corr. |
|---|---|---|---|---|
| R1 day 0 | 259/322 = 80.4% (hard 28/91, safe broken 0/231) | 63 | 252/306 = 82.4% (hard 16/70, safe broken 0/236) | 54 |
| R2 stated notes | 318/322 = 98.8% (hard 88/91, safe broken 1/231) | 4 | 302/306 = 98.7% (hard 67/70, safe broken 1/236) | 4 |
| R3 weights on corrections, replay | 290/322 = 90.1% (hard 65/91, safe broken 6/231) | 32 | 283/306 = 92.5% (hard 54/70, safe broken 7/236) | 23 |
| R4 stated notes + R3's weights | 318/322 = 98.8% (hard 88/91, safe broken 1/231) | 4 | 298/306 = 97.4% (hard 64/70, safe broken 2/236) | 8 |
| R5 weights on corrections, no replay | 239/322 = 74.2% (hard 51/91, safe broken 43/231) | 83 | 236/306 = 77.1% (hard 37/70, safe broken 37/236) | 70 |
| R7 company weights (40 desks, decisions only) | 303/322 = 94.1% (hard 78/91, safe broken 6/231) | 19 | 287/306 = 93.8% (hard 56/70, safe broken 5/236) | 19 |
| R8 stated notes + company weights | 313/322 = 97.2% (hard 88/91, safe broken 6/231) | 9 | 296/306 = 96.7% (hard 65/70, safe broken 5/236) | 10 |
| R3, second seed (extra) | 287/322 = 89.1% (hard 63/91, safe broken 7/231) | 35 | did not run |  |

## The hypotheses, checked

- **H1. When the operator says why, notes alone are best.** Yes on both worlds: R2 has 4 corrections on each. Adding
  weights cost a little: R8 9 and 10 (the company weights refused safe emails), R4 4 and 8. The guess "R8 within 3
  requests of R2" was wrong (5 and 6).
- **H5. The order holds on an unseen world.** Yes: R2 first, then R8 and R4, then the weights (R7, R3), R1, and R5
  last, on both worlds.
- **H3 and H4** (one desk, replay): did not run, the night ended first (no new job after 08:15).
- **Extra:** R3 with a second seed: 35 corrections against 32, 89.1% against 90.1%: the size of the noise.
- **Gates:** gate R passed (R7 78 of 91 hard, 19 corrections). The smoke check of the adapter swap passed (53 company
  questions, 18 different answers). Gate S passed (R8 313 of 322, bar 312).

## Left out: guessed notes (R6, R9, R9 with 10 desks)

Not used in any result, because the method is not sound. Argo never reads the operator's words and guesses the rule
from five rule kinds we gave it. The model picked "customer blocked" in 11 of the 12 cases where that kind was a
candidate, and only 3 of its 14 guesses were right (`runs/fresh-r6-ext1-2/guesses.jsonl`). Its score came from
striking out wrong guesses and from one wrong guess ("Delta Fert is blocked", 13 Oct) that came true on 22 Oct. So
H2, which was about guessed notes plus company weights, is dropped with it. The runs stay in `runs/` and are named
here, as the project rules ask (every run on the test weeks is named).

## In one sentence

For this assistant, context memory is the better system on both worlds; weights trained on a company's decisions
learn every new rule too, but as a second check next to notes they refuse more safe requests than they save.

## Limits

Synthetic data, one company, one small model. The two worlds share the rule dates. One run per setting, except R3
(two seeds). Only one way to combine was tried ("both must say yes"). The corrections of R7 are counted by its own
script, the others from the run logs (the same definition: the operator named another ship).
