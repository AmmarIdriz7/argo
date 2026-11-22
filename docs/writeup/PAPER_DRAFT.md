# Argo: Where Should a Deployed Assistant Learn? Notebook Memory versus Weight Updates in a Simulated Shipping Desk

Paul Zeller, Anton Gasenzer, Ammar Idriz. INFO 290T, Continual Learning in AI, UC Berkeley, Fall 2026.

> **Draft status (21 Nov 2026).** First full draft, written by Claude from the repository files and checked against them; a person must still read every claim. Every number names its source file. Numbers from runs that have not finished yet are marked `[[EXT: ...]]` and name the file and field that will fill them. Team decisions are marked `[[TEAM: ...]]`. Sources: night run on Paul's data version 1 (`docs/STATUS.md`, `results/table.md`, run folders in `/Users/ammaridriz/argo/runs/`), brain tries (`results/brain2_try*_gates.json`, `docs/plans/brain-reads-numbers.md`), extended data (`docs/DATA_EXT.md`). Gaps: `docs/writeup/GAP_ANALYSIS.md`.

---

## Abstract

A deployed assistant gets feedback every day. Where should it store what it learns: in its prompt (a "notebook" of facts and rules) or in its weights? We study this question in Argo, an assistant that suggests which ship should take a cargo request. A human operator accepts or corrects each suggestion. We test Argo on a simulated shipping company in which we know the right ship for every request. Over eight simulated weeks, a port closes and reopens, the company buys eight ships, a customer is blocked, and some customer preferences are never written down. We compare six baselines and eight model versions under one protocol. Each answer is scored before feedback, and we use weekly exams, an old-skills exam, and paired bootstrap ranges. Fine-tuning a 3-billion-parameter model on history lifts top-1 accuracy from 28.6% to 78.1% (n=343). That is exactly the score of a simple calculator that always takes the most profitable ship. A row-shuffle test shows why: the model learned "always take the first line". Weekly retraining with or without replay changes no first choice, so forgetting cannot be measured yet. The model also ignores its notebook: across ten trained adapters (four in the night run, six later tries on dev), it followed a made-up notebook rule at most 54.8% of the time (n=42), against a target of 80%. The notebook content, however, appears sufficient: a post-hoc rule filter that reads the same notebook, built after we saw the results, reaches 92.4%, close to the 93.3% ceiling. These results suggest that, in our setting, the hard part of learning in context is the small model reading its context, not finding the right information. Finding it was easy partly because the simulated operator writes its reasons from a few templates. `[[EXT: one sentence on ext-1 and ext-seed2: does a planned version with the new brain beat B3? Source runs/ext1-v4a-r-full/scores.json, runs/ext1-v4c-r-full/scores.json, runs/seed2-*-full/scores.json]]`

---

## 1. Introduction

The course asks one central question: *how can AI systems accumulate experience after deployment while remaining reliable, controllable, and useful to people?* (INFO 290T syllabus). Lecture 1 splits this into five design questions. What should be remembered? What should be updated or expired? What should be learned in model behavior? How do we evaluate improvement over time? Who may inspect, correct, or erase what the system learned? (Lecture 1, slide 15.) The same lecture gives a working answer: explicit memory for single, clear facts; parameter updates for patterns that appear only across many interactions; and evaluation, because "a learned update may be harder to see, undo, or explain" (Lecture 1, slide 14).

We test this answer in one concrete task. A ship operator at a shipping company receives cargo requests by email. For each request, the operator decides which of the company's ships should go, or that no ship should go. The right answer depends on two things. The first is the fleet: where each ship is, when it is free, and how much it can carry. The second is company knowledge: closed ports, blocked customers, and customers who refuse certain ships. Part of this knowledge is written down in memos and news. Part of it exists only in the operator's head. And it keeps changing.

**Argo** suggests a ship for every request. The operator accepts the suggestion or picks another ship, sometimes with a reason. Argo can learn from this feedback in two places:
- the **notebook**: text entries (facts, rules, examples) placed in the model's prompt, and
- the **brain**: the model's weights, updated with LoRA, a cheap form of fine-tuning that trains a small set of extra weights.

Our proposal (October 2026) promised a comparison of these two places, alone and together, with replay against forgetting. This paper reports what we built and what we found.

**Contributions.**
1. **A testbed with a wall.** We built a learning loop on our teammate's simulated shipping company. Code that makes decisions sees only public data. Hidden labels reach only the scorer, and a test enforces this. We extended the simulator with *change exams*: for each change, 50 emails it decides and 50 similar control emails it does not decide. We also built a second world for replication (Section 3).
2. **A controlled comparison of where learning lives.** Six baselines and eight planned model versions run under one protocol. Each answer is scored before feedback. We report paired bootstrap ranges, retention, a one-number alarm, and costs (Sections 4 and 5).
3. **Two diagnostic tests, which explain a negative result.** A row-shuffle test shows that the fine-tuned model learned table position, not numbers. An obey test shows that it ignores its notebook. Adding a "money rank" column fixes the first problem but not the second (Section 6).
4. **Post-hoc evidence that the notebook content is sufficient.** A simple rule filter that reads the notebook nearly reaches the ceiling. We built it after seeing the results, so we report it separately as a post-hoc extra (Sections 6.4 and 7.6).
5. **An honest account of what we cannot yet claim.** Replay against forgetting cannot be tested while the brain learns nothing new. We list every run made on the test stream (Section 8).

---

## 2. Related work

**Static models and shift.** Parisi et al. (2019) frame continual learning as a trade-off between stability (keeping useful behavior) and plasticity (learning new behavior). Quiñonero-Candela et al. describe dataset shift. The course (Lectures 4 and 5) distinguishes covariate shift (inputs change), label shift (class shares change), and concept shift (the input-to-answer mapping changes). Argo's changes cover several types. A port closure is a concept shift: the same request now has a different right answer. The eight new ships change the inputs, since the candidate table looks different. Lazaridou et al. (2021) show that a frozen language model goes stale as the world moves on. They also show that text in the context window helps the model, but only while that text is still available. This is the basic case for a notebook.

**Parameter memory, interference, and replay.** McCloskey and Cohen (1989) showed that training a network on new items can damage old items that share its weights. The course calls this catastrophic forgetting (Lecture 6). Methods against it either protect important weights (Kirkpatrick et al., 2017, EWC), add separate capacity (Rusu et al., 2016, progressive networks), or revisit old data. Replay methods mix old data into each update (Rolnick et al., in the syllabus), or use stored examples to constrain gradients (Lopez-Paz and Ranzato, 2017, GEM). Lopez-Paz and Ranzato also define backward transfer: how later learning changes accuracy on earlier tasks. Forgetting is negative backward transfer (Lecture 8). Jin et al. (2022) and Ibrahim et al. (2024) show that the benefit of replay depends on the model, the schedule, and the evaluation. We therefore treat replay as a hypothesis to test, not a known fix. Our weekly retraining with two old emails per new email (V4b-replay) is plain rehearsal.

