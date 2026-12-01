# Two ablations after the exam (30 Nov 2026)

Written by Claude for Ammar, before any run below started. An ablation takes one part of a system away or
changes it, to see what that part did. These two runs come after the exam. They do not change the chosen system
(`chosen.json`, the adapter, the thresholds, the practice round and every existing config stay as they are). New
config files only, each `extends:` an existing one. New run ids only. Branch `final/ablations-30nov`.

## Step -1: is each run worth it?

### Run A: R2 with filing by the model. Verdict: **RUN**

1. **The weakness is real.** The exam's merged config has `operator.explain: true` and `fresh.filing: key`
   (`configs/final_exam.yaml` → `fresh_check.yaml` → `fresh_look.yaml`; `runs/final-exam-r2-1/fresh.json` says
   `"filing": "key"`). The operator starts each rule with "Customer rule for Parana Grains:", and code reads the
   card from these words. Model filing was tested only on made-up sentences (gate A, 193 of 200 on the right
   card) and in one dry run with a fake model (`runs/dry-fresh-r4file-ext1-1`). It never ran on the 8 weeks.
2. **It tests what it claims, and it matters for the talk.** The sentence it tests: "99% when the operator states
   the rule" (and Paul's point that 99% is "obvious" because the operator names the card). If R2-file stays near
   99%, we can say "the operator speaks plainly, and Argo finds the card itself". If it drops, the limits slide
   must say that the 99% needs the key words.
3. **Confound.** Plain filing changes two things at once: the operator's words (no key in front) and who picks the
   card (the model, not code). They cannot be split: without the key words, code has nothing to read. We read
   the run in two layers: `filing.jsonl` says whether each sentence went on the right card (the model's
   decision), and the score says what the notes did after that. A cheaper way without a run would need the model
   anyway (it scores every candidate card), so the run costs little more. A third small change: the stored note
   is the plain sentence ("They do not accept ships with a scrubber."); the card's title says whom "they" means.
4. **Doable tonight.** Config `configs/fresh_filing.yaml` already exists and differs from `fresh_look.yaml` in
   exactly these two keys (checked by merging both). R2 took about 10 minutes on each world. The exam-world copy
   (`configs/ablation_filing_exam.yaml`) runs only if the look-world run takes under 30 minutes.

### Run B: R5b, no old cases but balanced question 1. Verdict: **RUN WITH CHANGES**

1. **The weakness is real, but not quite as the plan says.** Question 1 in R5's weekly training is mostly "no":
   558 "no" against 27 "yes" on the look world, 328 against 37 on the exam world (counted in
   `runs/fresh-r5-ext1-1/weekly/week*/cases.jsonl` and `runs/final-exam-r5-1/...`). Question 2 is not: 52 "no"
   against 479 "yes". And the cases are mostly **not corrections**: they are the model's own open-book answers
   (TECHNICAL_REPORT.md 5.3 and 5.8, "training on its own labels"). Only the real cases of the week carry the
   operator's label.
2. **The plan cannot run as written.** In `src/argo/fresh/weekly.py` (`train_week`), practice cases are mixed in
   only when the system's replay switch is on. F-R5 has it off (`src/argo/fresh/system.py`), so
   `practice_per_new` does nothing for F-R5. **The change:** use system **F-R3** (the same as F-R5 but for this one
   switch) with `replay_per_new: 0` (no old cases of the run) and `practice_per_new: 1.5` (only practice cases, as
   many as R3's old cases and practice cases together). The "yes first" rule then fills question 1 with practice
   "yes" cases up to the number of new "no" cases; the practice pool has 823 question 1 "yes" cases
   (`runs/fresh-practice-ext1-1/cases.jsonl`), enough for every week. Config only, no code change.
3. **What it tests, and its confound.** It answers the question that TECHNICAL_REPORT.md 5.6 leaves open: "for
   the later weeks we cannot tell which part of the replay protected R3", the old cases or the practice cases with
   the "yes first" rule. It does **not** separate "class balance" from "practicing the reading skill": the
   practice cases carry both. So the reading is: if R5b is close to R3, the old real cases were not needed; if
   R5b is close to R5, they were. The sentence it supports or weakens: "Weights forget without replay" and
   "replay kept question 1 balanced" (takeaway slide, TECHNICAL_REPORT.md 5.8).
4. **Doable tonight.** R3 took about 21 minutes on the look world. Run id `ablation-r5b-ext1-1`.

## Purpose

- **Run A** (`ablation-r2file-ext1-1`, then `ablation-r2file-exam-1`): does the best system still work when the
  operator speaks plainly and the model decides the card?
- **Run B** (`ablation-r5b-ext1-1`): what in replay protected the weights: the old cases, or the practice cases
  with question 1 balanced?

## The guesses (written before any run)

- **GA1.** R2-file on ext-1 gets at least 95% right (R2 with key filing: 318/322 = 98.8%).
- **GA2.** Most filing mistakes, if any, are port sentences (gate A: ports 36/43).
- **GB1.** R5b breaks clearly fewer safe requests than R5 (R5: 43/231 on ext-1). "Clearly" = at most 30.
- **GB2.** R5b still breaks more safe requests than R3 (R3: 6/231).

## How it runs

`scripts/ablation_run.sh`: the same commands as `scripts/exam_run.sh` (guard.py, run.py --final,
fresh_scores.py --final with `FRESH_RESULTS=results/ablations`). Order: A on ext-1, B on ext-1, then A on the exam
world (if A on ext-1 took under 30 minutes). Every opening of the exam world goes to `runs/exam_opens.log`
(`argo.sim.course.check_seal`, as in the exam). It stops, and does not go on, if the guard or the battery stops a
job. At the end: `results/ablations/SUMMARY.md`, commit, push.
