# Night run state (2026-11-20 -> 21, morning 08:00)

Started 23:32 PST. Lead: main session. Branch night/2026-11-20.

## Decisions taken at P0
- Paul's version 2 is NOT here. `drive-download-20261120T224451Z-1-001.zip` holds `README.md` + `argo-sim.zip`,
  both byte-identical to version 1 (19 Nov). No `DATA.md`. => run on version 1.
  - table numbers: fallback from `ship_evals` through the allowed-field list (B1/P1).
  - scrubber message: wrapper replaces it by "No. Take {ship}." (B4.4).
  - change exams (500): do not exist in v1. Use weekly probes split by `rules_applied` instead, n reported.
- History operator notes (`operator_note` in label files): Paul's README names them as the place a learner finds the
  unwritten ballast habit, so the history view passes them (text only). Recorded for FOR_PAUL.
- Laptop was on battery at start (73%). caffeinate -dimsu running.

## Phase log
- P0 done 23:40: branch, caffeinate, v2 check, this file.

## Next
- P1 data door + contracts (agent), P2 model bench (agent), in parallel.

## Blocked
- none

## Crash and restart (21 Nov)
- 23:44 the laptop froze (jetsam, out of memory). Cause: P2 LoRA test in scripts/bench_speed.py with batch 4,
  max-seq-length 4096, 16 layers, no memory limit. Inference part had finished: 1.5B 4-bit, 2.43 s/email,
  667 prompt tokens mean (max 832), peak 1.72 GB (runs/speed/Qwen2.5-1.5B-Instruct-4bit/speed.json).
- 00:00 restart. Plan got B1a (memory guardrails). venv rebuilt in ~/argo (the copied one pointed at the Desktop venv).
- Built and tested scripts/guard.py (phys_footprint, free memory, pressure) and scripts/mlx_lora.py, src/argo/models/mlx_safe.py.
  Found: MLX memory limit is soft (1.5 GB array allowed under 0.5 GB limit); RSS misses GPU memory. Guard uses footprint.
- Commit b0c394e. caffeinate restarted. Morning = 09:00 (Ammar: "9 hours from now" at 23:58).
- P1 state at restart: contracts changed (uncommitted), course.py, operator.py, baselines.py, ranker.py, tests pass (30). G1 not yet checked, no harness.

## Orchestration
- Lead = main session, commits only by the lead. Workflows with at most 3 agents at once, at most 2 while a model job runs.
- 00:03 free memory 7.1 GB (< 9 GB). Biggest: claude.exe x2 (0.7 GB), corespotlightd, Granola. By B1a/P0: prefer 1.5B. memwatch.py backstop running (runs/night/mem.log, kills python > 9 GB).

## P1 + P2 done (00:17), commits 74d5e3e, 6aa20fb, d1ce58f
- G1 36/36 (stream B1 28.3, B2 43.7, B3 78.1, B4 93.3). G2 passes both models.
- Speed: 3B 0.351 s/email, 0.713 s/LoRA step, peak 3.66 / 4.08 GB. 1.5B 0.18 s, 0.425 s, 2.79 / 3.33 GB. B6 est 2.8 h (3B).
- Lead decisions:
  - Model: 3B (qwen-research licence, note in report). Fallback to 1.5B if obey test < 80% gets no better, or memory > 5 GB with notebook prompts.
  - Drop `nickname` from the public table (it equals hidden structured lexicon; would leak the nickname exam). Note in FOR_PAUL.
  - News/documents visible to a system when available_at <= received_at of the email (same rule as B4 news_at). Fix course.days().
  - EU carbon cost column stays out (v1 leaks the memo date). ETS memo has no public price -> FOR_PAUL.
  - LoRA prompts must stay <= 1024 tokens; prompt builder keeps a short handbook; count dropped examples.
- Open from wall review: strengthen wall import test, value-level table test, argo-sim byte-identical test, config version check.

## Sleep problem (found 01:20)
- At 00:02 `pgrep caffeinate || start` found Claude Code's own short `caffeinate -i -t 300`, so the run's caffeinate never started.
  The Mac idle-slept from 00:21 and mostly slept until 01:20 (only short dark wakes). About 1 hour lost.
- 01:21 started `caffeinate -dimsu -t 30000` (pid 20997, until ~09:40). Check with `pgrep -fl "caffeinate -dimsu"`.

