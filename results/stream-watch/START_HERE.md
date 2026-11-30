# Stream-watch: start here

For Ammar, Paul and Anton. Written by Claude (Fable 5.2).

**What this is.** A side experiment for Argo, started by Ammar on 29 Nov 2026. Claude built it and ran it on
a second Mac (M1 Max, 64 GB) in one evening and night. **No second person has checked it
yet.** All data is synthetic (the Argo simulator). Nothing is committed and nothing is pushed.

**State of this package.** Packed on 29 Nov 2026, 23:43 (the clock of the second Mac). 13 runs on the test weeks are done and in the table below. Still running or queued when this was packed: the ship-age test; A-replay with a second seed; the 40-desk run with replay and yes/no answers only; the long test (the cases per rule, for every weekly adapter) of the extra runs. When they are done, a newer package replaces this one.

## 1. The question

The watching night found: with no rule in the prompt, 5 to 40 new cases do not teach the weights a new rule. One
desk sees a new rule only 14 to 28 times in the 8 test weeks. So "weights, no reason given" was left out of the 8
weeks. The question: **what if there is enough mail?**

This is the watching test, moved into the 8 test weeks:

1. Argo answers the emails of a week. There is no note and no rule sentence in the prompt.
2. The operator says "right", or names the right ship.
3. The model trains one pass on these decisions (LoRA, the watching night's recipe), from last week's adapter.
4. The new adapter answers the next week's emails.

Words used here:

- **Case:** one question, "Is this ship allowed for this request?", with its right answer, as in the watching
  night. The answer is "yes", or "no" and one reason word.
- **Desk:** one simulated world. Every desk is the same company: the same ships, rules and dates. Only the emails
  differ. "40 desks" means the emails of 40 worlds together. It stands for a company with much more mail.
- **Replay:** old cases are mixed into each training, one old case per new case.
- **Base:** the model before the 8 weeks. It is the watching night's run W, trained again on the second Mac.
- **Hard email** (in the code: delta email): the calculator's ship is wrong. **Safe email:** it is right.
- **Correction:** an asked email that Argo got wrong, so the operator had to name the right answer.

## 2. The runs, and what came out

Every run answers the look world's 331 test emails (ext-1), counted as in the main night: 91 hard, 231 safe, 268
asked. The emails of week N are answered by the adapter after week N−1. The "old emails' test" is the watching
night's test of 600 cases from April to September. It shows what was forgotten. The base has 98.0% there.

| Run | What | Hard emails right (of 91) | Safe emails broken (of 231) | Corrections (of 268) | Old emails' test after week 8 |
|---|---|---|---|---|---|
| **frozen** | the base, no training in the 8 weeks | 26 | 1 | 66 | 98.0% |
| **D1-replay** | 1 desk, replay | 53 | 20 | 58 | 95.0% |
| **D1-norep** | 1 desk, no replay | 47 | 10 | 54 | 71.2% |
| **D1-replay-bc** | 1 desk, replay, Adam with bias correction | 53 | 19 | 57 | 97.8% |
| **D1-norep-bc** | 1 desk, no replay, Adam with bias correction | 45 | 10 | 56 | 93.0% |
| **A10-replay** | 10 desks, replay | 73 | 6 | 24 | 96.8% |
| **A-replay** | 40 desks, replay | 70 | 5 | 26 | 97.3% |
| **A-norep** | 40 desks, no replay | 81 | 5 | 15 | 88.8% |
| **A-norep-s1** | 40 desks, no replay, second seed | 81 | 5 | 15 | 89.0% |
| **C-replay** | 20 desks, the mistakes come first, replay | 61 | 7 | 37 | 91.7% |
| **C-norep** | 20 desks, the mistakes come first, no replay | 53 | 8 | 46 | 89.0% |
| **frozen-yesno** | the yes/no base (no reason word), no training in the 8 weeks | 19 | 5 | 77 | 94.5% |
| **A-norep-yesno** | 40 desks, no replay, yes/no answers only | 75 | 6 | 22 | 82.0% |
| main night R2: notes | another system | 88 | 1 | 4 | – |
| main night R3: weights with replay | another system | 65 | 6 | 32 | – |
| main night R5: weights, no replay | another system | 51 | 43 | 83 | – |
| main night R1: frozen | another system | 28 | 0 | 63 | – |

The main night's rows are another system (cards, two questions, the operator's rule sentence, one desk). They are
here only to place the numbers.

