# The final talk: a storyline for 5:00 (proposal of 29 Nov)

Written 29 Nov 2026 by Claude (Opus 5.5) for Ammar, Paul and Anton, after the two night runs. **This is a
proposal.** The deck files already carry the real numbers (since 29 Nov), but the slide order is still the old one
(`storyline.md`). Nothing here is decided until the three of you agree. **All data is synthetic** (the Argo
simulator).

Talk: Tue 1 Dec, 5 minutes plus 1 minute of questions. The rubric asks for 4 to 5 main slides in four parts:
question and motivation (2 points), approach (2), evidence and results (4), takeaway and limits plus keeping to the
time (2). Source: `~/.claude/skills/argo-course-check/references/final-project-assignment.md`.

## Words used here

- **Calculator:** the tool that picks the ship that earns the most money.
- **Hard email** (in the code: delta email): an email where the calculator's ship is wrong, because an office rule
  applies. **Safe email:** an email where the calculator's ship is right.
- **Note, card:** a sentence the operator said, filed on the card of its customer, port or ship. The deck calls this
  memory **context**.
- **Weights:** the numbers inside the model. We train a small add-on (a LoRA adapter) every week. The deck calls this
  memory **habits**.
- **Replay:** old cases mixed into each new training, so the model does not forget.
- **The five runs of the main night** (`~/argo/PLAN_CENTRAL.md`, section 3): R1 frozen (a correction goes nowhere),
  R2 notes ("context"), R3 weights with replay ("habits"), R5 weights without replay, R4 notes and weights
  ("context + habits").

## In short

1. **Five main slides** plus the cover and the thank-you slide: the question, the approach, two evidence slides, the
   takeaway.
2. **651 spoken words.** At 150 words per minute that is 4:20; with pauses and hand-overs about 4:45. The deck today
   has 1,013 spoken words: 6:45 at the same pace (counted from the `<aside>` texts on 29 Nov).
3. **It stands on two results.** The main night: notes reach the most possible at once, and replay stops most of
   the forgetting we saw without it. The watching night: without a reason, the weights need thousands of cases, and they
   learn the values they saw.
4. **What moves:** the demo and the two course-concept slides go to the appendix, next to the two backups that are
   there already. One new slide (the watching night) and one references slide are added. Section 5 has the list.

## 1. The two results

### Result 1, main night: notes reach the ceiling, and without replay the weights break

Look world ext-1, 8 test weeks, 322 counted emails: 91 hard and 231 safe. Only the operator teaches during the 8
weeks. Source of every number in this table: `~/argo-brain2/results/fresh/scores.json` (written 29 Nov 06:46), the
same numbers as `results/fresh/REPORT.md`.

| Run (deck word) | Hard emails right (n = 91) | Safe emails broken (n = 231) | Right after the first correction of a new rule (n = 59) | Old-rule emails right (n = 29) |
|---|---|---|---|---|
| Calculator alone | 0 | 0 | 0 | 0 |
| R1 frozen ("frozen, no corrections" on the slide) | 28 | 0 | 0 | 28 |
| R2 notes ("context") | **88** | 1 | **59** | 29 |
| R3 weights with replay ("habits") | 65 | 6 | 37 | 28 |
| R5 weights without replay | 51 | **43** | 37 | **14** |
| R4 notes and weights ("context + habits") | **88** | 1 | **59** | 29 |

- **88 of 91 is the most possible.** The three lost emails are the first email of each new rule, before the operator
  has said it (`results/fresh/funnel_fresh-r4-ext1-1.md`: "could know" 88 of 91). Closed port: 0 of 1, then 19 of
  19. Blocked customer: 0 of 1, then 13 of 13. Parana: 0 of 1, then 27 of 27 (`scores.json`, `before_after`; per rule, an n below 20 is too few to trust alone).
- **The one safe email that R2 and R4 broke** is REQ-01811 on 5 Nov, the first Alexandria email after the reopening
  that needed a ship. The operator said so, and a second note went on the Alexandria card, "the port has reopened";
  the "closed" note stayed on the card. The next 8 such emails were right (too few to trust)
  (`~/argo-brain2/runs/fresh-r4-ext1-1/log.jsonl` and `cards/`). So on the 322 counted emails R4 made exactly four
  mistakes, each the first email of a change: it never made the same mistake twice. (The 9 emails that are not
  counted get no feedback, and every run got all 9 wrong.)
