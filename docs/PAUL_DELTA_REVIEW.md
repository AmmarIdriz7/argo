# Delta case review (look world ext-1)

Reviewed 26 Nov 2026 from `results/delta_look.jsonl`, the calculator run's operator replies, and the dated public material. These are **14 selected cases**, two from each observed rule family. They are diagnostic examples, not a random sample or an independent test. The hidden label supplies the correct answer and cause for this review; it must never enter the agent's prompt.

| Case | Calculator | Correct | Decisive reason | Where the agent could learn it | Operator reply |
| --- | --- | --- | --- | --- | --- |
| REQ-01479 | Wilhelmsburg | Kehrwieder | Wilhelmsburg is too old for Anatolia Steel | Handbook, available before the email | “Anatolia Steel only takes ships of 15 years or younger, Wilhelmsburg is from 2008. KW instead.” |
| REQ-01482 | Wilhelmsburg | Decline | The only estimated ship is too old for Anatolia Steel | Handbook | “Nothing we have fits this customer or this voyage. Decline.” |
| REQ-01526 | Harvestehude | Decline | Its 5,629 nm ballast leg exceeds the desk's 4,500 nm habit | History notes hint at a limit; the exact value is inferred from examples | “Nothing we have fits this customer or this voyage. Decline.” |
| REQ-01722 | Altona Spirit | Elbe Breeze | Altona Spirit's 4,649 nm ballast leg exceeds the habit | History notes and later corrections | “the Spirit is too far away, we do not ballast that long. Take Elbe Breeze.” |
| REQ-01531 | Hanse Pioneer | Decline | Alexandria is closed | Dated news, 2 Oct | “Not this one, a port on this voyage is closed right now. We are not quoting there.” |
| REQ-01536 | Elbe Trader | Decline | Alexandria is closed | Dated news, 2 Oct | Same closed-port correction |
| REQ-01546 | Elbe Trader | Moorburg | Maghreb Milling refuses Elbe Trader after cargo claims | History/dev operator note, then stream correction | “Not the Trader for Maghreb Milling, they had cargo claims with her. Moor.” |
| REQ-01558 | Elbe Trader | Moorburg | Same named-ship refusal | History/dev note and prior stream correction | Same cargo-claims correction |
| REQ-01609 | Altona Spirit | Decline | Parana Grains refuses scrubber ships | No stated rule at this point; the first correction revealing a possible pattern comes later | “Nothing we have fits this customer or this voyage. Decline.” |
| REQ-01616 | Norrland Star | Vasa Trader | Parana refuses scrubber ships | This is the first informative contrast: rejected ship has a scrubber, replacement does not. The rule is still ambiguous after one example. | “No. Take Vasa Trader.” |
| REQ-01685 | Wilhelmsburg | Decline | Delta Fert is blocked | Dated memo, 22 Oct | “We do not work with Delta Fert anymore, see the memo. Decline.” |
| REQ-01689 | Wilhelmsburg | Decline | Same blacklist | Memo and prior stream correction | Same blacklist correction |
| REQ-01801 | Norrland Star | Elbe Trader | ETS deduction reverses the money ranking | Dated memo, 29 Oct; calculation is required | “Elbe Trader is about USD 1,037 better on the voyage result once you count ETS. Go with Elbe Trader.” |
| REQ-01975 | Norrland Star | Elbe Trader | ETS deduction reverses the money ranking | Memo and earlier correction | “the Trader is about USD 10,314 better on the voyage result once you count ETS. Go with the Trader.” |

## Findings

1. **Written rule missed:** age, closure, blacklist and ETS examples were knowable before the email. The model copying the money rank is an application failure. ETS also needs usable cost inputs, not just retrieval.
2. **Feedback can be weaker than the label:** a generic decline does not explain the age or ballast cause. `REQ-01616` supports several hypotheses after one correction; “no scrubbers” becomes credible only with repeated contrasts. Do not give the agent the hidden reason as if the operator said it.
3. **Temporal availability matters:** the Parana rule should not be credited before enough corrections arrive. The 22 Oct blacklist should not be used on earlier Delta Fert emails. The Alexandria note must expire when the port reopens.
4. **The score needs two denominators:** delta accuracy measures recovered calculator errors; safe accuracy measures damage to cases the calculator already got right. Report both by rule and by time since first informative feedback.

## Candidate hand notes for a diagnostic test

The operational YAML is `configs/notes/look_paul_review.yaml`. It uses only public documents and feedback. Its Parana note starts *after* the first informative correction; the wording remains a hypothesis because the operator never states the rule. The ballast threshold is also an inferred hypothesis. The fixed-notebook run should be described as a diagnostic, not as autonomous learning.
