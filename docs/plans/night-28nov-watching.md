# Night of 28 to 29 Nov: can Argo learn the office's rules by watching?

28 Nov 2026, 23:00. Written by Claude (Opus 5.5) with Ammar. **Ammar gave the go at 22:50: built, and the night
started with the real model (no fake model).** Progress: `runs/watch-night/PROGRESS.md`. Branch `fresh/model-first`. The strategy behind it: `PLAN_CENTRAL.md`, section 11 (branch `d/colab-check`).

Words used here:

- **Watching:** the model gets no rule and no reason in its prompt. It sees past cases and what the operator chose,
  and learns from that alone.
- **Told:** the same cases, but the three rules are written at the top of every prompt.
- **Case:** one question "Is this ship allowed for this request?" with its right answer.
- **Reason word:** in a "no" case the model also says why, in one word. `distance`: the ship is more than 4,500 nm
  away. `age`: the ship is older than 15 years, and the customer is Anatolia Steel. `closed`: the port is
  Iskenderun, which was closed from 15 June to 6 July 2026.
- **Checkpoint:** the add-on to the model (the LoRA adapter), saved during training after a given number of cases.
- **Hard yes:** a case where the answer is yes, although a lazy rule would say no. Examples: an old ship for a
  customer other than Anatolia, a ship 3,500 to 4,500 nm away, Iskenderun outside the closure.
- **Held-out ships:** two old ships whose cases are kept out of training completely.

## 1. The question

Ammar's hypothesis: without being told a rule, a small model (Qwen2.5-3B, 4-bit, with LoRA) can learn the office's
rules from the operator's past choices, if it gets enough balanced data. It can also name the reason.

We measure how many cases it needs, and compare it with the same model when it is told the rules.

## 2. What is different from the old training

- The old training asked for one ship out of a ranked table. Copying the top ship was right in 591 of 727 old
  emails, so the model learned that.
- Now every ship is its own yes/no question, and the model never sees the rank or the money. The top-ship shortcut
  is gone.
- The three traps of 28 Nov each get a fix (section 4).

## 3. The data

- New worlds from the same generator (`sim-ext/generate_course.py`), with the same options as ext-1
  (`--parana-boost 30 --change-exams 50 --silent-scrubber`). Same company, same ships, same rules. Only the emails,
  the positions and the dates change. One world takes about 1 second to make.
- 40 training worlds (seeds 30001 to 30040) and 10 test worlds (seeds 30101 to 30110). The look world ext-1, the
  check world ext-seed2 and the sealed exam world ext-seed3 are not touched.
- Only the old emails are used (history: April to September).
- **Where the answers come from.** The yes/no part comes from the operator's choice, which the public history
  shows. Ships that the calculator ranked above the chosen ship were not allowed, and the chosen ship was allowed.
  When the operator declined, no ship of the table was allowed. The reason word comes from the answer key, and only
  as a training target and for scoring. The project rules allow label files for exactly these two uses.
- **What one world gives** (seed 30001, counted): 676 yes, 141 distance, 45 age, 48 closed. 2 named-ship cases are
  dropped, because that rule is out since 28 Nov.
- Built on 28 Nov (`runs/watch-night/cases/counts.json`): 5,886 balanced training cases (2,943 yes, 981 per reason).
  The two held-out ships carry about half of all age cases, so age runs out at 981.

One case as the model sees it, in the watching runs (a made-up example):

```
Request: Anatolia Steel, scrap, Rotterdam to Aliaga. Received 3 August 2026.
Ship: Size Handysize. Age 17 years. No scrubber. 3,250 nm away.

Is this ship allowed for this request? Answer yes, or no and why.
```

The right answer is `Answer: no, age`. Other answers are `Answer: yes`, `Answer: no, distance` and
`Answer: no, closed`.

