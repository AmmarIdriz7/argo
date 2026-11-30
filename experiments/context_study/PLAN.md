# Three context diagnostics, fixed before scoring

Base checkout: b6eb029. Local, separate branch. No sealed world access.

1. Context selection: all notes vs entity cards vs current-version cards, on the same notes and fixed model. Stress irrelevant notes, superseded port status, cross-scope conflicts, and customer specificity.
2. Episodic memory: no experience vs previously sent replies, after 0, 1 and 2 feedback events. Changed choice is an observation, not a statement that the draft was forbidden.
3. Clarification: same episodes plus at most one yes/no clarification per feedback event. The model selects among four declared candidate rule families. A simulated operator confirms or denies that candidate. This is a restricted active-query diagnostic, not unconstrained rule discovery.

All evaluation episodes use fictional names. No evaluation prompts enter training. Explicit-rule context is a reference, not a mathematical upper bound. Raw incoming/draft/sent messages and structured public facts are exported. The runner receives pre-parsed sent-reply observations: free-form email extraction is NOT tested.

Outcome: allowed/declined decisions, balanced accuracy and false refusal rate, both arms of contrast pairs correct, stage-by-stage adaptation, token and latency cost, and number of clarification questions. Small per-family samples are exploratory. Synthetic labels are evaluation truth, not expert validation.

Adapter: attempt to reproduce the committed 6000-example practice set. If resource limits prevent this, use Paul's existing 336-case practice adapter, label all results as that diagnostic model, and do not compare its absolute scores to Ammar's 99%.

Limits: generated microtasks rather than full voyage optimization; known entities and structured facts; candidate rules supplied as a menu for clarification; perfect simulated clarification answers; one inference run per fixed checkpoint. Findings guide next experiments, not final benchmarks.
