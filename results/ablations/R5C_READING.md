## What R5c says (written by hand after the numbers came in)

1. **Without its own labels, the weights did not collapse.** R5c broke 2 safe emails on ext-1 (R5: 43), and
   question 1 never fell to 0 "yes". So R5's collapse came from training on its own open-book answers, not from
   having no replay.
2. **Real decisions alone are too few to learn the new rules.** R5c got 46 of 91 hard emails right on ext-1 and
   28 of 84 on the exam world, about day 0 (R1: 28 of 91 and 29 of 84). The open-book cases, which turn one
   correction into dozens of lines, are what taught R3 (65 of 91) and R5b (72 of 91).
3. **On the exam world, R5c forgot old rules that day 0 knew.** It kept 11 of 28 old-rule emails (R1: 28 of 28,
   R3: 27 of 28). 13 of its 17 misses took the calculator's ship, the rule ignored: the reading skill wore off.
4. **Replay of old real cases helped only part of the way, and only on one world.** R3c against R5c: on the exam
   world 82.6% against 76.8% and old rules 20 against 11 of 28; on ext-1 83.2% against 85.4% and 24 against 25 of
   29. What kept the old rules whole was R3's mix with practice cases (27 and 28), as R5b also showed.
5. **Limits.** One run per system and world (R3 with a second seed differed by 3 corrections). R5c and R3c
   trained in all 8 weeks, R3 in 4 and R5b in 6, so the number of trainings differs. Every run starts from the
   same practice adapter. The "no" labels for ships turned down assume the operator picks the first allowed ship
   in the calculator's order, as the system does.