- **New rules** are the closed port (20 emails), the blocked customer (14) and Parana's "no scrubber ships" (28).
  **Old rules** are the age limit (20) and the ballast limit (9). After-correction counts: 19 + 13 + 27 = 59.
  Old-rule counts: age plus ballast (`scores.json`, `stream.by_kind`).

What the table does **not** show (say it if asked):

- Replay does not stop all forgetting. On the weekly exam grid, the ballast rule ended at 5 of 15 with and without
  replay (n = 15, too few to trust). Replay kept the age rule: 12 of 12 against 0 of 12 (too few to trust)
  (`REPORT.md`, proof 4).
- The weights took a shortcut, "Parana means no": in R3 and R5 they also got Parana's safe emails wrong (emails
  where the calculator's ship is fine), 0 of 15 right at the end of the weekly exam grid (too few to trust)
  (`scores.json`, `grid.final`, the control column).
- One world and one seed per run. The check world and the sealed exam world did not run yet. Each note is filed on
  its card by its key; the run where the model picks the card did not run. The tests "take the note away" and "a
  wrong note in and out" did not run (`REPORT.md`, parts 2 and 3).

### Result 2, watching night: without a reason, the weights need thousands of cases and learn the values they saw

No rule and no reason in the prompt: the model only sees past cases and the operator's choice. The training answer
is "yes", or "no" with one reason word (distance, age or closed) from the answer key (`ANALYSIS.md`, part 1). 40 new simulated
histories, 5,886 training cases, half yes and half no. Test: 600 cases of 10 other histories. Sources:
`~/argo-brain2/results/watch/ANALYSIS.md` (checked by two adversarial agents), `REPORT.md`, `summary.json`,
`probe.json`.

| Cases seen by run W | 0 | 200 | 800 | 1,600 | 3,200 | 5,886 |
|---|---|---|---|---|---|---|
| Right on the test (balanced, n = 600) | 50.0% | 54.2% | 69.8% | 76.2% | 98.0% | 99.0% |

- **Slow.** W first passes the plan's four main bars somewhere between 1,600 and 3,200 cases; a second run with 4
  times the data (W-big) between 3,200 and 6,400 (`ANALYSIS.md`, part a). 50% means always the same answer. A new
  rule comes only 14 to 28 times in the 8 weeks (`scores.json`: blocked 14, closed 20, Parana 28).
- **The values it saw, not the rule.** In training only ships of 16 and 17 years were refused for Anatolia. A
  20-year-old ship: refused 0 of 20 times, in each of the six probed runs (`probe.json`). Even run T, told "15 years
  or younger" in every prompt, refused 0 of 20.
- **A changed rule is not learned from a few cases.** After 20 new Parana cases (run F, k = 20), the model refused 43
  of 50 Parana scrubber ships (right), but also 35 of 50 allowed Parana ships (wrong). After 40 new cases it refused 0
  of 50 scrubber ships (recounted from `runs/watch-night/F/eval/k*/f_test.answers.jsonl`).
- **Being told helps early:** T (the rules written in the prompt) 85.7% against W 69.8% after 800 cases (n = 600,
  `summary.json`).
- **Noise:** W again with another seed (W-rep) differs by several points at the same number of cases. Small gaps
  between runs are not findings (`ANALYSIS.md`, part h).

## 2. The talk: five main slides in 5:00

The time is 150 words per minute plus pauses. Rehearse once with a timer.

| # | Rubric part | Slide (file) | Title = the claim | The number on the slide (source) | Who | Seconds |
|---|---|---|---|---|---|---|
| 1 | opening | cover (`cover.html`, as now) | Argo | title, three names, course, date | Paul | 5 |
| 2 | question and motivation | the question (`about.html`, reworked) | Where should Argo keep what the operator teaches it: in notes, or in its weights? | 231 of 322 test emails: the calculator is right; the other 91 need office rules (`scores.json`, calculator) | Paul | 50 |
| 3 | approach | under the hood (`hood.html`, as now) | Every email is one decision, and a loop learns from it. | none; the picture shows what learns: notes at once, weights every week with replay | Ammar | 60 |
| 4 | evidence (main) | how Argo performs (`performance.html`, numbers in since 29 Nov; new title) | Notes stop a mistake at once. Weights lag, and forget without replay. | bars 0, 28, 88, 65, 51, 88 of 91; 59 of 59; 28 vs 14 of 29; 6 vs 43 of 231; 230 of 231 (`scores.json`) | Anton | 65 |
| 5 | evidence (why) | the watching night (**new**, `watch.html`) | Without a reason, the weights need thousands of cases, and learn only the values they saw. | 54% after 200 cases, 98% after 3,200 (n = 600); 0 of 20 at age 20; 43 and 35 of 50 (`summary.json`, `probe.json`, F answers) | Ammar | 55 |
| 6 | takeaway and limits | what we learned (`learned.html`, reworked) | Notes for what is new and what changes. Weights for stable habits, with replay and much data. | 59 of 59; 65 against 88; 43 of 231; 1,600 to 3,200 cases | Anton | 45 |
| 7 | close | thank you (`thanks.html`, as now) | Thank you. Questions? | demo link | all | 5 |

