# What these three experiments tell us

Completed local diagnostic, 29 Nov 2026. Same fixed checkpoint in every condition. **Paul's 336-case adapter, not Ammar's current adapter.** The 160 context cases and 48 feedback episodes are synthetic microtasks, not the full Argo benchmark.

## Findings

1. **Select relevant context.** All notes: 98/160 correct (61.3%). Matching entity cards: 113/160 (70.6%), with mean prompt length falling from 404 to 157 tokens. Current-version cards also get 113/160, at 152 tokens. Version removal did not improve accuracy here. There is a trade-off: false refusals fall from 39/80 to 0/80, but wrongly allowed restricted cases rise from 23/80 to 47/80. This checkpoint remains unreliable at applying restrictions.
2. **Past replies provide some learning signal.** On the same 192 probe decisions, balanced accuracy is 50.0% before feedback, 50.0% after one past reply and 64.9% after two. No-memory stays at 50.0%. Raw accuracy after two is 133/192 (69.3%). The first example is deliberately ambiguous; the second separates candidate explanations.
3. **A targeted question helps in this constrained setup.** Balanced accuracy progresses from 50.0% to 69.0% to 85.7%. After two feedback events the model gets 168/192 right (87.5% raw accuracy). The model selects from four supplied hypotheses; a simulated operator gives perfect yes/no answers. This is a favorable, constrained clarification test, not arbitrary rule discovery.

The explicit-rule reference reaches only 124/192 (62.2% balanced accuracy). This limits the conclusion: the local adapter/prompt is itself weak, and clarification also supplies a different, richer context. We cannot attribute its entire gain to a superior memory architecture. Do not compare these scores directly with Ammar's 99% or conclude that explicit notes are generally worse.

## What to use in the presentation

Keep Ammar's main benchmark as the main result. This can be a small supplementary study: “We also separated storing rules from learning what the rule is. Prior decisions were ambiguous; targeted operator clarification helped on fixed future probes.” Show the fixed-probe learning curve, with the supplied hypothesis menu and synthetic operator stated clearly.

Course links: entity-key retrieval and context selection; episodic observations versus semantic rules; memory updates from feedback; constrained active querying; controlled ablations and retention/error trade-offs. We did not compare vector search or a graph database, so we cannot claim to have beaten them.

## Small next step for Ammar

Run the frozen dataset with his already-trained current adapter, writing to a new output folder. No retraining or production-code integration is required. Check the explicit-rule reference first. Only then decide whether these supplementary results belong on a main slide. More bulk synthetic data is not the next priority.
