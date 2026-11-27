# Guesses for the night of 24 to 25 Nov, written before the runs

Plan: `docs/plans/night-25nov.md` (it acts on `docs/plans/delta-plan.md`). These are guesses by Claude, not results.
A "range" here is where I expect the number to land, not a statistical range. Every part below has its own time
stamp and is committed before the runs it names start, so git holds the order.

New number from tonight on: the **delta score**, right answers on the emails where the calculator's first ship is
wrong (calculator = 0 by definition), and the **safe score**, right answers where the calculator is right
(calculator = 100). Known before tonight, world ext-1 stream (`results/error_analysis_ext1.json`): 105 delta
emails; the trained model (try 5, `ext1-v2r-full`) gets about 6 of them.

## Part 1. Try 6b and try 8 as plain brains, no notebook (written 2026-11-25 00:19:08 PST)

Calculator on ext-1: 69.8 on all test emails (n = 331), 59.5 just after a change (n = 600).

| Run | All test emails | Just after a change | Delta score, stream | Why |
|---|---|---|---|---|
| `ext1-v2-n6b-full`: try 6b, no notes | 66 to 70 | 56 to 60 | 2 to 10% | Without notes it has nothing to follow, so it copies line A like try 5. It reads the table a bit worse (dev 88.2 against 89.5). |
| `ext1-v2-t8-full`: try 8, no notes | 66 to 71 | 57 to 61 | 4 to 15% | Same, but it saw the 136 exceptions 3 times and has an age column, so it may catch some of the 20 age-limit emails. |

## Part 2. Hand notes, training on the delta, both together (written 2026-11-25 00:53:41 PST)

What I knew when I wrote this: the delta and safe scores of every run before tonight (`results/delta_scores_ext1.md`,
for example: trained model 1 of 100 stream delta emails, limit B4 57 of 100, the "filter" extra 59 of 100 with safe
90.9), the hand-notes check without a model (`results/hand_notes_check_*.json`), the dry runs of T1 and T2. I had
not looked at the numbers of part 1 (they finished at 00:53).

Columns: all test emails (stream, n = 331; delta n = 100) and just after a change (n = 600; delta n = 243).
Calculator: 69.8 and 59.5; delta 0, safe 100.

| Run | Stream all | Stream delta | Stream safe | After a change, all | After a change, delta | Why |
|---|---|---|---|---|---|---|
| `ext1-hand-a-r-full`: hand notes (a) + try 5 | 70 to 74 | 5 to 20 | 96 to 99 | 60 to 66 | 5 to 20 | Try 5 follows a note only 21 of 78 times on old emails. |
| `ext1-hand-b-r-full`: hand notes (b) + try 5 | 71 to 77 | 10 to 30 | 95 to 99 | 62 to 70 | 10 to 30 | Notes that name the ship are followed more often (32 of 39 against 8 of 26, try 4). |
| `ext1-hand-a-n6b-full`: (a) + try 6b | 72 to 82 | 35 to 60 | 80 to 95 | 65 to 78 | 40 to 65 | Try 6b follows every note. The notes are only shown where they belong, but "no ships over 15 years" sits on every Anatolia email, so it may decline good ones. |
| `ext1-hand-b-n6b-full`: (b) + try 6b | 73 to 83 | 40 to 65 | 85 to 95 | 66 to 79 | 40 to 65 | Same, with names it has less to get wrong. |
| `ext1-hand-a-t8-full`: (a) + try 8 | 70 to 80 | 25 to 50 | 88 to 96 | 62 to 74 | 25 to 50 | Try 8 follows 56 of 78 notes and is fooled less. |
| `ext1-hand-b-t8-full`: (b) + try 8 | 71 to 81 | 25 to 55 | 88 to 96 | 63 to 75 | 25 to 55 | |
| `ext1-v2-t1-full`: T1 delta-heavy, no notes | 66 to 72 | 5 to 20 | 92 to 99 | 56 to 63 | 5 to 20 | Without notes it cannot know about the closed port, the memo or the new Parana rule. It can learn the age limit (age column) and the ballast habit. |
| `ext1-v2-t2-full`: T2 delta-only, no notes | 55 to 72 | 10 to 40 | 70 to 97 | 48 to 62 | 10 to 40 | 99 of its 136 examples say "no ship". It may learn to decline. |
| Both: the better of T1/T2 + the better note shape | 70 to 78 | 20 to 50 | 85 to 97 | 62 to 72 | 20 to 50 | T1/T2 never saw a notebook block in training, so notes may help less than with try 6b. |

Training on old emails (history/dev, sorted table, 166 emails: 26 delta, 140 safe; try 5 on the same layout as reference):

| Try | Dev all (bar 87.1) | Dev delta (of 26) | Dev safe (of 140) |
|---|---|---|---|
| T1 | 84 to 89; passes the bar about 1 in 2 | 3 to 9 right | 130 to 139 |
| T2 | 70 to 88; passes about 1 in 4 | 6 to 16 right | 105 to 136 |