Total: 285 seconds (4:45). About 15 seconds stay free for clicks.

Who talks: Paul 55 s, Ammar 115 s, Anton 110 s. The hand-overs are Paul, Ammar, Anton, Ammar, Anton. Other way, if
the team wants it: Paul takes slide 5 (how much past mail a desk would need is a data question), Ammar then takes
slide 6.

**The course words**, so the professor hears the link: context memory and parameter memory (slide 3), replay and
catastrophic forgetting (slides 3 and 4), a version without adaptation (frozen, slide 4), sample efficiency and
shortcut learning (slide 5), two time scales (slide 6).

## 3. Who says what

Word counts are of the quoted text only.

**Slide 1, cover. Paul, 5 s (10 words).**
"We are Paul, Ammar and Anton, and this is Argo."

**Slide 2, the question. Paul, 50 s (117 words).**
"Think of a shipping company that rents out its ships, cargo by cargo. Requests come in by email all day, and an
operator decides which ship takes each one. A calculator does the money. In our test weeks it is right on 231 of 322
emails. The other 91 need office rules: this customer takes no scrubber ships, that port is closed this month. And
these rules change. So we built Argo, an AI agent that suggests the ship and learns when the operator
corrects it. Our question: where should that lesson go? Into a note that Argo reads, or into its weights? All emails
are synthetic, from a company we simulated with people from the industry."

**Slide 3, approach. Ammar, 60 s (144 words).**
"Under the hood there is one decision and one loop. An email comes in. A calculator ranks our ships by money; the
model never sees money. Argo looks for notes about this customer, this port or this ship. The model reads them and
answers one small question per ship: is this ship allowed, yes or no? Bottom left is what it sees. The first ship
with a yes is Argo's suggestion. Then the loop. The operator accepts, or corrects with a reason. That lesson can go
two ways, both from the course. Context memory: the correction becomes a note at once. Parameter memory: every week
we train a small LoRA add-on on the corrections, and we mix in old cases. That is replay, against catastrophic
forgetting. We play the same 8 weeks five times: frozen, notes only, weights only, weights without replay, and both."

**Slide 4, evidence: notes against weights. Anton, 65 s (126 words; leave time to look at the bars).**
"Here are the 91 hard emails. The calculator gets 0. Frozen gets 28: only the old rules it started with. With notes,
Argo gets 88. That is the most possible, because the first email of each new rule comes before anyone has said the
rule. After the first correction, Argo got 59 of 59 emails of the new rules right. It never made the same mistake
twice. Weights only, trained every week with replay: 65. Both together: 88, the same as notes alone. And replay
matters. Without it, the weights got 51, kept only 14 of 29 old-rule emails right instead of 28, and broke 43 of the
231 emails the calculator had right. The full system broke one: an email just after a port reopened."

**Slide 5, evidence: why the weights lag. Ammar, 55 s (137 words).**
"Why do the weights lag? A second test. No rule in the prompt: the model only watches the operator's past choices, in
40 new simulated histories. It does learn the old rules, but slowly. After 200 cases it is at 54 percent, where 50
percent means always giving the same answer. It first passes our bar somewhere between 1,600 and 3,200 cases. A new
rule comes up only 14 to 28 times in our 8 weeks. And it learns the values it saw. In training, only ships of 16 and
17 years were refused. A 20-year-old ship was refused 0 of 20 times, in all six runs. With 20 new Parana cases, it
refused 43 of 50 scrubber ships, but also 35 of 50 allowed ones. It did not learn the rule. It learned to say no."

**Slide 6, takeaway and limits. Anton, 45 s (109 words).**
"What do we take away? One: notes learn at once. After one correction, every later email of that rule was right, and
a person can read every note. Two: weights lag and need replay. Without it, the training broke the first question: Argo
said no to every request it asked about, and 43 safe emails broke. Three: without a reason, weights need thousands of cases and learn only the values they saw. So: notes for
what is new and what changes, weights for stable habits, with replay and much data. The limits: synthetic data, one
company, one small model, and an operator who always gives a reason. Before the report we run a second world, and
the sealed exam world once."

