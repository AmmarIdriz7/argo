# NOTICE: this folder is a fork

`sim-ext/` is a copy of Paul's course simulator, **version 1 (19 Nov 2026)**, from `argo-sim/`.
Paul wrote it. The Argo team (Ammar, with Claude) changed it on 21 Nov 2026. It is **not** Paul's version 2.
`argo-sim/` itself is not touched (a test checks that it equals git HEAD).

What is a copy, and how we check it:

| File | State |
|---|---|
| `vendor/` (oracle, v2 templates, reference data) | unchanged copy. `tests/test_sim_ext.py` compares every hash with `argo-sim/vendor/`. |
| `generate_course.py` | changed, list below |
| `validate_course.py` | changed, list below |
| `operator_sim.py` | changed, list below |
| `ruff.toml`, `.gitignore`, `NOTICE.md` | new |

**Faithfulness.** With `--seed 20261201` and no extras, the fork writes the same files as `argo-sim/data`, byte for byte,
`manifest.json` included (test: `test_fork_is_byte_identical_to_paul_v1`). Only `validation-report.json` is not compared
there, because the generator does not write it. The validator writes it, and on a copy of Paul's data the fork's validator
writes Paul's report byte for byte (test: `test_fork_validator_reproduces_paul_report`). No file embeds the output path
(all paths in the manifest are relative), so nothing else needs an exception.

## Every change

`generate_course.py`

1. Command line options: `--out DIR`, `--seed N`, `--parana-boost N`, `--change-exams K`, `--silent-scrubber`.
   Paul's form `generate_course.py OUT_DIR` still works. Default output is `sim-ext/data/` (git-ignored).
2. `--seed` changes the world (emails, positions, dates, fuel prices, news filler, lexicon probes). The fleet (ship
   sizes, hire, fuel use) is always built from Paul's seed 20261201 (`COMPANY_SEED`), so another seed keeps the same company.
   Paul built the fleet from `SEED`; for his seed this is the same thing.
3. Paul's loop body is moved into `make_request()`, and the trade/charterer draw into `pick_trade()`. Same random draws in
   the same order, so the output is unchanged.
4. `simulate()` (Paul's `generate()` loop) also keeps a start-of-day copy of the fleet positions for each stream day.
   It is used only to place change exam emails. It draws no random numbers.
5. `rules_state()` and `decide()` take `off=` (names of stream changes to switch off). Default: nothing off, Paul's rules.
   Used only for the counterfactual "what would the answer be without this change".
6. `--parana-boost N`: from week 2 on (when the Parana rule holds), stream and weekly probe emails draw the grain trade
   from Brazil more often, and Parana Grains more often within that trade. The rule itself is unchanged. The generator
   tries a fixed grid of levels and keeps the one closest to N, as long as hidden-rule emails stay at or below 30% of the
   stream. Note: even the lowest grid level (weight 1) is not Paul's world, because a weighted draw uses the random numbers
   differently from Paul's plain draw.
7. `--change-exams K`: new split `probes/change_requests.jsonl` and `probes/change_labels.jsonl` (ids `CHG-0001`...).
   Exam only, no feedback. For each change, K emails where the change decides and K controls where it does not.
8. Manifest: when any option differs from Paul's defaults, the manifest says `version: argo-ext-1.0` (or
   `argo-ext-1.0-seed<N>`), `synthetic: true`, `not_paul_v2: true`, `built_by`, the options, the Parana counts, the boost
   grid that was tried, and the change exam counts. Paul's fields (counts, periods, file hashes, vendor hashes) stay.

`operator_sim.py`

9. `Operator(data_dir, silent_scrubber=None)`. If `silent_scrubber` is on (read from the manifest by default), the Parana
   scrubber correction is only `No. Take {ship}.` Every other reply is Paul's.
10. Loads change exam labels too, if the file exists.
11. Removed one unused import (`datetime`, `timezone`).

`validate_course.py`

12. Takes the data folder as an argument (default `sim-ext/data`). Regenerates with the options in the manifest.
13. New check section 4b for the change exams: each email is inside the period of its change; the change decides
    exactly when `control` is false (re-derived from the stored per-ship evaluations, without importing the generator);
    `deciding_changes` matches; controls are offers; nothing hidden is in the request.
14. Checks that the operator's Parana correction is silent when the option is on.
15. Adds the change exam split to the baselines, and per change "decides" vs "control" baselines. These extra report
    sections appear only for extended data, so Paul's data still gets Paul's report.

`operator_sim.py`, later changes (fresh start, 28 and 29 Nov 2026)

16. `Operator(data_dir, silent_scrubber=None, explain=False)`. `explain=True` says the rule of every correction in one
    fixed sentence with a key ("Customer rule for X:", "Port rule for X:", "House rule:"); `explain="plain"` says the
    same sentences without the key. Off (the default) gives Paul's replies, checked against a frozen copy
    (`tests/test_operator_explain.py`). The validator never sets it.
17. With `explain` only: a wrong "decline" on an email that a ship can do, to a port whose closure ended before the
    email came, says that the port has reopened ("Port rule for Alexandria: the port has reopened. We can do this one
    with X."). The reason code stays `should_offer`.
