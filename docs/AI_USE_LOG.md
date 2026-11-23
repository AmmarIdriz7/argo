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
- 21 Nov 21:45 (Claude, branch d/colab-check): Colab check, see docs/COLAB_CHECK.md. Official Google Colab CLI 0.8.0, free T4 only, 0 compute units spent. Uploaded only rendered history prompts (approved). Sanity: V2 on Colab 88.7% (MLX) and 89.1% (HF port) on dev, n=238, laptop 89.1%. The T4 is not faster than the laptop for 3B. Try 1 (shuffled rows, 3B) fails R1 and R2 (57.6%, 63.4%). 7B try 1 did not finish: the laptop slept without caffeinate (runtime 1 lost while idle), runtime 2 stopped by Colab at step 1,050, then no GPU.
- 22 Nov 08:05 (Claude, branch d/colab-check): --resume for the HF trainer and scripts/colab/night_7b.py (free T4 only, approved files only, checkpoints copied home, goes on after a Colab stop). Reviewed by a 31-agent workflow (code review plus a number audit of COLAB_CHECK.md; 27 confirmed findings, all fixed except splitting a few long sentences in the doc). Rehearsed on a free CPU runtime. No 7B result: Colab refused all 24 T4 requests from 23:34 to 07:08. The laptop slept 06:31 to 08:00 because caffeinate had been ended; restarted.
- 22 Nov 16:05 (Claude, branch d/colab-check): 7B try 1 finished on free Colab (runtime from 14:09, 0.00 compute units). Fails R1 and R2: 68.9% and 73.1% on all 238 dev emails (3B: 57.6%, 63.4%; untrained 7B: 59.7%, 58.4%). The trained 7B never picks N. Resume test passed (steps 1 to 5 equal, 6 to 8 within 0.0014). Before that, the laptop script hung for 2 h 20 min in a colab call and lost runtime 3; fixed with process-group timeouts (0fb011b). Numbers in docs/COLAB_CHECK.md sections 1, 5, 7, 9.
- 22 Nov 16:45 (Claude, branch d/colab-check): correction in docs/COLAB_CHECK.md: the 7B try 1 (68.9/73.1) beats the Colab HF 3B but not the laptop MLX 3B with the same settings (71.0/73.1, a/ext-data results/brain2_try1_gates.json).
