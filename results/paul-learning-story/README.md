# Argo: show adaptation, then investigate context use

Read-only reanalysis of the existing full-system runs, 29 Nov 2026. No new model run, training or sealed exam access. New analysis files live on `paul/context-experiments`; Ammar's implementation and deck are unchanged.

**Latest PDF:** Paul supplied a newer deck after this analysis. It already contains the weekly curve and skill/facts distinction. See [the updated slide-by-slide review](LATEST_DECK_REVIEW.md); it supersedes assumptions here about the current slide order.

**Main conclusion:** The existing system already provides evidence of learning over time. Make that evidence visible first. The context diagnostics are a coherent next question, but they do not establish an optimal architecture.

## 1. What was verified

`scripts/paul_learning_story.py` joins each saved stream decision to the look-world truth through `Course`, uses the existing rule exclusions, and checks its counts against each saved `fresh_scores.json`. The same 322 request IDs are compared across all five systems. For the three new rules, the first correction and every later request ID match across systems. Counts are therefore paired on the same requests.

| System | Whole stream correct /322 | Delta correct /91 | Safe cases broken /231 | Correct after first correction /59 | Old-rule stream correct /29 |
|---|---:|---:|---:|---:|---:|
| Frozen | 259 | 28 | 0 | 0 | 28 |
| Notes | 318 | 88 | 1 | 59 | 29 |
| Weights + replay | 290 | 65 | 6 | 37 | 28 |
| Notes + weights | 318 | 88 | 1 | 59 | 29 |
| Weights without replay | 239 | 51 | 43 | 37 | 14 |

The notes and combined systems make the same choice on all 322 counted stream requests. This does not prove their weights contain the same knowledge. Removing the notes from the combined system was not tested.

The 59 cases are later requests concerning the three new rules: 19 port-closure, 27 scrubber-restriction, 13 customer-block cases. The first corrected decision is excluded from those 59, rather than counted as a successful learning result. Counts of 19 and 13 are too few to trust alone. The 29 old-rule cases are 20 age-limit and 9 ballast cases, not a separate before/after cohort.

![Adaptation after feedback](adaptation.png)

**How to read the chart:** zero is immediately after the first correction for each rule. Lines count further wrong decisions. A flat zero line means the system does not repeat an error on the later relevant requests. Frozen continues making errors. Notes stay at zero; weights with replay make 22 further errors across the three rules. Those include both delayed adaptation and wrong refusals, not just exact repetition of the original mistake. Request index is not elapsed time: weights update weekly, notes update immediately. This compares the deployed update policies, not equal-frequency updates.

**Do not say:** accuracy increased from 80% to 99% over time. 259/322 and 318/322 are results of different systems on the full stream. Say: feedback-aware notes outperform the frozen counterfactual, and after the first correction the later relevant decisions were right in this stream.

## 2. A genuine fixed-cohort retention curve

The raw grid logs contain the same request IDs in all eight rounds. We selected the same 27 old-rule delta probes (12 age, 15 ballast) in every run and recomputed correctness directly. These probes receive no feedback. No changing weekly denominator or easier later mail mix is responsible for the plotted changes.

| System | End week 1 /27 | End week 3 /27 | End week 8 /27 |
|---|---:|---:|---:|
| Frozen | 21 | 21 | 21 |
| Notes | 22 | 27 | 27 |
| Weights + replay | 22 | 17 | 17 |
| Notes + weights | 22 | 26 | 27 |
| Weights without replay | 17 | 5 | 5 |

![Retention and unwanted damage](retention.png)

These are small, selected development probes, not 216 independent observations. Week 1 is already after the first week of adaptation, not the untrained checkpoint. Performance on an old task can change because of other new restrictions, prompt interactions or broad refusal behavior. Do not claim that a low old-task score proves a specific fact was erased from weights. In particular the existing main analysis reports question-1 refusal collapse in the no-replay run. Replay mitigates damage here; it does not eliminate it.

## 3. One real example tells the learning story

All records, notes and subsequent choices are copied into `evidence.json` under `worked_example`.

- **7 Oct, 10:59, REQ-01531:** Argo offers AB-07. The operator says Alexandria is closed. The system writes that sentence to `port:EGALY#1`.
- **7 Oct, 13:42, REQ-01536:** a new request has several feasible ships. The saved port note is retrieved; Argo declines and the operator accepts. This is a new decision, not replaying the original answer.
- **5 Nov, 13:32, REQ-01811:** Alexandria has reopened, but Argo still declines using the old closure note. The operator corrects it; the system adds `port:EGALY#2`, saying the port has reopened.
- **6 Nov, 08:46, REQ-01818:** Argo offers Norrland Star and the operator accepts. Both the closure and reopening notes are in the recorded context. The next eight counted reopening cases after the first correction were right in the notes run (n=8, too few to trust alone; reported in the existing main analysis).

This illustrates acquiring a rule, applying it to a new request, then adapting when it becomes outdated. It is system-level learning through external memory. No online weight update is required for R2. It is not autonomous rule discovery: the operator states the rule and the key-based filing places it on the appropriate card.

## 4. Why the context question belongs in the story

There is a real failure in the main system, beyond our separate synthetic microtasks:

