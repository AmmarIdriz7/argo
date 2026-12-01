## What each run shows (written by hand after the numbers came in)

**Run A.** When the operator speaks plainly and the model picks the card, the notes still work: 98.3% on the exam
world (288/293, every sentence on the right card). On the look world one sentence of seven went on the wrong card:
in week 1, "Alexandria is closed, we do not quote there." went on the customer card of Cerrado Agro (P(yes) 0.974)
instead of the port card (0.966) (`runs/ablation-r2file-ext1-1/filing.jsonl`, REQ-01531). Argo then refused
Cerrado Agro emails: all 16 emails that R2-file answered "no ship" and R2 did not are Cerrado Agro emails. That
one note cost 15 safe emails and 17 more corrections (93.5% against 98.8%). So filing by the model is mostly right,
but one wrong card is expensive, and the wrong note was still on the card after week 8 (`cards/week08/customer/cerrado-agro.txt`).

**Run B.** With no old cases of the run, only practice cases with question 1 balanced, the weights did as well as
with full replay: 295/322 = 91.6% against R3's 90.1% and R5's 74.2%; 8 safe emails broken against 6 and 43; the
old rules 29 of 29. Question 1 never fell to "no" (24 of 24 "yes" in week 8, R5: 0 of 24). So what protected R3
was not the old cases but the practice cases with the "yes first" rule. This run cannot say whether it is the
balance or the practice of reading notes: the practice cases carry both. R5b also trained in 6 weeks, R3 in 4
(a week with no trained card starts no training), so the two are not trained the same number of times.
