# Argo: A Small Assistant That Stores the Right Lessons but Does Not Yet Use Them. Diagnosing Notebook Memory and Weight Updates in a Simulated Shipping Desk

Paul Zeller, Anton Gasenzer, Ammar Idriz. INFO 290T, Continual Learning in AI, UC Berkeley, Fall 2026.

> **Draft status (22 Nov 2026).** Second full draft, written by Claude from the repository files after the extended run finished; a person must still read every claim. Every number names its source file. All extended-run placeholders are filled (sources: `runs/*/scores.json` and `runs/*/log.jsonl` in this worktree, `results/table.md`, `docs/STATUS_EXT.md`; paired tests re-run with `python -m argo.eval.metrics --compare`). Team decisions are marked `[[TEAM: ...]]`. Night run: `docs/STATUS.md` and `/Users/ammaridriz/argo/runs/`. Figures: `results/paper/`. Long tables are in the appendix. **Update 22 Nov (later):** the forgetting replication on ext-seed2 finished and did not replicate the ext-1 result; Abstract, 6.3, 6.7, 7.4, 8 and 9 are rewritten for it (sources: `runs/seed2-v4b-{replay,noreplay}-r-full`, `results/extra_analyses.json`, `results/paper/seed2_F7_forgetting.png`). The post-hoc runs of the night of 23 to 24 Nov (try 6b and try 8 with a note rule, corrections used ten times, and both together; guesses committed before them in `docs/writeup/PREDICTIONS_NIGHT2.md`) are now in the Abstract and Sections 1, 5, 6.2, 6.3, 6.7, 7.2, 8, 9 and Appendices B, C and F (sources: `results/night2_facts.json`, `results/night2_gates_try6b.json`, `results/night2_gates_try8.json`, `docs/plans/night-23nov.md`). The title changed from "Cannot Use Them" to "Does Not Yet Use Them". `[[TEAM: confirm the new title.]]`

---

## Abstract

A deployed assistant receives corrections every day. It can keep what it learns as text in a notebook placed in its prompt (external and context memory) or in its weights (parameter memory). We study this choice in Argo, an assistant that proposes a ship for each cargo request in a simulated shipping company where the right answer is known. Every answer is scored before feedback, against a calculator that always takes the most profitable ship. (1) A 3B model fine-tuned with LoRA matches the calculator exactly (78.1% top-1, n=343), but a row-shuffle test shows that it learned to pick the first line. A money-rank column (added after these results) removes this shortcut without losing accuracy, yet the model still almost never departs from the calculator. (2) The model does not yet use its notebook well. The adapter of our planned stream runs follows a made-up notebook rule in 51.3% of cases (n=78), and never a "blocked customer" rule. An adapter trained without distractor notes follows 91.0% (71/78), but also 92.3% of the notes it should ignore (36/39), and in post-hoc runs, with a rule that hides notes about other customers, ports and ships, it collapses on real notes in both worlds: 40.8% on the stream (n=331) and 41.6% in the replication world (n=308), against 69.8% and 76.6% for the calculator, with "no ship" on 236 of 277 decisions in the first world. In the first world, weekly retraining on corrections repaired it: with both memories combined it reaches 72.5% on the stream (+2.7 against the calculator, −1.8 to 7.6, not clear), clearly above the earlier combined system (+5.1, 0.6 to 9.7), with no gain on the change exams. (3) Weekly retraining without replay collapsed for one week in one world, at a cost of 6.3 points against replay (95% range 3.3 to 9.7, n=331), and our old-skills exam missed the collapse. In the replication world the same pair showed no collapse and no clear difference (+0.6, −1.3 to 2.3, n=308), so we treat replay as cheap insurance, not as a measured stable effect. (4) The notebook content is right. Applied by plain code, it beats the calculator on the change exams in both worlds (+15.8, range 12.0 to 19.7, and +12.8, range 9.0 to 16.7, n=600 each); on the stream the gain is 11.5 points (6.3 to 16.6) in one world and 3.9 (−0.6 to 8.4, not clear) in the replication world. The design is post-hoc, but predictions for the stream and for single change-exam cells were committed before the runs; the predicted clear stream gain held in only one world. (5) In a post-hoc control test, retiring wrong corrections by id recovers most of the damage they cause. (6) Most remaining errors come from rules that are never written down. The hard part of learning in context, here, is getting a small model to act on the notes that apply, and only on those, not storing the right content.

---

## 1. Introduction

The course asks one central question: *how can AI systems accumulate experience after deployment while remaining reliable, controllable, and useful to people?* (INFO 290T syllabus). Lecture 1 splits it into five design questions: what should be remembered, what should be updated or expired, what should be learned in model behavior, how improvement is measured, and who may inspect, correct, or erase what the system learned (Lecture 1, slide 15). Lectures 2 and 3 name three places where a system can adapt: the *context* of one prediction, an *external memory* that persists and is retrieved, and the *parameters*. They differ in speed, capacity, and auditability. Lecture 1 gives a working rule: explicit memory for single, clear facts; parameter updates for patterns that appear only across many interactions; and evaluation, because "a learned update may be harder to see, undo, or explain" (Lecture 1, slide 14).

We test this rule on one concrete task. A ship operator receives cargo requests by email and decides which of the company's ships should go, or that none should. The right answer depends on the fleet (position, dates, capacity) and on company knowledge that changes over time: closed ports, blocked customers, customers who refuse certain ships. Part of this knowledge is written in news and memos. Part of it exists only in the operator's head.

**Argo** suggests a ship for every request. The operator accepts the suggestion or names another ship, sometimes with a reason. Argo can learn from this feedback in two places: a **notebook** of text entries (facts, rules, examples) that is stored outside the model and placed in its prompt, and a **brain**, the model's weights, updated with LoRA. Our proposal promised a comparison of the two, alone and together, with replay against forgetting.

No planned version beats the calculator in any world, and the later post-hoc variants of Sections 6.2 and 6.3 do not beat it clearly either (best: +2.7, −1.8 to 7.6, n=331). The diagnostic tests we added explain why, and they turn the study into evidence about *where learning in context breaks*. Besides a testbed with a tested wall between public and hidden data and *change exams* with controls (Section 3), we contribute six findings: a position shortcut, exposed and removed (6.1); a brain that follows half of its notes, or with another training mix nearly all of them, also the ones it should ignore, and that then declines most requests on real notes in both worlds until, in one world, weekly retraining in the combined system repairs it (6.2, 6.3); a one-week forgetting collapse without replay that a retention exam missed and that did not repeat in a replication world (6.3); a notebook whose content, applied by code, beats the calculator, with results predicted before the runs (6.4); a measured undo for wrong corrections (6.5); and an error analysis by hidden rule (6.6).

---

## 2. Related work

**Shift and forgetting.** Parisi et al. (2019) frame continual learning as a trade-off between stability and plasticity. A port closure is a concept shift in the course's terms (Lectures 4 and 5, after Quiñonero-Candela et al.): the same request now has a different answer, which needs fresh labels and an updated mapping. McCloskey and Cohen (1989) showed that training on new items damages old items that share the same weights. Lecture 6 calls this catastrophic forgetting. Its remedy is replay, which mixes old data into every update (Rolnick et al.), and it asks that adaptation and retention be tested together. Other remedies protect weights (Kirkpatrick et al., 2017) or add capacity (Rusu et al., 2016; Lecture 7). The benefit of replay depends on the model and the schedule (Jin et al., 2022; Ibrahim et al., 2024). Forgetting is negative backward transfer (Lopez-Paz and Ranzato, 2017; Lecture 8).

**External memory, in-context and test-time learning.** Neural Turing machines (Graves et al.) and retrieval-augmented generation (Lewis et al.) keep knowledge outside the weights and read it at prediction time. Lectures 9 and 10 ask that memory records carry source, time, and status. Context helps a stale model only while the text is available (Lazaridou et al., 2021), and a model may conflict with the evidence it is given (Jang et al., 2022). Jang et al. also score changed and unchanged facts separately, which our change exams copy. *In-context learning* here means a change in behavior caused by the prompt, without a weight update (course part 3, "in-context and test-time adaptation"; Lecture 1, slide 17). Sun et al. update a model at test time with a self-supervised signal, and our weekly retraining instead uses the operator's correction. Reflexion (Shinn et al.) and Generative Agents (Park et al.) store experience as text without gradients. Argo's notebook belongs to this family.

**Evaluation and risk.** Following De Lange et al. and Lecture 8, we use strong baselines, paired bootstrap tests, and costs. Following van de Ven and Tolias (2019), our exam emails carry neutral ids that do not reveal the task. Wallace et al. and Weidinger et al. bear on a system that writes user feedback into its own prompt.

`[[TEAM: the proposal also cited Ovadia et al. 2024, Gao et al. 2024 and Biderman et al. 2024. They are not course readings, so this draft leaves them out. Decide whether to add them.]]`

---

## 3. Setting and data

**The simulated company.** Paul Zeller wrote the simulator (`argo-sim/`, version 1). It describes one company, Argo Bulk, with its fleet, customers, ports, news, memos, and a simulated operator. Each cargo request has a label: the right ship or "no ship". The label is computed by a scoring rule that knows every hidden preference. History (1,138 training and 238 dev emails) is used for training and all tuning. The test material is an eight-week *stream* (343 emails), a *weekly exam* asked each week without feedback (197), and an *old-skills (retention) exam* of 98 history-period emails (`docs/DATA_EXT.md`). The stream has six dated changes: Alexandria closes (week 1, news), Parana Grains takes no ships with a scrubber (week 2, **never written**; the operator only says "No. Take {ship}."), eight Lindqvist ships join (week 3, memo), Delta Fert is blocked (week 4, memo), an EU carbon cost applies (week 5, memo, but the fuel per voyage is not public), and Alexandria reopens (week 6). Three rules hold throughout: a 15-year age limit for one customer (handbook), no ballast trip over 4,500 nautical miles (only in history operator notes), and one customer's refusal of a named ship (never written) (`docs/STATUS.md`, section 4).

Emails arrive already parsed, and Argo does no arithmetic: a calculator lists up to eight feasible ships sorted by money (best first), plus a "no ship" line. If no ship is feasible, the harness answers "no ship" itself ("automatic" emails; `docs/DECISIONS.md`, K6). *Public* data (email, table, news, documents) is all that decision code may see. *Hidden* data (labels, reason codes) reaches only the scorer, and a test enforces this wall (`tests/test_wall.py`).

**Extended worlds.** Paul's planned version 2 never arrived, so we forked his generator (`sim-ext/`, `docs/DATA_EXT.md`). With the extras off, the fork reproduces his files byte for byte. The extras are: more Parana cargoes (30 stream emails depend on the silent rule, against 11 in v1); **change exams**, with 50 *decides* and 50 *control* emails per change, asked on each change's date (round `own`) and again after week 8 (round `end`); and a replication world, ext-seed2, with the same rules and a new seed. A *clean control* is one that no change decides. ext-1 has 331 stream emails, and the calculator (B3) and ceiling (B4) score 69.8% and 87.0%. ext-seed2 has 308 stream emails, with B3 at 76.6% and B4 at 86.7% (`docs/DATA_EXT.md`). We designed these worlds after seeing the night results, but we tuned no system on them. We also wrote both the generator and its validator, so validation shows consistency, not realism.

