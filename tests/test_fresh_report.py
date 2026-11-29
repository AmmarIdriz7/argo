"""scripts/fresh_report.py and scripts/fresh_figures.py (build design 1.10, 5.7 H4): the morning report is ALWAYS
written, also when every piece is missing, and it says what did not run and why. No model is loaded."""

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fresh_figures as figs  # noqa: E402
import fresh_funnel as ff  # noqa: E402
import fresh_nightlib as nl  # noqa: E402
import fresh_report as fr  # noqa: E402
import fresh_scores as fs  # noqa: E402

from test_fresh_scores import fake_run, hand_run, needs_world  # noqa: E402

PARTS = ("## 1. Does it work?", "## 2. The ladder", "## 3. The six proofs", "## 4. Per kind of rule",
         "## 5. Solution 1 against solution 2", "## 6. What still fails", "## 7. One line per try",
         "## 8. What ran and what did not")  # fmt: skip


@pytest.fixture
def roots(tmp_path, monkeypatch):
    """Temporary results, runs and night folders, and the env vars that point at them."""
    results, runs, night = tmp_path / "results", tmp_path / "runs", tmp_path / "night"
    monkeypatch.setenv("FRESH_RESULTS", str(results))
    monkeypatch.setenv("FRESH_RUNS", str(runs))
    monkeypatch.setenv("FRESH_NIGHT_DIR", str(night))
    monkeypatch.delenv("FRESH_FAKE", raising=False)
    return results, runs, night


def status(night: Path, *lines: tuple[str, str, str, str]) -> None:
    """Write NIGHT/STATUS.md in the format of scripts/fresh_nightlib.py: (step, state, minutes, main number)."""
    night.mkdir(parents=True, exist_ok=True)
    rows = [f"| 28 Nov 23:{i:02d} | {step} | {state} | {minutes} | {number} |" for i, (step, state, minutes, number) in enumerate(lines)]
    (night / "STATUS.md").write_text(nl.STATUS_HEAD + "\n".join(rows) + "\n")


def gate(results: Path, gate_id: str, letter: str, rnd: int, passed: bool, numbers: dict, **more) -> None:
    (results / "gates" / gate_id).mkdir(parents=True, exist_ok=True)
    d = {"gate": letter, "run_id": gate_id, "round": rnd, "passed": passed, "forced": None, "numbers": numbers,
         "system": "F-GIVEN", **more}  # fmt: skip
    (results / "gates" / gate_id / "result.json").write_text(json.dumps(d))


def write_report(roots) -> str:
    assert fr.main([]) == 0
    return (roots[0] / "REPORT.md").read_text()


def row_of(text: str, start: str) -> str:
    """The table line of the report that starts with `start`."""
    return next(line for line in text.splitlines() if line.startswith(start))


# ---------------------------------------------------------------- every piece missing


def test_the_report_is_written_with_every_piece_missing(roots):
    text = write_report(roots)
    for part in PARTS:
        assert part in text
    assert nl.FALLBACK_MARK not in text  # this is the real report, the fallback may never overwrite it
    assert "scores.json` is missing" in text
    assert "**No verdict: the main run R4 (`fresh-r4-ext1-1`) did not run" in text
    # every row of the ladder says "did not run": no number, and never a 0
    for name in ("Calculator (B3)", "R1 (", "R2 (", "R3 (", "R4 (", "R5 (", "R4file ("):
        row = row_of(text, f"| {name}")
        assert row.count("did not run") >= 4 and not re.search(r"\d+ of \d+", row) and "| 0 |" not in row
    assert "0 of 98" not in text and "0 of 231" not in text
    # part 8 lists every step of the night as "did not run"
    for step in nl.steps():
        if step["name"] != "report":
            assert "did not run" in row_of(text, f"| `{step['name']}` |")
    assert "status file" in text and "is missing or empty" in text
    assert "history/dev" in text  # the smoke step is named as a run on old emails


def test_all_four_scripts_exit_0_with_empty_folders(roots, tmp_path):
    assert fs.main(["--calculator-run", str(tmp_path / "no-b3"), "--config", str(tmp_path / "no.yaml")]) == 0
    assert ff.main(["--run", "fresh-r4-ext1-1"]) == 0
    assert figs.main([]) == 0
    assert fr.main([]) == 0
    index = json.loads((roots[0] / "figures" / "index.json").read_text())
    assert index["figures"] == [] and {x["name"] for x in index["not_drawn"]} >= {"ladder", "weekly", "gate_c"}
    text = (roots[0] / "REPORT.md").read_text()
    assert "Chart not drawn: no learning run (R1 to R4) has numbers." in text
    assert "the calculator run" in row_of(text, "| Calculator (B3)")  # the reason the calculator row is missing


