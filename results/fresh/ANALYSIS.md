# The main night: what the data supports

**Five lines for Ammar, Paul and Anton**

1. **In the stream, the notes reach the ceiling.** With notes (R2), Argo got 318 of 322 stream emails right: 88 of 91 delta emails and 230 of 231 safe emails. That is the ceiling in `~/argo/PLAN_CENTRAL.md`, section 10. It missed only the first email of each of the 4 changes, which came before the operator had said anything about that rule (REQ-01531, -01609, -01685 and -01811). In the stream it never repeated a corrected mistake: 59 of 59 right after the first correction (19, 27 and 13 per rule; 19 and 13 are too few to trust alone). In the exams it did repeat one, where two notes met: after the "reopened" note, 7 of the 8 Delta Fert exam emails from Alexandria were wrong (too few to trust). All its other exam misses on the three new rules are dated before the first correction. Three things stand behind this result: small n, an operator who names the rule mostly in the practice's words, and filing by key (see b).
2. **The weights learned one answer per card, and only at the end of the week.** Weekly training with replay (R3) got 65 of 91 delta emails right. That is 37 more than the frozen run (28 of 91). It broke 6 of 231 safe emails. For each card it learned one answer at question 1, at the end of the week of the correction: "Alexandria: no", "Delta Fert: no", and later "Alexandria: yes". For Parana it refused every request at question 1 from week 4 on (34 of 34 stream questions, P(yes) 0.004 to 0.23). That was right on the 9 of the 23 Parana delta emails where no ship was allowed, and wrong on the other 14. We do not know if it also learned "no scrubber ships", because question 2 was never asked for Parana after week 3.
3. **Without replay, question 1 broke down.** From week 3 on, R5 said "no" to every question 1 it was asked: 177 of 177 in the stream and the weekly exams, whatever the card said *(computed)*. It broke 43 of 231 safe emails (R3: 6), all at question 1. Emails that skip question 1 (no customer or port card with a note or a mark) still got a ship: 106 stream emails in weeks 3 to 8 *(computed)*. The untrained model leaned the same way: in gate C round 0, all 126 question 1 answers in the stream had P(yes) of 0.5 or less *(computed)*. We cannot tell whether R5 forgot the age rule. From week 3 on it refused every Anatolia request at question 1 (26 of 26 in the stream), so question 2, where the age is checked, was never asked.
4. **Notes plus weights (R4) gave the same answer as notes alone (R2) on all 331 stream emails.** R2 was already at the ceiling in the stream, so R4 had no room to gain there. In the exams, R4 was wrong on 5 emails where R2 was right. It was never right where R2 was wrong. In R4 the notes stay on the cards, so the weights never answer alone. The test that takes the notes away did not run.
5. **So, in this one synthetic world with one seed per run:** notes kept what the operator taught, and one practice round made the notes readable. Weekly training on top of the notes (R4) gave no gain and cost 5 exam emails. Weekly training without replay (R5) broke question 1. The practice used the operator's own sentence forms, so we do not know how well the reading skill handles new wording. Rounds 2 and 3 of the practice were skipped, so "trained once" was not compared with "trained again". The check world and the sealed exam world have not run.

## About this analysis

- **All data is synthetic.** It comes from the Argo simulator, look world ext-1. The model is Qwen2.5-3B-Instruct, 4-bit, MLX, with a LoRA add-on.
- File paths are relative to `/Users/ammaridriz/argo-brain2`. Paths that start with `~/argo/` are in the other repo.
- Most numbers come from `results/fresh/REPORT.md` and `results/fresh/scores.json`. Numbers marked *(computed)* are in neither file. I counted them with short read-only Python from the run files in `runs/fresh-*-ext1-*`:
  - `log.jsonl`: the answers, the notes and the operator's replies;
  - `questions.jsonl`: each yes/no question, with its P(yes) and its cards;
  - `filing.jsonl`, plus `weekly/week*/cases.jsonl`, `weekly/week*/data/train.jsonl` and `week.json`.
- The right answers come from the eval code `src/argo/eval/fresh_eval.py` and the label files. That is the scoring side of the wall. I wrote no file and loaded no model.
- An n below 20 is marked "too few to trust".
- All five runs used one config (hash `85ed39e2c848`) and one practised adapter (the same adapter hash). R1 to R3 ran at commit `da5f0af`, and R4 and R5 at `d86b860`. The two commits differ only in `results/watch/ANALYSIS.md`. No run's commit carries the harness's "+dirty" mark. So the code was the same.
- A number check and an interpretation check read the draft of this analysis against the files. This version has their corrections.

**Words**

- **Calculator:** it picks the ship that earns the most money. It is the only baseline.
- **Delta email:** the calculator's ship is wrong, because an office rule applies.
- **Safe email:** the calculator's ship is right. 54 of the 231 safe emails have no possible ship. The harness answers those, so no run can break them. A run can break at most 177.
- **Card:** the notes about one customer, one port, one ship, or the house rules. A **note** is one dated sentence on a card.
- **Mark:** after a weekly training, each trained card carries a mark. In R3 and R5 the operator's notes are then gone from it. A card that held only operator notes then shows only its title: a **title-only card**. Notes from the handbook, the news and the old emails stay.
- **Question 1:** "May we take this request?". It is asked with the customer card and the port cards, but only when one of them has a note or a mark. Otherwise it is skipped and counts as "yes". If question 1 says "no", the answer is "no ship" and question 2 is not asked.
- **Question 2:** "Is this ship allowed for this request?". It is asked ship by ship, from the top of the calculator's list, with the customer card, the ship's card and the house rules, under the same skip rule. The first "yes" is the answer. If no ship gets "yes", the answer is "no ship".
- **P(yes):** the model's probability of "yes" against "no".
- **The line:** the answer is "no" when 1 − P(yes) is at least the line (`src/argo/fresh/questions.py`, `answer`). At the 0.5 line, a P(yes) of 0.5 or less is "no". At the 0.98 line, only a P(yes) of 0.02 or less is "no", so the model says "yes" more often.
- **Weights:** the numbers inside the model. We train a small add-on to them (LoRA).
- **Replay:** old cases mixed into each new training.
- **Open book and closed book:** weekly training asks the model questions with the operator's note on the card (open book). It keeps only the answers the model is sure of (P(yes) at least 0.9 or at most 0.1). It stores them the way the question is asked later, with the operator's note removed (closed book). Later that card is title-only, so the weights must answer.
- **The weekend:** the end of a test week, when R3, R4 and R5 train.
- **First correction:** the first time the operator corrected an email of a rule. A **repeat mistake** is a wrong email of that rule after the first correction.
- **Grid:** 15 exam emails per kind of rule (12 for age), asked again after every week, without feedback. Each column also has controls. The reopened column has controls only.
- **Controls:** grid emails where the calculator's ship is right and that look like the rule's emails. For age, Delta Fert and Parana, they are emails of the same customer. For closed port and reopened, they are Alexandria emails on a day the port is open. For ballast, they are emails with a ship over 4,500 nm in the table.
- **Exams:** extra emails that never get feedback. There are weekly exams. There are also change exams, asked at their own date and again after week 8.

