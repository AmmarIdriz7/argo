# Data strategy

> **Status 21 Nov.** This page is from 19 Nov, before Paul built the data. Most of it is replaced.
> - **Replaced:** our own generator, `configs/world.yaml`, the 30-ship fleet, the cached paraphrases in `configs/phrasings/`. Paul's simulator in `argo-sim/` gives the data now (14 ships, then 8 more in week 3, see `argo-sim/README.md`). We never edit `argo-sim/`. Our code reads it through `src/argo/sim/course.py`.
> - **Still true:** the data is pretend data. Expert calls are still planned (Paul, next week) to check it. The rules for real expert material (`data/expert/` is never committed) still hold.
> - **New:** `data/paraphrases.json` holds 80 new wordings of operator reasons, written by Claude, to test the router on sentences that are not Paul's templates.
> - What we found in Paul's data: `docs/FOR_PAUL.md`.
>
> Nothing below is deleted. It is the history of how we planned.

We need a world that is realistic enough to be interesting and controlled enough that we know the right answer. So the data is synthetic either way. What changes with expert input is how well the numbers and rules match reality.

## Three routes, one design

| Route | What Paul gets | What we do with it |
|---|---|---|
| **1. Expert data** | Anonymised examples: cargo requests, a position list, past assignments | Fit the generator to it: request mix, fleet shape, email wording. Never used as test labels, never committed. |
| **2. Expert interview** | 30 to 45 minutes with someone who assigns ships | Fill in `configs/world.yaml`. Pick the hidden rules and the second pattern. Have them judge 20 generated requests. |
| **3. Desk research** | Nothing | Use the assumptions below. Say so in the writeup. |

All three end in the same place: one config file, one generator. We start on route 3 today and upgrade when input arrives. Nothing waits for the expert.

## What an expert can change without touching code

Everything in `configs/world.yaml`:

- Fleet size and class mix, ship ages, fuel use, speeds
- Which ports, which regions, typical routes per commodity
- Requests per day, laycan lengths, quantity ranges, freight levels
- Prices: bunker fuel, carbon, port costs, daily ship cost
- The catalogue of customer requirements and preferences, and which are written down
- The events and their weeks
- How often operators give a clear reason, and how they phrase it

## Assumptions we start with

All to be checked with the expert. Each is a best guess from general knowledge of dry bulk shipping.

| Topic | Assumption |
|---|---|
| Business | The company carries cargo for customers voyage by voyage. One request needs one ship. |
| Fleet | 30 ships: 8 Handysize, 12 Supramax or Ultramax, 10 Panamax or Kamsarmax |
| Speed and fuel | 12 to 14 knots. 20 to 36 tonnes of fuel per day at sea depending on class and age. |
| Prices | Bunker fuel around 600 USD per tonne. Carbon around 70 USD per tonne of CO2 from week 5. About 3.1 t CO2 per tonne of fuel. |
| Loading window | Laycan of 5 to 10 days, starting 1 to 4 weeks after the request |
| Why a ship is wrong | Too small, too far, too deep for the port, no cranes where the port has none, too old for the customer |
| Customer requirements | Age limits of 15 or 20 years are common. Some customers refuse specific ships after an incident. |
| Unwritten knowledge | About half of customer rules are not in any document |
| Corrections | Operators give a usable reason about 80 % of the time when a rule is behind it |
| Volume | 12 to 20 requests per working day |

## Sources for desk research

To verify and cite before they go into the writeup.

- **Ports:** World Port Index (public port list with coordinates and depths), UN/LOCODE for identifiers
- **Distances:** the `searoute` Python package
- **Fleet and trade shape:** UNCTAD Review of Maritime Transport, BIMCO and Baltic Exchange public explainers on ship classes and routes
- **Emissions cost:** EU ETS for shipping, IMO carbon intensity rules
- **Email wording:** public examples of cargo orders and broker shorthand

Workstream A owns this research. A short `docs/domain-notes.md` with sources is part of task A1.

## Text generation

Emails and operator reasons are generated in two steps.

1. **Templates** with slots, written by us. Enough for M1.
2. **Paraphrases** produced once by an LLM, reviewed by a person, cached in the repo under `configs/phrasings/`. The simulator samples from the cache, so runs stay reproducible and need no API. About a fifth of the phrasings are held back and appear only in the stream.

The LLM use for paraphrasing goes into the AI-use log and the writeup.

## How we know the data is good enough

| Check | How |
|---|---|
| The task is not trivial and not impossible | Validity checks in [EXPERIMENT_DESIGN.md](EXPERIMENT_DESIGN.md), section 9 |
| Labels are unambiguous | Margin filter in the oracle, share of dropped requests reported |
| Nothing leaks the answer | Classifier on public features does no better than the public oracle. Candidate order is random. |
| It looks like the real thing | Expert reads 20 requests with candidates and picks a ship. We report agreement with the oracle, and where they disagree, why. |
| It can be rebuilt | Same config and seed give the same bytes. A test checks it. |
| It is documented | A short datasheet: what is in it, how it was made, what it should not be used for |

The expert agreement number is the strongest single piece of evidence that the simulator is worth trusting. If we get only one thing from an expert, this is it.

## Handling real material

- Expert files go in `data/expert/`, which git ignores. They are never committed and never pasted into a hosted model without the expert's permission.
- Ask before recording an interview. Notes are fine without a recording.
- Company, ship and customer names from real material are replaced before anything derived from them enters the repo.
- The writeup thanks the expert by name only if they agree.