# ---------------------------------------------------------------- only STATUS.md


def test_the_report_from_status_md_alone_lists_every_state_with_its_reason(roots):
    _results, _runs, night = roots
    status(
        night,
        ("preflight", "done", "1", "11 PASS, 0 FAIL, 0 SKIP"),
        ("fresh-gateb-ext1-0", "done", "22", "delta 10/26, safe 136/140, lines q1 0.8 q2 0.7, passed"),
        ("fresh-practice-ext1-1", "killed", "31", "the memory guard stopped it (exit 137)"),
        ("fresh-practice-ext1-1b", "done", "40", "3000 cases, 35 min training, 2 dropped as too long"),
        ("fresh-r4-ext1-1", "failed", "12", "KeyError: 'week'"),
        ("fresh-r3-ext1-1", "timeout", "150", "stopped after 9000 s by the time limit"),
        ("fresh-r5-ext1-1", "skipped (time limit of the night)", "0", "-"),
        ("fresh-r2-ext1-1", "cut (does not fit the night)", "0", "-"),
        ("fresh-r1-ext1-1", "retried", "55", "stream right 285/331"),
    )
    text = write_report(roots)
    # part 1: the reason of the main run comes from STATUS.md
    assert "the main run R4 (`fresh-r4-ext1-1`) did not run: failed: KeyError: 'week'" in text
    # part 2: each missing run with its own reason
    assert "timeout: stopped after 9000 s by the time limit" in row_of(text, "| R3 (")
    assert "skipped (time limit of the night)" in row_of(text, "| R5 (")
    assert "cut (does not fit the night)" in row_of(text, "| R2 (")
    assert "not part of this night" in row_of(text, "| R4file (")  # since 29 Nov (PLAN_CENTRAL.md 6.6)
    # part 7: kills, time limits, crashes, skipped and cut steps, each once with its reason
    for line in ("- `fresh-practice-ext1-1`: killed: the memory guard stopped it (exit 137) (31 min)",
                 "- `fresh-r4-ext1-1`: failed: KeyError: 'week' (12 min)",
                 "- `fresh-r3-ext1-1`: timeout: stopped after 9000 s by the time limit (150 min)",
                 "- `fresh-r5-ext1-1`: skipped (time limit of the night) (0 min)",
                 "- `fresh-r2-ext1-1`: cut (does not fit the night) (0 min)"):  # fmt: skip
        assert line in text
    # part 8: every step with its state
    assert "| ran | 22 |" in row_of(text, "| `fresh-gateb-ext1-0` |")
    assert "killed by the memory guard" in row_of(text, "| `fresh-practice-ext1-1` |")
    assert "timed out" in row_of(text, "| `fresh-r3-ext1-1` |")
    assert "| failed | 12 | KeyError: 'week' |" in row_of(text, "| `fresh-r4-ext1-1` |")
    assert "skipped (time limit of the night)" in row_of(text, "| `fresh-r5-ext1-1` |")
    assert "cut (does not fit the night)" in row_of(text, "| `fresh-r2-ext1-1` |")
    assert "ran after a second try" in row_of(text, "| `fresh-r1-ext1-1` |")
    assert "extra step" in row_of(text, "| `fresh-practice-ext1-1b` |")  # the changed second try after the kill
    assert "did not run" in row_of(text, "| `fresh-gatec-ext1-0` |")  # a step of the night with no status line
    assert "| `fresh-noteout-ext1-1` |" not in text  # not part of the night since 29 Nov (PLAN_CENTRAL.md 6.6)
    # part 6 names the steps that still fail; a step whose second try "<id>b" ran fine is not one of them
    assert "**Step `fresh-r3-ext1-1` timed out" in text and "**Step `fresh-r4-ext1-1` failed" in text
    assert "**Step `fresh-practice-ext1-1` killed" not in text


def test_a_failed_step_whose_second_try_also_failed_stays_in_part_6(roots):
    status(roots[2], ("fresh-r2-ext1-1", "failed", "3", "crashed"), ("fresh-r2-ext1-1b", "done", "60", "delta 95/98"),
           ("fresh-r3-ext1-1", "killed", "9", "the memory guard stopped it"),
           ("fresh-r3-ext1-1b", "killed", "9", "the memory guard stopped it again"))  # fmt: skip
    text = write_report(roots)
    assert "**Step `fresh-r2-ext1-1` failed" not in text  # its second try ran
    assert "**Step `fresh-r3-ext1-1` killed" in text and "**Step `fresh-r3-ext1-1b` killed" in text
    assert "- `fresh-r2-ext1-1`: failed: crashed (3 min)" in text  # part 7 still has the line of the first try