In the told runs the same prompt starts with three lines (the operator's own sentences):

```
House rule: we do not ballast more than 4,500 nm.
Customer rule for Anatolia Steel: they only take ships of 15 years or younger.
Port rule for Iskenderun: the port was closed from 15 June to 6 July 2026, we do not quote there.
```

No comparison words ("more than 15 years") are added in either kind of run. So the three sentences are the only
difference between watching and told.

## 4. The three traps, and the fix for each

1. **"Always yes"** (76% of the cases are yes). Half the training cases are yes, half are no. The no half is split
   into equal thirds: distance, age and closed. The cases are mixed so that every checkpoint has seen the same mix.
2. **Names instead of the rule.** The ship's name is never shown, only its size, age, scrubber and distance. Two old
   ships, Alster Bay (16 years) and Wilhelmsburg (18 years), are held out of training and tested on their own. If
   the test worlds give fewer than 20 age cases for them, we make more test worlds until they do. The hard yes cases
   show whether the model learned "old means no" instead of "old means no for Anatolia".
3. **Rules that change.** Old emails cannot test this, because Parana's rule starts on 8 Oct. Run F (section 5)
   tests it on the test weeks of the new worlds.

## 5. The runs, in this order

All runs: LoRA rank 8, the last 8 layers, learning rate 2e-5, batch 1, one pass over the data, only the answer is
trained (`--mask-prompt`). Training goes through `scripts/mlx_lora.py`, under `scripts/guard.py`. A checkpoint is
saved every 50 cases. The checkpoints after 50, 100, 200, 400, 800, 1,600 and 3,200 cases are tested, in run W also
after the last case (5,886). The untrained model is tested too (0 cases).

| # | Run | What is different | What it answers |
|---|---|---|---|
| 1 | W | watching, all 5,886 cases | the hypothesis |
| 2 | T | told: the three rules on top, up to 3,200 cases | how much one sentence is worth |
| 3 | W-yesno | like W, but the answer is only yes or no (no reason word), up to 3,200 | does the reason word help? |
| 4 | W-names | like W, but the ship's name is shown, up to 3,200 | how much the name shortcut matters |
| 5 | W-fast | like W, but learning rate 1e-4, up to 3,200 | is 2e-5 too slow? |
| 6 | F | starts from W's last checkpoint and trains on K = 5, 10, 20 and 40 new Parana cases (after 8 Oct, half no, half yes), with as many old cases mixed in (replay). Answer yes or no only | can watching keep up when a rule changes? |

The night runs them in the order W, T, F, W-yesno, W-names, W-fast (F needs only W). If the time runs short, runs
are cut from the end of that order.

## 6. The test

- **The main test set**, from the 10 test worlds: 300 yes (150 at random, 150 hard yes) and 300 no (100 for each
  reason). The same set for every checkpoint and every run.
- **Held-out ships:** from the test worlds, all 221 of their age cases, 50 distance, 50 closed and 50 allowed cases.
  Both ships are old, so every allowed case of theirs is a hard yes (an old ship for another customer).
- **Run F's test set:** 100 Parana cases after 8 Oct from the test worlds (50 scrubber ships, the answer is no;
  50 ships without a scrubber, the answer is yes), and 50 scrubber ships for other customers (the answer is yes).
- **How the answer is read.** As in the fresh system: the probability of " yes" against " no" right after
  "Answer:". The answer is no when P(no) is above 0.5. Then the reason: the probabilities of " distance", " age" and
  " closed" after "Answer: no,", and the highest one wins. That is two short passes per case, with no free text to
  parse.
- **The numbers per checkpoint:**
  - balanced accuracy: the mean of "yes right" and "no right";
  - "no" caught, per reason;
  - hard yes wrongly refused;
  - the reason word right, among the caught "no";
  - held-out ships: age cases caught, yes cases refused.

  Each number comes with its n and a 95% range. An n below 20 is marked "too few to trust".

## 7. When does the hypothesis hold? (written before the run)