How the two choices of the night are made (written before, `scripts/night3_pick.py`): the delta brain for "both"
is chosen on dev (overall dev top-1, then more delta right); the note shape is chosen on the look world (the
higher top-1 just after a change of the two try 5 runs).

## Part 3. Hand notes (c): shape (a) without its two wide notes (written 2026-11-27 03:18:23 PST)

What I knew when I wrote this: every number of the night of 26 to 27 Nov (`runs/night3/report.txt`). The brains
that follow notes broke the safe emails: hand notes (a) + try 6b got 61 of 100 stream delta emails but only 26.4 of
the safe ones. Of its 170 wrong safe emails, 161 answered "no ship" with the ballast note in the prompt. The ballast
note has no scope, so it is on 250 of the 331 stream emails; the EU carbon note is on 82; every other note is on 38
or fewer. Shape (c) (`configs/notes/look_claude_c.yaml`) keeps the other 5 notes word for word. I also made a
rough estimate without a model: where a prompt held only the two wide notes, take the answer of the same brain
without notes (`ext1-v2-n6b-full`, `ext1-v2-t8-full`). It gives try 6b 72.8 / delta 59 / safe 78.8 on the stream
and 67.3 just after a change; try 8 75.5 / 44 / 89.2 and 68.2. The ranges below are wider: without the wide notes
the other prompts change too. This test was chosen after looking at ext-1; only the exam world counts.

| Run | Stream all | Stream delta | Stream safe | After a change, all | After a change, delta | Why |
|---|---|---|---|---|---|---|
| `ext1-hand-c-n6b-full`: (c) + try 6b | 66 to 78 | 45 to 62 | 72 to 90 | 60 to 72 | 45 to 60 | Most of the "no ship" answers came with the ballast note. It still follows the Anatolia age note and may decline good ships there. Loses the ballast emails (7 of its 61). |
| `ext1-hand-c-t8-full`: (c) + try 8 | 70 to 79 | 35 to 50 | 82 to 95 | 62 to 71 | 35 to 50 | Same, and try 8 was fooled less often by notes that did not apply. |

If one of the two beats hand notes (a) + try 5 on all test emails (76.1) and just after a change (63.3), the next
step is clear: wide rules that need a number from the table go to code (a filter), and the notes stay narrow.

## Part 4. Hand rules in code (V3-hand-filter) (written 2026-11-27 07:29:39 PST)

What I knew when I wrote this: everything of parts 1 to 3 (`runs/night3/report.txt`). New system `V3-hand-filter`
(`src/argo/models/system_hand.py`): with the 7 notes of shape (a), plain code applies every note it can check
before the model is asked. Closed port and blocked customer give "no ship". Scrubber ships, ships over the age limit,
ships over the ballast limit and a ship named after "not" are taken out of the table. A note code has checked is not
shown to the model. Only the EU carbon note is left for the model. The run "no model" takes the first line of the
cleaned table (`scripts/no_model_run.py`). For comparison, B4 (every written rule in code) gets 87.0 / 57 / 100 on
the stream and 87.2 / 68.7 just after a change, but it has no Parana rule and no ballast limit (0 of 28 and 0 of 9).

| Run | Stream all | Stream delta | Stream safe | After a change, all | After a change, delta | Why |
|---|---|---|---|---|---|---|
| `ext1-handfilter-a-calc-full`: rules in code, no model | 84 to 93 | 70 to 92 | 97 to 100 | 78 to 90 | 60 to 85 | Code gets the closed port (20), blocked customer (14), age limit (20), up to 7 named ship, up to 9 ballast and the Parana emails from 17 Oct (up to 28). It cannot do the EU carbon cost (2). |
| `ext1-handfilter-a-r-full`: rules in code + try 5 | 82 to 92 | 65 to 90 | 95 to 100 | 76 to 89 | 58 to 84 | Try 5 takes line A of the cleaned table almost always, like the run without a model. |
| `ext1-handfilter-a-t8-full`: rules in code + try 8 | 78 to 91 | 65 to 90 | 88 to 99 | 72 to 88 | 58 to 84 | Try 8 may still say "no ship" when it reads the EU carbon note (82 stream emails). |

If the run without a model is near the top of its range, the notebook is the open problem, not the model: the
rules work once they are in it. The learned notebook with the filter (V4a-filter) got 81.3 / 59 / 90.9.

## Part 5. A notebook that learns rules code can check (V4a-rules) (written 2026-11-27 08:38:00 PST)

What I knew when I wrote this: everything of parts 1 to 4. Hand rules in code without a model got 98.5 / 95 / 100 on
the stream and 89.8 just after a change. The learned notebook with the old filter and try 5 (`ext1-v4a-filter-r-full`)
got 81.3 / 59 / 90.9 and 75.3; by rule it misses Parana (1 of 28) and the ballast habit (1 of 9). New system
`V4a-rules`: Argo's own notebook (news, memos, corrections), plus the handbook sentences and the history as
evidence, plus a learner that compares the ships the operator refused with the ship he took and writes a rule into
the notebook after 2 corrections that agree. No hand notes. No model in these runs: the first line of the cleaned
table (`scripts/no_model_run.py`). I had not run any of it when I wrote this.

