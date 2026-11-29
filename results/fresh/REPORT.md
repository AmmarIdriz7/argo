# Fresh night: the morning report

Written 29 Nov 2026 06:46 by `scripts/fresh_report.py`. Results folder: `results/fresh`. Run folders: `runs`. Night folder: `runs/fresh-night`.

Words: a **delta email** is an email where the calculator's ship is wrong; a **safe email** is one where it is right; **broken** means the model made a safe email wrong. Every number below is counted on the stream emails of the 8 test weeks unless it says otherwise. "Did not run" is never a zero.

## 1. Does it work?

**Yes, it works by the bar of plan 5.** Main run R4 (`fresh-r4-ext1-1`): 88 of 91 delta emails right, 1 of 231 safe emails broken, 36 of 37 of the emails that only the operator can teach. This run used filing by key (given).

The bar (plan 5): at least 46 delta emails right, at most 6 safe emails broken, at least 19 of the emails that only the operator can teach. Source: `results/fresh/scores.json`, run log `runs/fresh-r4-ext1-1/log.jsonl`.

## 2. The ladder: which memory is on

| Row | What is on | Filing | Delta emails right | Safe emails right | Only-the-operator emails right | State |
|---|---|---|---|---|---|---|
| Calculator (B3) | the calculator alone, it never learns: the only baseline | - | 0 of 91 | 231 of 231 | 0 of 37 | finished, old run `runs/ext1-b3-full/log.jsonl` |
| R1 (`fresh-r1-ext1-1`) | frozen: no correction is used, only the cards it is given | filing by key (given) | 28 of 91 | 231 of 231 | 8 of 37 | finished |
| R2 (`fresh-r2-ext1-1`) | R1 + corrections go on cards at once | filing by key (given) | 88 of 91 | 230 of 231 | 36 of 37 | finished |
| R3 (`fresh-r3-ext1-1`) | R1 + weekly training on the corrections with replay, no note kept | filing by key (given) | 65 of 91 | 225 of 231 | 17 of 37 | finished |
| R4 (`fresh-r4-ext1-1`) | both: corrections on cards and weekly training (the main system) | filing by key (given) | 88 of 91 | 230 of 231 | 36 of 37 | finished |
| R5 (`fresh-r5-ext1-1`) | like R3, without replay | filing by key (given) | 51 of 91 | 188 of 231 | 17 of 37 | finished |
| R4file (`fresh-r4file-ext1-1`) | R4, but the model decides the card of each correction, plain operator | - | did not run | did not run | did not run | did not run: not part of this night: after the gate loop the night runs only R1, R2, R3, R5 and R4 (PLAN_CENTRAL.md, sections 6 and 9) |

Counted the same way for every row: the stream emails of the 8 test weeks, the emails of the two rules that are out (EU carbon and the named-ship rule, decision of 28 Nov) left out. Source: `results/fresh/scores.json`. Runs: `log.jsonl` in each run folder under `runs`.

**Check world** (the same company, new emails; R4, `fresh-r4-seed2-1`): did not run: not part of this night: after the gate loop the night runs only R1, R2, R3, R5 and R4 (PLAN_CENTRAL.md, sections 6 and 9). The calculator gets 0 delta emails right in every world: a delta email is by definition one it gets wrong.

## 3. The six proofs of learning

