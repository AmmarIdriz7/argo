# Argo: where the training stands (28 Nov 2026, 19:30)

Written by Claude for the team and for Adam. Every number names its file. The files are on the branches
`d/overnight-3b` (all old runs) and `fresh/model-first` (the new start), not on `main`. `main` has not changed
since 19 Nov on purpose: we do not push to it.

Words: the **calculator** picks the ship that earns the most money. A **delta email** is one where the calculator
is wrong, because an office rule applies (closed port, blocked customer, age limit and so on). A **safe email** is
one where the calculator is right. A **note** is a line in the model's notebook. **LoRA** is a small add-on to the
model's weights, about 13 MB, that we train instead of the whole model.

## 1. In five sentences

1. We train one small open model, `Qwen2.5-3B-Instruct` (4-bit, MLX), with LoRA, on a 16 GB Mac.
2. After many training tries (try 1 to try 8, then T1 and T2), no trained version clearly beats the calculator.
3. The reason is known: the old training taught the model to copy the calculator, so it learned nothing on the
   delta emails.
4. Notes in the context do help on the delta emails, but a model that obeys notes also breaks safe emails.
5. A fresh start is being built today (new question to the model, notes on cards). It has not run with a model yet.

## 2. What we train

| | |
|---|---|
| Model | `mlx-community/Qwen2.5-3B-Instruct-4bit` |
| Method | LoRA: rank 8, last 8 layers, learning rate 2e-5, batch 1, at most 1,024 tokens |
| Machine | one 16 GB Mac, one model job at a time, through `scripts/guard.py` |
| Speed | 0.65 to 0.82 s per training step; one weekly retraining takes 72 to 127 s |
| Memory | peak about 4.7 GB per job |
| Data | simulated shipping company, world ext-1: 727 training emails, 238 check emails, 331 test emails in 8 weeks, 600 exam emails right after a change |

## 3. What the old runs showed

Test weeks of world ext-1. "Delta" is out of 100 delta emails, "safe" is the share of the 231 safe emails that
stay right. Source: `docs/plans/night-25nov.md` and `results/delta_scores_ext1.md`.

| Run | All test emails (n=331) | Delta right (n=100) | Safe right (n=231) |
|---|---:|---:|---:|
| Calculator | 69.8 | 0 | 100 |
| Trained model, no notes (try 5) | 69.5 | 1 | 99.1 |
| Hand-written notes + try 5 | 76.1 | 24 | 98.7 |
| Hand-written narrow notes + try 8 | 76.7 | 48 | 89.2 |
| Hand-written notes + try 6b (obeys every note) | 36.9 | 61 | 26.4 |
| Trained on delta emails only, no notes (T2) | 33.2 | 56 | 23.4 |

These are the **old** runs with the old counting: 100 delta emails, with the 2 EU carbon emails still in. The fresh
start counts 91 delta emails of 322 (EU carbon and the named-ship rule are out, decided 28 Nov), and none of these
old models is used again.

The hand-written notes were written after we saw which rules matter. So these rows are a best case for "the
notebook holds the right notes", not a fair score.

What we learned from it:

- **The weights learned the wrong thing.** 591 of the 727 training emails have the calculator's ship as the answer.
  The model learned "take the top ship" (`docs/TRAINING_EXPLAINED.md`, section 6).
- **Notes are where the gain is.** With good notes the delta goes from 1 to 24 or 48 of 100. Without notes it
  stays near 0, whatever we train.
- **Obeying notes and ignoring wrong notes pull against each other.** Try 4 follows 40 of 78 notes that matter and
  is fooled by 6 of 39 that do not. Try 6b follows 71 of 78 and is fooled by 36 of 39
  (`docs/STATUS_EXT.md`, section 7). On the test weeks try 6b then said "no ship" on 236 of 277 emails.
- **Which note reaches which email decides a lot.** One wide note (the ballast limit) was on 250 of 331 emails and
  made the obeying models decline good ships. Without the two wide notes, safe went from 26.4 to 83.1 (try 6b).
- **Weekly retraining added nothing just after a change.** There were 107 corrections in 8 weeks. In week 3, 9
  corrections sat among 99 training examples. Using every correction 10 times gave 57.2, before 57.7
  (`results/night2_facts.json`).
- **More delta emails in training did not help.** Without the reason in the prompt, a delta email looks like any
  other email (T1 and T2 in `docs/plans/night-25nov.md`).
