# Gap analysis: what an A+ final project needs, what Argo has, what is missing

Written Sat 21 Nov 2026 by Claude (branch `a/ext-data`, worktree `argo-brain2`). Draft for the team; nothing here is decided.
The ext queue (`configs/jobs_ext.yaml`) is running while this is written. Its results are not known, so rows that depend on it say `[[EXT: ...]]`.

## How to read this page

- **Need:** what the course asks for. Each need names its source: the official syllabus (`/Users/ammaridriz/Desktop/bcourses/syllabus_official.md`, "LG" = learning goal), the lecture notes (`/Users/ammaridriz/Desktop/bcourses/notes/`, "L1" = lecture 1), or our proposal deck (`Argo Proposal deck progress.pdf`, "P").
- **Have:** what exists now, with the file that shows it. Numbers come from `docs/STATUS.md`, `results/`, or the night run folders `/Users/ammaridriz/argo/runs/<id>/scores.json`.
- **Missing:** the honest gap.
- **Prio:** 1 = without it the grade drops; 2 = clearly raises the grade; 3 = nice to have.
- **Owner:** a suggestion only. Paul = data and experts, Anton = training and replay, Ammar = tech lead and integration, Claude = code, numbers and drafts that a person must check.
- **When:** "talk" = before the talk on Tue 1 Dec (or Thu 3 Dec, still open: `docs/DECISIONS.md`, O1). "paper" = before the writeup is due on Fri 11 Dec. "no" = not realistic; write it as a limit.

Dates: today is Sat 21 Nov. Project studio with the professor: Tue 24 Nov. Talk: 1 or 3 Dec. Writeup: 11 Dec.

> **Status update, 22 Nov (after the ext run).** The last column of every table now says what is done. Sources: `docs/STATUS_EXT.md`, `docs/writeup/PAPER_DRAFT.md` (second draft), `results/`. The five gaps in Section 1: gap 1 still holds (no planned version beats B3 on ext-1 or ext-seed2; the filter extra beats it on ext-1, +11.5, but not clearly on ext-seed2, +3.9, range −0.6 to 8.4); gap 2 holds (same-email obey test: try 4 51.3%, try 5 26.9%, n=78, `results/brain2_obey_compare.json`); gap 3 is **closed, then re-opened as a weaker result** (replay vs no replay +6.3, range 3.3 to 9.7, n=331 on ext-1; the replication on ext-seed2 gives +0.6, range −1.3 to 2.3, n=308, no collapse week, so it is one event in one world; `docs/STATUS_EXT.md` section 4); gap 4 is **partly closed** by the control test (measured, but no human data); gap 5 is **partly closed** (ext-seed2 run once per system, predictions committed in `666a7ad`).
>
> **Status, 24 Nov.** Try 6b, trained to follow notes (91.0%, 71/78; try 4: 51.3%), follows every note: in post-hoc runs on the test weeks, with the note rule, it said "no ship" on 236 of 277 emails and got 40.8 right per 100 on all test emails (calculator 69.8; world 2: 41.6 against 76.6), and weekly retraining repaired it (both together, world 1 only: 72.5 against 69.8, not clear). So the open gap is "teach the model which notes apply", not "the model is too small" (`results/brain2_try6b_gates.json`, `results/night2_facts.json`, `docs/plans/night-23nov.md`).

---

## 1. The five biggest gaps (read this if nothing else)

1. **No planned model version beats the calculator.** V2, V4b and V4c all give 78.1% on the stream, the same as B3 (`results/table.md`, n=343). The only system clearly above B3 is the filter extra (92.4%), and it was built after seeing the results. The paper's main claim cannot rest on it. The ext runs with the new brain (rank column, `runs/brain2/try5`, `runs/brain2/try4`) are the last chance for a planned version to beat B3 `[[EXT: runs/ext1-v4a-r-full/scores.json and runs/ext1-v4c-r-full/scores.json, splits.stream.all.top1, against runs/ext1-b3-full]]`.
2. **The small brain ignores its notebook.** Best obey rate 54.8% (try 4, n=42) and 26.9% on the larger test (try 5, n=78, range 18.3 to 37.7); the bar was 80% (`results/brain2_try4_gates.json`, `results/brain2_try5_gates.json`). This is a real finding, but it means "learning in context" was never tested with a model that reads its context.
3. **Forgetting is untestable so far.** Replay and no replay give the same numbers (88.8% on the old-skills exam in weeks 0, 4 and 8, `docs/STATUS.md` section 5) because the brain never left line A. The course puts forgetting and replay at the centre (LG1, L6). `[[EXT: runs/ext1-v4b-replay-r-full vs runs/ext1-v4b-noreplay-r-full, splits.retention.by_week and change_exams rounds own vs end]]` may change this.
4. **No human-centered evidence.** The central question says "reliable, controllable, and useful to people" (syllabus). We have no user or expert study of control, consent, or trust. The expert calls (Paul, `docs/DECISIONS.md` K16) have not happened yet.
5. **One company, and the test stream was used many times.** All night results are on one simulated company and one 8-week stream that 13 full model runs touched (`docs/STATUS.md` section 11). The second world `ext-seed2` (same company, new emails) is the closest thing to a fresh test `[[EXT: runs/seed2-*-full/scores.json]]`. It is not a second company.

