# Tuesday 24 Nov: text for 2 slides

The deck itself (built 22 Nov in the proposal's design): https://claude.ai/artifact/79itsVXW7r5WGXXGhs1gu7 (private until shared from its Share menu). This file is the text source and the speaker notes.

Very simple English. Every number names its file. Data: our extended world ext-1 (`docs/DATA_EXT.md`, built from Paul's version 1 code; Paul's version 2 never arrived). Model: Qwen2.5 3B, 4-bit, on a laptop. Full report: `docs/STATUS_EXT.md`.

Rule for the slides: **3 result numbers, no more.** The numbers inside the email and the ship table are data, not results.

---

## Slide 1. What Argo is

**Argo helps a ship chartering desk answer cargo emails.**
An email asks for a ship. A calculator lists the ships that can do the job, best money first.
Argo picks one. The person corrects it. Argo should learn from the corrections, the news and the memos, like a new colleague.

**One real email from our data** (`data/worlds/ext-1/stream/stream_requests.jsonl`, REQ-01655, 21 Oct 2026, week 3; public text, shortened):

> Subject: Steel Scrap Bilbao - Aliaga
>
> ACCT: ANATOLIA STEEL
> CGO: 30,000 MT 5% MORE OR LESS IN OWNERS OPTION HMS 1/2 80:20
> LOAD: 1 SAFE BERTH BILBAO / DISCH: 1 SB SP ALIAGA
> LAYCAN: NOV 12-21
> FRT: FREIGHT IDEA USD 34.75/MT
> Tks/brgds, Mads, Kestrel Shipbrokers

**The ship table, shortened** (built by our code from the public data, best money first; Argo sees the money rounded to thousands):

| Line | Ship | Built | Result after hire (USD) |
|---|---|---:|---:|
| A | Wilhelmsburg | 2008 | 244k |
| B | Ottensen | 2011 | 230k |
| C | Silver Crest | 2011 | 183k |
| D | Harvestehude | 2019 | 89k |

**What Argo should have learned:** two weeks earlier (7 Oct) the person had corrected Argo twice, for example: "Anatolia Steel only takes ships of 15 years or younger, Wilhelmsburg is from 2008. Kehrwieder instead." (REQ-01539; also REQ-01533). The same rule is in the handbook.

**What our versions answered** (`runs/ext1-*-full/log.jsonl`):
- Calculator: A (wrong, too old).
- Trained brain (V2-r): A (wrong).
- Brain + notebook with the corrections (V4a-r): **B (right)**. It had the two corrections in its prompt (`notebook_ids` in the log).
- Notebook used as a filter (extra): B (right).

Speaker note (not on the slide): this is a good email for the notebook brain, not a typical one. Over all 331 stream emails the notebook brain is below the calculator, because it also breaks emails where line A was right (`docs/STATUS_EXT.md`, section 8).

---

## Slide 2. What we found (extended run, 21 to 22 Nov)

**Figure:** `results/paper/ext1_F1_stream_top1.png` (right answers per version on ext-1, with noise ranges; extras are hatched).

**Title:** Saving corrections helps. Our small model does not use them well yet.

**Three numbers, in plain words** (the deck uses these; exact values with n and ranges are in the speaker notes below):
1. **+16** right answers per 100 emails just after something changed, when a simple rule reads the saved notes (exact: +15.8; second test world +12.8, i.e. +13).
2. **9 of 10:** the model finds the most profitable ship even in a shuffled list (90.3%), but never beats the calculator.
3. **−6** right answers per 100 when retraining without old emails (exact: −6.3), all from one bad week. Second world: no effect (+0.6).

**Next:** check forgetting every week; ask shipping experts; paper by 11 Dec.

**Questions for you (top 3; the rest stay in `docs/tuesday/questions.md` as backup):**
1. Our best result is notes + a simple rule. Is that learning?
2. Many predictions missed. How do we report that?
3. One effect did not repeat. Main result or side note?

**Pitch script (about 100 seconds, also in the deck's speaker notes):**
- Slide 1: "Shipping companies get cargo emails all day, and each one raises the same question: which of our ships should take it? Ranking ships by profit is easy, a calculator does that. The hard part is the knowledge that is not in any table. Here is a real example from our simulated data. On 7 October a person corrected Argo: this customer only takes ships of 15 years or younger. Two weeks later the same customer sends a new email. The most profitable ship is 18 years old. Argo without its notes picks it, which is wrong. Argo with its notes picks the next one, which is right. That is what we want: a system that remembers corrections, like a new colleague."
- Slide 2: "Three findings. First, saving the corrections works. When we let a simple rule read Argo's notes, it gets 16 more emails right out of 100, just after something in the world changed, like a port closing. In a second test world it is 13. So the notes hold the right knowledge. Second, the model itself mostly copies the calculator. We shuffled the ship list to check it does not just take the top line: it still finds the most profitable ship 9 times out of 10. So it reads the numbers, but it has not learned the rules on top. Third, forgetting: retraining every week without old emails cost us 6 answers per 100 in one world, all from one bad week. In the second world it did not happen. So we call it one event, not a proven effect. Our questions for you are on the right."

The figure `results/paper/ext1_F1_stream_top1.png` is backup only, if she asks.

Speaker notes (not on the slide), with n and ranges:
- 1: Change exams, round own, V4a-filter-r vs calculator: ext-1 +15.8 (range 12.0 to 19.7), ext-seed2 +12.8 (range 9.0 to 16.7), n=600 each, both clear (`docs/STATUS_EXT.md`, sections 4 and 6; `results/extra_analyses.json`, `paired`). On the stream: V4a-filter-r 81.3% vs calculator 69.8%, +11.5 (range 6.3 to 16.6), n=331. Predicted: 79.0 (73 to 85), about +9. On the second world (ext-seed2, n=308): +3.9 (range −0.6 to 8.4), not clear. Ceiling B4: 87.0%. Predictions: `docs/writeup/PREDICTIONS_EXT.md`, commit `666a7ad`.
- 2: V2-r with shuffled rows picks the calculator's best ship on 250 of 277 non-automatic emails (90.3%, Wilson 86.2 to 93.2), `results/paper/ext1_F2_position_test.txt`. The shuffled rows still carry the rank column, so this shows it follows the rank label, not that it compares the money numbers itself. V2-r vs calculator: −0.3 (range −1.5 to 0.6). The night brain fell to 26.2% with shuffled rows (`docs/STATUS.md`; Paul's world and a different brain, so not a paired comparison with ext-1).
- 3: ext-1: V4b replay vs no replay +6.3 (range 3.3 to 9.7), n=331. Week 6: no replay right on 6 of 36, line B on 29 of 30 non-automatic emails. Old-skills exam 87/98 in weeks 0, 4 and 8 for both. ext-seed2 (replication): +0.6 (range −1.3 to 2.3), n=308; no collapse week (week 6: 31 of 36 for both; worst week 2, 22 vs 24 of 34). The seed2 runs were added after the ext-1 result, so they had **no prediction written down**. Pictures: `results/paper/ext1_F7_forgetting.png`, `results/paper/seed2_F7_forgetting.png`; numbers: `docs/STATUS_EXT.md` section 4, "Forgetting replication".