---

## 4. Systems

Every system outputs one label from the table (A to H, or N for "no ship"). For model versions, a ranker reads the model's score for each label (`docs/DECISIONS.md`, D5). The model is Qwen2.5 3B Instruct at 4 bits, run with MLX on a 16 GB laptop. LoRA uses rank 8, 8 layers, and learning rate 2e-5 (`configs/night.yaml`).

**Baselines.** B0 random, B1 always "no ship", B2 cheapest ship, **B3 calculator** (line A, the best-money ship: *the bar to beat*), **B4 ceiling** (the calculator plus the written rules, taken from hidden truth), and B5 the right answer (a scorer check).

**Planned versions.** V1 is the base model and V2 is LoRA-trained on history. V3 adds a notebook of news and documents, and V4a adds operator corrections to it. V4b retrains the brain weekly, with replay (two random history emails per new one) or without. V4c combines the V4b-replay brain with the V4a notebook, and a router sorts each correction into rule, example, or nothing. V4c-move also moves notes that are old and often used into the next weekly training, and retires them if the brain is still right without them (`docs/DECISIONS.md`, K2). Notebook entries carry an id, type, source, time, and status, and are retired, never deleted (`src/argo/context/notebook.py`). A keyword *librarian* turns news into entries and retires a closure when the port reopens.

**Second-round brain (designed after the night results).** We trained new adapters on history and chose them on dev only. They use shuffled rows, a *money rank* column (1 = best), a notebook block, and up to 1,800 made-up notes with invented names (`docs/plans/brain-reads-numbers.md`). On the extended worlds, the plain brain (V2-r, V4b-r) is try 5 and the notebook brain (V3-r, V4a-r, V4c-r, and the filters) is try 4. Both failed our own obey gate, and we ran them anyway as a lead decision, against the plan's stop rule.

**Post-hoc extras: the notebook as a filter (designed after seeing the night results).** V3-filter and V4a-filter keep the brain, but plain code applies the notebook's public text with keyword rules. Ships at a closed port, for a blocked customer, over a customer's age limit, or refused by name are removed, and the brain picks from the rest (`src/argo/models/system_filter.py`). We wrote these rules after the night run, knowing the rule types in Paul's data. **Their results on the extended worlds were predicted before they ran** (`docs/writeup/PREDICTIONS_EXT.md`, commit `666a7ad`). We report them apart from the planned systems.

---

## 5. Evaluation protocol

**Score before feedback.** Stream emails are played in time order. Argo answers, the answer is scored, and only then does the operator's reply arrive, so a correction can only help later emails. The weekly exam and the change exams give no feedback. The old-skills exam is asked in week 0, and again after weeks 4 and 8 for versions whose brain changes.

**Metrics and uncertainty.** Top-1 is the share of emails where the first choice is right, including "no ship" when that is right. Every number has a 95% bootstrap range over emails (2,000 resamples, seed 1; `src/argo/eval/metrics.py`). Differences come from a *paired bootstrap* on the same emails. A difference is *clear* only if its range excludes 0. Counts such as 87/98 get Wilson ranges. Cells with n below 20 are marked ⚠ (too few to trust). For change exams we report *decides* against *clean controls*. A system that over-applies a rule fails the controls, and round `end` minus round `own` is a per-change backward-transfer measure (Lopez-Paz and Ranzato, 2017).

**Obey test.** On held-out dev emails we add one made-up notebook line that should change the answer (closed port, blocked customer, age limit, refused ship, or no-scrubber rule) and count how often the model follows it. *Distractor* lines mention another port, customer, or ship, and should be ignored. The brain2 gates were: dev top-1 ≥ 87.1% on sorted tables and ≥ 85% on shuffled ones, obey ≥ 80%, and fooled ≤ 10%.

**Alarm.** For each week, the share of suggestions that the operator accepted. A week is flagged when the share is clearly below earlier weeks (one-sided binomial test, p < 0.05). The alarm needs no hidden labels.

**Predictions and tuning discipline.** Many runs touched Paul's stream (13 full model runs and 8 smoke runs; `docs/STATUS.md`, section 11), and the brain2 design and the filters came after we saw it. Lecture 8 counts this as leakage through evaluation choices. As a countermeasure, we wrote point predictions, ranges, and "clear / not clear" verdicts for every extended-world model run while the queue was running. At that time only the baselines and V1 had finished. We committed the predictions at 00:09:37 (`docs/writeup/PREDICTIONS_EXT.md`, written 23:48, commit `666a7ad`). One model job is an exception: V2-r on ext-1 was already running when the predictions were written and finished at 23:54:07, before the commit (`runs/ext/queue.log`), so its prediction is weaker evidence. V3-r was running at commit time, and every other model job, including both filters, started after the commit. The predictions used two smoke runs on ext-1 weeks 1 and 2. Each system ran on ext-seed2 exactly once (`runs/seed2-*-full`, no smoke runs). Six runs were predicted. Two more, V4b with and without replay, were added on 22 Nov after the ext-1 forgetting result was known (`configs/jobs_seed2_v4b.yaml`, commit `138e279`) and have no registered prediction. The later post-hoc runs of Sections 6.2 and 6.3 (four on ext-1, two on ext-seed2) were designed after all these results, and their predictions were committed before they ran (`docs/writeup/PREDICTIONS_NIGHT2.md`); one of them, the try-8 run, was added as an extra after the try-6b result was known, with its prediction written before it started.

---

## 6. Results

### 6.1 The brain learned a position shortcut; a rank column removes it without loss

On Paul's world, LoRA training on history lifts the base model from 28.6% to 78.1% stream top-1 (paired +49.6, range 42.0 to 57.4, n=343). That is exactly the calculator's score. V3, V4a, V4b, and V4c on this brain give the same first choice as V2 on all 343 stream emails (`docs/STATUS.md`, section 3; Figure `results/paper/night_F1_stream_top1.png`). The row-shuffle test explains why. With the table rows in random order, V2 falls to 26.2% (paired −51.9, range −56.9 to −46.9). On the 292 non-automatic stream emails, it picks the first row shown in 100% of cases, whether the table is sorted or shuffled (`results/paper/night_F2_position_test.png`). The training data makes this shortcut cheap, because line A is already right on 89.1% of dev emails.

The money rank column gives the model the calculator's ordering as data rather than as position. On dev, the try-5 adapter scores 89.5% on sorted and 88.2% on shuffled tables (`results/brain2_try5_gates.json`; `results/paper/F3_brain2_tries.png`). On ext-1, a stream it had never seen, V2-r scores 69.5% (64.4 to 74.6) against 69.8% for the calculator (paired −0.3, range −1.5 to 0.6, n=331). With shuffled rows it keeps 65.6%, a loss of 3.9 points (0.9 to 6.9), against a loss of 51.9 for the night brain on Paul's world (two paired tests in different worlds, not one comparison). It now picks the calculator's best ship on 90.3% of shuffled tables (250/277, Wilson 86.2 to 93.2) and the first row shown on only 19.5% (54/277) (`results/paper/ext1_F2_position_test.png`). Because the rank column names the best row, this shows that the brain follows the rank label, not that it compares money values itself. The shortcut is gone, but nothing replaced it. On sorted tables V2-r leaves line A on only 4 of 277 emails (1.4%), and 99 of its 101 misses are emails where a rule moves the answer away from line A (Section 6.6). On ext-seed2 it is slightly below the calculator (−1.6, range −3.2 to −0.3, n=308).

### 6.2 The brain follows half of its notes, or nearly all of them, but not the right ones only

The night adapters followed a made-up notebook line in 0% to 23.3% of cases (n=30 each; `results/brain_choice.json`). Of the eight later tries, one reached the 80% obey gate, try 6b, and it failed the fooled gate (Appendix B; tries 1 to 6b in `results/paper/F3_brain2_tries.png`). Four adapters matter here: try 4 and try 5, the two brains of the planned extended-world runs; try 6b, which is try 4 trained without distractor notes; and try 8, trained with near misses instead (below). Try 6b and try 8 ran on the streams only in post-hoc runs. All four were scored on the *same* 117 dev emails: try 4 and try 5 in one process (`results/brain2_obey_compare.json`), try 6b by its own gate run with the same seed and the same counts per kind (`results/brain2_try6b_gates.json`), and try 6b again and try 8 with the note rule on, by one more check that adds 39 near misses (`results/night2_gates_try6b.json`, `results/night2_gates_try8.json`).

| | try 4 (notebook brain of the planned stream runs) | try 5 (plain brain of the planned stream runs) | try 6b (no distractors in training) | try 6b, note rule † | try 8, note rule † (near misses in training) |
|---|---|---|---|---|---|
| Obeys a changing note (n=78) | 51.3% (40/78; Wilson 40.4–62.1) | 26.9% (21/78; 18.3–37.7) | **91.0%** (71/78; 82.6–95.6) | 89.7% (70/78; 81.0–94.7) | 71.8% (56/78; 61.0–80.6) |
| Fooled by a distractor (n=39) | 15.4% (6/39; 7.2–29.7) | 10.3% (4/39; 4.1–23.6) | **92.3%** (36/39; 79.7–97.3) | hidden by the rule (0/39 shown) | hidden by the rule (0/39 shown) |
| Fooled by a near miss: the answer changes (n=39) | – | – | – | **79.5%** (31/39; 64.5–89.2) | 15.4% (6/39; 7.2–29.7) |
| Closed discharge / load port (n=13 each ⚠) | 11/13, 9/13 | 2/13, 1/13 | 13/13, 13/13 | 13/13, 13/13 | 13/13, 12/13 |
| Customer refuses a named ship (n=13 ⚠) | 12/13 | 10/13 | 13/13 | 13/13 | 11/13 |
| Age limit (n=21) | 7/21 | 6/21 | 15/21 | 15/21 | 5/21 |
| Blocked customer (n=13 ⚠) | **0/13** | 1/13 | **13/13** | 13/13 | 13/13 |
| Dev top-1, sorted / shuffled table (n=238; bars 87.1 / 85) | 88.7 / 81.1 | 89.5 / 88.2 | 88.2 / 82.8 | 85.7 / 84.9 | 88.2 / 85.3 |
| As the V4a brain on ext-1: stream (n=331) / change exams, round `own` (n=600) | 64.4 / 58.5 | – | – | 40.8 / 25.8 | 61.3 / 48.7 (extra) |
| "No ship" answers on the stream emails the model decides (n=277) | 19 | – | – | **236** | 132 |

† Post-hoc: scored with the note rule on, which hides all 39 distractors (paired fooled count 0/39 for both). Stream and change-exam cells: `runs/ext1-v4a-r-full`, `runs/ext1-v4a-n6b-full`, `runs/ext1-v4a-t8-full`, collected in `results/night2_facts.json`.

