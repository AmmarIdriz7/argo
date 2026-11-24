# AI use log

The syllabus requires that substantive AI use is disclosed and that we can explain everything we submit. Add a line whenever an AI tool did real work. The writeup's disclosure section is written from this file.

| Date | Who | Tool | What it did | What the person checked or changed |
|---|---|---|---|---|
| 2026-11-19 | Ammar | Claude Code | Drafted the project plan, experiment design, data strategy, interview guide, workstream briefs and the data contracts (`schemas.py`, `interfaces.py`, tests) from the proposal deck and the syllabus | To be reviewed with Paul and Anton at the kickoff |
| 2026-11-20 | Ammar | Claude Code | Turned the kickoff (transcript and sheet) into the night plan `docs/NIGHT_RUN.md` | Ammar read it and started the run |
| 2026-11-20 to 21 | Ammar | Claude Code (one lead session plus a few helper agents) | The night run. Built all code on Paul's data, version 1: data door and operator wrapper, baselines B0 to B5, harness, metrics, report, play page, notebook, librarian, router, ranker, LoRA training, V1 to V4c, memory guard. Ran the model jobs on the laptop. Wrote the team docs. Details below. | Not yet. See "What a person must check" below |

## The night run of 20 to 21 Nov (details)

Source for all of this: `runs/night/STATE.md` and `git log` on branch `night/2026-11-20`.

**What Claude built.** Commits in order: Paul's simulator and the plan, the memory guard (after the crash), the contracts fitted to Paul's data, P1 (data door, operator wrapper, baselines), P2 (speed test, ranker), P3 (harness, systems, queue, notebook, librarian, keyword router, report, play page), P4 (LoRA training, V2, weekly retrain V4b, obey test, notebook versions V3 and V4a). V4c, V4c-move and the model router were still being built when this was written. Claude also wrote `data/paraphrases.json` (80 new wordings of operator reasons, marked as written by Claude) to test the router.

**How it was checked.**
- **Gates** (a gate is a check that must pass before the next phase):
  - G1: our baselines give exactly Paul's numbers on the stream (28.3, 43.7, 78.1, 93.3). 36 of 36 checks pass.
  - G2: the model's labels are single tokens, the ranker gives a full ranking, 20 emails run. Passes for both models.
  - G3: `make smoke` plays two weeks with B3 and V1 and `make report` builds a table. Passes (41 s, 144 tests).
  - G4: V2 on `history/dev` is not worse than B3 by more than 5 points. Passes: V2 equals B3 on all 238 dev emails.