def test_a_restart_line_skipped_done_does_not_hide_the_real_state(roots):
    status(roots[2], ("fresh-r3-ext1-1", "timeout", "150", "stopped by the time limit"),
           ("fresh-r3-ext1-1", "skipped (done)", "0", "-"))  # fmt: skip
    text = write_report(roots)
    assert "timeout: stopped by the time limit" in row_of(text, "| R3 (")


def test_limited_mode_and_the_cut_list_are_given_as_reasons(roots):
    results, _runs, night = roots
    results.mkdir(parents=True)
    (results / "chosen.json").write_text(json.dumps({"adapter": None, "thresholds": {"q1": 0.8, "q2": 0.7}, "round": 3,
                                                     "mode": "limited", "why": "best gate C (41 of 98), bar missed"}))  # fmt: skip
    status(night, ("choose", "done", "0", "mode limited, round 3: best gate C (41 of 98), bar missed"))
    night.joinpath("plan.json").write_text(json.dumps({"cut": ["fresh-noteout-ext1-1"], "note": "projected"}))
    text = write_report(roots)
    # since 29 Nov limited mode skips no run (decision 14 of 28 Nov): a run without a status line was not reached
    assert "the night did not reach it" in row_of(text, "| R3 (") and "only R4 and R1" not in text
    assert "mode `limited`, round 3, why: best gate C (41 of 98), bar missed" in text
    assert "cut to fit the night" in text and "cut to fit the time: fresh-noteout-ext1-1" in text
    assert "the night did not reach it" in row_of(text, "| R4 (")


# ---------------------------------------------------------------- a half-written run folder


@needs_world
def test_a_half_written_run_gives_no_verdict(roots, tmp_path):
    results, runs, night = roots
    hand_run(runs, "fresh-r4-ext1-1", system="F-R4", finished=False)
    status(night, ("fresh-r4-ext1-1", "timeout", "150", "stopped after 9000 s by the time limit"))
    assert fs.main(["--calculator-run", str(tmp_path / "no-b3")]) == 0
    text = write_report(roots)
    assert "**No verdict yet: the main run R4 (`fresh-r4-ext1-1`) is not finished" in text
    assert "timeout: stopped after 9000 s by the time limit" in text
    assert "1 of 2 (too few to trust) delta emails right" in text  # what it had so far, with its n
    assert "not finished" in row_of(text, "| R4 (")
    assert "did not finish" in text  # part 6 names it with a next step


@needs_world
def test_a_second_try_of_a_night_run_is_part_of_the_night(roots, tmp_path):
    """A half-written second try "<id>b" (after a guard kill) without a status line yet, e.g. the report is made by
    hand while it runs. It belongs to the night like <id>: the reason must not say "not part of this night"."""
    results, runs, night = roots
    hand_run(runs, "fresh-r3-ext1-1b", system="F-R3", finished=False)
    status(night, ("choose", "done", "0", "mode full, round 1: passed gate C in round 1"))
    assert fs.main(["--calculator-run", str(tmp_path / "no-b3")]) == 0
    r3 = row_of(write_report(roots), "| R3 (")
    assert "not finished" in r3 and "the night did not reach it" in r3 and "not part of this night" not in r3


# ---------------------------------------------------------------- a night with results


@pytest.fixture(scope="module")
def night_with_runs(tmp_path_factory):
    """Two fake runs over the 8 test weeks. The report goes by the run id, so the run that plays "R4" here is
    made with F-R2 (no weekly training: that code belongs to another package and has its own tests)."""
    root = tmp_path_factory.mktemp("report")
    fake_run(root / "runs", root / "results", "fresh-r4-ext1-1", "F-R2")
    fake_run(root / "runs", root / "results", "fresh-r1-ext1-1", "F-R1")
    return root