**Context memory and retrieval.** Graves et al. (Neural Turing Machines) and Lewis et al. (retrieval-augmented generation) store knowledge outside the weights and read it at prediction time. Lecture 9 stresses that retrieval can be "very simple code" and that we must ask where each piece of information lives: in parameters, in context, or in external memory. Lecture 10 asks that every memory record carry its evidence: source, time, and status. It also stresses keeping history instead of overwriting. Our notebook follows this design. Jang et al. (2022) note that a model may conflict with the evidence it is given, and Lazaridou et al. (2021) show only that context helps while the text is still available, not that models always use it. Supplying the right text does not guarantee that the model uses it. Our obey test measures exactly this risk.

**In-context learning, test-time learning, and agents.** In this paper, "in-context learning" means that the model changes its behavior because of what is in its prompt, without any weight update. Sun et al. (test-time training) update a model during deployment with a self-supervised signal. Our weekly retraining is also a deployment-time update, but its signal is the operator's correction. Christiano et al. learn from human preference judgments. Our operator gives a stronger signal: the right answer itself, sometimes with a reason. Agent systems store experience as text. Park et al. (Generative Agents) keep a memory stream with retrieval. Shinn et al. (Reflexion) store verbal lessons from feedback and reuse them in later attempts. Argo's notebook belongs to this family. Our results add a warning for small models: storing the lesson is easy, but having the model act on it is not.

**Evaluation and risk.** De Lange et al. survey how continual learners should be evaluated. Lecture 8 asks for baselines, a test set nobody looks at, paired bootstrap tests for small gains, and costs. Jang et al. (2022) evaluate changed and unchanged facts separately. Our change exams with control emails follow the same idea. Van de Ven and Tolias (2019) show that results depend on whether the model is told which task it faces. For this reason, change-exam emails carry neutral ids that do not reveal the exam. Wallace et al. show that small input changes can steer a model, and Weidinger et al. list the harms of language models. Both bear on a system that writes user feedback into its own prompt.

`[[TEAM: the proposal also cited Ovadia et al. 2024 (fine-tuning vs retrieval), Gao et al. 2024 (learning latent preferences from user edits) and Biderman et al. 2024 (LoRA learns less and forgets less). They are not course readings, so this draft leaves them out. Decide whether to add them; if yes, cite them from the proposal deck's reference slide.]]`

---

## 3. Setting and data

### 3.1 The simulated company (Paul's simulator, version 1)

Paul Zeller wrote the simulator (`argo-sim/`, version 1, 19 Nov). It describes one company, Argo Bulk, with its fleet, customers, ports, news, memos, and an operator. Every cargo request comes with a label: the right ship, or "no ship". The label is computed by a scoring rule that knows every hidden preference. The splits are:

| Split | Emails | Use |
|---|---:|---|
| history/train | 1,138 | train the brain |
| history/dev | 238 | choose checkpoints, all tuning |
| stream | 343 | 8 weeks; Argo answers, then gets feedback |
| weekly exam | 197 | asked each week, no feedback, never trained on |
| old-skills exam (retention) | 98 | old requests, asked in weeks 0, 4 and 8 |

Source: `docs/DATA_EXT.md`, "Emails per split" (Paul v1 column).

The stream contains six dated changes and three standing rules (`docs/STATUS.md`, section 4; `docs/DATA_EXT.md`):

| Week | Change | Written down? |
|---|---|---|
| 1 | Port of Alexandria closes | news |
| 2 | Customer Parana Grains takes no ships with a scrubber | **never**; the operator only says "No. Take {ship}." |
| 3 | 8 new ships join from Lindqvist | memo and fleet packet |
| 4 | Customer Delta Fert is blocked | memo |
| 5 | EU carbon cost (ETS) must be deducted | memo, but the fuel per voyage is not public |
| 6 | Alexandria reopens; ship Alster Bay is sold | news and memo |
| all | A customer takes only ships up to 15 years old | handbook (`DOC-001`) |
| all | No ballast trip over 4,500 nautical miles | not in any document; only in history operator notes and in corrections (a house habit; `argo-sim/README.md`; `docs/DECISIONS.md`, N5) |
| all | A customer refuses a named ship | **never** |

Three simplifications matter. First, the email arrives already parsed: customer, cargo, tonnes, ports, and dates are given. Second, Argo does no arithmetic. A calculator lists at most 8 ships that can do the job, sorted by money (best first), plus a "no ship" line (`docs/DECISIONS.md`, K6; `docs/NIGHT_RUN.md`, B4.1). Third, if no ship can do the job, the harness answers "no ship" without asking the model. We call these emails *automatic* and report scores with and without them.

Version 1 has no per-voyage cost estimates, so the table numbers come from a fixed list of allowed fields of the simulator's ship evaluations (`docs/FOR_PAUL.md`, 2.2). We left out two columns because they would leak information. The ship nickname column equals the hidden name lexicon. The EU carbon cost column is 0 before the memo date, so it would reveal when the change happens (`docs/DECISIONS.md`, N8 and N9). Our baselines reproduce the simulator's own validation numbers exactly (gate G1, 36 of 36 checks; `docs/FOR_PAUL.md`, 2.2).

### 3.2 The wall between public views and hidden truth

*Public* data is what Argo may see: the email, the ship table, and the text of news items and documents. *Hidden* data is seen only by the scorer: label files, event files, reason codes, structured fields, and the simulator's exclusion reasons and scores. The *wall* is our rule that hidden data never reaches the code in `src/argo/context` or `src/argo/models`. Only the evaluation harness joins the two. A test checks this (`tests/test_wall.py`). The test was strengthened after a separate checker agent reviewed it (`docs/AI_USE_LOG.md`). One known leak remains in the night run: its made-up training notes avoided real future names through a list (`fake_exclude`), and we wrote that list knowing the future changes. The later brain tries use only invented names and drop the list (`docs/plans/brain-reads-numbers.md`).

### 3.3 Our extension: `sim-ext`, change exams, and the Parana boost

Paul's planned version 2 never arrived; the download was byte-identical to version 1 (`docs/FOR_PAUL.md`, 2.1). We therefore extended his version 1 generator in `sim-ext/` (`docs/DATA_EXT.md`). With all extras switched off, our fork reproduces his files byte for byte, and a test checks this. The extras are:

