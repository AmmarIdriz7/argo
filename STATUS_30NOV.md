# Status of 30 Nov: where everything is, before the exam

For Paul, Anton and Ammar. Short. Every link is on GitHub.

## Where things are

| What | Branch | Where to read |
|---|---|---|
| Results of the main night, the final night and stream-watch | `fresh/model-first` (now the same as `final/night-30nov`) | [`results/final-night/SUMMARY.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/final-night/SUMMARY.md), [`results/TECHNICAL_REPORT.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/TECHNICAL_REPORT.md) |
| Stream-watch, the final version | `fresh/model-first` | [`results/stream-watch/START_HERE.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/stream-watch/START_HERE.md), then `ANALYSIS.md` |
| The exam (sealed exam world, done) | `final/exam-30nov` | plan: [`docs/plans/exam-30nov.md`](https://github.com/AmmarIdriz7/argo/blob/final/exam-30nov/docs/plans/exam-30nov.md); table: [`results/exam/SUMMARY.md`](https://github.com/AmmarIdriz7/argo/blob/final/exam-30nov/results/exam/SUMMARY.md); every step: [`runs/exam-night/PROGRESS.md`](https://github.com/AmmarIdriz7/argo/blob/final/exam-30nov/runs/exam-night/PROGRESS.md) |
| The talk | the live deck on claude.ai (the local `deck-light` copy is older) | |

## Stream-watch: what is new in the final version

Stream-watch is our side test: the weights train every week on all of the operator's decisions, with no notes.
A "desk" is one simulated world. 40 desks stand for a company with much more mail.

- **Two more runs:** 40 desks with replay, second seed; and 40 desks with replay, yes or no answers only.
- **Main reading (unchanged):** with enough mail (10 to 40 desks), the weights learn every new rule from decisions
  alone, about one week late. 40 desks, no replay: 81 of 91 hard emails right, 15 corrections (two seeds, the same).
  One desk is too little: 54 to 58 corrections, against 66 with no training. Notes are still best: 4 corrections.
- **New, the ship-age test:** the model learned the ages it saw, not the limit. With ships of 3 to 30 years in
  training, it allowed ships of 31 to 50 and refused a ship of 2. This backs our slide line "the weights learn
  only the values they saw".
- **New, replay and the month:** with replay, a new rule was tied to the month it was seen in (October). The first
  emails of November were then wrong.
- **Two earlier readings are taken back.** Do not use them: "with replay the weeks counted, not the number of
  cases", and "only the values it saw came from the data".
- **For the talk:** "the weights need thousands of cases" is true for the old rules from zero. A new rule needed
  about 100 refused cases. Say "thousands of cases to learn the old rules".

## The exam: done

Every final system ran once on the exam world `ext-seed3` (293 counted emails, never seen while building). The
guesses were committed before it was opened. All six held. Table: `results/exam/SUMMARY.md` on `final/exam-30nov`.

| System | Exam world: right | Corrections | Check world: right |
|---|---|---|---|
| R2 stated notes | 289/293 = 98.6% | 4 | 98.7% |
| R4 stated notes + R3's weights | 281/293 = 95.9% | 12 | 97.4% |
| R8 stated notes + company weights | 281/293 = 95.9% | 12 | 96.7% |
| R7 company weights (40 desks, decisions only) | 276/293 = 94.2% | 17 | 93.8% |
| R3 weights on corrections, replay | 266/293 = 90.8% | 27 | 92.5% |
| R1 day 0, no learning | 238/293 = 81.2% | 55 | 82.4% |
| R5 weights on corrections, no replay | 221/293 = 75.4% | 72 | 77.1% |

The order is the same as on the check world: notes first; adding weights next to notes costs a little; weights
alone beat no learning; without replay the weights are worst. The run stopped once at 14:51 (battery below 20%)
and went on at 16:02 on the charger; no system ran twice.
