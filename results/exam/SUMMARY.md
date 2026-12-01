# The exam world: results

Made 30 Nov 2026, 17:29 by `scripts/exam_summary.py`. Plan with the guesses, committed before the exam world was
opened: `docs/plans/exam-30nov.md`. Log of every step: `runs/exam-night/PROGRESS.md`. Every opening of the
exam world: `runs/exam_opens.log`. All data synthetic. One run per system. The systems are the ones of the
check world, unchanged; nothing was tuned on the exam world.

"Right" = hard requests right + safe requests not broken, of all counted requests. "Corr." = how often the
operator had to name another ship. Check world numbers: `results/final-night/SUMMARY.md`.

| System | Exam world (ext-seed3): right | Corr. | Check world (ext-seed2): right | Corr. |
|---|---|---|---|---|
| R1 day 0, no learning | 238/293 = 81.2% (hard 29/84, safe broken 0/209) | 55 | 252/306 = 82.4% (hard 16/70, safe broken 0/236) | 54 |
| R2 stated notes | 289/293 = 98.6% (hard 81/84, safe broken 1/209) | 4 | 302/306 = 98.7% (hard 67/70, safe broken 1/236) | 4 |
| R3 weights on corrections, replay | 266/293 = 90.8% (hard 65/84, safe broken 8/209) | 27 | 283/306 = 92.5% (hard 54/70, safe broken 7/236) | 23 |
| R4 stated notes + R3's weights | 281/293 = 95.9% (hard 73/84, safe broken 1/209) | 12 | 298/306 = 97.4% (hard 64/70, safe broken 2/236) | 8 |
| R5 weights on corrections, no replay | 221/293 = 75.4% (hard 50/84, safe broken 38/209) | 72 | 236/306 = 77.1% (hard 37/70, safe broken 37/236) | 70 |
| R7 company weights (40 desks, decisions only) | 276/293 = 94.2% (hard 74/84, safe broken 7/209) | 17 | 287/306 = 93.8% (hard 56/70, safe broken 5/236) | 19 |
| R8 stated notes + company weights | 281/293 = 95.9% (hard 79/84, safe broken 7/209) | 12 | 296/306 = 96.7% (hard 65/70, safe broken 5/236) | 10 |

## The guesses, checked

- G1. R2 has the most right of all systems (ties count as held). **held**
- G2. R2 gets at least 96.0% right. **held**
- G3. R5 has the fewest right. **held**
- G4. R7 needs fewer corrections than R3. **held**
- G5. R8 needs more corrections than R2. **held**
- G6. R3 and R7 each have more right than R1. **held**
