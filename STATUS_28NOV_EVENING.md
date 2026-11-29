# Argo: status and open question (28 Nov 2026, evening)

Written by Claude as a hand-off to a new chat. Nothing in this file is built or run unless it says so.

Words: the **calculator** picks the ship that earns the most money. A **delta email** is one where the calculator
is wrong, because an office rule applies. A **safe email** is one where the calculator is right. A **card** is a
page of notes about one customer, one port or one ship, plus one page of house rules.

## 1. Where things are

- Fresh build: `~/argo-brain2`, branch `fresh/model-first` (last commit `c4fbe37`). Built and tested with a fake
  model only. **It has never run with the real model.**
- Plan of the four runs: `PLAN_ABLATION.md` in `~/argo` (branch `d/colab-check`, not committed).
- Team talk of 28 Nov: `DISCUSSION_28NOV.md` (same place).

## 2. Decided today (Ammar)

- **EU carbon rule (ETS memo) and Maghreb Milling / Elbe Trader are out.** No notes, cards or charts for them.
  Emails where one of them decides are not counted. Written into `PLAN_ABLATION.md` (decision box at the top).

## 3. Facts from the data (world ext-1, counted from the answer key)

- Old emails (`history/train`): 1,138, of which 727 need a decision. 136 are delta emails.
- The old emails have **3 rules**: ballast limit over 4,500 nm (in 117 of the 136), Anatolia Steel age limit of
  15 years (26), closed port (9). Some emails have two.
- The 8 test weeks add **2 new rules**: Parana Grains takes no scrubber ships (from 8 Oct, written nowhere, only the
  operator knows it), and Delta Fert is blocked (memo, from 22 Oct). Also Alexandria closes on 2 Oct and opens
  again on 5 Nov (news), and Alster Bay is sold.
- What contradicts over time: Delta Fert (offers before week 4, declines after), Parana (scrubber ships were right
  in 20 of 40 old cases, wrong after 8 Oct), Alexandria (closed, then open again).

## 4. What the old version showed (until 27 Nov)

- The trained model (try 5) copied the calculator: it chose the calculator's top ship 99.4% of the time. Test weeks:
  69.5 against 69.8 for the calculator, 1 of 100 delta emails right.
- The 3 old rules were not learned: 0 of 20 for age, 0 of 20 for closed port, 0 of 9 for ballast.
- Notes on top of the trained model helped only a little (delta 1 to 24 of 100). The model mostly ignored
  "decline" notes. A model trained to obey notes also obeyed wrong ones and broke safe emails (26% safe).
- Sources: `~/argo-brain2/results/delta_scores_ext1.md`, `results/brain2_try5_gates.json`.

## 5. The new version (fresh build)

- The model never sees money or rank. It answers two yes/no questions: "May we take this request?" and "Is this ship
  allowed for this request?", with the cards of this email in the prompt.
- Code walks the calculator's list from the top and asks for each ship until one gets "yes". No ship gets "yes":
  decline. No card with a note: "yes" without asking the model.
- In training, each question is one case on its own, shuffled. The model never sees the chain.
- One training before the test weeks: 5,366 made-up practice cases (half yes, half no, each with a twin where the
  rule does not apply) and 634 cases from old emails with their cards. Gate A then checks reading on 600 new
  made-up cases.
- In the 8 weeks the weights stay fixed. New rules come only through cards: memos and news on the same day, and
  operator corrections (with a reason) after the first mistake.
- **Gap:** the ballast limit is written nowhere, so today it is missing from cards and from training. Change 1 in
  `PLAN_ABLATION.md` (give old delta emails the operator's reason) fixes this. Not built.

## 6. The critique (team talk, evening)

- The model is now a yes/no judge that applies rules it can see. Untrained against trained shows learning, but not
  continual learning.
- In the 8 weeks the task is the same as in training: the rule is in the prompt, so the model is right. It is wrong
  only on the first email of a new rule, before anyone has told it. So there is almost no continual learning.
- Only one rule is learned from corrections (Parana). Forgetting and replay are not in the main setup at all.
- Ideas named in the talk: much more change in the world, big customer files with their own conditions (RAG over a
  corpus that does not fit in the context), or all old cases in a RAG store instead of rules.

## 7. The bar (official assignment, pasted 28 Nov)

- Talk Tue 1 Dec (sign up by Mon 30 Nov, noon), 5 minutes, 4 to 5 slides. Report Fri 11 Dec, 4 to 6 pages.
- Report points: question and prior work 5, method 8, **evaluation and analysis 10**, discussion 4, organisation and
  AI disclosure 3. "Negative or mixed results are welcome when you analyze them thoughtfully."

## 8. The open question for the new chat

Ammar: find **one central thing** that we do cleanly and very well, for a top grade. "Not 150 kg, but 50 kg, lifted
very cleanly." It must be real continual learning, simple to explain, and buildable in the time left.
