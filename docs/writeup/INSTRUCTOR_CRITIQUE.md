# Instructor critique of the Argo final project draft

Written 21 Nov 2026 by Claude, playing the INFO 290T instructor. It grades the draft against the syllabus. Read with: `docs/writeup/PAPER_DRAFT.md`, `docs/writeup/GAP_ANALYSIS.md`, `results/paper/`, `docs/STATUS.md`.

Rules for this page:
- Every number names its file. Numbers from the ext queue, which is still running, are written as `[[EXT: ...]]`.
- "Fixed" means I changed `PAPER_DRAFT.md` myself. Section 7 lists every fix.
- Grading standard: the syllabus (`/Users/ammaridriz/Desktop/bcourses/syllabus_official.md`). Its central question is: *how can AI systems accumulate experience after deployment while remaining reliable, controllable, and useful to people?* It names six learning goals (LG1 to LG6) and three project forms.

---

> **Status, 24 Nov.** Try 6b (rows LG2 and item 5 below: obeys 91.0%, 71/78, and is fooled by 92.3%, 36/39) ran on the streams in post-hoc runs with the note rule: as the notebook brain it said "no ship" on 236 of 277 ext-1 stream emails (40.8% on the ext-1 stream, n=331; 41.6% on ext-seed2, n=308), and with weekly retraining (ext-1 only) it reached 72.5% against 69.8% for the calculator (+2.7, −1.8 to 7.6, not clear; `results/night2_facts.json`). The stream numbers of the planned systems are unchanged, and the grades are not re-assessed here.

## 1. Grade estimate

**Today's draft: A− (range B+ to A).** The ext results can move it up to A or down to B+. What moves it is the list in Section 2.

### Why it is already strong

1. **The evaluation is careful and honest.** Every answer is scored before feedback. Hidden labels sit behind a tested wall (`tests/test_wall.py`). Every number has n and a bootstrap range. Paired bootstrap tests are used for differences. Small cells are marked. This is exactly Lecture 8 (fair comparison, baselines, bootstrap, cost). Few student projects reach this level.
2. **Two diagnostic tests turn a failure into a finding.** The shuffle test shows that V2 learned "take line A" (78.1% vs 26.2%, paired −51.9, range −56.9 to −46.9; `docs/STATUS.md`, section 3). The obey test shows that the model ignores its notebook (best 54.8%, n=42; `results/brain2_try4_gates.json`). This is real science: the team found out *why* nothing improved.
3. **Strong baselines.** B3 (calculator) and B4 (ceiling) make the bar clear. Many projects compare only against a weak base model. Here the strong baseline exposed the shortcut.
4. **Honest reporting of the post-hoc extras.** The filter results are kept in their own table and labelled again and again (Section 5 below).
5. **The data extension fixes the weakest part of the night run.** The change exams with clean controls (`docs/DATA_EXT.md`) follow Jang et al. (2022), who score changed and unchanged facts separately.

### Why it is not yet an A+

1. **The central question gets no positive answer.** No planned system beats the calculator: V2, V3/V4a on the V2 brain, V4b and V4c are all at 78.1% (n=343; `results/table.md`). The only win is a post-hoc extra. The paper says "where should learning live?", but the data only says "this small model learned neither in context nor in weights". That is a valid finding, but the paper must frame it that way and test the explanation.
2. **"Reliable, controllable, useful to people" is thin.** The central question and LG4 are about people. The paper has an alarm and a retire-by-id notebook, but no measurement of control. Wrong corrections (K12) are only discussed. No person outside the team has looked at the system or the data (K16 expert calls not done).
3. **Replay vs no replay, a promised core comparison, gives no information yet.** 87/98 in every round for every version (`docs/STATUS.md`, section 5).
4. **Learning goal 3 (test-time learning, meta-learning, agents) is tied in only with one sentence each.**
5. **The paper is long (about 9,300 words), has no figures in the text, and many [[EXT]] holes.** `results/paper/` has five finished figures, but the draft never points to them.

Grading lens by learning goal:

| Goal | Evidence in the draft | Grade on this goal |
|---|---|---|
| LG1 shift, online adaptation, forgetting | Six dated changes, weekly retrain, retention exam, change exams | Good. Forgetting has no result yet. |
| LG2 compare memory types | Notebook vs LoRA vs both, router, move | Good design. Result is "neither worked". |
| LG3 test-time, in-context, meta-learning, agents | Obey test is a direct in-context test; related work names Sun, Shinn, Park | Weak tie. Needs one paragraph that uses the course terms (Section 4). |
| LG4 benefits and risks of updating systems | Risks section, alarm | Discussion only. No measured risk. |
| LG5 design and prototype a lifelong-learning system | Full loop runs end to end; 8 planned versions | Excellent. |
| LG6 communicate | Clear plain English, honest tables | Good. Too long; figures missing. |

Project forms: it is clearly an **empirical study** and a **prototype** (forms 1 and 2). It is not a human-centered study (form 3), and does not need to be. But the central question asks for "controllable" and "useful to people", so a small human-facing piece would lift the grade.

---

## 2. The 8 most important improvements, ranked by impact on the grade

Effort: S = under 2 hours, M = half a day, L = one day or more. "No model" means it can run while the queue is busy.

### 1. Write down predictions for the ext runs now, before the results arrive (impact: very high; effort S; no model)

**What:** add a short box "Predictions written on 21 Nov, before the ext results" at the start of Section 6.5. For each key comparison, write the expected direction and the threshold for "clear": V2-r vs B3, V4a-r vs V2-r, V4b-replay-r vs V4b-no-replay-r on retention and on change-exam backward transfer, Parana decides for V4b/V4c vs B3, V4a-filter-r vs B3 on ext-1 and ext-seed2. Commit the file before the queue ends so the time stamp is in git.
**Why:** 13 full model runs touched Paul's stream (`docs/STATUS.md`, section 11), and the brain2 design and the filters came after seeing it. Pre-stated predictions are the cleanest answer to "you tuned on the test set". It also gives the paper a confirmatory part. This is Lecture 8's "never look at the eval set" made visible.
**Where:** `PAPER_DRAFT.md` Section 6.5 and 6.6; mention in Section 5.8.