@needs_world
def test_the_full_chain_scores_funnel_figures_report(night_with_runs, monkeypatch):
    root = night_with_runs
    results, runs, night = root / "results", root / "runs", root / "night"
    monkeypatch.setenv("FRESH_RESULTS", str(results))
    monkeypatch.setenv("FRESH_RUNS", str(runs))
    monkeypatch.setenv("FRESH_NIGHT_DIR", str(night))
    gate(results, "fresh-gatec-ext1-0", "C", 0, False, {"delta_right": 30, "delta_n": 98, "safe_broken": 20, "safe_n": 231})
    gate(results, "fresh-gatea-ext1-1", "A", 1, True, {"catch": 0.93, "false_no": 0.02, "n": 600,
         "by_shape": {"port_closed": 0.95, "scrubber": 0.85, "other_ship": 0.98}})  # fmt: skip
    gate(results, "fresh-gatec-ext1-1", "C", 1, True, {"delta_right": 70, "delta_n": 98, "safe_broken": 3, "safe_n": 231})
    status(night, ("fresh-r4-ext1-1", "done", "70", "delta 95/98, safe broken 0/231"),
           ("fresh-r3-ext1-1", "skipped (time limit of the night)", "0", "-"))  # fmt: skip
    night.joinpath("smoke.json").write_text(json.dumps({"sec_per_question": 0.3, "sec_per_train_step": 0.6,
                                                        "sec_model_load": 12.0, "failed": None}))  # fmt: skip
    assert fs.main([]) == 0
    assert ff.main(["--run", "fresh-r4-ext1-1"]) == 0
    assert figs.main([]) == 0
    assert fr.main([]) == 0
    text = (results / "REPORT.md").read_text()

    for part in PARTS:
        assert part in text
    # 1. the verdict, with n. The numbers of the fake runs, with the old notes on the cards from the start
    # (fresh.cards.history_notes) and without the named-ship emails (out since 28 Nov): R4 (an F-R2 run)
    # 20 + 20 + 14 + 27 + 9 = 90 of 91, operator-only 27 + 9 = 36 of 37; R1 20 + 20 + 14 + 8 = 62, operator-only 8
    # (the ballast rule from the old notes)
    assert "**Yes, it works by the bar of plan 5.** Main run R4 (`fresh-r4-ext1-1`): 90 of 91 delta emails right, " \
           "0 of 231 safe emails broken, 36 of 37 of the emails that only the operator can teach." in text
    # 2. the ladder: numbers with n, the filing label, and a missing run with its reason (not a 0)
    r4 = row_of(text, "| R4 (")
    assert "| filing by key (given) | 90 of 91 | 231 of 231 | 36 of 37 | finished |" in r4
    assert "| 62 of 91 | 231 of 231 | 8 of 37 | finished |" in row_of(text, "| R1 (")
    r3 = row_of(text, "| R3 (")
    assert r3.count("did not run") == 4 and "skipped (time limit of the night)" in r3 and " of 91" not in r3
    calc = row_of(text, "| Calculator (B3)")
    if (ROOT / "runs/ext1-b3-full/log.jsonl").exists():
        assert "| 0 of 91 | 231 of 231 | 0 of 37 |" in calc and "runs/ext1-b3-full/log.jsonl" in calc
    else:
        assert "did not run" in calc
    # 3. the proofs carry their numbers and their charts
    assert "no scrubber ships (Parana): 0 of 1 (too few to trust) up to and with the first correction (week 3), " \
           "then 27 of 27" in text
    assert "Chart: `figures/before_after.png`." in text and "Chart: `figures/weekly.png`." in text
    assert "Chart: `figures/ladder.png`." in text
    assert "Calculator, from the ship tables: closed port 0 of 15" in text  # the B3 grid needs no run
    assert "(`fresh-noteout-ext1-1`) did not run" in text
    # 4. per kind, the funnel and the course words
    assert "| no scrubber ships (Parana) | the operator | 27 of 28 | 1 | took the calculator's ship once |" in text
    assert "| blocked customer | memo | 14 of 14 (too few to trust) | 0 |" in text
    assert "**What makes the delta hard (the funnel).** Of 91 delta emails: could know 90, filed right 90, found 90, " \
           "asked 90, right 90." in text
    assert "The memory takes its own notes" in text and "The loop that practices the hard cases" in text
    # 5. solution 1 from its gate file, solution 2 did not run
    assert "Solution 1 (two yes/no questions): 70 of 98 delta emails right, 3 of 231 safe emails broken, passed" in text
    assert "Solution 2 (one prompt with all ships): did not run" in text
    # 7. one line per try
    assert "- Gate C round 0 (`fresh-gatec-ext1-0`): delta 30/98, safe broken 20/231, not passed." in text
    assert "- Run `fresh-r4-ext1-1` (F-R2, filing by key (given), finished): 90 of 91 delta right" in text
    # 8. states from STATUS.md and from the files, the smoke step named as a run on old emails
    assert "| ran | 70 | delta 95/98, safe broken 0/231 |" in row_of(text, "| `fresh-r4-ext1-1` |")
    assert "ran (its result file is there, no status line)" in row_of(text, "| `fresh-r1-ext1-1` |")
    assert "**The smoke step** is a short run on old emails (`history/dev`" in text and "0.3 s per question" in text
    assert "B4 and B5" in text and "| B4" not in text and "| B5" not in text

    # the figures: one chart per file, the calculator in every caption or value, and the index
    index = json.loads((results / "figures" / "index.json").read_text())
    names = {f["name"] for f in index["figures"]}
    assert {"ladder", "weekly", "before_after", "grid_r4", "grid_r1", "practice", "gate_c"} <= names
    assert all(Path(f["file"]).stat().st_size > 2000 for f in index["figures"])
    assert all("alculator" in f["caption"] for f in index["figures"])
    assert {x["name"] for x in index["not_drawn"]} == {"replay"}  # neither R3 nor R5 ran
    ladder = next(f for f in index["figures"] if f["name"] == "ladder")
    bars = {b["bar"]: b for b in ladder["values"]}
    assert bars["r4"]["delta_right"] == 90 and bars["r1"]["delta_right"] == 62
    assert bars["r2"] == {"bar": "r2", "state": "did not run"} and bars["r3"]["state"] == "did not run"  # not drawn as 0


