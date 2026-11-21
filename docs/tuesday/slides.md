# Tuesday 24 Nov: text for 2 slides

Very simple English. Every number names its file. Data: Paul's version 1. Model: Qwen2.5 3B, 4-bit, on a laptop.

---

## Slide 1. What Argo is

**Argo helps a ship chartering desk answer cargo emails.**
An email asks for a ship. A calculator lists the ships that can do the job, best money first.
Argo picks one. The person corrects it. Argo should learn from the corrections, the news and the memos, like a new colleague.

**One real email from the data** (`argo-sim/data/stream/stream_requests.jsonl`, REQ-01508, 5 Oct 2026, week 1):

> hi
> acct Anatolia Steel / 31k full and complete cargo HMS 1/2 80:20 / Bilbao/Nemrut Bay+Iskenderun / 18/28 Oct / 5k pwwd shinc / 5k shex uu / 3.75+1.25 / chrts bid USD 34.75 pmt fio
> pls revert w/ suitable ship
> sophie

**The ship table Argo sees, shortened** (built by our code from the public data, best money first; Argo also sees size and voyage days, and the money rounded to thousands, e.g. "174k"):

| Line | Ship | Built | Scrubber | Free at | Ballast (nm) | Spare days | Result after hire (USD) |
|---|---|---:|---|---|---:|---:|---:|
| A | Hanse Pioneer | 2009 | yes | Sfax | 1,963 | 7.5 | 174,196 |
| B | Moorburg | 2017 | yes | Dakar | 2,149 | 1.0 | 856 |
| C | Wilhelmsburg | 2008 | no | Cartagena | 1,151 | 17.2 | -48,453 |
| D | Kehrwieder | 2018 | no | Nemrut Bay | 2,529 | 14.6 | -150,637 |
| E | Harvestehude | 2019 | no | Paranagua | 5,156 | 6.1 | -370,888 |

**The person's answer:** "Anatolia Steel only takes ships of 15 years or younger, Hanse Pioneer is from 2009. Moor instead."
The calculator says A. The right answer is B. The age rule is written in the handbook that Argo sees in every prompt, and the person already corrected the same rule 4 days earlier (REQ-01479, 1 Oct). The trained model still takes line A.

What our versions answered (`runs/*/log.jsonl`): base model: "no ship". Trained model: A (wrong). Notebook as filter (extra, built after seeing the results, not tuned, one run): B (right).

---

## Slide 2. Where we are (after the night run, 21 Nov)

**Figure:** `results/figures/bars.png` (right answers per version, with noise ranges). Careful: the figure today also shows smoke runs (only 2 weeks, n=85) and does not mark the filter bars as extras. For the slide: keep only the full runs and mark V3-filter and V4a-filter as extras.

**Three numbers** (stream emails, n = 343, full tier, `results/table.md`):
1. **28.6% to 78.1%:** training the model on history. But 78.1% is exactly the calculator. The model only learned "always take line A" (shuffle test: 26.2% when the lines are shuffled).
2. **78.1%:** the planned notebook and retraining versions on the trained brain (V3 and V4a on the V2 brain, V4b, V4c), the same as the calculator. On the base model the notebook versions stay at 28.3 to 28.6%. V4c-move gets 79.0% (+0.9 points vs V2, range 0.0 to 2.0, not a clear difference). The small model ignores its notebook.
3. **92.4%:** the notebook read by simple code as a filter, close to the ceiling of 93.3%. **Extra, built after seeing the results, not tuned, one run.** So the notebook content is right. The weak part is the small model reading it.

**Next steps:**
- Teach the model to read its notebook (stronger training), or try a bigger model (7B).
- Rerun everything on Paul's data version 2 (exam emails per change, more examples of the silent habit). One command.
- 2 or 3 expert calls to check the pretend data.

**Our questions:** see `docs/tuesday/questions.md` (top 3: is the filter extra fair to call learning? is a 3B model enough? is one company enough?).