### 2. Reframe the paper around the finding you actually have (impact: very high; effort M)

**What:** the title, abstract and introduction promise an answer to "notebook or weights?". The data supports a different, still strong claim: *for a small model, the bottleneck of in-context learning is reading, not storing; and a position shortcut can make a fine-tuned model look like a perfect baseline.* Make that the main claim. Keep "where should learning live" as the motivation. Suggested title: "Argo: A Small Model Neither Reads Its Notebook Nor Learns From Corrections. Diagnosing Continual Learning in a Simulated Shipping Desk" (or shorter). Make the two diagnostic tests the first two contributions. Put the per-change "decides vs control" results (ext) right after them.
**Why:** an instructor grades the match between claim and evidence. Today the frame overpromises, then Section 9 admits it. A paper whose frame matches its result reads as an A paper.
**Where:** title, abstract, Section 1 contributions, Section 9.

### 3. Add one measured "control" experiment: wrong corrections (impact: high; effort S to M; no model)

**What:** the gap analysis (`GAP_ANALYSIS.md`, 6.3) already proposes it. Run the code filter on top of B3, with no model, and replace 5% and 10% of operator corrections by wrong ones (for example a made-up age limit or a refused ship). Report top-1 on the stream and the number of later emails each wrong rule damages before it is retired. Then show the operator's fix: retire the bad entry by id and rerun. Report "emails damaged" and "one action to undo".
**Why:** this is the only piece that directly measures "reliable and controllable" from the central question. It also turns the inspectability argument of Lecture 1 ("a memory can be inspected; a learned update may be harder to see, undo, or explain") into a number. It can also run on ext-1 with no model.
**Where:** new Section 6.7 "Control: wrong corrections and undo"; update 7.5 and 7.6.

### 4. Error analysis of the remaining misses (impact: high; effort M; no model)

**What:** the proposal promised "error analysis" for 11 Dec (`Argo Proposal deck progress.pdf`, slide 4). For V2 (75 stream misses, 343 − 268) and V4a-filter (26 misses, 343 − 317; `docs/STATUS.md`, section 2), sort every miss by its hidden cause: written rule, unwritten rule (ballast, Parana, named refusal), new ships, ETS, other. A table with counts per cause is enough. Show two or three short example emails.
**Why:** it shows the reader exactly what is left for learning from corrections. It also checks the claim "the gap from B4 to 100% comes from hidden rules only".
**Where:** Section 6.1 (V2) and 6.4 (filter), or one table in 7.1.

### 5. Close the diagnostic loop on the ext world (impact: high; effort S to queue, M to run; needs the model after the queue)

**What:** two runs after the queue ends. (a) A shuffle test for V2-r on ext-1 (`configs/jobs_ext.yaml` has no shuffled job; `results/paper/index.txt` says F2 for ext cannot be made). (b) The obey test on the try-4 and try-5 adapters with the *same* 117-email test, so that try 4 and try 5 are compared on equal footing (today try 4 has n=42 and try 5 has n=78 on different emails; `results/brain2_try4_gates.json`, `results/brain2_try5_gates.json`).
**Why:** without (a), the paper cannot say whether the rank column really removed the position shortcut on the stream. Without (b), the statement "try 5 obeys less than try 4" compares two different tests.
**Where:** Sections 6.3, 6.5, 7.3. Do not edit `configs/jobs_ext.yaml` while the queue runs; add a separate job file.

### 6. Tie the work to the course concepts by name (impact: medium to high; effort S)

**What:** add the missing links listed in Section 4 of this page: Lecture 5 (concept shift needs fresh labels; a warning starts an investigation, not a retrain), Lecture 6 (replay ratio as the stability-plasticity lever; only one ratio was tried), Lecture 7 (the router and the filter are *modularity*; the isolation adapter was not built), Lecture 8 (leakage through rules and evaluation choices; forward transfer; learning curves with budgets), Lecture 10 (notebook entry types map onto episodic, semantic and procedural memory), and LG3 meta-learning (the made-up-note training is an attempt at learning to read context).
**Why:** the instructor wants to see that the team can place its system in the course's map. This is cheap and earns points on LG1 to LG3.
**Where:** Sections 2, 5.6, 7.1 to 7.5.

### 7. Put the figures in, and cut to the required length (impact: medium; effort M)

**What:** reference the five finished figures in the text: F1 stream top-1 (`results/paper/night_F1_stream_top1.png`) in 6.1; F2 position test in 6.2; F3 brain2 tries in 6.3; F4 learning curve and F5 alarm in 6.1. Then cut. Candidates: move the full reproducibility commands and the "what humans must verify" checklist to an appendix or the README; shorten Section 2 to one paragraph per family; merge 7.3 into 6.2. Ask the length on Tuesday (`docs/DECISIONS.md`, O3).
**Why:** LG6 (communicate). A reader should see the main result in one figure (F1 with the B3 and B4 lines).
**Where:** whole paper.

### 8. Make the submission defensible: clean rerun, AI log, contribution lines (impact: medium, but a failing point if missing; effort M)

