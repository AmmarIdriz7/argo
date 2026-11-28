# The final talk: storyline

State of 28 Nov 2026. This matches the light deck (https://claude.ai/artifact/KdyUh2hf8VuR8VzMMLm2CD).
Links and how to work on it: [`README.md`](README.md).

## The story in one sentence

Ship operators decide with context that lives in people's heads, and that context keeps changing. Argo is an
agent that takes the operator's corrections, keeps them as context at once, and turns them into habits every week.

## The order of the story

1. The business case: operators need context, and the world changes.
2. Argo, the agent: what it does, shown in the demo.
3. Under the hood: one decision per email, and a loop that learns.
4. The continual learning system: context, habits, replay, and five more course ideas.
5. How it performs.
6. What we learned.

We say "context", not "notebook". All data is synthetic, built from about ten real example emails and calls with
people in the industry; we say so on the slides.

## The slides

| # | Slide | Title on the slide | On the slide | Who | Time |
|---|---|---|---|---|---|
| 1 | Cover | Argo | Title, all three names, course, date | all | 0:05 |
| 2 | What is Argo about? | Argo helps ship operators pick the right ship, and keeps learning on the job. | The business case, the simulated company, synthetic data | Paul | 0:45 |
| 3 | Argo at work | One email, one correction, one lesson: live at argo-outlook.vercel.app. | Screenshot of the demo and three steps | Paul | 0:40 |
| 4 | Under the hood | Every email is one decision, and a loop learns from it. | Email → calculator → context → model → operator, and the loop back: context at once, habits weekly | Ammar | 1:00 |
| 5 | The continual learning system | Three ideas from the course do the learning in Argo. | Context, habits, replay. Two time scales: remember quickly in context, integrate slowly into the weights | Ammar | 0:50 |
| 6 | Course concepts at work | Five more ideas from the course, built into Argo. | Five small pictures: distribution shift, learning from feedback, external tool, isolation, inspect and edit | Ammar | 0:25 |
| 7 | How it performs | Argo learns the rules the calculator does not know. | Bars: calculator alone, context, habits, context + habits. All numbers are X until the run is in | Anton | 1:20 |
| 8 | What we learned | Keeping a model learning on the job takes two memories and a tool. | Three lessons | Anton or Ammar | 0:45 |
| 9 | Thank you | Thank you. Questions? | Names, demo link | all | |
| B1 | Backup: the data | The 98 hard emails come from six kinds of rules, and none of them is about money. | Bar chart of the six kinds of rules | Paul | |
| B2 | Backup: training | The model is trained with supervision, in three steps. | How we train | Ammar | |

Total talk text: about 5:50. The limit is 5:00, so about 50 seconds have to go.

## Questions: who answers what

Paul: the data and the simulated company. Ammar: the training. Anton: the numbers.
