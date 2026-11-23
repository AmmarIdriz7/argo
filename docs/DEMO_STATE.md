# Demo build: state

The night log of the build of "Argo Harbor" (`docs/plans/demo-map.md`). One line per step when it starts and when it ends, and every decision where the plan was silent or wrong. Times are local (PST).

## State in the morning (written 04:43, Mon 23 Nov)

- **The demo is built.** Open `viewer/demo/index.html` by double-click. What it is, how to present it and what is weak: `docs/DEMO.md`.
- Steps 0 to 6 and 8 of the plan are done, and from step 7 "play as the person" and the drier land colour. Not done from step 7: busy ships drawn along their way by time.
- The build took about 3 hours (01:56 to 04:43), not the planned 8. 9 commits on `e/demo-map`, nothing pushed, nothing published.
- No model job was started by this build. `pgrep -fl guard.py` showed no model job at any gate, so the two-agents-at-once start (steps 1 and 2) broke no rule. From step 3 on one agent worked at a time.
- **For Ammar to do:** click through it once by hand in Chrome, and once in Safari. Nobody has watched it with their eyes yet (see "Not checked" in `docs/DEMO.md`).

## How it is built

- Started Mon 23 Nov 2026, 01:56, by Ammar ("run this") from the planning session.
- **Decision:** the build runs from the planning session, not from a new terminal. Opus agents build the steps one after another. The lead session checks every gate itself (`make check`, the gate of the step, the pictures) and makes the commits. Why: a session cannot open a second interactive session, and this way every gate is checked by someone who did not write the code.
- **Decision:** steps 1 and 2 are built at the same time by two agents (the plan allows it: the map builder can be given away). Only while no model job runs. From step 3 on, one agent at a time.
- **Decision:** the lead added the three Makefile targets and the `.gitignore` line in step 0, so the two agents do not both edit the Makefile.

## Laptop at the start (`scripts/polite.py --ready`, 01:56)

```
NO  memory: 4.8 GB free, need 8.0 GB (a model job and the demo build together)
NO  power: ON BATTERY, plug in the strong charger, battery 68%
OK  keep-awake: caffeinate is running
OK  model job: none running now
NOT READY
```

For Ammar: the demo build goes on anyway, it needs little memory. But the laptop is **on battery**. And these lines mean no model job should start yet.

## Steps

