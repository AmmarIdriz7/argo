"""scripts/polite.py: wait for free memory before a heavy command, and the checks for the night. No model."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import polite  # noqa: E402


def reader(values):
    """A fake memory reader: gives the values one by one, then repeats the last one."""
    it = iter(values)
    last = [values[-1]]

    def read():
        last[0] = next(it, last[0])
        return last[0]

    return read


def test_no_wait_when_memory_is_free():
    slept = []
    assert polite.wait_for_memory(2.5, 600, read=reader([4.0]), sleep=slept.append) == 0.0
    assert slept == []


def test_waits_until_memory_is_free():
    # 1.0, 2.0 are too low, 3.0 is enough: two sleeps of 30 s, by hand 60 s
    slept = []
    assert polite.wait_for_memory(2.5, 600, read=reader([1.0, 2.0, 3.0]), sleep=slept.append, step_s=30) == 60.0
    assert slept == [30, 30]


def test_gives_up_after_max_wait():
    # never enough: sleeps at 0, 30, 60 s waited, then 90 >= 90 stops. Three sleeps, result None.
    slept = []
    assert polite.wait_for_memory(2.5, 90, read=reader([1.0]), sleep=slept.append, step_s=30) is None
    assert slept == [30, 30, 30]


def test_power_reads_pmset():
    on_battery = "Now drawing from 'Battery Power'\n -InternalBattery-0 (id=1)\t98%; discharging; 18:36 remaining"
    on_charger = "Now drawing from 'AC Power'\n -InternalBattery-0 (id=1)\t100%; charged; 0:00 remaining"
    assert polite.power(on_battery) == (False, 98)
    assert polite.power(on_charger) == (True, 100)
    assert polite.power("") == (False, None)


def test_ready_lines_before_a_model_job():
    # nothing runs yet: 8.0 GB needed (4.75 model peak + 1.5 guard line + 1.5 demo = 7.75, rounded up)
    lines = polite.ready_lines(free_gb=4.9, on_ac=False, percent=98, awake=True, model_job=False)
    assert [ok for ok, _ in lines] == [False, False, True, True]
    assert "4.9 GB free, need 8.0 GB" in lines[0][1]
    assert "ON BATTERY" in lines[1][1] and "98%" in lines[1][1]
    assert all(ok for ok, _ in polite.ready_lines(8.2, True, 100, True, False))


def test_ready_lines_beside_a_running_model_job():
    # the model is loaded already: 3.0 GB needed (1.5 guard line + 1.5 demo)
    assert polite.ready_lines(3.4, True, 100, True, True)[0][0] is True
    assert polite.ready_lines(2.9, True, 100, True, True)[0][0] is False


def test_main_runs_the_command_and_passes_its_exit_code():
    assert polite.main(["--min-free-gb", "0", "--", sys.executable, "-c", "raise SystemExit(7)"]) == 7


def test_main_gives_up_without_running(tmp_path):
    marker = tmp_path / "ran"
    code = polite.main(["--min-free-gb", "100000", "--max-wait", "0", "--", sys.executable, "-c",
                        f"open({str(marker)!r}, 'w')"])  # fmt: skip
    assert code == polite.TEMPFAIL and not marker.exists()
