"""The night library (scripts/fresh_nightlib.py, design 5.2 to 5.7): choose with a why, the projection and the
cuts, the status line, the heartbeat, the step list and the fallback report. All on hand-made files."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fresh_nightlib as nl  # noqa: E402

RUNS = "/runs"
TH0, TH1, TH2 = {"q1": 0.6, "q2": 0.6}, {"q1": 0.8, "q2": 0.7}, {"q1": 0.9, "q2": 0.95}


def adapter(r: int) -> str:
    return f"{RUNS}/fresh-practice-ext1-{r}/work/adapter"


def gate(results: Path, letter: str, rnd: int, passed: bool, numbers: dict | None = None, thresholds: dict | None = None,
         run_id: str | None = None, **more) -> str:  # fmt: skip
    """Write one hand-made gate result file in the format of design 2.5."""
    run_id = run_id or f"fresh-gate{letter.lower()}-ext1-{rnd}"
    d = {"gate": letter, "run_id": run_id, "round": rnd, "passed": passed, "forced": None, "numbers": numbers or {},
         "adapter": adapter(rnd) if rnd else None, "system": "F-GIVEN", "at": f"2026-11-28T2{rnd}:00:00+00:00"}  # fmt: skip
    if thresholds:
        d["thresholds"] = thresholds
    d.update(more)
    folder = results / "gates" / run_id
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "result.json").write_text(json.dumps(d))
    return run_id


def c_numbers(delta_right: int, safe_broken: int) -> dict:
    return {"delta_right": delta_right, "delta_n": 98, "safe_broken": safe_broken, "safe_n": 231, "by_kind": {}}


# ------------------------------------------------------------------------------- choose: the table of 5.4


def test_choose_row1_untrained_passed(tmp_path):
    gate(tmp_path, "B", 0, True, thresholds=TH0)
    gate(tmp_path, "C", 0, True, c_numbers(60, 3))
    d = nl.choose(tmp_path)
    assert (d["adapter"], d["thresholds"], d["mode"], d["round"]) == (None, TH0, "full", 0)
    assert d["why"] == "the untrained model passed gate C"
    assert (d["practice_run"], d["gate_b_run"], d["gate_c_run"]) == (None, "fresh-gateb-ext1-0", "fresh-gatec-ext1-0")


def test_choose_row2_latest_passing_round(tmp_path):
    gate(tmp_path, "B", 0, False, thresholds=TH0)
    gate(tmp_path, "C", 0, False, c_numbers(20, 2))
    for r, th in ((1, TH1), (2, TH2)):
        gate(tmp_path, "A", r, True, {"catch": 0.95})
        gate(tmp_path, "B", r, True, thresholds=th)
        gate(tmp_path, "C", r, True, c_numbers(60 + r, 4))
    d = nl.choose(tmp_path)
    assert (d["adapter"], d["thresholds"], d["mode"], d["round"]) == (adapter(2), TH2, "full", 2)
    assert d["why"] == "passed gate C in round 2"
    assert (d["practice_run"], d["gate_b_run"], d["gate_c_run"]) == (
        "fresh-practice-ext1-2", "fresh-gateb-ext1-2", "fresh-gatec-ext1-2")  # fmt: skip


def test_choose_row3_best_gate_c_bar_missed(tmp_path):
    gate(tmp_path, "B", 0, False, thresholds=TH0)
    gate(tmp_path, "C", 0, False, c_numbers(30, 2))
    gate(tmp_path, "B", 1, True, thresholds=TH1)
    gate(tmp_path, "C", 1, False, c_numbers(55, 9))
    gate(tmp_path, "B", 2, True, thresholds=TH2)
    gate(tmp_path, "C", 2, False, c_numbers(50, 1))
    d = nl.choose(tmp_path)
    assert (d["adapter"], d["thresholds"], d["mode"], d["round"]) == (adapter(1), TH1, "limited", 1)
    assert "best gate C" in d["why"] and "55/98" in d["why"] and "bar missed" in d["why"]


def test_choose_row3_ties_and_round_0(tmp_path):
    # the same delta right: fewer safe broken wins; then the later round
    gate(tmp_path, "B", 0, False, thresholds=TH0)
    gate(tmp_path, "C", 0, False, c_numbers(40, 5))
    gate(tmp_path, "B", 1, True, thresholds=TH1)
    gate(tmp_path, "C", 1, False, c_numbers(40, 3))
    gate(tmp_path, "B", 2, True, thresholds=TH2)
    gate(tmp_path, "C", 2, False, c_numbers(40, 3))
    assert nl.choose(tmp_path)["round"] == 2
    gate(tmp_path, "C", 1, False, c_numbers(40, 2))
    assert nl.choose(tmp_path)["round"] == 1
    # the untrained model did better than every practised round: round 0, the base model
    gate(tmp_path, "C", 0, False, c_numbers(45, 5))
    d = nl.choose(tmp_path)
    assert (d["round"], d["adapter"], d["thresholds"], d["mode"], d["practice_run"]) == (0, None, TH0, "limited", None)


def test_choose_dry_branch_a_b_a_takes_round_0(tmp_path):
    """Dry test 5 (FRESH_FAKE_GATES=a,b,a): no gate C of rounds 1 to 3, so row 3 picks the gate C of round 0."""
    gate(tmp_path, "B", 0, False, thresholds=TH0)
    gate(tmp_path, "C", 0, False, c_numbers(25, 1))
    gate(tmp_path, "A", 1, False, {"catch": 0.5})
    gate(tmp_path, "A", 2, True, {"catch": 0.95})
    gate(tmp_path, "B", 2, False, {"delta_right": 5, "delta_n": 26}, thresholds=TH2)
    gate(tmp_path, "A", 3, False, {"catch": 0.6})
    d = nl.choose(tmp_path)
    assert (d["round"], d["adapter"], d["mode"], d["thresholds"]) == (0, None, "limited", TH0) and d["why"]


def test_choose_row4_no_gate_c_at_all(tmp_path):
    gate(tmp_path, "B", 0, False, {"delta_right": 20, "delta_n": 26}, thresholds=TH0)
    gate(tmp_path, "B", 1, True, {"delta_right": 14, "delta_n": 26}, thresholds=TH1)
    gate(tmp_path, "B", 2, True, {"delta_right": 0.65, "delta_n": 26}, thresholds=TH2)  # a share, not a count
    d = nl.choose(tmp_path)
    assert (d["adapter"], d["thresholds"], d["mode"], d["round"]) == (adapter(2), TH2, "limited", 2)
    assert d["why"] == "no gate C result; best gate B (round 2)" and d["gate_c_run"] is None
    assert d["gate_b_run"] == "fresh-gateb-ext1-2"


def test_choose_row5_only_gate_a(tmp_path):
    gate(tmp_path, "A", 1, False, {"catch": 0.7})
    gate(tmp_path, "A", 2, False, {"catch": 0.85})
    d = nl.choose(tmp_path, ROOT / "configs" / "fresh_look.yaml")
    assert (d["adapter"], d["mode"], d["round"]) == (adapter(2), "limited", 2)
    assert d["thresholds"] == {"q1": 0.5, "q2": 0.5} and d["gate_b_run"] is None  # the config's lines
    assert d["why"] == "no gate B or C result; best gate A (round 2)"
    gate(tmp_path, "B", 0, False, thresholds=TH0)  # with a gate B of round 0: its lines
    d = nl.choose(tmp_path)
    assert d["thresholds"] == TH0 and d["gate_b_run"] == "fresh-gateb-ext1-0" and d["round"] == 2


def test_choose_row6_nothing_finished(tmp_path):
    d = nl.choose(tmp_path)  # not even a gates folder
    assert (d["adapter"], d["mode"], d["round"], d["practice_run"]) == (None, "limited", 0, None)
    assert d["thresholds"] == {"q1": 0.5, "q2": 0.5} and d["why"] == "no practice round finished"
    gate(tmp_path, "B", 0, False, thresholds=TH0)
    d = nl.choose(tmp_path)
    assert d["thresholds"] == TH0 and d["why"] == "no practice round finished" and d["adapter"] is None


def test_choose_ignores_solution_2_half_files_and_takes_the_retry(tmp_path):
    gate(tmp_path, "B", 0, False, thresholds=TH0)
    gate(tmp_path, "C", 0, False, c_numbers(20, 2))
    gate(tmp_path, "C", 1, True, c_numbers(90, 0), run_id="fresh-s2gatec-ext1-1", system="F-S2")  # solution 2
    (tmp_path / "gates" / "broken").mkdir()
    (tmp_path / "gates" / "broken" / "result.json").write_text('{"gate": "C", "rou')  # half written
    assert nl.choose(tmp_path)["round"] == 0
    # gate B round 1 ran twice (the second time as <id>b after a guard kill): the later file counts
    gate(tmp_path, "B", 1, False, thresholds=TH1)
    gate(tmp_path, "B", 1, True, thresholds=TH2, run_id="fresh-gateb-ext1-1b", at="2026-11-28T23:30:00+00:00")
    gate(tmp_path, "C", 1, True, c_numbers(61, 4))
    d = nl.choose(tmp_path)
    assert (d["round"], d["thresholds"], d["gate_b_run"]) == (1, TH2, "fresh-gateb-ext1-1b")


def test_every_choice_has_a_why_and_all_keys(tmp_path):
    keys = {"adapter", "thresholds", "practice_run", "gate_b_run", "gate_c_run", "round", "mode", "why", "at"}
    for make in (lambda: None, lambda: gate(tmp_path, "A", 1, True, {"catch": 0.9}),
                 lambda: gate(tmp_path, "B", 1, True, thresholds=TH1), lambda: gate(tmp_path, "C", 1, False, c_numbers(1, 1)),
                 lambda: gate(tmp_path, "C", 1, True, c_numbers(60, 1))):  # fmt: skip
        make()
        d = nl.choose(tmp_path)
        assert keys <= set(d) and d["why"] and d["mode"] in ("full", "limited")


def cli(args, tmp_path, **env):
    full = {k: v for k, v in os.environ.items() if not k.startswith(("FRESH_", "ARGO_"))}
    full.update(FRESH_NIGHT_DIR=str(tmp_path / "night"), FRESH_RESULTS=str(tmp_path / "results"),
                FRESH_RUNS=str(tmp_path / "runs"), **env)  # fmt: skip
    full.pop("PYTHONPATH", None)  # the script finds src/ by itself
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "fresh_nightlib.py"), *args],
                          capture_output=True, text=True, timeout=60, env=full)  # fmt: skip


def test_choose_passed_and_chosen_commands(tmp_path):
    results = tmp_path / "results"
    gate(results, "B", 0, False, thresholds=TH0)
    gate(results, "C", 0, False, c_numbers(20, 2))
    gate(results, "B", 1, True, thresholds=TH1)
    gate(results, "C", 1, True, c_numbers(61, 4))
    assert cli(["passed", "fresh-gatec-ext1-1"], tmp_path).stdout == "yes\n"
    assert cli(["passed", "fresh-gatec-ext1-0"], tmp_path).stdout == "no\n"
    assert cli(["passed", "fresh-gatec-ext1-3"], tmp_path).stdout == "no\n"  # a missing file
    p = cli(["choose"], tmp_path)
    assert p.returncode == 0 and p.stdout.startswith("mode=full round=1 ")
    chosen = json.loads((results / "chosen.json").read_text())
    assert chosen["adapter"] == adapter(1) and chosen["thresholds"] == TH1 and chosen["why"] == "passed gate C in round 1"
    assert cli(["chosen", "mode"], tmp_path).stdout == "full\n"
    assert cli(["chosen", "gate_b_run"], tmp_path).stdout == "fresh-gateb-ext1-1\n"
    assert json.loads(cli(["chosen", "thresholds"], tmp_path).stdout) == TH1
    assert cli(["chosen", "no_such_key"], tmp_path).stdout == "\n"


# ----------------------------------------------------------------------------- steps, project and the cuts


def test_steps_prints_the_full_list(tmp_path):
    lines = cli(["steps"], tmp_path).stdout.splitlines()
    names = [x.split("\t")[0] for x in lines]
    assert names[:4] == ["preflight", "smoke", "fresh-gateb-ext1-0", "fresh-gatec-ext1-0"]
    for r in (1, 2, 3):
        i = names.index(f"fresh-practice-ext1-{r}")
        assert names[i : i + 4] == [f"fresh-practice-ext1-{r}", f"fresh-gatea-ext1-{r}", f"fresh-gateb-ext1-{r}",
                                    f"fresh-gatec-ext1-{r}"]  # fmt: skip
    learning = ["fresh-r4-ext1-1", "fresh-r1-ext1-1", "fresh-r4file-ext1-1", "fresh-r3-ext1-1", "fresh-r5-ext1-1",
                "fresh-r2-ext1-1"]  # fmt: skip
    i = names.index("choose")
    assert names[i + 1 :] == [*learning, "fresh-s2practice-ext1-1", "fresh-s2gatec-ext1-1", "fresh-noteout-ext1-1",
                              "fresh-wrongnote-ext1-1", "fresh-r4-seed2-1", "report"]  # fmt: skip
    assert len(names) == len(set(names)) == 29
    assert all(len(x.split("\t")) == 3 and x.split("\t")[1].isdigit() for x in lines)
    dry = [x.split("\t")[0] for x in cli(["steps"], tmp_path, FRESH_FAKE="1").stdout.splitlines()]
    assert "dry-fresh-r4-ext1-1" in dry and "preflight" in dry and "fresh-r4-ext1-1" not in dry
    assert cli(["steps", "--prefix", "x-"], tmp_path).stdout.splitlines()[2].startswith("x-fresh-gateb-ext1-0\t45\t")


SMOKE = {"sec_per_question": 0.5, "questions_per_email": 2.0, "sec_per_train_step": 1.0, "sec_model_load": 30.0,
         "parts": {"tiny": 60.0}, "failed": None}  # fmt: skip


def test_step_minutes_by_hand():
    speed, measured = nl.read_speed(SMOKE)
    assert measured
    # R1: 3,060 emails x 2 questions x 0.5 s + 1 load x 30 s = 3,090 s = 51.5 min
    assert nl.step_minutes("run_plain", speed) == pytest.approx(51.5)
    # R4: the same questions + 2,400 training steps x 1 s + 9 loads x 30 s = 5,730 s = 95.5 min
    assert nl.step_minutes("run_train", speed) == pytest.approx(95.5)
    # practice round 1: 6,000 steps x 1 s + 30 s = 100.5 min; gate A: 800 questions x 0.5 s + 30 s = 430 s
    assert nl.step_minutes("practice_1", speed) == pytest.approx(100.5)
    assert nl.step_minutes("gate_a", speed) == pytest.approx(430 / 60)
    assert nl.step_minutes("", speed) == 0.0


def test_project_nothing_cut_when_it_fits():
    plan = nl.project(SMOKE, hours=100, gate_hours=4)
    assert plan["cut"] == [] and plan["cut_groups"] == [] and plan["fits"] and plan["measured"]
    assert plan["steps"]["fresh-r1-ext1-1"] == 51.5 and plan["steps"]["fresh-r4-ext1-1"] == 95.5
    assert plan["available_min"] == 100 * 60 - 20
    assert plan["total_min"] == plan["total_before_cuts_min"] <= plan["available_min"]
    assert "preflight" not in plan["steps"] and "report" not in plan["steps"]


def test_project_cut_order():
    """Shorter and shorter nights: the groups go in the fixed order bonus, solution 2, R2, R5, R3, r4file."""
    full = nl.project(SMOKE, hours=100, gate_hours=4)
    m = full["steps"]
    groups = [
        ["fresh-noteout-ext1-1", "fresh-wrongnote-ext1-1", "fresh-r4-seed2-1"],
        ["fresh-s2practice-ext1-1", "fresh-s2gatec-ext1-1"],
        ["fresh-r2-ext1-1"],
        ["fresh-r5-ext1-1"],
        ["fresh-r3-ext1-1"],
        ["fresh-r4file-ext1-1"],
    ]
    need = full["total_before_cuts_min"]
    expected: list[str] = []
    for names, word in zip(groups, nl.CUT_ORDER, strict=True):
        need -= sum(m[n] for n in names)
        expected += names
        plan = nl.project(SMOKE, hours=(need + 20 + 0.5) / 60, gate_hours=4)  # just enough for the rest
        assert sorted(plan["cut"]) == sorted(expected), word
        assert plan["cut_groups"] == list(nl.CUT_ORDER[: len(plan["cut_groups"])]) and plan["cut_groups"][-1] == word
        assert plan["fits"]
    # even a night of one hour never cuts R4, R1 or the gate loop: everything else is cut and "fits" is false
    tiny = nl.project(SMOKE, hours=1, gate_hours=4)
    assert tiny["cut_groups"] == list(nl.CUT_ORDER) and not tiny["fits"]
    assert not {"fresh-r4-ext1-1", "fresh-r1-ext1-1", "fresh-gatec-ext1-1", "fresh-practice-ext1-1"} & set(tiny["cut"])
    # the cut list is in run order (as the step list)
    order = [s["name"] for s in nl.steps()]
    assert tiny["cut"] == sorted(tiny["cut"], key=order.index)


def test_cut_plan_by_hand():
    groups = {"bonus": 100.0, "solution2": 50.0, "r2": 40.0, "r5": 60.0, "r3": 70.0, "r4file": 70.0}
    assert nl.cut_plan(groups, fixed_min=200, available_min=590) == ([], True)  # 590 needed
    assert nl.cut_plan(groups, 200, 589) == (["bonus"], True)
    assert nl.cut_plan(groups, 200, 400) == (["bonus", "solution2", "r2"], True)  # 590 - 190 = 400
    assert nl.cut_plan(groups, 200, 270) == (["bonus", "solution2", "r2", "r5", "r3"], True)
    assert nl.cut_plan(groups, 200, 100) == (list(nl.CUT_ORDER), False)


def test_project_gate_loop_budget_and_used_minutes():
    plan = nl.project(SMOKE, hours=100, gate_hours=1)
    assert plan["gate_loop_min"] == 60 and plan["gate_loop_uncapped_min"] > 60  # not more than its budget
    # counted: the untrained test plus two rounds (round 3 is listed but not summed)
    m = plan["steps"]
    two_rounds = sum(v for k, v in m.items() if ("gate" in k or "practice" in k) and "s2" not in k and not k.endswith("-3"))
    assert plan["gate_loop_uncapped_min"] == pytest.approx(two_rounds, abs=0.2)
    assert nl.project(SMOKE, 10, 4, used_min=30)["available_min"] == 10 * 60 - 20 - 30


def test_project_without_a_smoke_file_uses_the_guesses_and_cuts_nothing(tmp_path):
    plan = nl.project(None, hours=10, gate_hours=4)
    assert not plan["measured"] and plan["speed"] == nl.DEFAULT_SPEED
    assert not nl.project({"sec_per_question": 0.5, "failed": "tiny: boom"}, 10, 4)["measured"]
    # guesses never drop a run: not with the real 10 hours, and not with the 2 hours of the dry run
    for hours in (10, 2):
        for smoke in (None, {"sec_per_question": 0.5}):  # no file, or half a file
            plan = nl.project(smoke, hours=hours, gate_hours=4, prefix="dry-")
            assert plan["cut"] == [] and plan["cut_groups"] == [] and "nothing cut" in plan["note"]
            assert plan["total_min"] == plan["total_before_cuts_min"]
            assert plan["fits"] == (plan["total_min"] <= plan["available_min"])  # still an honest answer
    assert not nl.project(None, 2, 4)["fits"]
    p = cli(["project", "--hours", "2"], tmp_path)  # no smoke.json in the night folder
    assert p.returncode == 0 and p.stdout == "" and "nothing cut" in p.stderr
    assert cli(["is-cut", "fresh-noteout-ext1-1"], tmp_path).stdout == "no\n"
    night = tmp_path / "night"
    night.mkdir(exist_ok=True)
    (night / "smoke.json").write_text(json.dumps(SMOKE))
    p = cli(["project", "--hours", "1", "--gate-hours", "4"], tmp_path)
    plan = json.loads((night / "plan.json").read_text())
    assert p.returncode == 0 and p.stdout.splitlines() == plan["cut"] and plan["measured"] and len(plan["cut"]) == 9
    assert cli(["is-cut", "fresh-r3-ext1-1"], tmp_path).stdout == "yes\n"
    assert cli(["is-cut", "fresh-r4-ext1-1"], tmp_path).stdout == "no\n"
    (night / "plan.json").unlink()
    assert cli(["is-cut", "fresh-r3-ext1-1"], tmp_path).stdout == "no\n"  # no plan: nothing is cut


def test_bad_hours_in_the_env_break_no_command(tmp_path):
    """FRESH_HOURS=ten: only `project` reads the hours, and it falls back to 10 and 4. Nothing crashes."""
    night = tmp_path / "night"
    night.mkdir()
    (night / "STATUS.md").write_text(nl.STATUS_HEAD + "| 28 Nov 22:01 | preflight | done | 1 | 11 PASS |\n")
    (night / "smoke.json").write_text(json.dumps(SMOKE))
    bad = {"FRESH_HOURS": "ten", "FRESH_GATE_HOURS": "x"}
    p = cli(["fallback-report"], tmp_path, **bad)
    assert p.returncode == 0 and (tmp_path / "results" / "REPORT.md").exists()
    for args in (["status", "smoke", "done", "2", "--note", "ok"], ["heartbeat"], ["choose"], ["steps"]):
        assert cli(args, tmp_path, **bad).returncode == 0, args
    p = cli(["project"], tmp_path, **bad)
    plan = json.loads((night / "plan.json").read_text())
    assert p.returncode == 0 and plan["hours"] == 10 and plan["gate_hours"] == 4 and "FRESH_HOURS" in p.stderr
    cli(["project"], tmp_path, FRESH_HOURS="2", FRESH_GATE_HOURS="1")  # good values are used
    plan = json.loads((night / "plan.json").read_text())
    assert plan["hours"] == 2 and plan["gate_hours"] == 1
    cli(["project", "--hours", "3"], tmp_path, FRESH_HOURS="2")  # the flag wins over the env var
    assert json.loads((night / "plan.json").read_text())["hours"] == 3


# ------------------------------------------------------------------------------------ status and heartbeat


def test_failed_step_shows_the_error_not_the_runner_line(tmp_path):
    """The .out file is written through scripts/fresh_step.py, so its own `=== NAME: exit 1` line is the last
    line of the file. The main number must still be the error of the step."""
    night = tmp_path / "night"
    name = "fresh-r1-ext1-1"
    step = [sys.executable, str(ROOT / "scripts" / "fresh_step.py"), "--name", name, "--out", str(night / f"{name}.out")]
    code = "print('week 1'); raise ValueError('the real reason of the crash')"
    assert subprocess.run([*step, "--", sys.executable, "-c", code], timeout=60).returncode == 1
    assert (night / f"{name}.out").read_text().splitlines()[-1].startswith(f"=== {name}: exit 1")
    assert nl.main_number(name, "failed", night, tmp_path / "r", tmp_path / "runs") == "ValueError: the real reason of the crash"
    p = cli(["status", name, "failed", "3"], tmp_path)
    assert p.stdout.strip().endswith(f"| {name} | failed | 3 | ValueError: the real reason of the crash |")
    # the heartbeat right after the step ended shows the step's last line too
    (night / "current_step").write_text(name + "\n")
    assert "progress: ValueError: the real reason of the crash" in nl.heartbeat_text(night, tmp_path / "runs")
    # a step that said nothing itself: the runner's line is better than nothing
    quiet = "fresh-r2-ext1-1"
    step[3], step[5] = quiet, str(night / f"{quiet}.out")
    assert subprocess.run([*step, "--", str(tmp_path / "no-such-program")], timeout=60, capture_output=True).returncode == 127
    assert nl.main_number(quiet, "failed", night, tmp_path / "r", tmp_path / "runs").startswith(f"{quiet}: cannot start")
    (night / "current_step").write_text(quiet + "\n")
    assert "progress: no output yet" in nl.heartbeat_text(night, tmp_path / "runs")
    assert nl.main_number("fresh-r3-ext1-1", "failed", night, tmp_path / "r", tmp_path / "runs") == "it crashed twice"


def test_status_line_format(tmp_path):
    night, results, runs = tmp_path / "night", tmp_path / "results", tmp_path / "runs"
    line = nl.add_status(night, "fresh-r1-ext1-1", "skipped (done)", 0, results, runs)
    time, step, state, minutes, number = [x.strip() for x in line.strip("|").split("|")]
    assert (step, state, minutes, number) == ("fresh-r1-ext1-1", "skipped (done)", "0", "-")
    assert len(time.split()) == 3 and ":" in time  # "28 Nov 22:14"
    nl.add_status(night, "x", "done", 3, results, runs, note="a | b\nc")
    text = (night / "STATUS.md").read_text()
    assert text.startswith(nl.STATUS_HEAD) and text.count("| time | step |") == 1  # the head only once
    rows = nl.read_status(night / "STATUS.md")
    assert [r["step"] for r in rows] == ["fresh-r1-ext1-1", "x"]
    assert rows[1] == {"time": rows[1]["time"], "step": "x", "state": "done", "minutes": "3", "number": "a / b c"}


def test_main_number_per_kind_of_step(tmp_path):
    night, results, runs = tmp_path / "night", tmp_path / "results", tmp_path / "runs"
    night.mkdir()

    def number(name, state="done"):
        return nl.main_number(name, state, night, results, runs)

    # gates
    gate(results, "C", 1, True, c_numbers(61, 4))
    assert number("fresh-gatec-ext1-1") == "delta 61/98, safe broken 4/231, passed"
    gate(results, "C", 2, False, c_numbers(40, 9), forced="fail")
    assert number("fresh-gatec-ext1-2") == "delta 40/98, safe broken 9/231, not passed (forced fail)"
    gate(results, "B", 1, True, {"safe_right": 137, "safe_n": 140, "delta_right": 14, "delta_n": 26}, thresholds=TH1)
    assert number("fresh-gateb-ext1-1") == "delta 14/26, safe 137/140, lines q1 0.8 q2 0.7, passed"
    gate(results, "A", 1, False, {"catch": 0.93, "false_no": 0.02, "n": 600},
         filing={"n": 200, "right": 187, "bar": 0.9, "bar_met": True})  # fmt: skip
    assert number("fresh-gatea-ext1-1") == "catch 0.93, wrong no 0.02, n 600, filing 187/200, not passed"
    assert number("fresh-gatea-ext1-3") == "-"  # no result file: no number is made up
    # practice
    (runs / "dry-fresh-practice-ext1-1").mkdir(parents=True)
    (runs / "dry-fresh-practice-ext1-1" / "done.json").write_text(
        json.dumps({"cases": 6000, "dropped_long": 3, "seconds": 2460.0}))  # fmt: skip
    assert number("dry-fresh-practice-ext1-1") == "6000 cases, 41 min training, 3 dropped as too long"
    # learning runs: the quick stream numbers of scripts/run.py, or delta numbers when done.json has them
    (runs / "fresh-r4-ext1-1").mkdir()
    (runs / "fresh-r4-ext1-1" / "done.json").write_text(
        json.dumps({"quick_top1": {"stream": {"n": 331, "right": 280, "pct": 84.6}}}))  # fmt: skip
    assert number("fresh-r4-ext1-1").startswith("stream right 280/331")
    (runs / "fresh-r1-ext1-1").mkdir()
    (runs / "fresh-r1-ext1-1" / "done.json").write_text(
        json.dumps({"stream": {"delta_right": 30, "delta_n": 98, "safe_broken": 2, "safe_n": 231}}))  # fmt: skip
    assert number("fresh-r1-ext1-1") == "delta 30/98, safe broken 2/231"
    assert number("fresh-r3-ext1-1") == "-"
    # the steps that are not runs
    (night / "preflight.txt").write_text("PASS disk: ok\nPASS power: ok\nSKIP tests: x\nFAIL memory: 3 GB\n")
    assert number("preflight", "failed") != "" and number("preflight") == "2 PASS, 1 FAIL, 1 SKIP"
    (night / "smoke.json").write_text(json.dumps(SMOKE))
    assert number("smoke") == "0.5 s per question, 1.0 s per training step, model load 30.0 s"
    (night / "smoke.json").write_text(json.dumps({"failed": "train: out of memory"}))
    assert number("smoke") == "failed: train: out of memory"
    nl.write_json(results / "chosen.json", nl.choose(results))
    assert number("choose") == "mode full, round 1: passed gate C in round 1"
    nl.write_json(night / "plan.json", nl.project(SMOKE, 1, 4))
    assert number("project").startswith("projected ") and "cut: fresh-r4file-ext1-1, " in number("project")
    assert number("report") == "REPORT.md is missing"
    # states that are not "done": the reason, never a number
    assert number("fresh-r2-ext1-1", "cut (projected time)") == "-"
    assert number("fresh-r2-ext1-1", "skipped (time limit of the night)") == "-"
    assert number("fresh-r5-ext1-1", "killed") == "the memory guard stopped it (exit 137)"
    (night / "fresh-r3-ext1-1.timeout").write_text("fresh-r3-ext1-1: stopped by the time limit of 9000 seconds\n")
    assert number("fresh-r3-ext1-1", "timeout") == "fresh-r3-ext1-1: stopped by the time limit of 9000 seconds"
    (night / "fresh-r5-ext1-1.out").write_text("line 1\nValueError: boom\n\n")
    assert number("fresh-r5-ext1-1", "failed") == "ValueError: boom"


def test_status_command(tmp_path):
    gate(tmp_path / "results", "C", 0, False, c_numbers(20, 2))
    p = cli(["status", "fresh-gatec-ext1-0", "done", "38"], tmp_path)
    assert p.returncode == 0 and "| fresh-gatec-ext1-0 | done | 38 | delta 20/98, safe broken 2/231, not passed |" in p.stdout
    cli(["status", "fresh-r5-ext1-1", "skipped (time limit of the night)", "0"], tmp_path)
    cli(["status", "smoke", "failed", "2", "--note", "the model did not load"], tmp_path)
    rows = nl.read_status(tmp_path / "night" / "STATUS.md")
    assert [(r["step"], r["state"], r["number"]) for r in rows] == [
        ("fresh-gatec-ext1-0", "done", "delta 20/98, safe broken 2/231, not passed"),
        ("fresh-r5-ext1-1", "skipped (time limit of the night)", "-"),
        ("smoke", "failed", "the model did not load"),
    ]


def test_heartbeat(tmp_path):
    night, runs = tmp_path / "night", tmp_path / "runs"
    night.mkdir()
    assert "step: none" in nl.heartbeat_text(night, runs)
    (night / "current_step").write_text("fresh-r4-ext1-1\n1000\n")
    (night / "fresh-r4-ext1-1.out").write_text("start\nweek 3 day 2: 14 emails\n")
    (runs / "fresh-r4-ext1-1").mkdir(parents=True)
    rows = [{"kind": "decision"}, {"kind": "feedback"}, {"kind": "decision"}, {"kind": "end_week"}]
    (runs / "fresh-r4-ext1-1" / "log.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    text = nl.heartbeat_text(night, runs, now=1000 + 42 * 60 + 5)
    assert text.splitlines()[1:] == ["step: fresh-r4-ext1-1", "minutes in the step: 42",
                                     "progress: week 3 day 2: 14 emails", "decisions so far: 2"]  # fmt: skip
    assert text.startswith("time: ")
    # without a start time in the file, the file's own time counts; a step without output or run folder
    (night / "current_step").write_text("fresh-gatea-ext1-1\n")
    text = nl.heartbeat_text(night, runs)
    assert "minutes in the step: 0" in text and "progress: no output yet" in text and "decisions" not in text
    assert cli(["heartbeat"], tmp_path).returncode == 0
    assert "step: fresh-gatea-ext1-1" in (night / "heartbeat.txt").read_text()


# ----------------------------------------------------------------------------------------- fallback report

STATUS = nl.STATUS_HEAD + "\n".join([
    "| 28 Nov 22:01 | preflight | done | 1 | 11 PASS, 0 FAIL, 0 SKIP |",
    "| 28 Nov 23:10 | fresh-gatec-ext1-0 | done | 38 | delta 20/98, safe broken 2/231, not passed |",
    "| 29 Nov 01:00 | fresh-r1-ext1-1 | failed | 4 | ValueError: boom |",
    "| 29 Nov 01:05 | fresh-r1-ext1-1 | retried | 44 | stream right 240/331 |",
    "| 29 Nov 03:00 | fresh-r3-ext1-1 | timeout | 150 | stopped by the time limit of 9000 seconds |",
    "| 29 Nov 03:01 | fresh-r5-ext1-1 | killed | 20 | the memory guard stopped it (exit 137) |",
    "| 29 Nov 03:02 | fresh-r2-ext1-1 | skipped (time limit of the night) | 0 | - |",
    "| 29 Nov 03:02 | fresh-noteout-ext1-1 | cut (projected time does not fit) | 0 | - |",
]) + "\n"  # fmt: skip


def test_fallback_report_from_status_alone(tmp_path):
    night, results = tmp_path / "night", tmp_path / "results"
    night.mkdir()
    (night / "STATUS.md").write_text(STATUS)  # nothing else exists: no runs, no gates, no results folder
    path = nl.write_fallback_report(night, results)
    text = path.read_text()
    assert path == results / "REPORT.md" and "fallback report" in text.lower()
    assert "## Ran (2)" in text and "`fresh-gatec-ext1-0`: delta 20/98, safe broken 2/231, not passed (38 min)" in text
    assert "## Ran after a second try (1)" in text and "`fresh-r1-ext1-1`: stream right 240/331 (44 min)" in text
    assert "## Failed" not in text  # R1 failed once and then ran: its last line counts
    assert "## Stopped by the time limit (1)" in text and "## Killed by the memory guard (1)" in text
    assert "## Skipped (1)" in text and "`fresh-r2-ext1-1` (time limit of the night)" in text
    assert "## Cut (1)" in text and "`fresh-noteout-ext1-1` (projected time does not fit)" in text
    for row in STATUS.splitlines()[4:]:
        assert row in text  # every status line is copied
    assert "nothing was computed again" in text


def test_fallback_report_after_a_restart_keeps_the_numbers(tmp_path):
    """A restart writes `skipped (done)` for every step that finished in the first start. Those lines must not
    hide the first line of the step, which holds the number."""
    night, results = tmp_path / "night", tmp_path / "results"
    night.mkdir()
    (night / "STATUS.md").write_text(nl.STATUS_HEAD + "\n".join([
        "| 28 Nov 23:10 | fresh-gatec-ext1-1 | done | 38 | delta 61/98, safe broken 4/231, passed |",
        "| 29 Nov 00:10 | fresh-r1-ext1-1 | failed | 4 | ValueError: boom |",
        "| 29 Nov 00:55 | fresh-r1-ext1-1 | retried | 44 | stream right 240/331 |",
        "| 29 Nov 01:30 | fresh-gatec-ext1-1 | skipped (done) | 0 | - |",  # the restart
        "| 29 Nov 01:30 | fresh-r1-ext1-1 | skipped (done) | 0 | - |",
        "| 29 Nov 01:30 | fresh-r4-ext1-1 | skipped (done) | 0 | - |",  # its first line is lost: stays skipped
        "| 29 Nov 01:31 | fresh-r2-ext1-1 | skipped (time limit of the night) | 0 | - |",
        "| 29 Nov 01:40 | fresh-r3-ext1-1 | killed | 9 | the memory guard stopped it (exit 137) |",
        "| 29 Nov 01:50 | fresh-r3-ext1-1 | skipped (killed) | 0 | - |",  # other skips still replace
    ]) + "\n")  # fmt: skip
    text = nl.fallback_report(night, results)
    assert "## Ran (1)" in text and "- `fresh-gatec-ext1-1`: delta 61/98, safe broken 4/231, passed (38 min)" in text
    assert "## Ran after a second try (1)" in text and "- `fresh-r1-ext1-1`: stream right 240/331 (44 min)" in text
    assert "## Skipped (3)" in text and "- `fresh-r4-ext1-1` (done) (0 min)" in text
    assert "- `fresh-gatec-ext1-1` (done)" not in text and "- `fresh-r1-ext1-1` (done)" not in text
    assert "- `fresh-r3-ext1-1` (killed) (0 min)" in text and "## Killed" not in text


def test_fallback_report_never_replaces_a_real_report(tmp_path):
    night, results = tmp_path / "night", tmp_path / "results"
    results.mkdir()
    (results / "REPORT.md").write_text("# The real report\n")
    assert nl.write_fallback_report(night, results) is None
    assert (results / "REPORT.md").read_text() == "# The real report\n"
    assert nl.write_fallback_report(night, results, force=True) is not None
    # an older fallback report is written again (a restart), and a missing status file is said plainly
    text = (results / "REPORT.md").read_text()
    assert nl.FALLBACK_MARK in text and "status file is missing or empty" in text
    assert nl.write_fallback_report(night, results) is not None


def test_fallback_report_command(tmp_path):
    (tmp_path / "night").mkdir()
    (tmp_path / "night" / "STATUS.md").write_text(STATUS)
    p = cli(["fallback-report"], tmp_path)
    assert p.returncode == 0 and (tmp_path / "results" / "REPORT.md").exists()
    assert "## Ran (2)" in (tmp_path / "results" / "REPORT.md").read_text()


def test_fake_switch_moves_the_default_folders(monkeypatch):
    for key in ("FRESH_NIGHT_DIR", "FRESH_RESULTS", "FRESH_RUNS"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.delenv("FRESH_FAKE", raising=False)
    assert nl.night_dir() == ROOT / "runs" / "fresh-night" and nl.results_dir() == ROOT / "results" / "fresh"
    monkeypatch.setenv("FRESH_FAKE", "1")
    assert nl.night_dir() == ROOT / "runs" / "fresh-night-dry" and nl.results_dir() == ROOT / "results" / "fresh-dry"
    monkeypatch.setenv("FRESH_RESULTS", "/tmp/elsewhere")
    assert nl.results_dir() == Path("/tmp/elsewhere")


# ------------------------------------------------------------------------- a step left running (stop-orphan)


def test_stop_orphan_stops_a_step_runner_and_what_it_started(tmp_path):
    """A step runner of an earlier start is still alive: it and its command are stopped, the step name comes back."""
    import psutil

    runner = subprocess.Popen([sys.executable, str(ROOT / "scripts" / "fresh_step.py"), "--name", "r1", "--max-sec",
                               "300", "--", "sleep", "300"], cwd=ROOT)  # fmt: skip
    try:
        me = psutil.Process(runner.pid)
        for _ in range(100):  # wait until the sleep is started
            if me.children():
                break
            subprocess.run(["sleep", "0.1"], check=True)
        child = me.children()[0]
        (tmp_path / "step.pid").write_text(f"{runner.pid}\ndry-fresh-r1-ext1-1\n")
        assert nl.stop_orphan(tmp_path) == "dry-fresh-r1-ext1-1"
        runner.wait(timeout=10)
        assert not child.is_running() or child.status() == psutil.STATUS_ZOMBIE
        assert not (tmp_path / "step.pid").exists()
    finally:
        runner.kill()


def test_stop_orphan_leaves_other_programs_alone(tmp_path):
    """The pid in step.pid belongs to another program now (not a step runner): nothing is stopped."""
    other = subprocess.Popen(["sleep", "30"])
    try:
        (tmp_path / "step.pid").write_text(f"{other.pid}\ndry-fresh-r1-ext1-1\n")
        assert nl.stop_orphan(tmp_path) == ""
        assert other.poll() is None  # still running
        assert not (tmp_path / "step.pid").exists()
    finally:
        other.kill()


def test_stop_orphan_without_a_file_or_with_a_dead_pid(tmp_path):
    assert nl.stop_orphan(tmp_path) == ""
    gone = subprocess.Popen(["true"])
    gone.wait()
    (tmp_path / "step.pid").write_text(f"{gone.pid}\nsome-step\n")
    assert nl.stop_orphan(tmp_path) == ""
    (tmp_path / "step.pid").write_text("not a number\n")
    assert nl.stop_orphan(tmp_path) == ""