Of the two adapters of the planned stream runs, try 4 obeys clearly more, and the Wilson ranges do not overlap. Of the 78 cases, only try 4 obeys 23, only try 5 obeys 4, and both obey 17. Still, try 4 follows only half of the notes, and it never follows a "blocked customer" note. The change exams on ext-1 show the same pattern on new emails (round `own`, decides n=50; `results/paper/ext1_F6_change_exams.png`). On Alexandria closes, V4a-r is right on 24% of the deciding emails (12 to 36) against 0% for the calculator, but its clean controls are 72% (56 to 88, n=32) against 88% for the calculator. On Delta Fert blocked, it is right on 10% (2 to 20). The calculator gets 0% on both, and B4 gets 100%.

Reading notes only partly is worse than not reading them. On the ext-1 stream, V4a-r scores 64.4%, clearly below both V2-r (−5.1, range −9.1 to −1.2) and the calculator (−5.4, range −9.4 to −1.5). The error analysis shows the mechanism. V4a-r fixes 7 closed-port emails but breaks 30 emails the calculator gets right: 16 where line A is right and 14 where a new ship is right (`results/error_analysis_ext1.json`). The result replicates on ext-seed2 (V4a-r vs B3 −4.2, range −8.4 to −0.3). Adding the weekly-retrained brain (V4c-r) brings the score back near the calculator (−2.4, range −5.1 to 0.3 on ext-1; −0.6, range −3.2 to 1.9 on ext-seed2). It does not beat the calculator.

Following a note can be trained; choosing among notes not yet. Try 6b repeats try 4 with one change in the training data: the made-up notes contain no distractors, so every training note changes the answer. It then obeys 91.0% of the changing notes, including all 13 "blocked customer" notes that try 4 never followed. So a 3B model can learn to act on a notebook line, and model size was not the limit. But it is fooled by 92.3% of the distractors: it follows any note of a kind it knows, whether or not the note is about this email. It keeps R1 and misses R2 (82.8% on shuffled tables), and it fails R4, so under our gates it would not have run on a stream; every planned stream and change-exam number in this paper is from tries 4 and 5. Try 6b was trained on a second laptop (an M1 Max, 105 minutes), and its per-case rows are not in the compare file, so there is no paired count against try 4. The distractor test has a second limit: all 39 distractors name a customer, port or ship that is not in the email, so a plain text match removes them, and the test cannot separate "reads the note" from "reacts to any note about this email". The note rule below is that text match, and the near misses test the case that remains.

**On real notes, the note-following adapter collapses (post-hoc).** After the extended results, and without passing all gates (decision O3, `docs/DECISIONS.md`), we ran try 6b on both worlds with a *note rule*: a note is shown only if it names the email's customer, one of its ports, or a ship in its table; notes that name no customer, port or ship that Argo has seen (such as the carbon-cost memo) are always shown; and notes from corrections must name the email's customer or one of its ports, at most three per email. The rule hides all 39 distractors, so we added 39 *near misses*: notes that name this email's customer or a ship in its table and still must not change the answer. Try 6b changes its answer on 31 of them (79.5%). On ext-1, V4a with try 6b and the note rule (`ext1-v4a-n6b-full`) answers "no ship" on 236 of the 277 stream emails the model decides (try 4: 19; calculator: 0). It scores 40.8% on the stream (35.6–46.2, n=331; −29.0 against the calculator, −36.6 to −21.1) and 25.8% on the change exams at their own date (22.5–29.5, n=600; −33.7, −40.0 to −27.2), clearly below V4a-r with try 4 (−23.6, −30.8 to −16.3, and −32.7, −38.7 to −26.3). The replication world shows the same collapse (`seed2-v4a-n6b-full`: 41.6%, n=308, −35.1 against the calculator, −43.2 to −26.9; 23.5% on the change exams, n=600, −36.3, −42.3 to −30.0; "no ship" on 210 of 241). Our predictions missed in both worlds (ext-1: 66, range 58 to 74, on the stream and 61, range 52 to 69, on the change exams; ext-seed2: 72 and 58), although they named this as the main risk (`docs/writeup/PREDICTIONS_NIGHT2.md`). Every wrong "no ship" had at least one note in its prompt, mostly notes that Argo wrote from its own corrections, and general news such as the acquisition of Lindqvist Bulk. The checks on old emails could not see this: with the note rule, 699 of the 727 old training emails show no note at all.

**Training with near misses helps on old emails, but not enough on the stream (post-hoc extra).** Try 8 is try 4 trained with the note rule, near misses in place of distractors (313 of its 900 made-up notes), the 136 old emails where the top ship of the table was wrong used three times, the notebook block placed right before the answer, and an age column in the table (`docs/plans/night-23nov.md`). On old emails it changes its answer on only 6 of the 39 near misses (15.4%), but it follows only 56 of the 78 changing notes (71.8%, 61.0–80.6), below the 80% gate. The near-miss check shares 27 of its 39 sentences with try 8's training, so its advantage over try 6b there is an upper bound. By the plan, try 8 did not run on the stream. After try 6b's stream result we added it as an extra (`ext1-v4a-t8-full`). It scores 61.3% on the stream (−8.5 against the calculator, −14.5 to −2.1, n=331) and 48.7% on the change exams (−10.8, −15.8 to −5.5, n=600), and it still answers "no ship" on 132 of 277 emails. Our first prediction (70 and 63) missed; a revised one for the change exams, written after try 6b's result and before this run (60, range 45 to 70), held. Try 8, too, never saw notes like Argo's own correction notes in training.

### 6.3 Weekly retraining: one collapse without replay, in one world, and a repair of the note-following brain

On the night brain, replay could not be tested. Both V4b versions gave the same first choice as V2 on every stream email and scored 87/98 on the old-skills exam in every round (`results/paper/night_F7_forgetting.png`). On ext-1 the retrains did change answers:

| Stream week (n) | 1 (43) | 2 (42) | 3 (40) | 4 (49) | 5 (35) | 6 (36) | 7 (45) | 8 (41) |
|---|---|---|---|---|---|---|---|---|
| B3 calculator | 34 | 32 | 31 | 26 | 23 | 30 | 29 | 26 |
| V4b-r, replay | 32 | 32 | 31 | 26 | 23 | 30 | 29 | 21 |
| V4b-r, no replay | 32 | 32 | 29 | 26 | 23 | **6** | 29 | 26 |

Right answers per week, from `splits.stream.by_week` in `runs/ext1-{b3,v4b-replay-r,v4b-noreplay-r}-full/scores.json`; Figure `results/paper/ext1_F7_forgetting.png` (left panel).

After its retrain on the week-5 feedback alone, the no-replay brain took line B on 29 of the 30 non-automatic stream emails of week 6 (from `runs/ext1-v4b-noreplay-r-full/log.jsonl`; recomputed by `scripts/extra_analyses.py` into `results/extra_analyses.json`). The next retrain brought it back to line A. Over the stream, replay beats no replay by 6.3 points (3.3 to 9.7, n=331). The weekly exam shows the same gap (+6.3, range 2.1 to 11.1, n=189), and so do the change exams at their own date (+7.0, range 3.5 to 10.5, n=600). A one-week training set pushed the shared adapter too far, and two old emails per new one kept it in place. Why week 5 pushed toward line B is unclear, because only 6 of its 30 right answers were line B (`results/extra_analyses.json`, `v4b_noreplay`). Replay is not free either. Over the stream it is slightly below the calculator (−2.1, range −3.6 to −0.6), mostly because it drifted in week 8 (21/41 right against 26/41).

**The collapse did not repeat in the replication world.** We ran the same pair on ext-seed2 after seeing the ext-1 result, without a registered prediction (Section 5). Neither version collapsed:

| ext-seed2 stream week (n) | 1 (40) | 2 (34) | 3 (40) | 4 (47) | 5 (31) | 6 (36) | 7 (33) | 8 (47) |
|---|---|---|---|---|---|---|---|---|
| B3 calculator | 33 | 24 | 29 | 35 | 21 | 31 | 27 | 36 |
| V4b-r, replay | 32 | 24 | 30 | 35 | 21 | 31 | 27 | 36 |
| V4b-r, no replay | 32 | 22 | 29 | 36 | 21 | 31 | 27 | 36 |

Source: `splits.stream.by_week` in `runs/seed2-{b3,v4b-replay-r,v4b-noreplay-r}-full/scores.json`; Figure `results/paper/seed2_F7_forgetting.png`. The largest weekly gap is two emails (week 2), and in week 6 the no-replay brain chose line B on 0 of 29 non-automatic emails (`results/extra_analyses.json`, `v4b_noreplay`). Replay minus no replay is +0.6 on the stream (−1.3 to 2.3, n=308), +1.4 on the weekly exam (−1.9 to 4.7, n=214), −1.2 on the change exams at their own date (−2.5 to 0.0, n=600), and 0.0 at the end (−0.6 to 0.6, n=500); none is clear. Both versions are within one point of the calculator on the stream. The ext-1 result is therefore one collapse in one world. With one run per world we cannot estimate how often such a collapse happens, only that it is not reliable. Replay remains a reasonable default, because it costs little (9.2 against 3.4 training minutes in total on ext-seed2, `costs` in `scores.json`) and was not clearly worse than no replay in either world on the stream, but we do not claim a stable benefit.

**The old-skills exam missed the collapse.** On ext-1, both versions scored 87/98 (88.8%, Wilson 81.0 to 93.6) in weeks 0, 4, and 8, with identical first choices on all 294 email-round pairs (`results/paper/ext1_F7_forgetting.png`; `results/extra_analyses.json`). The damage hit current work and came and went between two exam rounds. The label-free alarm caught it: the operator accepted 0 of 30 suggestions in week 6 (`runs/ext1-v4b-noreplay-r-full/scores.json`, `alarm`; recomputed in `results/extra_analyses.json`). On ext-seed2 the old-skills exam does separate the pair, but in the other direction: replay rises from 78/89 to 81/89 and 82/89 after weeks 4 and 8, while no replay stays at 78/89 (paired +4.5 in week 8, range 1.1 to 9.0; +3.4 in week 4, range 0.0 to 7.9). No replay does not fall below its own start, so this is a small gain from replaying history emails rather than forgetting, and it rests on 7 changed choices out of 267 email-round pairs (`same_choices` in `results/extra_analyses.json`).

**Moving notes into the weights costs old skills.** V4c-move-r moved 39 of 41 checked notes into the brain, which more than tripled its training data (1,985 examples against 585 for V4c-r; `moves` and `training_examples` in `results/extra_analyses.json`). After week 8 it scores 80/98 on the old-skills exam against 90/98 for V4c-r (paired −10.2, range −18.4 to −3.1), with no gain on the stream (+0.3, range −2.1 to 2.4).