---

## 2. Learning goals of the course

| # | Need (source) | Have (file evidence) | Missing | Prio | Owner | When | Status (22 Nov) |
|---|---|---|---|---|---|---|---|
| 2.1 | Explain distribution shift, online adaptation, catastrophic forgetting (LG1; L4, L5 shift types; L6 forgetting) | 6 dated changes in the stream (`docs/STATUS.md` section 4); weekly retrain V4b; old-skills exam in weeks 0, 4, 8 (section 5) | The paper does not yet name the shift type of each change (closure = concept shift for that port; new ships = covariate shift of the table; L4). Forgetting not observed (gap 3 above). | 1 | Claude drafts, Ammar checks | paper | **Partly.** Shift types named (paper Sec. 2); forgetting observed once: no-replay week-6 collapse, replay +6.3 (3.3 to 9.7) on ext-1, but **not replicated** on ext-seed2 (+0.6, −1.3 to 2.3; paper 6.3). Reported as "a collapse in one world" |
| 2.2 | Compare memory types: parameter, context, retrieval, episodic, external tools (LG2; L1 round 5; L9 "what lives where"; L10 episodic/semantic/procedural) | Parameter: V2, V4b (`runs/v2-full`, `runs/v4b-*-full`). Context: notebook (`src/argo/context/notebook.py`). Retrieval: librarian and entry selection by customer/port/ship (`notebook.py`, `select`). Episodic: "example" entries. External tool: the calculator that ranks ships (B3). | A parameter memory that learned anything beyond "take line A" (`docs/STATUS.md` section 3, shuffle test). So the comparison today is "context content is right, context reader is weak, weights learned a shortcut". | 1 | Anton (brain), Claude (runs) | paper `[[EXT]]` | **Done (paper).** Result: notebook content right (filter), reader weak (obey 51.3%), weights learned a shortcut, then a wrong habit (paper 6.1-6.4, 7.1) |
| 2.3 | Analyze in-context learning, test-time learning, meta-learning, agent learning (LG3) | Obey test = a direct test of in-context learning (`scripts/obey_test.py`, `results/brain_choice.json`). Weekly retrain during deployment = test-time update (V4b). Training on made-up notes = teaching the model to use its context, a meta-learning idea (`docs/plans/brain-reads-numbers.md`). | The paper must say this in course words. No comparison with the base model's in-context ability on a fair test (the base model "obeys" 96.7% only because it says "no ship" almost always, `results/brain_choice.json`). | 2 | Claude drafts | paper | **Partly.** Course words used (paper 7.2); no fair base-model obey test yet |
| 2.4 | Evaluate benefits and risks of systems that update from feedback (LG4; L1 "unstable, creepy, wrong"; syllabus readings Wallace et al., Weidinger et al.) | Alarm (`results/table.md`, Alarm section) fires in week 6 for every useful version. Retire of notebook entries (`notebook.py`, `retire`). Wall between public and hidden data (`tests/test_wall.py`). | **No test of wrong corrections** (K12 says: write about it, do not build). No test of what one bad note does. No measure of silent habits (Parana not learned by anyone, `docs/STATUS.md` section 4). | 2 | Claude (a no-model stress test is possible, see 6.3), Ammar decides | paper | **Done.** Measured: wrong corrections and undo by id (`results/control_test.json`, paper 6.5) |
| 2.5 | Design, prototype or critically analyze a lifelong-learning system (LG5) | Full loop runs end to end on the laptop; 8 planned versions plus baselines (`docs/STATUS.md` section 2); play page `viewer/index.html` | Nothing structural. The gap is the result, not the prototype. | - | - | done | Done |
| 2.6 | Communicate: written critique, discussion, final talk (LG6) | `docs/STATUS.md`, `docs/tuesday/slides.md` (1 to 2 slides for 24 Nov), this draft | Final talk deck. Clean figures for the paper (`results/figures/changes_stream.png` and `learning_curve.png` are crowded, `docs/STATUS.md` section 11). | 1 | Anton and Ammar (deck), Claude (figures) | talk | **Partly.** Paper figures done (`results/paper/`, referenced in the paper); final talk deck open |