**What:** (a) Rerun the headline night runs (B3, B4, V1, V2, V2-shuffled, V4a-filter) from a clean commit, or list the diffs. Today most night runs record a dirty tree, for example `02ebd18+dirty` (`/Users/ammaridriz/argo/runs/v2-full/scores.json`, `git_commit`); only the filter runs record a clean `355b674`. (b) Extend `docs/AI_USE_LOG.md`, which stops at 21 Nov 06:50; the brain2 tries, `sim-ext/`, the ext queue, the figures and this paper are missing. The syllabus says substantive AI use "must be disclosed". (c) Each person writes their own contribution line (syllabus, "Collaboration").
**Why:** (b) and (c) are explicit syllabus requirements. The syllabus also says: "Do not submit AI-generated text, code, or analysis that you cannot explain." Most of the code and this draft are AI-written, so each presenter must be able to explain every part. Plan one session where Paul and Anton explain the wall, the ranker and the obey test back to Ammar.
**Where:** `docs/AI_USE_LOG.md`, the contribution statement, the reproducibility section.

Also worth doing if time allows (not in the top 8): report the promised "requests needed to recover after each event" from the change exams (`by_weeks_since` or own-date rounds), and an old-fleet vs new-fleet split (`GAP_ANALYSIS.md`, 4.6 and 4.10).

---

## 3. Claims that are overstated or unsupported

I checked each claim against the named files. "Fixed" means corrected in `PAPER_DRAFT.md` (details in Section 7).

| # | Claim in the draft | What the files say | Action |
|---|---|---|---|
| C1 | Abstract: "in five training attempts, it followed a made-up notebook rule at most 54.8%" | Ten trained adapters were tested: four in the night run (`results/brain_choice.json`, 0 / 23.3 / 3.3 / 23.3%, n=30) and six brain2 tries 1, 1b, 2, 3, 4, 5 (`results/brain2_try*_gates.json`). The maximum 54.8% (n=42) is try 4. | Fixed |
| C2 | Abstract: "Yet the notebook content is right." and "the hard part ... is the small model reading its context, not finding the right information" | Supported only by a post-hoc filter whose keyword rules were written knowing the data's rule types. Finding the information was easy partly because operator reasons come from about 12 templates; the keyword router gets 50.0% on 80 new wordings (`results/context_scores.json`). | Fixed (hedged, reason added) |
| C3 | Contribution 4: "Evidence that the notebook content is right" | Same as C2. | Fixed ("post-hoc evidence that the notebook content is sufficient") |
| C4 | Section 2 and 7.2: Lazaridou et al. (2021) "warn that a model may conflict with the evidence it is given" | The course notes on Lazaridou say only that context helps while the text is still in the window, and add that this "does not establish ... that models always obey retrieved evidence" (`notes/papers/lazaridou_2021_mind_the_gap.md`). The conflict warning is from Jang et al. (2022) (`notes/papers/jang_2022_temporalwiki.md`, line 19). | Fixed |
| C5 | Table in 3.1: the ballast rule is "**never**" written down; 7.1: "The silent Parana rule is our only true habit" | Paul's README lists the ballast rule as found in "Operator notes in history, operator feedback" (`argo-sim/README.md`, line 42), and the history view passes these notes to Argo (`docs/DECISIONS.md`, N5). V2 gets 0 of 28 ballast emails (`docs/STATUS.md`, section 4). So the ballast habit is a second habit, and it was in the history data, yet the weights did not learn it. | Fixed, and the V2 0/28 result added to 7.1 as evidence |
| C6 | 6.3: try 5 picks label A in 48.8% of shuffled tables, "about chance level" | No file computes the chance rate for these tables. The gate file gives 48.8% shuffled vs 99.4% sorted (`results/brain2_try5_gates.json`). | Fixed (states the sorted vs shuffled numbers instead) |
| C7 | 6.3: "The try-4 and try-5 obey ranges do not overlap, so try 5 really obeys less." | True for the ranges (try 4: 39.9 to 68.8, `docs/plans/brain-reads-numbers.md`; try 5: 18.3 to 37.7). But the two tests use different emails (42 changing notes vs 78; `results/brain2_try4_gates.json`, `_try5_`). | Fixed (caveat added; improvement 5b) |
| C8 | 5.5: "at most four tries. Ammar later approved a fifth." | The plan's stop rule applied after try 1 and again after try 4 (`docs/plans/brain-reads-numbers.md`, lines 96, 122); Ammar decided to go on each time (try 1b, try 5). The plan also says "No new stream runs before the gates pass" (line 92), yet the ext queue runs the try-4 and try-5 brains on ext streams although both fail R3 and R4 (`configs/ext_r.yaml`, header: "lead decision 21 Nov"). The draft did not say this. | Fixed (both overrides stated) |
| C9 | 8: money lost "is 0 USD for every system whose errors are rule breaks" | 0 USD for B3, B4, V2, V4c, V4c-move, V3-filter and V4a-filter. Non-zero for B0, B2 and V1. Computed on 178 of 343 stream emails and flagged `rough` (`/Users/ammaridriz/argo/runs/*/scores.json`, `splits.stream.money_lost`). | Fixed |
| C10 | 6.4: age rule "needs one [correction] ... after which 12 of the 14 stream cases are right" | 12 of 14 in total; the 14 include the first email before the correction and one later miss (REQ-01954). The filter does not read the handbook, so it needs the correction although the rule is in `DOC-001` (`docs/STATUS.md`, section 4). | Fixed |
| C11 | 3.1 per-change table says Parana n=9; 3.3 table says Parana decides 11 in Paul v1 | Two definitions: `rules_applied` (9; `docs/STATUS.md`, section 4) vs `changed_by` (11; `docs/DATA_EXT.md`). | Fixed (footnote) |
| C12 | 6.5: Parana change exam framed as a test of learning a silent habit | 24 of the 50 Parana "decides" emails in ext-1 have "decline" as the right answer, so "always decline" gets them right (`docs/DATA_EXT.md`, "Limits"). | Fixed (note added; report ship-answer and decline-answer cases apart) |
| C13 | 7.1: "Our evidence supports the first half" (facts and rules belong in the notebook) | Only through the post-hoc filter and the librarian; the planned notebook versions V3 and V4a did not beat V1 or V2 (`results/table.md`). | Fixed (hedged) |
| C14 | 7.5: "It is a warning, not a diagnosis (Lecture 4)" | The "warning should trigger investigation, not automatic retraining" line is in Lecture 5 notes (`notes/lecture_05_notes.md`, line 7); Lecture 4 introduces warning signals. | Fixed ("Lectures 4 and 5") |
| C15 | 6.1 Alarm: "flags week 6 for every version that is better than chance" | True. But B4 and V4a-filter are also flagged in week 8 (`docs/STATUS.md`, section 7). Leaving this out makes the alarm look cleaner than it is. | Fixed |
| C16 | 7.2 reason (3): the base model's "no ship" prior "hides its true ability to read notes"; "is a form of learning to learn" | Plausible, not tested. | Fixed (hedged) |
| C17 | 9: "a notebook of facts and rules contained what was needed" | Post-hoc. | Fixed ("post-hoc") |

