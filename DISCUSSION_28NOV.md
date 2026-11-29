# Team talk, 28 Nov 2026 (afternoon): what Argo should show, and where training fits

Written up by Claude from a voice transcript that Ammar pasted (three parts; two of them are the same talk,
transcribed twice). The speakers are not labelled. As far as the transcript shows, Ammar, Paul and Adam talked,
and Anton was not there yet. So no point here is tied to one person.

**Nothing in this file is a decision** unless it says so. Section 3 (the fact check) is Claude's, from the data
files, and was not part of the talk.

Words: the **calculator** picks the ship that earns the most money. A **delta email** is one where the calculator
is wrong, because an office rule applies. **RAG** means: keep memories in a store outside the model, look up the
ones that fit this email, and put them into the prompt. **Weights** are the numbers inside the model that
training changes. **Replay** means: when you train on new cases, mix old cases in, so the model does not forget.

## 1. In short

1. The aim: show a system that gets better week by week from the operator's input, with methods from the course.
2. The leaning: memory in the context is the main way. Notes per customer, port and ship, plus an index of old
   decisions. Training the model has not worked so far.
3. The story gets steps: a generic model, then our memory system, then the try with the weights. The calculator
   is the bar.
4. The data has two rule books: the fixed money rule (the calculator) and the unwritten office rules. The
   unwritten, changing part is the challenge.
5. Parked: our own calculator, cost estimates, the market view, positions of other ships, web search.

## 2. What was said

### 2.1 The goal

- Use methods from the course to make Argo better, ideally a bit better all the time, from some input.
- That is why we simulate weeks: to show that Argo gets better per week, or at least that it uses the operator's
  input to get more answers right.
- First question to ask ourselves: which concepts from the lecture slides fit our case best?

### 2.2 The memory idea: context instead of weights

- Every week, collect all cases and put them into one long prompt: "You are a ship agent. Here are all cases of
  the last 7 days, how they were decided, why, and all corrections."
- At the end of the week, empty the prompt. Before that, put all decisions into an index (a memory the agent can
  look things up in). So the agent has a bigger context week after week, and nothing goes into the weights.
- The index can grow without limit. Only the newest things stay in the prompt, so the prompt never gets too big.
- Most of what Argo learns is about one customer, one ship or one port. These learnings also replace each other
  over time: what is true for ship A in week 1 may be different in week 7.
- So each object should have its own context. This is like a "company brain": a graph of entities (ships,
  customers, the operator, decisions). The graph structure needs to be fixed first.
- The feeling in the talk: this is the better solution, because training the model "does not work".

### 2.3 The steps of the story

1. A generic model, with no context: expected to be bad. It is the benchmark that shows how much we gain.
2. Our continual system, built from course parts A and B: good, and better week by week.
3. The other way to make it continual, changing the weights: so far bad.

Next to these stand the calculator and the old emails. A system prompt alone, RAG alone, and both together can
be shown as separate methods. The report can say: "we fine-tuned the model, this did not change much; good
context did." Training may still be tried, to show that it does not help here.

The shape of the story: "this alone was bad, then we did that, then both together worked."

### 2.4 The data and the two rule books

- Everything is simulated. The emails follow the structure of real cargo requests. There is always one right
  answer. "No ship fits" is also a right answer in some emails, and that is wanted.
- We assume we have the old emails and know which ship was chosen in the end. So one can work out why.
- Most of the time the choice is fixed by money: take the ship that earns the most. In shipping this is one
  number, the TCE (time charter equivalent: what a ship earns per day).
- Sometimes the operator knows something that is only in their head. Then the choice looks wrong at first sight.
  These things change: a customer we no longer work with, a port that is closed for a week.
- So there are two rule books: a fixed one, and an implicit one. To catch the implicit one, and to manage it as
  it changes, is the challenge. The entity graph is the tool for that. This is also a case against training.
- A question that was asked hard: is it recorded why each delta email is a delta email? If the 130 were random,
  there would be nothing to learn. The answer in the talk: yes, each one has a reason, the operator writes a
  note. (See the fact check: this is only partly right.)
- More synthetic data can be made at any time (20,000 emails are no problem). Data volume is not the bottleneck.

### 2.5 Why a language model at all?

- The question came up twice: if only the money counts, plain code can decide. What does a language model do
  better than good code?
- The answer in the talk: the implicit things around the money rule. The model is there to take those in.

### 2.6 Training: the case against it, and where it could fit

Against it, as said in the talk:

- The model was trained many times and nothing came of it.
- A rule shows up in very few cases, and it changes. Training lives on very many cases of the same kind.
- Our use case is not built for replay and the other weight methods. What we do is closer to "replay in the
  context".
- Rules that are few and change belong in a memory: "at most 40 rules, and you swap rule 21".

Where it could fit, as said in the talk:

- Fixed rules with a lot of data ("1,000 emails that are only about the fixed rules").
- If the model made the same mistake many times, there would be many cases, and replay would have a use.
- If the task is changed to plain yes/no decisions, training and retraining come back into question, because the
  thing asked of the model is no longer so dynamic.
