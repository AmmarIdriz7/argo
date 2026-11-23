# Argo Harbor: the clickable map demo

Built in the night of 23 Nov 2026 on branch `e/demo-map` (worktree `/Users/ammaridriz/argo-demo`). Not pushed, not merged, not published. The plan was `docs/plans/demo-map.md`. The night log with every decision is `docs/DEMO_STATE.md`.

## 1. What it is

Argo Harbor is one web page with a pixel map of the Atlantic and our ships on it. You click through 7 short chapters and see Argo answer real emails from our runs, get corrected by the person, and learn (or not). After the story you can open every one of the 331 emails yourself, look at the scores, or play the person.

It is a **replay**. No model runs. Every answer, reply, note and number on the page comes from a finished run folder of world ext-1.

![The note from a correction removes two ships](../results/demo/ch2-correction-note-removes-ships.png)

More pictures: `results/demo/` (one per chapter, and free play).

## 2. How to open it, how to rebuild it

**Open:** double-click `viewer/demo/index.html`. It works offline in Chrome. No server, no install. The old play pages (`viewer/index.html`, `viewer/ext.html`) have a link to it.

Best window: 1280 x 720 or larger. From 1600 px width everything is drawn one step bigger. Smallest window that works: 1100 x 650 (tight, see section 5).

**Rebuild** (only needed when runs, story text or the map change):

```
make demo-map     # the pixel map: viewer/demo/mapdata.js  (from data/map/ and configs/demo_ports.yaml)
make demo         # the data: viewer/demo/data.js          (from runs/ and configs/demo.yaml, demo_story.yaml)
make demo-shots   # about 140 screenshots into results/demo_shots/ (not in git)
```

- `make demo` needs the 13 run folders. They are in `runs/` of this worktree (not in git). If they are somewhere else: `make demo DEMO_RUNS=<folder>`.
- `make demo` checks 276 numbers and facts against the run files before it writes anything (`expect:` in `configs/demo.yaml`). If one differs it stops and names it. Then the runs are not the ones the story was written for. Do not change the expected number to make it pass.
- Story text is in `configs/demo_story.yaml`. Numbers are written as placeholders like `{calc.stream.top1}`; the builder fills them. A number typed by hand stops the build.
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

A link can open any step: `index.html?c=2&b=9` is chapter 2, step 9. `?static=1` turns all animation off.

**Talk track.** The story has 67 steps. Nobody has timed it with a real speaker yet. Reading every line aloud will take longer than 4 minutes, so say one sentence per chapter and click through the rest:

| Chapter | Say |
|---|---|
| 0 Title | "This is a made-up shipping company. Emails ask for ships. Argo suggests one, a person accepts or corrects. Argo has two memories: a notebook it reads, and the model's weights." |
| 1 The job | "Most days the best-paying ship, line A, is right. Always taking line A is right on 69.8% of the 331 emails. That is our bar to beat." |
| 2 A correction | "The person explains a rule. It goes into the notebook. Six days later the note removes the two old ships and Argo is right. The calculator and the small model are wrong: the model had the same note in its prompt and did not follow it. In a separate test it followed a note in 40 of 78 cases." |
| 3 A port closes | "News closes Alexandria. With the note applied by simple code, Argo declines: right on 20 of 20 such emails. The calculator 0 of 20, the model reading the notebook 7 of 20. When the port reopens, the old note is retired." |
| 4 The silent habit | "One customer stops taking ships with a scrubber and never says why. The person only says 'No. Take Vasa Trader', 16 times. No version that learns from corrections picks it up. This belongs into the weights." |
| 5 Retraining | "Retraining every week without replaying old emails broke one week: 6 of 36 right, against 30 of 36 with replay. In our second world it did not happen (+0.6 points, range −1.3 to 2.3). So we call it one event, not a proven effect." |
| 6 What we found | "Notebook plus simple code: +11.5 points over the calculator (range 6.3 to 16.6, n = 331); in the second world +3.9 (range −0.6 to 8.4), not clear. It is marked EXTRA because we built it after our first results. Then: try it yourself." |

For a short slot: chapters 0, 2 and 6 carry the main point. Jump with the keys 0, 2, 6.

Good things to show after the story: free play in week 6 with "Retrained weekly, no replay" (a row of hollow squares), and one round of "play as the person".

## 4. What is real and what is decoration