**A habit reached the weights, but it was the wrong one.** On the silent Parana rule, V4c-r rises from 12% (round `own`) to 40% (26 to 54) of deciding emails by round `end`, one of the largest backward-transfer gains we observed; V4c-move-r gains about as much (6% to 38%; Appendix C5). All 20 right answers at the end are among the 24 "decline" emails, none among the 26 where another ship is right. Its clean Parana controls also fall from 85% to 68% (n=34; `runs/ext1-v4c-r-full/log.jsonl` with the change-exam labels; `parana_split` in `results/extra_analyses.json`). The brain learned "decline Parana" instead of "no scrubber ships for Parana".

**Using each correction ten times changes little (post-hoc).** In V4b-replay, an email that the operator corrected enters that week's training once. In a post-hoc variant (decision O3; predictions in `docs/writeup/PREDICTIONS_NIGHT2.md`) every corrected email is used ten times, and replay stays at two history emails per training example. This raises the training examples over the eight weeks from 831 to 3,450 on ext-1 (`ext1-v4b-replay-s10-full`). Against using each correction once, it scores +3.0 on the stream (−0.6 to 6.6, n=331) and −0.5 on the change exams at their own date (−4.0 to 3.2, n=600); on ext-seed2 (`seed2-v4b-replay-s10-full`) −0.6 (−3.9 to 2.6, n=308) and +0.7 (−1.7 to 3.0, n=600). None of these is clear, and it is not clearly different from the calculator in either world (stream +0.9, −2.4 to 4.5, and −0.6, −4.2 to 2.6). It keeps slightly more old skills on ext-1: 92 and 93 of 98 after weeks 4 and 8, against 87 and 87 with each correction used once (no paired test). On ext-seed2 the counts are 80 and 83 of 89, against 81 and 82. All four points (70.7 and 57.2 on ext-1, 76.0 and 59.7 on ext-seed2) fell inside their predicted ranges.

**Weekly retraining repaired the note-following brain (post-hoc).** The combined system V4c with try 6b, the note rule, and every correction used ten times (`ext1-v4c-n-s10-full`, ext-1 only) starts like try 6b alone: 65.1% in week 1, before its first retraining, against 79.1% for the calculator (n=43). From week 2 it is back: 78.6, 80.0, 69.4, 65.7, 77.8, 71.1 and 73.2% in weeks 2 to 8, against 76.2, 77.5, 53.1, 65.7, 83.3, 64.4 and 63.4% for the calculator, while try 6b without retraining stays between 30.0 and 42.2% from week 3 on. Over the stream it scores 72.5% (67.4–77.3, n=331): +2.7 against the calculator (−1.8 to 7.6, not clear), and clearly above the earlier combined system V4c-r (+5.1, 0.6 to 9.7). On the change exams at their own date there is no gain: 58.8% (n=600), −0.7 against the calculator (−4.8 to 3.7) and −1.3 against V4c-r (−5.2 to 2.3), neither clear. It still answers "no ship" on 63 of 277 stream emails (V4c-r: 15), and it keeps 96 and 92 of 98 old-skills emails after weeks 4 and 8 (V4c-r: 86 and 90). Both points fell inside their predicted ranges (66, range 58 to 74, and 61, range 53 to 69). This run has not been repeated in the replication world, and like V4c-r it skips training on prompts of 1,017 to 1,024 tokens, so about one correction in five gets no copies (`docs/plans/night-23nov.md`).

### 6.4 The notebook content is right: applied by code, it beats the calculator (post-hoc design, predicted results)

| | World | Stream top-1 | vs B3 (paired) | Change exams, round own, vs B3 (n=600) | vs B4 (paired) |
|---|---|---|---|---|---|
| V4a-filter (night) | Paul v1 (n=343) | 92.4 (89.5–95.0) | **+14.3** (10.8 to 18.1) | – | −0.9 (−2.0 to 0.0) |
| V4a-filter-r | ext-1 (n=331) | 81.3 (77.0–85.2) | **+11.5** (6.3 to 16.6) | **+15.8** (12.0 to 19.7) | **−5.7** (−8.8 to −2.7) |
| V4a-filter-r | ext-seed2 (n=308) | 80.5 (76.3–84.7) | +3.9 (−0.6 to 8.4) | **+12.8** (9.0 to 16.7) | **−6.2** (−9.4 to −2.9) |
| V3-filter-r (news + docs only) | ext-1 (n=331) | 75.8 (71.3–80.4) | **+6.0** (1.8 to 10.6) | **+13.0** (9.3 to 16.8) | – |

Sources: `results/table.md`; `docs/STATUS.md`, section 3; `docs/STATUS_EXT.md`, section 4. All rows are extras with a post-hoc design. Bold means clear. Each comparison is paired within one world; rows from different worlds are not compared with each other. Figures: `results/paper/ext1_F1_stream_top1.png`, `results/paper/F8_replication.png`.

The same notebook that the brain cannot use contains what is needed to beat the calculator. In code, it fixes every closed-port and blocked-customer case in the ext-1 change exams (100% decides) and keeps the clean controls at the calculator's level for the closure (88%). These two rules need no correction at all, because they arrive as news and as a memo. Corrections add more: V4a-filter-r, which also reads corrections, beats V3-filter-r by 5.4 points (1.5 to 9.4). On ext-seed2 the stream gain is not clear, because the calculator is already stronger there and the B3-to-B4 gap is 10.1 points instead of 17.2. On the 600 change-exam emails the gain is clear in both worlds. We predicted 79.0 (73 to 85) for ext-1 and 83.0 (78 to 87) for ext-seed2. Both points landed inside their ranges, but our verdict "clear on both worlds" was wrong for ext-seed2.

The brain under the filter costs accuracy. The control test (Section 6.5) runs the same filter on a fake ranker that always takes line A, and gets 87.6% on ext-1. That is about 6 points above the run with the try-4 brain, although the two runs are not paired. The filter remains a post-hoc design whose keyword rules match the rule types we knew. Its value is diagnostic: the information is in the notebook, and the failure is in the reader.

### 6.5 Control: wrong corrections hurt, and an undo by id recovers most of the loss (post-hoc, not predicted)

The central question asks for *controllable* systems. We therefore measured what happens when the operator is wrong (`scripts/control_test.py`, `results/control_test.json`, Figure `results/paper/F9_control_test.png`). With probability p per stream email, the operator's reply is replaced by a wrong correction: a wrong ship with a made-up age-limit or refused-ship reason in the operator's own wording. In the *undo* condition, the operator retires the wrong entries by id at the end of each week, one action per entry. To afford 10 seeds per cell, we used V4a-filter on a fake ranker that always takes line A, so this test measures the notebook and the undo, not the brain. Cells give the mean and, in brackets, the lowest and highest seed (not a 95% range).

| World | p | Wrong entries (mean) | Stream, no undo | Stream, undo | Damaged emails per wrong entry, no undo / undo |
|---|---|---:|---|---|---|
| Paul v1 (n=343) | 0 | 0 | 92.4 | 92.4 | – |
| | 0.10 | 28.0 | 65.8 (53.4–81.0) | 85.2 (81.9–90.1) | 11.3 / 1.7 |
| ext-1 (n=331) | 0 | 0 | 87.6 | 87.6 | – |
| | 0.05 | 14.7 | 75.5 (64.7–81.3) | 85.2 (81.0–88.2) | 7.0 / 1.0 |
| | 0.10 | 26.6 | 66.5 (52.6–75.8) | 83.3 (77.6–87.6) | 9.0 / 1.1 |

Every wrong correction becomes an active rule, because nothing in the router or the filter checks it. Without undo, each wrong entry damages 7 to 11 later emails. The rule-mistake count does not rise: on Paul's world it stays near 11 (means 9.5 to 11.4), and on ext-1 it even falls (30 at p = 0 to 14.6 at p = 0.10 without undo), so that metric alone would hide the problem. With a weekly undo, the damage falls to about one email per wrong entry, mostly emails in the same week. On the ext-1 change exams at p = 0.10, top-1 falls from 79.2% to 51.0% and recovers to 74.7% (n=600). At p = 0 the fake ranker gives the same first choice as the real night V4a-filter run on 638 of 638 emails, so it is a faithful stand-in there. The limits: the wrong reasons copy the operator's templates, and we assume that a person notices every wrong correction within a week.

### 6.6 Error analysis: which rules cause the misses

Each stream miss is assigned to the one hidden rule that decided the right answer (`scripts/error_analysis.py`; no model).

| Cause of the right answer | Written down? | ext-1 stream emails | V2-r | V4a-r | V4a-filter-r* | B4 |
|---|---|---:|---:|---:|---:|---:|
| Closed port (Alexandria) | news | 25 | 20 | 13 | 0 | 0 |
| Blocked customer (Delta Fert) | memo | 14 ⚠ | 14 | 14 | 0 | 0 |
| Customer age limit | handbook | 20 | 20 | 18 | 3 | 0 |
| Ballast habit | history notes only | 9 ⚠ | 9 | 9 | 8 | 9 |
| Customer refuses a named ship | no | 7 ⚠ | 7 | 6 | 2 | 6 |
| Parana: no scrubber ships | no (silent) | 28 | 27 | 26 | 27 | 28 |
| EU carbon cost | memo, no public fuel | 2 ⚠ | 2 | 2 | 1 | 0 |
| New ship is right, no rule | fleet packet | 63 | 0 | 14 | 5 | 0 |
| Line A is right, no rule | table | 114 | 2 | 16 | 16 | 0 |
| Automatic (no ship can do it) | – | 49 | 0 | 0 | 0 | 0 |
| **All misses** | | 331 | **101** | **118** | **62** | **43** |

Source: `results/error_analysis_ext1.json`. *Extra with a post-hoc design.

Three points stand out. First, V2-r misses the rule emails, like the night V2 (99 of 101; the other 2 are "no ship" answers where line A was right). On Paul's world, 52 of V2's 75 misses come from written rules and 23 from unwritten ones (`results/error_analysis.json`). Second, the code filter removes almost all written-rule misses. What remains are the unwritten rules (37), 4 written-rule emails (3 age limit, 1 EU carbon), and 21 emails that the try-4 brain breaks on its own (16 + 5). Third, the silent Parana rule (28 emails) is now the largest single cause of misses for every system, including the ceiling B4, which applies only written rules. On Paul's world the whole gap from B4 to 100% also comes from unwritten rules (23 of 23 B4 misses). So the remaining errors need learning from corrections that carry no reason. That is the case the course assigns to parameter memory, and it is where the weights learned the wrong habit (Section 6.3).

### 6.7 Predictions against results

