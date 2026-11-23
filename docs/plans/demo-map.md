# Plan: "Argo Harbor", the clickable map demo

Written Sun 22 Nov 2026 by Claude (planning session), for one night of building.
Worktree: `/Users/ammaridriz/argo-demo`. Branch: `e/demo-map` (made from `a/ext-data`, commit `6779d24`).

> **Read this first**
>
> 1. **What to build:** one web page, `viewer/demo/index.html`. A pixel map of the Atlantic with our ships on it. You click through 7 short chapters and see Argo answer real emails from our runs, get corrected, and learn (or not). Then you can explore every email yourself.
> 2. **It is a replay.** No model runs. Every answer, reply, note and number on the page comes from a finished run folder. So no memory guard is needed, and **no model job may start tonight**.
> 3. **It must work by double-click.** No server, no internet, no install. Chrome and Safari.
> 4. **Honest.** Same rules as our reports: show n, mark extras as extras, never show a number that is not in a file.
> 5. **Order of work:** section 11. Each step has a gate. A working demo exists after step 4. Everything after that makes it better.
> 6. **When you are done or stuck:** write `docs/DEMO_STATE.md` (section 13). Do not ask questions during the night. Decide, write the decision down, go on.

Some words (used everywhere below):
- **Replay:** the page shows what happened in a run that already finished. It does not compute answers.
- **Beat:** one step of the story. One click moves one beat forward.
- **Episode:** everything about one email: the email, the ship table, the answer, the person's reply, the notebook change.
- **System:** one version of Argo (for example "calculator" or "notebook + simple code"). Each system has one run folder.
- **World:** one simulated company with its emails. We show world **ext-1**. World **ext-seed2** is the repeat world (same company, new emails).
- **Extra:** a system that was not in the plan (built after the first results). On this page that is only "notebook + simple code" (V4a-filter-r).
- **Static state:** what a beat looks like when all its animations have finished.

---

## 1. Why, and for whom

The instructor asked for a demo, something to click. Our play pages (`viewer/index.html`, `viewer/ext.html`) are tables and line charts. They are correct but they do not tell the story.

The story of the project in one line (from `docs/tuesday/slides.md`): **an AI assistant has to keep learning after deployment; we test whether a correction should go into a notebook it reads (context memory) or into its weights (retraining), and what that costs in forgetting.**

Who uses the page:
- **The presenter** (one of us, in front of the class, about 4 minutes, keyboard only).
- **The instructor, alone**, clicking around without us. So every screen must explain itself.

A person who never saw the project should understand after the 7 chapters: the job, why the world changes, the two memories, what worked, what did not, and how sure we are.

## 2. Decisions already made

| # | Decision | Why |
|---|---|---|
| 1 | Show world **ext-1** | The Tuesday slides, `docs/STATUS_EXT.md` and the paper draft all use ext-1. Its runs were predicted before they ran. |
| 2 | Replay only, no live model | 16 GB laptop, memory rules, and a live model can fail in front of the class. A replay also keeps the "honest numbers" rule for free. |
| 3 | A new page in `viewer/demo/`, old play pages stay | The play pages are the plain reference. The demo is the story. |
| 4 | Pixel look: an old handheld role-playing game. **Our own art.** | Fun, and it fits "a small world that changes". No names, characters, sprites, fonts, sounds or screens from any real game. |
| 5 | Real coastline, turned into pixels | Tested: it looks right and all 39 ports connect by sea (section 8, pictures in `docs/plans/demo-map/`). |
| 6 | Story text and email choice live in config files, numbers are filled in by code | So nobody types a number by hand. |
| 7 | The hero of the story is "notebook + simple code" (V4a-filter-r), **always marked as extra** | It is the only version that learns from the notebook. Hiding that it is an extra would be dishonest. |
| 8 | The page also shows where we fail | The small model ignores its notebook. Nobody learns the silent habit. The forgetting effect did not repeat. These are results, not embarrassments. |
| 9 | Desktop and projector only | Minimum window 1100 x 650. No phone layout. |
| 10 | Not tonight: sound, publishing the page anywhere, Paul's world (course-1.0) | Ammar decides in the morning. Do **not** publish an Artifact and do **not** push. |

## 3. What is already prepared (checked on 22 Nov, 23:30)

- This worktree and branch exist. `.venv` is a link to `/Users/ammaridriz/argo/.venv`. `make check` is green: **320 tests passed** (312 from `a/ext-data` plus 8 for `scripts/polite.py`).
- Worlds are rebuilt here: `data/worlds/ext-1` and `data/worlds/ext-seed2`. Their `manifest.json` hashes equal the ones in `/Users/ammaridriz/argo-brain2/data/worlds/`. If they are missing, the two commands at the end of `docs/DATA_EXT.md` rebuild them in 10 seconds.
- **The runs are copied into this worktree:** `runs/` here holds the 13 run folders of section 5.2 (10 MB, git-ignored), copied on 22 Nov from `/Users/ammaridriz/argo-brain2/runs` and checked to be the same files. Use only this copy. **Do not read or write anything in `argo-brain2` tonight:** another session may train a model there (`docs/plans/overnight-3b.md` on branch `d/overnight-3b`).
- Staged, not committed yet (commit them first, step 0):
  - `viewer/demo/fonts/PixelifySans.ttf`, `VT323-Regular.ttf` and their two licence files (SIL Open Font License 1.1, from the `google/fonts` repo).
  - `data/map/ne_50m_land.geojson` (Natural Earth 1:50m land, public domain, 1.6 MB, from the `nvkelso/natural-earth-vector` repo).
  - `docs/plans/demo-map/`: three planning scripts (`spike_connect.py.txt`, `spike_view.py.txt`, `spike_pick_emails.py.txt`) and two pictures (`world.png`, `med.png`). The scripts are examples to read, not code to keep. Delete the three scripts when the real code exists. Keep the pictures.
- Headless Chrome works here for screenshots and for reading the page (section 10).
- Node is installed (`/opt/homebrew/bin/node`), good for `node --check file.js`.
- **`scripts/polite.py`** and `tests/test_polite.py` exist (staged, 8 tests pass). The script waits until enough memory is free before it runs a command, and `--ready` prints the checks for the night. See rule 13.

Read before you write code (on top of the list in `CLAUDE.md`):
`docs/STATUS_EXT.md` (top box and section 2), `docs/tuesday/slides.md`, `viewer/ext.html`, `src/argo/eval/report.py` (`run_view`, `request_view`), `src/argo/eval/metrics.py` (`read_run`, `compare_runs`), `src/argo/sim/course.py`, `src/argo/models/system_filter.py` (the top comment explains the filter log), `tests/test_report.py` (how to make a tiny fake run).

## 4. Hard rules for this build