## 1. Setup in five lines

1. **Five runs**, all with the same practised model, the same start cards and the same operator:
   - R1 frozen: a correction goes nowhere.
   - R2 notes: a correction goes on its card at once.
   - R3 weights: at the end of each week the corrections are trained into the weights, with replay. No note is kept.
   - R5: like R3, without replay.
   - R4: both notes and weights.
2. **The calculator** gets 0 of 91 delta emails right and breaks no safe email, by definition (`runs/ext1-b3-full/log.jsonl`).
3. **One practice round** ran before the weeks: 6,000 cases (5,202 made up, 798 from old emails), one pass, 22 minutes (`runs/fresh-practice-ext1-1/done.json`). It teaches the model to read a card and answer the two questions. 1,200 of the 5,202 made-up cases are filing questions ("Is this a rule about ...?"). The runs did not use them, because filing was by key.
4. **Three gates.** Gate A: 600 new made-up cases. Gate B: old emails with hand-written notes; it sets the yes/no line. Gate C: the 8 test weeks with hand-written notes and no learning. The practised model passed all three in round 1, at the 0.5 line. So rounds 2 and 3 were skipped (`results/fresh/chosen.json`).
   - Gate C ran on the 8 test weeks, and its pass ended the practice after round 1.
   - In round 1, gate B picked no line: all 49 pairs tied. So the 0.5 line came from the config.
5. **The world:** look world ext-1, 8 test weeks (1 Oct to 25 Nov), 322 counted emails: 91 delta and 231 safe. EU carbon and the named-ship rule are left out. Only the operator teaches during the weeks.
   - At the start, 8 notes sit on 5 cards, each on the card it names (`log.jsonl`, the first 8 notes):
     - Anatolia's card: the age rule of 15 years, from the handbook and from an old reason;
     - the house card: the 4,500 nm ballast rule, only from an old reason;
     - Iskenderun's card: the old "closed" reason of June, with the June news (operations suspended) and the 6 July news ("resumes cargo operations");
     - Apapa's card: one news line, "West Africa congestion eases at Apapa.";
     - Rotterdam's card: one news line about bunker prices.
   - New in the weeks: Alexandria closed from 2 Oct and reopened on 5 Nov; Parana takes no scrubber ships from 8 Oct; Delta Fert is blocked from 22 Oct (`course.change_periods()`; the same dates as `world/events.json`).

## 2. Findings

### (a) The reading skill: practice made the notes usable

**Claim.** Before practice, the model said "no" to notes that did not apply. After one practice round it read them right. With the notes given, it then broke 3 safe emails instead of 30.

**Evidence** (`results/fresh/gates/*/result.json`):

| Test | Untrained (round 0) | Practised (round 1) | n |
|---|---|---|---|
| Gate A: "no" cases caught | not run | 296 | 300 |
| Gate A: "yes" cases refused | not run | 2 | 300 |
| Gate B, old emails: delta right | 24 at its best line (0.98); 21 at 0.5 | 26 at every line from 0.5 to 0.98 | 26 |
| Gate B: safe right | 110 at its best line; 49 at 0.5 | 140 at every line | 140 |
| Gate C, test weeks: delta right | 62 | 72 | 91 |
| Gate C: safe broken | 30 | 3 | 231 |

- **Gate A by shape:** the lowest shape was the scrubber rule, with 58 of 62 right.
- **Gate C per kind**, round 0 then round 1:
  - age: 10, then 20 of 20;
  - closed port: 20 and 20 of 20;
  - Delta Fert: 14 and 14 of 14 (too few to trust);
  - Parana: 10 and 10 of 28;
  - ballast: 8 and 8 of 9 (too few to trust).
- **The untrained model's 30 broken safe emails** *(computed, `runs/fresh-gatec-ext1-0/`)*. 29 were refused at question 1, because of a card whose note does not stop the request:
  - Iskenderun 9 (an old closure, then "resumes cargo operations");
  - Apapa 8 (only "West Africa congestion eases at Apapa.");
  - Anatolia's card next to an Iskenderun or Rotterdam card 6;
  - Rotterdam 3 (only a line about bunker prices);
  - Parana 3.

  One more, REQ-01584, took another ship. At the 0.98 line, question 2 said "no" to the right ship AB-08 (P(yes) 0.015) and "yes" to AB-09 (0.18) (`scores.json`, gate C round 0, `wrong.safe.other_ship` 1).
- **Where the practice made the difference.** 38 safe emails had a card at question 1. The untrained model broke 29 of them and the practised model 3 *(computed)*. The 3 left are the same Parana emails in both rounds. They were refused because of how the hand note was worded (see below).
- The frozen run R1 had only the start cards. It got 28 of 91 delta right and broke 0 of 231.

**Other explanations.**

- **The skill may be narrow.** Gate A uses the same generator as the practice. And the operator's sentences are close to the practice *(computed, `runs/fresh-practice-ext1-1/cases.jsonl`, 5,202 made-up prompts)*. In the operator's own form, with his capitals, four of his five sentences appear word for word:
  - "they do not accept ships with a scrubber" in 335;
  - "we do not quote their cargoes" in 214;
  - "the port is closed, we do not quote there" in 208;
  - "we do not ballast more than" in 352.

  The overlap is larger than that. Ignoring capitals, the four appear in 662, 461, 208 and 741 prompts. This also finds plain forms like "They do not accept ships with a scrubber.". The fifth sentence, "the port has reopened", appears in none. But 149 practice prompts say "reopens" or "reopened", and the practice shape port_reopened has 231 cases. So R2's reading of the reopening is only a weak test of new wording: 8 of 8 in the stream (too few to trust) and 64 of 67 change exams (the 3 misses are dated before the note).
- **The wording matters.** Gate C's hand note for Parana ends "... offer the best ship without a scrubber, or decline if there is none". With it, the practised model refused at question 1 all 38 Parana requests after the note's start date (17 Oct). P(yes) was 0.00002 to 0.185 *(computed, `runs/fresh-gatec-ext1-1/questions.jsonl`)*.
  - That explains 15 of gate C's 18 Parana misses. The other 3 (REQ-01609 on 15 Oct, REQ-01616 and -01630 on 16 Oct) came before the note's start date and took the calculator's ship (`scores.json`, gate C round 1: `calculator_ship` 3, `no_ship` 15).
  - In R2, the operator's sentence was read as a rule about ships. Question 1 for Parana said yes on 37 of 40 stream questions, with P(yes) 0.9928 or more (36 of them at 0.993 or more) *(computed)*. The other 3 had the closed Alexandria card on the table (REQ-01644, -01687, -01781).
  - For Parana requests without Alexandria, only the Parana note differs between the two prompts. So this is close to a one-change comparison.
