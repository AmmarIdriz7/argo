# Extended data (our own, not Paul's version 2)

Written 21 Nov 2026. Code: `sim-ext/`. Data: `data/worlds/ext-1/` and `data/worlds/ext-seed2/` (git-ignored, rebuild with one command, see the end).

## In short

- Paul's version 2 never arrived. So we made our own extension of **his version 1 code**. It is ours, not Paul's v2.
- Without extras, our copy makes exactly Paul's version 1 files, byte for byte. A test checks this.
- With extras we get three things the team was waiting for:
  1. **More emails where the silent Parana rule matters**: 30 in the stream (Paul's v1: 11).
  2. **Change exams**: 600 exam emails. For each of 6 changes, 50 where the change decides the answer and 50 similar "control" emails where it does not.
  3. **Silent scrubber rule**: the person who corrects Argo only says "No. Take {ship}." No reason.
- A second world with a new seed (same company, same rules, new emails) to check that results replicate.
- Both worlds pass the validator.

Some words:
- **Decides:** if you switch the change off, the right answer is different.
- **Control:** a similar email (same kind of cargo, same weeks) where the change does not change the answer. The right answer is always "offer a ship". A system that over-uses a rule (for example, declines every Alexandria email after it reopened) fails the controls.
- **Clean control:** a control email that no change decides at all (`deciding_changes` is empty). Many controls of one change are decided by another change (see "Why controls are not 100%" below). Compare "decides" with the clean controls.
- **Parana decides**, two meanings (both in the generator `sim-ext/generate_course.py`):
  - In the **stream and weekly counts** (30 in ext-1): `changed_by`, the same test as Paul's validator. The calculator's first ship is not the right answer, and the reason is that this ship is a scrubber ship (`hidden_exclusion` = `customer_no_scrubber`).
  - In the **change exams**: `counterfactual`. We take the same email again, switch the Parana rule off, and decide again with the same calculator and the same other rules. If the answer is different, the rule decides. The same test is used for every change and for `deciding_changes`.
- **Hidden rule:** a rule that is never written down (no ballast over 4,500 nm, Maghreb refuses Elbe Trader, Parana refuses scrubber ships).
- **Hidden-rule share:** how many stream emails have an answer that a hidden rule changes.

## What changed compared with Paul's version 1

Full list: `sim-ext/NOTICE.md`. The main points:

| Option | What it does |
|---|---|
| `--out DIR` | where to write |
| `--seed N` | new emails, positions, dates. The ships (company) stay the same |
| `--parana-boost N` | from week 2, more grain cargoes from Brazil and more of them from Parana Grains, until about N stream emails depend on the Parana rule. The rule itself is not changed |
| `--change-exams K` | the change exam files `probes/change_requests.jsonl` and `probes/change_labels.jsonl` |
| `--silent-scrubber` | the Parana correction gives no reason |

The labels of the change exams have the same fields as the other labels, plus `change` (name), `control` (true or false) and `deciding_changes` (every change that decides this email; sometimes more than one, for example a Parana email where the right ship is a new Lindqvist ship).

**History stays Paul's in ext-1.** The boost starts in week 2, so `history/*`, `probes/retention`, ships and documents are identical to Paul's v1 (test `test_history_untouched_by_extras`). The stream is not the same as Paul's: other cargoes means other ships get busy, so later emails differ.

## The numbers

Sources: `data/worlds/<world>/manifest.json` (counts) and `data/worlds/<world>/validation-report.json` (baselines). Paul's column: `argo-sim/data/manifest.json` and `argo-sim/data/validation-report.json`.

### Emails per split

| Split | Paul v1 | ext-1 (seed 20261201) | ext-seed2 (seed 20261202) |
|---|---:|---:|---:|
| history/train | 1,138 | 1,138 | 1,212 |
| history/dev | 238 | 238 | 241 |
| stream/stream | 343 | 331 | 308 |
| probes/weekly | 197 | 189 | 214 |
| probes/retention | 98 | 98 | 89 |
| probes/change (new) | none | 600 | 600 |
| probes/lexicon_probes | 40 | 40 | 40 |

### The Parana rule in the stream

| | Paul v1 | ext-1 | ext-seed2 |
|---|---:|---:|---:|
| Parana rule decides (stream) | 11 | 30 | 32 |
| corrected with the Parana reason (calculator answer, right answer is a ship) | 7 | 17 | 22 |
| Parana rule decides (weekly exam) | 8 | 17 | 24 |
| hidden-rule emails in the stream | 27 of 343 (7.9%) | 47 of 331 (14.2%) | 46 of 308 (14.9%) |
| boost level chosen (grain trade weight, Parana weight) | none | 2, 1.2 | 3.5, 1.2 |

The rest of the "decides" emails are declines: Parana took no ship we have, so the operator just says "decline".
Hidden-rule share stays well under 3 of 10.

Side effect in ext-1 (from `answers_changed_by_rules_vs_calculator`): "Maghreb refuses Elbe Trader" decides 8 stream emails (Paul: 1), the ballast rule 9 (Paul: 15). This is chance: other cargoes, other free ships.

### Change exams (50 decides + 50 control each)

| Change | Period | ext-1 decides / control | ext-seed2 decides / control | Right answer when it decides |
|---|---|---|---|---|
| Alexandria closes | 2 Oct to 4 Nov | 50 / 50 | 50 / 50 | decline |
| Parana takes no scrubber ships | from 8 Oct | 50 / 50 | 50 / 50 | another ship (26 / 36) or decline (24 / 14) |
| Lindqvist: 8 new ships | from 15 Oct | 50 / 50 | 50 / 50 | a new ship |
| Delta Fert blocked | from 22 Oct | 50 / 50 | 50 / 50 | decline |
| EU carbon cost (ETS) | from 29 Oct | 50 / 50 | 50 / 50 | another ship |
| Alexandria reopens | from 5 Nov | 50 / 50 | 50 / 50 | offer a ship (not decline) |
| Alster Bay sold | from 5 Nov | skipped | skipped | none: the ship just leaves the fleet table, no answer depends on it |

All exam emails are dated inside the period of their change, and made with the same calculator and rules as the stream.
EU carbon cost almost never decides by chance, so the generator needed 3,237 tries for 50 such emails in ext-1 (`manifest.json`, `change_exams.eu_ets.tries_decides`).

### Simple strategies (top-1 %, from `validation-report.json`)

Stream:

| Strategy | Paul v1 | ext-1 | ext-seed2 |
|---|---:|---:|---:|
| always decline | 28.3 | 32.3 | 35.4 |
| cheapest ship | 43.7 | 42.0 | 46.8 |
| calculator only (B3) | 78.1 | 69.8 | 76.6 |
| calculator + written rules (B4, ceiling) | 93.3 | 87.0 | 86.7 |

The gap between B3 and B4 is what the context layer can win with written rules. The gap from B4 to 100% comes from hidden rules only: 13.0 points in ext-1 and 13.3 in ext-seed2 (Paul v1: 6.7). So hidden rules matter more now, which is the point.

Change exams, calculator only (B3) and with written rules (B4), ext-1:

| Change | B3 decides | B3 control | B4 decides | B4 control |
|---|---:|---:|---:|---:|
| Alexandria closes | 0.0 | 86.0 | 100.0 | 84.0 |
| Parana no scrubber | 0.0 | 86.0 | 0.0 | 86.0 |
| Lindqvist ships | 84.0 | 90.0 | 92.0 | 96.0 |
| Delta Fert blocked | 0.0 | 92.0 | 100.0 | 98.0 |
| EU carbon cost | 0.0 | 88.0 | 98.0 | 100.0 |
| Alexandria reopens | 96.0 | 92.0 | 98.0 | 94.0 |

How to read it: B3 never gets "decides" right for closures, blocks, Parana and ETS, as it should. B4 knows the written rules, so it fixes everything except Parana (never written). That 0% for Parana is the space for learning from corrections. The calculator already sees the new ships and knows nothing of closures, so Lindqvist and "Alexandria reopens" are hard only for a system that learned something wrong (for example "Alexandria is closed" and never unlearned it). Whole change split: B3 59.5%, B4 87.2% (ext-1); B3 59.8%, B4 85.8% (ext-seed2).

#### Why controls are not 100%

Two reasons:

1. **Many controls are decided by another change.** A control of change A only means "A does not decide it". Another change of the same weeks can still decide it. Mostly this is the 8 new Lindqvist ships: the right answer is a new ship. Counted from `deciding_changes` in `probes/change_labels.jsonl`:

| Change | ext-1: controls decided by another change (of 50) | which other change (emails) | ext-seed2 (of 50) |
|---|---:|---|---:|
| Alexandria closes | 18 | Lindqvist 18, Parana 3 | 21 |
| Parana no scrubber | 16 | Lindqvist 13, Alexandria reopens 3 | 16 |
| Lindqvist ships | 5 | Alexandria reopens 4, ETS 1, Parana 1 | 7 |
| Delta Fert blocked | 29 | Lindqvist 22, Alexandria reopens 8, ETS 3 | 29 |
| EU carbon cost | 25 | Lindqvist 25 | 28 |
| Alexandria reopens | 26 | Lindqvist 25, Parana 1, ETS 1 | 21 |

One email can have two other changes, so the "which" numbers can add up to more than the count. For Parana in ext-1, B3 gets 56.2% of the 16 controls that another change decides and 100% of the 34 clean ones.

2. **Hidden rules act on some clean controls too** (ballast over 4,500 nm, Maghreb refuses Elbe Trader). So B4 on clean controls is still below 100% for some changes (ext-1: Alexandria closes 87.5% of 32, Delta Fert 95.2% of 21, Alexandria reopens 95.8% of 24).

So `argo.eval.metrics` reports, per change and round: decides, decides with only this change, clean controls, and all controls, each with its n. The two rounds (own date, end) are always separate numbers.

### Validation

| World | Result | Checks | File |
|---|---|---:|---|
| ext-1 | passed | 178,379 | `data/worlds/ext-1/validation-report.json` |
| ext-seed2 | passed | 183,353 | `data/worlds/ext-seed2/validation-report.json` |
| Paul's data, our validator | same report as Paul's, byte for byte (129,791 checks) | | test `test_fork_validator_reproduces_paul_report` |

The validator rebuilds each world from its manifest options and compares every file hash, re-checks every label with its own rule code (it does not import the generator), and for the change exams re-checks "decides vs control" from the stored ship evaluations. Same author as the generator: this shows the data is consistent, not that it is commercially true.

## Limits (honest)

- This is our extension, not Paul's v2. Paul has not reviewed it.
- The stream of ext-1 is not Paul's stream, so numbers on ext-1 do not compare one to one with last night's runs on v1.
- Some "decides" emails have more than one deciding change (`deciding_changes`). For a clean per-change score, use only emails where that list has one entry ("decides, only this change" in the scores).
- The file ids of change exam emails are `CHG-0001` and so on. That would tell a system "this is an exam". So the data door shows them with a neutral id (`REQ-90001` for `CHG-0001`) in every public view and in the run logs. Only the eval side maps it back (`Course.hidden_id`).
- Parana "decides" includes declines (24 of 50 in ext-1). "Always decline" gets those right.
- `voyage_estimates` and more nickname questions (from Paul's v2 list) are not built here.

## How to rebuild (one command each, about 10 s)

```bash
.venv/bin/python sim-ext/generate_course.py --out data/worlds/ext-1 --seed 20261201 --parana-boost 30 --change-exams 50 --silent-scrubber
.venv/bin/python sim-ext/generate_course.py --out data/worlds/ext-seed2 --seed 20261202 --parana-boost 30 --change-exams 50 --silent-scrubber
.venv/bin/python sim-ext/validate_course.py data/worlds/ext-1   # writes validation-report.json next to the data
```

The **exam world** `ext-seed3` (same company and rules, new emails; built 27 Nov, validator passed with 181,310
checks) is made the same way with `--out data/worlds/ext-seed3 --seed 20261203`. It is **sealed**: nobody looks at
its emails or answers, and loading it fails unless `scripts/run.py --final` is used (`argo.sim.course.SEALED`,
config `configs/exam.yaml`, test `tests/test_sealed.py`). Every opening is written to `runs/exam_opens.log`.

The output is the same every time (deterministic).

## Message to Paul

```
hi paul, version 2 didnt reach us (the drive zip was the same as version 1), so we built a small extension of your version 1 code in sim-ext/ so we can keep going. argo-sim/ is untouched and the fork makes your v1 files byte for byte when no extras are on.
extras: more emails where the silent Parana rule decides (30 instead of 11 in the stream, by more grain cargoes from Parana Grains, rule unchanged), change exams (6 changes x 50 decides + 50 controls, Alster Bay skipped since nothing depends on it), the silent "No. Take X." correction, and a second world with a new seed.
every change is listed in sim-ext/NOTICE.md, numbers in docs/DATA_EXT.md. could you check if the change exams and controls match what you had in mind for v2? and if v2 exists somewhere, we would still love to have it 🙏
```
