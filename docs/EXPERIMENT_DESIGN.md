# Experiment design

This is the spec. If code and this document disagree, one of them is wrong: fix it in a PR and say which.

Numbers marked **(assumption)** come from desk knowledge, not from an expert. They live in `configs/world.yaml` so that expert input changes a config, not code. See [DATA_STRATEGY.md](DATA_STRATEGY.md).

## 1. The task

**Input:** one cargo request (an email), a list of candidate ships with their current position and free date, and whatever the system remembers.

**Output:** a ranking of the candidates, best first, plus a short reason. `DECLINE` is always a legal answer and is the right one when no ship should go.

**Feedback:** the operator accepts the top pick or overrules it with another ship and, usually, a reason.

A system is right when its top pick is the ship the oracle picks.

## 2. The question we answer

> When an operator corrects the assistant, should that correction live in the context or in the weights, and how do we know the system chose well?

We split what the company knows into three kinds and build the simulator so that every correction carries a hidden label saying which kind caused it.

| Kind | What it is | Example | Where it should go |
|---|---|---|---|
| **Fact** | Discrete, announced, has a start and often an end | Port closed. 8 ships bought. | Context, immediately |
| **Rule** | Can be said in one sentence, usually by the operator | "This customer only takes ships under 15 years." | Context, same day |
| **Pattern** | A shift in trade-offs nobody states as a rule | Emission costs make fuel-efficient ships win more often | Weights, weekly, with replay |

### Hypotheses

- **H1.** Facts in context beat facts in weights at once. V3 recovers from an announced event within a few requests. V2 never does.
- **H2.** Rules stated in corrections are learned within a handful of requests by the context loop (V4a) and take at least one retraining cycle in the weight loop (V4b).
- **H3.** Patterns go the other way. After one or two retrainings V4b beats V4a on the emission-cost shift, because a one-line rule cannot express a trade-off.
- **H4.** Replay keeps old knowledge (V4b with replay retains more than without). But replaying corrections whose knowledge has expired slows unlearning after the port reopens.
- **H5.** Routing each correction by kind (V4c) is at least as good as the better single loop on every event, and close to a router that knows the hidden labels.

Each hypothesis maps to one figure in section 10. A hypothesis that fails is a finding, not a problem.

## 3. The simulated company

One dry bulk shipping company that carries cargo for customers voyage by voyage.

**Ports.** About 40 real ports with coordinates, region, draft limit and whether they have shore cranes. Sea distances from the `searoute` package, cached.

**Ships.** 30 at the start **(assumption)**, plus 8 bought in week 3.

| Class | Capacity (dwt) | Count at start | Fuel at sea **(assumption)** |
|---|---|---|---|
| Handysize | 28,000 to 40,000 | 8 | 20 to 24 t/day |
| Supramax and Ultramax | 50,000 to 65,000 | 12 | 24 to 30 t/day |
| Panamax and Kamsarmax | 70,000 to 85,000 | 10 | 28 to 36 t/day |

Each ship has a name, nicknames, build year, own cranes or not, speed, fuel use, draft and flag.

**Customers.** About 15, each with a name, nicknames and a set of hidden requirements and preferences.

**Requests.** Commodity, quantity, load port, discharge port, laycan (the loading window), freight rate. Rendered as an email in broker shorthand: `55k coal RBCT/Mundra 1-10 Nov pls offer`. Wording comes from templates plus cached LLM paraphrases. Some phrasings are held back for the stream only.

**Candidates.** Each request comes with up to 10 candidate ships. The list is built from public information only (ships that could plausibly make it, plus one or two that clearly cannot), in random order. It must not hint at the answer. Section 9 has the check.

## 4. The oracle

The oracle knows everything, including what is hidden. It decides in two steps.

**Hard constraints.** A candidate is infeasible if it is too small, cannot reach the load port before the laycan ends, exceeds a port's draft, lacks cranes where needed, would load or discharge at a closed port, or breaks a customer requirement. A request from a blacklisted customer has no feasible ship.

**Value.** For each feasible ship:

```
value = freight revenue
      - fuel cost            (ballast + laden days) x fuel per day x bunker price
      - carbon cost          fuel burned x 3.1 t CO2 x carbon price      (zero until week 5)
      - port costs
      - time cost            total days x daily cost of that ship class
      - soft penalties       hidden preferences, in USD
value(DECLINE) = 0
```

The correct answer is the highest value. All prices and penalties are config **(assumption)**.

**Clear labels only.** The generator drops requests where the best and second-best are closer than a minimum margin, and reports how many it dropped. This keeps "right ship" unambiguous.