# ---------------------------------------------------------------- labels, hand-made scores


def scores_file(results: Path, runs: dict, calculator: dict | None = None, **more) -> None:
    results.mkdir(parents=True, exist_ok=True)
    (results / "scores.json").write_text(json.dumps({"runs": runs, "left_out": [{"run": "fresh-b4-ext1-1",
                                         "why": "system B4 is not part of the fresh start"}],
                                         "calculator": calculator or {"state": "did not run", "why": "no b3 run"},
                                         **more}))  # fmt: skip


def run_scores(delta_right: int, filing: str, state: str = "finished", broken: int = 0) -> dict:
    kinds = {"parana_scrubber": {"right": delta_right, "n": 98, "too_few": False}}
    return {"state": state, "system": "F-R4", "filing_label": fs.FILING_LABELS[filing], "file": "runs/x/log.jsonl",
            "stream": {"delta_right": delta_right, "delta_n": 98, "safe_broken": broken, "safe_n": 231},
            "operator_only": {"right": min(delta_right, 44), "n": 44, "too_few": False}, "by_kind": kinds,
            "works": fs.works({"delta_right": delta_right, "safe_broken": broken,
                               "by_kind": {"parana_scrubber": {"right": min(delta_right, 44)}}}, fs.WORKS_BAR, state == "finished"),
            "weeks_played": 8}  # fmt: skip


def test_the_filing_labels_and_the_no_verdict(roots):
    scores_file(roots[0], {"fresh-r4-ext1-1": run_scores(40, "key", broken=9), "fresh-r4file-ext1-1": run_scores(33, "model")})
    text = write_report(roots)
    assert "| filing by key (given) | 40 of 98 |" in row_of(text, "| R4 (")
    assert "| filing by the model | 33 of 98 |" in row_of(text, "| R4file (")
    assert "**No, it does not work yet by the bar of plan 5** (too few delta emails right, too many safe emails broken)" in text
    # part 6: what fails, each with a next step
    assert "**no scrubber ships (Parana)** in R4: only 40 of 98 right" in text and "Next step:" in text
    assert "**Safe emails** in R4: 9 of 231 broken, over the bar of 6" in text
    assert "Left out of every score:** `fresh-b4-ext1-1` (system B4 is not part of the fresh start)" in text


def test_a_second_try_after_a_guard_kill_is_the_run_that_counts(roots):
    scores_file(roots[0], {"fresh-r4-ext1-1": {"state": "did not run", "why": "no answered email"},
                           "fresh-r4-ext1-1b": run_scores(60, "key")})  # fmt: skip
    text = write_report(roots)
    assert "R4 (`fresh-r4-ext1-1b`)" in text and "| 60 of 98 |" in row_of(text, "| R4 (")


def test_a_dry_run_is_named_as_a_dry_run(roots, monkeypatch):
    monkeypatch.setenv("FRESH_FAKE", "1")  # the one switch of a dry night
    scores_file(roots[0], {"dry-fresh-r4-ext1-1": run_scores(95, "key"), "fresh-r4-ext1-1": run_scores(12, "key")}, dry=True)
    text = write_report(roots)
    assert "DRY RUN" in text and "| `dry-fresh-r1-ext1-1` |" in text  # the step list uses the dry ids
    assert "Main run R4 (`dry-fresh-r4-ext1-1`): 95 of 98" in text
    assert "12 of 98" not in text and "**Not used:** 1 real run or gate result" in text  # a real run is not mixed in
    monkeypatch.delenv("FRESH_FAKE")
    assert fr.main(["--dry"]) == 0  # the explicit flag does the same
    assert "DRY RUN" in (roots[0] / "REPORT.md").read_text()


