# Tuesday 24 Nov: 3 slides for the studio critique

Deck: https://claude.ai/artifact/79itsVXW7r5WGXXGhs1gu7 . Presenter guide for Paul and Anton (who says what, tips, answers): https://claude.ai/artifact/BbmzkVqpxUbn1wo4EAYqJw . Demo: https://argo-harbor.vercel.app .

This page is a copy of the speaker notes of the live deck, taken on 23 Nov in the evening. The deck was rebuilt on 23 Nov (`docs/AI_USE_LOG.md` on branch `d/colab-check`): three slides, plain words, four versions, and no "simple code" version, because the course is about context and weights. If the deck and this page differ, the deck is right.

The story in one line: **training the weights lifts the model from 21 to 60 right ships per 100 just after a change, but the notebook and weekly retraining add nothing yet. New since 23 Nov: the model has learned to follow its notes (71 of 78, before 40 of 78), but it also follows the wrong ones (36 of 39, before 6 of 39). Getting above the calculator with notebook and weights is our goal for the final.**

Slide 3 has two charts side by side: the test weeks on the left, the test with made-up notes on the right (try 4 against try 6b, `results/brain2_try6b_gates.json`). Try 6b has not run on the test weeks.

The questions for the professor are not on the slides any more. The list is in `docs/tuesday/questions.md`.

## Slide 1. What this is about

Title on the slide: **Can an AI assistant keep learning on the job?**

```
SAY (about 35 seconds):
“Argo is an AI assistant for a shipping company. Cargo emails come in. Argo suggests which ship to send, and a person accepts or corrects it. The problem: the world keeps changing, so a model trained once is soon wrong. Our question: when a person corrects Argo, where should that lesson go? Into a notebook that Argo reads with every email? Or into the model’s weights, by retraining every week?”
```

## Slide 2. How we test it

Title on the slide: **We built a simulated shipping company, so we know the right ship for every email**

```
SAY (about 40 seconds):
“To test this we built a simulated shipping company. So for every email we know the right ship. Argo learns from six months of past emails. Then come eight test weeks where the world changes: a port closes, a customer adds a rule, new ships arrive. We compare four versions. A calculator that never learns: that is the bar to beat. A small model, trained on the past emails. The same model with a notebook. And the model retrained every week.”

IF ASKED:
- Two test worlds with different emails. Each has about 300 normal emails and 600 emails around the changes.
- Model: Qwen2.5 3B, on a laptop.
- We also ran notebook and retraining together. It is at the calculator’s level too (60.2).
- Predictions for both test worlds were written before the runs.
```

## Slide 3. What we found so far

Title on the slide: **Training lifts the model from 21 to 60. New: it follows its notes, also the wrong ones.**

```
SAY (about 50 seconds):
“Two results. On the left are the test weeks: right ships per 100 emails, just after something changed. Untrained, the model gets about 20. After training on past emails it gets 60. So training the weights works, and the model now matches the calculator. But the notebook and weekly retraining add nothing yet. One reason: the model followed its notes only half the time. On the right is what is new since yesterday. A new training try follows 9 notes in 10. But it now also follows notes it should ignore. So it has not run in the test weeks yet. Our goal for the final is to get above the calculator, with notebook and weights. The limit is 87.”

IF ASKED:
- Left chart: test world 1, 600 test emails around the changes. Training lifts the model by 38.8 points, range 32.3 to 45.2.
- Test world 2 (no untrained run there): trained 58.7, + notebook 56.7, + weekly retraining 59.0, calculator 59.8, limit 85.8.
- Right chart, the note test: 117 past emails, each with one made-up note. 78 notes should change the answer, 39 should not. Before (the model in the “+ notebook” bar): follows 40 of 78, wrongly follows 6 of 39. New try (same small model, trained with no notes to ignore): follows 71 of 78 (91%, range 83 to 96), wrongly follows 36 of 39. It still reads the ship table (88 right per 100 past emails). It has not run on the test weeks.
- Is the model too small? Not for following notes: “customer blocked” went from 0 of 13 to 13 of 13. Open: can it learn which notes to ignore.
- The trained model reads the ship table: with shuffled rows it still finds the most profitable ship 90% of the time.
- Forgetting: retraining without replay had one bad week in world 1 (about 6 fewer right per 100). Not in world 2.
- The data is simulated. Shipping experts have not checked it yet.
- Internal names, left chart top to bottom: V1, V2-r, V4a-r, V4b-r with replay, B3, B4. Note test: before = try 4, new = try 6b (results/brain2_try6b_gates.json). Full report: docs/STATUS_EXT.md.
```
