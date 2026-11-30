# Three context experiments: local diagnostic results

**This is an exploratory synthetic microtask study, not the Argo stream benchmark.**
The model reads structured public ship facts and memory. It does not parse arbitrary email text or rank voyage profits. All variants use the same checkpoint and a 0.5 yes/no threshold. The sealed exam world was not read.

Model: `/private/tmp/argo-qwen-model`. Adapter: `../argo-repo/runs/paul-fresh-probe/train/adapter`. Fake: `False`.
Ammar’s original adapter weights were not available in Git. A local reproduction of his 6,000-case practice was stopped by the memory guard. This run therefore uses Paul’s earlier 336-case adapter. Do not compare these absolute scores with Ammar’s reported 99%.

## A. Context organization

160 cases: 80 yes/no contrast pairs covering irrelevant notes, superseded port closure, a reopened port plus a blocked customer, and customer-specific restrictions. Structured scope/version keys are given. No language-model extraction of those keys is tested.

| Context | Right | False refusals | Wrongly allowed restricted cases | Balanced accuracy | Mean prompt tokens | Mean scored-call seconds |
|---|---:|---:|---:|---:|---:|---:|
| all | 98/160 | 39/80 | 23/80 | 61.3% | 404 | 2.22 |
| cards | 113/160 | 0/80 | 47/80 | 70.6% | 157 | 0.88 |
| current | 113/160 | 0/80 | 47/80 | 70.6% | 152 | 0.85 |

A contrast pair counts as correct only when both the allowed and restricted request are correct.

| Context | Both arms correct |
|---|---:|
| all | 23/80 |
| cards | 33/80 |
| current | 33/80 |

## B and C. Experience and clarification

48 episodes, 12 per underlying rule family. Each episode has two prior operator replies and four later probe decisions, evaluated after zero, one and two feedback events. Probe answers never enter memory. The events include drafts and sent replies; the runner receives their structured rendering. Different sent choices are observations, not automatic prohibited-ship labels.

The clarification variant asks at most two yes/no questions per episode from a supplied menu of four candidate explanations (age, scrubber, customer block, port closure). Candidate selection uses model scores. The simulated operator answers that question only; the correct rule is not otherwise disclosed. This tests a constrained confirmation interface, not unrestricted rule induction.

| Variant | Feedback events seen | Right | False refusals | Wrongly allowed | Balanced accuracy | Mean tokens |
|---|---:|---:|---:|---:|---:|---:|
| none | 0 | 108/192 | 0/108 | 84/84 | 50.0% | 148 |
| none | 1 | 108/192 | 0/108 | 84/84 | 50.0% | 148 |
| none | 2 | 108/192 | 0/108 | 84/84 | 50.0% | 148 |
| episodes | 0 | 108/192 | 0/108 | 84/84 | 50.0% | 148 |
| episodes | 1 | 108/192 | 0/108 | 84/84 | 50.0% | 263 |
| episodes | 2 | 133/192 | 0/108 | 59/84 | 64.9% | 367 |
| clarify | 0 | 108/192 | 0/108 | 84/84 | 50.0% | 148 |
| clarify | 1 | 132/192 | 36/108 | 24/84 | 69.0% | 285 |
| clarify | 2 | 168/192 | 0/108 | 24/84 | 85.7% | 412 |
| explicit | 0 | 108/192 | 0/108 | 84/84 | 50.0% | 148 |
| explicit | 1 | 124/192 | 20/108 | 48/84 | 62.2% | 165 |
| explicit | 2 | 124/192 | 20/108 | 48/84 | 62.2% | 165 |

The same probe requests are scored at every stage, without probe feedback.

| Variant | Stage-0 errors fixed by stage 2 | Stage-0 correct answers broken by stage 2 |
|---|---:|---:|
| none | 0 | 0 |
| episodes | 25 | 0 |
| clarify | 60 | 0 |
| explicit | 36 | 20 |

`explicit` is the informed reference using an operator-stated rule; it is not a theoretical upper bound. The supplied candidate menu and perfect clarification answers make C a favorable diagnostic condition.

Clarification burden: 96 questions; 24 confirmed candidates.
Episodes with at least one confirmation: 24/48.

## Per-pattern checks