- **A bigger model was not better in our one try.** A 7B model on free Colab got 68.9 of 100 check emails, our 3B
  got 71.0 with the same settings (`docs/COLAB_CHECK.md` on `d/colab-check`).

## 4. The fresh start (branch `fresh/model-first`)

Plan: `docs/plans/fresh-start-27nov.md`. Build design: `docs/plans/fresh-build-design.md`. Run plan since the
evening of 28 Nov: `PLAN_ABLATION.md` in this folder (four runs: plain, notes, trained, both).

- The calculator does the money and stays hidden from the model.
- The model answers two yes/no questions: "May we take this request?" and "Is this ship allowed for this request?"
- Notes live on **cards**: one card per customer, port and ship. A card is shown only for its own email.
- The operator always gives a reason with a correction. A correction becomes a note at once (memory in context).
- Before the test weeks the model **practises reading notes** on made-up rules (memory in the weights, as a skill).
- The model is trained once, before the test weeks. During the weeks it learns only through the cards. Weekly
  training into the weights is an extra run, with and without replay.
- "It works" means: at least 46 of 91 delta emails right, at most 6 of 231 safe emails broken, at least 14 of the
  28 Parana emails (the one rule that only the operator teaches). The calculator gets 0 of 91.

State today:

| Step | State |
|---|---|
| Plan and decisions | Done (27 Nov, two open points decided 28 Nov morning) |
| Night run of 27 Nov | Did not happen. Claude asked a question instead of taking the defaults, and nothing was built. |
| Build, wave 1 (cards, questions, operator with reasons, test harness, configs) | Committed today as `d0b63b5`, 596 tests pass, no model used |
| Build, later waves (system, practice, weekly training, solution 2, night script, report) | Committed, up to `c4fbe37` (28 Nov 19:25). The dry run of the night with a fake model is green (`30d2dfe`). |
| Practice, gates, learning runs with the model | Not started. First the 8 changes of `PLAN_ABLATION.md`, then about 5 hours of laptop time (guess). |

**One first sign, from Paul** (`results/paul_fresh_probe/REPORT.md` on branch `paul/fresh-notes-pairs`). He
trained the same model on made-up yes/no rule cases, one pass, 336 cases:

| Check | Untrained | After LoRA |
|---|---:|---:|
| Held-out cases, same wording (n=84) | 49 | 84 |
| New names and new wording (n=280) | 162 | 226 |

The untrained model said "no" almost always. Training fixed that. On new wording the trained model also lost 27 of
140 "no" cases it had caught before. So the reading skill can be trained, and it is not reliable yet. This is not
a result on Argo emails.

## 5. What blocks us

1. **No fresh run exists yet.** Everything in section 4 is a plan and code with fake models.
2. **The laptop.** It is needed in the day and often had under 5 GB free, so model jobs did not start
   (23 Nov, 27 Nov). Adam offered a GPU without a session limit. Our code runs on NVIDIA through MLX on CUDA with
   the same answers as the laptop, but it was 4 times slower on a free T4 (71.7 against 15.5 minutes,
   `docs/COLAB_CHECK.md`). A cloud number goes into a report only after a control run matches the laptop.
3. **Time.** The report is due 11 Dec.

## 6. Open question: do we need the weights at all?

The assignment does not demand weights. It asks for "a clear question about continual learning, memory,
adaptation, or self-improvement", and says negative results are welcome. Retrieval and context memory are course
methods. But our proposal promised a comparison of notebook and weights, and comparing forms of memory is a
learning goal of the course.

What our own numbers say so far: the gain comes from notes in the context and from showing the right note to the
right email (that is retrieval). Training facts into the weights has not helped yet. Training a skill into the
weights (reading a note) shows a first sign.

Claude's view: keep the cards as the main memory. Use the weights for two limited things, the reading skill and
one weekly-training experiment with a forgetting test, and report what comes out, also if it is "no gain".

## 7. Next steps

1. Build the 8 changes of `PLAN_ABLATION.md` and run the dry run with the fake model.
2. The one training and gate A (does the model read made-up notes?). This is the first real fresh number.
3. Thresholds on the old dev emails, then the four runs (plain, notes, trained, both) on the 8 test weeks.
4. Adam's GPU: first one control run against the laptop, then the extra runs (weekly training with and without
   replay).