Our committed predictions (`docs/writeup/PREDICTIONS_EXT.md`) did well on point values and poorly on verdicts. 21 of 23 point predictions landed inside their ranges, and so did 39 of 48 change-exam cells on ext-1 (41 of 48 if results are first rounded to whole points; two cells miss by 0.1 and 0.2 points). The V2-r ext-1 lines are weaker evidence, because that run had finished before the commit (Section 5). Only 15 of 34 "clear / not clear" verdicts were right, with 16 wrong and 3 right in direction only (`docs/STATUS_EXT.md`, section 9; full list in Appendix D). We missed in four ways. We expected replay and no replay to be equal on ext-1 (the seed2 pair, added later, was not predicted and is not counted here; it showed no clear difference). We expected V4c-r and V4b-replay to fall further below the calculator than they did. We over-estimated the filter on ext-seed2. And we under-estimated how strongly V2-r sticks to line A (1.4% against a predicted 3 to 8%). In ext-1 the observed order of systems matches the predicted one, with V4a-r and V4c-r not clearly different (+3.0, range −0.6 to 6.9). In ext-seed2 the stream order of the points differs from the prediction: V4c-r (76.0) landed above V2-r (75.0), next to the calculator rather than next to V4a-r (72.4). On the stream neither gap is clear (V4c-r vs V4a-r +3.6, range −0.3 to 7.5; V4c-r vs V2-r +1.0, range −1.6 to 3.9), but on the ext-seed2 change exams V4c-r is clearly above V4a-r (+3.8, range 1.0 to 6.7) (Figure `results/paper/F8_replication.png`). The predictions for the later post-hoc runs of Sections 6.2 and 6.3 (`docs/writeup/PREDICTIONS_NIGHT2.md`) are not counted above. Of their 12 stream and change-exam points, the six for corrections used ten times (both worlds) and for the combined system landed inside their ranges, the four for try 6b with the note rule missed in both worlds, and the two first points for the try-8 extra missed; a revised change-exam point for it, written after try 6b's result and before the run, held (`docs/plans/night-23nov.md`).

---

## 7. Discussion

### 7.1 Parameter memory versus context and external memory

The course's working rule puts clear facts in explicit memory and diffuse patterns in parameters (Lecture 1; Lectures 2 and 3). Our evidence supports the first half, with a caveat. Facts and stated rules arrive as one news item or one memo. A notebook stores them from the next email on, retires them when they stop being true (the librarian retired the Alexandria closure on the reopen news in all three worlds), and code can apply them without a single correction (Section 6.4). The weights cannot match this speed: a weekly retrain sees a closure only after a week of wrong offers. The caveat is that this half works only when code, not the model, applies the notebook. The second half, habits in the weights, gave a mixed result. The ballast habit was present in the history notes, yet the history-trained brain got none of its 28 night-stream emails right (`docs/STATUS.md`, section 4). The silent Parana preference did reach the weekly-retrained weights, but as an over-general "decline" habit that broke good controls (Section 6.3). Parameter memory did learn something from reasonless corrections, as the course predicts. It learned the wrong thing, and nobody could have read that from the weights.

### 7.2 In-context learning and test-time learning: storing is easy, reading is hard

Does the notebook contain the right information, and does the model act on it? The filter answers the first question with yes. The obey test answers the second with "half the time, and never for some rule types" for the adapter of our planned stream runs, which matches the caution in Jang et al. (2022). The notebook is test-time learning without gradients, as in Reflexion (Shinn et al.), and such learning is only as good as the model's in-context reading. Training on made-up notes was our attempt to teach the model *how* to use its context, a form of learning to learn. It raised obeying from 2.4% (try 1b, no made-up notes) to 54.8% (try 4; both n=42). What held it there was the training mix, not the size of the model. In try 5, the "blocked customer" sentence appeared about 90 times as a real rule and about 135 times as a distractor, so the model saw it more often as "ignore" than as "decline" (`docs/plans/brain-reads-numbers.md`). With no distractors in training (try 6b), the same 3B model obeys 91.0% of the changing notes and all 13 "blocked customer" notes, but it then follows 92.3% of the distractors too (Section 6.2, Appendix B). This suggests that the model learned how often a kind of note mattered in training, not whether a note is about the email in front of it. Reading in context has two parts, acting on a note and deciding that the note applies, and so far our training has bought each part only at the cost of the other (try 8, trained with near misses, ignores most of them but follows only 71.8% of the changing notes). Try 6b shows that training for the first part alone fails on real notes: in a post-hoc run it answered "no ship" on 236 of 277 stream emails, and every wrong "no ship" had a note in its prompt, mostly notes that Argo wrote from its own corrections or general news (Section 6.2). In a post-hoc run in one world, weekly weight updates on the operator's corrections undid most of this within one retraining (63 "no ship" answers instead of 236; Section 6.3), so parameter memory can repair a reader that over-reads, although here it brought no gain on the change exams. Partial reading is also costly. The notebook brain leaves the calculator more often and breaks more right answers than it fixes (Section 6.2). Lecture 7 calls the router the weak point of modular systems. Here the weak module is the reader, and replacing it with code (the filter) is what made the notebook pay.

### 7.3 Shortcuts and what a "perfect" baseline score means

The shuffle test was our most useful single check: without it, V2's 78.1% would look like learning. If the input format makes one position usually right, a fine-tuned model learns the position. The rank column fixes this honestly, since the calculator already has that information. But removing a shortcut is not the same as learning the task, because the new brain reads the rank and then copies the calculator. A strong external tool narrows the learning problem, and the price is that a model that learns nothing ties the baseline.

### 7.4 Catastrophic forgetting and replay

Lecture 6 explains forgetting as gradient interference, and interference needs new data that pushes the model somewhere. On the night brain nothing pushed, so replay could not be judged. On ext-1, a one-week training set pushed the no-replay adapter onto line B, and replay prevented this. This looks like plain rehearsal working as Rolnick et al. and Lecture 6 describe it, but the replication warns against reading too much into it: on ext-seed2 the no-replay adapter never collapsed, and replay made no clear difference on current work (+0.6, range −1.3 to 2.3). The honest reading is a collapse in one world that did not repeat in the replication world. Replay is cheap insurance against such events, not a measured stable effect; the benefit of replay depends on the model and the schedule (Jin et al., 2022; Ibrahim et al., 2024), and two runs cannot show how often interference of this size occurs. Two points still refine the textbook picture. First, when forgetting happened, it hit *current* performance and lasted one week. An exam of old skills in weeks 0, 4, and 8 cannot see this, while a weekly label-free signal (the alarm) could. Second, replay has a cost of its own on ext-1 (week 8 drift; −2.1 against the calculator), and we tried only one replay ratio. Lecture 6 treats the ratio as the main lever between stability and plasticity, so one ratio is a single point on that curve. The V4c-move result shows the classic form of forgetting: three times more training data for the moved notes cost 10 points of old skills.

### 7.5 Reliability and controllability

*Inspectable memory gives a real undo.* A notebook entry has an id, a source email, and a date. A person who spots a bad correction can remove its effect with one action, and the system returns close to its clean score (Section 6.5). This puts a number on Lecture 1's claim that explicit memory is easier to see and undo than a learned update. The same test shows the risk: the router files any confident sentence as a rule, so the notebook is only as reliable as its operator, and errors are contained only if someone looks.

*Learned updates have no such handle.* The two weight-level effects we observed, the week-6 collapse and the "decline Parana" habit, could not be inspected or retired, and the habit was visible only through hidden labels. V4c-move makes this worse by design: it moves knowledge from the readable store into the unreadable one, after a check that is too easy for a brain that ignores notes, and it cost old skills.

*The alarm is a warning, not a diagnosis* (Lecture 5). It fired at real changes (night week 6, the reopening; ext-1 week 4, Delta Fert blocked, in 8 of the 14 ext-1 runs, among them B3, B4 and V2-r) and at the no-replay collapse (ext-1 week 6, 0 of 30 accepted). On ext-seed2 it fired for no replay only in week 2 (13 of 25 accepted), a two-email dip against replay, and not in week 6 (`alarm` in `runs/seed2-v4b-noreplay-r-full/scores.json`). It also fired in weeks with no dated change: night week 8 (B4, V4a-filter), ext-1 week 7 (B4) and week 8 (B4, V4a-filter-r, V4b-replay-r), and by design it cannot fire in week 1, when Alexandria closed, because there are no earlier weeks to compare with (`alarm` in each `scores.json`; the ext-1 weeks per run are in `results/extra_analyses.json`). Nothing acts on it automatically, because a warning should start an investigation, not a retrain.

### 7.6 The five design questions, answered for Argo

*What to remember:* written facts and stated rules, as notebook entries with source and time. *What to expire:* closures on reopen news, wrong corrections by id. *What to learn in weights:* in principle reasonless habits, but our weights learned a wrong one, so this needs a check with controls before deployment. *How to measure improvement:* score before feedback, decides against clean controls, paired tests, and retention asked weekly rather than three times. *Who may inspect and erase:* the operator can read and retire every notebook entry. Nobody can inspect the weights.

---

## 8. Limitations

- **Synthetic data, one company.** No shipping expert has checked the simulation (`docs/DECISIONS.md`, K16). ext-seed2 changes the emails, not the rules, so it tests stability, not generality.
- **Post-hoc designs and broken gates.** The brain2 adapters, rank column, filters, extended worlds, and control test came after the night results. The ext results of every "-r" system were predicted (V2-r on ext-1 only weakly, since that run finished before the commit), but the control test was not. Both adapters of the planned runs failed our obey gate, and we overrode our stop rule twice (`docs/plans/brain-reads-numbers.md`). The note rule, try 8, and the tenfold use of corrections came after the extended results. They ran on the same streams and change exams without passing all gates (decision O3, `docs/DECISIONS.md`), with predictions committed before the runs (`docs/writeup/PREDICTIONS_NIGHT2.md`); the try-8 run is an extra added after try 6b's result. These streams are therefore no longer untouched test data.
- **One seed per adapter and per world; the forgetting finding did not replicate.** The week-6 collapse is a collapse in one world that did not repeat in the replication world (ext-seed2: +0.6, range −1.3 to 2.3, n=308). Replay is cheap insurance, not a measured stable effect. The ext-seed2 V4b pair was added after the ext-1 result and was not predicted. ext-seed2 has no shuffle, V4c-move, try-8 or combined try-6b run, so the repair of Section 6.3 rests on one world.
- **Operator templates.** Reasons come from about 12 templates. The keyword router gets 50.0% of 80 new wordings, which Claude, not a human, wrote (`results/context_scores.json`).
- **Small model.** One 3B model at 4 bits. `[[TEAM: a 7B check on a free Colab T4 ran out of GPU memory (/Users/ammaridriz/argo/runs/colab/results/speed_7b.out). Decide whether to mention it.]]` For acting on a notebook line the 3B model is large enough (try 6b obeys 91.0%, Section 6.2); whether it can learn which lines apply is open. Trained with made-up near misses (try 8), it ignores most of them on old emails but still answers "no ship" on 132 of 277 stream emails; it never saw notes like Argo's own correction notes in training.
- **Unusable metrics.** Money lost is 0 USD for most systems, because a rule-breaking ship earns more on paper. The EU carbon change cannot be learned from public data.
- **Reproducibility.** Many runs record a "+dirty" commit. The ext runs carry five commit stamps, whose code differs only in `src/argo/eval/systems.py` and `src/argo/models/system_v2_shuffled.py` (`docs/STATUS_EXT.md`, section 13). `[[TEAM: rerun the headline versions from a clean commit, or list the diffs.]]`

