# Tuesday 24 Nov: 3 slides for the studio critique

Deck: https://claude.ai/artifact/79itsVXW7r5WGXXGhs1gu7 (private until shared from its Share menu). Rebuilt 22 Nov in plain words, in the proposal's design, and tied to the syllabus topics (distribution shift, memory types, forgetting, replay). About 2.5 minutes to say.

The story in one line: **an AI assistant has to keep learning after deployment; we test whether a correction should go into a notebook it reads (context memory) or into its weights (retraining), and what that costs in forgetting.**

Questions on slide 3 (the full list stays in `docs/tuesday/questions.md`): 1) the notebook + simple code is our best result, is that learning? 2) should we try a bigger model so it reads its notebook? (questions.md Q5) 3) one effect did not repeat, main result or side note? The prediction question (questions.md Q2) moved to the speaker notes.

## Slide 1. What this is about

```
SAY (about 40 seconds):
“Our project is about an AI assistant that has to keep learning after it is deployed. The setting is a shipping company. Cargo requests arrive by email, Argo suggests which ship to send, and a person accepts or corrects it. The problem: the world keeps changing. Ports close, customers add rules, the company buys ships. So a model trained once is soon wrong. Our question is the one from this course: when a person corrects the system, where should that lesson go? Into a notebook the model reads with every email, which is context memory. Or into the model’s weights, by retraining every week, which is parameter memory, with the risk of forgetting. That ties to distribution shift, memory types, forgetting and replay.”

The example correction is real from our simulated data (REQ-01539, 7 Oct). The pills are course topics from the syllabus: distribution shift (Sep 8 to 10), replay (Sep 15), memory types and context (Sep 29 to Oct 1).
```

## Slide 2. How we test it

```
SAY (about 40 seconds):
“To know if Argo picks the right ship, we simulate the whole company, so for every email we know the correct answer. The model learns from six months of past emails. Then come eight test weeks where the world changes: a port closes, a customer has a rule nobody wrote down, new ships arrive, a customer is blocked, a carbon cost starts, the port reopens. We compare five versions: a calculator that just takes the most profitable ship, which is the bar to beat; a model trained once; the model plus a notebook; the model retrained every week; and both together. We measure right answers overall, right answers just after each change, and whether old skills are forgotten. All of it is built and has run, in two separate test worlds, and we wrote our predictions down before we saw the results.”

IF ASKED:
- Data: our extension of Paul’s generator (sim-ext), worlds ext-1 and ext-seed2 (docs/DATA_EXT.md). History: 1,138 training + 238 dev emails, Apr to Sep (ext-1). Stream: 331 emails (ext-1), 308 (ext-seed2). Change tests: 600 emails per world (6 changes x 50 where the change decides the answer + 50 controls).
- Model: Qwen2.5 3B, 4-bit, LoRA, MLX on a 16 GB Mac.
- Internal names: calculator = B3, trained once = V2, + notebook = V4a, weekly retraining = V4b (replay / no replay), both = V4c. Ceiling with the written rules (B4) = 87.0%.
- Predictions: docs/writeup/PREDICTIONS_EXT.md, commit 666a7ad.
```

## Slide 3. What we found so far

```
SAY (about 50 seconds):
“Three findings, one per part of our question. First, the notebook. When simple code applies what is in the notebook, Argo gets 16 more ships right out of 100 just after something changed, and 13 in our second test world. So the notebook collects the right lessons. Second, the model reading the notebook. Our small model follows a note only about half the time. That is why no version beats the plain calculator yet. Third, the weights. Retraining every week without replaying old emails cost 6 right answers per 100 in one world, all in one bad week. In the second world it did not happen, so we call it one event, not a proven effect. Next we check forgetting every week and talk to shipping experts. Our three questions for you are on the right.”

IF ASKED (95% paired bootstrap ranges unless noted):
1. Change tests (600 emails per world), notebook applied as a code filter (V4a-filter-r) vs calculator: ext-1 +15.8 (12.0 to 19.7), ext-seed2 +12.8 (9.0 to 16.7). We built the filter after the first results, so it is an extra, not a planned version. Normal email stream: +11.5 in world 1 (6.3 to 16.6, n=331), +3.9 in world 2 (−0.6 to 8.4), not clear.
2. Obey test: the notebook model follows a made-up note that changes the answer in 40 of 78 cases (51.3%, Wilson 40.4 to 62.1); goal was 80%. It follows closed-port notes (20 of 26) but never “customer blocked” (0 of 13). Also: with the ship list shuffled the trained model still finds the most profitable ship 90% of the time, so it reads the numbers but only copies the calculator (V2-r vs calculator −0.3, range −1.5 to 0.6). Calculator 69.8%, ceiling with written rules 87.0% (ext-1 stream).
3. Replay vs no replay: ext-1 +6.3 (3.3 to 9.7, n=331), all in week 6 (no replay right on 6 of 36). ext-seed2 +0.6 (−1.3 to 2.3, n=308), no bad week.
Also: 21 of 23 number predictions and 39 of 48 change-test cells were inside their range, but only 15 of 34 “clear / not clear” verdicts were right. Full report docs/STATUS_EXT.md.
```
