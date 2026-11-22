# Instructor critique of the Argo final project draft

Written 21 Nov 2026 by Claude, playing the INFO 290T instructor. It grades the draft against the syllabus. Read with: `docs/writeup/PAPER_DRAFT.md`, `docs/writeup/GAP_ANALYSIS.md`, `results/paper/`, `docs/STATUS.md`.

Rules for this page:
- Every number names its file. Numbers from the ext queue, which is still running, are written as `[[EXT: ...]]`.
- "Fixed" means I changed `PAPER_DRAFT.md` myself. Section 7 lists every fix.
- Grading standard: the syllabus (`/Users/ammaridriz/Desktop/bcourses/syllabus_official.md`). Its central question is: *how can AI systems accumulate experience after deployment while remaining reliable, controllable, and useful to people?* It names six learning goals (LG1 to LG6) and three project forms.

---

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