- Estimates. If Argo estimated a cost, and the real cost came in later, a thousand such cases would make the
  model a better estimator than a person. But where does the real cost come from? The simulator would need
  chance events. The talk called this "great, but overkill".
- Very long-term memory was named as the lecture's case for weights.
- Open question from the talk: is there anything in our world that should be in the weights and that changes?
  Nobody had an answer.

Either way, the talk agreed on this: trying it and reporting what we learned is proof that we applied the course.

### 2.7 Parked ideas

- Build the calculator ourselves as an optimisation problem (route length, fuel, port costs, crew). It exists
  already and beat every model so far.
- Compare estimated cost with real cost, and learn to estimate better.
- More decision variables: the market view (keep the ship or charter it out for long), where the ship ends up
  after the voyage, how many other ships are near the port.
- Web search next to RAG ("the Strait of Hormuz is closed"). A note in the context does the same.
- The talk leaned to: do not make the world more complex now.

### 2.8 Real life (background)

- Our step is only the first one: which request should we talk about first? After it comes the negotiation. The
  price in the email is never the final price.
- Bigger firms get 200 to 1,000 emails a day in a shared inbox.
- Not every ship owner is an operator. Some charter their ships out for years and never deal with this.

## 3. Fact check (by Claude, from the data, not part of the talk)

Counted on the look world ext-1 on branch `fresh/model-first`. The label files are the hidden answer key: they
are used here only to count, never as model input.

| Said in the talk | What the files say | Source |
|---|---|---|
| "700 base emails" | 1,138 old emails for training. On 411 no ship can do the job at all, so 727 need a decision. | `data/worlds/ext-1/history/train_labels.jsonl` |
| "8 weeks with 300 emails each" | 331 test emails in all 8 weeks together (329 counted, without EU carbon). Plus 600 exam emails right after a change. | `docs/plans/fresh-start-27nov.md`, section 5 |
| "570 need no implicit rule, 130 do" | 591 have the calculator's ship as the answer. 136 do not: 99 "no ship", 37 another ship. | `train_labels.jsonl` |
| "The calculator is right 4 of 5 times" | 591 of 727 old emails (81%). In the test weeks 231 of 331 (69.8%), so closer to 7 of 10. | same; `docs/plans/night-25nov.md` |
| "Each of the 130 has a note with the reason" | Each of the 136 has its reason in the hidden answer key. Only 21 of the 136 carry a note the model may see. There are just three sentences: too far to ballast, age limit, port closed. | `train_labels.jsonl`, fields `rules_applied`, `operator_note` |
| (not said) Which rules are in the old emails | Only three kinds. The ballast limit is part of the reason in 117 of the 136, the age limit in 26, a closed port in 9 (some emails have two). The other kinds of rule show up only in the test weeks. | `train_labels.jsonl` |
| "A delta case happens once and never again" | In the test weeks one rule decides 7 to 28 emails: Parana 28, closed port 20, age limit 20, blocked customer 14, ballast 9, named ship 7. Few, but not one. | plan, section 5 |
| "Training did nothing" | It did learn the money rule. Untrained model: 32.6 right per 100 test emails. Trained: 69.5. Calculator: 69.8 (n=331). It learned nothing on the delta emails: 1 of 100. | `README.md` status table; `docs/plans/night-25nov.md` |
| "The model has to read the email" | Not today. Argo gets the customer and the cargo already read out, from the answer key (allowed by Paul). The old emails come in six writing styles. | `src/argo/schemas.py` (`Request`), `src/argo/sim/course.py:314` |

## 4. What already exists for these ideas (branch `fresh/model-first`)

| Idea in the talk | State |
|---|---|
| Own context per object, the "company brain" | Cards: one per customer, port and ship. A card is shown only for its own email (`src/argo/fresh/cards.py`, built today). |
| Corrections go into the memory with their reason | The operator now always gives a reason (`sim-ext/operator_sim.py`). The correction is filed on a card. |
| Plain yes/no decisions | Two questions: "May we take this request?" and "Is this ship allowed?" (`src/argo/fresh/questions.py`). |
| A generic model as benchmark | Planned: the untrained model is tested first (plan, decision 3). |
| Steps: memory only, weights only, both | Runs R1 to R5 in the plan (section 6.5): cards only, cards with corrections, weights with replay, both, weights without replay. |
| A mistake is made once and then not again | Planned: the first email of an operator rule stays wrong, and the score is shown before and after (decision 10). |
| Replay | Planned: run R3 (with replay) against R5 (without). |
| All cases of the last 7 days in the prompt, older ones in an index | Not built this way. The cards hold notes, not raw cases. There is no raw 7-day buffer. |

None of these has run with a model yet.

## 5. Open, not decided

1. Is the main system "cards only", with the weights as a path we tried? Or both memories together, as the plan
   says now (run R4)?
2. A raw buffer of the last 7 days plus an index, or the cards as they are built?
3. Which generic benchmark: the untrained model without cards, with cards, or both?
4. More synthetic data or new variables: the talk leaned to "not now".
5. Anton was not in the talk and has not seen this.