## P3 done (01:24), commit 02ebd18. G3 passes (B3 full 78.1, smoke 41 s awake, 144 tests)
- V1 base 3B picks N ~95%: smoke stream 32.9% (12.3% without automatic). Honest start point; trained versions fix it.
- Keyword router: 100% on Paul's templates, 50% on Claude's paraphrases (n=80) -> fitted to templates; model router in P5.
- Librarian: 68/68 history, reopen 2/2.
- guard.py now holds runs/night/model.lock -> one model job at a time on the laptop, all agents included.
- 01:25 queue loop started: scripts/queue_loop.sh (stop: touch runs/night/STOP). Baselines done, V1 dev/full running.
- 01:30 WF3 = P4 started (brain builder + notebook-versions builder, then G4 check). Max 2 helpers (model running).
- Cutoffs: no new model job after 07:30. Reports from 07:45. Morning 09:00.

## 04:30 status
- Done in queue: V1 dev/full, V2 dev/full, V4b-replay full (44 min), V4b-no-replay full. No guard kills; peak 4.54 GB; min free 4.2 GB.
- V2 chosen on dev = step 364 lr 2e-5: picks A (first line) always -> equals B3 (89.1% dev). Honest finding: brain learned to copy the calculator.
- Obey test (B4.6) low: notebook adapters ~29% (n=14). Brain builder tries aug3 (23 min training). B4.6 fallback = base model, which answers N ~95% -> lead will decide at ~05:15.
- Notebook builder done: V3/V4a built, smoke on base model. Prompts <= 1024 (V3 mean 878, V4a 900).
- Fixed: tests/test_queue.py used the real model.lock and hung behind model jobs; queue.run_queue now takes lock=.
- 04:30 WF4 = P5 started (1 builder: V4c, V4c-move, model router; then check). Brain builder (WF3) still running.

## 04:45 P4 done, commit a06518c. G4 passes (independent check: V2 = B3 on all 238 dev emails, no leaks, 0 kills, peak 4.54 GB)
- Obey test: notebook adapters 0% / 23.3% / 3.3% / 23.3% (n=30). Base model 96.7% but trivial (answers N).
- Lead decision: V3/V4a primary on base model (B4.6), plus variant on V2 adapter (configs/night_nb_v2.yaml) so V4a vs V4c is fair.
  Jobs v3-full, v4a-full, v3-v2adapter-full, v4a-v2adapter-full appended.
- 04:47 WF5 = docs writer (FOR_PAUL, DECISIONS, README, CLAUDE.md, AI_USE_LOG, MEMORY_INCIDENT). No model.
- 04:42 docs committed. Correction: DOC-005 does state USD 80 per allowance; what is missing publicly is CO2 per ship/voyage.
- 04:50 P5 committed. Jobs v4c-full, v4c-move-full appended (start from V2 adapter). Stretch: V2-shuffled builder started (B6 #9). Nickname exam cut (B7 #3).
- 05:05 stretch done: V2 reads position only (dev: shuffled top-1 56.3 vs 89.1; calc-best at chance 47.6%). v2-shuffled-full appended.
- 05:05 make report works on real runs. Results so far (stream top-1, n=343): V1 28.6, V2 78.1 (= B3), V3/V4a base 28.3/28.6,
  V3/V4a on V2 adapter 78.1, V4b both 78.1. B4 93.3. Brain ignores notebook -> notebook gap 78.1 -> 93.3 unrealized.
- 05:10 EXTRA (not in plan, labelled so): notebook as a code filter (V3-filter, V4a-filter), public text only, generic keyword parsing.
  Builder + adversarial checker. Deadline 06:30, full runs before 07:30.
- 06:28 filter extra committed; v4a-filter-full and v3-filter-full appended.
- 06:38 all model jobs done (0 guard kills). Queue stopped (runs/night/STOP). Stream: V1 28.6, V2 78.1, V4a/V4b/V4c 78.1, V4c-move 79.0, V2-shuffled 26.2, V3-filter 88.9, V4a-filter 92.4, B4 93.3. 06:40 P8 reports started.
- 06:52 P8 done: STATUS.md, tuesday/slides.md, questions.md (number-checked, 10 fixes). make check green. Final commit. caffeinate and memwatch stopped.
## Next (for Ammar)
- Read docs/STATUS.md "Read this first", open viewer/index.html. Decide section 10. Nothing pushed; branch night/2026-11-20 is local.
