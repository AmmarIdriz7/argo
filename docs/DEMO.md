# Argo Harbor: the clickable map demo

Built in the night of 23 Nov 2026 on branch `e/demo-map` (worktree `/Users/ammaridriz/argo-demo`). Pushed, not merged. Public online since 23 Nov (see section 2). The plan was `docs/plans/demo-map.md`. The night log with every decision is `docs/DEMO_STATE.md`.

## 1. What it is

Argo Harbor is one web page with a pixel map and our ships on it. It has two parts.

**The short tour** is what the page opens with. It is for people who do not know the project. One path, one Next button, 15 steps. It is half game, half product demo: next to the pixel map there is a mail program, as a mock-up of how Argo could look in real work.

- On the left of the mail program: the list of the emails of that day (real senders, times and subjects).
- On the right: the open email with its exact text.
- Under the email: Argo, the assistant. It has a button "Draft reply". Then the email folds to its first lines and Argo shows its draft, which is typed on screen. The person has two buttons, "Send" and "Edit draft". After a correction Argo shows the note it wrote into its notebook. Six days later it shows that note first, and the two ships the note rules out.
- It is kept light on purpose: one new thing per step. The list of emails is one quiet line per email. The ship list is only there when the notebook takes ships out.
- In the top bar: the path of four steps, the step of the moment in gold. 1 An email comes in. 2 Argo drafts the reply. 3 A person checks the draft. 4 Argo remembers.

The buttons in the mail program work like Next: a click goes one step on. What happens then is what happened in the run.

The tour plays the four steps twice with the same customer. The first time Argo's draft is wrong and the person edits it. Six days later the note from that correction makes the draft right, and the person sends it as it is. Then one result (two bars), one step on what does not work yet (the second memory), and the end.

