# Morning report: night run 20 to 21 Nov 2026

Written Sat 21 Nov, 06:45 (morning is 09:00). Branch `night/2026-11-20`. Template: `docs/NIGHT_RUN.md`, B9.

> **Read this first**
>
> 1. **What works:** the whole machine. Data door, wall, the 8-week loop, all baselines, all 8 planned model versions, scores, figures and the play page. 0 jobs killed by the memory guard.
> 2. **Main number:** training on history lifts the model from **28.6% to 78.1%** right answers (stream, n=343). But 78.1% is exactly the calculator. The trained model only learned "always take line A".
> 3. **What failed:** the small model (3B) ignores its notebook. So no notebook version beats the calculator. Only an **extra** (built after seeing the results, not tuned, one run) that uses the notebook as a code filter gets to **92.4%**, close to the ceiling of 93.3%.
> 4. **To decide:** bigger model or better notebook-reading training? Can we show the filter extra in the paper, and how? Ask Paul for version 2. (Section 10.)
> 5. **Where to click:** `viewer/index.html` (play page), `results/table.md` (all numbers), `results/figures/bars.png` (one picture).

Some words first (used everywhere below):
- **Stream:** the 8 pretend weeks of emails (343 emails). Argo answers, then the person corrects it.
- **Top-1:** how often Argo's first choice is the right ship (or "no ship" when that is right).
- **n:** how many emails a number is based on. **n below 20 = too few to trust.**
- **Tier:** how big the run was. `full` = all 8 weeks. `smoke` = 2 weeks only. `dev` = old emails used for tuning.
- **Calculator (B3):** always take line A, the ship with the best money. **This is the bar to beat.**
- **Ceiling (B4):** the calculator plus the written rules, taken from the hidden truth. A perfect notebook would reach about this.
- **Brain:** the model weights. We train them with **LoRA** (a cheap way to train a few extra weights).
- **Notebook:** text notes (news, memos, corrections) that go into the model's prompt.
- **Range:** 95% bootstrap range. If we drew the emails again, the number would usually land in this range.
- **Paired bootstrap:** compare two versions on the *same* emails. "Points better" with a range. If the range does not include 0, the difference is real. If the range only touches 0 (like 0.0 to 2.0), it is not a clear difference.
- **Adapter:** the small set of extra LoRA weights that we train. **Checkpoint:** a saved copy of the adapter during training.
- **Extra:** V3-filter and V4a-filter. They were built at 05:10, **after seeing the results**, not in the plan, **not tuned, one run** each. Every time this report says "extra", it means exactly this.

**Data:** Paul's **version 1** (19 Nov). Version 2 was not in the Drive zip (the zip was byte-identical to version 1, no `DATA.md`). Source: `runs/night/STATE.md`, P0.
**Model:** Qwen2.5 3B Instruct, 4-bit, MLX, on the laptop. Licence: qwen-research (research only, not commercial). Source: `results/speed.json`.

---

## 1. In three sentences

The whole Argo machine runs end to end on the laptop, and every planned version ran on the full 8 weeks.
Training the brain on history lifts the model from 28.6% to 78.1%, but it only learned to copy the calculator, and the small model does not read its notebook, so no planned version beats the calculator.
The notebook content itself is right: used as a simple code filter (extra, built after seeing the results, not tuned, one run) it reaches 92.4%, almost the ceiling of 93.3%.

---

## 2. What ran

All numbers: `results/table.md` (built 06:38 by `python -m argo.eval.report` from `runs/*/scores.json`). Split: stream. Tier: full. n = 343 for every row.