**Counterfactual labels.** For every stream request the oracle also stores the best answer *had each event not happened*. A request is **affected** by an event when the two answers differ. Recovery is measured on affected requests only.

## 5. Timeline

Six months of history (26 weeks), then an eight-week stream.

In the history, about half of the customer rules are written in a handbook and half are unwritten. V2 can only learn the unwritten ones from the logged decisions.

| Week | What happens | Kind | How a system can find out | Loop that should win |
|---|---|---|---|---|
| 1 | A port closes | Fact | News item | Context |
| 2 | A customer starts requiring ships under 15 years | Rule | Only through corrections, reason usually clear | Context |
| 3 | Company buys 8 ships | Fact | Fleet table, new names and nicknames | Context |
| 4 | Second pattern, to be picked with expert input | Pattern | Only through corrections, reasons vague | Weights |
| 5 | Emission costs start to favor fuel-efficient ships | Pattern | News states the carbon price, not what it does to choices | Weights |
| 6 | The port reopens | Fact | News item | Context, tests unlearning |
| 7 | A customer is blacklisted | Rule | Only through corrections, reason clear | Context |
| 8 | Nothing new | | | Shows the steady state |

Weeks 1, 3, 5, 6 and 7 are the events from the proposal. Weeks 2 and 4 are the "preferences that appear only through corrections" we promised as the answer to our biggest risk. Each kind appears at least twice, so no result rests on a single event.

**Port closure, precisely.** While a port is closed, a request that loads or discharges there must be declined, and ships waiting there are not available. After it reopens both go back to normal.

## 6. The operator

After every stream decision the simulated operator responds.

- **Accept** if the top pick is the oracle's pick.
- **Overrule** otherwise, naming the oracle's pick and giving a reason.

The reason depends on what caused the gap. For a rule, it states the rule clearly with probability 0.8 **(assumption)** and is vague otherwise ("not this one for them"). For a pattern, it is always partial ("burns too much", "rather the newer one"). Wording is paraphrased so that a regex cannot parse it.

**The operator always has the last word.** The ship that actually goes is the oracle's pick, whatever the system suggested. So the fleet evolves the same way for every system, and every system answers the same requests. This is what makes the versions comparable.

## 7. Systems

All systems see the request and the candidates with their live position and free date. They differ in what else is in the prompt, which weights they use and what they learn from feedback.

| System | Prompt adds | Weights | Learns from corrections |
|---|---|---|---|
| Random | | none | no |
| Simple rule | | none: nearest free ship that fits | no |
| Public oracle | | none: the value formula with public information only | no |
| V1 base | | base model | no |
| V2 fine-tuned | | LoRA trained on the history | no |
| V3 + context | handbook rules, current news, lexicon | LoRA trained on the history | no, but facts update at once |
| V4a context loop | V3 + rules learned from corrections | as V3 | rules into context the same day |
| V4b weight loop | as V3 | retrained every week with replay | weights, weekly |
| V4c full Argo | V3 + rules the router sent to context | retrained weekly on what the router sent to weights | both |

The **public oracle** is not a competitor. It shows how far public information alone can get, so the gap to 100 % is the headroom that hidden knowledge and events create.

Architecture: every model-based system is `prompt builder (context) -> Prompt -> Ranker (model)`. The ranker scores each option label by log-probability, so top-1 and top-3 need no parsing of free text.

V3 and later use an adapter trained on history rendered in the context prompt format, with the handbook and news as they were at the time. V2's adapter is trained on the bare format. Same data, same steps.

## 8. Protocol

**Test, then train.** For each stream request: the system decides, we score it, then the operator's feedback is revealed. Nothing is scored after it was learned from.

**Order within a day.** `begin_day` (fleet table and news), then requests one by one, then `end_day` (context consolidation). `end_week` after Friday (retraining).

**Probes.** At each week boundary we freeze a set of probe scenarios drawn from that week. At every later checkpoint we re-date them to the present, ask the oracle for the answer under current knowledge, and score every system without feedback. Probes split into *still valid* (answer unchanged: retention) and *should change* (answer changed: update).

**Sizes.**

| Tier | History | Stream | Probes per week | Seeds | Use |
|---|---|---|---|---|---|
| smoke | 2 weeks x 50 | 2 weeks x 20 | 10 | 1 | CI and daily integration, minutes, no real model needed |
| dev | 26 weeks x 60 | 8 weeks x 60 | 50 | 1 | Deck results |
| full | 26 weeks x 100 | 8 weeks x 100 | 100 | 3 | Writeup results, bootstrap intervals |