Claims I checked and found correct (no change): all of Table 1 against `results/table.md`; the paired bootstrap lines against `docs/STATUS.md` section 3; the rule-mistake counts (B3 and V2: 20 + 17 + 26 = 63; B4 10, all refused-ship; V1 1 with 242 missed offers; V4a-filter 11; ballast 15 and 13; `/Users/ammaridriz/argo/runs/*/scores.json`); the brain2 table against the six gate files; the night obey rates against `results/brain_choice.json`; the ext-1 and ext-seed2 counts and validator baselines against `docs/DATA_EXT.md`; the LoRA settings against `configs/night.yaml`; commits `7577a2e`, `355b674`, `f1eebb8` in `git log`; the Lecture 1 quotes (slides 14 and 15) against `notes/_slide_text/lecture_01_continual_learning_intro_with_projects.txt`.

One more thing I checked: `configs/ext_r.yaml` still contains `fake_exclude: [Delta Fert, Alexandria, EGALY, Parana, Alster Bay]`. It is read only by `scripts/train_v2.py` and `scripts/obey_test.py` (the night tools), not by the brain2 training or the weekly retrains. So the draft's claim "the later brain tries use only invented names and drop the list" holds. Remove the line from the ext configs after the queue, to avoid questions.

---

## 4. Missing ties to course concepts

Only concepts that appear in the lecture notes or the syllabus. Each line says where it fits.

1. **Lecture 5, diagnosis decides the action.** A port closure is a concept shift; Lecture 5 says concept shift needs "fresh labels and [an] update [of] the mapping", while label shift needs priors, not weights. The notebook update is exactly a mapping update without weights. Lecture 5 also says "a warning should trigger investigation, not automatic retraining". Our alarm fits this; say so in 5.6 and 7.5 (partly fixed in 7.5).
2. **Lecture 6, the replay ratio is the stability-plasticity lever.** V4b-replay uses one ratio (2 old per new). Name the ratio as the lever, and say that only one value was tried (Section 7.4).
3. **Lecture 7, isolation and modularity.** The router (three bins) and the filter are *modularity*: each input goes to the right component. The isolation adapter (a separate small adapter for stream learning) was a stretch item and was not built (`docs/STATUS.md`, "Did not run"). Progressive networks (Rusu et al.) and EWC (Kirkpatrick et al.) are cited but not linked to a design choice. One paragraph in 7.4 is enough.
4. **Lecture 8, leakage through evaluation choices.** The notes list four kinds of leakage, including repeated tuning, and say "a frozen network can still leak through prompts, memory, rules or evaluation choices" (`notes/lecture_08_notes.md`, line 78). Both known weak points are of this kind: the filter's keyword rules were written knowing the data's rule types, and the night `fake_exclude` list was written knowing the future changes. Name them with this term in 5.8 and 8.
5. **Lecture 8, forward transfer and learning curves with budgets.** The draft measures backward transfer (change exams, `end` minus `own`). It does not mention forward transfer: does learning one change help another? The change exams with `deciding_changes` could show this. Also, the costs are reported, but not as a learning curve against a budget.
6. **Lecture 10, episodic, semantic and procedural memory.** The notebook's three entry types map onto the lecture's terms: *example* = episodic (a specific event), *fact* = semantic (a reusable fact with its source), *rule* = procedural (a proposed way of working). The lecture also says to store, next to a fact, "what could make it outdated". Our closure entries are retired on the reopen news; say this in Section 4 or 7.1.
7. **LG3, meta-learning.** Training on 1,800 made-up notes is an attempt to teach the model *how to use* its context, which the syllabus lists as meta-learning. The draft has one sentence on it. State it as a hypothesis that failed for this model and recipe, and connect it to the obey gate.
8. **LG3, test-time learning.** The draft contrasts weekly retraining with Sun et al. (self-supervised signal). Add the other half: Argo's notebook is test-time learning without any gradient, like Reflexion (Shinn et al.), and the obey test is what decides whether such learning works.
9. **Lecture 1, the five design questions.** The intro lists them. The discussion should answer each one in one line (what is remembered, what is expired, what goes into weights, how improvement is measured, who can inspect and erase). This gives the paper a clear closing structure tied to the course.
10. **Human-centered readings.** Weidinger et al. are cited for harms, but the discussion of consent and control is about a business operator. Say who the "user" is (the operator), what they can see (notebook entries), and what they cannot (weights). Improvement 3 gives this a number.

---

## 5. Are the post-hoc extras reported honestly?

**Mostly yes. This is one of the draft's strengths.**