- **Independent checker agents:** a separate Claude agent, which did not write the code, checked the wall (no hidden field reaches Argo's code) and checked G4 (no leaks, no guard kills). The wall review asked for stronger tests (import test, value-level table test, `argo-sim` byte-identical test, config version check).
- **Tests:** `make check` (ruff and pytest) before every commit.

**What went wrong.**
- **Crash at 23:44 on 20 Nov.** A LoRA speed test filled the 16 GB memory and the laptop froze. Claude added guardrails (guard, lock, MLX limits, safe LoRA script, backstop watcher, fewer agents). After that: 0 kills, highest job peak 4.54 GB (`runs/night/guard.log`). Full story: `docs/MEMORY_INCIDENT.md`.
- **Sleep problem.** At 00:02 the check "is caffeinate running?" found Claude Code's own short caffeinate, so the run's own one never started. The Mac slept from 00:21 to about 01:20. About 1 hour was lost. Fixed at 01:21 with a long `caffeinate -dimsu`.
- **A test hung** because it used the real model lock and waited behind running model jobs. Fixed: the queue takes the lock as a parameter.
- **Honest findings, not bugs:** the trained brain V2 learned to always pick the first line of the table (it equals the calculator). The notebook adapters did not follow notebook lines (obey test 0% to 23.3%, n = 30, `runs/brain/CHOICE.json`), so V3 and V4a use the base model. The keyword router is 100% on Paul's templates but 50% on new wordings (`results/context_scores.json`).

**What a person must check.**
1. Read the wall: `src/argo/sim/course.py` and `tests/test_wall.py`. Is it true that no hidden field reaches `src/argo/context` or `src/argo/models`?
2. Check the numbers in `docs/STATUS.md` against `results/` and `runs/`. Every number should name its file.
3. Read `data/paraphrases.json`. Are the 80 wordings fair and realistic?
4. Check the lead decisions in `docs/DECISIONS.md` (N1 to N14), mainly N5 (history operator notes), N8 and N9 (columns left out), N14 (base model for V3 and V4a).
5. Run `make check` and `make smoke` yourself on a clean checkout.
6. Each of us must be able to explain every part we present. The code is from Claude, so read it before the writeup.

- 21 Nov 06:50 (Claude, night run lead): P8 reports written (docs/STATUS.md, docs/tuesday/) by a writer agent and checked number by number by a second agent (8 fixes in STATUS.md, 2 in slides.md). All model jobs ended 06:38, 0 guard kills, peak 4.68 GB, lowest free memory 4.18 GB.
- 22 Nov (Claude, helper on branch a/ext-data): `scripts/extra_analyses.py` recomputes the paper's "scratch script" numbers (re-grade point 4) from `runs/*/log.jsonl`, `scores.json` and the world labels into `results/extra_analyses.json`; 90 cited numbers checked, 4 small text claims corrected in the paper and `docs/STATUS_EXT.md`; test `tests/test_extra_analyses.py` on hand-made runs; `make check` passes.
- 22 Nov, 23:45 (Claude Fable 5.2, planning session, branch `e/demo-map`): plan for the clickable pixel-map demo "Argo Harbor" (`docs/plans/demo-map.md`). No model loaded. Story emails and all expected numbers read from `/Users/ammaridriz/argo-brain2/runs` (`scores.json`, `log.jsonl`) and recomputed with `argo.eval.metrics.compare_runs`; map idea tested in a throwaway script (39 of 39 ports connect by sea after opening 17 straits and rivers). Staged, not committed: two open-licence fonts, the Natural Earth land file, planning scripts. `make check`: 312 passed, lint clean. Nothing built yet.
- 23 Nov (Claude, helper on branch `e/demo-map`, step 4 of `docs/plans/demo-map.md`): the story of the demo. `configs/demo_story.yaml` (7 chapters, 67 beats, glossary of 11 words), `src/argo/eval/demo_story.py` fills every number from the data and stops the build on an unknown placeholder or a typed result; story player `viewer/demo/js/story.js`, charts `viewer/demo/js/charts.js`, self-test items 1, 5 and 6 for the story, a screenshot of every beat. No model loaded. `make demo` 276 checks pass and builds the same bytes twice; `make check` green; page self-test ok.
- 23 Nov, 01:56 to 04:43 (Claude Fable 5.2 as lead with Claude Opus helper agents, branch `e/demo-map`): built the clickable pixel-map demo "Argo Harbor" (`viewer/demo/`, `docs/DEMO.md`) after `docs/plans/demo-map.md`. A replay of the ext-1 runs, no model loaded, no model job started. One Opus agent built each step (data builder, map builder, page and sprites, side panel and email walk, story, modes, polish); the lead checked every gate itself (`make check`, the 276 checks of `make demo` against the run files, the page self-test, the screenshots) and made the commits. Night log with all decisions: `docs/DEMO_STATE.md`. Not checked: Safari, a projector, a person clicking through it by hand.
- 23 Nov, about 14:05 to 14:35 (Claude Fable 5.2, lead session, branch `e/demo-map`): after Ammar found the demo too hard to follow, added a short tour that the page now opens with (`viewer/demo/js/tour.js`, part `tour` in `configs/demo_story.yaml`): one path, one Next button, 15 steps, the side panel shows the loop "email, Argo suggests, a person checks, Argo remembers". The first version stays as "all details". No model loaded. `make check` 355 passed, `make demo` 276 checks, page self-test item 11 and the animation check cover the tour. Not checked: a reader from outside, Safari.
- 23 Nov, about 14:45 to 15:20 (Claude Fable 5.2, lead session, branch `e/demo-map`): on Ammar's remark, the tour's side panel became a mail window: the inbox of the first day, the email, a reply draft that is typed on screen, the person's check, the notebook. The draft sentence is a fixed text of ours around the ship from the run log (said on the page at step 5 and in `docs/DEMO.md` section 4). No model loaded. `make check` 355 passed, page self-test and animation check ok.
- 23 Nov, around 15:00 (Claude Fable 5.2, lead session, branch `e/demo-map`): on a picture and a remark from Ammar, made the mail views of the tour clearer: a picture of who acts in each step, captions that say what happens (ships that can carry it, why a ship is out, to whom the reply goes, draft or sent), the email folds to one line when its step is over. No model loaded. `make check`, page self-test and animation check ok.
- 23 Nov, about 15:30 (Claude Fable 5.2, lead session, branch `e/demo-map`): on Ammar's remark, the tour's right side became a mock-up of a mail program in the style of Outlook with an assistant: list of emails, the open email with its exact text, and Argo under it (Draft reply, the draft, Send or Edit draft, the note). The four steps moved into the top bar. The page and `docs/DEMO.md` say what is mock-up and what is from the runs. No model loaded. `make check`, page self-test and animation check ok.
- 23 Nov, about 15:50 (Claude Fable 5.2, lead session, branch `e/demo-map`): on Ammar's remark, made the mail program of the tour lighter: the email folds while Argo works, a quiet one-line list of emails, the ship list only where the notebook removes ships, no repeated quote in the dialogue box. No model loaded. `make check`, page self-test and animation check ok.
- 23 Nov, 15:24 (Claude Fable 5.2, lead session, branch `e/demo-map`): on Ammar's request published the demo page with the Vercel command line tool: https://argo-harbor.vercel.app (project `argo-harbor`, only the files of `viewer/demo/`). Checked that the files hold no private details, that every file loads at the public address, and one picture of the live page.