![Argo's draft under the real email](../results/demo/tour-argo-drafts.png)

![The correction goes into the notebook](../results/demo/tour-argo-remembers.png)

![Six days later the note is used](../results/demo/tour-next-time-right.png)

**The full version** is for people who want everything: a story in 7 chapters, every one of the 331 emails for six versions of Argo, the scores, and "play as the person". The tour has a small link to it at the top right ("all details") and a button on its last card.

It is a **replay**. No model runs. Every answer, reply, note and number on the page comes from a finished run folder of world ext-1.

More pictures: `results/demo/` (six of the tour, one per chapter of the full story, and free play).

## 2. How to open it, how to rebuild it

**Online:** https://argo-harbor.vercel.app (public since 23 Nov 2026, see below).

**Open:** double-click `viewer/demo/index.html`. It works offline in Chrome. No server, no install. The old play pages (`viewer/index.html`, `viewer/ext.html`) have a link to it.

Best window: 1280 x 720 or larger. From 1600 px width everything is drawn one step bigger. Smallest window that works: 1100 x 650 (tight, see section 5).

**Rebuild** (only needed when runs, story text or the map change):

```
make demo-map     # the pixel map: viewer/demo/mapdata.js  (from data/map/ and configs/demo_ports.yaml)
make demo         # the data: viewer/demo/data.js          (from runs/ and configs/demo.yaml, demo_story.yaml)
make demo-shots   # about 140 screenshots into results/demo_shots/ (not in git)
```

- `make demo` needs the 13 run folders. They are in `runs/` of this worktree (not in git). If they are somewhere else: `make demo DEMO_RUNS=<folder>`.
- `make demo` checks 316 numbers and facts against the run files and the results files before it writes anything (`expect:` in `configs/demo.yaml`). If one differs it stops and names it. Then the runs are not the ones the story was written for. Do not change the expected number to make it pass.
- Story text is in `configs/demo_story.yaml`: the part `tour` is the short tour, `chapters` is the full story. Numbers are written as placeholders like `{calc.stream.top1}`; the builder fills them. A number typed by hand stops the build.
- Publish again after a change: `cd viewer/demo && vercel deploy --prod`. The folder is linked to the Vercel project `argo-harbor` in Ammar's own account (the link is the folder `viewer/demo/.vercel`, not in git). Without `--prod` you get a preview address that only works when signed in. Only the files of `viewer/demo/` are sent. To take the page offline: `vercel remove argo-harbor`.
- Checks: `make check` runs all tests. Two of them open the page in headless Chrome: the self-test (`?selftest=1&static=1`) and the animation check (`?animtest=1&frames=timer`). One more check runs by hand, about 2 minutes: `.venv/bin/python scripts/polite.py -- node scripts/demo_real.js` (the animation check in real time).

## 3. How to present it

**Keys**

| Key | Does |
|---|---|
| → , Space, Enter, or a click on the text box | next step. If text is still typing or something still moves, the first press finishes it. |
| ← | back one step |
| 0 to 6 | jump to a chapter |
| F / S / Q | free play / scores / play as the person |
| A or ? | About: where the numbers come from |
| E / T / N | the tab Email / Ships / Notebook |
| Esc | close a card or a page |

In the short tour only next and back work (→, Space, Enter, ←, or the buttons). The other keys are for the full version.

A link can open any step: `index.html?t=5` is step 5 of the tour (the title is 1). `index.html?mode=story` is the full story, `index.html?c=2&b=9` its chapter 2, step 9. `?static=1` turns all animation off.

**For a talk: use the short tour.** Click Start, then Next. Each step has one sentence on screen. You can read it aloud or say it in your own words. It takes about 2 to 3 minutes. Nobody has timed it with a real speaker yet.

What to say, if you want one line per part:

| Tour steps | Say |
|---|---|
| 1 to 3 | "This is the inbox of a shipping company. Argo, an AI assistant, drafts the reply to each email: which ship we offer. A person checks the draft before it is sent. The problem: a model does not learn from a correction by itself." |
| 4 to 7 | "First email. Argo's draft offers the ship that earns most. The person says no: this customer only takes young ships. The reply goes out with the other ship, and Argo writes the rule down." |
| 8 to 12 | "Six days later, the same customer. Argo reads its notebook first, drops the two old ships, and the person sends the draft as it is. Without the notebook the draft would be wrong again." |
| 13 | "On all 331 test emails: 69.8% right without memory, 81.3% with the notebook. In our second test world the gain was smaller and not clear. And we built this version after our first results." |
| 14 to 15 | "Some habits nobody explains. For those we retrain the model itself. That part does not work yet: 0 of 29." |

**Talk track for the full story.** The story has 68 steps. Nobody has timed it with a real speaker yet. Reading every line aloud will take longer than 4 minutes, so say one sentence per chapter and click through the rest:

| Chapter | Say |
|---|---|
| 0 Title | "This is a made-up shipping company. Emails ask for ships. Argo suggests one, a person accepts or corrects. Argo has two memories: a notebook it reads, and the model's weights." |
| 1 The job | "Most days the best-paying ship, line A, is right. Always taking line A is right on 69.8% of the 331 emails. That is our bar to beat." |
| 2 A correction | "The person explains a rule. It goes into the notebook. Six days later the note removes the two old ships and Argo is right. The calculator and the small model are wrong: the model had the same note in its prompt and did not follow it. In a test with made-up notes this model followed 40 of 78. After our first results we trained a model to follow notes. It followed almost every note, also ones that did not apply: on the stream emails it said no ship on 236 of the 277 emails it answered. That run is not in the replay." |
| 3 A port closes | "News closes Alexandria. With the note applied by simple code, Argo declines: right on 20 of 20 such emails. The calculator 0 of 20, the model reading the notebook 7 of 20. When the port reopens, the old note is retired." |
| 4 The silent habit | "One customer stops taking ships with a scrubber and never says why. The person only says 'No. Take Vasa Trader', 16 times. No version that learns from corrections picks it up. This belongs into the weights." |
| 5 Retraining | "Retraining every week without replaying old emails broke one week: 6 of 36 right, against 30 of 36 with replay. In our second world it did not happen (+0.6 points, range −1.3 to 2.3). So we call it one event, not a proven effect." |
| 6 What we found | "Notebook plus simple code: +11.5 points over the calculator (range 6.3 to 16.6, n = 331); in the second world +3.9 (range −0.6 to 8.4), not clear. It is marked EXTRA because we built it after our first results. The small model of the replay did not follow its notebook. After our first results we trained it to follow notes. Then it followed almost every note: on the stream emails it said no ship on 236 of the 277 emails it answered. Weekly retraining fixed that: with this model, notebook + weekly retraining got 240 of 331 right, the calculator 231 of 331 (+2.7 points, range −1.8 to 7.6, not clear). These runs are not in the replay. Then: try it yourself." |

For a short slot: chapters 0, 2 and 6 carry the main point. Jump with the keys 0, 2, 6.

Good things to show after the story: free play in week 6 with "Retrained weekly, no replay" (a row of hollow squares), and one round of "play as the person".

## 4. What is real and what is decoration

**Real (from files):**
- Every email, ship table, answer of Argo, reply of the person, notebook entry, news text and memo: from the run logs and the world, shown word for word.
- Every number: from `scores.json`, `log.jsonl`, `results/brain2_obey_compare.json`, `results/brain2_try6b_gates.json` or `results/night2_facts.json` (a copy of the file on branch `d/overnight-3b`), or computed by `argo.eval.metrics`. Each has its n next to it or in its tooltip. Under n = 20 the page says "too few to trust".
- Which ship is at which port: from the fleet table Argo sees. A ship is drawn at the port where it is free or will be free. A dim ship is busy.
- The order on screen: email, table, Argo's answer, then the reply and the right answer. Nothing shows right or wrong before the reply. A check goes through all 331 emails times 6 versions for this.

**Decoration:**
- Sailing ships, the dotted sea routes and the flying envelope. Routes are the shortest way over our pixel sea, not real shipping lanes.
- The coast is real (Natural Earth, public domain) but turned into coarse pixels. Narrow straits and rivers were opened by hand so that all ports connect. Port places are typed from memory and are right to about one map cell.
- The faces (lighthouse, compass, person, calculator, robot, notebook, brain) and all other art. We drew all of it ourselves as small text grids in `viewer/demo/js/sprites.js`. Fonts: Pixelify Sans and VT323 (both under the SIL Open Font License, files in `viewer/demo/fonts/`).
- The narrator's sentences. They are ours. Their numbers are filled in by code.
- **The mail program of the tour is a mock-up.** No such program exists. In the runs Argo answers with a ship, and the person accepts or changes that ship in a short text. Nothing is drafted as a letter and nothing is sent. From the run files: the list of emails, the text of the open email, Argo's ship, the ships a note removed, which button the person "pressed" (accepted or changed), the person's words, the note, the number of notes. Ours: the letter around the ship ("Dear Rita, we can offer our ship ... for this cargo."), the buttons, the marks DRAFT and SENT, the stamps APPROVED and CORRECTED (the full version says ACCEPTED and CHANGED), Argo's short lines ("Here is my draft. Send it, or edit it."), and the first name in the greeting (taken from the sender's address).
- The title card of the tour says "shown in a mock-up of a mail program". Step 5 says: "Its real answer is the ship. The letter around it is a fixed text."
- In the open email the customer's name is marked in gold. That is a reading aid of ours.