- **The code does the counting.** It writes "Age 16 years: more than 15 years" next to the ship (`src/argo/fresh/facts.py`). So the model matches words. It does not compare numbers.
- **No untrained gate A, and two lines.** Only gates B and C compare the untrained and the practised model. B0 and C0 used the line 0.98, the best line B0 found. Round 1 used 0.5. The 0.98 line helps the untrained model on safe emails, because it then says "no" only at P(yes) 0.02 or less. So the safe result holds. The delta row (62 against 72 of 91) mixes the effect of the practice and the effect of the line.

### (b) Does Argo stop repeating a corrected mistake?

**Claim.** With notes, yes, from the very next email (in the stream). With weights, only after the training at the end of the week. For Parana that training did stop the corrected mistake: no scrubber ship was offered again. But the weights made a new mistake. R3 refused every Parana request, and 14 of the 23 Parana delta emails from week 4 on were wrong "no ship" answers. The frozen run never stops: 0 of 59.

**Evidence** (`scores.json`, `before_after`). "After" counts the emails of each rule that came after its first correction. Each n below 20 is too few to trust alone.

| Rule (first correction) | R1 frozen | R2 notes | R3 weights and replay | R5 no replay | R4 both |
|---|---|---|---|---|---|
| Alexandria closed (REQ-01531, 7 Oct, week 1) | 0 of 19 | 19 of 19 | 18 of 19 | 18 of 19 | 19 of 19 |
| Parana, no scrubber ships (REQ-01609, 15 Oct, week 3) | 0 of 27 | 27 of 27 | 9 of 27 | 9 of 27 | 27 of 27 |
| Delta Fert blocked (REQ-01685, 22 Oct, week 4) | 0 of 13 | 13 of 13 | 10 of 13 | 10 of 13 | 13 of 13 |
| **All three** | **0 of 59** | **59 of 59** | **37 of 59** | **37 of 59** | **59 of 59** |
| Alexandria reopened, safe emails (REQ-01811, 5 Nov, week 6) | never corrected: 9 of 9 right | 8 of 8 | 5 of 8 | 0 of 8 | 8 of 8 |

- **Repeat mistakes on the three new rules** (wrong emails after the first correction): R1 59, R2 0, R4 0, R3 22, R5 22. **On the reopening:** R2 0, R4 0, R3 3, R5 8.
  - Only 8 of R3's 22 (and of R5's 22) are the corrected mistake again. They took the calculator's ship: 1 Alexandria, 3 Delta Fert and 4 Parana emails, all before the weekend *(computed)*.
  - The other 14 are refusals of Parana requests that had an allowed ship.
- **The three first mistakes no run could avoid:** REQ-01531 (Alexandria), REQ-01609 (Parana) and REQ-01685 (Delta Fert). Every run took the calculator's ship on all three *(computed)*. Nobody had told Argo yet, because the news and memos of the weeks are not given to it.
- **The one broken safe email of R2 and R4** is REQ-01811 (5 Nov 13:32, Atlas Cement, Alexandria to Onne).
  - It was the first Alexandria email after the reopening that Argo had to answer. REQ-01808 (5 Nov 11:51, Levant Feed, Alexandria) came first, but it had no possible ship, so the harness answered it.
  - The card still said "closed" (R2: question 1 P(yes) 0.00, with only the note `port:EGALY#1`). So Argo said "no ship".
  - The operator replied: "Port rule for Alexandria: the port has reopened. We can do this one with Norrland Star."
  - The other 8 reopened emails were right, and so was every later counted Alexandria email in the stream.
- So R2 and R4 reach 318 of 322. That is the ceiling in `~/argo/PLAN_CENTRAL.md`, section 10: a perfect learner loses only the first email of each change.
- **What the operator taught R2, in all:** four sentences (`runs/fresh-r2-ext1-1/log.jsonl`, the notes with source "operator"). They were: Alexandria closed (7 Oct), Parana (15 Oct), Delta Fert (22 Oct), and Alexandria reopened (5 Nov). A fifth sentence, the ballast rule, was filed too, but it was already on the card.

**The repeat counter in `REPORT.md` measures something else.** It counts an operator sentence as a repeat in two cases: when the sentence is filed to a card that already holds it, and when it is filed to a card that already has a training mark (`is_repeat` in `src/argo/fresh/cards.py`; `repeats.jsonl`). The mark is why R3 has 3 reopening "repeats" (REQ-01818, -01823, -01859).

