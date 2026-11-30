"""scripts/sw_pack.py: the parts without files. Each expected value is written by hand."""

from __future__ import annotations

import importlib.util
from datetime import datetime
from pathlib import Path

from argo.config import REPO

spec = importlib.util.spec_from_file_location("sw_pack", REPO / "scripts" / "sw_pack.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

SUMMARY = {
    "mails": {
        "A-norep": {"total": {"delta_right": 81, "safe_broken": 5, "corrections": 15}},
        "frozen": {"total": {"delta_right": 26, "safe_broken": 1, "corrections": 66}},
        "not-in-the-list": {"total": {"delta_right": 1, "safe_broken": 1, "corrections": 1}},
    },
    "history": {"A-norep": {"4": {"balanced": 0.785}, "8": {"balanced": 0.8883}}, "frozen": {"0": {"balanced": 0.98}}},
    "main_night": {"fresh-r2-ext1-1": {"delta_right": 88, "safe_broken": 1, "corrections": 4}},
}


def test_runs_table_has_one_row_per_known_run_in_the_fixed_order():
    table, n = P.runs_table(SUMMARY)
    rows = table.split("\n")
    assert n == 2  # the run that is not in ROWS is left out, the main night's row is not counted
    assert rows[2] == "| **frozen** | the base, no training in the 8 weeks | 26 | 1 | 66 | 98.0% |"
    assert rows[3] == "| **A-norep** | 40 desks, no replay | 81 | 5 | 15 | 88.8% |"  # week 8, not week 4
    assert rows[4] == "| main night R2: notes | another system | 88 | 1 | 4 | – |"
    assert len(rows) == 5


def test_state_names_what_is_still_running():
    now = datetime(2026, 11, 29, 23, 50)
    done = {"ages-eval", "A-replay-s1-eval-quick"}
    text = P.state_text(13, done, now)
    assert "Packed on 29 Nov 2026, 23:50" in text
    assert "13 runs on the test weeks" in text
    assert "the ship-age test" not in text
    assert "the 40-desk run with replay and yes/no answers only" in text
    assert "the long test" in text
    everything = {marker for marker, _ in P.LATE} | set(P.LONG_TESTS)
    assert P.state_text(15, everything, now).endswith("Every planned step is done.")


def test_clean_takes_the_machine_out_of_a_record():
    record = f'{{"out": "{REPO}/runs/x", "model": "{Path.home()}/.cache/m"}}'.encode()
    assert P.clean(record) == b'{"out": "<repo>/runs/x", "model": "~/.cache/m"}'
