# The final talk: storyline

Tue 1 Dec 2026, final presentations I. About 5 minutes (from the team meeting on 24 Nov; ask the professor
to confirm). Three presenters, about 1:40 each.

## The story in one sentence

A calculator can pick the cheapest ship, but every office also has rules that live in people's heads and keep
changing. We built a small model that learns those rules from the boss's corrections, keeps them in two kinds of
memory, and does not break what already works.

## Why anyone should care

Every company that deploys an AI tool has the same problem. The tool is good on day one. Then the world
changes and the people correct it, and those corrections are lost. The course question is: how does a system
learn after it is deployed, and stay reliable? Shipping is our test bed because the rules are clear and
checkable.

## The slides (7 slides, 5 minutes)

| # | Title (what the slide says) | On the slide | Who | Time |
|---|---|---|---|---|
| 1 | **"Would you send this ship?"** | One real-looking email (Parana Grains, soy, Santos to Rotterdam) and three ships. The audience picks. Reveal: the calculator picks Nordic Crest, the boss says "no, Parana does not take scrubber ships". | Paul | 0:40 |
| 2 | **The calculator is right 7 times out of 10. Our work is the other 3.** | One bar: 329 emails, 231 safe, 98 where the calculator is wrong (the delta). The six kinds of rules behind the 98: three are written down (news, handbook, memo), three are only in the boss's head. | Paul | 0:50 |
| 3 | **Our first model became an expensive calculator** | Honest step: asked "which ship is best?", the model learned to copy the calculator (60 = 60). The professor's advice: put everything into the delta. | Anton | 0:40 |
| 4 | **Split the job: the tool counts, the model reads** | Diagram: email → calculator (money, hidden) → cards for this customer, port and ship → the model answers two yes/no questions → the boss corrects → the note goes on a card. | Ammar | 0:50 |
| 5 | **Two memories: a notebook and habits** | Cards = memory in context (works at once). Weekly LoRA training, open book then closed book = memory in the weights. Replay against forgetting. One row: the course concepts we used. | Ammar | 0:40 |
| 6 | **Does it learn?** | Proof 1: one rule, right before and after the first correction. Proof 3: the ladder calculator, R1, R2, R3, R4 (delta right, safe right, with n). | Anton | 0:50 |
| 7 | **Does it stay reliable?** | Forgetting grid R3 against R5 (replay or not), a wrong note in and out, safe emails broken per week. One line: what still fails, what is next. | Anton | 0:30 |

Ammar takes the questions on training. Paul takes the questions on the simulated company. Anton takes the questions on
the numbers.

## What makes it fun and easy to follow

- **Start with a question to the room (slide 1).** 10 seconds: "hands up, who sends Nordic Crest?" Most will. Then the
  boss says no. Now everybody knows what a delta email is, without a definition.
- **One running example through the whole talk.** Parana Grains and scrubbers appears on slides 1, 4, 5 and 6.
  The audience sees the same rule go from "the boss's head" to "a card" to "a habit".
- **One chart per slide, big numbers, few words.** Nothing a person cannot read from the back row.
- **A 15-second clip of the demo** (Argo Harbor, argo-harbor.vercel.app) on slide 4 or as a backup if time is left.
- **Honesty as a strength (slide 3).** "Our first model failed, here is why" is the most memorable slide in most
  talks, and it shows we did the course's evaluation properly.

## Two endings, ready before the numbers are in

- **If R4 reaches "it works"** (plan section 5): slide 6 leads with the ladder, slide 7 with the forgetting grid.
- **If it does not:** slide 6 shows what did work (the notebook rules, per kind of rule), slide 7 says clearly
  where it fails and why. A clean negative result with a reason is still a result.

Numbers are only placeholders until the morning report (`results/fresh/REPORT.md`). The charts are filled from that
file, in place.

## Design

Big type, white background, one accent color, one chart per slide. It must read well on a projector from the back
of the room. It reuses the look of the Argo Harbor demo (the harbor map) so the demo clip and the slides look like
one product.

## Open points

| Point | Default | Who confirms |
|---|---|---|
| Talk length | 5 minutes | the professor (sign-up sheet) |
| Who presents which slide | Paul 1 to 2, Anton 3, 6, 7, Ammar 4 to 5 | the team |
| Demo clip in or out | in, 15 seconds, only if it plays without the internet | Ammar |