**Honest marks on the page:**
- In the full version "Notebook + simple code" always carries the tag **EXTRA**: built after our first results, so not in the plan.
- In the short tour the version names are left out to keep it simple. The tour shows the EXTRA version. It says so at the one step with numbers (step 13): the bar has the tag, and the text says "we built this version after our first results". Step 9 says that simple code applies the notes. Step 13 also says that the gain was smaller and not clear in the second world, and step 15 says that the second memory does not work yet.
- Chapter 4 tells the audience about the silent habit with a lock and the words "Argo cannot see this". It is the only place where the page tells something hidden.

## 5. What was cut, what is weak, what was not checked

**Cut:**
- Busy ships drawn along their way by time (a stretch goal). A busy ship waits dim at the port where it will be free.
- Sound and Paul's world: left for Ammar to decide, as the plan says.

**Weak:**
- At the smallest window (1100 x 650) the side panel is tight. In free play you see the table head and the six compare chips; the ship rows need the scroll bar.
- After a ship has sailed, it jumps back to its port. The fixed picture of that step shows the fleet as the table says.
- The whole-map view leaves a blue column on the left, used for a legend.
- Notebook examples are the exact notes of the run. They are long and use run words ("ballast", "operator"). Tooltips explain these words.
- More code than planned: 3,828 lines of JavaScript (aim: about 2,800; 195 of them are the animation check) and 925 lines of Python for the builders (aim: under 600).
- The tour at the smallest window (1100 x 650): the email and Argo's part do not fit under each other. The right side of the mail program then scrolls to its end, so the newest thing Argo shows is in view.
- While Argo works, only the first three lines of the email are in view (it folds and fades). The whole text is in view at the step before, and in the full version (tab Email).
- In the tour's first email you no longer see the ship Argo did not pick until the person names it ("KW instead"). The map shows both ships, A and B.
- In the tour the map is the narrow part now (43% of the width).
- 68 steps instead of "about 45" (67 until 23 Nov, then one more for try 6b, the model trained to follow notes). See the talk track.