---

## 9. Conclusion

We asked where a deployed assistant should store what it learns from corrections. In a simulated shipping desk with known right answers, a notebook of facts and rules contained what was needed to beat a strong calculator baseline. Code that applies it gains 11.5 points on the stream in one world and 3.9 points (not clear) in a replication world, against a committed prediction of a clear gain in both, and it gains clearly on the change exams in both worlds (+15.8 and +12.8); the design itself is post-hoc. A small fine-tuned model, however, first learned a position shortcut. Once the shortcut was removed, it copied the calculator, and it followed only half of its notebook's rules; trained without distractor notes it followed nine in ten, but then also nine in ten of the notes it should have ignored, and in post-hoc runs on real notes it declined most requests in both worlds. Retraining on the operator's corrections each week repaired that adapter in the one world where we tried it: with both memories combined, the system ended 2.7 points above the calculator on the stream (not clear) and gained nothing on the change exams. Weekly retraining without replay collapsed for a week in one world, which an old-skills exam missed and a label-free alarm caught; the collapse did not repeat in a replication world, so replay is cheap insurance rather than a demonstrated stable benefit. The only habit that reached the weights was the wrong one. A notebook kept the system controllable: an undo by id removed most of the damage of wrong corrections, and no such handle exists for the weights. For practitioners, four checks were worth more than any single score: shuffle the input to see what the model really reads, test whether it obeys its context, with notes like the real ones and with notes that do not apply, before trusting a result about "learning in context", measure retention often enough to see short-lived forgetting, and replicate an effect in a second world before calling it a finding.

---

## Contribution statement

`[[TEAM: each person writes their own line, in their own words. The syllabus asks that individual and joint contributions be clearly separated.]]`

- **Paul Zeller:** `[[TEAM: e.g. designed and wrote the company simulator, version 1 (argo-sim/); ... expert calls; ... sections of the paper]]`
- **Anton Gasenzer:** `[[TEAM: e.g. kickoff design decisions on models, the move extra, the alarm and the habit definition (docs/DECISIONS.md K2, K5, K13, K14); ...; sections of the paper and talk]]`
- **Ammar Idriz:** `[[TEAM: e.g. tech lead and integration; directed the night run, the brain2 tries and the extended run, made the lead decisions; ...; sections of the paper]]`
- **Jointly:** `[[TEAM: kickoff design (docs/DECISIONS.md, 20 Nov), proposal, talk, ...]]`
- **AI assistance (Claude Code):** wrote most of the code, ran the experiments under Ammar's direction, and drafted this paper. See the disclosure below.

## AI use disclosure

[[TEAM: written as a final touch before submission, as decided by Ammar on 21 Nov. Source material: docs/AI_USE_LOG.md and git log.]]

---

## References

Only course readings (syllabus weekly plan) and supporting papers from the course notes (`notes/papers/`). `[[TEAM: check years, venues, and page numbers against the PDFs in "paper to read/" before submission.]]`

- Christiano, P., et al. (2017). Deep reinforcement learning from human preferences. *(syllabus, 27 Oct)*
- De Lange, M., et al. (2021). A continual learning survey: Defying forgetting in classification tasks. *(syllabus, 22 Sep)*
- Graves, A., Wayne, G., & Danihelka, I. (2014). Neural Turing machines. *(syllabus, 29 Sep)*
- Ibrahim, A., et al. (2024). Simple and scalable strategies to continually pre-train large language models. *(notes/papers)*
- Jang, J., et al. (2022). TemporalWiki: A lifelong benchmark for training and evaluating ever-evolving language models. EMNLP. *(notes/papers)*
- Jin, X., et al. (2022). Lifelong pretraining: Continually adapting language models to emerging corpora. *(notes/papers)*
- Kirkpatrick, J., et al. (2017). Overcoming catastrophic forgetting in neural networks. PNAS. *(notes/papers)*
- Lazaridou, A., et al. (2021). Mind the gap: Assessing temporal generalization in neural language models. NeurIPS. *(notes/papers)*
- Lewis, P., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *(syllabus, 1 Oct)*
- Lopez-Paz, D., & Ranzato, M. (2017). Gradient episodic memory for continual learning. NeurIPS. *(notes/papers)*
- McCloskey, M., & Cohen, N. J. (1989). Catastrophic interference in connectionist networks: The sequential learning problem. *(notes/papers)*
- Parisi, G. I., Kemker, R., Part, J. L., Kanan, C., & Wermter, S. (2019). Continual lifelong learning with neural networks: A review. Neural Networks, 113. *(syllabus, 1 and 3 Sep)*
- Park, J. S., et al. (2023). Generative agents: Interactive simulacra of human behavior. *(syllabus, 3 Nov)*
- Quiñonero-Candela, J., et al. (2009). Dataset shift in machine learning, introduction. *(syllabus, 8 and 10 Sep)*
- Rolnick, D., et al. (2019). Experience replay for continual learning. *(syllabus, 15 Sep)*
- Rusu, A. A., et al. (2016). Progressive neural networks. *(syllabus, 17 Sep)*
- Shinn, N., et al. (2023). Reflexion: Language agents with verbal reinforcement learning. *(syllabus, 10 Nov)*
- Sun, Y., et al. (2020). Test-time training with self-supervision for generalization under distribution shifts. *(syllabus, 22 Oct)*
- van de Ven, G. M., & Tolias, A. S. (2019). Three scenarios for continual learning. *(notes/papers)*
- Wallace, E., et al. (2019). Universal adversarial triggers for attacking and analyzing NLP. *(syllabus, 12 Nov)*
- Weidinger, L., et al. (2021). Ethical and social risks of harm from language models. *(syllabus, 17 Nov)*
- INFO 290T lecture notes, Fall 2026: Lecture 1 (memory vs parameters, five questions, course parts), Lectures 2–3 (context, external memory, parameters; stability-plasticity), Lectures 4–5 (shift types, warning vs diagnosis), Lecture 6 (catastrophic forgetting, replay, testing adaptation and retention together), Lecture 7 (isolation, modularity, routing), Lecture 8 (evaluation, leakage, paired bootstrap, transfer), Lectures 9–10 (retrieval, memory records).

---

## Appendix

### A. Night run on Paul's data, version 1 (n=343 stream emails)

Source: `results/table.md` and `docs/STATUS.md` of the night run, built from `/Users/ammaridriz/argo/runs/*/scores.json`.

**Table A1. Stream top-1 (%), weekly exam (n=197), old-skills week 0 (n=98).**

| System | Top-1 | 95% range | Weekly | Old skills w0 |
|---|---:|---|---:|---:|
| B0 random | 30.6 | 25.7–35.3 | 26.4 | 58.2 |
| B1 always "no ship" | 28.3 | 23.3–32.9 | 28.4 | 44.9 |
| B2 cheapest ship | 43.7 | 38.8–49.0 | 38.6 | 71.4 |
| **B3 calculator** | **78.1** | 73.5–82.2 | 76.6 | 88.8 |
| **B4 ceiling** | **93.3** | 90.7–95.9 | 92.4 | 92.9 |
| V1 base model | 28.6 | 23.9–33.2 | 29.4 | 53.1 |
| V2 brain trained on history | 78.1 | 73.5–82.2 | 76.6 | 88.8 |
| V2-shuffled (rows in random order) | 26.2 | – | – | – |
| V3 / V4a (base model) | 28.3 / 28.6 | 23.6–32.9 / 23.6–33.2 | 29.9 / 28.9 | 52.0 / 52.0 |
| V3 / V4a on V2 brain | 78.1 | 73.5–82.2 | 76.6 | 88.8 |
| V4b-no-replay / V4b-replay | 78.1 | 73.5–82.2 | 76.6 | 88.8 |
| V4c | 78.1 | 73.5–82.2 | 76.6 | 88.8 |
| V4c-move | 79.0 | 74.3–83.1 | 75.6 | 88.4 (rounds pooled, n=294) |
| *V3-filter (extra, post-hoc)* | *88.9* | *85.4–92.1* | – | – |
| *V4a-filter (extra, post-hoc)* | *92.4* | *89.5–95.0* | – | – |

Paired, stream: V2 vs V1 +49.6 (42.0 to 57.4); V4a (base) vs V1 0.0 (−0.9 to 0.9); V4c-move vs V2 +0.9 (0.0 to 2.0, not clear); V3-filter vs B3 +10.8 (7.6 to 14.3); V4a-filter vs B3 +14.3 (10.8 to 18.1), weekly +14.7 (10.1 to 19.8); V4a-filter vs B4 −0.9 (−2.0 to 0.0). V1 says "no ship" on 98.3% of asked stream emails (n=292).

**Table A2. Per change, stream emails split by the hidden field that decides the answer (right/n; ⚠ = n < 20).**

| Change | n | V1 | V2 / V4c | B3 | B4 |
|---|---:|---:|---:|---:|---:|
| Alexandria closes | 20 | 19 | 0 | 0 | 20 |
| Parana: no scrubber ships (silent) | 9 ⚠ | 2 | 0 | 0 | 0 |
| 8 new ships | 116 | 1 | 103 | 103 | 106 |
| Delta Fert blocked | 17 ⚠ | 17 | 0 | 0 | 17 |
| Alexandria reopens | 12 ⚠ | 0 | 8 | 8 | 8 |
| Ships up to 15 years (handbook) | 14 ⚠ | 1 | 0 | 0 | 14 |
| No ballast over 4,500 nm (habit) | 28 | 8 | 0 | 0 | 5 |

This table uses the hidden `rules_applied` field (9 Parana emails). The 11 in Section 3 use the validator's `changed_by` test (`docs/DATA_EXT.md`).

**Other night results.** *Rule mistakes* (`splits.stream.rule_mistakes`): B3 and V2 make 63 rule-breaking offers each (20 closed port, 17 blocked customer, 26 excluded ship). V4a-filter makes 11 and B4 makes 10. The ballast habit is broken 15 times by B3 and 13 times by B4. *Filter age rule:* 12 of 14 cases right. The filter needs the operator's correction of 1 Oct, because it does not read the handbook. *Alarm:* week 6 flagged for every version better than chance (V2: 51.6% accepted, n=31, against 70.0 to 88.6% before), and week 8 also flagged for B4 and V4a-filter. *Context modules* (`results/context_scores.json`): the keyword router places 17/17 templates, 321/321 stream corrections, and 40/80 new wordings correctly. The model router places 6/17, 253/321, and 31/80. The keyword librarian is right on 68/68 history and 23/24 stream items, and the model librarian on 9/68. *Move:* V4c-move moved 43 of 44 notes. *Costs:* 0.40 to 0.61 s per email, and total weekly retraining of 4.0 / 10.2 / 9.9 / 46.2 minutes for V4b-no-replay / V4b-replay / V4c / V4c-move. Peak memory was 4.68 GB.