**Real (from files):**
- Every email, ship table, answer of Argo, reply of the person, notebook entry, news text and memo: from the run logs and the world, shown word for word.
- Every number: from `scores.json`, `log.jsonl` or `results/brain2_obey_compare.json`, or computed by `argo.eval.metrics`. Each has its n next to it or in its tooltip. Under n = 20 the page says "too few to trust".
- Which ship is at which port: from the fleet table Argo sees. A ship is drawn at the port where it is free or will be free. A dim ship is busy.
- The order on screen: email, table, Argo's answer, then the reply and the right answer. Nothing shows right or wrong before the reply. A check goes through all 331 emails times 6 versions for this.

**Decoration:**
- Sailing ships, the dotted sea routes and the flying envelope. Routes are the shortest way over our pixel sea, not real shipping lanes.
- The coast is real (Natural Earth, public domain) but turned into coarse pixels. Narrow straits and rivers were opened by hand so that all ports connect. Port places are typed from memory and are right to about one map cell.
- The faces (lighthouse, compass, person, calculator, robot, notebook, brain) and all other art. We drew all of it ourselves as small text grids in `viewer/demo/js/sprites.js`. Fonts: Pixelify Sans and VT323 (both under the SIL Open Font License, files in `viewer/demo/fonts/`).
- The narrator's sentences. They are ours. Their numbers are filled in by code.

**Honest marks on the page:**
- "Notebook + simple code" always carries the tag **EXTRA**: built after our first results, so not in the plan.
- Chapter 4 tells the audience about the silent habit with a lock and the words "Argo cannot see this". It is the only place where the page tells something hidden.

## 5. What was cut, what is weak, what was not checked

**Cut:**
- Busy ships drawn along their way by time (a stretch goal). A busy ship waits dim at the port where it will be free.
- Sound, publishing the page, and Paul's world: left for Ammar to decide, as the plan says.

**Weak:**
- At the smallest window (1100 x 650) the side panel is tight. In free play you see the table head and the six compare chips; the ship rows need the scroll bar.
- After a ship has sailed, it jumps back to its port. The fixed picture of that step shows the fleet as the table says.
- The whole-map view leaves a blue column on the left, used for a legend.
- Notebook examples are the exact notes of the run. They are long and use run words ("ballast", "operator"). Tooltips explain these words.
- More code than planned: 3,482 lines of JavaScript (aim: about 2,800; 189 of them are the animation check) and 857 lines of Python for the two builders (aim: under 600).
- 67 steps instead of "about 45". See the talk track.

**Checked tonight:**
- `make check`: 354 tests pass. `make demo`: 276 checks against the run files pass; two builds give the same bytes.
- Self-test in the page, 10 items: all 67 story steps render; all 331 emails times 6 versions render step by step (9,516 screens); a sea path exists for all 501 port pairs the emails need; sprites are well formed; no text is cut off at 1280 x 720; nothing shows right or wrong before the reply; no console warning; timeline, scores and About render; play as the person shows nothing before the pick; every mode reaches every other mode with keys only and with clicks only.
- Animation check: the page plays all 67 steps with animation (once with one press, once with two quick presses), a walk through free play and one pick, and compares each end picture with the fixed picture: 146 steps, no difference. Also with reduced motion (nothing moves). Also once in real time with the browser's own frame timer (124 s, no difference). When idle only the sea shimmer redraws, twice a second.
- Looked at by Claude: every story step as a picture at 1280 x 720, one step per chapter and each mode at 1920 x 1080, six screens at 1100 x 650.
- No network request in the page files (no `http`, no `fetch`, no modules). `argo-sim/`, `sim-ext/`, `schemas.py`, `interfaces.py`, `src/argo/context` and `src/argo/models` are unchanged.

**Not checked:**
- **Safari.** Only Chrome was used.
- **A real projector**, and whether the text is readable from the back of our room.
- **A person.** Nobody has clicked through it by hand. Keys and clicks were sent by the checks. Nobody has watched the animations with their eyes: the checks compare end pictures, not how the movement looks.
- **A second person reading it cold.** We do not know yet if someone who never saw the project understands it.
- Hover tooltips with a real mouse. The play button in free play with real waiting times.
- The 4-minute talk with a real speaker.
- Port places against a real map (Amsterdam, Riga and Abidjan are the least sure).

## 6. Ideas for later

- Paul's world (course-1.0) as a second story file: the code reads the story from `configs/demo_story.yaml`, so it needs a second config and its runs.
- Publish the page (it is a folder of static files, 1.4 MB).
- Sound, if it fits the room.
- Busy ships along their way.
- A shorter story file for a 2-minute slot.
- When the 3B brain gets better (`docs/plans/overnight-3b.md`), build the data again with the new run ids in `configs/demo.yaml`. The 276 checks will then name every number in the story that changed.
