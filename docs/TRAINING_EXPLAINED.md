# How the training works, and why we are stuck

Written 24 Nov 2026 for Paul and Anton, on branch `d/overnight-3b`. Every number has its file next to it. The trained weights are in the repo too (section 7), so you can check all of it yourself.

## 1. The short version

- **The model.** Qwen2.5 3B Instruct, in 4-bit, on a Mac with MLX. "3B" means about 3 billion numbers. We never change those.
- **Training adds an adapter (LoRA).** It is 3.3 million extra numbers (about 0.1% of the model) in the last 8 of the 36 layers. One adapter is one file of 13 MB: `adapters.safetensors`.
- **The model does not write text.** It reads one prompt. Then we read how likely each letter is as the next word: A, B, C ... (a ship in the table) or N (no ship). The most likely letter is the answer.
- **Training is supervised.** We show the model a prompt and the right letter. The training nudges the adapter so that this letter gets a bit more likely. For real old emails the right letter comes from the simulator's label file. For copies with a made-up note, our code works it out: the best ship that the note still allows, or N (`src/argo/models/train2.py`). One example is one step.
- **Why we are stuck, in one line:** 81% of the right answers in the training emails are the most profitable ship. So the cheapest way for the model to score is to copy the calculator, and it does. The emails where the calculator is wrong (the professor calls them **the delta**) are too few in the training data to change that.

## 2. What the model reads and answers

One real training example from try 5. The handbook, the email and the cargo line are cut short here (`...`). The ship table is complete: only one ship can do this email.

```
You are the chartering assistant of Argo Bulk. Choose the ship to offer for this email, or N for no ship.

Handbook:
Argo Bulk chartering handbook v1
How we choose a ship. Only quote ships that can reach the load port before the cancelling date ...
Customer rule: Anatolia Steel only accepts ships of 15 years or younger (build year counts). ...

Notebook:
- [rule] Atlas Cement only accepts ships of 7 years or younger.

Email from sophie@halyard.example, 2026-05-21
Subject: Cgo order 32k cement 4/9 Jun
acct Atlas Cement / 31.5k min/max bulk cement / Derince/Onne / 4/9 Jun / ...

Cargo: Customer Atlas Cement. 31,500 t cement, load Derince (TRDRC), discharge Onne (NGONN), ...

Ships that can do it, in random order (money = result after hire, thousand USD, higher is better):
label | ship | size | built | scrubber | open at | ballast nm | days spare | voyage days | money | money rank (1 = best)
A | Kehrwieder | handy | 2018 | no | Iskenderun | 875 | 9.3 | 50 | -221k | 1
N | no ship (decline)

Reply with one letter.
```

The right answer is **N**: the only ship is from 2018, and the note says "7 years or younger". The note is made up. The same email without the note has the answer A. We add made-up notes to copies of old emails so that the model sees notes that change the answer.

All 2,527 examples of try 5 are in `runs/brain2/try5/work/data/train.jsonl`, one per line; this one is line 765. The same file is there for try 4 and try 8. Try 6b was trained on another laptop, so its file is not here. Add `--dry-run` to a training command and it prints how many examples it would build, and their answer mix, without a model.

The code: the prompt is built in `src/argo/models/prompt.py`. The letter is read in `src/argo/models/ranker.py`. A training example has the same shape (`training_example` in `ranker.py`), so the model learns exactly the letter we later read.

## 3. How one training run works

`scripts/train_brain2.py` builds the examples, trains and checks. Only old emails are used, never the test weeks.

1. **Examples.** 727 of the 1,138 old emails from April to August (`history/train`), with the operator's final answer. The other 411 have no ship that can do them. In some tries we add copies of old emails with a made-up note: 900 or 1,800 of them.
2. **Shuffle and rank column.** The ship rows are in random order, and a "money rank" column shows the calculator's order. The earlier brain of the first night was trained on sorted tables. It only learned "take the first row": with shuffled rows it fell to 26.2% on the test weeks (`docs/plans/brain-reads-numbers.md`).
3. **Training.** `mlx_lm lora`, called only through `scripts/mlx_lora.py`. Batch size 1, learning rate 0.00002, LoRA rank 8, 8 layers, at most 1024 tokens per prompt. The loss counts only the answer (`Answer: N`), not the prompt (`--mask-prompt`). 2 or 3 passes over the examples. Try 5: 2,527 examples, 7,581 steps, 89 minutes (`runs/brain2/try5/summary.json`).
4. **Checks (gates)** on 238 other old emails from September (`history/dev`). 72 of them have no ship that can do them; they count as right for everyone.
   - R1: right ship with the table sorted by money, at least 87.1. The calculator gets 89.1 there (`docs/plans/brain-reads-numbers.md`).
   - R2: right ship with shuffled rows, at least 85.
   - R3: follows a made-up note that changes the answer, at least 80% (78 notes).
   - R4: fooled by a made-up note that should not change the answer, at most 10% (39 notes).
   - R3 and R4 add the notes to 117 of the check emails.
