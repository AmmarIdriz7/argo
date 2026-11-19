# Project proposal: slide content

Project type: Prototype System (4 main slides, about 1 minute each).
Team: Paul Zeller, Anton [surname TBD].

Storyline in one sentence: picking the right ship for a cargo request depends on company knowledge that is partly written down and partly only in the operator's head, and it keeps changing; Argo learns it from the operator's corrections, either in its context or in its weights, without forgetting what still holds.

---

## Slide 0 (title)

**Argo: an assistant that learns which ship to send**
Context updates, fine-tuning and replay in a simulated shipping company

Paul Zeller, Anton [surname]
INFO 290T, Fall 2026, project proposal, 8 October

---

## Slide 1: Problem and users

**Title:** Every cargo request raises one question: which of our ships should take it?

**On the slide**

- Users: operators at shipping companies who rent out their ships cargo by cargo. Requests arrive by email, many per day.
- The right ship depends on the current fleet (where each ship is, when it is free, how much it carries) and on company knowledge: customer preferences, ports to avoid, house rules.
- Much of that knowledge is never written down, and it keeps changing: ships are bought and sold, ports close, priorities shift.
- A model trained once picks the wrong ship within weeks.

**Example (card on the right)**

> Request: "55,000 t of coal from South Africa to India, loading 1 to 10 November."
>
> | Ship | Free | Fits? | |
> |---|---|---|---|
> | Alster Bay | Durban, 28 Oct | 52,000 t, too small | ✗ |
> | Elbe Trader | Santos, 25 Oct | yes, but 2 weeks away | ✗ |
> | Nordic Crest | Maputo, 30 Oct | yes, 3 days away | ✓ |
>
> One week later: the operator overrules Nordic Crest. "This customer only takes ships under 15 years." That rule was never written down.

**Speaker notes (about 120 words)**

Our users are operators at shipping companies. Cargo requests come in by email, and for each one they decide which of their ships should take it. That decision needs the current state of the fleet: where every ship is, when it becomes free and how much it carries. In this example only one ship is free in time and big enough. But it also needs knowledge that sits in people's heads, like a customer who only accepts younger ships. And that knowledge changes all the time: the company buys ships, ports close because of unrest, new emission costs make some ships more attractive. A model trained once on last year's decisions will pick the wrong ship within weeks. We want one that learns from the operator's corrections.

---

## Slide 2: System design

**Title:** Argo suggests a ship, the operator corrects it, and Argo learns where it should