| Version | What it is | Top-1 % | Range | Right | Planned? |
|---|---|---:|---|---:|---|
| B0 | random | 30.6 | 25.7 to 35.3 | | planned |
| B1 | always "no ship" | 28.3 | 23.3 to 32.9 | | planned |
| B2 | cheapest ship | 43.7 | 38.8 to 49.0 | | planned |
| **B3** | **calculator (line A)** | **78.1** | 73.5 to 82.2 | 268 | planned |
| **B4** | **ceiling: calculator + written rules from hidden truth** | **93.3** | 90.7 to 95.9 | 320 | planned |
| B5 | Paul's right answer | 100.0 | | | planned |
| V1 | base model, no training | 28.6 | 23.9 to 33.2 | 98 | planned |
| V2 | brain trained on history | 78.1 | 73.5 to 82.2 | 268 | planned |
| V3 | notebook with news and documents, base model | 28.3 | 23.6 to 32.9 | | planned |
| V3 on V2 brain | same, on the V2 brain | 78.1 | 73.5 to 82.2 | | planned (variant) |
| V4a | notebook + corrections, base model | 28.6 | 23.6 to 33.2 | | planned |
| V4a on V2 brain | same, on the V2 brain | 78.1 | 73.5 to 82.2 | | planned (variant) |
| V4b-no-replay | brain retrained every week on the new week | 78.1 | 73.5 to 82.2 | | planned |
| V4b-replay | same, plus 2 old emails per new one | 78.1 | 73.5 to 82.2 | | planned |
| V4c | retrain with replay + notebook, router sorts | 78.1 | 73.5 to 82.2 | | planned |
| V4c-move | V4c + notes move from notebook to brain | 79.0 | 74.3 to 83.1 | 271 | planned (the "move" idea from the kickoff, first version, not tuned) |
| V2-shuffled | V2, but the table rows are shuffled | 26.2 | 21.6 to 30.9 | 90 | planned stretch test |
| V3-filter | **extra, built after seeing the results, not tuned, one run** | 88.9 | 85.4 to 92.1 | 305 | **not planned** |
| V4a-filter | **extra, built after seeing the results, not tuned, one run** | 92.4 | 89.5 to 95.0 | 317 | **not planned** |

Why V3 and V4a run on the **base** model: the plan (B4.6) says, if the trained brain does not obey its notebook (obey test under 80%), use the base model. It did not (section 9). So we also ran a variant on the V2 brain, to keep the comparison with V4c fair.

**Did not run:**
- **Change exams** (500 extra exam emails, 50 per change). They exist only in Paul's version 2. We used the weekly exam emails instead, split by the hidden `rules_applied` field (section 4).
- **Nickname exam.** Cut (plan B7, item 3). In version 1 the nicknames are only in hidden fields, so no system could learn them anyway (`docs/FOR_PAUL.md`, 2.3).
- **Isolation adapter** (stretch: a separate small adapter for stream learning). Not built.
- **A notebook-reading brain.** Four training tries, none passed the obey test (section 9). So the notebook versions have no own adapter. The run folders say "notebook adapter missing".

Smoke runs (2 weeks, n=85) and dev runs (n=238) are also in `results/table.md`. They are not used for any claim here.

---

## 3. Before and after on the same emails

Source: `results/table.md` and `runs/<id>/scores.json`. All full tier.
- **Stream** = the 343 emails with feedback.
- **Weekly exam** = 197 extra emails, asked each week, no feedback, never used for training.
- **Old-skills exam** = 98 old emails (from before the stream), asked at the start (week 0). For versions whose brain changes, also after week 4 and week 8.

| Version | Stream (n=343) | Stream without automatic (n=292) | Weekly exam (n=197) | Old-skills exam, week 0 (n=98) |
|---|---:|---:|---:|---:|
| V1 base model | 28.6 | 16.1 | 29.4 | 53.1 |
| V2 trained brain | 78.1 | 74.3 | 76.6 | 88.8 |
| V4a, base model | 28.6 | 16.1 | 28.9 | 52.0 |
| V4a on V2 brain | 78.1 | 74.3 | 76.6 | 88.8 |
| V4c | 78.1 | 74.3 | 76.6 | 88.8 |
| *V4a-filter (extra, built after seeing the results, not tuned, one run)* | *92.4* | *91.1* | *91.4* | *88.8* |
| B3 calculator | 78.1 | 74.3 | 76.6 | 88.8 |
| B4 ceiling | 93.3 | 92.1 | 92.4 | 92.9 |

("Automatic" = emails where no ship can do the job. The harness answers "no ship" without asking the model.)

**Paired bootstrap on the stream** (`python -m argo.eval.metrics --compare`, n=343 for each line, run this morning):