What is done right:
- The filters (V3-filter, V4a-filter) are in their own table (6.4), with the time they were built (05:10), "not tuned, one run each", and that the keyword rules were written knowing Paul's rule types (Section 4, "Post-hoc extras"; 7.7).
- They are never used as the main result, and 7.7 reads them as an upper bound with diagnostic value.
- The draft says the filter does not fire on dev, so dev could not check it (both filters 89.1% on dev, same as V2; `results/table.md`).
- The brain2 design is labelled "designed after the night results, tuned on history and dev only".
- The move (V4c-move) is called the kickoff's extra and its weak check is explained.

What still needs care:
1. **The abstract leans on the filter.** Two of its last three sentences rest on the post-hoc extra. Fixed by hedging; consider moving the filter sentence after the obey result and adding "post-hoc" in the same sentence (done).
2. **The ext runs of the brain2 adapters break the team's own stop rule.** The plan said "no new stream runs before the gates pass", and both adapters failed R3 and R4. This was a lead decision and is reasonable (the ext worlds are new data), but it must be stated. Fixed in 5.5.
3. **The stop rule itself was overridden twice** (after try 1 and after try 4). Fixed in 5.5.
4. **The filter on ext is a fairer test**, but the ext world was also designed after seeing the night results (Parana boost, change exams). It was not tuned on any system, so this is fine, but say it once in 6.5.
5. **"Extra" vs "planned" in figures.** F1 marks the filters as hatched and starred "extra (post-hoc)" (`results/paper/night_F1_stream_top1.txt`). Keep this in every figure.

---

## 6. What to ask at the Tuesday 24 Nov studio critique

Keep it to the questions whose answer changes what we do in the last two weeks. Suggested order:

1. **Negative result as the main finding.** "No planned version beats our calculator baseline, and we can show why (position shortcut, model ignores its notebook). Is a well-diagnosed negative result enough for a top grade, or do you expect a positive learning effect?"
2. **The post-hoc filter.** "Our best number comes from a filter we built after seeing the stream (92.4% vs 93.3% ceiling). We show it in a separate table as an upper bound. Is that the right way, or should it go to an appendix?"
3. **Held-out world.** "We built a second world with a new seed and plan to run each system on it once. Is one synthetic company plus a seed replication enough, or do you expect a second company?" (`docs/DECISIONS.md`, K10.)
4. **Gates we broke.** "Our brains failed our own obey gate, but we still run them on the new worlds. Is that acceptable if we state it?"
5. **The human side.** "Our central claim is about control: an operator can read and retire notebook entries but not weights. Would a small wrong-correction experiment plus two expert calls be enough to address 'controllable and useful to people'?"
6. **Model size.** "Our findings may be specific to a 3B model on a laptop. Do you expect a 7B check, given the free-resources rule of the course?"
7. **Writeup format and length** (`docs/DECISIONS.md`, O3), and whether an appendix is allowed for tables and commands.
8. **AI use.** "Most code and the first draft were written with Claude Code, disclosed in a log. What level of explanation do you expect from each of us in the presentation?"

Also bring one figure (F1 with the B3 and B4 lines, `results/paper/night_F1_stream_top1.png`) and the position test (F2). They make the story clear in one minute.

---

## 7. Fixes made in `PAPER_DRAFT.md`

Every change is a correction of a fact or a hedge of an overstated claim. No new result was added; every added number comes from a named file.

1. **Abstract:** "in five training attempts" → "in ten trained adapters (four in the night run, six later tries on dev)" (`results/brain_choice.json`, `results/brain2_try*_gates.json`).
2. **Abstract:** "Yet the notebook content is right" → "The notebook content, however, appears sufficient"; the filter sentence now says "post-hoc" in the sentence. The closing claim is hedged ("These results suggest ...") and names the template caveat (router 50.0% on new wordings, `results/context_scores.json`).
3. **Contribution 4:** "Evidence that the notebook content is right" → "Post-hoc evidence that the notebook content is sufficient".
4. **Section 2, context memory:** the warning that models may conflict with supplied evidence is now attributed to Jang et al. (2022) only. Lazaridou et al. are cited for "context helps only while the text is available".
5. **Section 3.1 table:** ballast row "never (a house habit)" → "not in any document; only in history operator notes and corrections" (`argo-sim/README.md`; `docs/DECISIONS.md`, N5).
6. **Section 3.1 per-change table:** footnote on Parana n=9 (`rules_applied`) vs 11 (`changed_by`).
7. **Section 5.5:** stop rule overrides stated (after try 1 and try 4) and the ext runs of adapters that failed R3/R4 disclosed (`docs/plans/brain-reads-numbers.md`; `configs/ext_r.yaml`).
8. **Section 6.1 Alarm:** added that B4 and V4a-filter are also flagged in week 8 (`docs/STATUS.md`, section 7).
9. **Section 6.3:** removed "about chance level" (not computed); now states 48.8% shuffled vs 99.4% sorted (`results/brain2_try5_gates.json`). Added the caveat that the try-4 and try-5 obey tests use different emails.
10. **Section 6.4:** age-rule sentence corrected (12 of 14 in total, including the first miss and REQ-01954) and the reason the filter needs a correction (it does not read the handbook).
11. **Section 6.5:** note that 24 of 50 Parana "decides" emails are declines that "always decline" gets right (`docs/DATA_EXT.md`, "Limits"), with a new `[[EXT]]` placeholder to report ship answers (26) and no-ship answers (24) apart, and that the ext worlds were designed after the night results but not tuned on any system.
12. **Section 7.1:** "Our evidence supports the first half" hedged to "only through the post-hoc filter and the librarian"; the "only true habit" claim corrected, with the V2 0/28 ballast result as evidence that one-time training on history did not learn a habit present in history notes.
13. **Section 7.2:** Lazaridou removed from the "model may not use evidence" caution (Jang only); reason (3) and the learning-to-learn sentence hedged.
14. **Section 7.5:** "(Lecture 4)" → "(Lectures 4 and 5)", with Lecture 5's "investigation, not automatic retraining".
15. **Section 8, money lost:** corrected list of systems with 0 USD, the non-zero systems, the 178-of-343 coverage and the `rough` flag.
16. **Section 9:** "post-hoc" added to the filter claim.