def test_a_leftover_dry_run_never_gets_into_the_real_report(roots):
    """The rehearsal (FRESH_FAKE=1) leaves dry-fresh-* folders in the same runs folder. The real report of the
    night after must not take a finished dry R4 for the real R4 that was killed, and must show no dry banner."""
    results, runs, night = roots
    scores_file(results, {"fresh-r4-ext1-1": run_scores(51, "key", state="not finished"),
                          "dry-fresh-r4-ext1-1": run_scores(95, "key"),
                          "dry-fresh-r3-ext1-1": run_scores(90, "key")})  # fmt: skip
    gate(results, "dry-fresh-gatec-ext1-1", "C", 1, True, {"delta_right": 97, "delta_n": 98, "safe_broken": 0, "safe_n": 231})
    for name in ("dry-fresh-practice-ext1-1", "fresh-practice-ext1-1"):
        (runs / name).mkdir(parents=True)
        (runs / name / "done.json").write_text(json.dumps({"round": 1, "cases": 3000, "seconds": 600}))
    status(night, ("fresh-r4-ext1-1", "killed", "40", "the memory guard stopped it"))
    text = write_report(roots)
    assert "DRY RUN" not in text
    assert "**No verdict yet: the main run R4 (`fresh-r4-ext1-1`) is not finished" in text
    assert "Yes, it works" not in text and "95 of 98" not in text and "90 of 98" not in text and "97 of 98" not in text
    assert "did not run" in row_of(text, "| R3 (`fresh-r3-ext1-1`)")  # not the dry R3
    assert "| `fresh-r4-ext1-1` |" in text and "| `dry-fresh-r4-ext1-1` |" not in text  # the step table keeps real ids
    assert "**Not used:** 3 dry (fake model) run or gate result" in text
    assert "- Practice `fresh-practice-ext1-1`" in text and "- Practice `dry-fresh-practice-ext1-1`" not in text
    index = figs.make_figures(results)  # the charts keep the same wall
    bars = {b["bar"]: b for b in next(f for f in index["figures"] if f["name"] == "ladder")["values"]}
    assert bars["r4"]["run"] == "fresh-r4-ext1-1" and bars["r3"] == {"bar": "r3", "state": "did not run"}
    assert "gate_c" not in {f["name"] for f in index["figures"]}  # the only gate file is a dry one


def test_a_run_that_could_not_be_scored_is_not_written_as_did_not_run(roots):
    scores_file(roots[0], {"fresh-r4-ext1-1": {"state": fs.COULD_NOT, "why": "JSONDecodeError: line 1", "run": "fresh-r4-ext1-1"},
                           "fresh-r1-ext1-1": run_scores(54, "key")})  # fmt: skip
    text = write_report(roots)
    assert "**No verdict: the main run R4 (`fresh-r4-ext1-1`) could not be scored: JSONDecodeError: line 1" in text
    r4 = row_of(text, "| R4 (")
    assert r4.count("could not be scored") == 4 and "did not run: JSONDecodeError" not in text
    assert "R4 could not be scored" in text  # proof 3


@needs_world
def test_a_killed_main_run_with_a_half_written_filing_file_keeps_its_numbers(roots, tmp_path):
    results, runs, night = roots
    run_dir = hand_run(runs, "fresh-r4-ext1-1", system="F-R4", finished=False)
    (run_dir / "filing.jsonl").write_text('{"request_id": "REQ-01609", "sent')  # killed while this line was written
    assert fs.main(["--calculator-run", str(tmp_path / "no-b3")]) == 0
    text = write_report(roots)
    assert "**No verdict yet: the main run R4 (`fresh-r4-ext1-1`) is not finished" in text
    assert "1 of 2 (too few to trust) delta emails right" in text and "| 1 of 2 (too few to trust) |" in row_of(text, "| R4 (")
    assert "could not be scored" not in text
    assert "1 half-written line of `filing.jsonl` left out" in text


