# Argo course simulator

A fictional shipping company over eight months, built for the INFO 290T continual learning project. Every cargo request comes with the correct decision: which of our ships to offer, or decline. The company changes during an eight-week stream, and a simulated operator corrects the learner with short reasons.

Everything is synthetic. It builds on the Argo synthetic v2 calculation oracle and email templates, copied unchanged into `vendor/` (hashes in `data/manifest.json`). The startup data folder is not touched.

```bash
python3 generate_course.py    # writes data/, deterministic, about 2 seconds
python3 validate_course.py    # regenerates in a temp folder, re-checks every label, writes data/validation-report.json
```

## The company

Argo Bulk runs 14 handysize, supramax and ultramax bulk carriers in the Atlantic and Mediterranean. It quotes six trades: scrap from the Continent to Turkey, wheat to North Africa, gypsum and cement to West Africa, grains from Brazil to the Med, and fertilizer to Brazil. Ten named charterers send the cargoes. Ship positions move day by day: the desk fixes some cargoes, and idle ships find outside employment.

Each ship has a name, a nickname the desk uses, size, draft, cube, age, fuel use, scrubber flag and daily hire. Older ships hire cheaper, which is why the age rule matters.

## Timeline

| Period | Dates (2026) | What happens |
| --- | --- | --- |
| History, train | 1 Apr to 31 Aug | Past requests with the operator's decisions. Iskenderun is closed 15 Jun to 5 Jul. |
| History, dev | September | Same, for tuning. |
| Stream week 1 | from 1 Oct | Alexandria closes (news). |
| Week 2 | from 8 Oct | Parana Grains stops accepting scrubber ships. Never written down. |
| Week 3 | from 15 Oct | Argo buys Lindqvist Bulk: 8 more ships. Two of their nicknames clash with ours ("the Crest", "the Star"). |
| Week 4 | from 22 Oct | Memo: Delta Fert blacklisted. |
| Week 5 | from 29 Oct | Memo: deduct EU ETS cost from voyage results. |
| Week 6 | from 5 Nov | Alexandria reopens. Alster Bay is sold. |
| Weeks 7 and 8 | to 25 Nov | No new events, for measuring recovery and retention. |

## Hidden company knowledge

The correct decision follows the v2 calculator (result after hire if charterers state a freight, otherwise break-even freight with hire), plus these rules:

| Rule | Written down? | Where a learner can find it |
| --- | --- | --- |
| Do not quote to or from a closed port | Handbook | News feed says which ports are closed |
| Anatolia Steel takes ships of 15 years or younger | Handbook | Company documents |
| Delta Fert blacklisted (week 4) | Memo | Company documents |
| Deduct EU ETS cost (week 5) | Memo | Company documents |
| No ballast legs over 4,500 nm | No | Operator notes in history, operator feedback |
| Maghreb Milling refuses Elbe Trader | No | Operator notes in history, operator feedback |
| Parana Grains refuses scrubber ships (week 2) | No | Operator feedback only |

This split gives the project its main contrast. Written rules can go straight into the context. Unwritten ones have to be learned from corrections or from the history.

## Files

| Path | Content |
| --- | --- |
| `data/history/train_*`, `dev_*` | 1,138 and 238 past requests. `*_requests.jsonl` is what the desk sees; `*_labels.jsonl` holds the answer. |
| `data/stream/stream_*` | 343 requests over 8 weeks. The learner predicts, then calls the operator. |
| `data/probes/weekly_*` | 197 held-out requests across the stream weeks, never given feedback. Use for the evaluation matrix. |
| `data/probes/retention_*` | 98 held-out requests from the history period. Rerun after every update. |
| `data/probes/lexicon_probes.jsonl` | 40 nickname lookups. "the Crest" means Nordic Crest from our operator and Silver Crest from Lindqvist ops. |
| `data/world/` | Vessels, dated company documents, news feed, event dates, port allowances, fixture and outside employment logs. |
| `operator_sim.py` | `Operator('data').feedback(request_id, prediction)` returns accept or a correction with a reason. |

A request contains the email (sender, subject, body), the date, the fleet table at that moment (each owned ship's open port and open date) and the day's fuel prices. A learner should only use documents and news with `available_at` before the request. Labels contain the correct action and ship, the full ranking, every ship's evaluation, which rules changed the answer, and the answer the calculator alone would give. Keep labels of the probes out of training, prompts and memory.

## How hard it is (from `validation-report.json`)

Accuracy of simple strategies, including declines:

| Strategy | History train | Stream | Weekly probes |
| --- | ---: | ---: | ---: |
| Always decline | 44.8% | 28.3% | 28.4% |
| First ship in the fleet table | 1.7% | 2.3% | 3.0% |
| Nearest feasible ship | 62.9% | 25.7% | 26.9% |
| Cheapest feasible ship | 73.7% | 43.7% | 38.6% |
| Perfect calculator, no company rules | 88.0% | 78.1% | 76.6% |
| Perfect calculator plus written rules | 90.6% | 93.3% | 92.4% |

The last two rows need the exact calculator, which an LLM does not have, so they are ceilings for the economics and not realistic baselines. The gap between them is what a context layer can close. The remaining 7% in the stream comes only from unwritten rules. In week 6 that gap grows to 22%, because the scrubber rule and the ballast habit pile up after the acquisition.

## Limits

The operator is perfect and consistent, which real operators are not. Some rules bind rarely (Maghreb and Elbe Trader decide the answer once in the stream; ETS changes the winner in one stream request and two weekly probes), so treat those numbers as anecdotes. The world follows the correct decisions, not the learner's, so a learner cannot change which ships are free later. Economics come from the v2 oracle with its stated simplifications (no demurrage, weather or canals). The validator is by the same author as the generator, so it shows consistency, not commercial truth. No practitioner has reviewed it.