**REQ-90393, change exam, own-date round, 12 Nov:** the request is blocked by the Delta Fert rule. The model receives the customer block, Alexandria's old closure and the reopening note. It answers question 1 with yes (P(yes)=0.935347) and eventually offers AB-01; the correct answer is no ship. The same error occurs at the end round. Decisions and questions are copied into `evidence.json` under `context_failure`.

The relevant customer restriction is visibly in the prompt. This is not evidence of a missing retrieval result; it is evidence that retrieving the right note does not guarantee applying all constraints. The co-occurrence of reopening and customer-block notes does not alone prove which note caused the error. A controlled counterfactual is needed for that.

This makes the narrative coherent:

1. We built a system that learns from operator feedback.
2. We compared where new business knowledge is kept.
3. Context updates adapted effectively in this synthetic stream; weights adapted less reliably under weekly training.
4. We then investigated what makes context usable: relevant scope, old versions, interacting rules and the information contained in feedback.

The preliminary context study is in `results/paul-context-study`. It uses a different, weaker adapter and structured synthetic microtasks. Entity cards improve aggregate accuracy and shorten prompts, but increase false allowances; current-version filtering has no accuracy gain there. Clarification helps under a supplied hypothesis menu and perfect simulated answers. None establishes the best context architecture for the full Argo system.

## 5. Recommended five-minute storyline

Keep five main slides. Make adaptation the visual center rather than adding more result tables.

| Slide | Main claim | Visual / evidence | Approx. speech |
|---|---|---|---:|
| 1 | Shipping rules change; can feedback improve future decisions? | One request and one operator correction. Introduce the simulated company. | 35 s |
| 2 | Train the reading skill once; compare where new rules go. | Calculator -> request/ship checks -> choice -> operator -> cards immediately / LoRA weekly. Same initial practised model. | 55 s |
| 3 | In this stream, notes stopped errors after one correction. | Adaptation chart or one enlarged panel; 59/59 vs 37/59 vs 0/59; safe damage 1 vs 6 vs 0. Add the closure/reopening example orally. | 80 s |
| 4 | Finding a note is not enough: scope and interacting rules matter. | Real Delta Fert + reopened-port failure. Small labelled exploratory context result if time permits; do not present it as the full-system winner. | 50 s |
| 5 | Fast memory updates worked here; reliability and generalization remain open. | Retention inset: replay reduces damage but is imperfect. State one development world, explicit operator reasons, key-based filing, no sealed final run. | 50 s |

270 seconds of main speech leaves 30 seconds for title, transitions and close. Move the watching-night scaling study to backup if using this flow. It remains useful evidence about sample efficiency and shortcuts, but its reason-labelled targets should not be described as learning solely from untouched sent emails.

**Suggested thesis:** “We trained a model to apply business rules, then studied how a shipping assistant can adapt when those rules change. External memory enabled rapid adaptation in our simulated stream; weekly parameter updates were less reliable. Our follow-up analysis shows that reliable memory requires both relevant retrieval and correct use of overlapping rules.”

This is not “fine-tuning is unnecessary”: the context model also received 6,000 practice examples before the stream. It is not “weights are proven best for stable habits”: that general claim was not established here.

## 6. The one useful additional experiment, if the current adapter is available

Do a narrow context-selection ablation, not a new four-system project with new operator semantics:

- Use Ammar's exact current adapter, thresholds, calculator and public facts.
- Reuse saved R2 memory snapshots available before each decision. Keep identical memory content and correction timing across conditions; only context selection changes.
- Compare existing matching cards against all stored cards. Optionally add scope-aware current-version selection that never lets a port reopening erase a customer block.
- Score final ship/no-ship choice on the same development probes and controls. Record wrong allowances, wrong refusals and tokens. If using overlapping repeated probes, report per-snapshot results and do not pretend they are independent samples.
- Include conflict cases identified here as explicitly post-hoc diagnostics, not an untouched final benchmark. Do not choose a winner on them and present the same set as final validation.
- No new bulk dataset is needed. Current adapter weights are not available in this checkout, so this matched-model ablation has **not** run.

For a one-day deadline the completed reanalysis and clearer slides are the deliverable. This extra run is useful if integration is straightforward; it is not a prerequisite for telling the evidence-backed story.

## 7. Reproduce and inspect

```bash
PYTHONPATH=src python scripts/paul_learning_story.py
```

Requires the existing look world `data/worlds/ext-1`, saved fresh-run logs, project Python dependencies and matplotlib. No model is loaded. `stream_decisions.csv` has one row per run/request (1,610 rows). `evidence.json` contains source hashes, matched request IDs, fixed-probe counts and the worked examples.

Checks: direct recomputation matched all five saved headline scores; shared request IDs and fixed old-rule probe IDs asserted; two hand-computed curve tests plus four existing context-study tests passed; repository lint passed. The previous full-suite attempt remains at 333 passed and 3 unresolved existing night-test failures. No claim of a fully green repository.

Source anchors: main-run branch `fresh/model-first` at b6eb029; talk branch `talk/final-presentation` at 848563d. The current talk already mentions 59/59 and the loop. The proposed improvement is visual emphasis and a better connection to context design, not claiming those ideas were entirely absent.
