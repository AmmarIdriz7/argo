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
- 22 Nov 16:40 (Claude, branch d/overnight-3b): plan only, docs/plans/overnight-3b.md, for one more 3B night on gates R3/R4 (obey): checkpoint scan of tries 4 and 5, try 6 with a fair note mix (distractor sentences no more often than their changing twins), stricter checkpoint pick (R1 and R2), try 7 only if try 6 beats 51.3% obey. Needs Ammar's approval (past the stop rule). Nothing built or run.
- 22 Nov 23:55 (Claude Fable 5.2, planning session for the demo): two additions to `docs/plans/overnight-3b.md` so it can run in the same night as the demo build in `/Users/ammaridriz/argo-demo`: new run ids for the step 5 stream runs (the old run folders would be written into), and a section on sharing the laptop (8 GB free before the first model job, readiness check, battery guard). Text only, no code changed, no model loaded. `make check` not run again for this commit: the code is the same as on `e/demo-map`, where it passed (320 tests) at 23:55.
- 23 Nov 03:05 (Claude Opus 5.5, branch d/overnight-3b): built steps 1 to 3 of docs/plans/overnight-3b.md with tests (commit c9c26e5, make check 321 passed): checkpoint scan script, fair note mix, pick needs R1 and R2. Dry runs checked (try 6: 2527 examples, 0 dropped, every distractor sentence used less often than its twin; try 4 data unchanged). No model job ran: polite.py --ready said NOT READY for the whole hour from 02:00 to 03:00 (4.1 to 4.7 GB free, 8 GB needed). Results section in the plan; approval O1 in docs/DECISIONS.md.
- 23 Nov (Claude Fable 5.2, branch d/overnight-3b): plan only, `docs/plans/overnight-obey-fix.md`, two versions on the same day. It names three problems (the model copies the calculator, too few examples per change, it ignores half of its notes) and one cause (the "top-money ship" habit), with counts from old result files and the history data (no model run). Fixes: show only notes about this email, use every correction 10 times, let the calculator rank and the model only say yes or no per ship, one more one-call try. Needs Ammar's OK (two training runs past the stop rule, gates passed by a chain, new stream runs). Nothing built or run.
- 23 Nov 17:10 (Claude Fable 5.2, branch d/overnight-3b): unpacked the try 6b results from a second laptop (zip with gates, summary, logs and the 13 MB adapter) into `runs/brain2/try6b/` (not in git) and copied the gate file to `results/brain2_try6b_gates.json`. Checked that the training data match our dry run (2,527 examples, 0 dropped, N label 1,335). Result: obey 71 of 78 (91.0%, range 82.6 to 95.6), fooled 36 of 39 (92.3%), R1 88.2, R2 82.8. Written into `docs/plans/overnight-3b.md`, the README timeline and `docs/plans/overnight-obey-fix.md`. One count without the model: the note rule of the fix plan would hide all 39 distractor notes of the test and keep all 78 changing notes. No model was loaded.
- 23 Nov 18:36 (Claude Fable 5.2, with Ammar, branch d/overnight-3b): the try 6b result written into every place that stated the old note result (40 of 78). Outside the repo: slide 3 of the Tuesday deck (a small before/after box under the chart, new speaker notes) and the presenter guide (Claude doc). In the repo: `docs/STATUS_EXT.md` (top box and section 7), `docs/writeup/PAPER_DRAFT.md` (status note, abstract, 6.2, 8, Appendix B, one TEAM note on the title), `docs/writeup/GAP_ANALYSIS.md`, `docs/writeup/INSTRUCTOR_CRITIQUE.md`, `docs/tuesday/questions.md` (question 5), `docs/tuesday/slides.md` (now a copy of the live deck's speaker notes), `docs/RUN_TRY6.md`, and the tries figure F3 (try 6b added in `scripts/paper_figures.py`; only F3 was redrawn). No model was loaded and no stream number changed. Not done: the per-case compare of try 6b against try 4 (`results/brain2_obey_compare.json`), which needs one model job.
