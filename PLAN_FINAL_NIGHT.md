# The final night: which system is better, and how we got there

Plan of 30 Nov 2026, for the night that starts Mon 30 Nov at 00:45 (changed: it runs now, not the next night). Written by Claude (Opus 5.5) for Ammar, Paul and Anton.
This is the last night run. Its results are for the report (due Fri 11 Dec), **not for the talk** on Tue 1 Dec:
the slides are made on Monday from what is finished by then.

**Changed 30 Nov, 00:45 (Ammar): the exam world stays sealed tonight.** Every exam-world step below is left out. The
check world is the unseen world of this night. The exam world is run later, once, with the systems frozen as they are
after this night.

Words used here:

- **Notes** (context memory): a line on a customer, port or ship card that the model reads with each request.
- **Weights** (parameter memory): the model's own numbers, changed by training (LoRA, a small add-on).
- **Replay:** old cases mixed into a training, so the model does not forget.
- **Desk:** one simulated world. Every desk is the same company with the same rules and dates; only the emails
  differ. **Company weights** are trained on the decisions of 40 desks together.
- **Look world** (`ext-1`): the world we built on. **Check world** (`ext-seed2`): a second world we have not tuned
  on. **Exam world** (`ext-seed3`): sealed. Not opened tonight; it is opened once later, for the final run.

## 1. Why this night

Paul (29 Nov evening): we ran isolated experiments, one with context, one with weights, one with weights and
replay. We want to show which system is better for this kind of assistant, and how we came to it.

We found a gap. Before day 0 the model was trained, but in the 8 weeks the notes did the work:

- The practice training taught the model to **read** a rule on a card. It never learned from decisions.
- In R4 (notes and weights) the notes made the weights useless: R4 got exactly what R2 got (318 of 322, the same
  4 misses).
- R3 did use its weights (80.4% → 90.1%), but it trained only on corrections that changed a card.
- Our stream-watch test (29 Nov, run by Claude on a second Mac) trained the weights every week on **all decisions**, with no notes. With the mail of
  40 desks they learned every new rule in one week (15 corrections, against 32 for R3). With one desk they did not.
  No second person has checked it yet. We recounted its main table from the answer files and it matched.

The step nobody has run: **both memories in one system**, notes for what the operator says, weights for what the
operator does, on worlds we never tuned on.

## 2. The hypotheses (written before any run)

- **H1. When the operator says why, notes alone are best.** Adding company weights changes almost nothing
  (R8 within 3 requests of R2).
- **H2. When the operator does not say why, the combination beats each memory alone.** R9 needs fewer
  corrections than guessed notes alone (R6) and than weights alone (R7).
- **H3. The weights need a company's mail, not one desk's.** R9 with one-desk weights is no better than R6.
  (Extra step, section 5.)
- **H4. Replay trades the present for the past.** Company weights with replay follow new rules more slowly and
  forget less. (Extra step.)
- **H5. The results hold on unseen worlds.** On the check and exam worlds the order of the systems is the same as
  on the look world.

If H2 holds, the story is: notes per desk for what people say, weights per company for what people do. If it does
not hold, the story stays "context wins", now shown on three worlds and with a fair chance for the weights.

## 3. The systems

All use Qwen2.5-3B-Instruct 4-bit, MLX, on this Mac. R1 to R6 are frozen as they ran on 29 Nov (same practice
adapter, same configs). Nothing in them changes tonight.