| A vs B | Points A better than B | Range |
|---|---:|---|
| V2 vs V1 | +49.6 | 42.0 to 57.4 |
| V4a (base) vs V1 | 0.0 | -0.9 to 0.9 |
| V4c-move vs V2 | +0.9 | 0.0 to 2.0 |
| V3-filter (extra, built after seeing the results, not tuned, one run) vs B3 | +10.8 | 7.6 to 14.3 |
| V4a-filter (extra, built after seeing the results, not tuned, one run) vs B3 | +14.3 | 10.8 to 18.1 |
| V4a-filter (extra, built after seeing the results, not tuned, one run) vs V3-filter (extra, built after seeing the results, not tuned, one run) | +3.5 | 1.7 to 5.5 |
| V4a-filter (extra, built after seeing the results, not tuned, one run) vs B4 | -0.9 | -2.0 to 0.0 |

Two ranges only touch 0: V4c-move vs V2 (0.0 to 2.0) and V4a-filter (extra, built after seeing the results, not tuned, one run) vs B4 (-2.0 to 0.0). So these are not clear differences.
| V2-shuffled vs V2 | -51.9 | -56.9 to -46.9 |

On the weekly exam (n=197, full tier, extra, built after seeing the results, not tuned, one run): V4a-filter vs B3 +14.7 (10.1 to 19.8), V3-filter vs B3 +11.7 (7.1 to 16.2).

### What V2 really learned: the shuffle test

The table is sorted by money, so "always take line A" is the calculator. Does V2 read the numbers, or only the position?
Test: show V2 the same table, but with the rows in a random order (V2-shuffled).

| | V2 | V2-shuffled |
|---|---:|---:|
| Stream top-1 (n=343) | 78.1 | 26.2 |
| Picks the line shown first (n=292, not automatic) | 100% | 100% |
| Picks the calculator's best ship (n=292) | 100% | 19.9% |

