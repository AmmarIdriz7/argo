# Argo

**An assistant that learns which ship to send.**
INFO 290T, Continual Learning in AI, Fall 2026. Paul Zeller, Anton Gasenzer, Ammar Idriz.

Every cargo request raises one question: which of our ships should take it? The answer depends on the fleet and on company knowledge that is partly unwritten and keeps changing. Argo suggests a ship, the operator accepts or overrules with a reason, and Argo learns: new facts and stated rules go into its context, patterns across many corrections go into its weights through weekly retraining with replay.

We test it in a simulated shipping company where we know the right ship for every request: six months of history, then eight weeks in which a port closes and reopens, ships are bought, emission costs shift the trade-offs and a customer is blacklisted.

## Status (24 Nov)

All versions are built and have run in two test worlds. No planned version clearly beats the calculator yet. The newest runs test four quick fixes for the notebook and the weekly retraining. We thought of these fixes after we saw results, and we wrote our guesses down before the runs (`docs/writeup/PREDICTIONS_NIGHT2.md`). Full report: [docs/STATUS_EXT.md](docs/STATUS_EXT.md). The quick fixes and their results: [docs/plans/night-23nov.md](docs/plans/night-23nov.md), section Results.

**The 8 test weeks, world ext-1** (right ships per 100 emails; `docs/STATUS_EXT.md`, section 2, and `results/night2_facts.json`):

| Version | All test emails (n=331) | Just after a change (n=600) |
|---|---|---|
| Calculator, the bar to beat (B3) | 69.8 | 59.5 |
| Untrained model (V1) | 32.6 | 20.7 |
| Trained model (V2-r) | 69.5 | 59.5 |
| + notebook, model try 4 (V4a-r) | 64.4 | 58.5 |
| + notebook, model try 6b, only notes about this email (V4a-n6b) | 40.8 | 25.8 |
| + weekly retraining, with replay (V4b-r) | 67.7 | 57.7 |
| + weekly retraining, with replay, every correction used 10 times (V4b-replay-s10) | 70.7 | 57.2 |
| + weekly retraining, no replay (V4b-r) | 61.3 | 50.7 |
| Notebook + weekly retraining, model try 4 (V4c-r) | 67.4 | 60.2 |
| Notebook + weekly retraining, model try 6b, only notes about this email, every correction used 10 times (V4c-n-s10) | 72.5 | 58.8 |
| Extra, not planned: notebook applied by simple code (V4a-filter-r) | 81.3 | 75.3 |
| Extra, not planned: + notebook, model try 8, only notes about this email (V4a-t8) | 61.3 | 48.7 |
| Limit: calculator with every written rule (B4) | 87.0 | 87.2 |

The four rows with try 6b, try 8 or "10 times" are the newest runs (`runs/ext1-v4a-n6b-full`, `ext1-v4b-replay-s10-full`, `ext1-v4c-n-s10-full`, `ext1-v4a-t8-full`). "Only notes about this email" is the note rule: the model sees a note only if it names this email's customer, one of its ports or a ship in its table. Notes that name no customer, port or ship Argo knows (like the new carbon cost) are always shown. Below, the points of a difference are always counted on the same emails; in brackets is the 95% range. "Not clear" means the range includes 0.

- **+ notebook with try 6b collapsed.** Try 6b follows every note it sees. Even with the note rule it said "no ship" on 236 of the 277 test emails that the model answers itself (try 4: 19). Every wrong "no ship" had a note in its prompt, mostly notes Argo wrote from its own corrections, or general news. It is clearly below the calculator: −33.7 just after a change (−40.0 to −27.2).
- **Try 8 is better than try 6b, but still below the calculator.** It said "no ship" on 132 of the 277 emails: −10.8 just after a change (−15.8 to −5.5). It ran only as an extra: it failed the note test (see the next table), and we added it after we saw the try 6b result.
- **Using every correction 10 times changes little.** Against using it once: +3.0 on all test emails (−0.6 to 6.6) and −0.5 just after a change (−4.0 to 3.2), both not clear. It keeps old skills a bit better: 92 and 93 of 98 old emails right after weeks 4 and 8 (before: 87 and 87).
- **Weekly retraining repaired the broken notebook model.** The new "both" starts like try 6b (week 1: 65.1) and is back after the first retraining. On all test emails it is now the best Argo version except the extra with simple code: +2.7 against the calculator (−1.8 to 7.6, not clear), and clearly better than the old "both" (+5.1, 0.6 to 9.7). Just after a change it gains nothing (−0.7, −4.8 to 3.7, not clear).

