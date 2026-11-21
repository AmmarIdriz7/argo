# Workstream E: deck and writeup

> **Status 21 Nov.** This brief is from 19 Nov. **Still open** and for everyone. The night plan puts draft text for Tuesday in `docs/tuesday/`. Every number must come from `results/` or `runs/`.
> All code was built in the night run of 20 to 21 Nov by one builder (Ammar with Claude), see `docs/NIGHT_RUN.md` and `docs/DECISIONS.md`. Results: `docs/STATUS.md`.
>
> Nothing below is deleted. It is the history of how we planned.

**Owner:** Ammar. Everyone contributes their section. **Folder:** `docs/writeup/`. **Branch prefix:** `e/`.

## Mission

Turn the results into a presentation on 1 or 3 December and a writeup submitted on 10 December. Every number in either one comes from a file in `results/`.

## Studio one-pager (Tue 24 Nov)

One page, to get the most out of the critique session.

- What Argo is, in two sentences
- The design in one diagram
- F1 with the baselines and V1
- Two questions for the room: is the fact / rule / pattern split a convincing answer to "context or weights", and is our validity argument for the simulator enough?
- Ask the instructor what format and length the writeup should have

## Presentation

Same visual style as the proposal deck. Time limit to confirm (O1, O3 in the decisions log).

| Slide | Content |
|---|---|
| Title | Argo, three names |
| 1. Problem | The proposal's request card, and the correction that nobody wrote down |
| 2. System | The loop, and the three kinds of knowledge with where each goes |
| 3. Replay | A terminal replay: Argo picks, operator overrules with a reason, the rule appears in memory, the next request is right |
| 4. Results | F1, then the one recovery curve that shows context and weights winning on different events |
| 5. What it costs | Hard mistakes, retention, unlearning after the port reopens |
| 6. What we learned | The router result, what failed, what we would do next |
| Appendix | Simulator validity checks, T1, references, contribution table |

## Writeup outline

| Section | Lead | Source |
|---|---|---|
| 1. Problem and users | Ammar | Proposal |
| 2. Related work | Ammar | Plan section 10, proposal references |
| 3. System: context memory, weight loop, router | Ammar, Anton | Briefs C and D |
| 4. Simulated company and why to trust it | Paul | Design sections 3 to 6, calibration report, expert check |
| 5. Experimental setup: systems, protocol, metrics | Paul | Design sections 7 to 9 |
| 6. Results: H1 to H5, one figure each | all | `results/` |
| 7. Ablations | Anton, Ammar | `results/` |
| 8. Error analysis | Paul | B8 |
| 9. Limitations | Ammar | Design section 13 |
| 10. Contribution statement | all | Required by the syllabus |
| 11. AI-use disclosure | Ammar | `docs/AI_USE_LOG.md` |

## Tasks

| ID | Task | Due |
|---|---|---|
| E1 | Studio one-pager | 23 Nov |
| E2 | Writeup skeleton in `docs/writeup/` with every figure slot named | 24 Nov |
| E3 | Deck | 30 Nov |
| E4 | Timed rehearsal | 30 Nov |
| E5 | Full draft | 8 Dec |
| E6 | Review, contribution statement, disclosure | 9 Dec |
| E7 | Submit | 10 Dec |

## Rules

- No number without a file in `results/` behind it.
- Report what failed. A hypothesis that did not hold gets the same space as one that did.
- Say plainly that the operator is simulated and that we wrote the oracle.
- Write sections 1 to 5 before the results exist. Only 6 to 8 wait for runs.
