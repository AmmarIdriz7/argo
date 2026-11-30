# Stream-watch: can the weights learn new rules from the operator's decisions, week by week?

29 Nov 2026, afternoon. Written by Claude (Fable 5.2) for Ammar, who started this experiment and was away while
it was built and run. It runs on a second Mac (M1 Max, 64 GB), on a local branch
(`adam/stream-watch`), with nothing pushed. Progress: `runs/stream-watch/PROGRESS.md`. Results:
`results/stream-watch/REPORT.md`.

**This page was written before any run on the test weeks.** The guesses in section 7 were written first.

Words used here:

- **Case:** one question, "Is this ship allowed for this request?", with its right answer (as in the watching
  night, `docs/plans/night-28nov-watching.md`).
- **Watching:** the model gets no rule and no note in its prompt. It learns from the operator's decisions alone.
- **Desk:** one simulated world. Every desk is the same company with the same ships and the same rules; only the
  emails, the ship positions and the dates of the emails differ. "40 desks" means the emails of 40 worlds together.
- **Replay:** when the model trains on new cases, old cases are mixed in, so that it does not forget.
- **Base:** the model after the old emails. It is the watching night's run W, trained again on this Mac.

## 1. The idea

No notes. No rule sentence. In the 8 test weeks Argo suggests a ship for every email. The operator says "right",
or names the ship that should have been taken. Every week the model trains on these decisions. When a new rule
starts, the decisions change, and the model must find the new pattern in them.

The watching night showed that this works for the old rules when there are enough cases (98% after 3,200 cases).
It also showed that 5 to 40 new cases do not teach a new rule. So the team left "weights, no reason given" out of
the 8 weeks, because one desk sees a new rule only 14 to 28 times.

The question: what if there are enough emails? Then the same principle should work week by week.

## 2. The questions

1. Does the model learn a new rule from decisions alone, in the running weeks?
2. How many cases of a rule does it need? How many weeks is that?
3. How many rules can it hold at the same time?
4. How much does it forget, with replay and without replay?

## 3. The setup

- **Model and training:** as in the watching night. Qwen2.5-3B-Instruct, 4-bit, MLX. LoRA rank 8, the last 8
  layers, learning rate 2e-5, batch 1, one pass, only the answer is trained. Every weekly training goes on from
  last week's adapter.
- **The prompt:** the watching night's prompt, unchanged (`argo.eval.watch.render`, variant W). One request line
  and one ship line (size, age, scrubber, distance). No ship name, no rule, no note, no comparison words.
- **The answer:** "yes", or "no" and one reason word. The words: `distance`, `age`, `closed` (the port is
  closed), `scrubber` (Parana refuses scrubber ships), `blocked` (the customer is blocked). The yes/no comes from
  the operator's final choice. The reason word comes from the answer key, as a training target and for scoring
  only, as in the watching night.
- **The base:** run W again (5,886 balanced cases from the old emails of 40 worlds, seed 0).
- **The test weeks:** 1 Oct to 25 Nov 2026, 8 weeks. The dates are the same in every world:
  - 2 Oct: Alexandria closes ("no" for every ship; reason `closed`);
  - 8 Oct: Parana refuses scrubber ships (reason `scrubber`);
  - 22 Oct: Delta Fert is blocked ("no" for every ship; reason `blocked`);
  - 5 Nov: Alexandria opens again ("yes" again).

  The two old rules go on (distance above 4,500 nm, Anatolia's age limit). So from week 4 on, five kinds of "no"
  are alive at the same time, and from week 6 on one of them must be let go.
- **One week's training cases** (`argo.eval.streamwatch.weekly_new`): every refused ship of the week, at most
  100 per reason word. Then as many allowed ships: for each refused ship one allowed ship of the same customer
  when the week has one left, else any allowed ship. So every week is half yes and half no.
- **Replay** (in the runs that have it): for every new case one old case, drawn at random from the base's 5,886
  cases and the new cases of earlier weeks.
- The two held-out ships of the watching night (Alster Bay, Wilhelmsburg) stay out of all training.

## 4. The runs

| Run | Desks | Replay | What it answers |
|---|---|---|---|
| base | – | – | the start: run W again, tested on the watching night's own test |
| F-big | 40 | yes | the watching night's run F with more cases: k = 20 to 800 new Parana cases, instead of 5 to 40 |
| A-replay | 40 | yes | the main run: many desks, weekly training with replay |
| A-norep | 40 | no | the same without replay: what is forgotten? |
| D1-replay | 1 (the look world itself) | yes | the first wording: the 331 emails of one desk |
| D1-norep | 1 | no | one desk without replay |

| C-replay | 10 or 20 | yes | "whenever Argo was wrong": the corrections come first (added 17:10, before any run on the test weeks had started) |
| C-norep | 10 or 20 | no | the same without replay |

**The C runs, in words.** Before a week's training, last week's adapter answers every email of that week at the
training desks. The emails it got wrong are the corrections: all their cases go into the week's training (at most
100 refused cases per reason word). Then the smaller side is filled from the emails it got right, until yes and no
are equal. A week without a mistake trains nothing. So a rule that the model has learned stops giving training
cases, as with a real operator who only speaks up when Argo is wrong. This is where forgetting can show: without
replay, nothing brings a learned rule back until the model fails on it again. The number of desks is set after
F-big, from how many cases a new rule needed there.