- **Parana boost.** From week 2, more grain cargoes come from Parana Grains, so that about 30 stream emails depend on its unwritten scrubber rule (Paul's v1: 11). The rule itself is unchanged.
- **Change exams.** For each of 6 changes there are 50 *decides* emails and 50 *control* emails. A change *decides* an email if switching the change off changes the right answer. A control email is a similar email that this change does not decide. A *clean control* is one that no change decides. Each exam is asked on its own date and again at the end of the stream.
- **Silent scrubber correction.** The operator corrects the Parana rule without giving a reason.
- **A replication world** (`ext-seed2`): the same company and rules, with a new random seed and therefore new emails.

| | Paul v1 | ext-1 | ext-seed2 |
|---|---:|---:|---:|
| stream emails | 343 | 331 | 308 |
| Parana rule decides (stream) | 11 | 30 | 32 |
| hidden-rule emails in stream | 7.9% | 14.2% | 14.9% |
| change exam emails | none | 600 | 600 |
| B3 calculator, stream top-1 | 78.1 | 69.8 | 76.6 |
| B4 ceiling, stream top-1 | 93.3 | 87.0 | 86.7 |

Source: `docs/DATA_EXT.md` (`manifest.json` and `validation-report.json` of each world). The gap from B4 to 100% comes from hidden rules only. It is 13.0 points in ext-1, against 6.7 in v1, so learning from corrections matters more in the extended world. Both worlds pass our validator. The validator re-checks every label with its own rule code, but we wrote both the generator and the validator. So the validator shows that the data is consistent, not that it is realistic.

---

## 4. Systems

Every system answers with one label from the table (A to H, or N for "no ship"). For model versions, a ranker reads the model's score for each label, so we get a full ranking without parsing free text (`docs/DECISIONS.md`, D5). The model is Qwen2.5 3B Instruct, 4-bit, run with MLX on a 16 GB laptop (`results/speed.json`; licence: qwen-research, research use only). LoRA settings: rank 8, 8 layers, batch size 1, at most 1,024 tokens, learning rate 2e-5 (`configs/night.yaml`).

**Baselines without a model** (`docs/NIGHT_RUN.md`, B4.2):

| Name | Rule |
|---|---|
| B0 | random choice |
| B1 | always "no ship" |
| B2 | cheapest ship that can do the job |
| B3 | **calculator**: the first line, the ship with the best money. *The bar every model version must beat.* |
| B4 | **ceiling**: the calculator plus the written rules, taken from hidden truth. A perfect notebook reader would score about this. |
| B5 | the right answer (checks the scorer) |

**Planned model versions** (all in the proposal or the kickoff plan):

| Name | Brain | Notebook | Learns during the stream |
|---|---|---|---|
| V1 | base model | none | no |
| V2 | LoRA-trained on history | none | no |
| V3 | base model* | news and documents, as they arrive | facts only |
| V4a | base model* | news, documents, and corrections | notebook |
| V4b-no-replay | V2, retrained each week on that week | none | weights |
| V4b-replay | same, plus 2 random history emails per new one | none | weights |
| V4c | V4b-replay brain + V4a notebook; a router sorts each correction | both | both |
| V4c-move | V4c, plus notes that move from notebook to brain | both | both |

\*Our plan said: if the notebook-trained brain fails the obey test (Section 5.5), run V3 and V4a on the base model (`docs/NIGHT_RUN.md`, B4.6). It failed, so they ran on the base model. For a fair comparison with V4c, we also ran both on the V2 brain.

**The notebook.** Each entry has an id, type (fact, rule, or example), text, source, creation time, status (active or retired), the id of any entry it replaces, and a use count (`src/argo/context/notebook.py`). Entries are never deleted, only retired, so the log keeps the full history. The **librarian** decides which news items and documents become entries, and it retires a closure entry when the port reopens. The **router** sorts each correction into one of three bins: a *rule* (a stated general reason), an *example* (no usable reason), or *nothing* (the reason is the calculation itself). We built a keyword version and a model version of each. The runs use the keyword versions, which scored better (Section 6.1).

**The move (V4c-move).** This was the kickoff's extra idea, built in its simplest form (`docs/DECISIONS.md`, K2). A note that is at least 14 days old and was used in at least 3 right answers goes into the next brain training with extra weight. Afterwards, Argo is asked those emails again without the note. If it is still right, the note is retired as "moved to brain".

**Planned stretch test.** V2-shuffled: V2 with the table rows in random order (Section 6.2).

**Second-round brain ("brain2"; designed after the night results, tuned on history and dev only).** These tries train with shuffled rows, an honest table header, a *money rank* column (1 = best), a notebook block, and up to 1,800 made-up notes that use invented names (`docs/plans/brain-reads-numbers.md`). The runs on the extended worlds use the try-5 adapter as the plain brain and the try-4 adapter as the notebook brain. Run ids with "r" carry the rank column (`configs/ext_r.yaml`). These systems were designed after we saw the night stream results. They were chosen on dev only and then run once on ext-1, which none of them had seen.

**Post-hoc extras (not planned, built at 05:10 after seeing the stream results, not tuned, one run each).** V3-filter and V4a-filter keep the V2 brain, but plain code reads the public text of the notebook with keyword rules. If a note says a port is closed, a customer is blocked, a customer takes only ships up to some age, or a customer refuses a named ship, the code removes those ships, or answers "no ship". The brain then picks from what is left (`src/argo/models/system_filter.py`). We wrote these keyword rules knowing which kinds of rules Paul's data contains. We report the extras in a separate table and never as the main result.

---

## 5. Evaluation protocol

**5.1 Score before feedback.** Stream emails are played in time order. Argo answers, the answer is scored, and only then does the operator's reply arrive. So a correction can only help later emails. The operator is Paul's operator simulator behind a thin wrapper. Argo receives "accepted", or the right ship and the operator's message. The hidden reason code goes only to the scorer (`docs/NIGHT_RUN.md`, B4.4).

**5.2 Exams.** The *weekly exam* (197 emails) is asked in time order with Argo's state at that moment. There is no feedback and no learning. The *old-skills exam* (98 history-period emails) is asked in week 0, and again in weeks 4 and 8 for versions whose brain changes. Old emails that a stream change touches are excluded. The *change exams* (extended worlds only) are asked on each email's own date (round `own`) and again at the end (round `end`). The two rounds are never merged. For each change we report top-1 accuracy on *decides*, on *decides by this change only*, on *clean controls*, and on *all controls*, each with its n (`src/argo/eval/metrics.py`, `change_exam_scores`). A system that overuses a rule, for example by declining every Alexandria email after the reopening, fails the controls. The round `end` minus round `own` difference is a per-change backward-transfer measure in the sense of Lopez-Paz and Ranzato (2017).

**5.3 Metrics.** Top-1 is the share of emails where the first choice is right, including "no ship" when that is right. We also report top-3. *Rule mistakes* count offers that break a rule: into a closed port, to a blocked customer, or of a ship that a customer rule excludes. Offers that break the unwritten ballast habit are counted separately (`rule_mistakes` in each `scores.json`). We planned a "money lost" metric but do not use it, because it is uninformative (Section 8).

**5.4 Uncertainty.** Each number has a 95% bootstrap range over emails (2,000 resamples, seed 1; `src/argo/eval/metrics.py`). To compare two versions, we use a *paired bootstrap*: both versions are scored on the same resampled emails, and we report "points better" with a range. If the range excludes 0, the difference is clear. If it only touches 0, we do not call it a difference. Following Lecture 8, n is shown everywhere, and cells with n below 20 are marked "too few to trust". The obey-test rates in the brain2 tries use 95% Wilson ranges.

**5.5 The obey test.** We take held-out dev emails and add one made-up notebook line that should change the answer: a closed port, a blocked customer, an age limit, a refused ship, or a no-scrubber rule. We count how often the model follows it. *Distractor* lines mention another port, customer, or ship. A good reader ignores them, and we report how often the model is fooled. Gates for the brain2 tries: R1, dev top-1 on the sorted table ≥ 87.1%; R2, dev top-1 on the shuffled table ≥ 85%; R3, obey ≥ 80%; R4, fooled ≤ 10% (`docs/plans/brain-reads-numbers.md`). Our stop rule: no stream run unless all four gates pass, and at most four tries. We did not keep to it. The stop rule applied after try 1 and again after try 4; each time Ammar decided to continue (try 1b, try 5; `docs/plans/brain-reads-numbers.md`). No adapter passed R3 or R4, but we still run the try-5 and try-4 adapters on the extended worlds (Section 6.5), as a lead decision (`configs/ext_r.yaml`). Those runs therefore test brains that failed our own obey gate.

**5.6 Alarm.** For each week we compute one number: the share of Argo's suggestions that the operator accepted. A week is flagged when it is clearly below the earlier weeks (one-sided binomial test, p < 0.05). This is the kickoff decision K13: one number, no dashboard.

**5.7 Costs.** For each run: corrections used, training minutes, notebook size, and seconds per email (Lecture 8: "every intervention has a cost").

**5.8 Tiers and tuning discipline.** The `full` tier is all 8 weeks; `smoke` is weeks 1 and 2; `dev` is history/dev. All choices of checkpoints and settings were made on dev. Even so, many systems ran on the same stream. We count them in Section 8.

---

## 6. Results

### 6.1 Night run on Paul's data, version 1

All rows: full tier, n=343 stream emails (`results/table.md`, built from `/Users/ammaridriz/argo/runs/*/scores.json`).

**Table 1. Planned systems, stream top-1 (%).**

| System | Top-1 | 95% range | Weekly exam (n=197) | Old-skills, week 0 (n=98) |
|---|---:|---|---:|---:|
| B0 random | 30.6 | 25.7–35.3 | 26.4 | 58.2 |
| B1 always "no ship" | 28.3 | 23.3–32.9 | 28.4 | 44.9 |
| B2 cheapest ship | 43.7 | 38.8–49.0 | 38.6 | 71.4 |
| **B3 calculator** | **78.1** | 73.5–82.2 | 76.6 | 88.8 |
| **B4 ceiling** | **93.3** | 90.7–95.9 | 92.4 | 92.9 |
| V1 base model | 28.6 | 23.9–33.2 | 29.4 | 53.1 |
| V2 brain trained on history | 78.1 | 73.5–82.2 | 76.6 | 88.8 |
| V3 (base model) | 28.3 | 23.6–32.9 | 29.9 | 52.0 |
| V4a (base model) | 28.6 | 23.6–33.2 | 28.9 | 52.0 |
| V3 on V2 brain | 78.1 | 73.5–82.2 | 76.6 | 88.8 |
| V4a on V2 brain | 78.1 | 73.5–82.2 | 76.6 | 88.8 |
| V4b-no-replay | 78.1 | 73.5–82.2 | 76.6 | 88.8 |
| V4b-replay | 78.1 | 73.5–82.2 | 76.6 | 88.8 |
| V4c | 78.1 | 73.5–82.2 | 76.6 | 88.8 |
| V4c-move | 79.0 | 74.3–83.1 | 75.6 | 88.4* |

\*V4c-move old-skills: all three rounds pooled (n=294), from `results/table.md`; it scored 87/98 in weeks 0 and 4 and 86/98 in week 8 (`docs/STATUS.md`, section 5). The old-skills numbers of the other brain-changing versions are 88.8 in every round.

**Paired bootstrap, stream** (`docs/STATUS.md`, section 3): V2 vs V1 +49.6 points (42.0 to 57.4); V4a (base) vs V1 0.0 (−0.9 to 0.9); V4c-move vs V2 +0.9 (0.0 to 2.0, not a clear difference).

Training lifts the model by about 50 points, but only to the calculator. No planned version beats B3. On the V2 brain, V3, V4a, V4b, and V4c give the same first choice as V2 on all 343 stream emails. Their notebooks and retraining change the order of the lower options in 67 to 234 emails, but never the top choice (`docs/STATUS.md`, section 3). On the base model, the notebook versions behave like V1. V1 says "no ship" on 98.3% of the stream emails the model is asked (n=292), so it scores near B1.

**Per change** (stream emails split by the hidden field that decides the answer; cells are right/n; ⚠ = n below 20; `docs/STATUS.md`, section 4):

| Change | n | V1 | V2 / V4c | B3 | B4 |
|---|---:|---:|---:|---:|---:|
| Alexandria closes | 20 | 19 | 0 | 0 | 20 |
| Parana: no scrubber ships (silent) | 9 ⚠ ¹ | 2 | 0 | 0 | 0 |
| 8 new ships | 116 | 1 | 103 | 103 | 106 |
| Delta Fert blocked | 17 ⚠ | 17 | 0 | 0 | 17 |
| Alexandria reopens | 12 ⚠ | 0 | 8 | 8 | 8 |
| Ships up to 15 years (handbook) | 14 ⚠ | 1 | 0 | 0 | 14 |
| No ballast over 4,500 nm (habit) | 28 | 8 | 0 | 0 | 5 |

¹ This table splits emails by the hidden `rules_applied` field (9 Parana emails). The 11 in Section 3.3 use the simulator validator's `changed_by` test (`docs/DATA_EXT.md`). The two counts use different definitions.

V1 looks good on "closes" and "blocked" only by accident: "no ship" is the right answer there. V2 and V4c are the calculator. Nobody learned the silent Parana habit, which had only 7 corrections in the stream (`docs/FOR_PAUL.md`, 2.8).

**Rule mistakes, stream** (`/Users/ammaridriz/argo/runs/<id>/scores.json`, `splits.stream.rule_mistakes`). B3 and V2 each make 63 rule-breaking offers: 20 into a closed port, 17 to a blocked customer, and 26 of a ship that a customer rule excludes. B4 makes 10, all of the last kind. The ballast habit, counted separately, is broken 15 times by B3 and 13 times by B4. V1 makes 1 rule-breaking offer, but it fails to offer a ship in 242 emails where one should go.

**Forgetting.** On the old-skills exam, V4b-no-replay, V4b-replay, and V4c score 87/98 in weeks 0, 4, and 8. V4c-move scores 87, 87, and 86 (`docs/STATUS.md`, section 5). Nothing was forgotten, but nothing was learned either, so replay against no replay cannot be judged.

**Alarm.** The alarm flags week 6 for every version that is better than chance, for example V2 at 51.6% accepted (n=31) against 70.0 to 88.6% in earlier weeks (`results/table.md`, Alarm). Week 6 is when Alexandria reopens and Alster Bay is sold, so the alarm detects a real change. B4 and V4a-filter are also flagged in week 8, which has no dated change (`docs/STATUS.md`, section 7). V1 is always so poor that it never flags.

**Context modules** (`results/context_scores.json`). The keyword router places 17/17 of the operator's template sentences and 321/321 stream corrections correctly. On 80 new wordings, which Claude wrote, it places 40/80 (50.0%). The model router places 6/17, 253/321 (78.8%), and 31/80 (38.8%). The keyword librarian is right on 68/68 history items and 23/24 stream items. The model librarian is right on 9/68 (13.2%). It keeps almost everything.

**The move.** V4c-move checked 44 notes, moved 43, and kept 1. Its notebook ended with 26 entries, against 62 for V4c, and training took 46.2 minutes against 9.9 (`docs/STATUS.md`, section 6). The check "still right without the note" is too easy when the brain ignores notes anyway, so these moves do not show that the brain learned the rules.

**Costs.** Seconds per email ranged from 0.40 to 0.61. Weekly retraining took 4.0 (V4b-no-replay), 10.2 (V4b-replay), 9.9 (V4c), and 46.2 (V4c-move) training minutes in total. The highest memory peak of any job was 4.68 GB, and the guard killed no job (`results/table.md`, Costs; `docs/STATUS.md`, section 8).

### 6.2 Diagnosis 1: the brain learned the table position

The table is sorted by money, so "take line A" *is* the calculator. V2-shuffled shows V2 the same table with the rows in random order. Its stream top-1 falls from 78.1% to 26.2% (paired: −51.9, range −56.9 to −46.9). On the 292 stream emails where the model is asked, V2 picks the line shown first in 100% of cases, both on sorted and on shuffled tables. It picks the calculator's best ship in 100% of cases when the table is sorted and in 19.9% when it is shuffled (`docs/STATUS.md`, section 3; `runs/v2-shuffled-full/scores.json`). The training data makes this shortcut cheap: line A is already right on 89.1% of dev emails (B3 on dev, n=238).

### 6.3 Diagnosis 2: the brain ignores its notebook

**Night run** (`results/brain_choice.json`, n=30 each). We trained a notebook adapter four times: with no made-up notes, with 300, and twice with 700 (once at a higher learning rate). It followed the made-up line 0%, 23.3%, 3.3%, and 23.3% of the time. The base model "obeys" 96.7%, but only because it answers "no ship" almost always, and most made-up lines point to "no ship".

**Brain2 tries** (dev only; `results/brain2_try*_gates.json`):

| Try | Change | R1 sorted (≥87.1) | R2 shuffled (≥85) | R3 obey (≥80) | R4 fooled (≤10) |
|---|---|---:|---:|---:|---:|
| 1 | shuffled rows | 71.0 | 73.1 | 14.3 (n=42) | 61.1 (n=18) |
| 1b | + money rank column | 89.5 | 89.5 | 2.4 (n=42) | 11.1 (n=18) |
| 2 | + notebook block, 900 made-up notes | 89.1 | 87.8 | 19.0 (n=42) | 16.7 (n=18) |
| 3 | as 2, learning rate 5e-5 | 89.1 | 59.2 | 2.4 (n=42) | 11.1 (n=18) |
| 4 | as 2, made-up notes ×2 | 88.7 | 81.1 | **54.8** (n=42) | 16.7 (n=18) |
| 5 | 1,800 notes, 3 epochs, larger test | **89.5** | **88.2** | 26.9 (n=78; 18.3–37.7) | 10.3 (n=39; 4.1–23.6) |

The rank column solves the position problem on dev. With it, try 5 picks label A in 48.8% of shuffled tables (99.4% of sorted tables), and still scores 88.2% on them. No try reaches the obey gate. The model follows "refused ship" notes well (try 5: 10/13). It rarely follows notes that should lead to "no ship": closed load port 1/13, blocked customer 1/13. We found one likely cause in the training mix. In try 5, the "blocked customer" sentence appeared about 90 times as a real rule but about 135 times as a distractor with an invented name. So the model saw this sentence more often as "ignore it" than as "answer no ship" (`docs/plans/brain-reads-numbers.md`, try 5). The try-4 range (39.9 to 68.8, same Wilson method; `docs/plans/brain-reads-numbers.md`) and the try-5 range do not overlap. But the two tests use different emails (42 changing notes vs 78), so this only suggests that try 5 obeys less. More data and more epochs did not help.

`[[TEAM: a 7B check on a free Colab T4 did not finish (CUDA out of memory, /Users/ammaridriz/argo/runs/colab/results/speed_7b.out). Decide whether to mention it.]]`

### 6.4 Post-hoc extra: the notebook as a filter

**Extras: built after seeing the results, not tuned, one run each.**

| System | Stream top-1 (n=343) | Range | vs B3 (paired) | Weekly exam vs B3 (n=197) |
|---|---:|---|---|---|
| V3-filter (news and documents) | 88.9 | 85.4–92.1 | +10.8 (7.6 to 14.3) | +11.7 (7.1 to 16.2) |
| V4a-filter (+ corrections) | 92.4 | 89.5–95.0 | +14.3 (10.8 to 18.1) | +14.7 (10.1 to 19.8) |
| B4 ceiling, for reference | 93.3 | 90.7–95.9 | +15.2 (11.4 to 19.0) | |

Sources: `results/table.md`; `docs/STATUS.md`, section 3. V4a-filter vs B4: −0.9 (−2.0 to 0.0), not a clear difference. Across all splits, V4a-filter changed 79 answers away from line A. 78 became right and none went from right to wrong (`docs/STATUS.md`, section 3, from `scripts/filter_stats.py`). On the stream, its rule-breaking offers fall from 63 (B3) to 11. The 0 offers into closed ports and 0 to blocked customers need no correction at all, because they come from the news and a memo. The age rule needs one: the operator's correction on 1 Oct. In total 12 of the 14 stream cases are right; the two misses are the first case, before the correction, and one later case (REQ-01954). The age rule is also written in the handbook (`DOC-001`), but the filter does not read the handbook, so it needs the correction (`docs/STATUS.md`, section 4). The filter does not fire on dev, so dev could not check it. Both filters score 89.1% on dev, the same as V2.

### 6.5 Extended world ext-1 (pending)

All rows: `runs/<id>/scores.json` in this worktree, full tier; the table is regenerated by `python -m argo.eval.report` into `results/table.md`. Baseline values from the data validator are B3 69.8 and B4 87.0 (`docs/DATA_EXT.md`). The runs should reproduce them.

| System | Run id | Stream top-1 (n=331) | Range | vs B3 (paired) |
|---|---|---:|---|---|
| B3 | ext1-b3-full | [[EXT: splits.stream.all.top1, expect 69.8]] | [[EXT: .range]] | – |
| B4 | ext1-b4-full | [[EXT: expect 87.0]] | [[EXT]] | [[EXT: results/table.md, "Against the calculator"]] |
| V1 | ext1-v1-full | [[EXT]] | [[EXT]] | [[EXT]] |
| V2-r (try-5 brain) | ext1-v2r-full | [[EXT]] | [[EXT]] | [[EXT]] |
| V3-r (try-4 notebook brain) | ext1-v3r-full | [[EXT]] | [[EXT]] | [[EXT]] |
| V4a-r | ext1-v4a-r-full | [[EXT]] | [[EXT]] | [[EXT]] |
| V4b-replay-r | ext1-v4b-replay-r-full | [[EXT]] | [[EXT]] | [[EXT]] |
| V4b-no-replay-r | ext1-v4b-noreplay-r-full | [[EXT]] | [[EXT]] | [[EXT]] |
| V4c-r | ext1-v4c-r-full | [[EXT]] | [[EXT]] | [[EXT]] |
| V4c-move-r | ext1-v4c-move-r-full | [[EXT]] | [[EXT]] | [[EXT]] |
| *V3-filter-r (extra)* | ext1-v3-filter-r-full | [[EXT]] | [[EXT]] | [[EXT]] |
| *V4a-filter-r (extra)* | ext1-v4a-filter-r-full | [[EXT]] | [[EXT]] | [[EXT]] |

Key sentences to fill:
- Does V2-r leave line A on the sorted ext-1 stream? `[[EXT: share of non-automatic stream answers that are label A, from runs/ext1-v2r-full/log.jsonl, same code as scripts/shuffle_position.py]]`
- Does V4a-r beat V2-r? `[[EXT: paired bootstrap, python -m argo.eval.metrics --compare runs/ext1-v4a-r-full runs/ext1-v2r-full]]`
- Forgetting: `[[EXT: splits.retention.by_week for ext1-v4b-replay-r-full vs ext1-v4b-noreplay-r-full, weeks 0/4/8, right/n]]`
- Parana (30 stream emails): `[[EXT: splits.stream.changes, Parana row, per system]]`

**Change exams, ext-1 (top-1 %, decides / clean control; round `own`).** B3 and B4 values for *decides* and *all controls* are from the validator (`docs/DATA_EXT.md`). Clean-control values come from the runs.

| Change | B3 decides | B4 decides | V2-r | V4a-r | V4c-r | V4a-filter-r (extra) |
|---|---:|---:|---|---|---|---|
| Alexandria closes | 0.0 | 100.0 | [[EXT]] | [[EXT]] | [[EXT]] | [[EXT]] |
| Parana no scrubber (never written) | 0.0 | 0.0 | [[EXT]] | [[EXT]] | [[EXT]] | [[EXT]] |
| Lindqvist ships | 84.0 | 92.0 | [[EXT]] | [[EXT]] | [[EXT]] | [[EXT]] |
| Delta Fert blocked | 0.0 | 100.0 | [[EXT]] | [[EXT]] | [[EXT]] | [[EXT]] |
| EU carbon cost (no public signal) | 0.0 | 98.0 | [[EXT]] | [[EXT]] | [[EXT]] | [[EXT]] |
| Alexandria reopens (unlearning) | 96.0 | 98.0 | [[EXT]] | [[EXT]] | [[EXT]] | [[EXT]] |

`[[EXT: each cell = change_exams.changes.<name>.rounds.own.decides.top1 with n; add control_clean.top1 with n in a second line; names: alexandria_closed, parana_no_scrubber, lindqvist_ships, delta_fert_blocked, eu_ets, alexandria_reopens]]`
`[[EXT: backward transfer per change = rounds.end.decides.top1 minus rounds.own.decides.top1, for ext1-v4b-replay-r-full, ext1-v4b-noreplay-r-full, ext1-v4c-r-full]]`

Note: 24 of the 50 Parana *decides* emails in ext-1 have "no ship" as the right answer, so "always no ship" gets them right (`docs/DATA_EXT.md`, "Limits"). `[[EXT: report Parana decides split into ship answers (26) and no-ship answers (24), from runs/<id>/log.jsonl joined with the change-exam labels]]`. The extended worlds were designed after the night results (Parana boost, change exams), but no system was tuned on them.

Note: the EU carbon exam cannot be won from public data. The memo text gives the price, but the fuel per voyage is not in the public table (`docs/FOR_PAUL.md`, 2.4; `src/argo/sim/course.py`). We report it, but it does not test learning.

### 6.6 Replication world ext-seed2 (pending)

The validator baselines for ext-seed2 are B3 76.6 and B4 86.7 on 308 stream emails (`docs/DATA_EXT.md`).

| System | Run id | Stream top-1 (n=308) | vs B3 (paired) |
|---|---|---|---|
| B3 | seed2-b3-full | [[EXT: expect 76.6]] | – |
| B4 | seed2-b4-full | [[EXT: expect 86.7]] | [[EXT]] |
| V2-r | seed2-v2r-full | [[EXT]] | [[EXT]] |
| V4a-r | seed2-v4a-r-full | [[EXT]] | [[EXT]] |
| V4c-r | seed2-v4c-r-full | [[EXT]] | [[EXT]] |
| *V4a-filter-r (extra)* | seed2-v4a-filter-r-full | [[EXT]] | [[EXT]] |

`[[EXT: one sentence: does the ordering of systems in ext-1 hold in ext-seed2? Compare the vs-B3 ranges.]]` `[[TEAM: declare ext-seed2 the held-out world and state that each system ran on it once (docs/writeup/GAP_ANALYSIS.md, 5.5).]]`

---

## 7. Discussion

### 7.1 What each memory type is good for

The course's working answer is: facts and clear rules in context, habits in weights (Lecture 1, round 5). Our evidence supports the first half only through the post-hoc filter and the librarian, since the planned notebook versions did not beat V1 or V2. It leaves the second half open.

*Facts and stated rules belong in the notebook.* A port closure arrives as one news item. A blocked customer arrives as one memo. Each can be stored, used from the next email on, and retired when it stops being true. The librarian handled both reopenings correctly (2/2). The filter extra fixed every closure and block case without a single correction (Section 6.4). A notebook entry can also be inspected and deleted, which Lecture 1 names as the main advantage of explicit memory. The weights cannot match this speed. A weekly retrain sees a closure only after a week of wrong offers, and only if the operator corrects them.

*Habits should go into the weights, but we have not shown this.* The silent Parana rule is our cleanest habit: a preference that shows up only in corrections without a reason. With 7 corrections in Paul's stream, no system learned it. The ballast rule is a second habit. It is not in any document, but it appears in the history operator notes that the history view passes to Argo (`docs/DECISIONS.md`, N5). V2 was trained on that history and still gets 0 of 28 ballast emails right (`docs/STATUS.md`, section 4). So one-time training on history did not learn a habit that was present in the history. With 30 deciding emails in ext-1, `[[EXT: Parana decides in change exams for V4b-replay-r and V4c-r]]`. Until this number exists, our claim about habits is a design argument, not a result.

*The external calculator does most of the work.* B3 alone gets 78.1%. This was a deliberate kickoff decision (K6: Argo does not calculate), so that the learning problem becomes "when to leave the calculator's answer". The flip side is a strong baseline. A model that learns nothing scores exactly as well as the calculator, which is what V2 did.

### 7.2 Why the small brain ignores its notebook

The obey test separates two questions. Does the notebook contain the right information? Does the model act on it? The filter answers the first with yes. The obey test answers the second with no, for a 3B model trained with our recipe. This matches a caution in the course readings: supplying current evidence in context does not guarantee that the model uses it (Jang et al., 2022). Our tries suggest three possible reasons. (1) In history, notes rarely change the answer, so training teaches the model to ignore them. (2) Made-up notes that lead to "no ship" compete with identical distractor sentences. (3) The base model has a strong prior to answer "no ship", which may hide its true ability to read notes. We did not test (1) or (3) directly. Teaching a model to use its context through made-up rules can be seen as a form of learning to learn. Our results show that this needs more care, or a bigger model, than we had. `[[TEAM: if ext runs show V4a-r > V2-r, soften this paragraph accordingly.]]`

### 7.3 Position bias and the rank column

The shuffle test is the most useful single check we ran. Without it, V2's 78.1% would look like learning. With it, V2 is the calculator with extra steps. The lesson is general. If the input format makes one answer position usually right, a fine-tuned model will learn the position. The rank column gives the model the calculator's ordering as data rather than as position. It removes the shortcut: try 5 picks label A in 48.8% of shuffled tables but still scores 88.2%. It also hides nothing, because the calculator already knows the rank. The cost is that the model still never has to compare raw numbers. Try 1, without the column, showed that it could not do this well (71.0% on sorted tables).

### 7.4 Forgetting with and without replay

Our replay ablation is a null result for a known reason. A brain that always picks line A cannot forget anything that depends on picking line A. In weeks 0, 4, and 8, replay and no replay give identical old-skills scores (87/98). The weekly retrains did move the adapter: they reordered lower options. They never moved it far enough to change a first choice. Lecture 6 explains forgetting as gradient interference between new and old data (McCloskey and Cohen, 1989). Interference needs the new data to push the model somewhere. The extended world, with more deciding emails and a brain that no longer relies on position, is the first setting where this test can say something: `[[EXT: retention by_week and change-exam BWT, V4b-replay-r vs V4b-no-replay-r]]`.

### 7.5 Reliability and control

*The wall* makes the evaluation trustworthy: decision code cannot read the answer. It also mirrors a real deployment constraint: the system sees only what an operator could show it.

*Retire and undo.* Notebook entries are never deleted, only retired, and each retirement is logged with a reason. This supports the "mark, expire, keep provenance" policy of Lecture 1 (round 3). We did not build an operator-facing undo. We also did not build a way to handle a correction that later proves wrong (kickoff decision K12).

*The alarm* is the only control signal we built. It fired in week 6 for every useful version, when a real change happened. It is a warning, not a diagnosis (Lectures 4 and 5): it says that something changed, not what changed. Lecture 5 says a warning should start an investigation, not an automatic retrain. Nothing acts on our alarm automatically.

*Inspectability is uneven.* An operator can read every notebook entry. Nobody can read what the weekly retrain changed. V4c-move makes this worse by design: it moves knowledge from the readable store to the unreadable one. In our run, 43 of 44 notes were moved after a check that was too easy (Section 6.1). A real system should move a note only with evidence that the weights learned it, and should let the operator veto the move.

### 7.6 Risks

*Wrong corrections.* Every correction is trusted. One mistaken "this customer does not take ships over 15 years" would become a rule that applies to every later email of that customer. It would stay until someone retires it. In the filter extra, it would remove ships without any model judgement. We did not measure this risk (`docs/writeup/GAP_ANALYSIS.md`, 6.3).

*Silent habits.* A habit that shows up only as "No. Take X." is invisible to the router. It can only reach the weights. If it is learned, nobody can inspect it. If it is wrong, nobody notices. This is the "creepy" and "unstable" failure of Lecture 1 in a business setting.

*Poisoned notes.* Notebook text comes from news, memos, and emails. Wallace et al. show that short input strings can steer a model. A system that writes outside text into its own prompt widens this attack surface. Our keyword filter is safer against wording tricks only because it is crude.

### 7.7 The notebook as a filter, and why it is post-hoc

The filter is our best number and our weakest claim. We built it at 05:10, after seeing the stream results. Its keyword rules cover exactly the rule types that Paul's data contains. It did not fire on dev, so dev could not check it. It ran once and was not tuned, which limits the damage, but it does not remove the selection effect. We therefore read it as an *upper bound* on what a perfect notebook reader could gain from our notebook (92.4% against the 93.3% ceiling), not as a system we propose. Its value is diagnostic: it shows that the information needed to beat the calculator was in the notebook, and that the failure lies in the reader. `[[EXT: the filter's result on ext-1 and ext-seed2, which it had not seen, is a fairer test of the same code; fill from ext1-v4a-filter-r-full and seed2-v4a-filter-r-full]]`.

---

## 8. Limitations

- **Synthetic data.** The company, its rules, and its operator are simulated. No shipping expert has checked them yet (`docs/DECISIONS.md`, K16). We wrote both the extension's generator and its validator, so validation shows consistency, not realism.
- **One company, one replication world.** All results are on Argo Bulk. `ext-seed2` has new emails, but the same company and rules. It tests whether results are stable, not whether they generalize.
- **Operator templates.** The operator writes reasons from about 12 sentence templates. The keyword router is 100% on them and 50% on new wordings. Claude wrote those new wordings, not a human.
- **Small model.** One 3B model at 4-bit, chosen to fit a 16 GB laptop. Our findings about reading the notebook may not hold for larger models. A 7B check on a free cloud GPU did not finish.
- **Tuning discipline.** On Paul's stream we made 13 full model runs and 8 smoke runs, plus the baselines (`docs/STATUS.md`, section 11). All are listed in `results/table.md`. All choices were made on dev. Still, the post-hoc extras and the brain2 design were made after seeing the stream. The extended worlds are new data for these systems, and `ext-seed2` should be touched once.
- **One training seed.** Each adapter was trained once. We report bootstrap ranges over emails, not over training runs.
- **Few emails per change in version 1.** Most per-change cells have n below 20. The change exams of the extended worlds address this.
- **Metrics we could not use.** The planned money-lost metric is 0 USD on the stream for B3, B4, V2, V4c, V4c-move, V3-filter and V4a-filter. It is above 0 only for B0, B2 and V1. It covers only 178 of the 343 stream emails and is marked `rough`. The likely reason for the zeros is that a wrong ship that breaks a rule earns more on paper than the right one (`splits.stream.money_lost` in the night `scores.json` files). The EU carbon change cannot be learned from public data, and the nickname exam was cut because nicknames are only in hidden fields (`docs/FOR_PAUL.md`, 2.3 and 2.4).
- **Simplifications.** Emails arrive already parsed. A calculator does all arithmetic. Argo outputs a label, not a reason. Long training prompts over 1,024 tokens are dropped: 73 examples in V4c's week 8 (`docs/STATUS.md`, section 11).
- **Reproducibility.** Most night runs record a commit with uncommitted changes (`git_commit` ending in "+dirty" in `scores.json`). `[[TEAM: rerun main versions from a clean commit, or list the diffs.]]`

---

## 9. Conclusion

We asked where a deployed assistant should store what it learns from corrections. In a simulated shipping desk with known right answers, a notebook of facts and rules contained what was needed to beat a strong calculator baseline: a post-hoc code filter reading it came within one point of the ceiling. A small fine-tuned model, however, learned only the table's position shortcut and ignored its notebook, even after targeted training. As a result, our planned comparisons of context against weights and of replay against no replay are null results with a clear cause. They are not evidence that either method fails. For practitioners, two checks were worth more than any single score: shuffle the input to see what the model really reads, and test whether it obeys its context before trusting a "learning in context" result. `[[EXT: final sentence on extended worlds.]]`

---

## Contribution statement

`[[TEAM: each person writes their own line, in their own words. Template below. The syllabus asks that individual and joint contributions be clearly separated.]]`

- **Paul Zeller:** `[[TEAM: e.g. designed and wrote the company simulator, version 1 (argo-sim/): fleet, customers, changes, operator, labels and validator; ... expert calls; ... sections of the paper]]`
- **Anton Gasenzer:** `[[TEAM: e.g. kickoff design decisions on models, the move extra, the alarm and the habit definition (docs/DECISIONS.md K2, K5, K13, K14); ... ; review of the training code; ... sections of the paper and talk]]`
- **Ammar Idriz:** `[[TEAM: e.g. tech lead and integration; directed the night run and the brain2 tries, made the lead decisions; ...; ... sections of the paper]]`
- **Jointly:** `[[TEAM: kickoff design (docs/DECISIONS.md, 20 Nov), proposal, talk, ...]]`
- **AI assistance (Claude Code):** wrote most of the code and ran the experiments under Ammar's direction. See the disclosure below.

## AI use disclosure

[[TEAM: written as a final touch before submission, as decided by Ammar on 21 Nov. Source material: docs/AI_USE_LOG.md and git log.]]

## Reproducibility

**Code.** GitHub `AmmarIdriz7/argo`. The night run is on branch `night/2026-11-20`. Last commit of the night results: `7577a2e` (results); the filter extras: `355b674`. The brain2 tries and the extended data are on branch `d/brain-reads-numbers` and in this worktree, branch `a/ext-data` (head `f1eebb8` at the time of writing). `[[TEAM: final commit hash for the submitted results.]]` Each `scores.json` stores `git_commit`, `config_hash`, and `data_version`.

**Environment.** Python 3.11, Apple-silicon Mac with 16 GB of memory, MLX, `mlx-community/Qwen2.5-3B-Instruct-4bit` from the local Hugging Face cache (`HF_HUB_OFFLINE=1`). Every model job runs under `scripts/guard.py`, which kills a job above 8 GB, and only one model job runs at a time (`docs/MEMORY_INCIDENT.md`).

**Seeds.** Global seed 20261120, bootstrap seed 1 (2,000 resamples), replay seed 2 (`configs/night.yaml`, `configs/ext_r.yaml`). World seeds: ext-1 20261201, ext-seed2 20261202 (`docs/DATA_EXT.md`).

**Commands.**
```bash
make setup && make check            # environment, lint and tests
make data                           # gate G1: baselines reproduce the simulator's validation numbers
make night                          # data + every job in configs/jobs.yaml + report (Paul's v1)
make report                         # results/table.md and figures from runs/*/scores.json
python -m argo.eval.metrics --compare runs/<a> runs/<b>   # paired bootstrap