def test_a_part_that_could_not_be_scored_is_named_and_the_rest_is_kept(roots):
    s = {**run_scores(60, "key"), "repeats": None, "grid": None, "before_after": None,
         "errors": {"repeats": "KeyError: 'week'", "before_after": "ValueError: bad row"}}  # fmt: skip
    scores_file(roots[0], {"fresh-r4-ext1-1": s})
    text = write_report(roots)
    assert "**Yes, it works by the bar of plan 5.** Main run R4 (`fresh-r4-ext1-1`): 60 of 98" in text
    assert "This part could not be scored (KeyError: 'week')" in text and "say a rule again 0 times" not in text
    assert "this part could not be scored (ValueError: bad row)" in text  # proof 1
    assert "**Part `repeats` of R4 could not be scored**: KeyError: 'week'" in text  # part 6


def test_proof_3_marks_a_run_that_did_not_finish(roots):
    scores_file(roots[0], {"fresh-r1-ext1-1": run_scores(54, "key"), "fresh-r2-ext1-1": run_scores(95, "key"),
                           "fresh-r4-ext1-1": run_scores(51, "key", state="not finished")})  # fmt: skip
    text = write_report(roots)
    assert "R1 54 of 98, R2 95 of 98, R3 did not run, R4 51 of 98 (not finished)." in text


def test_the_gate_c_bar_comes_from_the_config_not_from_fixed_text(roots):
    results = roots[0]
    scores_file(results, {}, gate_c_bar={"delta_min": 70, "safe_broken_max": 3}, bars_from="configs/other.yaml")
    gate(results, "fresh-gatec-ext1-0", "C", 0, False, {"delta_right": 30, "delta_n": 98, "safe_broken": 20, "safe_n": 231})
    text = write_report(roots)
    assert "The bar: at least 70 delta emails right, at most 3 safe emails broken (config key `fresh.gates.c`" in text
    assert "`configs/other.yaml`" in text and "at least 59" not in text
    caption = next(f for f in figs.make_figures(results)["figures"] if f["name"] == "gate_c")["caption"]
    assert "at least 70 delta emails right and at most 3 safe emails broken" in caption and "configs/other.yaml" in caption
    # without scores.json the bar is read from the config itself (59 and 6 today)
    (results / "scores.json").unlink()
    text = write_report(roots)
    assert "The bar: at least 59 delta emails right, at most 6 safe emails broken" in text and "fresh_look.yaml" in text


def test_isolation_has_its_sentence_and_gate_runs_are_not_listed_as_runs(roots):
    gate_run = {**run_scores(0, "key"), "stream": {"delta_right": 0, "delta_n": 0, "safe_broken": 0, "safe_n": 0}}
    scores_file(roots[0], {"fresh-r1-ext1-1": run_scores(54, "key"), "fresh-gateb-ext1-0": gate_run,
                           "fresh-s2gatec-ext1-1": run_scores(61, "key")})  # fmt: skip
    text = write_report(roots)
    assert "**Isolation** (plan 9.3). The base model is frozen all night" in text
    assert "R1 (`fresh-r1-ext1-1`) got 54 of 98 delta emails right" in text
    assert "- Run `fresh-r1-ext1-1`" in text
    assert "- Run `fresh-gateb-ext1-0`" not in text and "- Run `fresh-s2gatec-ext1-1`" not in text and "0 of 0" not in text
    assert "- Gate runs (`fresh-gateb-ext1-0`, `fresh-s2gatec-ext1-1`) are not listed as runs" in text
    scores_file(roots[0], {})
    assert "**Isolation** (plan 9.3)" in write_report(roots) and "R1 (`fresh-r1-ext1-1`) did not run" in write_report(roots)


def test_a_system_without_notes_is_not_told_to_fix_its_filing(roots):
    s = run_scores(20, "key")
    funnel = {"run": "fresh-r3-ext1-1", "filed_right_means": "not_trained_yet",
              "by_kind": {"parana_scrubber": {"n": 98, "could_know": 90, "filed_right": 20, "found": 20, "asked": 20, "right": 20}},
              "total": {"n": 98, "could_know": 90, "filed_right": 20, "found": 20, "asked": 20, "right": 20}}  # fmt: skip
    scores_file(roots[0], {"fresh-r3-ext1-1": s})
    (roots[0] / "funnel_fresh-r3-ext1-1.json").write_text(json.dumps(funnel))
    text = write_report(roots)
    assert 'most lost at "not trained yet (the rule waits for the week\'s training)"' in text
    assert "nothing to fix in filing: this system keeps no note by design" in text
    assert "the rule did not get on the right card" not in text
    assert "| not trained yet (the rule waits for the week's training) |" in text  # the table of part 4
    funnel["filed_right_means"] = "filing"  # a system that keeps notes: the same loss IS a filing problem
    (roots[0] / "funnel_fresh-r3-ext1-1.json").write_text(json.dumps(funnel))
    assert "filing: the rule did not get on the right card" in write_report(roots)