**Diagram (left two thirds; Paul and Anton's version, with these changes)**

```
                 ┌──────────────────────── ARGO ────────────────────────┐
 incoming  ──▶   │  small open-source model (LoRA, runs locally)        │ ──▶ suggested ship ──▶ operator accepts,
 email           │      ▲             ▲             ▲             ▲     │     + short reason      or picks another ship
                 │  fleet table   world news     company rules   name    │                         and says why
                 │  (where, when   (ports to     (customer       lexicon │                              │
                 │  free, size)    avoid)         preferences)            │                              │
                 └──────────────────────────────────────────────────────┘                               │
                        ▲ updated immediately                                                         │
 new information ───────┘  (fleet bought, ship sold, port closed)                                     │
                                                                                                       │
        correction with a clear reason  ──▶  written into company rules (same day)   ◀───────────────┤
        patterns across many corrections ──▶  weekly retraining of the weights + replay ◀──────────────┘
```

Changes to the current diagram:
1. Add a fourth source box "World news: ports to avoid".
2. Rename "Company docs: clauses, names" to "Company rules: customer preferences, policies".
3. Output box: "Suggested ship + reason" instead of "Suggest ship".
4. Operator box: "Accepts, or picks another ship and says why".
5. Split the green feedback line into two labeled arrows: "clear rule → company rules (same day)" and "patterns → weekly retraining + replay".

**What learns where (right third)**

| Feedback | What changes | When |
|---|---|---|
| New facts (fleet, news) | Fleet table, world news | Immediately |
| Correction with a clear rule ("no ships over 15 years for this customer") | Company rules in context | Same day |
| Patterns across many corrections (operator now favors fuel-efficient ships) | Model weights | Weekly, with replay of older decisions |

**Speaker notes (about 140 words)**

For every incoming email, Argo builds its own context: the relevant rows of the fleet table, current news about ports, the company rules that apply to this customer, and a lexicon for ship and port nicknames. A small open-source model, fine-tuned for this decision, then suggests a ship and gives its reason. The operator accepts or picks another ship and says why. That correction is the learning signal, and it can go to two places. If it states a clear rule, we write it into the company rules, and it applies from the next email on. If it is a pattern that only shows up across many corrections, like a growing preference for fuel-efficient ships, we retrain the model weekly. To keep retraining from overwriting decisions that are still right, every round replays a sample of older examples.

---

## Slide 3: Evaluation

**Title:** We simulate the company, so we know the right ship for every request

**Data (top band)**

- We generate a company: a fleet table that changes day by day, customers with hidden preferences, and a news feed.
- For each moment we generate cargo request emails. A scoring rule that knows all hidden preferences picks the correct ship.
- 6 simulated months of past requests for training, then an 8-week stream for the learning loop, with held-out test requests throughout.

Stream timeline: Week 1 port closed (unrest) | Week 3 company buys 8 ships | Week 5 emission costs: fuel-efficient ships now preferred on Europe routes | Week 6 port reopens | Week 7 customer blacklisted

**Comparison: each step adds one thing**

| Version | What it adds |
|---|---|
| Simple rule | Nearest free ship that fits, no AI |
| V1 Base model | Email plus fleet table, untouched model |
| V2 Fine-tuned | Same input, model fine-tuned on past decisions |
| V3 + Context | Relevant rules, news and lexicon added per email |
| V4a + Learning in context | Operator reasons become company rules |
| V4b + Learning in weights | Weekly retraining on corrections, with replay |
| V4c Full Argo | Both (ablation: V4b without replay) |
| Ceiling | Same model given all hidden rules |

**Improvement**
- Right ship (top-1 and top-3 accuracy)
- Lost earnings per day versus the best ship
- Requests needed to recover after each event

**Regressions**
- Hard mistakes: ship not free in time, avoided port, blacklisted customer (target: zero)
- Retention: fixed test requests from before each change, re-run after every update
- Unlearning: after the port reopens, does Argo stop avoiding it?
- Old fleet versus new fleet, reported separately

**Speaker notes (about 140 words)**

We have no access to real company data, so we simulate the company. That gives us something real data never would: for every request we know which ship was right, because our scoring rule knows all the hidden preferences. We train on six simulated months of past requests and then run an eight-week stream with events like a port closure, a fleet purchase, a new emission cost and a blacklisted customer. We compare versions that each add one step: an untouched base model, a fine-tuned one, added context, and then the two learning loops, in context or in the weights, and both. A simple rule, the nearest free ship that fits, shows whether the model adds anything at all. For regressions we re-run older test requests after every update, and we check that a temporary rule is dropped once the port reopens.

---

## Slide 4: Plan and feedback

**Title:** Minimum working prototype and our open question

**Minimum working prototype (by 11 December)**
- Simulated company: changing fleet table, news feed, hidden customer preferences, generated request emails with correct answers
- Argo: small fine-tuned model with per-email context, suggesting a ship and a reason
- Both learning loops (context and weights with replay) running through the 8-week stream
- Comparison of all versions with retention and unlearning tests

**Timeline**
- 5 Nov checkpoint: simulator and dataset ready, simple rule, V1 and V2 scored
- 1 to 3 Dec presentations: V3 and both learning loops, first results
- 11 Dec writeup: full comparison, ablations, error analysis

**Biggest implementation risk**
Our own scoring rule defines the right answer, so the task could end up too easy (the simple rule already wins) or only learnable by copying our rule. We counter this with preferences that appear only through operator corrections and change over time, and we tune difficulty against the simple rule before the checkpoint.

**Question for feedback**
How should the system decide whether a correction belongs in the context (fast, visible, easy to undo) or in the weights (picks up patterns, harder to inspect)? And how would you test that it chose correctly?

**Responsibilities**

| Person | Main responsibility |
|---|---|
| Paul Zeller | Simulated company, data generation, scoring rule, evaluation |
| Anton [surname] | Fine-tuning, weekly retraining with replay, local deployment |
| Both | Context building (fleet table, news, rules, lexicon); writeup |

**Speaker notes (about 110 words)**

By December we want the full loop on our simulated company: the data with correct answers, Argo suggesting ships, both learning loops running through the stream, and the comparison. By the checkpoint the simulator and the first versions should be scored. Our biggest risk is that we write the scoring rule ourselves. If the task is too easy, the simple rule already wins; if it is too artificial, the model just copies our rule. So we hide preferences that only show up through corrections, and we tune the difficulty early. Our question for you: when an operator corrects Argo, how should it decide whether to update its context or its weights?

---

## Appendix A: References

1. Parisi, G. I., Kemker, R., Part, J. L., Kanan, C., & Wermter, S. (2019). Continual lifelong learning with neural networks: A review. *Neural Networks*, 113, 54 to 71.
2. Ovadia, O., Brief, M., Mishaeli, M., & Elisha, O. (2024). Fine-tuning or retrieval? Comparing knowledge injection in LLMs. *EMNLP 2024*. arXiv:2312.05934.
3. Gao, G., Taymanov, A., Salinas, E., Mineiro, P., & Misra, D. (2024). Aligning LLM agents by learning latent preference from user edits. *NeurIPS 2024*. arXiv:2404.15269.
4. Biderman, D., et al. (2024). LoRA learns less and forgets less. *TMLR*. arXiv:2405.09673.
5. Lopez-Paz, D., & Ranzato, M. (2017). Gradient episodic memory for continual learning. *NeurIPS 2017*. arXiv:1706.08840.

## Appendix B: Course concepts in the project

| Course question | In Argo |
|---|---|
| Change | Port closed and reopened, fleet bought, emission costs, customer blacklisted |
| Evidence | Operator accepts or overrules a suggestion, with a reason |
| Location | Context (fleet table, news, rules) for facts and clear rules; weights for patterns |
| Retention | Replay of older decisions; fixed test requests from before each change |
| Evaluation | Version-by-version comparison, lost earnings, hard-mistake count, unlearning test |

## Appendix C: The simulated company

- About 15 ships at start, 8 more after week 3. Each has an ID, name, nickname, size, age, fuel use, position and the date and port where it becomes free.
- About 15 customers, some with hidden preferences (ship age, past problems with a ship).
- News feed with port closures and reopenings.
- Correct ship per request from a scoring rule: hard constraints first (free in time, fits, allowed port, allowed customer), then estimated earnings per day plus hidden preferences.
- Events modeled on real cases: fleet mergers (Star Bulk and Eagle Bulk 2024), EU emission costs for shipping phased in from 2024, ports avoided because of conflict (Red Sea since late 2023).

## Appendix D: Beyond the homework

The homework measured a frozen model. Here the system keeps learning in two places, its context and its weights, and we test both improvement and forgetting across a stream of changes.
