# Professor feedback, Tue 24 Nov 2026 (studio critique)

**Frozen record. Do not edit.** If we disagree with a point later, we say so in the plan, not here.

- When: Tue 24 Nov 2026, 9:35 to 9:49 am Berkeley time, project studio.
- Who: the professor and our team. Anton presented the results slide, Ammar answered the training questions.
- What we showed: the 3 slides in `docs/tuesday/slides.md`. The untrained model gets 21 of 100 right, the trained model 60, the calculator also 60, notebook and weekly retraining add nothing, the limit is 87.
- Source: Wispr Flow recording "Improving AI Shipping Recommendations". Full transcript: `docs/tuesday/professor-transcript.md`. The quotes below are from the automatic transcript, so small word errors are possible.
- The plan that acts on this page: `docs/plans/delta-plan.md`.

## Her message in one sentence

Put all of our work into the **delta**, the emails where the calculator picks the wrong ship. Keep a clean test set, look at the delta by hand, give the notebook the rules, train on the delta, make the data harder, and explain in the paper what makes the delta hard.

## Her points, one by one

| # | What she said (short quote) | What it means for us |
|---|---|---|
| F1 | "separate out your dataset into a training and a test dataset so that you can, without, you know, messing up the actual eval, start to look into the data" (she said it twice) | We need data we may look at freely, and a test we never look at. Today we look at the same test weeks we report. |
| F2 | "start looking into those cases where the calculator is missing and see what can you do to get those cases" | Make a list of the calculator's misses and study it. |
| F3 | "Start to look even manually into the data that's in the delta and see what are the set of rules that, at the very basic level, you could put into the notebook and see if that makes it any better. [...] if you do, then you have a direction to go into." | First test: rules written by hand, put into the notebook. If the score goes up, that is our direction. |
| F4 | "at the very least, your notebook should be taking notes on those ones that are the difference and understanding the rules. So you have to figure out how to give it the rules so that it can take note of them and learn them." | The notebook must collect notes on the delta cases. How we give the rules to the model is the open design question. |
| F5 | "How would it know that it's hit one of the things that the calculator misses?" Our answer: the operator overrules the suggestion. | An overrule is the signal that marks a delta case at run time. |
| F6 | "How did you do the training? Did you do any labeling of the data? Was it supervised?" Then: "it seems like the cheapest ship is not the best one in that delta space, right?" | Our answer was vague. We must explain the training clearly (see "Her questions" below). Training that rewards the cheapest ship cannot learn the delta. |
| F7 | "You might even train your model just on the delta because you're really trying to teach it the things that the calculator gets wrong." | Try training only (or mostly) on delta examples. |
| F8 | "create a loop to make the data harder [...] take those examples, learn from them, and then have your data generator generate more and more of them to make the delta even bigger and bigger." | A data loop: find delta examples, let the generator make more like them, so the delta grows. |
| F9 | "both on the training and the notebook, I would put all of my focus on that delta space." | Training and notebook both aim at the delta. Nothing else. |
| F10 | "at the very least, you should be able to explain in your final write-up what is in that, what makes those examples [...] hard. Maybe you do some clustering of it, maybe you do some analytics on it to explain why it's hard. And then is there any sign that you managed to get either through model training or through the memory improvement" | The paper needs (a) an analysis of the delta, for example clusters, and (b) any sign of a gain on it, from training or from the notebook. |
| F11 | "you are in the right direction. This is very common, actually, with synthetic data [...] You're already seeing a delta, which is good." | Our setup is fine. A calculator as good as the model is a known situation with synthetic data. |
| F12 | A company (name heard as "CanaryStack", not sure) runs "the self-improvement loop over the whole thing, data harness model" and "showed significant improvements on 4 of the benchmarks". "you might want to look into what they're doing." | Read about it. The name may be wrong in the transcript: ask her for the link. |

## Her questions to us (we must answer them clearly in the talk and the paper)

| Question | What we said | Clear answer for next time (from the repo) |
|---|---|---|
| Did you generate the 1,400 emails yourselves? | Yes, from about 10 real example emails. | Same. 1,376 past emails in world ext-1 (`docs/DATA_EXT.md`). |
| How did the expert help? | Explained the email format and abbreviations, and how a ship is chosen (cost, closed ports, customer rules). | Same. |
| Did you fine-tune an existing model? | Qwen 3B on the laptop, a 7B in the cloud. | Qwen2.5 3B Instruct, 4-bit, LoRA on the laptop. One 7B try on free Colab was not better (68.9 vs 71.0 on 100 dev emails, `README.md`). |
| Is the notebook a generic model with a memory harness? | Yes, the context window. | Same. |
| What is weekly retraining? | Notes that became fixed facts or habits move from context to weights every week, with replay of old data. | Same. |
| How did you train? Labels? Supervised? | "not very sophisticatedly done", the model copies the calculator. | Supervised fine-tuning with LoRA. Input: the email, the ship table and (in some tries) notebook notes. Target: the right answer from the simulator's label file (a ship row, or "no ship"). 81% of the training answers are the top-money ship, so copying it is the cheapest way to score (`docs/plans/overnight-obey-fix.md`). |
| How does the system know it hit a case the calculator misses? | The operator overrules the suggestion or updates a preference. | Same. |

## Logistics from the same meeting

- She sends a sign-up spreadsheet for the talk today (24 Nov). We want **Tuesday 1 Dec**, not Thursday 3 Dec.

## Team meeting right after (24 Nov, 9:54 to 10:04 am, internal)

Recorded as "Demo and Feedback Planning". Only the points that touch the work:

- Before the next session, everyone talks with Claude on their own to understand the model, and looks for parts that are right but not understood, or where Claude made things too easy.
- Everyone sends their feedback on the agent to the group by **Wednesday 25 Nov, night**, so one more run can happen before the first working session.
- Working sessions: **Fri 27 Nov, 10:30 to 12:00** and **Mon 30 Nov, 9:00 to 12:00**.
- Focus on higher accuracy (a method change that improves the model), not on an interface. A teammate said they like Anton's plan (what that plan is, is not in the recording).
- The talk on Tue 1 Dec is probably only about 5 minutes.
- Ammar offered to push the whole model (about 3.3 GB) to GitHub so others can branch and run.
- The write-up is finished after the feedback is in.
- Ammar flies to Germany on 5 Dec.