def test_part_4_says_where_the_rule_comes_from_by_the_run_s_own_settings(roots):
    """The column "The model gets it from": news and memo in a run that files them (the plan of 27 Nov), the
    operator in a run where only the operator teaches (fresh_look.yaml since 29 Nov), and the old emails for the
    ballast limit when the old notes are on the cards from the start."""
    assert [fr.kind_source(k, {}) for k in fr.KINDS] == ["news", "handbook", "memo", "the operator", "the operator"]
    only = {"stream_docs": False, "history_notes": True}
    assert [fr.kind_source(k, only) for k in fr.KINDS] == [
        "the operator", "handbook", "the operator", "the operator", "the operator, in the old emails"]  # fmt: skip
    s = run_scores(20, "key")
    s["by_kind"] |= {"closed_port": {"right": 19, "n": 20, "too_few": False},
                     "ballast_habit": {"right": 9, "n": 9, "too_few": True}}  # fmt: skip
    scores_file(roots[0], {"fresh-r4-ext1-1": s})
    text = write_report(roots)
    assert row_of(text, "| closed port |").startswith("| closed port | news | 19 of 20 |")
    assert row_of(text, "| ballast limit").startswith("| ballast limit (ship too far away) | the operator | 9 of 9")
    scores_file(roots[0], {"fresh-r4-ext1-1": s | only})
    text = write_report(roots)
    assert row_of(text, "| closed port |").startswith("| closed port | the operator | 19 of 20 |")
    assert "| the operator, in the old emails | 9 of 9" in row_of(text, "| ballast limit")


def test_one_broken_input_does_not_cost_the_page(roots):
    scores_file(roots[0], {"fresh-r4-ext1-1": {"state": "finished", "stream": "not a dict"}})  # a broken scores file
    text = write_report(roots)
    assert "could not be written" in text and PARTS[7] in text  # the last part is still there


def test_the_report_exits_1_only_when_results_cannot_be_written(tmp_path):
    (tmp_path / "file").write_text("not a folder")
    assert fr.main(["--results", str(tmp_path / "file" / "results"), "--night-dir", str(tmp_path / "n"),
                    "--runs-dir", str(tmp_path / "r")]) == 1  # fmt: skip


def test_the_real_report_is_not_overwritten_by_the_fallback(roots):
    results, _runs, night = roots
    text = write_report(roots)
    status(night, ("preflight", "done", "1", "-"))
    assert nl.write_fallback_report(night, results) is None  # a real report is there: the fallback keeps away
    assert (results / "REPORT.md").read_text() == text


# ---------------------------------------------------------------- figures alone


def test_figures_are_left_out_not_drawn_as_zero_when_runs_are_missing(roots):
    scores_file(roots[0], {"fresh-r4-ext1-1": {"state": "did not run", "why": "no answered email"}})
    index = figs.make_figures(roots[0])
    assert index["figures"] == []
    assert next(x for x in index["not_drawn"] if x["name"] == "ladder")["why"] == "no learning run (R1 to R4) has numbers"
    assert not list((roots[0] / "figures").glob("*.png"))


def test_gate_charts_need_only_the_gate_files(roots):
    results = roots[0]
    gate(results, "fresh-gatec-ext1-0", "C", 0, False, {"delta_right": 30, "delta_n": 98, "safe_broken": 20, "safe_n": 231})
    gate(results, "fresh-s2gatec-ext1-1", "C", 1, True, {"delta_right": 61, "delta_n": 98, "safe_broken": 5, "safe_n": 231},
         system="F-S2")  # fmt: skip
    index = figs.make_figures(results)
    assert [f["name"] for f in index["figures"]] == ["gate_c"]
    values = next(f for f in index["figures"] if f["name"] == "gate_c")["values"]
    assert [(v["id"], v["delta_right"], v["system"]) for v in values] == [
        ("fresh-gatec-ext1-0", 30, "F-GIVEN"), ("fresh-s2gatec-ext1-1", 61, "F-S2")]  # fmt: skip
    text = write_report(roots)
    assert "Solution 2 (one prompt with all ships): 61 of 98 delta emails right, 5 of 231 safe emails broken, passed" in text
    assert "Solution 1 (two yes/no questions): 30 of 98 delta emails right, 20 of 231 safe emails broken, not passed" in text