At the last checkpoint of run W, on the test worlds:

- **Holds:** balanced accuracy at least 85%, each reason caught at least 80%, at most 10% of the hard yes refused,
  the reason word right at least 80% of the time, and at least 70% of the held-out ships' age cases caught.
- **Partly:** the first four hold, but the held-out ships fail (it learned the ships, not the rule), or one reason
  fails.
- **Does not hold:** balanced accuracy below 70%.

**The bridge to the 8 weeks.** Suppose W already catches at least 70% for each reason after 200 cases (about 33 per
reason, as many as a new rule gets in the 8 weeks) and passes on the held-out ships. Then "weights, no reason given"
becomes a fifth run in the stream (`PLAN_CENTRAL.md`, section 11).

**Claude's guesses** (before any run):

- W learns distance (80% caught after about 1,600 cases) and closed (the window is fixed and simple).
- W gets age right on the known ships, and is weaker on the held-out ships. The hard yes cases are mostly fine.
- T is above 85% after about 100 to 200 cases.
- W-yesno is about like W on yes and no.
- W-names is worse than W on the held-out ships.
- F needs more than 20 new cases to turn the old Parana habit around.

## 8. Progress reports

- `runs/watch-night/PROGRESS.md` gets one line at every milestone:
  - every 500 training steps: the loss on the training cases and on unseen dev cases;
  - every 100 test cases: the running score;
  - after each checkpoint: the numbers of section 6.
- Claude posts the same milestones in this chat whenever a step ends.
- In the morning there is `results/watch/REPORT.md`, with a table per run and checkpoint and two charts:
  - the learning curve: balanced accuracy and "caught" per reason, against the number of cases, W against T;
  - the held-out ships.

## 9. Time and safety

- **Speed check first:** 20 training steps and 20 test cases. From the measured speed, the night works out what fits,
  and it cuts runs from the bottom of section 5.
- **Guess:** about 0.25 s per training step (the prompts are short) and 0.1 s per answer pass. Run W takes about 1
  hour, each other run about 35 minutes, F about 15 minutes. That is about 4 hours in all.
- **The memory rules:**
  - every model job goes through `scripts/guard.py`, one at a time, with a time limit per step
    (`scripts/fresh_step.py`);
  - every script that loads the model calls `apply_limits()` first;
  - batch 1, at most 1,024 tokens, 8 layers;
  - a step that was killed is never run again with the same settings.
- **The laptop needs about 5 GB free.** At 22:30 it had 4.6 GB. Close Chrome and other big apps before you leave.
- **What goes into git:** adapters and worlds stay in git-ignored folders (`runs/`, `data/worlds/`). Only the
  report and its numbers go into git.

## 10. What is built for this (and first tried with a fake model)

| File | What |
|---|---|
| `scripts/watch_worlds.sh` | makes the 50 worlds |
| `scripts/watch_cases.py` | builds the cases: training, dev, test, held-out ships, run F, and the kinds W, T, W-yesno, W-names |
| `scripts/watch_eval.py` | tests one checkpoint, writes each answer and the numbers, and reports every 100 cases |
| `scripts/watch_night.sh` | the night: speed check, the runs in order, time limits, progress, report |
| `scripts/watch_report.py` | `REPORT.md` and the charts |
| `src/argo/fresh/questions.py` | one small new method: the probabilities of several one-token words (for the reason) |
| `tests/test_watch.py` | small hand-checked cases: the answers from the labels, the balance, no ship name and no hidden field in any prompt, held-out ships never in training |

`schemas.py`, `interfaces.py` and Paul's `argo-sim/` do not change.

## 11. What this night does not answer

- Rules that change during the 8 weeks (Parana, Delta Fert, Alexandria). Only run F looks at one of them.
- Rules of a new kind: every world has the same three old rules.
- The main experiment, notes against weights in the 8 weeks (`PLAN_CENTRAL.md`). It comes after this night.