| Run | Stream all | Stream delta | Stream safe | After a change, all | After a change, delta | Why |
|---|---|---|---|---|---|---|
| `ext1-v4a-filter-calc-full`: old learned notebook + old filter, no model | 80 to 88 | 50 to 65 | 90 to 99 | 72 to 80 | 45 to 58 | As with try 5, without the safe emails the model broke. The old filter takes "not the Trader" as every ship with "Trader" in its name. |
| `ext1-v4a-rules-calc-full`: learned rules, no model | 88 to 96 | 75 to 92 | 93 to 100 | 78 to 88 | 55 to 75 | Age limit from the handbook, ballast limit and the Maghreb refusal from history, Parana after 2 corrections (so 2 to 6 of 28 missed). A wrong learned rule costs one safe email before a correction removes it. EU carbon stays 0. |

The learner is built and tuned on the look world, so its fair check is a world it never saw. I will run the frozen
version once on ext-seed2 (not sealed, never used for tuning this system) with its own guess, before the exam world.

## Part 6. V4a-rules on a world it has never seen: ext-seed2 (written 2026-11-27 08:44:38 PST)

What I knew when I wrote this: the look-world runs of part 5 (`ext1-v4a-rules-calc-full`: 98.5 / 95 / 100 on the
stream, 90.0 just after a change; it learned three rules itself and needed 5 corrections). The learner was built
looking only at ext-1. ext-seed2 has the same company and rules but other emails; no run of this system exists
there and I have not looked at its emails. One run, no model, no changes to the code after this line.

| Run | Stream all | Stream delta (per 100) | Stream safe | After a change, all | After a change, delta (per 100) | Why |
|---|---|---|---|---|---|---|
| `seed2-v4a-rules-calc-full`: learned rules, no model | 95 to 99 | 85 to 96 | 98 to 100 | 85 to 91 | 68 to 78 | The same rules, so the same learner should find them: Parana after 2 corrections, the named ship after 1, ballast from history. EU carbon stays 0. A wrong rule in a new world could cost a few safe emails. |

## Part 7. The model on top of the learned rules (written 2026-11-27 11:44:53 PST)

What I knew when I wrote this: everything of parts 1 to 6. Without a model, `V4a-rules` got 98.5 / 95 / 100 on the
stream and 90.0 just after a change (183 of 243 delta emails), and the hand notes in code got the same. Now a model
ranks the cleaned table and reads the notes code cannot check (news, the EU carbon memo, corrections). Try 5 alone
takes line A on 99 of 100 safe emails; with hand notes in its prompt it kept safe at 98.7. Try 8 says "no ship"
often when it reads a note: with the old notebook it broke 70 of 231 safe emails, with 5 hand notes 25. The same
brain as the old filter run (try 4) kept every delta email code had fixed and broke 21 safe emails. The guesses of
part 4 for the two `ext1-handfilter-a-*` runs stay as they are (they were written before I knew code alone gets
98.5). I have not run any of the four.

| Run | Stream all | Stream delta | Stream safe | After a change, all | After a change, delta | Why |
|---|---|---|---|---|---|---|
| `ext1-v4a-rules-r-full`: learned rules + try 5 | 94 to 98.5 | 88 to 95 | 96 to 100 | 86 to 90.5 | 66 to 77 | Try 5 takes line A of the cleaned table almost always, so it keeps what code fixed. It may break 0 to 9 safe emails when a note it reads pulls it away. It does not do the EU carbon cost. |
| `ext1-v4a-rules-t8-full`: learned rules + try 8 | 80 to 95 | 80 to 94 | 78 to 97 | 72 to 88 | 60 to 76 | Try 8 follows notes too far. Fewer notes reach it now (code hides the ones it checked), so it should break fewer safe emails than before, but the EU carbon memo is still shown. |

If try 5 lands near the run without a model, the model costs nothing and can stay as the ranker. If it is clearly
lower, the paper says the model is the part that breaks answers.

**Change to the code after this guess and before any of the four runs** (written 2026-11-27 11:56:17 PST). I
looked at which notes reach the model in the run without a model. The learned rule "Maghreb Milling: do not offer
Elbe Trader" was in the prompt of 596 emails of other customers, the Delta Fert memo in 801, the Parana rule in 399.
Code had dealt with all three. Now a note code can read stays out of the prompt on every email: a rule about another
customer, news about a port that is not on this voyage, and the example and the correction of the emails behind a
learned rule. Checked without a model: all 1,718 answers are the same as before, and 3,089 notebook lines reach the
prompt where 5,546 did. The model still reads the EU carbon memo, the two notes about the new ships, and port news
of its own voyage. The ranges above stay. With fewer notes that say "do not", I expect try 8 in the upper half of
its ranges.