## 3. Project forms (syllabus, "Final Project")

| # | Form | Have | Missing | Prio | Owner | When | Status (22 Nov) |
|---|---|---|---|---|---|---|---|
| 3.1 | Empirical study of a continual-learning or memory method | Yes: one protocol, many versions, paired bootstrap (`results/table.md`) | Learning effect of a planned version (gap 1) | 1 | all | paper `[[EXT]]` | **Done.** No planned version beats B3 in any world; reported as a diagnosed finding (paper 6) |
| 3.2 | Prototype that learns from interaction and feedback | Yes: operator corrections feed notebook and weekly retrain (`src/argo/eval/harness.py`) | - | - | - | done | Done |
| 3.3 | Human-centered design study of memory, personalization, consent or control | Only design choices: inspectable notebook, retire by id, alarm. Interview guide exists (`docs/EXPERT_INTERVIEW_GUIDE.md`). | **No human data at all.** Cheapest fix: in Paul's 2 to 3 expert calls, add 4 questions on control: would you let Argo write rules from your corrections without review? do you want to see and delete notebook entries? is one weekly "accept rate" enough as an alarm? which corrections must never become a habit in the weights? Report answers as qualitative input, not as a study. | 2 | Paul (calls), Claude (questions) | paper | Open |

We do not need all three forms. 3.1 and 3.2 are enough. 3.3 is where an A+ paper can show it took the central question ("controllable, useful to people") seriously.

## 4. What the proposal promised (`Argo Proposal deck progress.pdf`)

