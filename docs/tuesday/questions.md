# Questions for the professor, Tuesday 24 Nov (studio critique)

Very simple English. Updated 22 Nov after the extended run (`docs/STATUS_EXT.md`). First the 3 questions we most want answered. Then the other new ones. Then the old questions, with what changed.

## Top 3 (ask these first)

1. **Can a code filter on a learned notebook count as "learning"?**
   The notebook is filled from news, memos and the person's corrections (that part learns). Then simple code reads it and removes ships. On the change exams it beats the calculator in both worlds: +15.8 points (range 12.0 to 19.7) and +12.8 (range 9.0 to 16.7), n=600 each. On the stream it is +11.5 in the first world (range 6.3 to 16.6, n=331) but only +3.9 in the second (range −0.6 to 8.4, not clear). We built it after seeing the first results, but wrote predictions down before the extended run (commit `666a7ad`). How should we label it in the paper: main result, or a clearly marked extra?
2. **How do we report predictions that missed?**
   We wrote 23 number predictions and 48 change-exam predictions before the run. 21 of 23 numbers and 39 of 48 cells were inside their range (41 of 48 if results are first rounded to whole points). But only 15 of 34 "clear / not clear" verdicts were right. Our plan: one table in the paper with every line, misses included. Is that the right way, and is it worth the space?
3. **How do we report an effect that did not replicate?** (new, 22 Nov)
   In our first world, retraining every week without old emails cost 6.3 points (range 3.3 to 9.7, n=331), all of it in one week (6 of 36 right, then back to normal). We ran the same pair in our second world: +0.6 (range −1.3 to 2.3, n=308), no bad week at all (`docs/STATUS_EXT.md`, section 4). We had not written a prediction for the second run (we added it after seeing the first result). Our plan: keep both numbers in the paper, call it "a collapse in one world that did not repeat", and say replay is cheap insurance, not a proven effect. Is that the right way? Should a non-replicated result stay in the main results, or move to a smaller section? And is "one event in two worlds" worth more seeds before 11 Dec?
   (Old question, now part of this one: is a one-week break "forgetting" at all? Our old-skills exam, asked only after weeks 4 and 8, saw nothing on the first world.)

## Other new questions

4. **The brain now reads the numbers, but still copies the calculator.** With shuffled rows it finds the best ship 90.3% of the time (night brain: it fell to 26.2%). But it leaves line A only 4 times in 277. Is "reading the numbers is not learning the rules" a good finding, or should we try once more to train it away from line A?
5. **How do we teach the model which notes apply?** (rewritten 23 Nov; the old question was "is a 3B model enough?")
   The notebook brain of our runs follows a made-up notebook line 51.3% of the time (40 of 78; goal 80%), and never "this customer is blocked" (0 of 13). A new training try with no notes to ignore (try 6b) follows 71 of 78 (91.0%), and "this customer is blocked" 13 of 13. So the 3B model is large enough to follow notes, and we do not need to ask about a 7B model. But the new try also follows 36 of 39 notes it should ignore, so it has not run on the test weeks. Our plan: show the model only the notes that name this email's customer, port or ship, and test with harder notes that are about the right customer but do not apply. Is choosing the notes in code a fair part of "context memory", or must the model learn it? (`results/brain2_try6b_gates.json`, `docs/plans/overnight-obey-fix.md`)
6. **Our own data.** Paul's version 2 never arrived, so we extended his version 1 code ourselves (more Parana emails, change exams, a second world). We designed it after seeing the night results, but did not tune any system on it. Is that fair, and how much should we say about it?
7. **One habit, the wrong one.** One version learned "Parana Grains = decline" (40% on its exam emails, up from 12%) instead of the real rule "no scrubber ships", and now also declines good Parana emails. Is this worth a paragraph as a "learned the wrong rule" example?
8. **Control test: wrong corrections and undo.** With 10% wrong corrections the filter drops from 87.6% to 66.5%; with undo (retire the wrong notes each week) it is back at 83.3% (10 seeds, `results/control_test.json`). It uses a fake ranker (no model). Is this enough to show "the person stays in control"?

## From before the run (A6), with updates

9. **One company only.** Still one pretend company. We now have a second world with new emails (same company and rules). Is that enough, or do you want a second company as a final test?
10. **Change exams: 50 emails per change plus controls.** Now built and run (`docs/DATA_EXT.md`). Is "decides vs clean controls" a good way to measure, as in Jang et al. (2022)?
11. **Pretend data, no expert check yet.** We plan 2 or 3 expert calls. What would convince you?
12. **The model does not do the voyage maths.** A calculator gives the numbers. Is that fine for this course?
13. **Format.** Which day do we present, 1 or 3 December? Is there a wanted format or length for the paper?
14. **Many runs on the same test weeks.** We now ran 11 full model runs on ext-1 (plus 2 two-week smoke runs) and 6 on ext-seed2 (the last 2, the V4b pair, added on 22 Nov), all named in `results/table.md`. Is naming all of them enough?

Answered since the night run (no need to ask): the change exams exist now (old question 2), and wrong corrections and undo are now measured (old question 3, see 8 above). The old "forgetting not testable yet" question is replaced by 3, which since 22 Nov is about the failed replication.
