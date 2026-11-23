# Plan: make the model follow its notebook, in one night

Branch `d/overnight-3b`. Written 23 Nov 2026. Status: **plan only, nothing built or run.**
It comes after `docs/plans/overnight-3b.md` (tries 6 and 6b) and does not replace it.

## The problem

The model (the "brain") gets an email, a ship table and a notebook. A note in the notebook can change the right answer, for example "this customer is blocked". The brain follows such a note in 40 of 78 cases (51.3%, try 4, `results/brain2_obey_compare.json`). The bar is 80% (gate R3).

So far every fix was the same kind: train again with other notes. This plan looks at the problem from the other side.

## What the old results already say (looked at again on 23 Nov)

No new model run was needed for this. Rows 1 to 3 come from the per-email rows in `results/brain2_obey_compare.json`. Rows 4 to 6 were counted from the history data with a throwaway script; step 0 of the night counts them again into a results file.

| # | What we see | What it means |
|---|---|---|
| 1 | When try 4 ignores a note, it answers **A** in 37 of 38 cases (try 5: 55 of 57). A is the first row: the ship with the most money. | The brain is not confused. It has a habit: "take the top-money ship". The note loses against the habit. |
| 2 | Notes that name one thing (a refused ship, a closed port): 32 of 39 followed in try 4. "Blocked customer": 0 of 13. | The brain can follow a note when it finds the named thing in the email or the table. The customer note is the one whose "ignore" twin came up more often in training (try 6 fixes that). |
| 3 | Rules that need a check of every row (age limit, no scrubber): 8 of 26 in try 4. The table shows the build year, not the age. | For an age rule the brain must subtract for every ship and then pick the best ship that is left. That is several steps inside one answer letter. |
| 4 | In the training data, 591 of 727 real answers are the top-money ship (81%). Since try 1b the table also has a "money rank" column. | "Take rank 1" is right 4 times out of 5 and costs one look. **We built this shortcut ourselves.** Try 5 reads the table best and obeys worst. The two skills fight. |
| 5 | The notebook block is at the top of the prompt. The email and the whole table come after it. The answer is asked at the very end (`src/argo/models/prompt.py`). | The note is about 700 tokens away from the answer. The money rank is right next to it. |
| 6 | 388 of 727 real training emails carry one real note about the port Iskenderun. The "port closed" note is shown on 108 emails, and only 9 of them go to Iskenderun (all 9 have the answer "no ship"). | The real data shows a "port closed" note 99 times where it must be ignored. It teaches "notes are mostly noise". |

One more thing, about the measure. Gate R4 ("fooled") counts every wrong answer on an email with a distractor note. In try 4, 3 of the 6 "fooled" cases are the brain answering A where the operator had picked B. The brain would likely do that with no note at all. So R4 may count normal mistakes as "fooled".

## The idea

The obvious fixes all try to make the note win the fight against the money habit: a fairer mix (try 6), no distractors (try 6b), more training, a bigger model (tested, no gain).

The fixes here **end the fight** instead. Three ways, from cheap to expensive:

### Fix A: "Listen, then turn up the volume" (no training)

Ask the same brain twice: once with the notebook, once without. The difference between the two answers is what the note changed. Then make that difference count more:

    final score = score with note + alpha × (score with note − score without note)

- **Why it could work:** maybe the note already pushes the right letter up, just not past "A". Then a larger alpha flips the answer. If there is no note that matters, both scores are the same and nothing changes.
- **It is also a test:** if the difference points to the right letter in most cases, the brain does hear the note, only too quietly. If not, the brain is deaf to it and fix A cannot work.
- **Known method:** "context-aware decoding" (Shi et al., 2023).
- **What changes:** two model calls per email instead of one. No new adapter.

### Fix B: "Check first, pick second" (no training at first)

Do not ask "which ship?" in one step. Ask two simpler questions:

1. **Check:** for every ship row, ask the model: "Do the notes forbid this ship for this request? yes or no." The check prompt has the notes, the request (customer, ports) and one ship (name, age, scrubber). **It has no money in it.** So the habit has nothing to grab.
2. **Pick:** the ships that are still allowed go to the picker, which takes the best one. No ship left means "no ship".

- **Why it could work:** yes/no about one ship is much easier than a whole table, and it is exactly the step that fails today (row 3: 8 of 26). A closed port forbids every row, so "no ship" comes out by itself.
- **How it differs from our code filter (V4a-filter):** there, hand-written keyword rules read the note. Here the **model** reads the note. Code only removes the rows the model marked.
- **The story for the course:** the notebook (context memory) decides what is **allowed**. The trained brain (parameter memory) decides what is **best**. The two memories stop overwriting each other.
- **Two pickers to compare:** the calculator, and the try-5 brain (which reads the table at 88 to 90%).
- First with the untrained base model (zero-shot). Only if it is close but not enough: a small adapter for the check question.

### Fix C: a new prompt and paired examples (one training run, "try 8")

Keep one model call, but change what it sees. All changes together in one run:

- **The notebook moves to the end**, right before "Reply with one letter".
- **The table gets an "age" column**, so an age rule is a look-up, not a subtraction.
- **The task line says the order:** "First check the notebook: a note can rule out ships or the whole request. Then choose the best remaining ship."
- **Paired examples:** every made-up note example gets a twin: the same email, the same row order, without the note. The only difference between the two is the note, and the answers differ. Today the twin is missing, so the brain cannot see what the note did.
- **Real notes only as in the test:** use the same line choice as V4a-r uses in the stream (check in step 0 whether training and stream differ here; see row 6).
- The mix is the fair mix of try 6.

### Fix D: measure "fooled" the right way

Fooled = the answer **changes** when the distractor is added (compared with the same email without it). We report the old R4 and the new one side by side. Fix A gives the "without" answers for free.