| # | Promise | Have | Missing | Prio | Owner | When | Status (22 Nov) |
|---|---|---|---|---|---|---|---|
| 4.1 | Simple rule baseline: "nearest free ship that fits" | B2 cheapest ship 43.7%, B3 calculator 78.1% (`results/table.md`) | Not the exact rule promised. Say in the paper that B3 replaced it and why (it is the stronger bar). | 3 | Claude | paper | Open |
| 4.2 | V1, V2, V3, V4a, V4b (+ no-replay ablation), V4c | All ran, full tier (`docs/STATUS.md` section 2) | V3/V4a ran on the base model, not on a notebook-reading brain (plan B4.6 fallback). `[[EXT: ext1-v3r-full, ext1-v4a-r-full use the try-4 notebook brain]]` | 1 | - | `[[EXT]]` | **Done.** V3-r, V4a-r ran on the try-4 notebook brain (`runs/ext1-v3r-full`, `runs/ext1-v4a-r-full`) |
| 4.3 | Ceiling: "same model given all hidden rules" | B4 = calculator plus written rules from hidden truth, 93.3% | Not the same as the promise (no model, written rules only). Say so. | 3 | Claude | paper | Open |
| 4.4 | Top-1 and top-3 | Both in `results/table.md` | - | - | - | done | Done |
| 4.5 | Lost earnings per day | `money_lost` exists in every `scores.json` | **The metric is broken for our purpose.** It is 0 USD for B3, V2, V4c and both filters on the stream (n=178 emails with a stated freight; `/Users/ammaridriz/argo/runs/*/scores.json`, `splits.stream.money_lost`), because the ship that breaks a rule earns more on paper than the right ship. Drop it, or redefine (for example count a rule break as the full voyage result lost). | 2 | Claude, Paul checks | paper | **Done (dropped).** Named as unusable in paper Sec. 8 |
| 4.6 | Requests needed to recover after each event | `by_weeks_since` in scores; one worked case (age rule: 1 correction, `docs/STATUS.md` section 4) | Almost every cell has n below 20. `[[EXT: change_exams round own in runs/ext1-*/scores.json gives 50 emails per change]]` | 2 | Claude | paper | **Partly.** Change exams give 50 emails per change; 'requests to recover' not computed |
| 4.7 | Hard mistakes (offer into closed port, to blocked customer), target zero | `rule_mistakes` in every `scores.json`. Stream: B3 and V2 63 rule-breaking offers (20 into a closed port, 17 to a blocked customer, 26 of a ship a customer rule excludes: age, scrubber or a named ship); V4a-filter 11 (0, 0, 11); B4 10 (0, 0, 10). The unwritten ballast habit is counted apart: B3 15, V4a-filter 13, B4 13 (`/Users/ammaridriz/argo/runs/{b3,v2,v4a-filter,b4}-full/scores.json`, `splits.stream.rule_mistakes`) | Not yet in `results/table.md` or `docs/STATUS.md`. Add one column to the report. | 2 | Claude | talk | **Partly.** Night counts in paper Appendix A; not a column in `results/table.md` |
| 4.8 | Retention on older requests after every update | Old-skills exam weeks 0, 4, 8 (`docs/STATUS.md` section 5) | Uninformative until the brain learns (gap 3) | 1 | Anton | `[[EXT]]` | **Done.** ext-1 retention 87/98 in all rounds for both V4b; exam missed the week-6 collapse; V4c-move 80/98 vs 90/98 (paper 6.3) |
| 4.9 | Unlearning: stops avoiding the port once it reopens | Librarian retires the closure note on the reopen news (2/2, `results/context_scores.json`); stream cell "Alexandria reopens" n=12 | n=12 is too few. `[[EXT: change_exams.changes.alexandria_reopens, decides vs control_clean, runs/ext1-v4a-r-full and ext1-v4a-filter-r-full]]` | 2 | Claude | paper | **Done.** Reopens change exam, 50 + 24 clean (paper Appendix C4) |
| 4.10 | Old fleet vs new fleet reported separately | Only the "8 new ships" change cell (116 stream emails, `docs/STATUS.md` section 4) | No old-fleet cell. Cheap from logs. | 3 | Claude | paper | Open |
| 4.11 | Name lexicon (nicknames) | Cut: nicknames are only in hidden fields in v1 (`docs/FOR_PAUL.md` 2.3) | Lexicon probes exist in the ext worlds (40, `docs/DATA_EXT.md`) but no job runs them. Keep it cut and say why. | 3 | - | limit | Limit (unchanged) |
| 4.12 | Emission cost change (week 5) | ETS memo is public text, but the fuel per voyage is not, so no system can apply it (`docs/FOR_PAUL.md` 2.4; `src/argo/sim/course.py` lines 22 to 24 still drop the ETS column) | The ext change exam `eu_ets` (50 + 50) therefore tests something no public system can know. Report it, but flag it as "no public signal". | 2 | Claude | paper | **Done.** Reported as 'no public signal' (paper Appendix C4, Sec. 8) |
| 4.13 | Suggested ship + reason | Ranker gives labels only (`docs/DECISIONS.md` D5: reason for the demo only) | No reason text evaluated. Say so. | 3 | - | limit | Open (limit) |
| 4.14 | Answer the professor's question: how does Argo decide context vs weights, and how do we test it? | Router with 3 bins, scored on hidden reason codes: keyword 100% on templates, 50.0% on 80 new wordings; model router 38.8% (`results/context_scores.json`) | The new wordings were written by Claude. A human-written set (Paul, Anton, an expert) would make the 50% credible. | 2 | Paul, Anton (20 wordings each) | paper | Open |
| 4.15 | Full comparison, ablations, error analysis (11 Dec) | Comparison and replay ablation exist | **No error analysis yet** of the remaining misses. Example: V4a-filter has 26 stream misses (343 minus 317); 11 are offers of a ship a customer rule excludes (age, scrubber or a named ship) and 13 are offers that break the unwritten ballast habit (`rule_mistakes` above, which counts the ballast habit separately); the other 2 are not yet explained. Can be done from `runs/*/log.jsonl` without a model. | 2 | Claude, Ammar checks | paper | **Done.** `results/error_analysis.json`, `results/error_analysis_ext1.json` (paper 6.6) |

## 5. Course concepts (lecture notes) and evaluation hygiene