- 01:56 step 0 start.
- 02:00 step 0 done. `make check`: 320 passed. Plan, fonts, map source and `scripts/polite.py` committed.
- 01:59 step 1 (data builder) and step 2 (map builder) start, one Opus agent each, at the same time. No model job runs.
- 02:03 step 2 done (agent took 5 minutes). Gate checked by the lead: `tests/test_demo_map.py` 12 passed, `mapdata.js` is 12 kB, the picture of the mask looks like `world.png`, every port sits on its coast. Commit waits for step 1 (one `make check` for both).
  - Decision (corner rule): a diagonal move is blocked only when **both** side cells are land (the plan's words). The planning example blocked it when either was land.
  - Decision: "at most 4 cells" from port to dock is straight-line distance. In fact every dock is 0 or 1 cell from its port.
  - Decision: `mapdata.js` also holds `lat`, `lon` and the label offset per port. Port names come from `data.js`.
  - No port was moved. Unsure by a few km: Amsterdam, Riga, Abidjan. Aliaga and Nemrut Bay fall into the same cell, only their labels keep them apart.
  - The bottom edge of the map is latitude -39.97, not -40 (493 whole rows).
- 02:12 step 1 done (agent took 11 minutes). Gate checked by the lead: `make demo` writes `data.js` (0.91 MB), **all 276 checks of section 7.4 pass on the real runs, no number was changed**, two builds give the same bytes, full `make check` 342 passed. Lead also read the main numbers back from `data.js` with node: they equal the tables in section 7.4.
  - Decision: "active at an email" for a notebook entry is decided by **log order**, not by time stamps (`seen_from`, `gone_from`). A correction has the same time stamp as its own email but must not count for it (score before feedback).
  - Decision: notebook entries retired before the stream starts are left out.
  - Decision (lead): `meta.built_from` holds only the config hash, not a git commit. The commit of the builder would be old again after every commit. Each run still shows its own git commit.
  - Decision: `data.js` has one more key, `systems` (name, internal name, tag, extra, has a log, has a notebook). `money_kind` is `result` or `break_even`; the page writes the words.
  - Decision: the effect of an event on the map (port closed, ships join, ...) is written by hand in `configs/demo.yaml`, not read from the hidden `structured` field.
  - Over the aim: `demo.py` has 434 lines, `demo_map.py` 175. Together 609 lines before the story part (the aim was under 600 for all Python).
- 02:12 steps 1 and 2 committed.
- 02:13 step 3 start. **Decision:** step 3 is split in two, so the lead can look at the map and the art before the rest is built on it. 3a: page shell, styles, sprites, map, screenshots tool. 3b: side panel, dialogue box, `stateAt` / `render`, URL options, self-test.
  - Decision: `docs/plans/demo-map/shapes.md` says what is in `data.js` and `mapdata.js`, for the builders of the page code.
- 02:39 step 3a done (agent took 24 minutes). Gate checked by the lead: 18 screenshots made, the lead looked at the whole map, the Rotterdam to Aliaga email and the sprite sheet: sharp pixels, ports on their coasts, routes follow the sea, labels do not pile up, the look is right. `make check` 343 passed. Sea paths: 501 pairs needed, 501 found. No `http`, no `fetch`, no module in the page files.
  - Decision (zoom): the whole map is 408 x 493 cells and does not fit the map box at 1 game pixel per cell. So the map zoom counts **screen** pixels per cell (1, 2, 3, 4, 6, 8); sprites stay at the game pixel size. The whole map fits only at zoom 1 and leaves a free column, used for a small legend.
  - Decision: only the 37 ports of the stream are drawn (Ghent and Szczecin are not used by any email).
  - Decision: label places are found by code (no overlaps); an offset in `demo_ports.yaml` is only needed for hard cases.
  - Decision: stamps and tags (EXTRA, NEW, ACCEPTED, CHANGED, NO SHIP) are HTML text, not sprites. Five colours were added to `:root` (white, two pinks for the brain, dark green and dark red for text on paper).
  - Decision: the drier colour for North Africa (stretch of step 7) is already in.
  - Over the aim: `world.js` 670 lines, `sprites.js` 539. JavaScript so far 1,365 lines.
  - For the polish step: at whole-map zoom ships sit up to 60 px from their port and look like they are at sea; a thin dark strip right of the whole map; the letter D on the discharge flag is small; the "+n" badge never shows (no port ever holds more than 4 ships).
  - Not checked: hover, the shimmer timer in a real browser, Safari, window 1100 x 650.
- 02:41 step 3b start (side panel, dialogue box, one screen state and one render, the walk through one email, self-test frame).
- 03:04 step 3b done (agent took 21 minutes). **Step 3 gate passed.** Checked by the lead: pictures of the answer beat (lamp off, no mark for right or wrong), the filter beat (two ships struck through, with the note named), the note beat (NEW entry), a wrong answer with the compare strip. Self-test `ok` for items 2 to 7 (1,986 pairs of email and system, 9,516 screen states, about 5 s). `make check` 344 passed.
  - Decision: the ship table has two lines per ship (ten columns do not fit in 470 px). "What they ask" sits above the email body, so it shows without scrolling.
  - Decision: everything that shows right or wrong has the CSS class `verdict`. The self-test checks that no such element exists before the reply beat. Argo's lamp is grey until the reply.
  - Decision: the compare strip is a fixed footer of the Ships tab, from the reply beat on.
  - Decision: automatic emails have only the mail and table beats; the chip says "Answering: nobody (automatic email)".
  - Decision: `?selftest=1` forces the page to 1280 x 720, so the overflow check means the same on every screen.
  - For the polish step: with 7 or 8 ships the chosen row can scroll out of view (the compare chip still names it); the labels of Aliaga and Nemrut Bay overlap (same map cell); notebook examples are shown word for word, so run words like "ballast" appear there.
  - Not checked: real key presses, the sailing animation by eye, Safari.
- 03:04 step 4 start (story config and its checks, story player, charts, all 7 chapters; static first, then animation).
- 03:37 step 4 done (agent took 30 minutes). **Step 4 gate passed: from here a demo exists.** Checked by the lead: `make demo` 276 checks passed and two builds give the same bytes; self-test `ok` for items 1 to 7; `make check` 351 passed; the lead looked at all 67 beat pictures (as 8 contact sheets of 9).
  - Decision: the story has 67 beats, not "about 45". The beat list of the plan already has about 63, and two short "mail + answer + reply" beats became two beats each, so Argo's answer is on screen before the reply.
  - Decision: counts in the story text are written as placeholders like `{a of b}`; they go through the too-few helper. Raw story text may not hold a `%` sign at all. The glossary is checked the same way.
  - Decision: the story code is its own module, `src/argo/eval/demo_story.py` (226 lines). Python for the demo is now 841 lines (the aim was under 600).
  - Decision: Aliaga and Nemrut Bay share one map cell, so they get one label, "Aliaga / Nemrut Bay".
  - Decision: chart colours: the calculator is ink (the bar to beat), the others teal and orange; names and values are always text, because teal and orange alone have low contrast.
  - Decision: the montage of chapter 4 shows all 16 replies at once, each with date, customer and the exact words.
  - Wording changed against the plan's draft: chapter 6 says the cost of no replay "came from week 6" instead of "all in one week"; each chapter title got a short second line.
  - For the polish step: title and end cards are small on a big empty screen; in chapter 5 the first beats show the fleet of 1 Oct ("14 ships") and an empty side panel; with 7 ships row A is half hidden under the table head (chapter 3); with 14 dots the dialogue text wraps early.
  - **Not checked: that animations end by themselves.** Headless Chrome with virtual time does not run the frame timer. Step 6 adds a check for this.
- 03:37 step 5 start (free play, scores, About, compare strip everywhere).
- 04:04 step 5 done, and "play as the person" (first stretch of step 7) with it (agent took 23 minutes). Gate checked by the lead: pictures of free play in week 6, the per-change table and "play as the person" after a pick; `make demo` 276 checks passed, same bytes twice; self-test `ok` for items 1 to 10; `make check` 352 passed.
  - Decision: a fourth button in the top bar, "Play as the person" (otherwise it cannot be reached with clicks only).
  - Decision: timeline squares: right is a filled square, wrong a hollow one, an automatic email a small grey dot. So right and wrong differ without colour.
  - Decision: event flags sit in the header of their week (all 7 events fall on the first day of a week).
  - Decision: scores and About are one scrolling page over map and side panel. Their text is in `configs/demo_story.yaml` and goes through the same placeholder and typed-result checks as the story.
  - Decision: the limits text says "No version that learns from corrections picked up the silent habit", because the base model (no training) is right on 11 of 29 of those emails.
  - Decision: play as the person shows the table before the notes are applied (struck rows would give the answer away). Picks are by click only (the letter keys are taken).
  - New self-test items: 8 (timeline, scores, About), 9 (play as the person: no mark for right or wrong before the pick), 10 (every mode reaches every other mode with keys only and with clicks only).
  - A real bug found by looking: the font joined "fi" into one sign, so "files" read "Ales". Fixed with one style line.
  - Over the aim: JavaScript is 3,212 lines (the aim was about 2,800).
  - Not checked: the play button with real timers, hover tooltips, Safari.
- 04:04 step 6 start (polish at both sizes, a check that animations end in the static picture, reduced motion, idle redraws, link from the old play pages).
- 04:39 step 6 done (agent took 33 minutes). Gate checked by the lead: the new title screen, the closed-port compare beat (no half row any more), one beat at 1920 x 1080, free play at 1100 x 650; `make demo` 276 checks passed, same bytes twice; `make check` 354 passed, with the self-test (items 1 to 10) and the new animation check.
  - **The animation check** (`?animtest=1&frames=timer`, `viewer/demo/js/animtest.js`): the page plays all 67 beats with animation, once with one press per beat and once with two quick presses, then steps through an email in free play, uses play for 3 emails and makes one pick as the person. After each step it waits until nothing moves and compares with the static picture: screen state, panel HTML, scroll positions and the map pixels. 146 steps, no problem left. It also runs with reduced motion (79 steps, nothing animates, 0 redraws when idle).
  - What the check found: (1) after free play, a hidden strip kept its class and week (not visible, fixed); (2) in chapter 5 beat 4 the chart drew itself again and again while idle, 205 page changes in 3 s (fixed: it redraws only when its box really changes size).
  - Idle: only the sea shimmer redraws (6 map redraws in 3 s, 0 page changes).
  - Decision: all frame-driven animation goes through one small frame clock in `world.js`. `?frames=timer` switches it to a 16 ms timer, because headless Chrome with virtual time does not run the browser's frame timer.
  - Decision: at whole-map zoom one ship per port is drawn, plus a "+n" badge. The NO SHIP stamp sits inside the X row.
  - Decision: the opening title, the chapter cards and the end card stand on a small night scene made of our own sprites (lighthouse, three ships, compass).
  - Decision: shimmer and bobbing also stop with reduced motion.
  - Fixed weak points: the fleet and panel of the say beats in chapters 0, 4 and 5; half rows in the ship table; the D on the discharge flag; the dots no longer take reading room; dead code removed; tooltips for "ballast", "laycan", "operator" in the notebook examples.
  - Link line added to `viewer/index.html` and `viewer/ext.html`. 8 pictures copied to `results/demo/`.
  - Still weak: at 1100 x 650 the side panel is tight (in free play only the table head shows above the six compare chips; it scrolls). After sailing a ship jumps back to its port (the static picture of the reply beat). JavaScript is 3,482 lines (aim: about 2,800).
- 04:43 extra check by the lead: `scripts/demo_real.js` runs the animation check in real time with the browser's own frame timer (headless Chrome, DevTools port on this machine). Result: ok, 146 steps, 0 problems, 124 s.
- 04:43 step 7 (stretch): "play as the person" was built with step 5, the drier land colour with step 3a. **Cut:** busy ships placed along their way by time.
- 04:43 step 8: `docs/DEMO.md` written by the lead, pointer in `README.md`, line in `docs/AI_USE_LOG.md`, the three planning scripts in `docs/plans/demo-map/` deleted (the two pictures and `shapes.md` stay).

## The checklist of plan section 12

- [x] Opens by double-click, offline; the story plays from chapter 0 to 6 with keys only. With clicks only: the click on the text box calls the same function as the key; the checks sent keys through all 67 beats and clicks through the modes. **Not done by a person by hand.**
- [x] Back works on every beat (it draws the fixed picture of the beat before). Every chapter and beat opens by URL (`?c=&b=`).
- [x] Free play reaches all 331 emails for all six systems (self-test items 2 and 8). Scores and About exist.
- [x] `make check` green (354 passed). Self-test `ok`. `make demo` twice gives the same `data.js`.
- [x] No number on screen without a file behind it; n visible; the too-few mark under n = 20. (No number is typed: the builder stops on a typed result in story, scores or About text.)
- [x] `filter` is tagged EXTRA everywhere (self-test item 1 checks every beat that names it), and About explains it with the words of the plan.
- [x] No hidden field on screen (the builder walks the data for 8 hidden keys). The right answer never shows before Argo's answer (self-test items 6 and 9).
- [x] No network request (no `http`, `fetch` or module in the page files).
- [x] All art is ours. Both font licence files are in `viewer/demo/fonts/`. `data/map/README.md` names the map source and says public domain.
- [x] `argo-sim/`, `sim-ext/`, `schemas.py`, `interfaces.py`, `src/argo/context`, `src/argo/models` are unchanged (`git diff` against the start commit is empty for them). `argo-brain2`: every builder was told not to read or write there; the lead ran no command there. Not checked from inside that folder, on purpose.
- [x] Every beat picture at 1280 x 720 was looked at (by the builders, and by the lead as contact sheets).
- [x] `docs/DEMO.md` and `docs/DEMO_STATE.md` written, `docs/AI_USE_LOG.md` has its line.
