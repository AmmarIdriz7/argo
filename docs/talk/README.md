# The final talk: start here

Talk: Tue 1 Dec 2026. 5 minutes + 1 minute of questions. Presenters: Ammar, Paul, Anton.

## Links

| What | Where |
|---|---|
| **The slides (work on these)** | https://claude.ai/artifact/KdyUh2hf8VuR8VzMMLm2CD (light version, Berkeley colors) |
| Older dark version (same story, one slide less) | https://claude.ai/artifact/EkDipk2FRsGscLCeAhWn4p |
| The story, slide by slide, with who says what | [`storyline.md`](storyline.md) |
| Source files of the slides | [`deck-light/project/`](deck-light/project/) (one HTML file per slide, speaker text at the end of each file) |
| The plan for the system and the night run | branch `fresh/model-first`: [`docs/plans/fresh-start-27nov.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/docs/plans/fresh-start-27nov.md) and [`docs/plans/fresh-build-design.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/docs/plans/fresh-build-design.md) |
| Status and questions for the team | https://github.com/AmmarIdriz7/argo/issues/1 |
| The demo | https://argo-outlook.vercel.app (Argo inside a mail program: click what pulses. Still plays the runs of 24 Nov. Code: branch `e/demo-outlook`, `viewer/outlook/`) |
| The older map demo | https://argo-harbor.vercel.app (still shows the system of 24 Nov) |
| What the professor expects | the official assignment text, in issue #1 |

The slide links only open for you after Ammar has shared the deck with you in Claude.

## How to work on it

- **Comment on a slide:** open the slides link and write your comment there, or write it in issue #1.
- **Change the text of a slide:** edit the file in `deck-light/project/slides/` on the branch
  `talk/final-presentation`, push, and tell Ammar. He publishes the new version. Your speaker text is inside
  `<aside>` at the end of each slide file.
- **Do not put results in yet.** Every result on the slides is the placeholder **X** until the night run is in.

## Open points

1. **Paul:** did the industry experts check the generated emails, or did they only explain how the work is done?
   The slides now say "built from calls with people in the industry". We say "validated" only if you confirm it.
2. **Everyone:** the talk text adds up to about 5:50. The limit is 5:00. We have to cut about 50 seconds.
3. **Everyone:** the rubric asks for 4 to 5 main slides. We have 7 plus cover and thank-you.
4. Sign up for the talk by Mon 30 Nov, noon. Share the slides (PDF or Google Slides) by 8:00 am on the day.
5. After the night run: replace every X, draw the bars to scale, rebuild the demo so it says "context".

## Why we start fresh (short)

Full text: section 3 of [`fresh-start-27nov.md`](https://github.com/AmmarIdriz7/argo/blob/fresh/model-first/docs/plans/fresh-start-27nov.md).

**The problem in the old runs.** We asked the model the calculator's own question: "which ship is best?". The
calculator's ship was right in 591 of 727 training emails, so the model learned to copy the calculator. It
learned nothing about the 98 emails where the calculator is wrong, and those are the only ones that matter.

| What went wrong | What the new plan does |
|---|---|
| The weights learned "take the calculator's ship". | The calculator is hidden. The model never sees money. It answers two yes/no questions: "May we take this request?" and "Is this ship allowed?". Copying is impossible. |
| Notes reached a model that could not read them, and corrections came without a reason. | Before work starts, the model practices reading a note and applying it. Every correction carries its reason. Notes sit on cards (one per customer, port, ship), so a note only shows up for its own email. |
| Weekly training was watered down: in one week, 9 corrections among 99 examples. | Weekly training is only about the cards. One note gives dozens of training cases. |
| The model had to count (ship age, distance). | The calculator counts and hands over words ("16 years: more than 15"). The model only reads. |
| A "code solution" applied the rules without any learning. | Out of the project. The course is about context and weights, so the model must decide. The calculator is the only baseline. |

**Why a clean branch and not a repair.** The question the model is asked changed, so the old adapters, the old
training data and the old results cannot be reused or compared. The old branch `d/overnight-3b` stays untouched
as the record.

**State of this.** These fixes are in the plan and the build design. Nothing of it is built or measured yet. The
build and the first run are planned for the night of 28 Nov.