What the runs show, in short. The long version, with the evidence for every line, is `ANALYSIS.md`.

1. **With enough mail the weights learned every new rule from decisions alone.** 40 desks, no replay: 81 of 91
   hard emails right, 15 corrections. 10 of the 15 are the first week of a change, 4 are one held-out ship, 1 is
   a miss the base already made. In weeks 7 and 8 every email was right. A second seed gave the same answer for
   all 331 emails.
2. **A new rule needed about 100 refused cases, and one week** (plus as many allowed cases). Not thousands. The
   thousands are what the base needs once, to learn the old rules from zero.
3. **Replay protected the past and slowed the present.** With replay the old emails' test stayed at 97%. Without
   replay it fell to 89%. But with replay a new rule took two to four weeks, not one.
4. **One desk is too little**, as the team said: 54 to 58 corrections, against 66 with no training at all.
5. **Training only on the mistakes swings** (the C runs). A rule that is learned gives no more cases, and falls
   away again some weeks later. Training on all decisions of the week was stable.
6. **It also works with yes/no answers only**, without the reason word: 75 of 91, and Parana's rule 28 of 28.
7. **Two side findings.** Every weekly training starts a new optimizer, and its first steps are up to 6.5 times
   larger than the learning rate says (`ANALYSIS.md`, 2g). And with Parana cases only, the model learned "no
   scrubber ships since October" for every customer. It needs other customers' scrubber ships as
   counter-examples (2h).

The notes are still ahead: 88 of 91 and 4 corrections. A note acts on the next email. A weekly training acts on
next week's emails.

## 3. How you could use it

Check it first (section 7). It is your call if and how you use it. It was built and run by an AI agent, so say so
in the AI-use note.

**For the talk (Tue 1 Dec).**

- Slide 5 says "Without a reason, the weights need thousands of cases", next to "A new rule comes 14 to 28 times
  in our 8 weeks". A listener may hear: a new rule needs thousands of cases. These runs say: thousands for the
  old rules from zero, about 100 refused cases for a new rule on top. A safe change that needs none of these
  runs: "… need thousands of cases to learn the old rules …". The takeaway slide says so already, in its small
  text.
- Two answers for the question minute. "Would more data fix the weights?" Yes for new rules, with the mail of 10
  to 40 desks, one week late. "Is replay always good?" No: it kept the old emails and slowed the new rules.

**For the report (11 Dec).**

- A short part "what if there is enough mail?" after the watching night. It turns "the weights cannot follow a
  new rule" into "one desk has too little mail for it; about 100 refused cases in a week were enough".
- Stability against plasticity in one table: replay and no replay, on the old emails and on the running emails
  (`ANALYSIS.md`, 2d).
- Shortcut learning as a question of the data: "Parana means no" did not show when every week had
  counter-examples (2b and 2h).

**For your own weekly training.**

- Try the Adam optimizer with bias correction. `scripts/sw_train.py --bias-correction` shows how: it adds two lines to the
  trainer's config file. One desk without replay then kept the old emails: 93.0% against 71.2%.
- The main night's weekly training (R3, R5) trained only when a correction changed a card. The C runs here
  swing in that kind of setting. One run that trains on all decisions of the week may be worth it.

## 4. Where one could go on

In the order I would do it.

1. **Check the headline numbers** from the answer files (section 7), or let a second agent check `ANALYSIS.md`,
   as you did for the two nights.
2. **Between 1 and 10 desks.** One desk failed. 10 desks worked (with replay). Where is the line? Try
   `--worlds 2`, `3` and `5`. Each takes 5 to 20 minutes on an M1 Max, plus 3 minutes for the short test.