**Checked (night of 23 Nov, again after the short tour was added on 23 Nov afternoon, and the tests again on 24 Nov after the try 6b stream runs were added):**
- The short tour: self-test item 11 (every step renders, nothing is cut off at 1280 x 720, nothing shows right or wrong before the reply, the bars carry the EXTRA tag). The animation check plays the tour too, with the typed draft. Claude looked at every tour step as a picture at 1280 x 720, five at 1920 x 1080, four at 1100 x 650.
- `make check`: 360 tests pass. `make demo`: 316 checks against the run files and the results files pass; two builds give the same bytes. The four places that tell about try 6b were looked at as pictures, 1280 px wide (chapter 2 step 13 and chapter 6 step 5 at 1280 x 720, Scores, About).
- Self-test in the page, 11 items (item 11 is the tour, see above): all 68 story steps render; all 331 emails times 6 versions render step by step (9,516 screens); a sea path exists for all 501 port pairs the emails need; sprites are well formed; no text is cut off at 1280 x 720; nothing shows right or wrong before the reply; no console warning; timeline, scores and About render; play as the person shows nothing before the pick; every mode reaches every other mode with keys only and with clicks only.
- Animation check: the page plays all 68 steps with animation (once with one press, once with two quick presses), a walk through free play and one pick, and compares each end picture with the fixed picture: 182 steps with the tour, no difference. Also with reduced motion (nothing moves). Also once in real time with the browser's own frame timer (154 s, no difference). When idle only the sea shimmer redraws, twice a second.
- Looked at by Claude: every story step as a picture at 1280 x 720, one step per chapter and each mode at 1920 x 1080, six screens at 1100 x 650.
- No network request in the page files (no `http`, no `fetch`, no modules). `argo-sim/`, `sim-ext/`, `schemas.py`, `interfaces.py`, `src/argo/context` and `src/argo/models` are unchanged.

**Not checked:**
- **Safari.** Only Chrome was used.
- **A real projector**, and whether the text is readable from the back of our room.
- **A person.** Nobody has clicked through it by hand. Keys and clicks were sent by the checks. Nobody has watched the animations with their eyes: the checks compare end pictures, not how the movement looks.
- **A second person reading it cold.** The short tour was made for exactly this reader, after Ammar found the first version too hard to follow. But nobody from outside has tried the tour yet.
- Hover tooltips with a real mouse. The play button in free play with real waiting times.
- The 4-minute talk with a real speaker.
- Port places against a real map (Amsterdam, Riga and Abidjan are the least sure).

## 6. Ideas for later

- Paul's world (course-1.0) as a second story file: the code reads the story from `configs/demo_story.yaml`, so it needs a second config and its runs.
- Sound, if it fits the room.
- Busy ships along their way.
- The tour uses one example (the age rule of Anatolia Steel). A second tour with the closed port could be added as one more list in `configs/demo_story.yaml`.
- When the 3B brain gets better (`docs/plans/overnight-3b.md`), build the data again with the new run ids in `configs/demo.yaml`. The 316 checks will then name every number in the story that changed.
- **Try 6b and its stream runs are on the page, but not as runs.** Try 6b is a model trained to follow notes. In the test with made-up notes it follows 71 of 78 (the model of the replay: 40 of 78), and 36 of 39 notes it should ignore (before 6 of 39). On the stream emails of world ext-1, with only the notes about each email, it said "no ship" on 236 of the 277 emails it answered, and it was right on 155 of 600 emails just after a change (25.8%; the calculator 357 of 600). Run `ext1-v4a-n6b-full`. With weekly retraining (every correction used 10 times) it got 240 of 331 right on the stream, the calculator 231 of 331: +2.7 points, range −1.8 to 7.6, not clear. Run `ext1-v4c-n-s10-full`. We made these runs after our first results. Their folders are not in this worktree, so the replay still shows the old model. Where the page says it: the finding step of chapter 2 (`index.html?c=2&b=13`), finding two of chapter 6 in two steps (`index.html?c=6&b=4` and `b=5`), a table "The test with made-up notes" on the Scores page, and About under Limits (two items). They take the counts from `results/brain2_obey_compare.json`, `results/brain2_try6b_gates.json` and `results/night2_facts.json` (`facts.obey`, `facts.fooled`, `facts.obey_new`, `facts.fooled_new`, `facts.night2`; 42 checks). The builder stops if the calculator run in `results/night2_facts.json` gives other counts than in the replay. The short tour is unchanged. To show a night run as a run: copy its folder into `runs/` and add it to `systems:` in `configs/demo.yaml`.