**Slide 7, thank you. All, 5 s (8 words).**
"Thank you. We are happy to take questions."

## 4. What goes on the slides that change

**Slide 2, the question** (`about.html`). Kicker "1 The question". Title as in the table. Keep the three columns;
the first two stay as they are. The third column becomes "Our question": "Argo suggests a ship; the operator
corrects it, with a reason" / "The lesson goes into a note at once, or into the weights every week" / "Which one
stops the mistake, and keeps the old rules?". Box: "The calculator is right on 231 of 322 test emails. The other 91
need office rules. **All emails are synthetic.**"

**Slide 3, approach** (`hood.html`). The picture stays. Only the kicker becomes "2 Approach" and the speaker text
becomes the one above (it takes in the course words of `concepts.html`).

**Slide 4, evidence** (`performance.html`). Kicker "3 Evidence: notes against weights". New title: "Notes stop a
mistake at once. Weights lag, and forget without replay." Bars and boxes stay as they are now (to scale, labelled
"synthetic data").

**Slide 5, new** (`watch.html`, same layout as slide 4: bars on the left, boxes on the right). Kicker "4 Evidence:
why the weights lag".
- Bars: "Right on 600 test cases, half yes and half no (50% = always the same answer)". Six rows, 4 px per percent:
  0 cases 50%, 200 cases 54%, 800 cases 70%, 1,600 cases 76%, 3,200 cases 98%, 5,886 cases 99%. A note under the
  bars: "Synthetic data. A new rule comes 14 to 28 times in our 8 weeks."
- Box 1: "0 of 20". Caption: "20-year-old ships refused for Anatolia, whose rule is 15 years or younger. Training only
  refused ages 16 and 17. The same in all six runs."
- Box 2: "43 and 35 of 50". Caption: "After 20 new Parana cases: scrubber ships refused (right), and allowed Parana
  ships refused (wrong)."
- Footer source: "Source: own runs, watching night of 28 to 29 Nov. Synthetic data. Bars to scale."

**Slide 6, takeaway** (`learned.html`). Kicker "5 Takeaway and limits". Title as in the table. Three lessons:
1. "Notes learn at once." "After one correction: 59 of 59 right. A person can read every note."
2. "Weights lag, and forget without replay." "65 of 91 against 88 with notes. Without replay: 43 of 231 safe emails
   broken."
3. "Without a reason, weights need thousands of cases." "1,600 to 3,200 cases for the old rules, and only the values
   they saw: a 20-year-old ship, 0 of 20."

Scope box: "Synthetic data from one simulated company, five kinds of rules, one 3B model, an operator who always
gives a reason." Box "Before the report, 11 December": "The same runs on a second world, the sealed exam world once,
and the report." (The old lesson "Let the tool count and the model read" moves into the Q&A: this night did not test
it against another design.)

## 5. What changes in the deck

| Slide file | Today | Proposal |
|---|---|---|
| `cover` | main, 0:05 | main, as now |
| `about` | main, 0:45 | main, reworked into the question (section 4) |
| `demo` | main, 0:40 | **appendix.** It still plays the runs of 24 Nov and says "notebook". The link stays on the thank-you slide. |
| `hood` | main, 1:00 | main, as now; new kicker and speaker text |
| `concepts` | main, 0:50 | **appendix.** Its course words move into the speaker text of slide 3 |
| `applied` | main, 0:25 | **appendix.** Keep it for "how did you check each concept?" |
| `performance` | main, 1:20 | main, numbers in; new title |
| `watch` | (none) | **new main slide** (section 4) |
| `learned` | main, 0:45 | main, reworked (section 4) |
| `thanks` | main | main, as now |
| `a-rules`, `a-training` | appendix | appendix, numbers in since 29 Nov |
| `refs` | (none) | **new appendix slide**, the rubric asks for references in the appendix |

New `order` for `deck-light/project/deck.json`: cover, about, hood, performance, watch, learned, thanks, a-rules,
a-training, demo, concepts, applied, refs. The page numbers in each slide's `<p class="pg">` then run 2 to 6 for the
main slides and 8 to 13 for the appendix.