---

## Re-grade 22 Nov

Written Sun 22 Nov 2026 by Claude, again playing the INFO 290T instructor, after the ext run (24 jobs, `runs/ext/queue.log`) and the second paper draft. Read with: `docs/writeup/PAPER_DRAFT.md` (second draft), `docs/STATUS_EXT.md`, `docs/writeup/PREDICTIONS_EXT.md`, `results/paper/`. Every number names its file. Before grading I re-checked every number in `STATUS_EXT.md`, `docs/tuesday/slides.md` and `PAPER_DRAFT.md`: the main tables against `runs/*/scores.json`, every quoted paired comparison with `paired_bootstrap` (all matched exactly), the week-6, Parana and moves counts against `runs/*/log.jsonl`, the night numbers against `/Users/ammaridriz/argo/runs/*/scores.json`. The fixes are listed at the end of this section.

### 1. Grade estimate now

**A (range A− to A).** First critique: A− (range B+ to A). The draft moved up by about one step. A+ is within reach, but it needs the steps in part 4.

Reasons, against the central question (*accumulate experience after deployment while remaining reliable, controllable, and useful to people*) and the six learning goals:

| Goal | Evidence now | Grade on this goal | Change since 21 Nov |
|---|---|---|---|
| LG1 shift, online adaptation, forgetting | First real forgetting result: no replay vs replay −6.3 on the stream (range −9.7 to −3.3, n=331), all from one week (6 of 36 right in week 6; line B on 29 of 30, `runs/ext1-v4b-noreplay-r-full/log.jsonl`). The old-skills exam missed it (87/98 in weeks 0, 4, 8 for both). V4c-move loses old skills (80/98 vs 90/98, paired −10.2, range −18.4 to −3.1). Change exams with clean controls and an `end` round give backward transfer per change (Appendix C5). | Very good | up (was "no result") |
| LG2 compare memory types | Notebook vs weights vs both, on two new worlds. The answer is diagnostic: the notebook content is right (filter +11.5 vs B3 on ext-1, range 6.3 to 16.6; post-hoc but predicted), the small model of the planned stream runs follows only half of it (obey 51.3%, n=78, `results/brain2_obey_compare.json`), while an adapter trained without distractors follows 91.0% but is fooled by 92.3% (try 6b, n=78 and 39, `results/brain2_try6b_gates.json`; in a post-hoc ext-1 stream run with the note rule it said "no ship" on 236 of 277 emails), and the only habit that reached the weights was the wrong one ("decline Parana": 20/24 declines, 0/26 ships at round `end`). | Very good | up |
| LG3 test-time, in-context, meta-learning, agents | Section 7.2 now uses the course terms: notebook = test-time learning without gradients (Reflexion), made-up-note training = learning to read context, and the obey test decides whether it works. | Good | up (was "weak tie") |
| LG4 benefits and risks of updating systems | Measured: wrong corrections damage about 7 later emails each on ext-1 without undo, about 1 with a weekly undo by id (p = 0.05, `results/control_test.json`). The no-replay collapse is a measured risk of updating, and the label-free alarm caught it (0 of 30 accepted in week 6). Still no person outside the team. | Good | up (was "discussion only") |
| LG5 design and prototype | Full loop, 3 worlds, 24 more jobs, 0 guard kills, peak 4.75 GB (`runs/ext-guard.log`). | Excellent | same |
| LG6 communicate | Reframed title and abstract match the evidence; 12 figures cited from `results/paper/`; predictions with hits and misses reported. Still at the top of the length target (about 5,700 words with headings) and the disclosure and contribution lines are open. | Good to very good | up |

Why it is an A and not yet an A+:
1. **The central claim still rests on a post-hoc extra.** The planned systems do not beat B3 in any world (V2-r −0.3, V4a-r −5.4, V4c-r −2.4 on ext-1; `docs/STATUS_EXT.md`, section 4). The filter's design is post-hoc, and it does not replicate clearly on the stream of ext-seed2 (+3.9, range −0.6 to 8.4, n=308). The predictions make this much stronger than a plain post-hoc result, but a careful reader will still ask "is the filter learning?". It is clear on the change exams of both worlds (+15.8 and +12.8, n=600 each), and that is the line to lead with.
2. **The forgetting result is one event, in one world, with one seed.** It is the best planned-system result, and it has no replication (no seed2 V4b run, `configs/jobs_ext.yaml`).
3. **"Useful to people" has no person in it.** The control test uses a simulated wrong operator and a fake ranker. The expert calls (K16) have not happened.
4. **Reproducibility is not yet clean.** The ext runs carry five commit stamps, two with "+dirty"; several numbers in the paper (Appendix C5, the Parana split, the week-6 counts) come from scratch scripts that are not in the repo; the compare tool returns n=0 for change rounds (`src/argo/eval/metrics.py`, `compare_runs`).
5. **The pre-registration has two small holes.** (a) V2-r on ext-1 started at 23:36:58 and finished at 23:54:07, before the predictions commit at 00:09:37 (`runs/ext/queue.log`, `git log 666a7ad`). (b) The predictions used smoke runs on ext-1 weeks 1 and 2 (85 of the 331 test emails, E5 and E6 in `PREDICTIONS_EXT.md`). Both are now stated in the paper; they lower the confirmatory weight a little but do not break it, because the filters and every later job started after the commit.

### 2. What moved since the first critique

