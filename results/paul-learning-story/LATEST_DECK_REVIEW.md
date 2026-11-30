# Review of Paul's latest supplied PDF

Source: `Argo final presentation (light version, Berkeley colors) (1).pdf`, supplied by Paul on 29 Nov. This PDF is newer than the talk-branch storyline text. Its current main sequence is pages 1-14; later pages include old deck versions and backups. Pages 9-12 were also rendered and visually checked.

**Correction to the earlier diagnosis:** The latest deck already shows a weekly curve (p10), the feedback loop (p8), the sequence of changes (p9), and the distinction between trained skill and changing context facts (p12). Do not tell the team these are absent. Improve their evidence and emphasis instead.

## Changes with the highest return

1. **Page 10: both methods learn.** Rename “Learning” to “Weights + replay” and “Notes” to “Context learning”. The current thick dark weights curve and faint dotted notes curve visually privilege the weaker result. If the story emphasizes fast context adaptation, give that curve equal or greater prominence.
2. **Page 10: add an event-aligned result.** Weekly mail difficulty changes. Keep the curve as operational performance, but add “After the first correction: context 59/59, weights + replay 37/59, frozen 0/59” (three new rules, same future requests; excludes the first corrected request). The new adaptation chart makes this explicit. Safe damage: 1/231, 6/231, 0/231 respectively. The data is one synthetic development world.
3. **Page 9: distinguish change dates from feedback dates.** In the simulator Alexandria closes on 2 Oct; its first correction is 7 Oct. The scrubber rule starts 8 Oct; its first correction is 15 Oct. The slide currently labels 7 and 15 Oct as rule changes. Relabel the timeline as “First operator corrections” or show both change and first-feedback dates. This distinction is central to whether Argo could know a rule.
4. **Page 11: narrow the headline.** Replace “A rule needs thousands of examples” with “Our synthetic rule-learning task needed thousands of training examples”. The 3,200 examples span the training task, not one measured universal per-rule requirement. Replace “only with replay” with “Replay reduced damage in our weekly-training runs”. “Day 0: 80%” is the frozen system's accuracy across the entire 322-request stream, not accuracy measured only at day zero; label it “Frozen model”. The no-replay refusal claim should say “every first-stage question it was asked from week 3”, since requests that bypassed that question still received offers.
5. **Page 12: keep the skill/facts distinction.** This is a strong organizing idea already in the deck. However 82% -> 93% compares Gate C rounds with different thresholds (0.98 and 0.5), not a training-only ablation. Describe it as the practiced setup's improvement, with the calibration difference in speaker notes. “Without a reason” in the watching study means no reason in the input; targets included a reason word. Avoid saying it was exclusively raw sent-email learning.
6. **Page 13: use the right denominator.** “One correction, then right: 99%” conflates the overall stream score with the post-correction result. Use 59/59 on later requests for the three new rules; keep 318/322 (98.8%) as whole-stream performance separately.

## How to add context engineering without a new large project

Use the actual main-run failure REQ-90393: the customer's block is retrieved alongside the port closure/reopening notes, yet Argo offers a ship. This motivates studying correct use of overlapping rules, not just storing more text. Our separate microtask study can be labelled as a preliminary context diagnostic; it does not establish the best full-system architecture.

If time permits one more run, reuse the exact main adapter, saved memory states and evaluation requests to compare all notes against existing matched entity cards. This isolates context selection and needs no new bulk dataset. Full adapter weights are absent locally; this matched-model test has not run. The constrained clarification experiment is a next research question, not a required last-day production integration.

## Other cleanup

- Page 44's “No practitioner has checked it yet” is stale relative to Paul's supplied review JSON: it records 20 reviewed emails and at least one “unclear” commission comment. The reviewer/role fields are blank. Use a narrow statement about a 20-email realism review, attributed to Paul based on his confirmation; do not call the entire benchmark independently validated.
- Remove superseded deck versions from the final presentation export. Keep selected backup slides, not several complete historical presentations. Check actual speaking time with the five-frame demo included.

## Recommendation

The story is coherent already. Strengthen it with verified adaptation/retention evidence, accurate wording, and a clearly scoped context follow-up. Do not force a claim that an optimal memory architecture has been found.