**The references slide** (from `~/argo/RELATED_WORK.md`, where every source was opened and then checked by a second
agent on 29 Nov): McCloskey and Cohen 1989 (catastrophic forgetting); McClelland, McNaughton and O'Reilly 1995 (two
learning systems, fast and slow); Rolnick et al. 2019 (experience replay, a course reading); Hu et al. 2022 (LoRA);
Ovadia et al. 2024 (retrieval or fine-tuning for new knowledge); Geirhos et al. 2020 (shortcut learning). The model:
Qwen2.5-3B-Instruct, 4-bit, with MLX on a laptop.

## 6. Questions: who answers what

Paul: the data and the simulated company. Ammar: the system and the training. Anton: the numbers.

| Question | Who | Answer, with its number and file |
|---|---|---|
| Is the data real? | Paul | No, synthetic: Paul's simulator, built from about ten real example emails and calls with people in the industry. No practitioner has checked the emails yet (`~/argo-brain2/data/worlds/ext-1/manifest.json`: `practitioner_validated: false`). 15 emails are ready for a real operator (`~/argo/OPERATOR_CHECK.md`). |
| Why is "notes and weights" not better than notes alone? | Anton | Notes already reach the most possible, 88 of 91. The 3 left are first emails nobody can know. Whether the rules also reached the weights in R4 we did not test: "take the note away" did not run (`REPORT.md`, proof 5). |
| Why are the weights worse? | Ammar | Few cases: a new rule comes 14 to 28 times in 8 weeks. And a shortcut: the weights learned "Parana means no" and also got Parana's safe emails wrong (0 of 15 right at the end of the weekly exam grid, too few to trust). The watching night shows the same at a larger scale. |
| Does replay stop all forgetting? | Anton | No. It kept the age rule (20 of 20 against 6 of 20 in the 8 weeks). On the weekly exam grid the ballast rule fell to 5 of 15 with and without replay (too few to trust) (`REPORT.md`, proof 4). |
| How did you train? | Ammar | Practice before the weeks: 6,000 cases, 22 minutes. Three checks passed in round 1: 296 of 300 "no" cases caught on made-up cases; 26 of 26 hard and 140 of 140 safe old emails; with the rules given by hand, 72 of 91 hard emails and 3 of 231 safe broken (`results/fresh/gates/*/result.json`). Weekly: LoRA, learning rate 2e-5, one pass, 1 old case and 0.5 practice cases per new case (`PLAN_CENTRAL.md`, section 8). |
| Is one run enough? | Anton | No. One world and one seed per run. Before the report: the same runs on a second world and the sealed exam world once. In the watching night a repeat run differed by several points (`ANALYSIS.md`, part h). |
| Who decides on which card a note goes? | Ammar | In this run, the note's key (customer, port or ship). The run where the model picks the card did not run (`REPORT.md`, part 2). |
| How does this fit prior work? | Ammar | Retrieval beat fine-tuning for new knowledge in Ovadia et al. 2024; fine-tuning learns new facts slowly in Gekhman et al. 2024; replay as in Rolnick et al. 2019 (`~/argo/RELATED_WORK.md`). |
| How much past mail would a desk need? | Paul or Ammar | Our estimate on synthetic data, not a measurement: about 270 to 1,070 cases per kind of refusal, roughly 2 to 8 years of one desk's mail (`ANALYSIS.md`, section 3). |
| Can the model read the money? | Ammar | No. The calculator keeps it; a code test checks that no money number reaches a prompt, and it passed before the night (`tests/test_fresh_facts.py`; 1,112 tests, `runs/fresh-night/preflight.txt`). |

## 7. What still needs a person

1. **Paul and Anton:** read this proposal and say yes or change it. Then the deck is rebuilt in one go (sections 4
   and 5).
2. **Ammar:** republish the deck (https://claude.ai/artifact/KdyUh2hf8VuR8VzMMLm2CD). On 29 Nov, before the numbers
   went in, the local slide files were the same as the live deck (same hashes), so publishing them loses no edit
   made on the live deck up to then. If someone edits the live deck before you publish, read it first.
3. **Mon 30 Nov, 12:00:** sign up for the talk slot in bCourses. **Tue 1 Dec, 8:00:** the slides link (Google Slides
   or PDF) in the sign-up row, open to the class and nsalehi@berkeley.edu.
4. **The demo** still plays the runs of 24 Nov and says "notebook". Rebuild it with the Parana example, or keep it in
   the appendix only.
5. **Paul:** the slides say "built from calls with people in the industry", not "validated". Keep it that way unless
   an expert checks the emails.
6. **All:** rehearse once with a timer. The counts assume 150 words per minute.
7. The old dark deck (`deck/`) still shows the placeholder X. It is not used; leave it or delete it.