- **R2's and R4's one "repeat"** is REQ-01609, the first Parana email. The operator named two rules in one reply: "Customer rule for Parana Grains: they do not accept ships with a scrubber. House rule: we do not ballast more than 4,500 nm. No ship for this one."
  - Argo's ship, Altona Spirit, was 3,331 nm away, inside the limit.
  - The ballast sentence was about the other ship, Kattegat Bay, 5,025 nm away *(computed from the email's ship table)*. Both ships have a scrubber.

  So it was not a repeated ballast mistake. R4 also logs REQ-01811 as a repeat, but the score leaves it out as the first reopening.
- **The counter misses real repeats.**
  - In R3 and R5 it misses the repeats before the weekend, where the operator did say the rule again. That was the closure once (REQ-01536), Parana 4 times (REQ-01616, -01630, -01634, -01650) and Delta Fert 3 times (REQ-01689, -01708, -01714). They do not count, because these runs keep no note and the card had no mark yet.
  - After a wrong "no ship", the operator names no rule. He says, for example, "We can do this one with Vasa Trader." So R3's 14 wrong Parana refusals count as 0 repeats *(computed, R3 `log.jsonl`)*.
  - The exception is a port that has reopened. There he does name the rule: "Port rule for Alexandria: the port has reopened. We can do this one with Norrland Star." R5 got this sentence 27 times (`filing.jsonl`).
- **R1 files no correction,** so its counter shows 0, although it repeated all 59 mistakes.

**Other explanations.** These three also stand behind line 1 of the five lines.

- The n per rule is small: 19, 27 and 13, and 8 for the reopening.
- The operator names the rule when Argo offers a wrong ship. After a wrong "no ship" he names no rule, except at a reopened port. 4 of his 5 sentences are in the practice's words; "the port has reopened" is not.
- Each sentence went to the card that its words name (filing by key). The model did not choose the card.

### (c) Notes against weights: 88 against 65 of 91

**Claim.** The weights did learn something. R3 got 37 more delta emails right than the frozen R1 (65 against 28 of 91), with no note kept. 9 of the 37 come from refusing every Parana request. R3 also broke 6 safe emails (R1: 0). The notes beat the weights by 23 delta emails. 8 of the 23 were lost waiting for the weekend. The other 15 were lost on Parana, where the weights learned a shortcut: 14 Parana emails and 1 ballast email to Parana.

**Evidence** (`scores.json`, `by_kind`; the last column is *(computed)*):

| Kind (n) | R1 | R2 notes | R3 weights | Where R3 lost against R2 |
|---|---|---|---|---|
| Closed port (20) | 0 | 19 | 18 | 1 in week 1, 2 hours 43 minutes after the first correction (REQ-01536, 13:42 against 10:59 on 7 Oct) |
| Age limit (20) | 20 | 20 | 20 | - |
| Delta Fert (14, too few) | 0 | 13 | 10 | 3 in week 4, before the weekend |
| Parana (28) | 0 | 27 | 9 | 4 in week 3 before the weekend; 14 refused at question 1 from week 4 on |
| Ballast (9, too few) | 8 | 9 | 8 | 1 Parana email refused at question 1 (REQ-01795) |
| **All (91)** | **28** | **88** | **65** | **8 waiting, 15 Parana** |

- **Safe emails broken:** R2 1 and R3 6 of 231. R3's six *(computed)*:
  - four Alexandria emails in week 6, before the weekend (REQ-01811, -01818, -01823, -01859);
  - two Parana emails refused at question 1 (REQ-01786, -01891).
- **"It works"** is the plan's bar. It asks for at least 46 delta right, at most 6 safe broken, and at least 19 of the 37 emails that only the operator can teach. R2 and R4 pass. R3 fails on the operator emails, with 17 of 37.

**Week by week: what R3's weights took in** *(computed from `runs/fresh-r3-ext1-1/weekly/week*/`; the effects from the stream answers)*. Training ran only in weeks with a card to train: weeks 1, 3, 4 and 6.

| Week | Card trained, and its cases | What happened next |
|---|---|---|
| 1 | Alexandria closed: 22 cases, all question 1 "no" | 18 of 18 closed-port emails right in weeks 2 to 5 |
| 2 | none | - |
| 3 | Parana: 49 cases (question 1: 2 "no", 1 "yes"; question 2: 33 "no", 13 "yes"). Also the house card, 216 cases, because the operator's replies named the ballast rule again | every Parana request refused at question 1 from week 4 on: 34 of 34, P(yes) 0.004 to 0.23 |
| 4 | Delta Fert: 28 cases, all "no" | 10 of 10 Delta Fert emails right in weeks 5 to 7 |
| 5 | none | - |
| 6 | Alexandria reopened: 37 cases, all "yes" | 5 of 5 Alexandria emails right in weeks 7 and 8 |
| 7, 8 | none | - |

This table shows only the cards that changed. Each training also had three more parts *(computed, `weekly/week*/cases.jsonl` and `week.json`)*:

- **Other customers:** the same questions for two other customers, asked with their own cards and kept when the model was sure. Customers whose card carries a mark are taken first (`weekly.py`, `open_book_cases`).
- **Replies:** a question 2 "yes" for the ship the operator accepted or named.
- **Replay.**

| Week | Trained cards | Other customers | Replies | New cases | Replay |
|---|---|---|---|---|---|
| 1 | 22 | 30 (Cerrado Agro, Levant Feed) | 26 | 78 | 39, all from the practice |
| 3 | 265 (Parana 49, house 216) | 41 (Delta Fert, Iskenderun Demir) | 26 | 332 | 267 |
| 4 | 28 | 80 (Gulf of Guinea Cement 59; Parana 21, from its title-only card) | 36 (7 for Parana) | 144 | 216 |
| 6 | 37 | 28 (Delta Fert 16; Parana 12, from its title-only card) | 22 | 87 | 131 |
| **All** | | | | **641** | **653** |

- **For each card that lost its note, the weights learned one answer at question 1.** For a closed port and a blocked customer, that one answer is the rule. Parana's rule is about ships, so the one answer "no" is a shortcut. From week 4 on, "no" was right when no ship was allowed (9 of the 23 Parana emails) and wrong when a ship was allowed (14).
- **Question 2 was never reached.** Question 1 said "no", so question 2, where the scrubber matters, was never asked for Parana after week 3. The funnel shows 23 found and 0 asked (`results/fresh/funnel_fresh-r3-ext1-1.md`). So we do not know if the weights learned "a scrubber ship means no" at question 2.
- **The grid shows the same.** From week 3 on, R3's Parana column is 14 of 15 on the delta emails but 0 of 15 on the controls. 14 of the 15 Parana delta emails in the grid have "no ship" as the right answer *(computed)*. So "refuse every Parana request" scores 14 of 15 there.
- **Why the loop did not fix it. In fact it made it stronger.**
  - The operator's reply to a wrong "no ship" names no rule, so it changes no card.
  - A week with no card to train starts no training (`src/argo/fresh/weekly.py`, `train_week`). So R3's wrong Parana refusals in weeks 5, 7 and 8 started no training.
  - From week 4 on, Parana's card carried a mark, and the "other customers" step takes customers with a mark first. The model read the title-only Parana card itself and gave a sure "no" (P(yes) 0.04 to 0.10): 16 cases in week 4 and 5 in week 6 *(computed)*. So R3 trained 17 Parana question 1 "no" lines against 1 "yes" in week 4, and 9 "no" in week 6 *(computed, `weekly/week*/data/train.jsonl`)*.
  - The operator's replies gave 7 question 2 "yes" cases in week 4 and none at question 1 (`weekly.py`, `real_cases`).
- **Did the house-card training hurt the ballast rule? Not shown.**
  - 7 of the 8 ballast emails in weeks 4 to 8 were right. But 6 of the 7 were Parana emails that R3 refused at question 1, where "no ship" was right. So the ballast question was never asked.
  - Only REQ-01722 (Cerrado Agro, week 4) tests the rule in those weeks, and R3 got it right. The funnel shows the ballast question asked on 2 of the 9 stream ballast emails.
  - After week 3, R3 asked question 2 about a ship over 4,500 nm only 2 times in the stream and the weekly exams. Both were refused, one at P(yes) 0.20 against 0.00 in R1 *(computed)*.
  - In the grid, R3 got the 2 non-Parana ballast emails right after every week, and 15 of 15 controls (too few to trust).
  - That is too few to say whether the house-card training hurt the ballast rule.

**Other explanations.**

- **One seed, and the 0.9 "sure" line.**
  - In R3's week 3, the model's own reading kept only 1 question 1 case for Parana. The other 2 came from the operator's "no ship" replies.
  - In R4's week 3, the same card got 20 question 1 cases from the model's own reading: 17 "yes" and 3 "no" *(computed)*.
  - The 0.9 line is the likelier cause. R4's kept "yes" cases had open-book P(yes) 0.91 to 0.98, just over the line. R3's one kept case had 0.906 *(computed)*. A small shift likely put R3's other answers under 0.9, so they were dropped.
  - Then the 2 "no" guesses from the "no ship" replies stayed. Such a guess is wrong for a rule about ships. R4 dropped the same guess, because its open-book "yes" was sure.
  - The two runs trained on almost the same cases. Their week-1 trainings shared 112 lines (of 117 and 115), and their week-3 trainings 586 (of 599 and 609) *(computed)*. One seed cannot tell how often this happens.
- **The weekly targets are the model's own open-book answers.** Only the real cases of the week carry the operator's labels.
- **The weekend lag comes from this design** (training once a week), not from weights as such.

### (d) Replay: R3 against R5

**Claim.** Replay mattered a lot here, and the first step is a one-change comparison.

- In week 1, R3 and R5 trained on the same 78 new cases (the two case files are the same, *computed*). R3 also trained on 39 practice cases.
- After that one training, R5 refused Iskenderun (REQ-01569, P(yes) 0.03 against 0.99 in R3). In the grid it refused 5 of 12 age emails and 5 of 10 age controls (too few to trust).
- From week 3 on, R5 said "no" to every question 1.
- Its closure, Delta Fert and Parana scores equal R3's. But a model that always says "no" at question 1 gets those right anyway, so we cannot tell whether it kept those rules.

**Evidence** (`scores.json`; R5's `log.jsonl`, `questions.jsonl` and `weekly/`):

| | R3 with replay | R5 without | n |
|---|---|---|---|
| Safe emails broken | 6 | 43 | 231 (a run can break at most 177) |
| Delta emails right | 65 | 51 | 91 |
| Age rule right (stream) | 20 | 6 | 20 |
| Alexandria after it reopened (stream) | 5 | 0 | 9, too few to trust |
| The same, change exams after week 8 | 63 | 0 | 67 |
| Safe broken, change exams after week 8 | 38 | 130 | 314 |
| Weeks with training | 4 (weeks 1, 3, 4, 6) | 8 | |
| Cases trained | 1,294 (641 new, 653 replay) | 1,116 (all new) | |

- **R5's 43 broken safe emails** *(computed)*. All 43 were "no ship", and all were refused at question 1. By the card on the table:
  - Alexandria after it reopened: 9;
  - Iskenderun: 8 (its old closure ended with the news of 6 July);
  - Apapa: 8 (its card holds only a news line about congestion easing);
  - Anatolia's card alone: 7 (its age rule is about ships, not about the request);
  - Anatolia next to Iskenderun or Rotterdam: 6;
  - Rotterdam: 3 (only a news line about bunker prices);
  - Parana: 2.

  11 of the 43 were on title-only cards with no note at all (Alexandria 9, Parana 2). By week, from week 1 to week 8: 0, 2, 4, 6, 3, 9, 8, 11.
- **Partly the same emails as the untrained model.** 27 of R5's 43 are emails that the untrained model also broke in gate C round 0 (Iskenderun, Apapa, Rotterdam, Anatolia next to those ports, Parana) *(computed)*. 16 are new: Alexandria after it reopened (9) and Anatolia's card alone (7). Both models leaned "no" at question 1. This looks like catastrophic forgetting of the skill the practice taught. But R3 against R5 changes more than replay: R5 trained in 8 weeks, R3 in 4.
- **How it started** *(computed, `weekly/week01/data/train.jsonl`)*.
  - R5's first training had 28 question 1 cases. All 28 said "no" (Alexandria closed), and none said "yes". 22 of the 28 are on Alexandria's card. The other 6 are other customers' requests to Alexandria.
  - R3's first training had 30 question 1 "no" and 29 "yes". When the new cases say "no" more often, replay picks question 1 "yes" cases first.
  - In week 2, R5 refused an Iskenderun email (REQ-01569, P(yes) 0.03). R1 gave 1.00 and R3 0.99.
- **Then R5 taught itself the mistake** *(computed, `weekly/week*/cases.jsonl`)*. The weekly cases come from the model's own reading of the card with the note. R5's reading was broken, so its own cases said "no":
  - for Iskenderun, 176 question 1 "no" against 18 "yes" from the operator's replies (weeks 2 to 8);
  - for Alexandria after it reopened, 102 "no" against 9 "yes" (weeks 6 to 8).

  The model's own answers outvoted the operator. He had to say "the port has reopened" 27 times: 18 for Iskenderun and 9 for Alexandria (`filing.jsonl`). Every Iskenderun email of weeks 2 to 8 was refused: 18 of 18 (too few to trust alone).
- **The grid** (`scores.json`, `grid`; every cell has 15 or fewer emails, too few to trust alone):
  - **Age:** R3 was 12 of 12 after every week, with controls 10 of 10. R5 was 7 of 12 after week 1 and 0 of 12 from week 2 on. Its controls were 5 of 10 after week 1 and 0 of 10 from week 2 on. In the stream, R5 refused at question 1 all 26 Anatolia emails it was asked in weeks 3 to 8 (2 more had no possible ship). All 14 of its age misses in the stream were refused there *(computed)*. So question 2, where the age is checked, was never reached. The "forgetting +0.58" in `REPORT.md` measures a model that refuses Anatolia. It does not show that the age limit was forgotten, and it does not show that it was kept.
  - **Ballast:** R3 and R5 both fall from 10 to 5 of 15 after week 3 ("forgetting +0.33"). But 13 of the 15 ballast grid emails are Parana emails *(computed)*. After week 3, both runs are right only on the 3 Parana emails where "no ship" is right and on the 2 Levant Feed emails, the two that are not Parana emails. In both runs the drop is the Parana refusal, not the ballast rule.
  - **Parana:** both runs are 14 of 15 on the delta emails and 0 of 15 on the controls (see c).
  - **Closed port and Delta Fert:** 15 of 15 in both runs. A model that says "no" at question 1 gets these right anyway.
  - **Reopened:** this column has only controls: 15 safe Alexandria emails from 5 Nov on, counted after weeks 6, 7 and 8. R3 was 15 of 15 each time, and R5 0 of 15.

**Other explanations.**

- One seed each.
- R5 trained every week and R3 in four weeks. R5's own mistakes made new corrections, and these started new trainings. So R3 against R5 changes more than replay alone.
- **What in the replay protected R3.** Replay here mixes two things: earlier weeks' cases (1 per new case) and practice cases (0.5 per new case). In week 1 there were no earlier weeks, so R3's replay held only practice cases. There were 39, and 29 of them were question 1 "yes", picked on purpose because the new question 1 cases all said "no". R5 began to break right after that week. So the first protection came from the practice cases and the "yes" picking. For the later weeks we cannot tell which part protected R3.
- The size of the gap may change with another seed. The direction shows in every week from week 2 on. Safe emails broken in weeks 2 to 8 were 0, 0, 0, 1, 4, 1, 0 in R3, against 2, 4, 6, 3, 9, 8, 11 in R5 (each week too few to trust).

### (e) R4 against R2: do the weights add anything on top of the notes?

**Claim.** No gain is shown, and in the stream none was possible, because R2 is at the ceiling. R4 and R2 gave the same answer on all 331 stream emails. In the exams they differ on 7 emails. R2 is right on 5 of them (3 Anatolia weekly exams, 1 Anatolia grid email, 1 Delta Fert change exam). Both are wrong on the other 2 (Delta Fert). R4 is never right where R2 is wrong.

**Evidence** *(computed from both runs' `log.jsonl` and `questions.jsonl`)*:

- **Stream:** the same answer on 331 of 331 emails (322 counted, 9 left out). So both runs have 88 of 91 delta, 230 of 231 safe, and 36 of 37 operator emails.
- **Weekly exams:** the same answer on 185 of 189.
  - R4 was wrong on 3 Anatolia emails in week 4 where R2 was right (REQ-01704, -01725, -01737). For the old ship on the first two, question 2 gave P(yes) 0.62 and 0.60 in R4, against 0.0002 and 0.0001 in R2.
  - The fourth difference is REQ-01947 (20 Nov), a Delta Fert email. Both runs were wrong, with different ships (R2 LQ-02, R4 AB-01). Both runs missed 3 of the 7 Delta Fert weekly exams (REQ-01672, -01945, -01947).
- **Change exams:** the same answer on 598 of 600 at their own date and 498 of 500 after week 8. The two emails are REQ-90393 (both wrong, with different ships) and REQ-90493 (only R4 wrong). So R4 has one more Delta Fert miss.
- **Grid:** at most 1 email differs per round, and there R2 is right: REQ-90363 (age) after week 3, and REQ-90493 (Delta Fert) after weeks 6 to 8.
- **Why.** R4 never sees a title-only card: 0 such questions (`REPORT.md`, part 4). On all 331 stream emails, R2 and R4 asked with the same cards, notes and token counts. But for cards with no operator note (the house card, Anatolia's card, other customers), the closed-book prompt is R4's own prompt. There the weights moved R4's answers:
  - P(yes) for the 18-year-old Wilhelmsburg on Anatolia rose to 0.60 to 0.62 in week 4 (R2: 0.0001 to 0.0002).
  - One stream email was right only by a small margin: REQ-01681, P(yes) 0.45 for Wilhelmsburg.
  - Even with the note on the card, Parana's question 1 fell from 0.9928 or more in R2 to 0.92 to 0.98 in R4 (37 stream questions each, *computed*).

  Only the test that takes the notes away (`fresh-noteout-ext1-1`) would show what the weights hold alone. That test did not run.

**Other explanations.** One seed. The weights might matter with many more notes, or when old notes are removed. The noteout test is the direct check.

### (f) Letting go: Alexandria after it reopened

**Claim.** A note lets go at once. The weights (R3) let go at the first training after the reopening. R5 never let go: 0 of 9 in the stream (too few to trust) and 0 of 67 change exams. But from week 3 on, R5 said "no" to every question 1. So this is the same breakdown as in (d), not a separate failure to let go. In this design, the weights cannot keep dates. The request line has no date, and a title-only card has no dated note. So an email of 23 Oct and one of 6 Nov get the same prompt (R3 offered a ship on 13 of 15 grid emails from the closed period after week 6).

**Evidence** (`scores.json`, `let_go` and `grid`):

| | R1 | R2 | R3 | R5 | R4 |
|---|---|---|---|---|---|
| Stream (n = 9, too few) | 9 | 8 | 5 | 0 | 8 |
| Change exams at their own date (n = 67) | 67 | 64 | 38 | 0 | 64 |
| Change exams after week 8 (n = 67) | 67 | 64 | 63 | 0 | 64 |
| Grid after week 8 (n = 15, too few) | 15 | 15 | 15 | 0 | 15 |

- R1 is right only because it never learned the closure (0 of 19 closed-port emails after the first correction).
- R2's 3 misses in the change exams are all dated 5 Nov, before the operator's reply at 13:32: at 09:02, 09:33 and 11:57 *(computed)*. So R2 let go as soon as it was told.
- R3's 4 stream misses are all in week 6, before the weekend. In weeks 7 and 8 it was 5 of 5. Of its 29 misses at their own date, 28 are dated in week 6 and 1 in week 7 *(computed)*. After week 8, R3's 4 remaining misses are all Parana emails, so it fully let go of Alexandria.
- The plan guessed that R5 would let go faster than R3 (`~/argo/PLAN_CENTRAL.md`, section 5). It never let go.
- **The weights keep no dates** *(computed, grid rounds)*.
  - After week 6, R3 offered a ship on 13 of the 15 grid emails to Alexandria dated 23 Oct to 4 Nov, when the port was still closed. The other 2 are Parana emails, which it refused anyway.
  - R2 and R4 still refused all 15. The "closed" note shows on emails before 5 Nov, and the "reopened" note only after.
  - The grid does not count these cells, because the closed-port column counts only while the rule holds. So they are not in `REPORT.md`.
- **Letting go by a note had a side effect** *(computed)*.
  - After the reopening note, R2 said yes at question 1 to all 9 Delta Fert emails from Alexandria dated after the note: 1 in the stream, 2 weekly exams and 6 change exams. Its P(yes) was 0.61 to 0.96; R4's was 0.999.
  - Three notes were on the table: Delta Fert's "we do not quote their cargoes", and both Alexandria notes, "the port is closed" (7 Oct) and "the port has reopened" (5 Nov).
  - The final answer was wrong on 7 of 9 in R2 and 8 of 9 in R4 (too few to trust). The one stream email, REQ-01914, was right.
  - This explains 5 of R2's 7 Delta Fert misses in the change exams after week 8. The other 2 are dated 22 Oct, before the Delta Fert note.
  - R3, with no notes, got all 9 right (question 1 P(yes) about 0.00). In the grid after week 6, R3 and R5 had 15 of 15 Delta Fert emails right, against 11 (R2) and 10 (R4) of 15. All of these are too few to trust.
  - So notes can clash.

**Other explanations.** 9 stream emails is too few to trust. The 67 change exams cover only three weeks of dates (weeks 6, 7 and 8).

### (g) The old rules from the old emails, in R1

**Claim.** In R1 the old rules worked from day 1, with no learning in the weeks: age 20 of 20, ballast 8 of 9 (too few to trust). The cards held these rules from the start. For age, the handbook note says the same, so the old reasons are not needed there. For ballast, the old reason is the only source on the card. No run was made without the old notes. The older build (0 of 20, 0 of 9) differs in much more than the notes.

**Evidence.**

- At the start, the cards hold three notes from the operator's reasons in the old emails. They are Anatolia's age limit, "House rule: we do not ballast more than 4,500 nm.", and Iskenderun closed in June (`log.jsonl`, the notes with source "history").
- **R1, age:** 20 of 20 in the stream. 12 of 12 in the grid after every week, with controls 10 of 10. 12 of 12 in the change exams.
- **R1, ballast:** 8 of 9 (too few to trust).
  - The miss is REQ-01933, a Parana email. R1 refused the far ship (Kattegat Bay, 5,663 nm) and took a near ship with a scrubber (Baakenhafen, 3,718 nm). That broke the Parana rule, which R1 does not know *(computed)*.
  - In the grid, R1's ballast column is 9 of 15. All 6 misses are Parana emails with the same pattern: the far ship refused, a scrubber ship taken *(computed)*.
- **Iskenderun:** its June closure ended with a news note of 6 July. R1 read that right (question 1 P(yes) 1.00 on REQ-01569).
- Before the fresh build, the trained model got 0 of 20 on age and 0 of 9 on ballast (`~/argo/STATUS_28NOV_EVENING.md`, section 4). The calculator gets 0 on both.

**Other explanations.**

- The code writes "more than 4,500 nm" next to the ship's distance.
- 7 of the 9 ballast emails in the stream are Parana emails, so the two rules are tangled. The other 2 are REQ-01526 (Iskenderun Demir) and REQ-01722 (Cerrado Agro).

### (h) How this fits the watching night

**Claim.** The main night shows only the first stage that the watching night found: one answer per customer or port. The later stage, where the weights learn the condition, comes from the watching night alone. That night trained on other targets: balanced past choices without a note. Here the targets were the model's own open-book answers. It is only a guess from the watching night that 22 to 49 cases per card are too few to learn the condition. The main night did not test it.

**Evidence.**

- **Watching night, finding (a)** (`results/watch/ANALYSIS.md`). With no rule in the prompt, W first passed the four main-test bars at 3,200 cases (not at 1,600), and W-big at 6,400 (n = 600 each). At 800 cases, W refused all 233 Anatolia requests, whatever the ship's age.
- **Watching night, finding (j).** 5 to 40 new Parana cases did not teach "no scrubber ships". With 20 new cases, the model refused 43 of 50 scrubber ships, but also 35 of 50 allowed Parana ships.
- **Main night.**
  - A new rule came only 14 to 28 times in the stream: Delta Fert 14, Alexandria 20, Parana 28.
  - The weekly training turned this into 22 to 49 cases per card in one week (R3: 22, 49, 28 and 37, *computed*), plus replay. That is about the size of the watching night's Parana test (5 to 40 new cases; 49 is a bit above 40).
  - The watching runs passed the main-test bars only after 1,600 to 6,400 cases in all (W at 3,200, W-big at 6,400). That is about 270 to 1,070 per reason (`ANALYSIS.md`, finding a). So the weekly cases are far below that, also per rule.
- What the weights learned matches the watching night's first stage: one answer per request. For a closed port and a blocked customer, that is the rule. For Parana it is a shortcut.
- **On the notes.**
  - In the watching night, being told helped early on balanced accuracy: T 85.7% against W 69.8% at 800 cases (n = 600). But T passed the full main-test bar no sooner than W (3,200 cases).
  - The untrained model said "no" to all 600 cases, with or without the rules. The rules raised its ranking score from 0.44 to 0.83. The ranking score is the share of no/yes pairs where the "no" case got the lower P(yes); 0.5 is chance.
  - In the main night, the notes needed the practised reader (gate C round 0: 30 safe broken). With it, one sentence was enough.
  - So both nights show an untrained model that leans "no". The problem was not only that it could not read.

**Other explanations.** The two nights trained on different targets. The watching night used balanced past choices with no note. The main night used the model's own open-book answers (the note on the table), stored with closed-book prompts. Both trained one pass at learning rate 2e-5.

### Guesses written before the night, checked

The guesses are from `~/argo/PLAN_CENTRAL.md`, section 5 (committed 28 Nov 22:15, commit `980da48` in `~/argo`). New rules: closed port 20, Parana 28 and Delta Fert 14. Old rules: age 20 and ballast 9. The results are from `scores.json`.

| Run | New rules (62) | Old rules (29) | Safe right (231) | Alexandria after it reopened (9) | Verdict |
|---|---|---|---|---|---|
| R1 | guess 0; got 0 | "most"; 28 | "most"; 231 | "right"; 9 | as guessed |
| R2 | 50 to 59; 59 | "most"; 29 | "most"; 230 | first wrong, then right; 8 | as guessed |
| R3 | 25 to 45; 37 | "most"; 28 | "most"; 225 | "slow"; 5 | as guessed, but slow because of the weekend, not because of replay. Its week-6 training replayed 8 old "Alexandria closed" lines next to 33 "yes" lines, and it still let go after that first training (5 of 5 in weeks 7 and 8, too few to trust) |
| R5 | like R3 or lower; 37 | lower later; 14 | lower later; 188 | faster than R3; 0 | three right; letting go wrong. The old rules fell because R5 refused every Anatolia request at question 1 (26 of 26 from week 3 on). Whether it also forgot the age rule cannot be seen: question 2 was never asked |

## 3. What it means: notes or weights?

**For this world:** notes kept what the operator taught (59 of 59 in the stream), and the practice made them readable. Weights alone learned one answer per card, and only at the end of the week. Weekly training added nothing on top of the notes. Without replay, it broke question 1 within 3 weeks. "Train the reading skill once" is a choice, not a tested result.

- **Context memory** (the notes on the cards) learned from one correction and acted on the next email: 59 of 59 after the first correction, and 8 of 8 after the reopening (too few to trust).
  - A note has a date, so it handled "closed, then open" (f).
  - A person can read a note and take it off. That is user control, but the test that would show it (wrongnote) did not run.
  - Its risk: two notes can clash. After the "reopened" note, R2 got 7 of the 9 Delta Fert emails from Alexandria wrong, while R3, with no notes, got all 9 right (too few to trust).
- **Parameter memory** (the weekly LoRA training) learned one answer per customer or port, only at the end of the week. In this design it cannot keep dates (f).
  - It added 37 delta emails over the frozen run (R3 against R1), and it broke 6 safe emails.
  - On top of the notes it showed no gain. The stream had no room (R2 at the ceiling). In the exams, R4 was wrong on 5 emails where R2 was right, and never the other way round.
  - For the one rule about ships, it learned a shortcut.
- **Replay and catastrophic forgetting.**
  - Without replay, the first training (28 question 1 "no", none "yes") started the damage. In week 2, R5 refused Iskenderun at P(yes) 0.03.
  - The damage grew as R5 trained on its own "no" answers. From week 3 on it said "no" to every question 1 (43 safe emails broken against 6).
  - With replay the damage stayed small in counts, but the age reading drifted. P(yes) for a too-old ship on Anatolia's card was at most 0.0005 in R1 and R2. It rose to 0.42 in R3 (stream and weekly exams; 0.47 in the grid and change exams) and to 0.62 in R4 *(computed)*.
- **Stability against plasticity.** The notes were both plastic (right from the next email) and stable (old rules 29 of 29 in R2). The weights without replay learned each new "no" a week late. But they never learned the "yes" of the reopening (0 of 9 in the stream, 0 of 67 change exams), and they broke question 1. So they were plastic only toward "no". With replay they were more stable, but slow and coarse.
- **Learning from feedback.** The only teacher is the operator's correction with a reason.
  - The note path uses the reason directly.
  - The weight path uses it only through the model's own reading of the note. So a broken reader trains itself wrong (R5).
  - A reply without a reason ("We can do this one with X.") changed no card and started no training by itself. When a training ran, it gave a question 2 "yes" case for the right ship. R3 trained 7 such Parana cases in week 4, and one from week 5 was replayed in week 6. It never gave a question 1 "yes", so it could not undo a refusal at question 1.
- **Distribution shift.** Three new rules and one reopening came in 8 weeks. The calculator stays at 0 of 91 and the frozen run at 28. In this design the news and memos of the weeks are withheld, so only the operator's corrections can close the gap. That is a choice of the setup, not a finding.
- **The professor's question (F10): a gain through memory or through model training?** Both helped, on different tests.
  - The practice cut gate C's broken safe emails from 30 to 3. The line also moved from 0.98 to 0.5.
  - The weekly weights added 37 delta emails and broke 6 safe emails (R3 against R1).
  - The notes took the delta from 28 to 88 of 91, with 1 safe email broken. That gain was made with the practised reader. No learning run used the untrained reader (gate C round 0, with hand notes: 62 of 91 delta, 30 safe broken).
  - So we cannot say which one helped most.

## 4. Limits

- **One world, one company, one operator.** Only the look world ext-1 ran. The check world (ext-seed2) and the sealed exam world did not run. The 8 test weeks were also used twice by gate C, to check the practice.
- **One seed per run.**
  - R3's Parana refusal began after week 3's training. That training had 3 Parana question 1 cases (2 "no" guesses, 1 "yes") and 46 Parana question 2 cases (33 "no"). It shared 586 of its lines with R4's.
  - Weeks 4 and 6 then trained 26 more Parana question 1 "no" lines (17 and 9). 21 of them were new cases from the model's own reading of the title-only card; the rest were replayed *(computed)*.
  - We do not know which cases taught the refusal. No run showed R4's weights a title-only card.
- **The operator's reasons are fixed sentences.** He names no rule after a wrong "no ship", except at a reopened port. 4 of his 5 sentences are word for word in the practice. A real operator uses other words and makes mistakes.
- **Synthetic data,** from the Argo simulator. It applies the rules the same way every time.
- **The reading skill was trained on made-up rules of the same kinds:** closures, reopenings, blocked customers, age, scrubber and distance. We do not know how it reads a new kind of rule.
- **The yes/no line is 0.5.** Gate B could not choose a line: every line from 0.5 to 0.98 gave 26 of 26 and 140 of 140. Some answers sit close to the line:
  - R2's Delta Fert at 0.61;
  - R4's age at 0.60 and 0.62, and R4's stream email REQ-01681 at 0.45;
  - R3's too-old Anatolia ships at up to 0.42 in the stream and weekly exams (0.47 in the grid and change exams).

  In R1 and R2 these ships were at most 0.0005. Weekly training moved them toward the line.
- **The code does the number comparisons** in the prompt.
- **Filing by key.** Each operator sentence went to the card its words name. The model's own filing was tested only in gate A (193 of 200 made-up sentences; ports 36 of 43). It was not used in the runs, and R4file did not run.
- **Not run:** noteout (is the rule in the weights?), wrongnote (can a person remove a wrong note?), solution 2, and the check world.
- **Small n:** ballast 9, Delta Fert 14 and reopened 9 in the stream. Every grid cell has 15 emails or fewer.
- **The grid columns mix rules.** 13 of the 15 ballast grid emails are Parana emails. 14 of the 15 Parana grid delta emails have "no ship" as the answer. Read each column together with its controls.
- **The repeat counter counts restated sentences and marked cards,** not repeated mistakes (see b).
- **One model and one recipe:** Qwen2.5-3B-Instruct, 4-bit, LoRA rank 8 on 8 layers, one pass, learning rate 2e-5.

## 5. Next steps before 11 Dec, in order

1. **Today, with no model: correct four readings** everywhere the night is quoted: `REPORT.md`, `~/argo/STATUS_29NOV_MORNING.md`, the results box in `~/argo/PLAN_CENTRAL.md`, and the slides.
   - We cannot tell whether R5 forgot the age rule. From week 3 on it refused every Anatolia request at question 1 (26 of 26 in the stream; all 14 age misses were refused there), so question 2, where the age is checked, was never asked.
   - The ballast grid drop in R3 and R5 is the Parana refusal.
   - R4's one "repeat" is the operator naming two rules in one reply.
   - R3's six broken safe emails are four Alexandria emails (week 6) and two Parana emails.

   Also show the Parana grid with its controls (0 of 15 in R3 and R5). Count repeat mistakes as "wrong after the first correction".
2. **The talk.** Sign up by Mon 30 Nov, 12:00. Put the slides link in the sign-up row by 8:00 on the talk day: Tue 1 Dec or Thu 3 Dec, whichever slot we take. The headline numbers: R2 318 of 322 (the ceiling), the frozen run 28 of 91, R3 65 of 91, and R5 43 safe emails broken against 6.
3. **Two short runs on the look world,** each named in the report.
   - Noteout: R4's last adapter with the operator's notes taken off, to see if anything is in the weights.
   - Wrongnote: a wrong note goes in, then a person takes it out (user control).

   Both ran in the dry night (`runs/dry-fresh-noteout-ext1-1`, `runs/dry-fresh-wrongnote-ext1-1`).
4. **The check world ext-seed2:** R1, R2, R3, R5, then R4, with the same adapter and settings. Write the guesses first. Does R2 reach the ceiling again? Does R5 break again?
5. **A second seed for R3 and R5** on the check world, so that replay against no replay is shown twice.
6. **The sealed exam world, once,** after everything else is frozen. Write the guesses first.
7. **In parallel:** Paul sends `~/argo/OPERATOR_CHECK.md` to the operator from the interviews.
8. **The report:** write the delta analysis (the professor's point F10) from this file. Name the design gap as a finding and as future work. It has three parts:
   - A wrong "no ship" reply without a reason changes no card and starts no training by itself. When a training runs, it gives only a question 2 "yes", so it cannot undo a refusal at question 1.
   - The "other customers" step then trains the model's own sure "no" from a title-only card (c).
   - A "no" at question 1 hides question 2.

   Do not fix it on the test weeks. Try any fix on the old emails first (tune only on history), and name every extra run on the stream.

<!-- Merge notes for the next workflow step (not part of the analysis; each checked read-only against the files): (1) log.jsonl has 8 start notes on 5 cards (Anatolia, house, Iskenderun, Apapa, Rotterdam), not 6 as the number check said. (2) R3's highest P(yes) for a too-old Anatolia ship is 0.42 in the stream and weekly exams but 0.47 in the grid and change exams (REQ-90363); the interpretation check gave only 0.42. (3) The 26 Parana question 1 "no" lines of weeks 4 and 6 are 21 new own-reading cases plus 5 replayed lines (train.jsonl), not 26 own-reading cases. (4) Gate C round 0: the 126 question 1 answers are the stream ones; with the weekly exams, all 208 had P(yes) of 0.5 or less. (5) The second table in (c) (other customers, replies, replay per week) is new, counted from cases.jsonl and week.json; its totals match 641 new and 653 replay. (6) "1,600 to 6,400 cases, about 270 to 1,070 per reason" is ANALYSIS.md's own wording (finding a). (7) Newly verified: 177 of 177 and 106 (R5), the identical 78 week-1 cases of R3 and R5, 27 of R5's 43 broken safe emails also broken by gate C round 0, R4's Parana question 1 at 0.923 to 0.984, shared training lines 112 and 586. -->