### B. Brain2 tries (dev only; `results/brain2_try*_gates.json`; try 8 from `results/night2_gates_try8.json`)

| Try | Change | R1 sorted (≥87.1) | R2 shuffled (≥85) | R3 obey (≥80) | R4 fooled (≤10) |
|---|---|---:|---:|---:|---:|
| 1 | shuffled rows | 71.0 | 73.1 | 14.3 (n=42) | 61.1 (n=18 ⚠) |
| 1b | + money rank column | 89.5 | 89.5 | 2.4 (n=42) | 11.1 (n=18 ⚠) |
| 2 | + notebook block, 900 made-up notes | 89.1 | 87.8 | 19.0 (n=42) | 16.7 (n=18 ⚠) |
| 3 | as 2, learning rate 5e-5 | 89.1 | 59.2 | 2.4 (n=42) | 11.1 (n=18 ⚠) |
| 4 | as 2, made-up notes ×2 | 88.7 | 81.1 | 54.8 (n=42; 39.9–68.8) | 16.7 (n=18 ⚠) |
| 5 | 1,800 notes, 3 epochs, larger test | 89.5 | 88.2 | 26.9 (n=78; 18.3–37.7) | 10.3 (n=39; 4.1–23.6) |
| 6b | as 4, no distractor notes in training, larger test (23 Nov) | 88.2 | 82.8 | 91.0 (n=78; 82.6–95.6) | 92.3 (n=39; 79.7–97.3) |
| 8 | as 4 with the note rule, near misses instead of distractors, exceptions ×3, notebook last, age column (post-hoc) | 88.2 | 85.3 | 71.8 (n=78; 61.0–80.6) | not comparable (note rule); near misses 15.4 (n=39; 7.2–29.7) |

On the shared 117-email test (Section 6.2), try 4 scores 51.3% (n=78). Try 6b was scored on the same 117 emails by its own gate run, and its checkpoint was picked with the stricter rule (R1 and R2 on dev first; no checkpoint passed both, so the best "obey minus fooled" on the 30 pick emails was taken). Try 8, and try 6b a second time, were scored on the same 117 emails with the note rule on, plus 39 near misses (`results/night2_gates_try6b.json`, `results/night2_gates_try8.json`). The rule hides all 39 distractors, so R4 is not comparable there. With the rule, try 6b scores 85.7 / 84.9 on R1 / R2 and obeys 89.7% (70/78), and it changes its answer on 79.5% of the near misses (31/39; 64.5–89.2). Try 8 trains on 2,799 examples: 727 old training emails, 272 extra copies of the 136 emails where the top ship was wrong, and 900 made-up notes used twice, 313 of them near misses (`docs/plans/night-23nov.md`). Its near-miss score is an upper bound on its advantage, because 27 of the 39 near-miss sentences also appear in its training. Try 8 passes R1 and R2 and fails R3, so by the plan it did not run on the stream; its stream run is an extra (Section 6.2, Table C6). The night adapters scored 0, 23.3, 3.3, and 23.3% (n=30 each; `results/brain_choice.json`). The base model "obeys" 96.7%, only because it nearly always answers "no ship".

### C. Extended worlds

**Table C1. ext-1 (`runs/ext1-*-full/scores.json`). Top-1 % (95% range). Old skills = right/98 in weeks 0 / 4 / 8.**

| System | Stream (n=331) | Weekly (n=189) | Change own (n=600) | Change end (n=500) | Old skills |
|---|---|---|---|---|---|
| B0 random | 31.1 (26.0–36.3) | 27.0 | 14.0 | 13.6 | 57 |
| B1 always "no ship" | 32.3 (27.2–37.5) | 32.8 | 20.7 | 14.8 | 44 |
| B2 cheapest ship | 42.0 (36.9–47.1) | 36.0 | 30.7 | 33.2 | 70 |
| **B3 calculator** | **69.8** (64.7–74.6) | 68.8 | 59.5 | 62.8 | 87 |
| **B4 ceiling** | **87.0** (83.4–90.6) | 85.2 | 87.2 | 86.2 | 91 |
| V1 base model | 32.6 (27.5–37.8) | 32.3 | 20.7 | 14.8 | 52 |
| V2-r | 69.5 (64.4–74.6) | 68.8 | 59.5 | 63.0 | 87 |
| V2-r, shuffled rows | 65.6 (60.4–70.4) | 65.6 | 55.7 | 58.6 | 83 |
| V3-r | 66.5 (61.3–71.3) | 68.3 | 58.5 | 63.6 | 86 |
| V4a-r | 64.4 (59.2–69.8) | 64.6 | 58.5 | 60.8 | 86 |
| V4b-r, replay | 67.7 (62.5–72.5) | 67.2 | 57.7 | 62.8 | 87 / 87 / 87 |
| V4b-r, no replay | 61.3 (55.9–66.5) | 60.8 | 50.7 | 62.8 | 87 / 87 / 87 |
| V4c-r | 67.4 (62.2–72.5) | 68.3 | 60.2 | 61.4 | 86 / 86 / 90 |
| V4c-move-r | 67.7 (62.5–72.5) | 68.8 | 61.2 | 61.2 | 86 / 85 / 80 |
| *V3-filter-r (extra)* | *75.8 (71.3–80.4)* | *76.2* | *72.5* | *73.6* | *86* |
| *V4a-filter-r (extra)* | *81.3 (77.0–85.2)* | *83.1* | *75.3* | *73.0* | *86* |

**Table C2. ext-seed2 (`runs/seed2-*-full/scores.json`).**

| System | Stream (n=308) | vs B3 (paired) | Change own (n=600) | Old skills (n=89) |
|---|---|---|---|---|
| B3 | 76.6 (71.8–81.2) | – | 59.8 | 78 |
| B4 | 86.7 (82.8–90.3) | **+10.1** (6.8 to 13.6) | 85.8 | 79 |
| V2-r | 75.0 (70.1–79.9) | **−1.6** (−3.2 to −0.3) | 58.7 | 78 |
| V4a-r | 72.4 (67.2–77.3) | **−4.2** (−8.4 to −0.3) | 56.7 | 76 |
| V4c-r | 76.0 (71.1–80.5) | −0.6 (−3.2 to 1.9) | 60.5 | 76 / 75 / 80 |
| V4b-r, replay (added, not predicted) | 76.6 (72.1–81.2) | 0.0 (−1.0 to 1.0) | 59.0 | 78 / 81 / 82 |
| V4b-r, no replay (added, not predicted) | 76.0 (71.1–80.8) | −0.6 (−2.6 to 1.0) | 60.2 | 78 / 78 / 78 |
| *V4a-filter-r (extra)* | *80.5 (76.3–84.7)* | *+3.9 (−0.6 to 8.4)* | *72.7* | *76* |

**Table C3. Other paired comparisons, ext-1 (points, range; bold = clear; `docs/STATUS_EXT.md`, section 4).** V2-r vs V1 **+36.9** (28.7 to 44.4). V3-r vs B3 **−3.3** (−6.3 to −0.6). V4c-r vs V4a-r +3.0 (−0.6 to 6.9). V4c-move-r vs V4c-r +0.3 (−2.1 to 2.4). V4b no replay vs B3 **−8.5** (−11.5 to −5.7). V4a-filter-r vs V3-filter-r **+5.4** (1.5 to 9.4). Change exams round `end`: replay vs no replay 0.0. V4a-filter-r vs B3 **+10.2** (6.8 to 14.0). The change-round and old-skills-round comparisons come from `scripts/extra_analyses.py` (same `paired_bootstrap`, seed 1; values and n under `paired` in `results/extra_analyses.json`). The compare tool (`python -m argo.eval.metrics --compare A B --split change@own`) gives the same values.

**Table C4. Change exams, ext-1, round `own`: decides top-1 / clean-control top-1 (%). Decides n=50 each. Clean-control n is in the header; all are ≥ 20.**

| System | Closes (32) | Parana (34) | Lindqvist (45) | Delta Fert (21) | EU carbon (25) | Reopens (24) |
|---|---|---|---|---|---|---|
| B3 | 0 / 88 | 0 / 100 | 84 / 93 | 0 / 95 | 0 / 88 | 96 / 96 |
| B4 | 100 / 88 | 0 / 100 | 92 / 98 | 100 / 95 | 98 / 100 | 98 / 96 |
| V2-r | 0 / 84 | 4 / 100 | 84 / 93 | 0 / 95 | 0 / 88 | 94 / 96 |
| V4a-r | 24 / 72 | 6 / 85 | 80 / 84 | 10 / 90 | 20 / 88 | 94 / 88 |
| V4b-r replay | 0 / 84 | 6 / 100 | 78 / 93 | 16 / 95 | 0 / 88 | 90 / 88 |
| V4b-r no replay | 0 / 84 | 2 / 79 | 70 / 82 | 0 / 76 | 28 / 72 | 62 / 71 |
| V4c-r | 32 / 78 | 12 / 85 | 84 / 89 | 6 / 95 | 0 / 88 | 90 / 96 |
| V4c-move-r | 34 / 78 | 6 / 97 | 84 / 87 | 2 / 95 | 0 / 88 | 96 / 96 |
| *V4a-filter-r* | *100 / 88* | *2 / 91* | *90 / 87* | *100 / 90* | *8 / 84* | *96 / 96* |

Ranges and the ext-seed2 table are in `docs/STATUS_EXT.md`, section 5, and in Figures `results/paper/ext1_F6_change_exams.png` and `results/paper/seed2_F6_change_exams.png`. The EU carbon exam cannot be won from public data. V4b no replay's 28 there is the line-B week, not learning, because its clean controls fall to 72.

**Table C5. Backward transfer, ext-1: round `end` minus round `own` (points; decides / clean control). Alexandria closes has no `end` round. Recomputed from each `log.jsonl` by `scripts/extra_analyses.py` and checked against `change_exams.changes.<name>.rounds` in each `scores.json`; values, n and sources in `results/extra_analyses.json` (`table_c5_backward_transfer`).**

| System | Parana | Lindqvist | Delta Fert | EU carbon | Reopens |
|---|---|---|---|---|---|
| B3, V2-r | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| V4a-r | −4 / +9 | 0 / +2 | −8 / 0 | −2 / 0 | 0 / 0 |
| V4b-r replay | −6 / 0 | +6 / 0 | −16 / 0 | 0 / 0 | +6 / +8 |
| V4b-r no replay | −2 / +21 | +14 / +11 | 0 / +19 | −28 / +16 | +34 / +25 |
| V4c-r | **+28 / −18** | 0 / +2 | −2 / −10 | 0 / −8 | 0 / −8 |
| V4c-move-r | +32 / −29 | −4 / +4 | −2 / 0 | 0 / −8 | −4 / −8 |
| *V4a-filter-r* | *−2 / +3* | *+2 / +2* | *0 / 0* | *0 / 0* | *0 / 0* |