## The night, in order

Ordered by what tells us the most per minute. All model jobs through `scripts/guard.py`, one at a time.

| Step | What | Model time |
|---|---|---|
| 0 | No model. Build a **selection set**: 240 obey cases on history/train emails (160 changing notes, 80 distractors), new seed. Count the rows 4 to 6 above into `results/obey_diagnosis.json`. | 0 |
| 1 | **Fix A.** Scores with and without the note for the base model, try 4 and try 5 on the selection set. Report: how often the difference points to the right letter. Choose alpha on the selection set. Also: the obey test with shuffled rows (does the habit weaken when A is not the top ship?). | about 30 min |
| 2 | **Fix B.** Check prompts on the selection set with the base model, two wordings. Report: yes/no right per row, then obey and fooled for the whole chain with both pickers. | about 30 min |
| 3 | **Fix C.** Train try 8. | about 90 to 110 min |
| 4 | **Final test.** At most 3 candidates (best of A, best of B, try 8), each **once** on the 117 dev emails, plus dev sorted and shuffled (R1, R2). Predictions are written and committed before this step. | about 45 min |
| 5 | **Stream**, only for a candidate that passes R1 to R4: a prediction first, then V4a-r on ext-1 with a new run id. Never the old run folders. | about 40 min |
| 6 | Only if time is left: the checkpoint scan and try 6 from `overnight-3b.md` (if no teammate ran try 6). | about 3 h |

Steps 0 to 4 take about 4 hours. With step 5 about 5 hours.

## How we keep it honest

- **Choose on one set, test on another.** Alpha, the check wording and the picker are chosen on the selection set (train emails). The 117 dev emails are used once per final candidate. We say in the report that we took the best of up to 3 candidates.
- **The selection set flatters trained brains** a little: they saw these emails in training (with other notes). That is why only the dev result counts.
- **The gates stay:** R1 ≥ 87.1, R2 ≥ 85, R3 obey ≥ 80%, R4 fooled ≤ 10%. For fixes A and B they are measured on the **whole chain** (all calls together). Every obey number comes with n and its 95% range.
- **Post-hoc label.** Fixes A and B were thought of after seeing the results, like the code filter. The paper says so.
- **The wall stays.** The check prompt sees only public things: note text, customer, ports, ship name, build year, scrubber.
- **Old prompts stay the default.** New layouts get a flag, so every old run can be built again.
- **Training prompts stay at 1024 tokens or less.** The longest is 951 now. The age column adds a few tokens per row: check in the dry run, 0 dropped.

## Guesses before the night (Claude, 23 Nov)

Written down so we can check them. These are guesses, not results.

| Candidate | Obey on the 117 dev emails (n = 78) | Risk |
|---|---|---|
| Fix A, best alpha | 60 to 75% | Fooled goes up when alpha is large |
| Fix B, base model + calculator pick | 65 to 85% | Zero-shot yes/no is weak on age notes; R1 drops if it forbids good ships |
| Fix C, try 8 | 55 to 75% | Four changes at once: if it works, we do not know which one did it |
| At least one passes all four gates | about 1 in 3 | |

## What each result means in the morning

| Result | What we do |
|---|---|
| Fix A or B passes | New system version (name it V4a-loud or V4a-check). Stream run with a prediction. Tuesday: one extra line on slide 3. The main message for the paper: the notebook and the weights must not answer in the same step. |
| Only try 8 passes | The single brain works with the new prompt. Stream run. Later: small runs to find which of the four changes mattered. |
| Close (70 to 79%) | No stream run. Report the number and the range. Decide with the team whether one more night is worth it. |
| Nothing above try 4 | **Stop for good.** The paper reports: the brain reads the table, it does not follow notes, and the table at the top of this page says why. That is a clear finding, not a hole. |

Tuesday's slides do not change unless a number is confirmed on the dev test.

## Needs Ammar's OK before the start

1. **One more training try (try 8).** The stop rule of `overnight-3b.md` allowed tries 6 and 7 only. Write it in `docs/DECISIONS.md` as O3.
2. **Gate R4 gets a second definition** (Fix D). Both are reported.
3. **R3 and R4 may be passed by a chain of calls** (fixes A and B), not only by one brain call.
4. **Free memory.** Last night 4.1 to 4.7 GB were free and nothing ran. Without the demo build 6.5 GB is enough (4.75 GB peak + 1.5 GB guard line). With the demo build it is 8 GB. Close Chrome and the other Claude sessions before bed.

## Before the start

- [ ] O3 in `docs/DECISIONS.md`.
- [ ] Code built with tests, `make check` passes, committed. Dry runs: right counts, 0 dropped for length.
- [ ] Guesses above committed before step 4.
- [ ] Strong charger, `caffeinate` tied to the job, battery guard running, nothing holds the model lock.
- [ ] Enough free memory (point 4 above). If it is still not enough one hour after the code is done: stop and write down why.

## Code to build (all with tests, no model in tests)

- `scripts/obey_listen.py`: scores with and without the note, alpha sweep, paired "fooled" (steps 1 and 4).
- `src/argo/models/check.py` and `scripts/obey_check.py`: the check prompt, yes/no by label score, the chain with a picker (steps 2 and 4).
- `src/argo/models/prompt.py`: flags for "notebook last" and the age column. `src/argo/models/train2.py`: paired examples and the selection set. `scripts/train_brain2.py`: flags for try 8.
- For a stream run of fix B with the brain as picker: switch the adapter off for the check calls (one model in memory, never two).

## Not in this plan

- No 7B, no cloud, no paid API.
- No change to the librarian, the router or the code filter.
- No new data worlds. No stream run before the gates pass.
- No push, no merge to main.
