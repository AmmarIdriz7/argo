# Plan: F-R6 "guessed notes" (29 Nov)

The question: can Argo learn from WHAT the operator sent (his reply), without reading what he SAID (his message)?
A *note* is one line on a *card* (a page of Argo's notebook: one per customer, per port, per ship, plus the house rules).

1. F-R6 is like F-R2 (corrections go on cards, no weekly training), but `learn()` never reads the operator's message.
2. It uses only: was the answer accepted, which ship the operator sent (or "no ship"), the request (customer, ports), and the plain facts of the ships (scrubber, age, ballast distance).
3. On a correction the code writes *candidate* rules (possible reasons) from facts that differ. Five kinds only: customer scrubber rule, customer age rule, house ballast rule, port closed, customer blocked. We chose these five from the industry calls; that is an assumption.
4. The model scores each candidate with one yes/no question ("could this rule be the reason?"). The best one (config `fresh.guess.keep`, default 1) goes on its card as a *guessed note* (source "guess").
5. A guessed note is shown to the model like any operator note. Every candidate and its score goes to `guesses.jsonl`.
6. Confirm or drop: when an answer that was made with a guessed note in view is corrected again, the guess is dropped. Argo then *re-guesses* that card: it adds up the model's log scores over all corrections it kept for that card, and keeps the best candidate that the new reply does not break.
7. When Argo said "no ship" and the operator sent a ship, the guessed blocks on that customer and those ports are dropped (a reopening). Accepted replies change nothing; they are counted as confirmations.
8. Unit tests with the fake model and hand-computed answers: scrubber, age, no-ship, reopening, drop and re-guess, and a test that the message is never used.
9. One real stream run through the guard (`fresh-r6-ext1-1`, same world, tier, splits and grid as R2), scored with `scripts/fresh_scores.py`, the same code as R2.
10. Report in `results/guess/REPORT.md` next to R1, R2, R3 and the calculator, with what failed and the limits.
