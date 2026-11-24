# Tuesday 24 Nov: 3 slides for the studio critique

Deck: https://claude.ai/artifact/79itsVXW7r5WGXXGhs1gu7 . Presenter guide for Paul and Anton (who says what, tips, answers): https://claude.ai/artifact/BbmzkVqpxUbn1wo4EAYqJw . Demo: https://argo-harbor.vercel.app .

This page is a copy of the speaker notes of the live deck, taken on 23 Nov in the evening. The deck was rebuilt on 23 Nov (`docs/AI_USE_LOG.md` on branch `d/colab-check`): three slides, plain words, four versions, and no "simple code" version, because the course is about context and weights. If the deck and this page differ, the deck is right.

The story in one line: **training the weights lifts the model from 21 to 60 right ships per 100 just after a change. It does not learn the changes yet, with the notebook or with weekly retraining. Getting above the calculator with notebook and weights is our goal for the final.**

Slide 3 has one chart. New test-week runs with four quick fixes are planned for the night of 23 to 24 Nov (`docs/plans/night-23nov.md`). If they change the bars "+ notebook" or "+ weekly retraining", the slide and this page are updated in the morning.

The questions for the professor are not on the slides any more. The list is in `docs/tuesday/questions.md`.

## Slide 1. What this is about

Title on the slide: **Can an AI assistant keep learning on the job?**

```
SAY (about 25 seconds):
“Argo is an AI assistant for a shipping company. Emails ask for a ship. Argo suggests one, and a person accepts or corrects it. But the world keeps changing, so a model trained once is soon wrong. Our question: when a person corrects Argo, where should that lesson go? Into a notebook that Argo reads? Or into the model’s weights, by retraining every week?”
```

## Slide 2. How we test it

Title on the slide: **We built a simulated shipping company, so we know the right ship for every email**

```
SAY (about 30 seconds):
“We built a simulated shipping company, so we know the right ship for every email. Argo learns from six months of past emails. Then come eight test weeks where things change: a port closes, a customer adds a rule, new ships arrive. We compare four versions: a calculator that never learns, a trained model, the model with a notebook, and the model retrained every week.”

IF ASKED:
- Two test worlds with different emails. Each has about 300 normal emails and 600 emails around the changes.
- Model: Qwen2.5 3B, on a laptop.
- We also ran notebook and retraining together. It is at the calculator’s level too (60.2).
- Predictions for both test worlds were written before the runs.
```

## Slide 3. What we found so far

Title on the slide: **Training lifts the model from 21 to 60. It does not learn the changes yet.**

```
SAY (about 30 seconds):
“This is the result: right ships per 100 emails, just after something changed. Untrained, the model gets 20. Trained, it gets 60, the same as the calculator. So training works. But the notebook and weekly retraining add nothing yet. Our goal for the final: get above the calculator. The limit is 87.”

IF ASKED:
- The chart is test world 1, 600 test emails around the changes. Training lifts the model by 38.8 points, range 32.3 to 45.2.
- Test world 2 (no untrained run there): trained 58.7, + notebook 56.7, + weekly retraining 59.0, calculator 59.8, limit 85.8.
- WHY IS THERE NO GAIN? In the past emails the most profitable ship is right 4 times in 5. The model learned that habit. Notes and corrections have to win against it, and so far they lose.
- Why does the notebook not help? The model followed a note only 1 time in 2 (40 of 78 in a test with made-up notes). We also showed it notes that were not about the email, so it learned to skip notes. A newer training try follows 71 of 78, but it also follows 36 of 39 notes it should ignore.
- Why does weekly retraining not help? A new rule is in only about 4 of the 35 new emails a week, and each is used once. That is too little to move the model.
- OUTLOOK, UNTIL WE SUBMIT: Notebook: the model gets only the notes about this email, and we train it to ignore notes that do not apply. Weights: every correction is used 10 times in the weekly retraining, and we train more on the exceptions. Every result is repeated in the second test world. If it still does not beat the calculator, the paper explains why with these numbers.
- Is the model too small? Not for following notes: “customer blocked” went from 0 of 13 to 13 of 13 in that test.
- The trained model reads the ship table: with shuffled rows it still finds the most profitable ship 90% of the time.
- Forgetting: retraining without replay had one bad week in world 1 (about 6 fewer right per 100). Not in world 2.
- The data is simulated. Shipping experts have not checked it yet.
- Internal names, top to bottom: V1, V2-r, V4a-r, V4b-r with replay, B3, B4. Full report: docs/STATUS_EXT.md.
```