The no-replay values are mostly recovery from the week-6 collapse, which fell inside several `own` rounds. **Parana decides, split by answer type** (ext-1; 24 decline and 26 ship answers; `runs/<id>/log.jsonl` joined with `data/worlds/ext-1/probes/change_labels.jsonl` by `scripts/extra_analyses.py`, `parana_split` in `results/extra_analyses.json`). B1 and V1 get 24/24 declines and 0/26 ships in both rounds. B3 gets 0/24 and 0/26. V4c-r gets 3/24 and 3/26 at `own` and 20/24 and 0/26 at `end`. V4c-move-r gets 19/24 and 0/26 at `end`. B4 and the other systems of Table C5 get at most 3/24 and 1/26. V3-r and V3-filter-r reach 7/24 and 1/26, and V2-r shuffled 5/24 and 3/26.

**Table C6. Post-hoc runs with the note rule and with corrections used ten times (decision O3; Sections 6.2 and 6.3). Top-1 % (95% range). vs B3 = paired difference on the same emails (range); bold = clear. "No ship" = "no ship" answers on the stream emails the model decides (ext-1 n=277, ext-seed2 n=241). Old skills = right/98 (ext-1) or right/89 (ext-seed2) in weeks 0 / 4 / 8. Source: `results/night2_facts.json`, built by `scripts/night2_facts.py` from `runs/<id>/scores.json` and `log.jsonl`. Predictions, committed before the runs: `docs/writeup/PREDICTIONS_NIGHT2.md`.**

| System | Run | Stream | vs B3 | Change own (n=600) | vs B3 | Weekly | "No ship" | Old skills |
|---|---|---|---|---|---|---|---|---|
| *ext-1 (stream n=331, weekly n=189)* | | | | | | | | |
| V4a, try 6b + note rule | `ext1-v4a-n6b-full` | 40.8 (35.6–46.2) | **−29.0** (−36.6 to −21.1) | 25.8 (22.5–29.5) | **−33.7** (−40.0 to −27.2) | 45.5 | 236 | 83 |
| V4a, try 8 + note rule (extra) | `ext1-v4a-t8-full` | 61.3 (56.2–66.5) | **−8.5** (−14.5 to −2.1) | 48.7 (44.8–52.7) | **−10.8** (−15.8 to −5.5) | 59.3 | 132 | 93 |
| V4b-r replay, corrections ×10 | `ext1-v4b-replay-s10-full` | 70.7 (65.9–75.2) | +0.9 (−2.4 to 4.5) | 57.2 (53.3–61.2) | −2.3 (−5.5 to 1.0) | 70.9 | 29 | 87 / 92 / 93 |
| V4c, try 6b + note rule + corrections ×10 | `ext1-v4c-n-s10-full` | 72.5 (67.4–77.3) | +2.7 (−1.8 to 7.6) | 58.8 (55.0–62.7) | −0.7 (−4.8 to 3.7) | 69.3 | 63 | 83 / 96 / 92 |
| *ext-seed2 (stream n=308, weekly n=214)* | | | | | | | | |
| V4a, try 6b + note rule | `seed2-v4a-n6b-full` | 41.6 (36.0–46.8) | **−35.1** (−43.2 to −26.9) | 23.5 (20.2–26.8) | **−36.3** (−42.3 to −30.0) | 37.4 | 210 | 76 |
| V4b-r replay, corrections ×10 | `seed2-v4b-replay-s10-full` | 76.0 (71.1–80.8) | −0.6 (−4.2 to 2.6) | 59.7 (55.8–63.3) | −0.2 (−2.5 to 2.3) | 64.5 | 28 | 78 / 80 / 83 |

"No ship" answers of the planned runs, for comparison: B3 0, V4a-r 19, V4b-r replay 10, V4c-r 15 on ext-1; B3 0, V4a-r 26, V4b-r replay 2 on ext-seed2. Other paired comparisons (stream, then change exams round `own`): on ext-1, the new V4c against V4c-r **+5.1** (0.6 to 9.7) and −1.3 (−5.2 to 2.3); against corrections ×10 alone +1.8 (−2.4 to 6.0) and +1.7 (−2.5 to 5.5); corrections ×10 against once +3.0 (−0.6 to 6.6) and −0.5 (−4.0 to 3.2); try 6b + rule against V4a-r **−23.6** (−30.8 to −16.3) and **−32.7** (−38.7 to −26.3); try 8 + rule against V4a-r −3.0 (−9.4 to 3.3) and **−9.8** (−14.8 to −4.7). On ext-seed2, corrections ×10 against once −0.6 (−3.9 to 2.6) and +0.7 (−1.7 to 3.0); try 6b + rule against V4a-r **−30.8** (−38.6 to −23.7) and **−33.2** (−38.8 to −27.2). Using corrections ten times raises the training examples over eight weeks from 831 to 3,450 (ext-1) and from 723 to 2,721 (ext-seed2); the new V4c trains on 2,670 against 585 for V4c-r. All six runs finished with no failed weekly training, and the memory guard stopped nothing (peak 4.66 GB; `docs/plans/night-23nov.md`).

### D. Predictions against results (from `docs/STATUS_EXT.md`, section 9)

| Prediction (`PREDICTIONS_EXT.md`) | Result | Hit? |
|---|---|---|
| V2-r 68.0 (65–70.5); not clear vs B3 (run finished before the commit; weaker) | 69.5; −0.3 (−1.5 to 0.6) | hit; hit |
| V3-r 65.0 (59–70); below B3, clear | 66.5; −3.3 | hit; hit |
| V4a-r 63.5 (57–69); below B3, clear | 64.4; −5.4 | hit; hit |
| V4a-filter-r 79.0 (73–85); above B3 clear; below B4 clear | 81.3; +11.5; −5.7 | hit; hit; hit |
| V3-filter-r 76.0 (70–82); above B3 clear | 75.8; +6.0 | hit; hit |
| V4b replay 68.0 (64–71); not clear vs B3 | 67.7; −2.1 (−3.6 to −0.6) clear | hit; **miss** |
| V4b no replay 68.0 (64–71); = replay within ±2 | **61.3**; 6.3 below replay | **miss**; **miss** |
| V4c-r 64.0 (58–70); below B3, clear | 67.4; −2.4 (−5.1 to 0.3) not clear | hit; **miss** |
| V4a-r below V2-r, clear (about −4.5) | −5.1 (−9.1 to −1.2) | hit |
| Retention: both V4b within 2 emails of week 0 | 87 / 87 / 87 for both | hit |
| Backward transfer within ±6 on every change | no: up to ±34 (Table C5) | **miss** |
| V2-r leaves line A on 3–8% | 1.4% (4/277) | **miss** |
| ext-seed2: B3 76.6, B4 86.7 exactly | 76.6, 86.7 | hit |
| ext-seed2: V4a-filter-r 83.0 (78–87); above B3 clear | 80.5; +3.9 (−0.6 to 8.4) | hit; **miss** |
| ext-seed2: V2-r not clear vs B3; V4c-r below, clear | −1.6 clear; −0.6 not clear | **miss**; **miss** |
| V2-r shuffled 65 (60–70); calc-best ≥ 85% | 65.6; 90.3% | hit; hit |
| Obey, same emails: try 5 26.9%, try 4 45% (35–56) | 26.9%, 51.3% | hit; hit |

Not in this table: the ext-seed2 V4b pair (replay and no replay). It was added on 22 Nov after the ext-1 result was known and has no line in `PREDICTIONS_EXT.md`; its result (+0.6, range −1.3 to 2.3, n=308) is reported in Section 6.3 only.

Totals: 21 of 23 points and 39 of 48 change-exam cells (ext-1; 41 of 48 at whole-point rounding) inside their ranges. 15 of 34 verdicts right, 16 wrong, 3 right in direction only. The full line-by-line list is in `docs/STATUS_EXT.md`, section 9.

### E. Night error analysis (`results/error_analysis.json`, n=343)

V2 misses 75: closed port 20, blocked customer 17, age limit 14, ballast 13, named-ship refusal 1, Parana 9, EU carbon 1. V4a-filter (extra) misses 26: 13 ballast, 9 Parana, 2 age limit, 1 named ship, 1 EU carbon. B4 misses 23, all from unwritten rules. Worked email examples (REQ-01482, REQ-01526, REQ-01639) are in `docs/writeup/sections/error_analysis.md`. The full control-test table with weekly scores, rule mistakes, and missed offers is in `docs/writeup/sections/control_test.md`.

### F. Reproducibility

**Code.** GitHub `AmmarIdriz7/argo`. The night run is on branch `night/2026-11-20` (results `7577a2e`, filter extras `355b674`). The brain2 tries, the extended data, and the ext run are on branch `a/ext-data` (predictions `666a7ad`, ext results `04d8efb`; the ext-seed2 V4b runs carry `138e279` and `75f2c97`, whose `src/` and `configs/` equal `90227c6` apart from the job file). The post-hoc runs of Table C6 are on branch `d/overnight-3b` (`scripts/night2.sh`); their `scores.json` carry `a0ff704` or `a2402e5`, which differ only in the predictions and check result files, not in `src/` or `configs/`. `[[TEAM: final commit hash for the submitted results.]]` Each `scores.json` stores `git_commit`, `config_hash`, and `data_version`.

**Environment.** Python 3.11, Apple-silicon Mac with 16 GB of memory, MLX, `mlx-community/Qwen2.5-3B-Instruct-4bit` (qwen-research licence), offline from the local cache. Every model job runs under `scripts/guard.py`, which kills a job above 8 GB. The ext queue ran 24 jobs in 6 h 2 min with a peak of 4.75 GB and no kills (`runs/ext/queue.log`, `runs/ext-guard.log`).

**Seeds.** Global seed 20261120, bootstrap seed 1 (2,000 resamples), replay seed 2. World seeds: ext-1 20261201, ext-seed2 20261202.

**Commands.**
```bash
make setup && make check            # environment, lint and tests
make night                          # every job in configs/jobs.yaml + report (Paul's v1)
.venv/bin/python sim-ext/generate_course.py --out data/worlds/ext-1 --seed 20261201 --parana-boost 30 --change-exams 50 --silent-scrubber
.venv/bin/python sim-ext/generate_course.py --out data/worlds/ext-seed2 --seed 20261202 --parana-boost 30 --change-exams 50 --silent-scrubber
PYTHONPATH=src .venv/bin/python scripts/queue.py --jobs configs/jobs_ext.yaml --log runs/ext/queue.log
PYTHONPATH=src .venv/bin/python -m argo.eval.report                          # results/table.md
PYTHONPATH=src .venv/bin/python -m argo.eval.metrics --compare runs/<a> runs/<b>   # paired bootstrap
PYTHONPATH=src .venv/bin/python scripts/paper_figures.py --world all        # results/paper/
PYTHONPATH=src .venv/bin/python scripts/control_test.py                     # results/control_test.json
PYTHONPATH=src .venv/bin/python scripts/error_analysis.py --runs runs/ext1-v2r-full runs/ext1-v4a-r-full runs/ext1-v4a-filter-r-full runs/ext1-b4-full --out results/error_analysis_ext1.json
```