| First critique item (Section 2) | Status 22 Nov | Evidence |
|---|---|---|
| 1. Predictions before results | **Done.** 21 of 23 points and 39 of 48 change-exam cells hit (41 at whole-point rounding); only 15 of 34 verdicts right. All misses are reported. | `docs/writeup/PREDICTIONS_EXT.md` (commit `666a7ad`), `docs/STATUS_EXT.md` section 9, paper 6.7 and Appendix D |
| 2. Reframe around the real finding | **Done.** Title: "stores the right lessons but cannot use them". | `PAPER_DRAFT.md`, title, abstract, Section 1 |
| 3. Measured control experiment | **Done (post-hoc, not predicted).** | `results/control_test.json`, `results/paper/F9_control_test.png`, paper 6.5 |
| 4. Error analysis | **Done** for the night run and ext-1. | `results/error_analysis.json`, `results/error_analysis_ext1.json`, paper 6.6 |
| 5. Shuffle test on ext and same-email obey test | **Done.** V2-r keeps 65.6% with shuffled rows (paired −3.9, range −6.9 to −0.9); try 4 vs try 5 vs try 6b on the same 117 emails: obey 51.3% vs 26.9% vs 91.0%, fooled 15.4% vs 10.3% vs 92.3%. | `runs/ext1-v2r-shuffled-full`, `results/brain2_obey_compare.json`, `results/brain2_try6b_gates.json` |
| 6. Course concepts by name | **Done.** Lectures 1, 2-3, 5, 6, 7, 8, 9-10; Lecture 1's five questions answered in 7.6. | paper Sections 2 and 7 |
| 7. Figures in the text, length | **Mostly done.** 12 figures cited; about 5,700 words with headings (was about 9,300). | `results/paper/index.txt` |
| 8. Clean rerun, AI log, contribution lines | **Not done.** AI disclosure stays a placeholder (Ammar's decision, final touch). | paper, `[[TEAM]]` markers |

New since the first critique and not asked for: the replication world ext-seed2 (6 systems, one run each), the V4c-move old-skills loss, the "decline Parana" habit with its decline/ship split, and the alarm catching the week-6 collapse.

### 3. Things a grader will still poke at

- **"The brain reads the money."** It follows the rank column, which the shuffled rows still carry (`results/paper/ext1_F2_position_test.txt` says so). Fixed in the status page and slides on 22 Nov; keep saying "follows the rank label", never "reads the numbers".
- **The alarm is noisy.** Besides the real changes it also fired in ext-1 weeks 7 and 8 for B4 and in week 8 for V4a-filter-r and V4b-replay-r (`alarm` in each `scores.json`). Fixed in paper 7.5.
- **Replay "wins" only because no replay broke once.** At the end both are equal (change round `end`: 0.0), and replay is itself clearly a little below B3 (−2.1, range −3.6 to −0.6). Say "replay prevented a one-week collapse", not "replay improves learning".

### 4. The top 5 steps to A+ (before the talk on 1 or 3 Dec and the writeup on 11 Dec)

Effort: S = under 2 hours, M = half a day, L = a day or more. Laptop time is the model runtime from `runs/ext/queue.log`.

1. **Replicate the forgetting result, with predictions committed first.** (Owner: Anton, with Ammar running the queue. Effort: M; about 50 min laptop for seed2 V4b replay + no replay, plus about 22 min per extra no-replay seed on ext-1. Before the talk.)
   Write and commit one short prediction file first (for example "no replay below replay on the stream, clear; one or more collapse weeks"). Then run seed2 V4b replay and no replay, and ext-1 V4b no replay with 2 more seeds. Add the old-skills exam every week (small harness change, S) so the exam can see a short collapse. This turns the best planned-system result from one event into a pattern, or honestly shows it was a one-off. Use a strong charger (`docs/STATUS_EXT.md`, section 11).

2. **Put a person in the loop for "controllable and useful to people".** (Owner: Paul. Effort: M. Talk: one slide; paper: by 11 Dec.)
   Two expert calls (K16) about whether the simulated desk and its rules are realistic, and one 20-minute session where a shipping person (or a classmate playing operator) reads the ext-1 notebook of V4a-r (94 entries, `runs/ext1-v4a-r-full/scores.json`, `costs.notebook_final`), finds three planted wrong corrections and retires them by id. Report time taken and how many they found. This is small, but it is the only human evidence for the central question, and it makes the control test (6.5) more than a simulation.

3. **Make every paper number re-checkable from the repo.** (Owner: Ammar. Effort: M. Before the talk.)
   (a) Fix `compare_runs` to use `rows_of()` so `--split change@own` works, and add a test. (b) Move the scratch analyses into `scripts/` with outputs in `results/`: backward transfer per change (Appendix C5), the Parana decline/ship split, the week-6 line-B counts, the alarm table. (c) Rerun the headline runs from one clean commit (B3, B4, V2-r, V4a-r, V4a-filter-r, both V4b on ext-1; about 2 h laptop) or list the exact diffs between the five commit stamps. A grader who reruns one number and gets it is worth a lot.

4. **Lead with the cleanest confirmatory result and cut to length.** (Owner: Ammar writes, Paul and Anton each review two sections. Effort: M. Writeup by 11 Dec, story by the talk.)
   In the abstract and the talk, lead with the change exams: filter vs B3 +15.8 (ext-1) and +12.8 (ext-seed2), both clear, n=600, predicted before they ran; then the stream gain that does not replicate clearly. Cut Section 7.6 or the setup paragraph of 6.5 to get under 5,500 words. Each person writes their own contribution line (syllabus, "Collaboration"). Ammar writes the AI-use disclosure as planned.

5. **Explain-back session and talk rehearsal.** (Owner: all three; Paul and Anton explain, Ammar checks. Effort: S to M, about 2 hours. Before 1 Dec.)
   The syllabus says "Do not submit AI-generated text, code, or analysis that you cannot explain." Each person explains back, without notes: the wall between public and hidden data (`tests/test_wall.py`), the paired bootstrap, the shuffle test and why the rank column is a caveat, the obey test, the week-6 collapse, and the control test. Then one timed rehearsal with 3 figures only (`results/paper/ext1_F1_stream_top1.png`, `results/paper/ext1_F7_forgetting.png`, `results/paper/F9_control_test.png`). In the Q&A a grader will ask "why does replay win?" and "is the filter learning?"; have one-sentence answers ready (part 3 above).

Optional if laptop time is left: a try 6 brain with the training mix fixed ("blocked customer" as often as its distractor twin, `docs/plans/brain-reads-numbers.md`). It could give the first planned version that reads its notebook, but it is L effort, needs its own gate and prediction, and should not delay steps 1 to 5.

### 5. Fixes made on 22 Nov by the number check

All in `docs/STATUS_EXT.md`, `docs/tuesday/slides.md` and `docs/writeup/PAPER_DRAFT.md`. Everything else checked out.

1. **Prediction timing (all three files where it is claimed):** V2-r on ext-1 was running when the predictions were written and finished at 23:54:07, before the commit at 00:09:37 (`runs/ext/queue.log`). "Committed before any model result existed" and "before any of these jobs had finished" were wrong; now stated, with V2-r ext-1 marked as weaker evidence.
2. **Change-exam cells:** 41 of 48 → 39 of 48 on unrounded values (V4a-r closes clean control 71.9 vs range 72-95; V4c-r Delta Fert clean control 95.2 vs 70-95); "41 at whole-point rounding" kept as a note. "6 of 7 misses better" → "7 of 9".
3. **Shuffle test wording:** "reads the money / reads the numbers" → "follows the rank column" (status page, slides); cross-world contrast with the night −51.9 labelled as two paired tests in different worlds.
4. **Error analysis:** "V2-r misses exactly the rule emails" → 99 of 101 (2 pure-calculator "no ship" misses); "the same 21 broken emails" → "breaks 21 emails"; paper now counts the 4 written-rule misses left under the filter.
5. **Control test:** "rule-mistake count barely moves" was wrong for ext-1 (it falls from 30 to 14.6); "damages about 7" now says p = 0.05 (9.0 at p = 0.10).
6. **Alarm (paper 7.5):** "once in a week with no dated change" → it also fired in ext-1 weeks 7 and 8 for several systems.
7. **Backward transfer:** "the largest gain" → "one of the largest" (V4c-move-r +32 vs V4c-r +28); V4c-move-r Parana clean control −30 → −29 (97.1 → 67.6).
8. **seed2 order prediction:** the paper justified the miss with a change-exam difference; now it uses the stream points and the paired stream ranges (both not clear).
9. **Smaller labels:** obey test emails are Paul's dev emails, not ext; abstract now marks the rank column and the control test as post-hoc; job-23/24 "added at 23:51" had no source, now "first in `666a7ad`"; "both reopenings" → "all three worlds"; seed2 "learned" line now names B4.

### 6. Addendum, later on 22 Nov: step 1 of part 4 (forgetting replication) is done, and it failed

Note on numbering: the task list for this pass called this "step 2"; in part 4 above it is step 1 ("Replicate the forgetting result"). Sources: `runs/seed2-v4b-replay-r-full`, `runs/seed2-v4b-noreplay-r-full`, `runs/ext/queue_seed2_v4b.log`, `results/extra_analyses.json`, `docs/STATUS_EXT.md` section 4 ("Forgetting replication").

- **What ran:** V4b replay and no replay on ext-seed2, 05:32 to 06:11, both exit 0 (`runs/ext/queue_seed2_v4b.log`). Run stamps `138e279` and `75f2c97`; `src/` and `configs/` are the same as the clean commit `90227c6` apart from the job file (`git diff --stat 90227c6 75f2c97`).
- **What was not done from the step:** no prediction file was committed first, no extra ext-1 seeds, no weekly old-skills exam. So the replication is a plain check, not a pre-registered test.
- **Result:** replay minus no replay on ext-seed2: stream +0.6 (−1.3 to 2.3, n=308), weekly +1.4 (−1.9 to 4.7, n=214), change@own −1.2 (−2.5 to 0.0, n=600), change@end 0.0 (−0.6 to 0.6, n=500). No collapse week: in week 6 the no-replay brain got 31 of 36 right, like replay, and chose line B on 0 of 29; its worst week was week 2 (22 of 34 against 24 of 34). On ext-1 it was +6.3 (3.3 to 9.7, n=331), all from the week-6 collapse. **The forgetting effect does not replicate. It is one event in one world.** The only clear difference on ext-seed2 points the other way and is small: on the old-skills exam replay rises to 82/89 after week 8 while no replay stays at 78/89 (+4.5, 1.1 to 9.0); no replay does not fall below its own start.
- **What changed in the texts:** paper abstract, 6.3 (new title and a seed2 table), 6.7, 7.4, 7.5, 8, 9 and Appendix C2/D; `docs/STATUS_EXT.md` read-this-first, sections 3, 4, 6, 9, 10, 12, 13; slides now lead with the filter's change-exam gain in both worlds (+15.8 and +12.8, n=600 each) and caveat the −6.3; questions.md asks how to report a non-replicated effect.
- **Effect on the grade estimate:** it stays **A (range A− to A)**, but for a different reason. LG1 drops from "very good" to "good": the paper no longer has a stable forgetting result, only a documented one-off collapse, a retention exam that was too sparse to see it, and V4c-move's old-skills loss (one world). Two things gain: honesty and method (LG6 and "fair evaluation", Lecture 8) — the team replicated its best planned-system result and reports the failure instead of hiding it, which a grader rewards. The A+ case now rests on steps 2 to 5 (person in the loop, clean reproducibility, leading with the change-exam result, explain-back). Do not spend more laptop time on forgetting unless the team wants a frequency estimate (2 or more ext-1 no-replay seeds, 17 to 22 min each); that is optional.

