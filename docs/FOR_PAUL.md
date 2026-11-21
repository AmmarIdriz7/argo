# For Paul

Written on Sat 21 Nov 2026, after the night run (branch `night/2026-11-20`).
Results of the model versions are in `docs/STATUS.md`. This page is only about your data.

A few words first:
- **Public** means: Argo is allowed to see it (the email, the ship table, news text, document text).
- **Hidden** means: only the scorer sees it (your label files, `events.json`, reason codes, `structured` fields, `hidden_exclusion`, `score`).
- **The wall** is our rule that hidden things never reach Argo's model code. A test checks it (`tests/test_wall.py`).

---

## 1. What we agreed before the run (from the plan, A5)

| Point | Status after the run |
|---|---|
| Calculator numbers | Your plan: take `voyage_estimates`. Version 2 was not there (see 2.1), so we used the fallback: numbers from `ship_evals`, but only through a fixed list of allowed fields (see 2.2). |
| Label files | Used only for the target answer in training and for scoring. Plus `cargo` and `charterer`, which you allowed. |
| Email already read correctly | OK from you. We name it as a simplification in the paper. |
| At most 8 ships, sorted by money | OK from you. Built like this. |
| Exam emails per change (500) | Not in version 1. We used the weekly exam emails instead, split by `rules_applied`, and we always say how many emails (n). |
| A habit that nobody says (silent scrubber rule) | Not in version 1. Our wrapper around your operator now answers "No. Take {ship}." for the scrubber rule, so it is silent like in your version 2. |
| What each field means (`DATA.md`) | Not received (see 2.1). |

**Your open question: more Parana emails in the stream? Our answer is still yes.** See 2.8.

---

## 2. What the run found in your data

### 2.1 Version 2 was not in the Drive download

The file `drive-download-20261120T224451Z-1-001.zip` had `README.md` and `argo-sim.zip`.
Both are byte-identical to version 1 (19 Nov). There was no `DATA.md`.
So the whole night ran on **version 1**. (Source: `runs/night/STATE.md`, "Decisions taken at P0".)

When your real version 2 is ready, put it in, and one command runs everything again (see `README.md`).

### 2.2 Ship table numbers: the fallback

Version 1 has no `voyage_estimates`. So the ship table takes its numbers from `ship_evals` in the label file.
Only these fields may pass: `vessel_id`, `status`, `reasons`, `arrival_load`, `intake_t`, `ballast_nm`, `voyage_days`, `completion`, `result_after_hire_usd`, `tce_usd_day`, `break_even_with_hire`.
Never passed: `hidden_exclusion`, `score`, `econ_score`, `ets_cost_usd`.
(Source: `src/argo/sim/course.py`.)

Check that it works: our simple methods give exactly the numbers in your `validation-report.json` on the stream: always "no ship" 28.3%, cheapest ship 43.7%, calculator best 78.1%, calculator plus written rules 93.3%. 36 of 36 checks pass (gate G1, `runs/night/STATE.md`).

### 2.3 We took the nickname column out of the table

In your data, the nickname of a ship equals the hidden `structured` lexicon. The public text of the two documents gives no nicknames:
- `DOC-002` text says only: "Names the desk uses for our ships, plus port aliases." The names are only in `structured`.
- `DOC-003` text says "Below are the ships with the names the Lindqvist operations team uses for them", but the list is only in `structured`.

If we showed the nickname in the table, we would give the nickname exam away. So the column is empty.
**Effect:** in version 1 no system can learn the nicknames from public text. The nickname exam cannot really be tested.

### 2.4 The EU carbon (ETS) memo cannot be used from public data

`DOC-005` (29 Oct) says: deduct EU ETS cost. The text gives the CO2 factors and "USD 80 per allowance".
But to apply it, Argo needs the fuel burnt per ship and voyage. That is not in the public table.
In your generator the ETS cost goes only into the hidden `score`. The public money columns do not include it.
**Effect:** no system can apply the ETS memo from public data. (Only 1 stream email depends on it, so it is a small problem. We make no claims about it.)

Note: the task list for tonight said "DOC-005 has no public price". That is not right. The price is in the text. The missing part is the fuel or CO2 per voyage.

### 2.5 We left out the "EU carbon cost" column

Its only source is `ets_cost_usd`. This field is 0 for every ship before the memo date. So the column would tell Argo the date of the change. We left it out. (Source: `src/argo/sim/course.py`, `runs/night/STATE.md`.)

### 2.6 Your operator's sentences make a keyword sorter look perfect

Your operator writes its reasons from a small set of fixed sentences (about 12 templates).
Our keyword **router** (the part that decides where a correction goes: notebook rule, example, or nothing) was built while looking at them.
Result (`results/context_scores.json`):

| Test set | n | Right |
|---|---:|---:|
| Your template sentences | 17 | 100% |
| Real stream corrections (also your templates) | 321 | 100% |
| New wordings Claude wrote (`data/paraphrases.json`) | 80 | 50% |

So 100% only means "it learned your sentences". On new wordings it is right only half the time.
The router that asks the local model was worse: 35.3% on templates, 38.8% on new wordings, 78.8% on the stream (same file).
**Question for you:** can the operator use more different sentences (for example 3 to 5 wordings per reason)?

### 2.7 Notes and the librarian

- The **librarian** (the part that decides which news and documents go into the notebook) with keywords: 68 of 68 right on history items, and both reopen news handled right (`results/context_scores.json`). On the stream: 23 of 24 right, one false keep (`NEWS-0070`).
- **History `operator_note`:** your README says these notes are where a learner can find the unwritten ballast habit. So the history view passes them to Argo, as text only. Please tell us if you did not want this. (Source: `runs/night/STATE.md`.)

### 2.8 The silent scrubber habit has too few examples

In the stream the person corrects the scrubber rule only **7 times** (`results/context_scores.json`, router, stream, `customer_no_scrubber_silent`, n = 7).
From 7 corrections the brain cannot learn a habit.
Then "Argo sorts by itself" has nothing to show, because this is the one case where the brain should do better than the notebook.

**Our answer: yes, please add more Parana emails.**
- Aim for about 30 stream emails where the scrubber rule decides the answer. That is 4 to 5 per week from week 2.
- Keep everything else the same. Hidden rules should stay under about 3 of 10 emails.

---

## 3. Questions for Paul

1. **Version 2:** can you upload it again with `DATA.md`? The Drive download had only version 1.
2. **Nicknames:** can the nicknames appear in the public text of `DOC-002` and `DOC-003`? Then Argo can learn them and the nickname exam makes sense.
3. **ETS:** can the public table (or `voyage_estimates`) give the fuel or CO2 per ship and voyage, without giving the date away (no 0 before the memo)?
4. **Operator sentences:** can you add more wordings per reason, so a keyword sorter cannot just learn the templates?
5. **Parana:** about 30 stream emails where the scrubber rule decides the answer. OK?
6. **`operator_note` in history:** is it OK that Argo reads these notes as text?
7. **Experts:** when are the 2 or 3 calls next week? We want them to check the data.