**Proof 1. Before and after a correction** (learning from feedback; the operator's overrule is the signal). R4 (`fresh-r4-ext1-1`, finished): no scrubber ships (Parana): 0 of 1 (too few to trust) up to and with the first correction (week 3), then 27 of 27; ballast limit (ship too far away): never corrected (9 of 9 (too few to trust) right). Chart: `figures/before_after.png`. Source: `results/fresh/scores.json`, run log `runs/fresh-r4-ext1-1/log.jsonl`.

**Proof 2. The curve over 8 weeks, with the safe line** (distribution shift; reliable). R4 (`fresh-r4-ext1-1`, finished): week 1: 8 of 9 delta, 0 of 34 safe broken; week 2: 7 of 7 delta, 0 of 32 safe broken; week 3: 8 of 9 delta, 0 of 31 safe broken; week 4: 22 of 23 delta, 0 of 26 safe broken; week 5: 10 of 10 delta, 0 of 23 safe broken; week 6: 6 of 6 delta, 1 of 30 safe broken; week 7: 14 of 14 delta, 0 of 29 safe broken; week 8: 13 of 13 delta, 0 of 26 safe broken. Each weekly delta n is below 20: too few to trust alone, read it as a direction. Chart: `figures/weekly.png`. Source: `results/fresh/scores.json`, run log `runs/fresh-r4-ext1-1/log.jsonl`.

**Proof 3. Switch-off test** (context memory, parameter memory, both). Delta emails right: calculator 0 of 91, R1 28 of 91, R2 88 of 91, R3 65 of 91, R4 88 of 91. The reasons for a missing run are in part 2. Chart: `figures/ladder.png`. Source: `results/fresh/scores.json`.

**Proof 4. Forgetting test** (catastrophic forgetting, replay; weekly training is training on the delta). Forgetting = best earlier share minus final share, on the same exam emails asked after every week. Every grid cell has n below 20: too few to trust alone.
- R3 (R1 + weekly training on the corrections with replay, no note kept; `fresh-r3-ext1-1`, finished): closed port 15 of 15 at the end (forgetting +0.00); age limit 12 of 12 at the end (forgetting +0.00); blocked customer 15 of 15 at the end (forgetting +0.00); no scrubber ships (Parana) 14 of 15 at the end (forgetting +0.00); ballast limit (ship too far away) 5 of 15 at the end (forgetting +0.33). Safe emails broken in the stream: 6 of 231.
- R5 (like R3, without replay; `fresh-r5-ext1-1`, finished): closed port 15 of 15 at the end (forgetting +0.00); age limit 0 of 12 at the end (forgetting +0.58); blocked customer 15 of 15 at the end (forgetting +0.00); no scrubber ships (Parana) 14 of 15 at the end (forgetting +0.00); ballast limit (ship too far away) 5 of 15 at the end (forgetting +0.33). Safe emails broken in the stream: 43 of 231.
- Calculator, from the ship tables: closed port 0 of 15; age limit 0 of 12; blocked customer 0 of 15; no scrubber ships (Parana) 0 of 15; ballast limit (ship too far away) 0 of 15.
Chart: `figures/replay.png`. The full grids: Chart: `figures/grid_r3.png`. Chart: `figures/grid_r5.png`. Source: `results/fresh/scores.json`.

**Proof 5. Take the note away** (is the rule in the weights?). R4's last adapter, the operator's notes taken off the cards, the trained-card marks kept. The run (`fresh-noteout-ext1-1`) did not run: not part of this night: after the gate loop the night runs only R1, R2, R3, R5 and R4 (PLAN_CENTRAL.md, sections 6 and 9).

**Proof 6. Control test: a wrong note in, then out** (controllable: a person can remove a wrong note). The run with the wrong note (`fresh-wrongnote-ext1-1`) did not run: not part of this night: after the gate loop the night runs only R1, R2, R3, R5 and R4 (PLAN_CENTRAL.md, sections 6 and 9).

**Isolation** (plan 9.3). The base model is frozen all night: everything that is learned goes into a small add-on (the LoRA adapter) and onto the cards, never into the base model. Take the learning out and the system is back at day 0. The reference for day 0 is R1: the chosen adapter, with no learning from corrections. R1 (`fresh-r1-ext1-1`) got 28 of 91 delta emails right. Source: `results/fresh/scores.json`, run log `runs/fresh-r1-ext1-1/log.jsonl`.

## 4. Per kind of rule: right, wrong, and what the model did on the wrong ones

Run R4 (`fresh-r4-ext1-1`, finished).

| Kind of rule | The model gets it from | Right | Wrong | On the wrong ones it | Most emails lost at |
|---|---|---|---|---|---|
| closed port | the operator | 19 of 20 | 1 | took the calculator's ship once | could know |
| age limit | handbook | 20 of 20 | 0 | - | - |
| blocked customer | the operator | 13 of 14 (too few to trust) | 1 | took the calculator's ship once | could know |
| no scrubber ships (Parana) | the operator | 27 of 28 | 1 | took the calculator's ship once | could know |
| ballast limit (ship too far away) | the operator, in the old emails | 9 of 9 (too few to trust) | 0 | - | - |

Safe emails broken: 1 of 231 (said no ship: 1, took another ship: 0). Source: `results/fresh/scores.json`, run log `runs/fresh-r4-ext1-1/log.jsonl`.

**What makes the delta hard (the funnel).** Of 91 delta emails: could know 88, filed right 88, found 88, asked 88, right 88. Each stage counts an email only when the stage before did. Unneeded notes per prompt: mean 1.09, largest 5 (n = 447 questions). Prompt tokens per question: mean 141.42, largest 226. Source: `results/fresh/funnel_fresh-r4-ext1-1.json`.

**How often the model was asked** (stream emails): 277 of 277 emails got at least one question. q1: asked 136, skipped 141; q2: asked 322, skipped 0. Questions with a title-only card (a rule that lives only in the weights): 0. Source: `questions.jsonl` of the run.

**The memory takes its own notes (filing).** R4 (filing by key (given)): 5 of 5 (too few to trust) rule sentences on the right card, 0 on a wrong card, 0 on no card; R4file (`fresh-r4file-ext1-1`) did not run: not part of this night: after the gate loop the night runs only R1, R2, R3, R5 and R4 (PLAN_CENTRAL.md, sections 6 and 9). Source: `results/fresh/scores.json`.

**The loop that practices the hard cases (repeat mistakes).** In R4 the operator had to say a rule again once; per week: week 3: 1; per kind: closed_port: 0, age_limit: 0, blocked_customer: 0, parana_scrubber: 0, ballast_habit: 1, reopened: 0. Source: `repeats.jsonl` of the run.

## 5. Solution 1 against solution 2 on the test with given rules (gate C)

- Solution 1 (two yes/no questions): 72 of 91 delta emails right, 3 of 231 safe emails broken, passed (`results/fresh/gates/fresh-gatec-ext1-1/result.json`)
- Solution 2 (one prompt with all ships): did not run: not part of this night: after the gate loop the night runs only R1, R2, R3, R5 and R4 (PLAN_CENTRAL.md, sections 6 and 9).

Both read the same hand-written notes on the same 8 test weeks, with no learning. The bar: at least 59 delta emails right, at most 6 safe emails broken (config key `fresh.gates.c`, from `results/fresh/scores.json`, read from `configs/fresh_look.yaml (fresh.gates.works, fresh.gates.c)`).

## 6. What still fails, and the next step for each

- **Gate B of round 0 was not passed** (`results/fresh/gates/fresh-gateb-ext1-0/result.json`). Weak shapes: other_fact, other_ship, rule_ended, rule_passed, ship_rule_on_q1, title_only. Next step: more practice cases of these shapes.
- **Gate C of round 0 was not passed** (`results/fresh/gates/fresh-gatec-ext1-0/result.json`). Weak shapes: age_limit, other_fact, other_ship, rule_ended, rule_passed, scrubber, ship_rule_on_q1, title_only. Next step: more practice cases of these shapes.

## 7. One line per try: what changed, what came out

**Chosen for the learning runs** (`results/fresh/chosen.json`): mode `full`, round 1, why: passed gate C in round 1. Adapter: `runs/fresh-practice-ext1-1/work/adapter`; thresholds: {'q1': 0.5, 'q2': 0.5}.

- Practice `fresh-practice-ext1-1`: round 1, 6000 cases, 0 dropped as too long, 22 min training.
- Gate B round 0 (`fresh-gateb-ext1-0`): delta 24/26, safe 110/140, lines q1 0.98 q2 0.98, not passed.
- Gate C round 0 (`fresh-gatec-ext1-0`): delta 62/91, safe broken 30/231, not passed.
- Gate A round 1 (`fresh-gatea-ext1-1`): catch 0.9867, wrong no 0.0067, n 600, filing 193/200, passed.
- Gate B round 1 (`fresh-gateb-ext1-1`): delta 26/26, safe 140/140, lines q1 0.5 q2 0.5, passed.
- Gate C round 1 (`fresh-gatec-ext1-1`): delta 72/91, safe broken 3/231, passed.
- Run `fresh-r1-ext1-1` (F-R1, filing by key (given), finished): 28 of 91 delta right, 0 of 231 safe broken.
- Run `fresh-r2-ext1-1` (F-R2, filing by key (given), finished): 88 of 91 delta right, 1 of 231 safe broken.
- Run `fresh-r3-ext1-1` (F-R3, filing by key (given), finished): 65 of 91 delta right, 6 of 231 safe broken; 8 weekly trainings.
- Run `fresh-r4-ext1-1` (F-R4, filing by key (given), finished): 88 of 91 delta right, 1 of 231 safe broken; 8 weekly trainings.
- Run `fresh-r5-ext1-1` (F-R5, filing by key (given), finished): 51 of 91 delta right, 43 of 231 safe broken; 8 weekly trainings.
- Gate runs (`fresh-gateb-ext1-0`, `fresh-gateb-ext1-1`, `fresh-gatec-ext1-0`, `fresh-gatec-ext1-1`) are not listed as runs: their numbers are the gate lines above.

**Guard kills, time limits, crashes, skipped and cut steps** (from `runs/fresh-night/STATUS.md`):

- `fresh-practice-ext1-2`: skipped (round 1 passed gate C) (0 min)
- `fresh-gatea-ext1-2`: skipped (round 1 passed gate C) (0 min)
- `fresh-gateb-ext1-2`: skipped (round 1 passed gate C) (0 min)
- `fresh-gatec-ext1-2`: skipped (round 1 passed gate C) (0 min)
- `fresh-practice-ext1-3`: skipped (round 1 passed gate C) (0 min)
- `fresh-gatea-ext1-3`: skipped (round 1 passed gate C) (0 min)
- `fresh-gateb-ext1-3`: skipped (round 1 passed gate C) (0 min)
- `fresh-gatec-ext1-3`: skipped (round 1 passed gate C) (0 min)

## 8. What ran and what did not

| Step | What it is | State | Minutes | Main number or reason |
|---|---|---|---|---|
| `preflight` | checks before anything starts; a FAIL stops the night | ran | 4 | 11 PASS, 0 FAIL, 0 SKIP |
| `smoke` | every code path and the night's scripts once with the real model; a failure stops the night | ran | 0 | 0.1281 s per question, 0.2413 s per training step, model load 0.44 s |
| `fresh-gateb-ext1-0` | gate B, untrained model: picks the sure-enough lines | ran | 1 | delta 24/26, safe 110/140, lines q1 0.98 q2 0.98, not passed |
| `fresh-gatec-ext1-0` | gate C, untrained model: the untrained test | ran | 1 | delta 62/91, safe broken 30/231, not passed |
| `fresh-practice-ext1-1` | practice round 1 | ran | 21 | 6000 cases, 22 min training, 0 dropped as too long |
| `fresh-gatea-ext1-1` | gate A round 1: made-up cases | ran | 4 | catch 0.9867, wrong no 0.0067, n 600, filing 193/200, passed |
| `fresh-gateb-ext1-1` | gate B round 1: old emails, picks the lines | ran | 1 | delta 26/26, safe 140/140, lines q1 0.5 q2 0.5, passed |
| `fresh-gatec-ext1-1` | gate C round 1: test weeks with given rules | ran | 1 | delta 72/91, safe broken 3/231, passed |
| `fresh-practice-ext1-2` | practice round 2 | skipped (round 1 passed gate C) | 0 | - |
| `fresh-gatea-ext1-2` | gate A round 2: made-up cases | skipped (round 1 passed gate C) | 0 | - |
| `fresh-gateb-ext1-2` | gate B round 2: old emails, picks the lines | skipped (round 1 passed gate C) | 0 | - |
| `fresh-gatec-ext1-2` | gate C round 2: test weeks with given rules | skipped (round 1 passed gate C) | 0 | - |
| `fresh-practice-ext1-3` | practice round 3 | skipped (round 1 passed gate C) | 0 | - |
| `fresh-gatea-ext1-3` | gate A round 3: made-up cases | skipped (round 1 passed gate C) | 0 | - |
| `fresh-gateb-ext1-3` | gate B round 3: old emails, picks the lines | skipped (round 1 passed gate C) | 0 | - |
| `fresh-gatec-ext1-3` | gate C round 3: test weeks with given rules | skipped (round 1 passed gate C) | 0 | - |
| `choose` | writes chosen.json: adapter, thresholds, mode, why | ran | 0 | mode full, round 1: passed gate C in round 1 |
| `fresh-r1-ext1-1` | F-R1 frozen: a correction goes nowhere | ran | 9 | delta 28/91, safe broken 0/231 |
| `fresh-r2-ext1-1` | F-R2 notes: a correction goes on its card at once | ran | 12 | delta 88/91, safe broken 1/231 |
| `fresh-r3-ext1-1` | F-R3 weights: weekly training with replay, no note kept | ran | 15 | delta 65/91, safe broken 6/231 |
| `fresh-r5-ext1-1` | F-R5 weights without replay | ran | 12 | delta 51/91, safe broken 43/231 |
| `fresh-r4-ext1-1` | F-R4 both: notes and weights; runs last, may be cut | ran | 19 | delta 88/91, safe broken 1/231 |
| `report` | scores, funnel, figures, REPORT.md (never skipped for time) | ran | 0 | REPORT.md is there |
| `project` | extra step (a changed second try, or a helper step) | ran | 0 | projected 82.1 of 275.0 min; cut: nothing |

**Plan of the night** (`runs/fresh-night/plan.json`): nothing was cut. minutes are projections from the smoke step; only R4 may be cut: R1, R2, R3, R5 and the gate loop never

**The smoke step** is a short run on old emails (`history/dev`, with feedback) plus 6 exam emails without feedback. No test-week email was spent on it. It measured 0.1281 s per question, 0.2413 s per training step and 0.44 s to load the model. Source: `runs/fresh-night/smoke.json`.

**Not part of this night:** the code solution (V3-filter, V4a-filter, V3-hand-filter, V4a-rules) was taken out of the branch, and the baselines B4 and B5 are not run and not reported (`results/fresh/removed.json`). The exam world stays sealed.