| Run | Notes | Weights | What it shows |
|---|---|---|---|
| R1 | old notes only | frozen | day 0, the baseline |
| R2 | from the operator's words | frozen | context memory |
| R3 | old notes only | weekly, corrections, replay | parameter memory |
| R4 | from the operator's words | weekly, corrections, replay | the combination we already had |
| R5 | old notes only | weekly, corrections, no replay | forgetting |
| R6 | guessed (never reads the operator's words) | frozen | context memory without reasons |
| **R7** (new) | none | **company weights**: weekly, all decisions of 40 desks, yes or no only | weights from decisions alone |
| **R8** (new) | from the operator's words | R2's model, plus company weights | combination, operator says why |
| **R9** (new) | guessed | R6's model, plus company weights | combination, operator does not say why |

**How R8 and R9 combine (fixed now):** a ship is offered only if both say yes. That means the card model
(the practiced adapter reading the cards) **and** the company weights of last week (the stream-watch adapter, one
request line and one ship line, no name, no note). Argo offers the first ship in the calculator's order that both
allow, else "no ship". The code only combines two answers of the model. It applies no business rule.

**The company weights** (the stream-watch recipe, plan `docs/plans/stream-watch.md`):
- **Base:** run W again with yes or no answers only, on all 5,886 old cases. Our `runs/watch-night/yesno` saw only
  3,200 cases, so it is trained again.
- **Each week:** train on all decisions of the week at the 40 training desks (`watch-30001` to `watch-30040`), at
  most 100 refused cases per kind, as many allowed cases, one pass, no replay. Learning rate 2e-5, batch 1, LoRA
  rank 8 on 8 layers, through `scripts/mlx_lora.py`.
- **Yes or no only, no reason word.** The weights learn only from what the operator does; the words go only into
  notes. This also keeps R9 honest: no reason reaches it.
- The adapters are trained once and serve every world, because every world has the same company and the same
  dates.

## 4. What is built today (Claude, while the slides are made)

On a new branch `final/night-30nov` in `~/argo-brain2`, made from `e/guess-notes`, which has `fresh/model-first`
and R6 in it:

| # | What | Check |
|---|---|---|
| B1 | The stream-watch package copied in (new files only) | `make check`; `sw_report.py` writes the same `REPORT.md` |
| B2 | Email files for the check world, for R7. The exam world is not touched | unit test; the look world gives the same 331 emails as the stream-watch run |
| B3 | The company-weights check in the fresh system: a switch, the one-ship prompt moved to the system side (public fields only), an adapter swap per question | unit tests with hand-counted answers; `tests/test_wall.py` covers the new file; a real-model speed check on history emails |
| B4 | The night script: the steps below, gates R and S, a hard stop, the heartbeat | unit tests of the gates |
| B5 | This plan committed before the night, so its hash proves the guesses came first | the commit |

`schemas.py` and `interfaces.py` do not change. Paul's `argo-sim/` does not change.

**If B3 is not green by 20:30:** the night runs without R8 and R9. It still gives R1 to R7 on three worlds.

## 5. The night list

Start 21:30 (the smoke step needs a person). One model at a time, every job through `scripts/guard.py`, at most
2 helper agents. Times come from the 29 Nov night on this Mac (R runs 9 to 19 minutes, training 0.21 s per step).

| Time | Step | About |
|---|---|---|
| 21:30 | Preflight and smoke (Ammar) | 10 min |
| 21:40 | Company base, yes or no, 5,886 steps | 25 min |
| 22:05 | Company weights: 8 weekly trainings (40 desks) | 20 min |
| 22:25 | R7 on the look world. **Gate R** | 5 min |
| 22:30 | R8, R9 on the look world. **Gate S** | 40 min |
| 23:10 | Check world: R1, R2, R3, R5, R6, R7, R8, R9 | 110 min |
| | ~~Exam world~~: left out tonight, stays sealed | |
| 03:10 | Scores, tables and charts for all three worlds | 15 min |
| 03:25 | Extra steps, in this order, while time is left (below) | up to 3 h |
| 06:45 | No new job starts | |
| 07:30 | The Mac is free for the talk | |

**Gate R (do the company weights work here?):** R7 on the look world gets 68 to 82 of 91 hard requests and at most
30 corrections. The stream-watch yes-or-no run had 75 and 22. If not, R7 to R9 leave the check and exam worlds, and the night
goes on with R1 to R6.

**Gate S (is the combination sound?):** R8 on the look world gets at least 312 of 322 right and breaks at most 6
safe requests; R9 runs to the end with scores. If not, R8 and R9 leave the exam world.

The gates check that a system works. They are not used to tune it: nothing in any system changes during the night.

**Extra steps** (each one adds one sentence to the report):

1. **The optimizer** (run F with the optimizer's bias correction, 40 min). The swing at 20 and 40 new cases: does it go
   away? Guess: it gets smaller, but does not go away.
2. **Noise** (36 min). A second seed of the weekly part for R3 and R8 on the look world.
3. **How much mail** (40 min). Company weights from 10 desks, then R9 with them on the look world.
4. **One desk** (20 min). R9 with weights trained only on the look world's own decisions (H3).
5. **Replay** (50 min). Company weights with replay, then R9 with them (H4).

## 6. The exam world: the rules

- It runs **once**, tonight, for every system in the table that passed its gates. No system is run twice on it.
- The systems are frozen before the night starts (B5). Nothing seen on the look or check world tonight changes
  them; the gates can only take a system out.
- Every opening is written to the opening log. `scripts/fresh_preflight.py` checks that it was untouched before.
- What it can show: the same company and the same rule dates, with other emails. It tests new emails, not new
  kinds of change. We say so in the report.

## 7. Guesses (Claude, written before the night)

Shares are right requests of all counted requests; corrections are of the asked requests.

| Run | Look world | Check and exam world |
|---|---|---|
| R1 | 80.4% (known) | 77 to 83% |
| R2 | 98.8%, 4 corrections (known) | 96 to 99%, at most 8 |
| R3 | 90.1% (known) | 85 to 92% |
| R5 | 74.2% (known) | 70 to 82% |
| R6 | 92.5%, 24 corrections (known) | 88 to 94% |
| R7 | 92 to 95%, 15 to 30 corrections | the same, within 3 points of the look world |
| R8 | within 3 requests of R2 | within 3 requests of R2 |
| R9 | 94 to 97%, at most 18 corrections | above R6 and R7 on both worlds |

H2 counts as shown if R9 has fewer corrections than R6 **and** R7 on both the check and the exam world. One world
alone is not enough.

## 8. What the report gets

- One table: nine systems on three worlds. This is the answer to Paul's point.
- The story of how we came to the design: isolated tests → notes win when people say why → weights lag on one
  desk's mail → stream-watch: weights learn from decisions with a company's mail → the combination → the test on unseen
  worlds.
- The delta (the professor's point F10): hard requests right per kind of rule, per system and world.
- The limits: synthetic data, one company, one small model, the same rule dates on every desk, one run per setting
  (except extra step 2), the stream-watch code checked only on its main table.

## 9. Defaults taken (change them if you disagree)

1. Company weights with yes or no only, no replay (the best stream-watch run on new emails).
2. "Both must say yes" as the combination. The other way: the note decides when the card has a note, the weights
   otherwise. It is harder to explain and was not chosen.
3. R4 runs only on the exam world, not on the check world (it equalled R2 on the look world; it saves 19 minutes).
4. The bias correction is used only in extra step 1, through `scripts/sw_train.py --bias-correction`. Our own training does not change.
5. No new emails are generated. The 40 training desks exist already (the watching night's worlds).

## 10. What is cut

A test of how the context is structured (agreed with Paul: not needed), new email data, a second base adapter, and
any change to the talk.

## 11. What changed when it started (30 Nov, 02:15)

- Part 1 (`scripts/final_night.sh`) started at 02:10: pre-flight, the company base, the company weights, R7 on the
  look world with gate R, then R1, R2, R3, R5, R6 on the check world. Part 2 (`scripts/final_night2.sh`) waits for it.
- Part 2 first runs R8 on 10 old emails (tier tiny, no test-week email): a real-model check that the adapter swap
  works. If it fails, R8 and R9 are left out.
- Cut: extra step 1 (run F with bias correction). Its training script has no switch for it, and new training code
  at night was not worth the risk. In its place: R4 on the check world.
- Cut: the second seed of R8. R8 trains nothing, so a second seed would give the same answers. R3 keeps its second
  seed.
- R7 on the check world uses `scripts/final_mails.py` (the check world's 308 emails, 306 counted: 70 hard, 236 safe).
  It refuses the exam world.
- Scores of this night go to `results/final-night/`, never to `results/fresh/`.
- One rule was bent at 00:42 (the guard killed the first start on memory pressure from other apps; Ammar closed
  them and started again with the same settings).