3. **10 desks without replay**, and the 40-desk runs with bias correction. Does replay still slow the new rules?
4. **The check world**, once, for the best setting. This experiment never used it.
5. **A natural mix of cases.** Here a week's cases are picked: at most 100 refused cases per reason, and as many
   allowed cases.
6. **Notes and weights together.** A note carries the first week of a rule. The weights have the rule one week
   later. Can the note go then? This is your open test "take the note away".
7. **A second base.** All runs here start from one base adapter.

## 5. What is in this folder

Everything under `repo/` sits at its path in the Argo repo.

| File | What |
|---|---|
| `repo/results/stream-watch/ANALYSIS.md` | **Read this next.** What the runs show, with the evidence, the checked guesses and the limits |
| `repo/results/stream-watch/REPORT.md` | every number, as tables (made by `scripts/sw_report.py`) |
| `repo/results/stream-watch/summary.json` | the same numbers for a program |
| `repo/docs/plans/stream-watch.md` | the plan, with the guesses written before the runs |
| `repo/src/argo/eval/streamwatch.py` | the logic: which cases a week gives, replay, the tests, the scores |
| `repo/scripts/sw_build.py` | builds the case files (no model) |
| `repo/scripts/sw_train.py` | one run over the 8 weeks |
| `repo/scripts/sw_eval.py` | the tests of one run |
| `repo/scripts/sw_report.py` | writes `REPORT.md` and `summary.json` |
| `repo/scripts/sw_ages.py` | the side test on ship ages |
| `repo/scripts/sw_queue_*.sh` | the queues that ran, in this order: a, main, e, extra, tail |
| `repo/scripts/sw_pack.py` | made this folder |
| `repo/tests/test_streamwatch.py`, `test_sw_pack.py` | 14 and 3 tests, each number counted by hand |
| `repo/runs/stream-watch/PROGRESS.md` | the log of the evening, line by line |
| `repo/runs/stream-watch/<run>/weekNN/week.json` | what that week trained on |
| `repo/runs/stream-watch/<run>/eval/` | every answer of every test, with P(yes) |
| `repo/runs/stream-watch/cases/` | the case files that all runs used |
| `AI_USE_LOG_LINES.md` | the lines that checkout added to `docs/AI_USE_LOG.md` |

**No model weights are in here.** The adapters are 1.6 GB and stay on the second Mac.
Everything can be trained again from the case files.

In the copies of the run records, the path of the checkout is written as `<repo>` and the home folder as `~`.
Nothing else is changed.

## 6. How to put it into the repo, and how to run it again

**Put it in.** All files are new. Nothing in the repo is overwritten. The code was written on
`fresh/model-first`, commit `b6eb029`.

    cp -R repo/. /path/to/your/argo/
    cd /path/to/your/argo
    PYTHONPATH=src .venv/bin/python -m pytest tests/test_streamwatch.py tests/test_sw_pack.py -q    # 17 tests
    PYTHONPATH=src .venv/bin/python scripts/sw_report.py                       # writes REPORT.md again

`sw_report.py` also reads the watching night's case files in `runs/watch-night/cases/` (for run F's table). They
are not in git, but you have them from the watching night. `*.safetensors` is in the repo's `.gitignore`, so no
weights can get into git by mistake. If you take the code in, add a line to `docs/AI_USE_LOG.md`
(`AI_USE_LOG_LINES.md` has the lines written there).

**Run something again.** It needs the watching night's case files (`runs/watch-night/cases/`) and a base adapter.
The base is not in here, so train it first: 5,886 steps, 25 minutes on an M1 Max. The largest memory the guard
saw in any job was 3.4 GB.

    G=".venv/bin/python scripts/guard.py --lock runs/stream-watch/model.lock"
    export PYTHONPATH=src HF_HUB_OFFLINE=1

    # the base (run W again)
    $G --name sw-base -- .venv/bin/python scripts/watch_train.py --run base --variant W \
        --cases runs/watch-night/cases/train_seq.jsonl --n 9000 --dev runs/watch-night/cases/dev.jsonl \
        --out runs/stream-watch/base --save-every 0

    # a new run: 5 desks, no replay (the name is free)
    $G --name sw-A5 -- .venv/bin/python scripts/sw_train.py --run A5-norep \
        --pool runs/stream-watch/cases/pool.jsonl --worlds 5 --cap 100 --replay 0 \
        --base runs/stream-watch/base/ckpt/final --out runs/stream-watch/A5-norep

    # its short test: the look world's emails week by week, and the old emails' test after week 8
    $G --name sw-A5-eval -- .venv/bin/python scripts/sw_eval.py --run A5-norep --dir runs/stream-watch/A5-norep \
        --stream-weeks "" --history-weeks 8