So the bars on slide 3 (just after a change) stay as they were. By the rule we wrote before the night, a bar changes only if its new run is better just after a change. Both are lower: "+ notebook" 25.8 (the bar stays at 58.5) and "+ weekly retraining" 57.2 (the bar stays at 57.7).

In the second world (ext-seed2, n=308 and n=600) the picture is the same. The extra with simple code gains less there (+3.9 points on all emails, not clear), and the bad no-replay week of ext-1 did not repeat. Two of the new runs were repeated there: + notebook with try 6b and the note rule collapses (41.6 on all test emails, 23.5 just after a change; calculator 76.6 and 59.8), and every correction 10 times makes no clear change (76.0 and 59.7). The new "both" and try 8 have not run there yet.

**The model's own tests on past emails** (238 dev emails for the table, 117 dev emails with one made-up note each, and 39 near misses: notes about the right customer that do not apply; `docs/STATUS_EXT.md`, section 7, `results/night2_gates_try6b.json`, `results/night2_gates_try8.json`):

| Test | Bar | Try 4 (notebook model of the old runs) | Try 5 (plain model in the runs) | Try 6b, no note rule | Try 6b, note rule on (notebook model of the new runs) | Try 8, note rule on (only in the extra run) |
|---|---|---|---|---|---|---|
| Right ship, sorted table | at least 87.1 | 88.7 | 89.5 | 88.2 | 85.7 | 88.2 |
| Right ship, shuffled table | at least 85 | 81.1 | 88.2 | 82.8 | 84.9 | 85.3 |
| Follows a note that changes the answer | at least 80% | 51.3% (40 of 78) | 26.9% (21 of 78) | 91.0% (71 of 78) | 89.7% (70 of 78) | 71.8% (56 of 78) |
| Fooled by a note that should not matter | at most 10% | 15.4% (6 of 39) | 10.3% (4 of 39) | 92.3% (36 of 39) | not shown: the rule hides all 39 | not shown: the rule hides all 39 |
| Near miss: the answer changes | none | not tested | not tested | not tested | 79.5% (31 of 39) | 15.4% (6 of 39) |