5. **Pick.** The training saves a few in-between versions (checkpoints). Only checkpoints that pass R1 are kept (R1 and R2 for try 6b and 8). Among those, 30 other old emails choose the one that follows notes best and is fooled least. It is copied to `runs/brain2/<try>/best/`. The results are in `gates.json` and `summary.json`.

## 4. The tries

The four with weights in the repo. R1 and R2 are on the 238 check emails. R3 and R4 are on the same 117 of them for every try (`docs/STATUS_EXT.md`, section 7).

| Try | What is new | Right ship, sorted (R1) | Right ship, shuffled (R2) | Follows a note (R3) | Fooled by a note (R4) | Where we use it |
|---|---|---|---|---|---|---|
| try4 | 900 made-up notes, each used twice | 88.7 | 81.1 | 40 of 78 (51.3%) | 6 of 39 (15.4%) | the "+ notebook" bar on slide 3 |
| try5 | 1,800 made-up notes, 3 passes | 89.5 | 88.2 | 21 of 78 (26.9%) | 4 of 39 (10.3%) | the "trained model" bar; weekly retraining starts from it |
| try6b | like try 4, but no notes that must be ignored | 88.2 | 82.8 | 71 of 78 (91.0%) | 36 of 39 (92.3%) | night of 23 to 24 Nov |
| try8 | only notes about this email; notes that almost apply; the 136 old emails where the top ship is not the answer used 3 times; notebook after the table; an age column | 88.2 | 85.3 | 56 of 78 (71.8%) | not the same test: notes that almost apply change the answer 6 of 39 times (15.4%) | extra run, 24 Nov |

Sources: `runs/brain2/<try>/gates.json`, `results/brain2_obey_compare.json` (try 4 and 5 on the same notes), `results/night2_gates_try8.json`. For try 8, 27 of the 39 "almost" sentences were also in its training, so 15.4% is a best case.

Tries 1 to 3 are earlier steps (`docs/plans/brain-reads-numbers.md`). The commands of most tries are at the top of `scripts/train_brain2.py`. Try 4 is `--shuffle --rank --notebook --augment 900 --oversample-fake 2`.

## 5. Weekly retraining

Every week of the 8 test weeks, V4b trains its adapter a bit further. It starts from try 5. The examples are the emails of that week with the operator's final answer, plus 2 random old emails for each new one ("replay", so it does not forget). That is 90 to 141 examples and 72 to 127 seconds a week (`runs/brain/ext-1-r/v4b-replay/weekNN/train.json`).

V4c does the same, but it starts from the notebook model and has the notebook in every prompt (`runs/v4c-brain/`).

## 6. Why we are stuck

**1. Training pays for copying the calculator.** Of the 727 training emails, 591 have the most profitable ship as the answer (81%), 37 another ship, and 99 "no ship" (`docs/plans/overnight-obey-fix.md`). The model learned this. With the sorted table, try 5 answers A on 99.4% of the 166 check emails where it has to choose (`label_A_pct_sorted` in `runs/brain2/try5/gates.json`). On the test weeks, 99 of the trained model's 101 mistakes are emails where A is not the right answer (`docs/writeup/PAPER_DRAFT.md`, section 6). The delta is the part it never learned.

**2. The notes are right, but the model does not act on them.** In an extra run, plain code applied the notes: it removed the ships a note rules out, and then the model chose among the rest. That beat the calculator on the change exams by 15.8 points in world 1 and 12.8 in world 2 (n=600 each, `docs/STATUS_EXT.md`, section 4). The model alone does not get there. Try 4 follows about half of the notes. When we train it to follow notes (try 6b), it follows 71 of 78 real notes, but also 36 of 39 notes that should not matter. On the test weeks it then said "no ship" 236 of 277 times (`docs/STATUS_EXT.md`, section 7b). Try 8 sits in between. The open question: how does the model learn which notes apply?

One example you can print yourself, without a model: `PYTHONPATH=src .venv/bin/python scripts/look.py --request REQ-01490 --from-run ext1-v4a-n6b-full --config configs/ext_n6b.yaml --prompt-only`. The email is from Atlas Cement, Aliaga to Dakar. The notebook shows one line: a correction about another customer, Anatolia Steel, that names the same port, Aliaga. The run with try 6b said "no ship". The right answer was A, the most profitable ship.