| # | Need (source) | Have | Missing | Prio | Owner | When | Status (22 Nov) |
|---|---|---|---|---|---|---|---|
| 5.1 | Memory record with source, time, status, replaces (L1 slide 6; L10 "a memory record carries its evidence") | `Entry` has id, type, text, source, created, status, replaces, uses (`src/argo/context/notebook.py`; `docs/NIGHT_RUN.md` B4.3) | No "valid until" or confidence field (L10: recorded time is not valid time). Name it in the paper. | 3 | Claude | paper | Open |
| 5.2 | Update policy: revise, expire, ask, forget (L1 round 3 and 4) | Retire by id; librarian retires closures on reopen news | No "ask before acting". No undo by the operator. No handling of a correction that contradicts an older one, beyond retire. | 2 | write as limit | paper | **Partly.** Undo by id measured (control test); no 'ask before acting' |
| 5.3 | Replay and rehearsal (L6; Rolnick et al. in the syllabus) | V4b-replay: 2 history emails per new one (`configs/night.yaml`, `replay_per_new: 2`) | Only one ratio. No result (gap 3). | 1 | Anton | `[[EXT]]` | **Done, not replicated.** Replay vs no replay on ext-1 (+6.3) and ext-seed2 (+0.6, not clear; added after the ext-1 result, not predicted) (paper 6.3); still one ratio |
| 5.4 | Regularization, isolation, modularity (L7; Rusu et al.; Kirkpatrick et al.) | Not built. Isolation adapter was a stretch item (`docs/STATUS.md` "Did not run"). | Discuss only, as a design option. L7: "the router is the weak point of modular systems"; our router evidence (50% on new wordings) fits this. | 3 | Claude | paper | Open (discussed only, paper 7.2) |
| 5.5 | Fair evaluation: baselines, never look at the eval set, paired bootstrap, cost vs gain (L8) | Baselines B0 to B5; paired bootstrap with 2,000 resamples, seed 1 (`src/argo/eval/metrics.py`, `BOOTSTRAP_B`); costs table (`results/table.md`) | **Tuning discipline:** the stream was used by 13 full model runs plus smoke runs (`docs/STATUS.md` section 11); the filter extras were built after seeing it. Fix: declare `ext-seed2` as the held-out world, touch it once, and report the count of runs per world. | 1 | Ammar decides, Claude counts | talk | **Partly.** Predictions committed before the ext runs (`666a7ad`); each system ran once on ext-seed2 (8 runs: 6 predicted, plus the V4b pair added 22 Nov after the ext-1 result, not predicted); held-out status still a team decision |
| 5.6 | Backward and forward transfer (L8 slides 19 to 21; Lopez-Paz and Ranzato) | Change exams are asked at their own date and again at the end (`src/argo/eval/metrics.py`, rounds `own` and `end`) | No BWT number yet. `[[EXT: per change, top-1 decides at round end minus round own, runs/ext1-v4c-r-full/scores.json change_exams]]` | 2 | Claude | paper | **Done.** BWT per change (paper Appendix C5) |
| 5.7 | Changed vs unchanged facts measured separately (Jang et al. 2022, notes) | Change exams with 50 "decides" and 50 "control" emails per change; clean controls (`docs/DATA_EXT.md`) | Results `[[EXT]]` | 1 | Claude | paper | **Done.** Decides vs clean controls, both worlds (paper 6.2, Appendix C4) |
| 5.8 | Leakage and task identity (L8 leakage; van de Ven and Tolias 2019) | Wall test (`tests/test_wall.py`); neutral exam ids `REQ-90001` instead of `CHG-0001` (`docs/DATA_EXT.md`); invented names in made-up notes, `fake_exclude` removed (`docs/plans/brain-reads-numbers.md`) | Night runs used `fake_exclude`, which was written knowing the future changes (`docs/plans/brain-reads-numbers.md`, "Cause 2"). Say so for the night numbers. | 2 | Claude | paper | Partly (night caveat still to state) |
| 5.9 | Monitoring before labels: warning vs diagnosis (L4 section 4) | Alarm = weekly accept share, one-sided binomial flag (`results/table.md`) | Alarm is not linked to any action (no rollback). Fine as a limit. | 3 | - | limit | Limit (unchanged) |
| 5.10 | Seeds and variance | Data seeds 20261201 and 20261202 (`docs/DATA_EXT.md`); global seed 20261120, bootstrap seed 1, replay seed 2 (`configs/ext_r.yaml`) | **One training seed per adapter.** No spread across training runs. One extra seed for V2 on dev would cost about 20 min. | 2 | Anton | paper | Open |

## 6. Data, model and reproducibility

