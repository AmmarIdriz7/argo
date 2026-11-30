# Status of 30 Nov: where everything is, before the exam

For Paul, Anton and Ammar. Short. Every link is on GitHub.

## Where things are

| What | Branch | Where to read |
|---|---|---|
| Results of the main night, the final night and stream-watch | `fresh/model-first` (now the same as `final/night-30nov`) | [`results/final-night/SUMMARY.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/final-night/SUMMARY.md), [`results/TECHNICAL_REPORT.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/TECHNICAL_REPORT.md) |
| Stream-watch, the final version | `fresh/model-first` | [`results/stream-watch/START_HERE.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/results/stream-watch/START_HERE.md), then `ANALYSIS.md` |
| The exam (sealed exam world, running now) | `final/exam-30nov` | plan: [`docs/plans/exam-30nov.md`](https://github.com/AmmarIdriz7/argo/blob/final/exam-30nov/docs/plans/exam-30nov.md); table: [`results/exam/SUMMARY.md`](https://github.com/AmmarIdriz7/argo/blob/final/exam-30nov/results/exam/SUMMARY.md); every step: [`runs/exam-night/PROGRESS.md`](https://github.com/AmmarIdriz7/argo/blob/final/exam-30nov/runs/exam-night/PROGRESS.md) |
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

## The exam

Every final system once on the exam world `ext-seed3`. Nobody has looked at this world. The guesses were committed
before it was opened. The script runs alone and pushes after every system, so the table on GitHub fills up
while it runs (about 2 hours). Systems: R2, R1, R3, R5, R7, R4, R8. Guessed notes (R6, R9) are left out.