**3. Weekly retraining sees too few delta emails.** There were 107 corrections in 277 feedback emails over 8 weeks (`runs/ext1-v4b-replay-r-full/log.jsonl`). But replay dilutes them: week 3 had 33 new emails with 9 corrections, plus 66 old emails. 78 of its 99 training examples had the answer A (`runs/brain/ext-1-r/v4b-replay/week03/train.json`). So each week mostly teaches "take A" again. Using every correction 10 times did not help just after a change: 57.2, before 57.7 (`results/night2_facts.json`).

The one habit that reached the weights was the wrong one. Paul's silent Parana rule means "no scrubber ships for Parana". V4c-r learned "decline Parana" instead. At the end it got 20 of the 24 Parana emails where "no ship" was right, and 0 of the 26 where another ship was right (`docs/STATUS_EXT.md`, section 5).

**4. What helped a bit:** notebook and weekly retraining together, starting from try 6b (that run also had the note rule and every correction 10 times). The retraining mostly repaired the "no ship" problem: still 63 "no ship" answers of 277, the calculator 0. It got 72.5 right per 100 on all test emails of world 1, the calculator 69.8. Not a clear difference yet. Just after a change it got 58.8, the calculator 59.5: no gain (`docs/STATUS_EXT.md`, section 7b; `docs/plans/night-23nov.md`, Results).

So the next step is the professor's: aim the training and the notebook at the delta (`docs/tuesday/professor-feedback.md`).

## 7. Look inside yourself

**The weights in the repo:**

- `runs/brain2/try4/best/`, `try5/best/`, `try6b/best/`, `try8/best/`: the four adapters above, in git.
- The weekly adapters (90 of them, 1.1 GB) are too big for git. Get them from the GitHub release `weights-2026-11-24` (7 zip files). In the repo folder, run `for z in *.zip; do unzip -n "$z"; done`. They land in `runs/brain/` and `runs/v4c-brain/`.
- The base model is not in the repo. Download it once (section 8, step 1).

You cannot read 3.3 million numbers. You see what an adapter does by running it on prompts. That is what `scripts/look.py` does. It prints the probability of every option for one email, with and without notebook lines, and marks the right answer. Like every model job it runs through the memory guard:

```
look() { .venv/bin/python scripts/guard.py --name look -- env PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/look.py "$@"; }
look --request REQ-01490                                   # trained model (try 5)
look --request REQ-01490 --note "[rule] ..."               # add your own note
look --request REQ-01490 --from-run ext1-v4a-n6b-full \
    --config configs/ext_n6b.yaml --adapter runs/brain2/try6b/best   # what the notebook run saw
look --request REQ-01490 --adapter runs/brain/ext-1-r/v4b-replay/week08/adapter
```

REQ-01490 is one of 144 test-week emails where the notebook run with try 6b said "no ship", but the trained model (try 5, no notebook) took the right ship. With `--from-run`, the script also says whether it gets the same answer as the run did. With `--prompt-only` it prints the prompt and the right answer and stops: no model, no guard needed.

More tools: `scripts/obey_compare.py` (the note test for several adapters on the same emails) and `scripts/error_analysis.py` (what the mistakes are made of). Every answer of every run is in `runs/<run>/log.jsonl` (`runs/README.md`).

## 8. Train yourself

You need a Mac with Apple silicon. 16 GB is enough. Try 6b ran on a 64 GB M1 Max in 105 minutes.

1. Install and download the base model: steps 1 and 2 of `docs/RUN_TRY6.md` (`pip install -e ".[dev]" -r requirements-try6.txt`, then `hf download mlx-community/Qwen2.5-3B-Instruct-4bit`, about 2 GB). `make setup` alone does not install MLX. Our commands set `HF_HUB_OFFLINE=1`, so the model never downloads by itself.
2. Build the test worlds: `docs/DATA_EXT.md`, one command each. `look.py` and every run need `data/worlds/ext-1`.
3. Train: `docs/RUN_TRY6.md` runs try 6 or try 6b with one command (`bash scripts/run_try.sh try6`). For other settings, see the `scripts/train_brain2.py` commands of section 4.
4. The rules: model jobs only through `scripts/guard.py`, one model at a time (`CLAUDE.md`). A new name for every try, and a guess written down before a run on the test weeks (`docs/plans/night-23nov.md`, "Rules we keep").