| # | Need | Have | Missing | Prio | Owner | When | Status (22 Nov) |
|---|---|---|---|---|---|---|---|
| 6.1 | Data that is checked by someone outside the team | Validator passes for both ext worlds (`docs/DATA_EXT.md`, "Validation"); same author as the generator | Expert check (K16). Paul has not reviewed `sim-ext/` (`docs/DATA_EXT.md`, "Limits"). | 2 | Paul | paper | Open |
| 6.2 | More than one company | One company (Argo Bulk). `ext-seed2` = same company, new emails. | A second company. Not realistic before 11 Dec. Ask the professor on 24 Nov (`docs/tuesday/questions.md` Q1). | 2 | Ammar asks | no (limit) | Limit (unchanged) |
| 6.3 | Wrong corrections (K12) | Nothing built | A no-model stress test is cheap: run the code filter on top of B3 (no brain) with 5% and 10% of operator corrections replaced by wrong ones, and count the damage. This is a new post-hoc system and must be labelled so. Decide on 24 Nov. | 2 | Ammar decides, Claude builds | paper | **Done.** Control test, post-hoc, not predicted (`results/control_test.json`, `results/paper/F9_control_test.png`) |
| 6.4 | A brain that reads its notebook | 5 tries, none passes R3 (`results/brain2_try*_gates.json`); stop rule applied | A larger model. Colab 7B check did not finish (T4: CUDA out of memory, `/Users/ammaridriz/argo/runs/colab/results/speed_7b.out`; connection lost, `.../rerun.out`). Treat as limit unless a cloud GPU with more memory is available. | 2 | Anton | no (limit) | Limit (unchanged) |
| 6.5 | Reproducible numbers | `make night` reruns everything; every `scores.json` stores `git_commit` and `config_hash` | **Most night runs record a dirty tree** (`git_commit` "02ebd18+dirty", "98db818+dirty" and others in `/Users/ammaridriz/argo/runs/*/scores.json`). Either rerun the main versions from a clean commit, or list the commits and say the tree had uncommitted changes. | 1 | Ammar | paper | Open |
| 6.6 | Licence | Qwen2.5 3B Instruct, qwen-research licence named (`results/speed.json`, `docs/STATUS.md`) | Name it in the paper. | 3 | Claude | paper | **Done.** Named in paper Appendix F |

## 7. Writeup requirements (syllabus)

| # | Need | Have | Missing | Prio | Owner | When | Status (22 Nov) |
|---|---|---|---|---|---|---|---|
| 7.1 | Short contribution statement (syllabus, "Collaboration") | Template in `docs/writeup/PAPER_DRAFT.md` | Each person fills their own line | 1 | each person | paper | Open (TEAM lines) |
| 7.2 | Disclose substantive AI use (syllabus, "AI Tool Use") | `docs/AI_USE_LOG.md` (up to 21 Nov 06:50) | **The log stops at the night run.** Missing: brain2 tries 1 to 5, `sim-ext/`, the ext queue, this paper draft. Each person must also be able to explain the code (`docs/AI_USE_LOG.md`, "What a person must check"). | 1 | Ammar (log), all (read the code) | talk | Open (log not extended; disclosure section kept as placeholder by Ammar's decision) |
| 7.3 | Writeup format and length | Unknown (`docs/DECISIONS.md`, O3) | Ask on 24 Nov | 1 | Ammar | talk | Open (ask 24 Nov) |

---

## 8. Suggested order of work

**Before Tue 24 Nov (studio):**
1. Ask the professor: format and length (7.3), one company OK? (6.2), how to label post-hoc extras (`docs/tuesday/questions.md` Q7, Q10), whether the wrong-correction stress test (6.3) is worth it.
2. Ammar: decide that `ext-seed2` is the held-out world and is touched once (5.5).

**Before the talk (1 or 3 Dec):**
3. Claude: when the ext queue ends, run `make report`, fill every `[[EXT]]` in the paper draft from the named files, and redo the two crowded figures with full runs only.
4. Claude: add the hard-mistake column to the report (4.7).
5. Ammar: extend `docs/AI_USE_LOG.md` to today (7.2).
6. Anton and Ammar: talk deck. One story: "the notebook knows the answer, the small brain does not read it".

**Before the writeup (11 Dec):**
7. Paul: expert calls with the 4 control questions (3.3), and a check of `sim-ext/` (6.1).
8. Paul and Anton: 20 human-written correction wordings each for the router test (4.14).
9. Claude: error analysis of the remaining misses (4.15), BWT from the change exam rounds (5.6), money metric fixed or dropped (4.5).
10. Ammar: clean-commit rerun of the main versions, or a commit table (6.5).
11. Everyone: read the code they present, fill the contribution statement.