Try 6b was trained with no notes to ignore. It shows that the small model is able to follow notes, but it follows every note. The note rule hides the far notes, but not the near misses: try 6b still changes its answer on 31 of 39. With the rule it also misses both table bars, but it was allowed to run on the test weeks without passing all tests (decision O3 in `docs/DECISIONS.md`). Try 8 was trained with near misses, with the old emails where the top ship was wrong used 3 times, with the notebook last in the prompt, and with an age column in the ship table. It is fooled by only 6 of 39 near misses (but 27 of the 39 near-miss notes use sentences from try 8's training, so this number flatters try 8). It follows only 56 of 78 notes that change the answer, under the bar of 80%. So by the plan it did not run on the test weeks; it ran there only as the extra above. These tests on old emails could not see the collapse in the test weeks: with the note rule, 699 of the 727 old training emails have no note at all, and neither model saw notes like Argo's own correction notes in training.

A bigger model was not better in the one try we ran: a 7B model on free Colab got 68.9 right of 100 dev emails, our 3B model 71.0 with the same settings (`docs/COLAB_CHECK.md` on branch `d/colab-check`). That try did not test notes.

## Start here

| If you want to | Read |
|---|---|
| See the numbers of the two test worlds | [docs/STATUS_EXT.md](docs/STATUS_EXT.md); the newest runs, with the quick fixes: [docs/plans/night-23nov.md](docs/plans/night-23nov.md), section Results |
| See the first night run on Paul's data (21 Nov) | [docs/STATUS.md](docs/STATUS.md) |
| See the training tries and the plan for the next step | [docs/plans/overnight-3b.md](docs/plans/overnight-3b.md), [docs/plans/overnight-obey-fix.md](docs/plans/overnight-obey-fix.md), [docs/plans/night-23nov.md](docs/plans/night-23nov.md) (try 8, what comes next) |
| Read the paper draft | [docs/writeup/PAPER_DRAFT.md](docs/writeup/PAPER_DRAFT.md) |
| See Tuesday's slides and questions | [docs/tuesday/](docs/tuesday/) |
| Know what we found in Paul's data | [docs/FOR_PAUL.md](docs/FOR_PAUL.md) |
| Know who does what by when (19 Nov, partly old) | [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md) |
| Understand the experiment | [docs/EXPERIMENT_DESIGN.md](docs/EXPERIMENT_DESIGN.md) |
| Know where the data comes from | [docs/DATA_STRATEGY.md](docs/DATA_STRATEGY.md) |
| Talk to an expert | [docs/EXPERT_INTERVIEW_GUIDE.md](docs/EXPERT_INTERVIEW_GUIDE.md) |
| Read the old workstream briefs (19 Nov, partly replaced) | [docs/workstreams/](docs/workstreams/) |
| See what was decided and what is open | [docs/DECISIONS.md](docs/DECISIONS.md) |
| See what we proposed | [docs/proposal/](docs/proposal/) |

## How to run

Needs Python 3.11 and a Mac with Apple silicon (the model runs with MLX). The Qwen models must be in `~/.cache/huggingface` already: the Makefile sets `HF_HUB_OFFLINE=1`, so nothing is downloaded.

```
git clone git@github.com:AmmarIdriz7/argo.git
cd argo
make setup      # makes .venv and installs Argo
make check      # ruff + all tests. Must pass before every commit.
make data       # gate G1: our baselines must give the numbers in Paul's validation-report.json
make smoke      # gate G3: two stream weeks with B3 and V1 (V1 through the memory guard)
make queue      # runs every job in configs/jobs.yaml, one after another, each through the guard
make report     # builds results/table.md and viewer/data.js from the run folders in runs/
make night      # = make data, then make queue, then make report
```

One run by hand: `make run SYSTEM=V1 TIER=dev`.
A finished job is skipped the next time, so a restart costs nothing.
When Paul sends new data: put it in `argo-sim/`, then `make data && make queue && make report`.

**Watch it:** open `viewer/index.html` in the browser (it works offline). Press play to see 8 pretend weeks: each email, the ship table, Argo's choice, the person's reply, what went into the notebook, and the score per week. `make report` must run first, it writes `viewer/data.js`.

### The memory guard, and why

On 20 Nov at 23:44 a model test filled all 16 GB of the laptop and it froze (see [docs/MEMORY_INCIDENT.md](docs/MEMORY_INCIDENT.md)). So now:

- Every model job runs as a child of `scripts/guard.py`. The guard measures the job every 2 seconds and kills it above 8 GB, or when free memory falls below 1.5 GB, or when macOS says memory pressure is critical. It writes everything to `runs/night/guard.log`.
- The guard holds a lock file (`runs/night/model.lock`), so only one model runs at a time.
- LoRA training goes only through `scripts/mlx_lora.py`. It refuses batch size above 1, sequence length above 1024 and more than 8 layers.
- Inside the job, `src/argo/models/mlx_safe.py` sets MLX memory limits before the model loads.

Never start a model script directly. Use `make run`, `make smoke` or `make queue`.

## Layout

```
argo-sim/          Paul's simulator and data. Never edit it.
src/argo/
  schemas.py       data contracts, public and hidden
  interfaces.py    the interfaces every system follows
  sim/             data door (course.py) and operator wrapper: Paul's files in, public views and hidden truth out
  eval/            harness (the stream loop), baselines, metrics, report
  context/         notebook, librarian, router
  models/          ranker, prompts, LoRA training, weekly retrain, MLX memory limits
scripts/           guard, queue, runs, checks, speed test
configs/           night.yaml (all settings), jobs.yaml (the job list)
data/              paraphrases.json (80 operator wordings written by Claude)
runs/              raw run output, not committed; runs/night/STATE.md is the night log
results/           tables and figures the deck and writeup cite
viewer/            the play page
docs/              plan, decisions, status, notes for Paul, AI-use log
```

## Dates

| | |
|---|---|
| Tue 24 Nov | Project studio |
| Tue 1 or Thu 3 Dec | Presentation |
| Fri 11 Dec | Writeup due, we submit on 10 Dec |

## What happened, by date

Newest at the bottom. Details are in the files named.

**Earlier**

- **19 Nov:** plan, experiment design and data contracts.
- **20 Nov:** kickoff with the team. The decisions are in `docs/DECISIONS.md`.
- **20 Nov, 23:44:** a model test filled the 16 GB laptop and it froze. Since then every model job runs through the memory guard (see above).
- **20 to 21 Nov:** night run. Argo was built on Paul's data and the first versions ran (`docs/STATUS.md`).
- **21 to 22 Nov:** five tries to teach the model ("the brain") two skills: to read the ship table, and to follow a note in its notebook (`docs/plans/brain-reads-numbers.md`). The table part works. The note part does not: the best try follows a note 51.3% of the time (40 of 78), and the goal is 80%.
- **22 Nov:** extended test data and the status report (`docs/STATUS_EXT.md`), slides for Tuesday (`docs/tuesday/`). All branches pushed to GitHub. The newest work is on branch `a/ext-data`.
- **22 Nov, evening:** plan for one more night on the brain (`docs/plans/overnight-3b.md`, branch `d/overnight-3b`).

**Night of 22 to 23 Nov: the last tries for the brain (branch `d/overnight-3b`)**

The question for the night: can the brain learn to follow a note in its notebook? The bar is 80%.

- **01:56:** Ammar approved tries 6 and 7, beyond the limit of 4 tries. This is written in `docs/DECISIONS.md` (O1).
- **About 02:00:** the code for the night was built, tested and committed (`c9c26e5`). `make check` passed, with 321 tests. The code does three things:
  1. It scores every saved version of the brain from tries 4 and 5 again, on the full note test.
  2. It gives try 6 a fairer mix of training notes. Before, a fake note that should be ignored came up more often than the real note with the same sentence. So the brain learned to ignore that sentence.
  3. It makes the choice of the best saved version stricter.
- **About 02:00:** test runs without the model (dry runs) were all correct. Try 6 has 2,527 training examples, none are too long, and the note mix is fair. Try 4's training data, built again with the new code, is exactly the same as before, so nothing old broke.
- **02:00 to 03:00:** the model jobs needed 8 GB of free memory before the start, because a second session was building the demo at the same time. The laptop had only 4.1 to 4.7 GB free the whole hour (about 19 Claude sessions, Chrome and other apps open). The check ran every minute, 60 times, and never passed.
- **03:00:** the rule was "stop if it is still not ready after one hour". So we stopped. **No model job ran, and there are no new numbers.** The best is still try 4: it follows a note 51.3% of the time (40 of 78, range 40.4 to 62.1).
- **03:05:** results written at the end of `docs/plans/overnight-3b.md`, plus a line in `docs/AI_USE_LOG.md`. Nothing was pushed.

**23 Nov, day**

- **Try 6b ran on a second laptop** (M1 Max, 14:15 to 16:27), from a zip with the code and a short guide (`docs/RUN_TRY6.md`). Try 6b trains without any note that must be ignored. It was a test, not a version we planned to use.
- **Result: the model can follow notes.** It follows a note that changes the answer in 71 of 78 cases (91.0%, range 82.6 to 95.6). Try 4 had 40 of 78. The bar is 80%.
- **The catch:** it now follows every note, also notes about another customer, port or ship. It is fooled in 36 of 39 cases (bar: at most 10%). It also misses one of the two table checks (82.8, bar 85).
- **What we learn:** the model is not too small. Our training mix was the problem. The numbers are at the end of `docs/plans/overnight-3b.md`.
- **Plan for the next night:** `docs/plans/overnight-obey-fix.md`. Main ideas: show the model only the notes that are about this email, use every correction more than once, and let the model only check ships while the calculator ranks them. Nothing of it is built or run yet.
- All branches are on GitHub, also `d/overnight-3b` and the demo branch `e/demo-map`.
- **Evening: every place that names our results is brought up to date.** Slide 3 of the Tuesday deck is rebuilt (test weeks on the left, the note test on the right) and the presenter guide follows it. The demo page tells the new state in chapters 2 and 6, on its Scores page and in About (branch `e/demo-map`, published again). Here: the Status part at the top of this file, `docs/STATUS_EXT.md` (section 7), the paper draft (abstract, 6.2, 7.2, 9, Appendix B, title), the tries figure (`results/paper/F3_brain2_tries.png`) and `docs/tuesday/`. No stream number changed, because try 6b ran on no stream.

- **Late evening:** Ammar wants new test-week numbers for Tuesday, with the quick fixes. The four fixes are built with tests, and the night is one command: `bash scripts/night2.sh` (`docs/plans/night-23nov.md`, decision O3). Guesses for every run are in `docs/writeup/PREDICTIONS_NIGHT2.md`.

**24 Nov, night**

- **00:17 to 04:51, plus one extra run until 05:10:** the night ran (`bash scripts/night2.sh`, `docs/plans/night-23nov.md`): the checks of try 6b and try 8 on old emails, the training of try 8, and the test-week runs in both worlds. Every job ended with exit 0, the memory guard stopped nothing (highest peak 4.66 GB), and no weekly training failed.
- **+ notebook with try 6b and the note rule collapsed.** It followed every note and said "no ship" on 236 of the 277 test emails it answers itself: 25.8 right per 100 just after a change (before: 58.5), 40.8 on all test emails. The same in the second world (23.5 and 41.6). We had named this as the main risk, but we had guessed 61 just after a change.
- **Try 8** (trained with near misses, exceptions 3 times, the note last, an age column) failed the note test on old emails: 56 of 78, bar 80%. So by the plan it did not run. Because try 6b collapsed, we added it as an extra: 48.7 just after a change, 61.3 on all test emails, "no ship" on 132 of 277.
- **Every correction used 10 times** in the weekly retraining: no clear change (57.2 and 70.7; second world 59.7 and 76.0). Old skills are kept a bit better (92 and 93 of 98, before 87 and 87).
- **Both together** (try 6b, the note rule, every correction 10 times): the weekly retraining repaired the broken notebook model. 72.5 on all test emails against 69.8 for the calculator (+2.7, range −1.8 to 7.6, not clear), clearly better than the old "both" (+5.1, range 0.6 to 9.7). Just after a change 58.8, no gain.
- **Slide 3 does not change.** By the rule written before the night, a bar changes only if its new run is better just after a change. Both are lower: "+ notebook" 25.8 (bar 58.5), "+ weekly retraining" 57.2 (bar 57.7). All numbers with their runs: `results/night2_facts.json`.

**Next:** (1) teach the notebook model which notes apply, with notes that look like real ones: Argo's own correction notes and general news, not only made-up near misses. (2) Run "both" (notebook + weekly retraining) again in the second world, and with a better notebook model. (3) If it still does not beat the calculator just after a change, the paper says so, with these numbers.