If time is left: a second seed of the two A runs, a run with 5 desks, and a run where the old emails get ships
of every age (to see whether the age limit is learned as a limit when the data show older ships).

Every run on the test weeks is named here and in the report. The look world's emails are used in two ways: as a
test for all runs, and as training data only in the two D1 runs (week by week, after the week was answered).

## 5. The tests

1. **Whole emails of the look world** (ext-1, the 331 test emails of the main night). The emails of week t are
   answered by the adapter after week t−1. For each email, every ship of the table is asked in the calculator's
   order; the first "yes" wins, else "no ship". Counted exactly as in the main night: 322 counted emails, 91
   delta emails (the calculator is wrong), 231 safe emails. This gives numbers next to the main night's runs
   (frozen 28 of 91, notes 88, weights with replay 65, weights without replay 51).
2. **Cases per rule** from the 10 test worlds (825 cases, spread over the weeks): refused ships per reason, and
   allowed ships that a lazy rule would refuse (an allowed Parana ship, a scrubber ship of another customer,
   Alexandria after it reopened, Delta Fert before it was blocked, and the watching night's hard yes kinds).
   Every weekly adapter answers all of them.
3. **The old emails' test** of the watching night (600 cases), for the adapters after weeks 0, 4 and 8. It shows
   what is forgotten of the old emails (for example the Iskenderun closure of June).

Reading the answer: P(yes) against P(no) right after "Answer:", the answer is "no" below 0.5. Then the reason
word after "Answer: no,".

## 6. What this does not answer

- One company, one fleet, synthetic data. One run per setting unless a second seed fits in.
- Many desks are not one desk. A real desk sees a new rule 14 to 28 times in 8 weeks. The D1 runs show that case.
- The model answers one ship at a time and never sees money. So "right ship" here means: the first ship in the
  calculator's order that the model allows.
- The reason word comes from the answer key. A real operator would have to give that one word.

## 7. Guesses, written before the runs (Claude)

- **Base:** at least 97% balanced accuracy on the watching night's main test, like run W (99.0%).
- **F-big:** k = 20 and 40 look like the watching night (a tilt toward "no", not the rule). The rule shows from
  about k = 200 to 400. At k = 800: at least 80% of Parana's scrubber ships refused, at most 20% of the allowed
  Parana ships refused, at most 20% of other customers' scrubber ships refused.
- **Frozen base on the look world:** about 25 to 29 of the 91 delta emails (the age and distance emails), and 3
  to 10 of the 231 safe emails broken.
- **A-replay:** 57 to 77 of 91 delta emails, about 65. Closed port 12 to 18 of 20, Parana 12 to 20 of 28, blocked
  customer 8 to 10 of 14, age 18 to 20 of 20, distance 7 to 9 of 9. Safe emails broken: 5 to 20. A new rule is
  mostly right from the second week after it starts (that is after 100 to 200 refused cases of it).
- **A-norep:** within 5 delta emails of A-replay on the look world, because every week's cases cover all rules
  that are alive. Forgetting shows on the old emails' test: with replay at least 95% balanced after week 8,
  without replay 85 to 95%, and the June closure of Iskenderun mostly lost without replay.
- **D1-replay:** 45 to 60 of 91. The closed port and the blocked customer partly (they refuse every ship, and one
  email gives several cases). Parana not (3 to 10 of 28): one desk has only 41 refused scrubber cases in 8 weeks.
  Safe emails broken: 10 to 30.
- **D1-norep:** less stable than D1-replay: 20 to 60 safe emails broken.
- **Letting go:** after Alexandria opens again, A-norep says "yes" again one week earlier than A-replay.
- **C-replay** (written 17:10, before any run on the test weeks): the closed port and the blocked customer stop
  being mistakes one week after they start. Parana takes 2 to 3 weeks. At the training desks, the share of asked
  emails that need a correction falls from about 25% in week 1 to under 10% in week 8. Look world: 55 to 75 of
  91 delta emails, 5 to 25 safe emails broken.
- **C-norep:** it swings. After a week whose corrections are mostly "no" it refuses too much, and the next week's
  corrections are mostly "refused an allowed ship". The correction share stays at 15 to 30%. Look world: 20 to 60
  safe emails broken. Old emails' test after week 8: under 85% balanced.

## 8. Extra runs, thought of after the first results (not planned)

**The optimizer's first steps (29 Nov, 17:55, after F-big and D1-replay; before any of these extra runs).**
Every weekly training starts a new Adam optimizer (`--resume-adapter-file` loads the weights only). MLX's Adam has
no bias correction by default, and mlx-lm uses that default. For a steady gradient its step is then larger than
the learning rate says: about 3 times at step 1, 6.5 times at step 10, 3.2 times at step 100, 1.6 times at step
500, and 1.0 only after a few thousand steps (computed from the update rule in `mlx.optimizers.Adam`). The base
(5,886 steps in one go) hardly feels it. A weekly training of 50 to 600 steps is made of such steps only. The
watching night found the learning rate 1e-4 (5 times 2e-5) unstable (run W-fast). This would also explain why F
swung at k = 20 and 40 (40 and 80 steps), there and here.

The extra runs switch the Adam optimizer's bias correction on (`scripts/sw_train.py --bias-correction`, runs named `-bc`), and
change nothing else. First the cheap one-desk pair (D1-replay-bc, D1-norep-bc).

**Guess (Claude, before the run):** D1-replay-bc breaks fewer safe emails than D1-replay (under 10, against 20),
because the weekly steps are 3 to 6 times smaller. It also learns less per week, so fewer delta emails are right:
35 to 50, against 53.

**More extra runs (queued 19:00, after the first A-replay result; they run after the main queue).** A10-replay:
10 desks instead of 40, to see what fewer emails cost. A-replay-s1 and A-norep-s1: the two 40-desk runs again
with another seed for the weekly part (the draw of the cases, the replay draw and the training order; the base
adapter is the same), to see the size of the noise. Guess (Claude): A10-replay lands between one desk and 40
desks, at 60 to 68 delta emails. The second seed stays within 6 delta emails of the first.

**Yes or no only, no reason word (queued 20:45, before the run).** In the runs above the training answer of a
refused ship is "no" and one reason word from the answer key ("no, scrubber"). That word is a hint: it names the
fact that matters. The strictest wording has no reason at all: the operator only says "right", or names the
other ship. So the base is trained again with yes/no answers only (the watching night's variant "yesno", here on
all 5,886 cases), and the 40-desk run without replay is repeated with it (A-norep-yesno; later A-replay-yesno).
The prompt then ends with "Answer yes or no." Guess (Claude): the rules are still learned, about one week later
for Parana: 70 to 80 of 91 delta emails (A-norep: 81).

**Order of the extra runs** (`scripts/sw_queue_extra.sh`, replaces the two queues named above): base-yesno,
A-norep-yesno, A-norep-s1, A10-replay, the ship-age test, A-replay-s1, A-replay-yesno.

**The long test for the extra runs (queued 23:20, `scripts/sw_queue_tail.sh`; it runs after the extra queue and
trains nothing).** The extra runs only had the short test (the look world's emails, and the old emails' test
after week 8). The tail adds the 825 cases per rule for every weekly adapter of A-replay-s1, A-norep-s1,
A10-replay and the two yes/no runs. Written after A-norep-s1 and A10-replay had their short test (the same 81 as
A-norep; 73 for 10 desks). Guess (Claude): A-norep-s1 catches each new rule 80 of 80 times after its first week,
like A-norep. A-replay-s1 is again slower than that for Parana's rule (under 60 of 80 after weeks 2 and 3).
A10-replay's curve for Parana's rule is close to A-replay's (under 60 of 80 after weeks 2 and 3, 80 of 80 by
week 6).

