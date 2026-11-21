# Questions for the professor, Tuesday 24 Nov

Very simple English. First the questions from before the run (`docs/NIGHT_RUN.md`, A6). Then new questions from the night run results (`docs/STATUS.md`).

## From before the run (A6)

1. We test on one pretend company. Is that enough, or do you want a second company as a final test that we open only once?
2. For each change we plan 50 extra exam emails plus control emails, like an eval set. Is this a good way to measure? (Note: they come with Paul's data version 2. Last night we had only version 1, so we used the weekly exam emails. Most changes then have fewer than 20 emails.)
3. Wrong corrections and undo: is it fine to describe this as a limit, or should we show it?
4. Our data is pretend data. We plan 2 or 3 expert calls to check it. What would convince you?
5. The model does not do the voyage maths. A calculator gives the numbers. Is that fine for this course?
6. Which day do we present, 1 or 3 December? Is there a wanted format or length for the paper?

## New, from the results

7. **Is a code filter on top of a learned notebook fair to call "learning"?**
   The notebook is filled from news, memos and the person's corrections (that part learns). Then simple code reads the notebook and removes ships. This gets 92.4% vs 78.1% for the calculator (n = 343, full tier). We built it after seeing the results, did not tune it, and ran it once. Can we show it, and how should we label it?
8. **Is a 3B model enough, or should the brain be bigger?**
   Our 3B model ignores its notebook (it follows a made-up notebook line at most 23.3% of the time, n = 30; goal 80%). Should we try a 7B model (may need a cloud GPU), or is "a small model cannot read its notebook" a fine finding by itself?
9. **The trained model only learned "always take line A".** Line A is already right about 8 of 10 times. Is this an honest negative result for the paper, or should we change the training (for example more emails where line A is wrong)?
10. **Extras built after seeing the results.** How do you want us to report them? Our plan: a separate table, marked "not in the plan, not tuned, one run", and the main table only with planned versions.
11. **Forgetting test without learning.** Replay vs no replay gives the same numbers, because the brain never left line A. Is it OK to report this as "not testable yet", or must we show forgetting another way?
12. **How many runs on the test weeks are OK?** We ran many versions on the same 8 weeks (13 full model runs). We name all of them. Is that enough, or do we need fresh test weeks that we touch only once?
13. **The person's sentences come from about 12 templates.** Our keyword sorter is 100% on them (n = 17, too few to trust) and 50% on new wordings (n = 80). Should we test on new wordings only?
