# The final night: results (30 Nov 2026, 02:10 to 08:22)

Plan with the guesses written before the night: `docs/plans/final-night-30nov.md` (committed in `7f8abe6` before any
result). Log of every step: `runs/final-night/PROGRESS.md`. All data synthetic. One run per setting unless named.
The exam world `ext-seed3` was not opened.

"Right" = hard requests right + safe requests not broken, of all counted requests. "Corr." = how often the operator
had to name another ship (fresh runs: replies with accepted false in `log.jsonl`; R7: asked emails answered
wrong, `sw_eval.py`). Look world `ext-1`: rows R1 to R6 are the runs of 29 Nov, unchanged. Check world
`ext-seed2`: every row is new tonight. Numbers from `runs/<id>/fresh_scores.json` and
`runs/final-night/company-norep-yesno/eval*/prequential.summary.json`.

| System | Look world: right | Corr. | Check world: right | Corr. |
|---|---|---|---|---|
| R1 day 0 | 259/322 = 80.4% (hard 28/91, safe broken 0/231) | 63 | 252/306 = 82.4% (hard 16/70, safe broken 0/236) | 54 |
| R2 stated notes | 318/322 = 98.8% (hard 88/91, safe broken 1/231) | 4 | 302/306 = 98.7% (hard 67/70, safe broken 1/236) | 4 |
| R3 weights on corrections, replay | 290/322 = 90.1% (hard 65/91, safe broken 6/231) | 32 | 283/306 = 92.5% (hard 54/70, safe broken 7/236) | 23 |
| R4 stated notes + R3's weights | 318/322 = 98.8% (hard 88/91, safe broken 1/231) | 4 | 298/306 = 97.4% (hard 64/70, safe broken 2/236) | 8 |
| R5 weights on corrections, no replay | 239/322 = 74.2% (hard 51/91, safe broken 43/231) | 83 | 236/306 = 77.1% (hard 37/70, safe broken 37/236) | 70 |
| R6 guessed notes | 298/322 = 92.5% (hard 76/91, safe broken 9/231) | 24 | 294/306 = 96.1% (hard 63/70, safe broken 5/236) | 12 |
| R7 company weights (40 desks, decisions only) | 303/322 = 94.1% (hard 78/91, safe broken 6/231) | 19 | 287/306 = 93.8% (hard 56/70, safe broken 5/236) | 19 |
| R8 stated notes + company weights | 313/322 = 97.2% (hard 88/91, safe broken 6/231) | 9 | 296/306 = 96.7% (hard 65/70, safe broken 5/236) | 10 |
| R9 guessed notes + company weights | 308/322 = 95.7% (hard 86/91, safe broken 9/231) | 14 | 291/306 = 95.1% (hard 63/70, safe broken 8/236) | 15 |
| R9 with 10-desk weights (extra) | 310/322 = 96.3% (hard 87/91, safe broken 8/231) | 12 | did not run |  |
| R3, second seed (extra) | 287/322 = 89.1% (hard 63/91, safe broken 7/231) | 35 | did not run |  |

## The hypotheses, checked

- **H1. When the operator says why, notes alone are best.** Yes on both worlds: R2 has 4 corrections on each. Adding
  weights cost a little: R8 9 and 10 (the company weights refused safe emails), R4 4 and 8. The guess "R8 within 3
  requests of R2" was wrong (5 and 6).
- **H2. When the operator does not say why, the combination beats each memory alone.** Not shown. On the look world
  R9 needed 14 corrections, against 24 (R6) and 19 (R7). On the check world 15, against 12 (R6) and 19 (R7). The bar
  written before was "both worlds", so H2 fails. Reading: the company weights help where the guessed notes are weak
  (look world) and cost safe emails where they are good (check world: 8 broken against 5).
- **H3 and H4** (one desk, replay): did not run, the night ended first (no new job after 08:15).
- **H5. The order holds on an unseen world.** Yes: R2 first, then the combinations and R6, then R7 and R3, R1, and
  R5 last, on both worlds.
- **Extra:** R9 with weights from 10 desks: 12 corrections on the look world (40 desks: 14). One run, look world
  only. R3 with a second seed: 35 corrections against 32, 89.1% against 90.1%: the size of the noise.
- **Gates:** gate R passed (R7 78 of 91 hard, 19 corrections; the stream-watch yes/no run had 75 and 22). The smoke
  check of the adapter swap passed (53 company questions, 18 different answers). Gate S passed (R8 313 of 322, bar
  312).

## In one sentence

For this assistant, context memory is the better system on both worlds; weights trained on a company's decisions
learn every new rule too, but as a second check they refuse more safe requests than they save.

## Limits

Synthetic data, one company, one small model. The two worlds share the rule dates. One run per setting, except R3
(two seeds). Only one way to combine was tried ("both must say yes"). The corrections of R7 are counted by its own
script, the others from the run logs (the same definition: the operator named another ship).