**The ship-age test: no guess was written before it ran.** It ran at 23:17 (`scripts/sw_ages.py`): the old
emails' 5,886 cases again, with ships of every age from 3 to 30, then the age probe from 10 to 30. Result: the age
run refused Anatolia's ships at every probed age from 16 to 30 (20 of 20 each) and at no age up to 15.

**The second age probe (queued 23:52, `scripts/sw_queue_last.sh`, after the first probe's result).** The first
probe only asked ages that the age run had seen in training. So it cannot tell "learned the limit" from "learned
the 15 values it saw". The second probe asks ages that no training case shows: 1 and 2, and 31, 32, 35, 40 and
50. Guess (Claude, before the run): the age run refuses at least 15 of 20 at each age from 31 to 50, and allows
ages 1 and 2 (at most 2 of 20 refused). The base refuses none of them (as it refused none from 19 to 30).

**What came of the last guesses (30 Nov, 02:55, all runs done).** The long test: A-norep-s1 has the same curves
as A-norep. A-replay-s1 caught 60 and 75 of 80 of Parana's rule after weeks 2 and 3, so the guess "under 60" was
wrong. A10-replay caught 23 and 65. The second age probe: the guess was wrong. The age run refused 0 of 20 at
every age from 31 to 50, and 20 of 20 at age 2. The base refused none. No guess was written for A-replay-yesno.
All of it is in `results/stream-watch/ANALYSIS.md`, section 3.

**The counting script and the split by month (30 Nov, after the last run; no model).** The numbers that
`ANALYSIS.md` marks *(computed)* were first counted with Python typed into the shell. `scripts/sw_counts.py` counts
them again and writes `results/stream-watch/COUNTS.md`. While writing it, one more split was added: the cases per
rule by the month of the case's date. It was thought of after the long test's numbers were seen, so no guess was
written for it. What it shows is in `ANALYSIS.md`, section 2m.