| Experiment / variant / stage / pattern | Right | n |
|---|---:|---:|
| A / all / -1 / distractors | 40 | 40 |
| A / all / -1 / intersection | 16 | 40 |
| A / all / -1 / other_customer | 20 | 40 |
| A / all / -1 / superseded | 22 | 40 |
| A / cards / -1 / distractors | 40 | 40 |
| A / cards / -1 / intersection | 20 | 40 |
| A / cards / -1 / other_customer | 33 | 40 |
| A / cards / -1 / superseded | 20 | 40 |
| A / current / -1 / distractors | 40 | 40 |
| A / current / -1 / intersection | 20 | 40 |
| A / current / -1 / other_customer | 33 | 40 |
| A / current / -1 / superseded | 20 | 40 |
| B-C / clarify / 0 / age | 24 | 48 |
| B-C / clarify / 0 / customer | 24 | 48 |
| B-C / clarify / 0 / port | 24 | 48 |
| B-C / clarify / 0 / scrubber | 36 | 48 |
| B-C / clarify / 1 / age | 24 | 48 |
| B-C / clarify / 1 / customer | 24 | 48 |
| B-C / clarify / 1 / port | 48 | 48 |
| B-C / clarify / 1 / scrubber | 36 | 48 |
| B-C / clarify / 2 / age | 36 | 48 |
| B-C / clarify / 2 / customer | 36 | 48 |
| B-C / clarify / 2 / port | 48 | 48 |
| B-C / clarify / 2 / scrubber | 48 | 48 |
| B-C / episodes / 0 / age | 24 | 48 |
| B-C / episodes / 0 / customer | 24 | 48 |
| B-C / episodes / 0 / port | 24 | 48 |
| B-C / episodes / 0 / scrubber | 36 | 48 |
| B-C / episodes / 1 / age | 24 | 48 |
| B-C / episodes / 1 / customer | 24 | 48 |
| B-C / episodes / 1 / port | 24 | 48 |
| B-C / episodes / 1 / scrubber | 36 | 48 |
| B-C / episodes / 2 / age | 24 | 48 |
| B-C / episodes / 2 / customer | 36 | 48 |
| B-C / episodes / 2 / port | 37 | 48 |
| B-C / episodes / 2 / scrubber | 36 | 48 |
| B-C / explicit / 0 / age | 24 | 48 |
| B-C / explicit / 0 / customer | 24 | 48 |
| B-C / explicit / 0 / port | 24 | 48 |
| B-C / explicit / 0 / scrubber | 36 | 48 |
| B-C / explicit / 1 / age | 25 | 48 |
| B-C / explicit / 1 / customer | 34 | 48 |
| B-C / explicit / 1 / port | 29 | 48 |
| B-C / explicit / 1 / scrubber | 36 | 48 |
| B-C / explicit / 2 / age | 25 | 48 |
| B-C / explicit / 2 / customer | 34 | 48 |
| B-C / explicit / 2 / port | 29 | 48 |
| B-C / explicit / 2 / scrubber | 36 | 48 |
| B-C / none / 0 / age | 24 | 48 |
| B-C / none / 0 / customer | 24 | 48 |
| B-C / none / 0 / port | 24 | 48 |
| B-C / none / 0 / scrubber | 36 | 48 |
| B-C / none / 1 / age | 24 | 48 |
| B-C / none / 1 / customer | 24 | 48 |
| B-C / none / 1 / port | 24 | 48 |
| B-C / none / 1 / scrubber | 36 | 48 |
| B-C / none / 2 / age | 24 | 48 |
| B-C / none / 2 / customer | 24 | 48 |
| B-C / none / 2 / port | 24 | 48 |
| B-C / none / 2 / scrubber | 36 | 48 |

## Interpretation limits

- One local checkpoint, one data seed; no statistical claim about all shipping tasks.
- Per-family episodes are few. Probe decisions within an episode are correlated.
- Rules and scopes in A are given; current-version selection is deterministic and requires correct metadata.
- B and C deliberately start with ambiguous evidence. A decision is not necessarily proof of a prohibition.
- All conditions are frozen before scoring. These cases are now development diagnostics, not a sealed final test.
- Identical prompts are cached. Seconds describe the original scored model call, not end-to-end production latency.
- This machine was under memory pressure. Timing is descriptive and hardware-specific.
- The explicit reference can fail because the local adapter or prompt is weak; check that before blaming retrieval.

Data and protocol: `experiments/context_study/{data.json,manifest.json,PLAN.md,provenance.json}`. Run evidence in this folder: `calls.jsonl`, `predictions.json`, `queries.json`, and `summary.json`.

![Context selection and adaptation](context-study.png)