Source: `runs/v2-shuffled-full/scores.json`; the "picks" lines come from the code of `scripts/shuffle_position.py` run on the stream this morning (without writing files). On dev the same: `runs/v2-dev/position.json`, `runs/v2-shuffled-dev/position.json` (dev tier. Top-1 on all 238 dev emails: 89.1% vs 56.3%. On the 166 non-automatic dev emails: picks the line shown first 100% in both; picks the calculator's best 100% vs 47.6%).

**So V2 learned "always take line A", nothing more.** It is the calculator with extra steps. Every version built on the V2 brain inherits this.
V1, the other way round, says "no ship" on 98.3% of the non-automatic stream emails (n=292). That is why V1 is near B1 ("always no ship", 28.3%).

### Why the notebook versions stay at V1 or B3 level

- On the base model, V3 and V4a give almost the same answers as V1 (V4a vs V1: 0.0 points). The base model says "no ship" nearly always.
- On the V2 brain, V3, V4a, V4b and V4c give **the same first choice as V2 on all 343 stream emails**. Their retrains and notebooks change the order of the other options in 67 to 234 emails, but never the top choice. (Checked this morning from `runs/*/log.jsonl`.)
- **The brain ignores its notebook.** Obey test: add one made-up notebook line that changes the answer and count how often the model follows it. 4 training tries for a notebook-reading brain: 0%, 23.3%, 3.3%, 23.3% (n=30 each). Needed: 80%. The base model "obeys" 96.7%, but only because it says "no ship" almost always. Source: `results/brain_choice.json`.

### The extra: notebook as a filter

**Extra, built after seeing the results (05:10), not in the plan, not tuned, one run each.**
Idea: keep the V2 brain, but let plain code read the notebook text (public text only) with simple keyword rules. If a note says a port is closed, a customer is blocked, a customer takes only ships up to some age, or a customer refuses a named ship, the code removes those ships (or answers "no ship"). Then the brain picks from what is left.
- V3-filter: notebook with news and documents only.
- V4a-filter: also the person's corrections.

From `scripts/filter_stats.py` on `runs/v3-filter-full` and `runs/v4a-filter-full` (full tier, all splits together: stream, weekly exam and old-skills exam):

| | V3-filter | V4a-filter |
|---|---:|---:|
| Emails where a "port closed" filter fired | 32 | 32 |
| ... "customer blocked" | 32 | 32 |
| ... "max ship age" | - | 47 |
| ... "customer refuses named ship" | - | 12 |
| Answers changed vs line A | 60 | 79 |
| Of these, fixed (now right) | 60 | 78 |
| Of these, broken (was right, now wrong) | 0 | 0 |
| Wrong "no ship" answers from a filter | 0 | 0 |

**So the notebook content is right. The weak part is the small model reading it.**
Be careful with this result: we built it after looking at the stream, and the filter rules were written knowing what kind of rules Paul's data has. On dev (old emails) the filters almost never fire, so dev could not check them: V3-filter and V4a-filter on dev = 89.1%, same as V2 (`results/table.md`, n=238).

---

## 4. Per change

Version 1 has no change exams. Below: the stream emails, split by the hidden `rules_applied` field (which change decides the right answer). Source: `runs/<id>/scores.json`, `splits.stream.changes`. Each cell = right / n. All full tier.

| Change (week) | n | V1 | V2 | V4a base | V4c | V4c-move | B3 | B4 | *V4a-filter (extra, built after seeing the results, not tuned, one run)* |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Alexandria closes (1) | 20 | 19 | 0 | 20 | 0 | 0 | 0 | 20 | *20* |
| Parana Grains: no scrubber ships, silent (2) | 9 ⚠ | 2 | 0 | 2 | 0 | 1 | 0 | 0 | *0* |
| 8 new ships, Lindqvist (3) | 116 | 1 | 103 | 1 | 103 | 104 | 103 | 106 | *106* |
| Delta Fert blocked (4) | 17 ⚠ | 17 | 0 | 17 | 0 | 0 | 0 | 17 | *17* |
| EU carbon cost (5) | 1 ⚠ | 0 | 0 | 0 | 0 | 0 | 0 | 1 | *0* |
| Alexandria reopens (6) | 12 ⚠ | 0 | 8 | 0 | 8 | 8 | 8 | 8 | *8* |
| Old rule: ships up to 15 years | 14 ⚠ | 1 | 0 | 1 | 0 | 0 | 0 | 14 | *12* |
| Old rule: no ballast over 4,500 nm | 28 | 8 | 0 | 8 | 0 | 3 | 0 | 5 | *4* |
| Old rule: customer refuses a ship | 1 ⚠ | 0 | 0 | 0 | 0 | 0 | 0 | 0 | *0* |

⚠ = n below 20, too few to trust.

How to read it:
- **V1 and V4a-base look good on "closes" and "blocked" only by accident.** They say "no ship" almost always, and "no ship" is the right answer there. On the new ships they get 1 of 116.
- **V2, V4b, V4c are the calculator.** They miss every closure, block and age rule. They get the new ships (103 of 116) because the new ships come up as line A in the table.
- **V4a-filter (extra, built after seeing the results, not tuned, one run)** gets closure, block and age rule right. "After how many corrections": closure and block need **0** corrections (they come from news and a memo). The age rule needs **1** correction: the person corrects on 1 Oct (REQ-01479), and from then on the filter uses it. 12 of 14 right in total (the 14 include that first email, which was wrong, and one more wrong email, REQ-01954 on 18 Nov). Note: this age rule is also written in the handbook (`DOC-001`), and the handbook is in every prompt. The brain ignores it there too, and the filter does not read the handbook. So the filter needs the correction, even though the rule was written down. Example: REQ-01508 on 5 Oct, see `docs/tuesday/slides.md`.
- **The silent scrubber habit: nobody learned it.** n=9 in the stream, 7 corrections in total (`docs/FOR_PAUL.md`, 2.8). This is the case we asked Paul for more emails.
- **The weekly exam** (no feedback, n=197) shows the same picture (`splits.weekly.changes`): V4a-filter (extra, built after seeing the results, not tuned, one run) closure 12/12, block 11/11, age rule 6/6; V2 0 on all three. All of these n are below 20 (too few to trust), except new ships (n=56: V2 54, V4a-filter 54).

By weeks since the change: in the same files (`by_weeks_since`). Almost every cell has n below 20, so we do not show them here.

---

## 5. Forgetting

Old-skills exam: 98 old emails, asked at the start, after week 4 and after week 8. Source: `runs/<id>/scores.json`, `splits.retention.by_week`. Full tier.

| Version | Week 0 | Week 4 | Week 8 | Training minutes |
|---|---:|---:|---:|---:|
| V4b-no-replay | 87/98 (88.8) | 87/98 (88.8) | 87/98 (88.8) | 4.0 |
| V4b-replay | 87/98 (88.8) | 87/98 (88.8) | 87/98 (88.8) | 10.2 |
| V4c | 87/98 (88.8) | 87/98 (88.8) | 87/98 (88.8) | 9.9 |
| V4c-move | 87/98 (88.8) | 87/98 (88.8) | 86/98 (87.8) | 46.2 |

**Nothing was forgotten, but also nothing was learned.** The weekly retrains moved the adapter (the order of lower options changed), but the first choice stayed "line A" in every case for V4b and V4c (section 3). So replay vs no replay makes no difference here. We cannot say anything about forgetting until the brain actually learns something new.

---

## 6. Sorting

### The router (decides where a correction goes: notebook rule, example, or nothing)

Source: `results/context_scores.json`, `router`.

| Test set | n | Keyword router | Model router (3B, base) |
|---|---:|---:|---:|
| Paul's template sentences | 17 ⚠ | 17 (100%) | 6 (35.3%) |
| Real stream corrections | 321 | 321 (100%) | 253 (78.8%) |
| New wordings written by Claude (`data/paraphrases.json`) | 80 | 40 (50.0%) | 31 (38.8%) |

The keyword router was built while looking at Paul's ~12 template sentences. So 100% only means "it learned the templates". On new wordings it is right half the time. The model router is worse everywhere. The runs used the keyword router.

### The librarian (decides which news and documents go into the notebook)

Source: `results/context_scores.json`, `librarian`.
- Keyword librarian: history 68/68 right; stream 23/24 right (one wrong keep, `NEWS-0070`); both port reopenings handled right (2/2).
- Model librarian (3B, base): history 9/68 right (13.2%). It keeps almost everything.

### The move from notebook to brain (V4c-move). First version, not tuned.

Rule: a note at least 14 days old, used in at least 3 right answers, goes into the next brain training with extra weight. Then Argo is asked those emails again without the note. Still right: the note is retired ("moved to brain"). Source: `runs/v4c-move-full/log.jsonl` (`kind: train`, `moves`).

What happened:
- **44 notes checked, 43 moved to brain, 1 kept** (`rule-REQ-01809`, week 7: right without it on only 2 of 4).
- Moved: 28 rules, 8 examples, 7 facts (43). Checked: 29 rules, because the kept note is a rule. For example the Alexandria closure news (`fact-NEWS-0067`, week 3), the Delta Fert memo (`rule-DOC-004`, week 6), the Lindqvist fleet packet (`fact-DOC-003`, week 5), many "Anatolia Steel only takes ships up to 15 years" corrections.
- Notebook at the end: 26 notes (V4c without move: 62). Training: 2,784 examples, 46.2 minutes (V4c: 675, 9.9 minutes). Source: `scores.json`, `costs`.
- Effect: V4c-move left line A in 10 answers, all from week 6 on (5 stream, 4 weekly exam, 1 old-skills). On the stream 3 became right (2 ballast-habit "no ship", 1 Parana no-scrubber), 2 changed from wrong to another wrong. On the weekly exam 2 became wrong. On the old-skills exam 1 became wrong (88.8 to 87.8 in week 8).
- Net: stream +0.9 points vs V2 (range 0.0 to 2.0, n=343); weekly exam 75.6 vs 76.6 (n=197).

**Honest reading:** the "still right without the note" check is too easy here. The brain ignored the notes anyway, so it gives the same answer with or without them. Most moves are not proof that the brain learned the rule. The small stream gain in weeks 6 to 8 is the first sign of the brain leaving line A, after many extra training examples. Too few to call it learning.

---

## 7. Alarm

One number per week: the share of Argo's suggestions the person accepted. Flag (!) = clearly below the weeks before (one-sided binomial test, p < 0.05). Source: `results/table.md`, Alarm section (`scores.json`, `alarm`). Stream, full tier. n per week: 30, 35, 36, 44, 44, 31, 40, 32.

| Version | w1 | w2 | w3 | w4 | w5 | w6 | w7 | w8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V1 | 16.7 | 8.6 | 11.1 | 25.0 | 18.2 | 29.0 | 7.5 | 12.5 |
| V2 (same for V4b, V4c, V3/V4a on V2 brain, B3) | 70.0 | 88.6 | 80.6 | 75.0 | 72.7 | 51.6 ! | 82.5 | 68.8 |
| V4a, base model | 13.3 | 8.6 | 13.9 | 25.0 | 18.2 | 29.0 | 7.5 | 12.5 |
| V4c-move | 70.0 | 88.6 | 80.6 | 75.0 | 72.7 | 58.1 ! | 82.5 | 71.9 |
| *V4a-filter (extra, built after seeing the results, not tuned, one run)* | *93.3* | *97.1* | *94.4* | *97.7* | *100.0* | *71.0 !* | *87.5* | *81.2 !* |
| B4 ceiling | 96.7 | 97.1 | 94.4 | 97.7 | 100.0 | 74.2 ! | 90.0 | 81.2 ! |

The alarm fires in **week 6** for every useful version. Week 6 is when Alexandria reopens and the ship Alster Bay is sold (memo `DOC-006`, 5 Nov). So the alarm sees a real change. V1 is so bad all the time that it never flags.

---

## 8. Laptop or cloud

**Answer: laptop is enough for this project.** Source: `results/speed.json`, `runs/night/queue.log`, `runs/night/guard.log`, `runs/night/mem.log`.

| What | Number | Source |
|---|---|---|
| Speed test, 3B model | 0.351 s per email, 0.713 s per LoRA step | `results/speed.json` |
| Speed test, memory peak 3B | 3.66 GB (20 emails), 4.08 GB (50 LoRA steps) | `results/speed.json` |
| Plan estimate for all model jobs | 2.8 hours | `results/speed.json` |
| Real time of all 21 queue jobs (15 model jobs + 6 baseline jobs, last run of each; baselines take about 0 minutes) | 230.5 minutes (3.8 hours) | `runs/night/queue.log` |
| One full run, version that does not learn (V2, V3, the filter extras) | 4.3 to 4.5 minutes | `runs/night/queue.log` |
| V4b-replay / V4b-no-replay / V4c / V4c-move | 44.4 / 39.4 / 17.7 / 61.4 minutes | `runs/night/queue.log` |
| Seconds per email in real runs | 0.40 to 0.61 | `results/table.md`, Costs |
| Highest memory peak of any job | 4.68 GB (V4c-move) | `runs/night/guard.log` |
| Jobs killed by the guard | 0 (63 guarded jobs ended, incl. tests) | `runs/night/guard.log` |
| Lowest free memory | 4.18 GB (05:58), memory pressure normal in all 709 checks (00:03 to 06:48) | `runs/night/mem.log` |

Advice: stay on the laptop for the 3B model. A cloud GPU only makes sense if we try a **bigger model** (7B or more), which would need more memory than our 16 GB guard limits allow. That is the real question (section 10).

**The crash (in 3 lines).** On 20 Nov at 23:44 a training speed test with far too big settings (batch 4, 4,096 tokens, no limit) filled all 16 GB and froze the laptop.
After the restart we added a guard (kills a job above 8 GB or when free memory is low), one model job at a time, hard limits inside MLX, and a safe training script.
After that no job came close: peak 4.68 GB, 0 kills. Full story: `docs/MEMORY_INCIDENT.md`.

---

## 9. What surprised us

1. **The trained brain collapsed to "always line A".** 100% of its non-automatic choices are line A, on dev, stream and shuffled tables. We expected it to learn at least some of the rules from history. On the old dev emails line A is already right 89.1% of the time (B3 on dev, n=238, `results/table.md`), and the brain stopped there. All 4 saved checkpoints were "always A" (`results/brain_choice.json`).
2. **The model does not read its notebook, even after we trained it to.** Adding made-up notebook lines to training (300 or 700 examples, two learning rates) got the obey rate to 23.3% at best (n=30). (`results/brain_choice.json`.)
3. **Plain code reading the same notebook nearly reaches the ceiling** (92.4% vs 93.3%, extra, built after seeing the results, not tuned, one run). So the hard part is not finding the right information. It is the small model using it.
4. **Our weekly retrains change nothing at the top.** V4b and V4c give the same first choice as V2 on all 343 stream emails. The retrain shifts the lower options only.
5. **The keyword router is "perfect" on Paul's data and 50% on new wordings.** The data's template sentences make sorting look easy.
6. **The 3B model as librarian or router is much worse than keywords** (13.2% librarian, 38.8% router on new wordings).

---

## 10. To decide (max 5, each with a suggestion)

1. **Bigger brain or better notebook-reading training?**
   Suggestion: first try a stronger notebook training on the 3B (more and more varied made-up rules, rules that point away from line A, a check that line A is not always right in training). In parallel, test a 7B model on one run (dev + obey test only). Decide by the obey test (goal: 80%).
2. **Is the filter a fair system for the paper?**
   Suggestion: yes, but only as a clearly marked extra: "built after seeing the results, not tuned, one run". Show it as the best case for "the notebook is right, the reader is the problem". Do not call it the main result. Ask the professor (`docs/tuesday/questions.md`).
3. **Paul's version 2.**
   Suggestion: Ammar asks Paul today for version 2 with `DATA.md`, and for about 30 stream emails where the silent scrubber rule decides (now 9). Then rerun everything with one command. The change exams (50 emails per change) would also make section 4 trustworthy.
4. **Nickname exam: keep it cut?**
   Suggestion: keep it cut unless Paul puts the nicknames into the public text of `DOC-002` and `DOC-003` (`docs/FOR_PAUL.md`, 2.3).
5. **How to report the extras (filter, move).**
   Suggestion: one separate table "extras" in the paper, with the label "not in the plan / first version". Main table only planned versions. Count all stream runs (section 11).

---

## 11. What is weak and we know it

- **Few emails per change.** Most change cells have n below 20 (section 4). No change exams in version 1.
- **One company.** All results are on one pretend company (Argo Bulk). No second company as a final test.
- **Pretend data, no expert check yet.** Paul plans 2 or 3 expert calls next week.
- **Operator sentences from templates.** About 12 fixed sentences. The router looks perfect on them and gets 50% on new wordings.
- **Tuning discipline.** We ran many systems on the stream: 13 model runs on the full stream, 8 model smoke runs (stream weeks 1 to 2), plus the baselines. All are named in `results/table.md`. Every number here is from those runs. The folders `runs/fake-*` are tests, not results.
- **The filter extras were built after the fact.** V3-filter and V4a-filter were built at 05:10 after seeing the stream results. Not in the plan, not tuned, one run each. Dev could not check them (filters do not fire on dev).
- **V2 collapse.** The trained brain is the calculator. Every version on top of it inherits this. So V4b, V4c and the forgetting test say nothing yet about learning.
- **No notebook-reading brain.** V3, V4a and V4c run without their own notebook adapter (obey test failed). This is a planned fallback (B4.6), but it means the notebook versions are not what we designed.
- **Long prompts dropped from training.** Weekly retrains drop examples over 1,024 tokens (memory rule). This grows as the notebook grows: V4c dropped 73 in week 8, V4c-move 55 (`runs/v4c-full/log.jsonl`, `runs/v4c-move-full/log.jsonl`).
- **The move test is too easy** when the brain ignores the notebook (section 6).
- **1 hour lost to sleep.** The Mac slept from 00:21 to about 01:20 because the keep-awake tool did not start (`runs/night/STATE.md`, "Sleep problem"). Plus the crash before the start.
- **Data version 1 only**, with our own fixes: table numbers from `ship_evals` through an allowed-field list, silent scrubber message made by our wrapper, no EU carbon column (`docs/FOR_PAUL.md`).
- **Figures are crowded.** `results/figures/changes_stream.png` and `learning_curve.png` show every run (smoke too) and are hard to read. For the paper they need only the full runs.
- **Licence.** The 3B model is research-only (qwen-research). Fine for a course, name it in the paper.

### Numbers checked this morning
Every number above was read from the named file or recomputed from `runs/*/log.jsonl` and `runs/*/scores.json`. No number here is estimated by hand.
