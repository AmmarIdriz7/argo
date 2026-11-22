# Tuesday 24 Nov: text for 2 slides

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

**Three numbers** (ext-1, stream, same emails, paired comparison):
1. **+11.5 points** for the notebook used as a simple code filter, against the calculator. We built the filter after seeing the first results, but we **wrote down this prediction before the run**. So the notebook holds the right information.
2. **90%:** with the table rows shuffled, the trained brain still finds the best-money ship. It no longer just takes the first row; it follows the money rank column we added (1 = best). But it still only copies the calculator, so no planned version beats the calculator.
3. **−6.3 points** when we retrain every week **without** replaying old emails. All of it in one week: the brain suddenly picked the second line almost always, then recovered. Our old-skills exam (after weeks 4 and 8) did not see it.

**Next steps:**
- Measure forgetting every week, not only at weeks 4 and 8.
- Replicate the replay result on our second world (the filter result was weaker there).
- Expert calls to check the pretend data.

**Our questions:** `docs/tuesday/questions.md` (top 3: can the filter count as learning? how to report predictions that missed? is a one-week break "forgetting"?).

Speaker notes (not on the slide), with n and ranges:
- 1: V4a-filter-r 81.3% vs calculator 69.8%, +11.5 (range 6.3 to 16.6), n=331. Predicted: 79.0 (73 to 85), about +9. On the second world (ext-seed2, n=308): +3.9 (range −0.6 to 8.4), not clear. Ceiling B4: 87.0%. Predictions: `docs/writeup/PREDICTIONS_EXT.md`, commit `666a7ad`.
- 2: V2-r with shuffled rows picks the calculator's best ship on 250 of 277 non-automatic emails (90.3%, Wilson 86.2 to 93.2), `results/paper/ext1_F2_position_test.txt`. The shuffled rows still carry the rank column, so this shows it follows the rank label, not that it compares the money numbers itself. V2-r vs calculator: −0.3 (range −1.5 to 0.6). The night brain fell to 26.2% with shuffled rows (`docs/STATUS.md`; Paul's world and a different brain, so not a paired comparison with ext-1).
- 3: V4b replay vs no replay +6.3 (range 3.3 to 9.7), n=331. Week 6: no replay right on 6 of 36, line B on 29 of 30 non-automatic emails. Old-skills exam 87/98 in weeks 0, 4 and 8 for both. `results/paper/ext1_F7_forgetting.png`, `docs/STATUS_EXT.md` section 4.