Then add the run's name to `RUNS` and `WHAT` at the top of `scripts/sw_report.py`, and run `sw_report.py`.

Good to know:

- `sw_train.py` skips a week only when its adapter is there. So a run from this folder trains again from week 1.
- The queue scripts skip a step whose marker is in `runs/stream-watch/done/`. The markers are in here. To run a
  queue again from zero, delete that folder first.
- Other switches of `sw_train.py`: `--replay 1`, `--protocol corrections --mails …/pool_mails.jsonl` (the C runs),
  `--variant yesno` (it needs a base trained with `--variant yesno`), `--seed`, `--bias-correction`.

## 7. How it was checked, and what is not checked

Checked by Claude, in the session that built it:

- The watching night's 50 worlds and 6 case files were built again. They are byte-identical to
  `runs/watch-night/cases/`.
- The base repeats run W: 98.0% on the watching night's main test (W: 99.0%).
- The look world's email tables and right answers match the main night's run log for all 331 emails
  (`runs/fresh-r1-ext1-1/log.jsonl`). The counting gives 322, 91, 231 and 268, as in `results/fresh/scores.json`.
- An adapter swapped into a loaded model answers like a freshly loaded one (largest difference in P(yes): 0.003
  on 21 cases).
- 14 unit tests with hand-counted numbers. `ruff check` passes on the new files.
- The repo's whole test suite on the second Mac, with the new files in: 1,085 passed, 37 failed, 5 skipped. No failure is in a test of the new files, and none names them. 25 are your night and smoke tests: their practice step stops with "the real names could not be read, so the wall is not proven", because the check world `ext-seed2` is not on the second Mac. 12 are figure tests: matplotlib is not installed there (8 say so, 4 more are figure tests of `test_fresh_report.py`). So run `make check` on your machine after you copy the files in.
- The guesses were written before the runs (plan, sections 7 and 8). `ANALYSIS.md`, section 3, checks them.
  Several were wrong.
- A-norep ran with a second seed and gave the same answers.

Not checked:

- No second person and no second agent has read the code or the analysis.
- One run per setting, but for A-norep. One base adapter. One world for the email test (the look world).
- The numbers marked *(computed)* in `ANALYSIS.md` are not in `REPORT.md`. They were counted with short
  read-only Python from the answer files.

To check a number yourself: every answer is in `repo/runs/stream-watch/<run>/eval/`. The email test has one line
per email in `prequential/weekNN.answers.jsonl`, with `correct`, `choice`, `counted`, `delta`, `kind`, and P(yes)
for every ship that was asked.

## 8. The project rules that were kept

- The sealed exam world `ext-seed3` was never built, opened or read. The check world `ext-seed2` was not used.
- `argo-sim/` is unchanged. No file of the repo was changed. That checkout only has new lines at the end of
  `docs/AI_USE_LOG.md`.
- Every model job went through `scripts/guard.py`, one at a time with one lock. One exception: a 90-second speed
  test ran two small trainings side by side, to see if that is faster (it is not). The guard killed no job. One
  test start failed on an import error in the new code and ran after the fix.
- LoRA only through `scripts/mlx_lora.py`: batch 1, at most 1,024 tokens, 8 layers.
- The new code is in `src/argo/eval/` and `scripts/`, the harness side of the wall. The answer key is used for
  the training answer and for scoring, as in the watching night.
- Every run on the test weeks is named in `ANALYSIS.md` ("About this file"). Only the four D1 runs also trained on
  the look world's own decisions, week by week, after each week was answered.
- No paid API and no cloud. Everything ran on the Mac.