# extended worlds (deterministic, about 10 s each)
.venv/bin/python sim-ext/generate_course.py --out data/worlds/ext-1 --seed 20261201 --parana-boost 30 --change-exams 50 --silent-scrubber
.venv/bin/python sim-ext/generate_course.py --out data/worlds/ext-seed2 --seed 20261202 --parana-boost 30 --change-exams 50 --silent-scrubber
.venv/bin/python sim-ext/validate_course.py data/worlds/ext-1

# brain2 try 5 (history only)
... scripts/train_brain2.py --name try5 --shuffle --rank --notebook --augment 1800 --epochs 3 --obey-n 150

# ext queue
PYTHONPATH=src .venv/bin/python scripts/queue.py --jobs configs/jobs_ext.yaml --log runs/ext/queue.log
```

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
- Lopez-Paz, D., & Ranzato, M. (2017). Gradient episodic memory for continual learning. NeurIPS. *(notes/papers; also in our proposal)*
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
- INFO 290T lecture notes, Fall 2026: Lecture 1 (memory vs parameters, five questions), Lectures 4–5 (shift types, warning vs diagnosis), Lecture 6 (forgetting and replay), Lecture 7 (isolation, routing), Lecture 8 (evaluation, paired bootstrap, transfer), Lectures 9–10 (retrieval, memory records).

Unused in this draft: Yao et al., ReAct (syllabus, 29 Oct); Silver et al. (syllabus, 5 Nov); Wang et al. (syllabus, 19 Nov). `[[TEAM: Quiñonero-Candela et al. and Graves et al. are cited only briefly; drop them if space is short.]]`