Whether `full` is affordable depends on measured speed on our laptops (task D0). If not, we report `dev` with 3 seeds.

## 9. Metrics

**Improvement**

- **Top-1 accuracy.** Share of stream requests where the top pick is the oracle's. Reported per week and overall.
- **Top-3 accuracy.** Oracle's pick is in the first three.
- **Lost earnings (regret).** `value(oracle pick) - value(system pick)`, in USD, mean per request. An infeasible pick counts as the value of DECLINE minus a fixed penalty.
- **Requests to recover.** For each event: the number of *affected* requests the system sees before its rolling accuracy on affected requests (window of 10) reaches 80 % of its accuracy in the two weeks before the event.

**Regressions**

- **Hard mistakes per 100 requests.** Top pick is too small, misses the laycan, breaks draft or crane limits, uses a closed port, or serves a blacklisted customer. Broken customer requirements are counted separately.
- **Retention.** Accuracy on *still valid* probes from each earlier week, measured after every update. Summarised as backward transfer: mean change between right after a probe set's week and the end of the stream.
- **Unlearning.** After the port reopens: share of requests touching that port where the system still declines or still avoids ships waiting there, by days since reopening.

**Router (V4c only)**

- **Placement accuracy.** Router's choice against the hidden kind of the knowledge behind each correction.
- **Rule extraction accuracy.** Extracted rule against the canonical statement of the knowledge item (entity and constraint both right).
- **Outcome.** Router against all-to-context, all-to-weights and a router that reads the hidden labels.

**Validity checks, run before any model result is trusted**

| Check | Target |
|---|---|
| Random baseline | Close to 1 / (candidates + 1) |
| Simple rule | 35 to 45 % top-1 |
| Public oracle | 55 to 65 % top-1 on history, dropping after each event |
| Classifier on public features only (answer leakage test) | No better than the public oracle |
| Share of stream requests affected by each event | At least 30 affected requests per event in `dev` |
| Requests dropped by the margin filter | Under 20 % |

If the simple rule or the public oracle land far outside the targets, the world config is retuned before anything else runs.

## 10. Figures and tables we are building toward

| | Shows | Tests |
|---|---|---|
| **F1** | Top-1 accuracy per week for every system, events marked | The headline |
| **F2** | Recovery curves per event: accuracy on affected requests against number seen | H1, H2, H3 |
| **F3** | Hard mistakes per 100 requests, by system and type | Regressions |
| **F4** | Retention heat map: probe week against checkpoint, V4b with and without replay | H4 |
| **F5** | Over-avoidance of the reopened port by days since reopening | H4, unlearning |
| **F6** | Router: placement accuracy, and outcome against the three alternatives | H5 |
| **T1** | One row per system: top-1, top-3, lost earnings, hard mistakes, mean requests to recover, backward transfer | Everything |

## 11. Ablations

1. **Replay.** V4b with no replay, and with replay ratios 0.25, 0.5, 1.0 of new data.
2. **Stale replay.** Replay buffer with and without dropping corrections whose knowledge has expired.
3. **Router.** All to context, all to weights, heuristic router, hidden-label router.
4. **Rule expiry.** V4a with and without superseding and expiring rules.
5. **Context budget.** Accuracy against the number of rules allowed in the prompt.
6. **Reason quality.** Probability of a clear reason at 0.5, 0.8 and 1.0.

Ablations 1 and 3 are required for the writeup. The rest are in order of value.

## 12. The router

For each correction the router chooses one of three things.

1. **To context, now.** The reason names an entity we know (customer, ship, port) and a constraint, and a small extraction prompt turns it into a rule with a subject, a condition, a start date and the correction it came from.
2. **To the weight buffer.** The reason is vague or missing. The correction is stored as a training example for the next weekly retraining.
3. **Both.** The reason is clear but the same subject has been corrected several times in ways one rule does not explain.

Rules in context are retrieved per request by entity match (this customer, these ports, these candidates), newest first, within a fixed budget. A new rule on the same subject and condition supersedes the old one. News that reverses earlier news expires it.

**Stretch: consolidation.** Rules that have sat unchanged in context for several weeks are added to the training set at the next retraining and may then leave the prompt. Fast store first, slow store later, as in the complementary learning systems view from Parisi et al.

## 13. What we do not claim

- The operator is simulated. Real operators are slower, less consistent and give worse reasons.
- We wrote the oracle. The validity checks show the task is not solved by public information, but it is still our world.
- One company, one fleet type, eight weeks.
