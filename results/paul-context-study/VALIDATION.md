# Validation status

- New diagnostic tests: 4 passed.
- Repository lint: `ruff check .` passed.
- Full repository pytest attempt: 333 passed, 3 failed; stopped at maxfail=3. **Not fully green.** Failures are in the existing `tests/test_fresh_night.py`: `test_1_plain_night_walks_every_step`, `test_a_dry_night_cannot_load_a_model`, `test_3_second_round_resumes_with_weak_shapes`. The dry night did not produce expected practice/gate files. Their cause is not resolved. No night-run implementation was changed for this experiment.
- Guarded real inference completed with exit 0; peak tracked memory 3.52 GB. See guard.jsonl.
- 2,060 saved unique model calls. No paid API and no sealed exam access.
- Earlier attempts at full tests exposed missing environment dependencies and local world data; these were supplied before the attempt reported above.

Paul explicitly requested a pushed interim result before further work. This branch records the remaining test failures instead of claiming all checks passed.