All rules in `CLAUDE.md` hold. These are the ones that bite here, plus new ones.

1. **No model.** Nothing in the demo code imports `mlx` or anything under `argo.models` that loads a model. No model job tonight.
2. **Numbers.** No accuracy number, count or range is typed into JavaScript, HTML or story text. The builder reads them from `scores.json`, `log.jsonl`, `results/*.json` or computes them with `argo.eval.metrics`. Every number on screen has its n next to it or in its tooltip. n below 20 gets the mark "too few to trust".
3. **Extras.** "Notebook + simple code" always carries a visible tag **EXTRA**. The About panel explains it with these words: "Built after our first results, so it was not in the plan. Its results in this world were predicted before it ran (`docs/writeup/PREDICTIONS_EXT.md`)."
4. **The wall.** New Python code goes into `src/argo/eval/`. Nothing in `src/argo/context` or `src/argo/models` changes. `schemas.py` and `interfaces.py` do not change. `tests/test_wall.py` must stay green.
5. **What the page may show.** Public things (email, ship table, news, memos, the person's replies, notebook entries) and, after Argo answered, the right answer. **Never** show hidden fields: `rules_applied`, `decline_reason`, reason codes, `hidden_exclusion`, `score`, `structured`, ship nicknames from the lexicon. One exception, clearly marked with a lock icon and the words "Argo cannot see this": the narrator may tell the audience about the silent habit in chapter 4.
6. **Score before feedback, also on screen.** In every episode the order is: email, table, Argo's answer, then the person's reply and the right answer. The right answer is never visible before Argo's answer.
7. **Original art.** See decision 4. If you are not sure whether something copies a real game, do not use it.
8. **Offline.** No network request at all. No CDN, no web font link, no `fetch`, no ES modules (`type="module"` breaks on `file://`). Plain `<script src="...">` tags.
9. **Paul's folder and `sim-ext/` stay untouched.** Read worlds only through `argo.sim.course.Course`.
10. **Old play pages:** do not change them, except one link line to the demo.
11. **Git:** small commits on `e/demo-map`, `make check` green before every commit, no push, no force push.
12. **Simple English on screen.** Short sentences. Explain every shipping word once (section 6.8).
13. **Helpers:** at most 2 helper agents. They stay in their own files. The main session integrates and commits. **A model job will probably run on this laptop tonight** (another session, `docs/plans/overnight-3b.md`; check with `pgrep -fl guard.py`). The memory guard kills that job when free memory falls under 1.5 GB, so our memory use can destroy the other session's training run. So, the whole night:
    - No helper agents while a model job runs.
    - One headless Chrome at a time, never several in parallel. Close it after each use.
    - Start every heavy command through the wrapper: `.venv/bin/python scripts/polite.py -- make check`, `... polite.py -- make demo-shots`, and every single Chrome call inside `scripts/demo_shots.py` and in `tests/test_demo_page.py`. The wrapper waits until 2.5 GB is free. If it gives up (exit code 75, after 30 minutes), do other work that needs no tests and no Chrome, and try again later. Do not go around it.
    - Never touch the processes, files or lock of the other session.
14. **Plain, small code.** Three people must be able to explain it. Aim for under 600 lines of Python and under 2,800 lines of JavaScript in total. No framework, no build step, no dependency.
15. **This plan fixes the look.** Do not restyle the page with the defaults of a design skill. `house-style` is for another project: do not use it. Load the `dataviz` skill before you build the charts.

## 5. The story

Seven chapters, numbered 0 to 6. About 45 beats, about 4 minutes when presented.

### 5.1 The cast (all drawn by us, section 6.4)

| Who | Picture | Role |
|---|---|---|
| **Narrator** | a small compass | explains |
| **Argo** | a small lighthouse with a face. Its light is green after a right answer and red after a wrong one. | the assistant. It speaks for the system named in the chip at the top ("Answering: ...") |
| **The person** | a person at a desk with a headset | the operator who accepts or corrects. Their words are always the exact reply from the run log. |
| **The calculator** | a pocket calculator | always takes line A |
| **The small model** | a tiny robot with reading glasses | the model that has the notebook in its prompt (V4a-r) |
| **The notebook** | a notebook | context memory |
| **The brain** | a brain in a jar | the weights |

### 5.2 Systems on the page

| Key | Name on screen | Run folder (in `runs/`) | Internal name | Tag |
|---|---|---|---|---|
| `calc` | Calculator | `ext1-b3-full` | B3 | bar to beat |
| `once` | Trained once | `ext1-v2r-full` | V2-r | |
| `reads` | Model reads the notebook | `ext1-v4a-r-full` | V4a-r | |
| `filter` | Notebook + simple code | `ext1-v4a-filter-r-full` | V4a-filter-r | **EXTRA** |
| `replay` | Retrained weekly, with replay | `ext1-v4b-replay-r-full` | V4b-r | |
| `noreplay` | Retrained weekly, no replay | `ext1-v4b-noreplay-r-full` | V4b-r | |
| `both` | Notebook + weekly retraining | `ext1-v4c-r-full` | V4c-r | scores only |
| `base` | Base model, no training | `ext1-v1-full` | V1 | scores only |
| `ceiling` | Ceiling: calculator + all written rules, taken from the hidden truth | `ext1-b4-full` | B4 | scores only |

Repeat world (scores only): `seed2-b3-full`, `seed2-v4a-filter-r-full`, `seed2-v4b-replay-r-full`, `seed2-v4b-noreplay-r-full`.

### 5.3 The emails of the story (all checked against the run logs on 22 Nov)

| Ch. | Email | When (2026) | What the logs say |
|---|---|---|---|
| 1 | `REQ-01475` | 1 Oct 07:17 | Maghreb Milling, wheat Gdansk to Rades + Damietta. `filter` and `calc` take line A, Hanse Pioneer. Right. Reply: "OK, going with that." |
| 2 | `REQ-01479` | 1 Oct 14:18 | Anatolia Steel, scrap Rotterdam to Aliaga + Nemrut Bay. 2 ships. `filter` takes A, Wilhelmsburg (built 2008). Wrong. Reply: "Anatolia Steel only takes ships of 15 years or younger, Wilhelmsburg is from 2008. KW instead." The person takes Kehrwieder. New note `rule-REQ-01479`. |
| 2 | `REQ-01539` | 7 Oct 13:50 | Anatolia Steel again, Rotterdam to Aliaga. 3 ships. Filter `max_age` from `rule-REQ-01479` removes Hanse Pioneer (2009) and Wilhelmsburg (2008). `filter` takes C, Kehrwieder. Right. `calc` takes A, Hanse Pioneer. Wrong. `reads` takes B, Wilhelmsburg. Wrong. |
| 3 | news `NEWS-0067` | 2 Oct | "Alexandria: port closed to commercial traffic amid civil unrest. Owners advised to avoid calls." Note `fact-NEWS-0067`. |
| 3 | `REQ-01573` | 13 Oct 07:24 | Atlas Cement, cement Alexandria to Onne. 7 ships. Filter `port_closed` from `fact-NEWS-0067`. `filter` says no ship. Right. `calc`, `once`, `reads` take A, Elbe Trader. Wrong; the person tells them: "Not this one, a port on this voyage is closed right now. We are not quoting there." |
| 3 | news `NEWS-0076` | 5 Nov | "Alexandria reopens to commercial traffic; bulk berths working normally." `fact-NEWS-0067` is retired. |
| 3 | `REQ-01811` | 5 Nov 13:32 | Atlas Cement, cement Alexandria to Onne. `filter` takes A, Norrland Star. Right. |
| 4 | `REQ-01616` | 16 Oct 07:08 | Parana Grains, raw sugar Paranagua to Algiers. 7 ships. Every system takes A, Norrland Star (has a scrubber). Wrong. Reply: "No. Take Vasa Trader." Note `example-REQ-01616`. |
| 4 | `REQ-01630` | 16 Oct 16:40 | Parana Grains, soybeans Paranagua to Tarragona. `filter` takes A, Altona Spirit (scrubber). Wrong. Reply again: "No. Take Vasa Trader." |
| 5 | `REQ-01806`, `REQ-01812`, `REQ-01813` | 5 Nov | Week 6. `noreplay` takes line B each time (wrong), `replay` takes line A (right). |

### 5.4 The beats

Text in quotes is the draft for the screen. You may polish the words but not the meaning. `{...}` is a number or name the builder fills in (section 7.3). Beat kinds are explained in 5.5.

**Chapter 0. Title**
1. `title` "ARGO HARBOR" / "A replay of our experiments. Every answer here was given in a real run." / "Press → or click."
2. `say` Narrator, whole map: "This is Argo Bulk. A made-up shipping company with {fleet.start} ships."
3. `say` "Customers send cargo requests by email. Someone has to pick a ship for each one."
4. `say` "Argo is an AI assistant. It suggests the ship. A person accepts or corrects it."
5. `say` "The world keeps changing. So Argo has to keep learning. It has two memories."
6. `say` (notebook and brain pictures appear) "The notebook: notes it reads with every email. The brain: the model's weights. They change only by training."

**Chapter 1. The job**
1. `title` "1 · The job"
2. `mail` `REQ-01475` Narrator: "1 October. A broker writes for Maghreb Milling. Wheat from Gdansk to Rades and Damietta."
3. `table` "A calculator lists the ships that can do it. Best money first. Line A earns most."
4. `answer` system `filter`, Argo: "I suggest {ship}, line {line}."
5. `reply` The person: exact reply. The ship sails.
6. `say` "Most days line A is right. Always taking line A is right on {calc.stream.top1}% of the {calc.stream.n} emails. That is our bar to beat. We call it the calculator."
7. `say` "Tip: you can click any ship or port on the map."

**Chapter 2. A correction**
1. `title` "2 · A correction"
2. `mail` `REQ-01479` "The same day. Anatolia Steel wants scrap steel moved from Rotterdam to Turkey."
3. `table`
4. `answer` `filter`, Argo: "I suggest {ship}, line {line}."
5. `reply` exact reply (changed). Narrator below: "(The person takes {final ship}.)"
6. `note` "Argo writes the rule into its notebook." The new entry appears.
7. `say` "Six days later. The same customer asks again."
8. `mail` `REQ-01539`, then `table`
9. `filter` "The note removes {removed ships with build years}."
10. `answer` `filter`, Argo: "I suggest {ship}."
11. `reply` exact reply (accepted).
12. `compare` systems `calc`, `reads`: "The calculator took {ship}. Wrong. The small model had the same note in its prompt. It took {ship}. Wrong."
13. `say` "This is our main finding. The notebook holds the right lesson. But our small model does not follow it reliably. In a separate test with made-up notes it followed the note in {obey.k} of {obey.n} cases."
14. `say` (EXTRA tag pulses) "So here simple code applies the notes before the model answers. We built that after our first results. That is why it is marked EXTRA."

**Chapter 3. A port closes**
1. `title` "3 · A port closes"
2. `event` news `NEWS-0067`, shown as a newspaper strip with its exact text. A barrier appears on Alexandria.
3. `note` "The news goes into the notebook as a fact."
4. `mail` `REQ-01573` "13 October. Cement from Alexandria to Onne." then `table`
5. `filter` "A note says the port is closed."
6. `answer` `filter`, Argo: "No ship. We decline."
7. `reply` exact reply.
8. `compare` `calc`, `once`, `reads`: "The calculator, the trained model and the small model with the notebook all took {ship}. The person had to say:" then the exact reply they got.
9. `say` "Emails where the closed port decides: {filter.change.port_closure.n}. Right answers: calculator {calc.change.port_closure.right}, small model with notebook {reads.change.port_closure.right}, notebook + simple code {filter.change.port_closure.right}."
10. `event` news `NEWS-0076` "5 November. The port opens again." The barrier goes away.
11. `note` "Argo retires the old note. Forgetting on purpose is part of learning." The old entry is struck through.
12. `mail` + `answer` + `reply` for `REQ-01811`, short: "The same day: cement from Alexandria. Argo offers a ship again."

**Chapter 4. The silent habit**
1. `title` "4 · The habit nobody says out loud"
2. `say` with the lock icon, "Argo cannot see this": "From 8 October, Parana Grains takes no ships with a scrubber. Nobody writes it down." Small line: "A scrubber is a cleaning system for the ship's exhaust."
3. `mail` `REQ-01616`, then `table` (scrubber column highlighted)
4. `answer` `filter`, Argo: "I suggest {ship}, line {line}."
5. `reply` exact reply: "No. Take Vasa Trader."
6. `note` "No reason given. Argo can only keep it as an example."
7. `mail` + `answer` + `reply` for `REQ-01630`, short: "The same afternoon." The same reply.
8. `montage` every reply to `filter` that starts with "No. Take": they pop up over Brazil one after another with a counter. "It happens {silent.n} times in eight weeks."
9. `say` "Emails where this habit decides: {filter.change.no_scrubber.n}. Right answers: calculator {calc...right}, small model with notebook {reads...right}, notebook + simple code {filter...right}, retrained weekly {replay...right}."
10. `say` "No version learned it. A habit like this is a pattern, not a rule. It should go into the brain."

**Chapter 5. Retraining the brain**
1. `title` "5 · Retraining the brain"
2. `say` "One version retrains the model every week on the new corrections."
3. `say` "The risk: training only on new emails can damage what the model already knew. The usual fix is replay: mix old emails into the training."
4. `chart` right answers per week for `calc`, `replay`, `noreplay`. Week 6 is highlighted.
5. `montage` `REQ-01806`, `REQ-01812`, `REQ-01813`: two cursors on the map. "Week 6. Without replay the model took line B on {week6.noreplay.line_b} of {week6.nonauto} emails."
6. `say` "That week: {week6.noreplay.right} of {week6.n} right without replay, {week6.replay.right} of {week6.n} with replay. One week later it was normal again."
7. `say` "We ran everything again in a second world with new emails. There it did not happen: {world2.paired.replay_vs_noreplay.diff} points (range {lo} to {hi}). So we call it one event, not a proven effect."

**Chapter 6. What we found**
1. `title` "6 · What we found"
2. `chart` bars, right answers on the {n} stream emails of world 1, with ranges. `filter` bar has the EXTRA tag. `ceiling` is a dashed line.
3. `say` "One. The notebook collects the right lessons. With simple code applying it: {paired.filter_vs_calc.diff} points over the calculator (range {lo} to {hi}). In the second world: {world2.paired.filter_vs_calc.diff} (range {lo} to {hi}), not a clear difference."
4. `say` "Two. Our small model does not follow its notebook. With the notebook in its prompt it gets {reads.stream.top1}%. The calculator gets {calc.stream.top1}%."
5. `say` "Three. Retraining without replay cost {paired.replay_vs_noreplay.diff} points in world 1, all in one week. It did not repeat in world 2."
6. `say` "Limits: one made-up company. Pretend data, not yet checked by shipping experts. A small model ({meta.model}) on a laptop."
7. `end` "Now try it yourself." Buttons: **Free play**, **Play as the person**, **About the numbers**.

The words "clear" and "not a clear difference" come from code: a difference is clear when its range does not include 0.

### 5.5 Beat kinds

| Kind | What the screen does |
|---|---|
| `title` | Full-screen card. |
| `say` | Text in the dialogue box. The map keeps its last state. |
| `mail` | An envelope flies from the load port to the top bar. The Email tab opens. The camera moves to fit load port, discharge ports and the candidate ships. The route is drawn as dots. |
| `table` | The Ships tab opens. Candidate ships on the map get letter badges (A, B, ...). Other ships go dim. |
| `filter` | Rows removed by a note are struck through, with a small tag naming the note. The ships get a red cross on the map. Or, for "no ship" filters, a stamp on the table. The Notebook tab highlights the note that fired. |
| `answer` | A cursor moves to the chosen ship (or a "NO SHIP" stamp). Argo speaks. |
| `reply` | The person speaks (exact words). Stamp ACCEPTED or CHANGED. The right row turns green. If a ship was taken, it sails: free port, load port, discharge port. |
| `note` | The Notebook tab opens. New entries get a NEW badge. Retired entries are struck through. |
| `event` | A newspaper strip or memo with the exact public text, and a change on the map (barrier, new ships sail in, a ship leaves). |
| `compare` | A strip of chips: one per named system with its choice and a right or wrong mark. |
| `montage` | A fast series of small pop-ups with a counter. |
| `chart` | A chart overlay over the map. |
| `end` | Card with buttons. |

`mail`, `table`, `filter`, `answer`, `reply`, `note` for one email are made by one function from the data (the "episode builder"). The story only names the email and the system. Free play uses the same function for all 331 emails.

### 5.6 After the story: three more modes

- **Free play** (must have). A timeline at the bottom: 8 week blocks, one small square per stream email (331), green or red for the chosen system, grey for automatic emails ("no ship can do it"). Event flags above the weeks. Click a square to jump. A system picker (the six systems with a run log). Previous, next, play. The email is shown in its finished state, with a button "step through this email". The compare strip shows all six systems.
- **Scores** (must have). The bar chart, the per-week lines, a table "per change" (rows: changes, columns: systems, cells: right / n, with the too-few mark), a small table for world 2, and the About panel.
- **Play as the person** (stretch). 8 emails: `REQ-01475`, `REQ-01539`, `REQ-01573`, `REQ-01630`, `REQ-01689`, `REQ-01612`, `REQ-01806`, `REQ-01572`. You see the email, the table and the notebook as it was at that moment. You click a line or "no ship". Then you see what the person really did, and a tally: you, the calculator, notebook + simple code.

### 5.7 The About panel (must have)

World and its files, the model, each run with run id, internal name, git commit, config hash and n (from `config.json` and `scores.json`), what EXTRA means, what a range is, the limits (from `docs/STATUS_EXT.md`), and this note: "Ship positions come from the fleet table Argo sees: each ship is drawn at the port where it is free or will be free. Sailing animations and sea routes are decoration."

## 6. The screen

### 6.1 Layout (1280 x 720 is the design size)

```
┌──────────────────────────────────────────────────────────────────────────┐
│ ARGO HARBOR   Week 1 · Thu 1 Oct 2026   [Story][Free play][Scores][?]     │  top bar
│                               Answering: Notebook + simple code  [EXTRA]  │
├───────────────────────────────────────────┬──────────────────────────────┤
│                                           │ [Email] [Ships] [Notebook 3] │
│                                           │                              │
│              MAP (canvas)                 │        side panel            │
│                                           │                              │
│                                           │                              │
├───────────────────────────────────────────┴──────────────────────────────┤
│ [face]  ARGO                                                             │
│         I suggest Kehrwieder, line C.                 ◀ back   ● ● ○ ○  ▶ │  dialogue box
└──────────────────────────────────────────────────────────────────────────┘
```

Map about 62% of the width. Side panel about 38%. Dialogue box about 150 px high. In free play the timeline sits between map and dialogue box.

### 6.2 The pixel grid

- One "game pixel" is `S` screen pixels. `S = 2` below 1600 px window width, `S = 3` from 1600 px. A URL option `?scale=2` forces it.
- The map canvas has `width = boxWidth / S` and `height = boxHeight / S` as attributes and is stretched by CSS with `image-rendering: pixelated`. This stays sharp on Retina screens.
- Sprites are never scaled by a fraction. Borders are 1 or 2 game pixels.
- Text is real text (HTML), not drawn on the canvas. Port labels are HTML elements placed over the canvas.

### 6.3 Colours and fonts

Colours (CSS variables on `:root`, one place only):

| Use | Hex |
|---|---|
| deep sea / sea / sea light / foam | `#1b3a5c` `#24507a` `#2f6a9a` `#9fd0e6` |
| land / land dark / shore sand / dry land | `#5a9a4a` `#3f7a3a` `#d9c27a` `#c9ad68` |
| ink / paper / paper shade / panel border | `#1c1b22` `#f4ecd8` `#e3d6b5` `#2b2a33` |
| Argo Bulk orange / Lindqvist teal | `#e8743b` `#2aa39a` |
| right / wrong / highlight gold / grey | `#3fae5a` `#d8433b` `#f2c14e` `#8a8f98` |

Panels are "paper" with a dark pixel border and a 2-pixel drop shadow. Text is ink on paper. Check contrast: normal text at least 4.5 to 1.

Fonts (files are in `viewer/demo/fonts/`, load them with `@font-face` and a relative `url()`):
- **Pixelify Sans** for the top bar, titles, dialogue, buttons, labels.
- **VT323** for the email body, the ship table and all numbers.
- Sizes at 1280 x 720: dialogue 22 px, panel text 20 px, table 19 px, small labels 15 px. Nothing under 14 px. Scale with `S`.
- If a font fails to load, fall back to `ui-monospace, Menlo, monospace`. The page must still fit.

### 6.4 Sprites (draw them yourself, as small text grids in `js/sprites.js`)

One sprite is a list of strings. Each character is a palette key. The code turns each sprite into a small off-screen canvas once.

| Sprite | Size (game px) | Notes |
|---|---|---|
| ship, 3 sizes: handy, supra, ultra | 12 x 8, 14 x 8, 16 x 8 | 2 frames (bobbing), left and right facing by mirroring. Hull colour: orange stripe for Argo Bulk (`AB-`), teal stripe for the Lindqvist ships (`LQ-`). **A scrubber ship has a white funnel top.** A busy ship (not free yet) is drawn dim. |
| port | 8 x 8 | pier and a small house. States: normal, load (green flag L), discharge (checked flag D), closed (red and white barrier). |
| cursor | 8 x 8 | hand or arrow, one colour per system when two are shown |
| envelope, newspaper strip, memo, stamp ACCEPTED / CHANGED / NO SHIP, lock, NEW badge, EXTRA tag | small | |
| faces for the dialogue box | 24 x 24 | the seven cast members of 5.1 |
| letter badges A to H and X | 7 x 7 | |

Keep it simple and readable. A plain, clean sprite is better than a detailed muddy one.

### 6.5 The map

- Mercator, grid of 408 x 493 cells, one cell is 0.25 degrees of longitude. Area: longitude -60 to 42, latitude -40 to 62. See `docs/plans/demo-map/world.png` and `med.png` for how it looks.
- Sea: flat colour with a slow 2-frame shimmer pattern. Land: flat green, a sand-coloured shore line (land cells that touch sea). Stretch: a drier colour for North Africa.
- Camera: whole map, or zoomed to fit a set of ports, at whole-number zoom steps (1, 2, 3, 4, 6 game pixels per cell). Moves smoothly, jumps when static.
- Ports: marker and name label. Labels must not overlap: per-port label offsets in `configs/demo_ports.yaml`, and at whole-map zoom show only a dot, the name on hover. Rotterdam, Amsterdam, Antwerp and Ghent are very close; Aliaga and Nemrut Bay are almost the same cell. Give them fixed small offsets.
- Ships: drawn next to the port where they are free. Several ships at one port fan out in a small fixed pattern. Above 5 ships show 4 and a "+n" badge.
- Routes: dotted line along a sea path (section 9.3). Grey dots for the empty trip to the load port, white dots for the loaded trip.
- Click a ship: a card with name, size, year built, scrubber yes or no, owner, "free at <port> from <date>". Click a port: name, open or closed, ships there now.

### 6.6 The side panel

- **Email:** From, Subject, date, the body in VT323 on "paper". Under it one line "What they ask" (quantity, cargo, from, to, loading window, freight), with the small note "read correctly for Argo".
- **Ships:** the table Argo sees. Columns: line, ship, size, built, scrubber, free at (port and date), empty trip (nm), spare days, tonnes, money. The header says which money it is: "result after hire, USD" or "break-even, USD per tonne (lower is better)". Last row: "X · no ship (decline)". Hovering a row lights the ship on the map and the other way round. Row marks: cursor for the choice, green for the right answer (only after the reply), struck through for removed by a note.
- **Notebook:** the active entries at this moment, grouped as Facts, Rules, Examples, each with where it came from (news, memo, or "correction on 1 Oct"). A count chip on the tab. Retired entries in a folded group. Shown for `filter` and `reads` (they have the same notebook code). For other systems the tab says "This version has no notebook."
- Under the table: the **compare strip**.

### 6.7 Controls

| Key | Does |
|---|---|
| → , Space, Enter, click on the dialogue box | next beat. If the text is still typing, the first press shows it all. |
| ← | previous beat (shows its static state) |
| 0 to 6 | jump to a chapter |
| F / S / Q | free play / scores / play as the person |
| E / T / N | Email / Ships / Notebook tab |
| A or ? | About / help |
| Esc | close a card |

URL options (needed for the presenter and for the checks): `?c=2&b=9` chapter and beat, `?mode=free&r=REQ-01539&s=filter`, `?mode=scores`, `?static=1` (no animation, no timers), `?selftest=1`, `?scale=2`.

Respect `prefers-reduced-motion`: behave like `static=1` for transitions.

**No busy loop.** The laptop has a weak charger. When nothing moves, the page must not redraw 60 times a second. The sea shimmer may tick twice a second.

### 6.8 Words on screen

| We say | Not |
|---|---|
| empty trip | ballast |
| loading window | laycan |
| the person | operator |
| right answers | top-1 accuracy |
| range | confidence interval |
| too few to trust | (for n below 20) |

Each of these, plus "scrubber", "line A", "replay", "extra", "automatic email", has a one-sentence tooltip. The tooltips come from one glossary list in `configs/demo_story.yaml`.

## 7. Data

### 7.1 Files

| File | What |
|---|---|
| `configs/demo.yaml` | world folders, systems and run ids (5.2), the list of paired comparisons, the events, the checks (7.4), the quiz emails |
| `configs/demo_story.yaml` | chapters and beats (5.4), glossary |
| `configs/demo_ports.yaml` | latitude, longitude, label offset per port; straits and rivers to open (section 8) |
| `src/argo/eval/demo.py` | the builder. `python -m argo.eval.demo --runs DIR [--config ...] [--out viewer/demo] [--check-only]` |
| `src/argo/eval/demo_map.py` | the map builder. `python -m argo.eval.demo_map` |
| `viewer/demo/data.js` | **generated**, committed. `window.ARGO_DEMO = {...};` |
| `viewer/demo/mapdata.js` | **generated**, committed. `window.ARGO_MAP = {...};` |

Makefile (add; keep the style of the file):
```
DEMO_RUNS ?= runs
demo-map:   $(VPY) -m argo.eval.demo_map
demo:       $(VPY) -m argo.eval.demo --runs $(DEMO_RUNS)
demo-shots: $(VPY) scripts/polite.py -- $(VPY) scripts/demo_shots.py
```
(`demo_shots.py` also waits before each single Chrome call: import `wait_for_memory` from `scripts/polite.py`.)
Tonight: plain `make demo` (the runs are in `runs/` here, see section 3).

One small addition to the data door, `src/argo/sim/course.py` (it is not a contract file): `Course.fleet_positions(rid) -> dict[str, tuple[str, datetime]]`, the free port and free date of every ship we own at that email, from the public `fleet_positions` of the request. With a test in `tests/test_course.py` or `tests/test_course_ext.py` (one email, values read by hand from the file).

### 7.2 What goes into `data.js`

Keep it compact but readable. Stream emails of ext-1 only. Target size under 1.5 MB.

```
meta      world, world_name, model, built_from (git commit, config hash), stream first and last day, n
ports     { LOCODE: { name, lat, lon } }                       names from Course.port_name
vessels   { id: { name, size, built, scrubber, owner, from, until } }      no nickname
events    [ { key, label, date, week, public, source_id, text, effect } ]
requests  { id: { t, week, sender, subject, body, customer,
                  cargo: { qty, commodity, load, discharge[], window[2], freight, freight_type },
                  money_kind, table: [[line, ship id, free port, free date, empty nm, spare days, tonnes, money]],
                  automatic, correct } }
fleet     start positions, then a list of changes { at request id, ship, port, free date }
decisions { system key: { request id: { c, top3, reply: { ok, final, msg } or null,
                                        fired: [ { filter, note id } ], removed: { ship id: [filter] }, no_ship } } }
notebook  { system key: [ { id, type, text, source, created, retired_at or null, replaces } ] }
scores    { system key: { stream: { n, right, top1, range }, by_week, changes: { key: { n, right } },
                          alarm, notebook_by_week, run: { run_id, system, git_commit, config_hash } } }
paired    { id: { a, b, n, diff, lo, hi, clear } }
world2    { name, scores for its four runs, paired }
facts     week6: { n, nonauto, right per system, noreplay line_b }, silent: { n, request ids }, obey: { k, n }, fleet: { start, new }
story     { chapters: [ { id, title, beats: [ ... text already filled in ... ] } ], glossary }
quiz      [ request ids ]
```

Where things come from:
- decisions, replies, notebook, filter notes: `log.jsonl` of each run, read with `metrics.read_run`. A filter that fired is a notebook row with `type: "filter"`; its `filters` (which filter, from which note) and `removed` fields are what the `filter` beat shows. Do not count these rows as notebook entries.
- requests: `Course.request(rid)`; `correct` from `Course.truth(rid).correct` and nothing else from the truth.
- scores: `scores.json` of each run.
- paired: `metrics.compare_runs(run_a, run_b, "stream")` (seed 1). It gives exactly the numbers in `docs/STATUS_EXT.md`.
- obey: `results/brain2_obey_compare.json`, `adapters["runs/brain2/try4/best"]`, `obey_k` and `obey_n`.
- events: text and date of the news or memo through `Course.news_at` / `Course.documents_at`. The silent Parana change has no public text; its date comes from `Course.change_periods()` and it gets `public: false`.
- The output must be the same bytes when built twice (sorted keys, no clock time inside).

### 7.3 Story text and numbers

- A beat's text may hold `{...}` placeholders. Unknown placeholder: the build fails and names it.
- Raw story text must not contain a typed result: the build fails if a raw text matches a number followed by `%`, or the words "of" between two numbers, outside a placeholder. Dates and week numbers are fine.
- Helper for every count shown as "right of n": if n is below 20, add the too-few mark.

### 7.4 Checks inside the builder (`expect:` in `configs/demo.yaml`)

The builder compares these with the run files and stops with a clear message if one is different. **If one fails, do not change the number. Stop and write it into `docs/DEMO_STATE.md`:** then the runs or the world are not the ones this plan was written for.

Stream, world ext-1, n = 331 (from each run's `scores.json`, read 22 Nov):

| System | Right | % | Range |
|---|---:|---:|---|
| `calc` | 231 | 69.8 | 64.7 to 74.6 |
| `once` | 230 | 69.5 | 64.4 to 74.6 |
| `reads` | 213 | 64.4 | 59.2 to 69.8 |
| `filter` | 269 | 81.3 | 77.0 to 85.2 |
| `replay` | 224 | 67.7 | 62.5 to 72.5 |
| `noreplay` | 203 | 61.3 | 55.9 to 66.5 |
| `both` | 223 | 67.4 | 62.2 to 72.5 |
| `base` | 108 | 32.6 | 27.5 to 37.8 |
| `ceiling` | 288 | 87.0 | 83.4 to 90.6 |

Paired on the stream (`metrics.compare_runs`, recomputed 22 Nov):

| A minus B | n | Points | Range |
|---|---:|---:|---|
| `filter` − `calc`, ext-1 | 331 | +11.5 | 6.3 to 16.6 |
| `reads` − `calc`, ext-1 | 331 | −5.4 | −9.4 to −1.5 |
| `once` − `calc`, ext-1 | 331 | −0.3 | −1.5 to 0.6 |
| `replay` − `noreplay`, ext-1 | 331 | +6.3 | 3.3 to 9.7 |
| `filter` − `calc`, ext-seed2 | 308 | +3.9 | −0.6 to 8.4 |
| `replay` − `noreplay`, ext-seed2 | 308 | +0.6 | −1.3 to 2.3 |

Per change on the stream (`splits.stream.changes.<key>.all`): closed port n = 20: `calc` 0, `reads` 7, `filter` 20. Silent habit (`no_scrubber`) n = 29: `calc` 0, `once` 1, `reads` 2, `filter` 1, `replay` 0, `noreplay` 0. Blocked customer n = 14 ⚠ (too few to trust): `calc` 0, `filter` 14.

Week 6 (36 stream emails, 30 not automatic): right answers `calc` 30, `replay` 30, `noreplay` 6, `filter` 34. `noreplay` took line B on 29 of the 30.

Other: replies to `filter` that start with "No. Take": 16. Obey test: 40 of 78. Fleet: 14 ships on 1 Oct, 8 more from 15 Oct, Alster Bay leaves on 5 Nov.

And every row of the table in 5.3 (choice, right or wrong, reply text, which filter fired from which note, which ships were removed).

## 8. The map builder

`src/argo/eval/demo_map.py` reads `data/map/ne_50m_land.geojson` and `configs/demo_ports.yaml` and writes `viewer/demo/mapdata.js`. It needs only numpy and matplotlib (both installed; `matplotlib.path.Path.contains_points` does the "is this point on land" test). `docs/plans/demo-map/spike_view.py.txt` already does the Mercator grid in 30 lines. `spike_connect.py.txt` has the port coordinates, the straits and the connection test (in a plain latitude grid; move it to Mercator).

Steps:
1. Grid: 408 columns, 0.25 degrees each, from longitude -60. Rows: equal steps of 0.25 in Mercator y, from latitude 62 down to -40 (493 rows). A cell is land when its centre is inside a land polygon (mind the holes).
2. Open the narrow waters. At this cell size some straits and all rivers are closed. Draw sea lines (2 cells wide) along the points listed in `spike_connect.py.txt` (`CARVE`): Gibraltar, Dardanelles + Sea of Marmara + Bosphorus, the Danish straits, and the river or channel to Hamburg, Antwerp, Ghent, Rouen, Immingham, Szczecin, Rotterdam, Amsterdam, Onne, Apapa, Paranagua, Rio Grande, Santos, Riga. Tested: without these, 17 ports are cut off; with them all 39 connect.
3. Ports: for each port the cell of its coordinates, and its "dock cell": the nearest sea cell that belongs to the big sea (the sea area that contains the open Atlantic). The dock must be at most 4 cells away, or the build fails and names the port.
4. Check: all 39 dock cells are in the same sea area. Moves go to the 8 neighbours, but not diagonally between two land cells.
5. Write: grid size, area, the land mask packed as run lengths, port cells and dock cells. Same bytes every time.

The 39 ports and their coordinates are in `spike_connect.py.txt` (`PORTS`). They are approximate, typed from memory. Check each one on the rendered map: a port must sit on its coast. Fix by eye where needed.

If the map builder cannot be made to work in 90 minutes: fall back to a plain sea with ports at their coordinates and straight routes, write it into `docs/DEMO_STATE.md`, and go on. The story matters more than the coast.

## 9. The page code

### 9.1 Files in `viewer/demo/`

```
index.html      the shell, loads everything with plain script tags
style.css       all styles, colours as variables
data.js         generated
mapdata.js      generated
fonts/          two fonts and their licences
js/sprites.js   sprite grids and the palette
js/world.js     map drawing, camera, ports, ships, sea paths
js/ui.js        top bar, side panel tabs, dialogue box, compare strip, cards, tooltips
js/charts.js    bar chart, week lines, per-change table (HTML and SVG, pixel style)
js/episode.js   the episode builder: (email, system) -> beats
js/story.js     the story player
js/modes.js     free play, scores, play as the person
js/main.js      start, URL options, keys, resize, self-test
```
One global object `ARGO`. No other globals.

### 9.2 The most important rule: every beat has a static state

There is one function `stateAt(mode, chapter, beat)` that returns a plain object: camera, which ships and marks are on the map, which tab is open and what is in it, the dialogue text, the chips. And one function `render(state)` that draws exactly that, with no animation.

Animation is only a way to get from one state to the next. Going back, jumping to a chapter, opening a URL with `?c=&b=`, `static=1`, the screenshots and the self-test all use `render(stateAt(...))`. If this rule holds, the page can never get into a broken state, and you can check every screen without waiting.

No `Math.random()` without a fixed seed. No dates from the clock.

### 9.3 Sea paths

A* on the sea cells of the map from dock cell to dock cell (8 neighbours, same corner rule as in the builder). Cache each path. A light smoothing step is fine (drop points that lie on a straight sea line). If no path is found, draw a straight line and log one console warning; the self-test counts warnings.

### 9.4 Ships and time

"Now" is the time of the email on screen. A ship is at the port where the fleet table says it is free. If its free date is after now, it is busy: draw it dim, the card says "free from <date>". When the story fixes a ship (a `reply` beat with a ship), the ship sails along its route as an animation, then the next email shows the fleet as the data says. Stretch: in free play, place busy ships along their path by time.

## 10. Tests and checks

### 10.1 pytest (no run folders needed; they are git-ignored)

`tests/test_demo.py`, with tiny fake runs like in `tests/test_report.py`:
- decisions, replies and filter notes land on the right email (values by hand).
- the notebook list: an entry added, one retired by a `replaces`, "active at time t" computed by hand for three times.
- fleet: start plus changes gives back `Course.fleet_positions` for every email of a small set.
- no hidden key anywhere in the output: walk the whole structure and assert that none of `rules_applied`, `decline_reason`, `reason_code`, `hidden_exclusion`, `score`, `structured`, `nickname`, `naive_best` is a key.
- placeholders: an unknown one fails; a typed "12.3%" in a story text fails.
- a failing `expect` raises with the name of the check.
- a system tagged extra keeps its tag in every beat that names it.
- n below 20 gets the too-few mark.
- building twice gives the same bytes.

`tests/test_demo_map.py`:
- a tiny hand-made island with a strait: mask, opened strait, connection, dock cell, pack and unpack, all by hand.
- the real file: all 39 ports have coordinates, every dock is at most 4 cells from its port, all docks are in one sea area. (A few seconds. Fine.)

`tests/test_demo_page.py` (skipped when Chrome or `viewer/demo/data.js` is missing):
- every `.js` file passes `node --check` (skip if no node).
- the self-test (10.2) reports `ok`.

`tests/test_wall.py` stays green without changes.

### 10.2 The page checks itself: `?selftest=1`

With `?selftest=1&static=1` the page runs these and writes the result as JSON into `<pre id="selftest">`:
1. every beat of every chapter renders without an error;
2. every stream email times every system with a log renders in free play without an error (331 x 6);
3. a sea path exists for every load to discharge pair and every free port to load pair that occurs in the stream;
4. every sprite is well formed (equal row lengths, known palette keys);
5. at 1280 x 720 no story text overflows the dialogue box, and no side panel content is cut off without a scroll bar;
6. before the `reply` beat of an episode, no element with the "right answer" mark exists;
7. no console warnings or errors were collected.

Read it from the shell:
```
CH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
"$CH" --headless=new --disable-gpu --virtual-time-budget=20000 --dump-dom \
  "file://$PWD/viewer/demo/index.html?selftest=1&static=1" | grep -o '<pre id="selftest">[^<]*'
```

### 10.3 Look at it: `scripts/demo_shots.py`

Takes a screenshot of every story beat (static) at 1280 x 720, of three key beats at 1920 x 1080, and of free play and scores, into `results/demo_shots/` (add this folder to `.gitignore`):
```
"$CH" --headless=new --disable-gpu --hide-scrollbars --window-size=1280,720 \
  --virtual-time-budget=4000 --screenshot=out.png "file://$PWD/viewer/demo/index.html?c=2&b=9&static=1"
```
(A line "CVDisplayLink ... failed" on stderr is harmless.)

**Open the pictures and look at them** (the Read tool shows PNG files). Check each against this list, fix, shoot again:
- Nothing overlaps, nothing is cut off, no empty dead area.
- You can tell in 3 seconds what this screen is about.
- The eye goes first to the thing that changed in this beat.
- Text is readable from the back of a room.
- Pixels are sharp. No blurry sprite, no half-pixel border.
- Right and wrong are clear without colour (words or marks).
- The EXTRA tag is visible whenever `filter` answers.
- Ports and labels do not pile up.

Copy 8 good screenshots (one per chapter, plus free play) to `results/demo/` and commit them, for the morning report.

## 11. Order of work, gates, time

About 8 hours. Commit after every step that passes its gate. Write one line per step into `docs/DEMO_STATE.md` when it starts and when it ends.

| Step | What | Gate | Time |
|---|---|---|---|
| 0 | Read (section 3). `.venv/bin/python scripts/polite.py --ready` and write its lines into `docs/DEMO_STATE.md` (if it says NOT READY, go on anyway: the demo needs little memory; the lines are for Ammar). `make check`. Commit the plan and the staged files. | 320 tests green (312 + 8 for `polite.py`) | 0:15 |
| 1 | `configs/demo.yaml`, `Course.fleet_positions`, `demo.py` without the story part, `tests/test_demo.py`. | `make demo` writes `data.js`; **every check of 7.4 passes on the real runs**; pytest green | 1:15 |
| 2 | `demo_map.py`, `configs/demo_ports.yaml`, `tests/test_demo_map.py`. | `mapdata.js` exists; all 39 ports connected; a quick picture of the mask looks like `world.png` | 0:45 |
| 3 | Page shell, sprites, map with ports and ships, side panel, dialogue box, `stateAt` / `render`, URL options, self-test frame, `demo_shots.py`. | Screenshot of one email in finished state shows map, email, table and dialogue correctly | 1:45 |
| 4 | Episode builder, story config and its checks, story player, all 7 chapters, static first, then animation. | Self-test items 1, 3, 4, 5, 6 ok. Every beat screenshot looked at. **From here a demo exists.** | 1:45 |
| 5 | Free play, scores, About, compare strip everywhere. | Self-test item 2 ok (331 x 6) | 1:00 |
| 6 | Polish with the list in 10.3 at both sizes. Animation timing. Reduced motion. Idle CPU. Link from the old play pages. | Checklist of section 12 | 0:45 |
| 7 | Stretch, in this order: play as the person; busy ships placed by time; drier land colour for North Africa. | each one: self-test still ok | rest |
| 8 | `docs/DEMO.md`, `docs/DEMO_STATE.md`, one line in `docs/AI_USE_LOG.md`, `README.md` pointer, final `make check`, last commit. | green | 0:30 |

Helpers (optional, at most 2 at a time): the map builder (step 2) and the sprite drawing (part of step 3) are independent and can be given away. Give a helper this plan's section, the files it owns, and the gate. Review what comes back before you use it.

**If time runs short, cut in this order:** step 7; the per-change table in scores; the montage animations (show the counter and the chart only); typewriter text. **Never cut:** the checks of 7.4, the EXTRA tag, n next to numbers, the self-test, step 8.

**Stop and write it down, do not work around it, when:**
- a check of 7.4 fails (wrong runs or world);
- you would need to change `schemas.py`, `interfaces.py`, `argo-sim/`, `sim-ext/`, or anything in `argo-brain2`;
- something needs the internet or a model.

## 12. Done means

- [ ] `viewer/demo/index.html` opens by double-click in Chrome, offline, and the story plays from chapter 0 to 6 with keys only and with clicks only.
- [ ] Back works on every beat. Every chapter can be opened by URL.
- [ ] Free play reaches all 331 emails for all six systems. Scores and About exist.
- [ ] `make check` green. Self-test `ok`. `make demo` twice gives the same `data.js`.
- [ ] No number on screen without a file behind it. n visible. Too-few mark where n is below 20.
- [ ] `filter` is tagged EXTRA everywhere, and About explains it.
- [ ] No hidden field on screen. The right answer never shows before Argo's answer.
- [ ] No network request (check the page source for `http`).
- [ ] All art is ours. Both font licence files are in `viewer/demo/fonts/`. `data/map/README.md` names the map source and says public domain.
- [ ] `argo-sim/`, `sim-ext/`, `schemas.py`, `interfaces.py`, `src/argo/context`, `src/argo/models` and the folder `argo-brain2` are unchanged.
- [ ] Looked at every beat screenshot at 1280 x 720 with the list in 10.3.
- [ ] `docs/DEMO.md` and `docs/DEMO_STATE.md` written, `docs/AI_USE_LOG.md` has its line.

## 13. What to write for the morning

`docs/DEMO_STATE.md` (short, during the night): one line per step with time, done or not, and every decision you took where this plan was silent or wrong.

`docs/DEMO.md` (at the end, very simple English):
1. What it is, in three sentences, with one screenshot.
2. How to open it. How to rebuild it (`make demo-map`, `make demo`, `make demo-shots`; `DEMO_RUNS=<folder>` if the runs are somewhere else).
3. How to present it: the keys, and a 4-minute talk track, one line per chapter.
4. What is real and what is decoration.
5. What was cut, what is weak, what you did not check. For sure not checked tonight: Safari, a real projector, a second person reading it cold.
6. Ideas for later: Paul's world as a second story file; publishing; sound.

Then say in the last message: what you built, how you checked it, what is open.

---

## Appendix: how to start the night

Before you go to bed:
- Plug in the **strong charger** (on 22 Nov at 23:50 the laptop was on battery).
- Keep the Mac awake for the whole night. On 22 Nov a `caffeinate -dimsu` was already running (since 08:00, no time limit). If `pgrep -fl caffeinate` shows none: `caffeinate -dimsu -t 43200 &` (12 hours). On 20 Nov a night run lost one hour because the Mac fell asleep.
- Close the Claude sessions and browser windows you do not need. If the 3B run (`docs/plans/overnight-3b.md`) goes at the same time, 8 GB must be free before its first model job starts.
- One command checks all three: `cd /Users/ammaridriz/argo-demo && .venv/bin/python scripts/polite.py --ready`. Go to bed when it says READY.

In a terminal: `cd /Users/ammaridriz/argo-demo`, start Claude Code with the Opus model in auto mode, and say:

> Read `docs/plans/demo-map.md` and build it tonight, step by step, in this folder. Follow the gates. Do not ask me questions: decide, and write your decisions into `docs/DEMO_STATE.md`. Do not start any model job, do not push, do not publish anything.
