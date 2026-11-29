"""scripts/fresh_smoke.py: the smoke step (build design 5.7 H5), only with --fake.

No model is loaded and nothing is trained: every test runs in dry-run mode (ARGO_FRESH_FAKE=1), in a temp
folder. Tests that play a world need data/worlds/ext-1.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from argo.config import REPO, load_config
from argo.schemas import NO_SHIP
from fresh_helpers import quote, request

spec = importlib.util.spec_from_file_location("fresh_smoke_script", REPO / "scripts" / "fresh_smoke.py")
fs = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = fs  # the dataclasses of the script look their module up by name
spec.loader.exec_module(fs)

needs_world = pytest.mark.skipif(not (REPO / "data/worlds/ext-1/manifest.json").exists(), reason="world not built here")
SPEEDS = ("sec_per_question", "questions_per_email", "sec_per_train_step", "sec_model_load")
KEYS = (*SPEEDS, "parts", "failed")


@pytest.fixture(autouse=True)
def _dry(tmp_path, monkeypatch):
    """Temp roots, and dry-run mode for every test (so no test can load a model or start a training)."""
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.setenv("ARGO_FRESH_FAKE", "1")


def run(tmp_path: Path, *args: str) -> tuple[int, dict]:
    out = tmp_path / "night" / "smoke.json"
    code = fs.main(["--fake", "--out", str(out), *args])
    return code, json.loads(out.read_text())


def lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


# ---------------------------------------------------------------------------- small parts, by hand


def test_the_stopwatch_counts_loads_and_questions():
    from argo.fresh.questions import FakeScoreModel, p_yes

    clock = fs.Clock()
    inner = FakeScoreModel(default=0.8)
    load = fs.timed_factory(lambda adapter: inner, clock)
    model = load(None)
    assert clock.loads == 1 and clock.questions == 0
    assert p_yes(model, "a prompt") == 0.8
    assert p_yes(model, "another") == 0.8
    assert clock.questions == 2 and clock.question_sec >= 0
    assert model.count_tokens("12345678") == 2  # passed through: 8 characters // 4
    model.close()
    assert inner.closed == 1
    load("some/adapter")
    assert clock.loads == 2
    assert clock.load_min is not None and 0 <= clock.load_min <= clock.load_sec


def test_the_clock_keeps_the_shortest_load_by_hand():
    clock = fs.Clock()
    for sec in (15.0, 5.0, 6.0):
        clock.note_load(sec)
    assert (clock.loads, clock.load_sec, clock.load_min) == (3, 26.0, 5.0)


def test_train_step_speed_by_hand():
    assert fs.train_step_speed(19.0, 20, 5.0) == 0.7  # (19 - 5) / 20
    assert fs.train_step_speed(19.0, 20, 0.0) == 0.95  # nothing taken off: 19 / 20
    assert fs.train_step_speed(19.0, 20, 25.0) == 0.95  # a load longer than the whole time: the whole time
    assert fs.train_step_speed(0.0, 20, 0.0) == 0.0  # a dry run


def test_the_train_speed_takes_off_the_shortest_load_not_the_cold_one():
    s = fs.Smoke(cfg={}, cfg_path=Path("x"), course=None, work=Path("x"))
    fs.set_train_speed(s)  # before part 2: nothing to work out, no error
    assert "sec_per_train_step" not in s.measured
    s.details["train"] = {"cases": 20, "iters": 20, "seconds": 19.0, "adapter": "a"}
    s.clock.note_load(15.0)  # the cold first load of the night (part 1)
    fs.set_train_speed(s)  # right after part 2: only the cold load is known
    assert s.measured["sec_per_train_step"] == 0.2  # (19 - 15) / 20, too small
    s.clock.note_load(5.0)  # the warm load of part 3
    fs.set_train_speed(s)
    assert s.measured["sec_per_train_step"] == 0.7  # (19 - 5) / 20
    assert s.details["train"]["load_taken_off"] == 5.0
    assert s.details["train"]["sec_per_step_whole"] == 0.95  # the upper bound, 19 / 20


def test_in_temp():
    assert fs.in_temp(Path("/tmp/x/smoke.json"))
    assert not fs.in_temp(REPO / "runs" / "fresh-night" / "smoke.json")


def test_clean_work_deletes_only_its_own_folders(tmp_path):
    work = tmp_path / "smoke"
    for name in fs.OWN_FOLDERS:
        (work / name).mkdir(parents=True)
        (work / name / "old.txt").write_text("from an earlier try")
    (work / ".DS_Store").write_text("finder")
    fs.clean_work(work)
    assert sorted(p.name for p in work.iterdir()) == [".DS_Store"]  # the three folders are gone, nothing else
    fs.clean_work(tmp_path / "new" / "smoke")  # a folder that is not there yet is made
    assert (tmp_path / "new" / "smoke").is_dir()


def test_a_foreign_file_in_the_work_folder_stops_the_step_and_survives(tmp_path):
    night = tmp_path / "night"  # like `--work runs/fresh-night`: a folder with a night's results in it
    (night / "tiny").mkdir(parents=True)
    (night / "tiny" / "keep.txt").write_text("x")
    (night / "gateC.done").write_text("a night's result")
    (night / "results").mkdir()
    code, d = run(tmp_path, "--work", str(night))
    assert code == 1
    assert d["failed"].startswith("setup: ") and "gateC.done" in d["failed"]
    assert (night / "gateC.done").read_text() == "a night's result" and (night / "results").is_dir()
    assert (night / "tiny" / "keep.txt").exists()  # nothing at all was deleted, also not the own folders
    # the default work folder (smoke/ next to --out) is checked the same way
    (night / "smoke").mkdir()
    (night / "smoke" / "notes.md").write_text("mine")
    code, d = run(tmp_path)
    assert code == 1 and d["failed"].startswith("setup: ")
    assert (night / "smoke" / "notes.md").read_text() == "mine"


def test_a_fake_run_outside_a_temp_folder_warns_loudly(tmp_path, monkeypatch, capsys):
    run(tmp_path, "--config", str(tmp_path / "no_such_config.yaml"))  # stops in setup: quick
    assert "WARNING" not in capsys.readouterr().err  # in a temp folder: quiet
    monkeypatch.setattr(fs, "in_temp", lambda path: False)
    run(tmp_path, "--config", str(tmp_path / "no_such_config.yaml"))
    err = capsys.readouterr().err
    assert "WARNING" in err and "FAKE" in err and "smoke.json" in err


def test_the_made_up_correction_names_the_answered_ship_and_the_next_one():
    table = [
        quote("AB-01", "Nordic Crest"),
        quote("AB-02", "Silver Crest", label="B"),
        quote("AB-03", "Third One", label="C"),
    ]
    req = request(customer="Anatolia Steel", table=table)
    fb = fs.made_up_correction(req, "AB-01")
    assert fb.message == "Customer rule for Anatolia Steel: they do not take Nordic Crest. Take Silver Crest."
    assert (fb.accepted, fb.correct, fb.request_id) == (False, "AB-02", "REQ-1")
    # the system answered the second ship: that one is refused, the first one is right
    fb = fs.made_up_correction(req, "AB-02")
    assert fb.message == "Customer rule for Anatolia Steel: they do not take Silver Crest. Take Nordic Crest."
    assert fb.correct == "AB-01"
    # the system answered "no ship": the design's sentence (first ship refused, take the second)
    assert fs.made_up_correction(req, NO_SHIP).correct == "AB-02"


def test_pick_request_wants_two_ships():
    from argo.schemas import HistoryRecord

    one = HistoryRecord(request=request("REQ-A", table=[quote()]), chosen="AB-01")
    two = HistoryRecord(
        request=request("REQ-B", table=[quote("AB-01"), quote("AB-02", "Silver Crest", label="B")]), chosen="AB-01"
    )
    assert fs.pick_request([one, two]).request_id == "REQ-B"
    with pytest.raises(RuntimeError):
        fs.pick_request([one])


def test_tiny_counts_by_hand(tmp_path):
    def decision(rid, split, automatic=False):
        return {"kind": "decision", "request_id": rid, "split": split, "automatic": automatic}

    log = [
        decision("D1", "dev"), {"kind": "feedback", "request_id": "D1", "accepted": True},
        decision("D2", "dev"), {"kind": "feedback", "request_id": "D2", "accepted": False},
        decision("D3", "dev", automatic=True),
        decision("G1", "grid"),
        {"kind": "feedback", "request_id": "X9", "accepted": True},  # must be found: not an old email
    ]  # fmt: skip
    (tmp_path / "log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in log))
    questions = [{"asked": True}, {"asked": False}, {"asked": True}, {"asked": True}]
    (tmp_path / "questions.jsonl").write_text("".join(json.dumps(q) + "\n" for q in questions))
    c = fs.tiny_counts(tmp_path)
    assert (c["emails"], c["old_emails"], c["grid_emails"]) == (3, 2, 1)
    assert (c["feedback"], c["corrections"], c["questions"], c["filing_lines"]) == (3, 1, 3, 0)
    assert c["feedback_not_old"] == ["X9"]


def test_result_has_every_key_also_when_nothing_ran():
    d = fs.result(None, {}, "setup: boom", True, "2026-11-28T20:00:00+00:00")
    assert all(k in d for k in KEYS)
    assert all(d[k] is None for k in SPEEDS)
    assert d["failed"] == "setup: boom" and d["parts"] == {}


def test_result_speeds_by_hand():
    s = fs.Smoke(cfg={}, cfg_path=Path("x"), course=None, work=Path("x"))
    s.clock = fs.Clock(loads=4, load_sec=50.0, questions=20, question_sec=5.0)
    s.measured = {"questions_per_email": 2.5, "sec_per_train_step": 0.6}
    d = fs.result(s, {"tiny": 12.345}, None, False, "t")
    assert d["sec_per_question"] == 0.25  # 5 s / 20 questions
    assert d["sec_model_load"] == 12.5  # 50 s / 4 loads
    assert (d["questions_per_email"], d["sec_per_train_step"]) == (2.5, 0.6)
    assert d["parts"] == {"tiny": 12.35} and d["failed"] is None


def test_with_fresh_changes_a_copy_only():
    cfg = {"fresh": {"adapter": None, "weekly": {"sure": 0.9, "max_cases": 600}}}
    s = fs.Smoke(cfg=cfg, cfg_path=Path("x"), course=None, work=Path("x"))
    new = s.with_fresh(adapter_override="a/b", weekly={"max_cases": 20})
    assert new["fresh"] == {"adapter": None, "adapter_override": "a/b", "weekly": {"sure": 0.9, "max_cases": 20}}
    assert cfg["fresh"]["weekly"]["max_cases"] == 600 and "adapter_override" not in cfg["fresh"]


def test_the_default_config_is_plain_operator_and_filing_by_the_model():
    cfg = load_config(fs.DEFAULT_CONFIG)
    assert cfg["operator"]["explain"] == "plain"
    assert cfg["fresh"]["filing"] == "model"


def test_a_setup_error_gives_exit_1_and_a_full_file(tmp_path):
    code, d = run(tmp_path, "--config", str(tmp_path / "no_such_config.yaml"))
    assert code == 1
    assert d["failed"].startswith("setup: ")
    assert all(k in d for k in KEYS) and d["parts"] == {}


# ---------------------------------------------------------------------------- the whole step, with the fake model


@needs_world
def test_fake_run_walks_all_eight_parts_and_writes_every_key(tmp_path):
    code, d = run(tmp_path)
    assert code == 0
    assert all(k in d for k in KEYS)
    assert d["failed"] is None and d["fake"] is True
    assert list(d["parts"]) == list(fs.PARTS) == ["tiny", "train", "adapter", "weekly", "filing", "practice",
                                                  "gates", "run"]  # fmt: skip
    assert all(isinstance(d[k], (int, float)) and d[k] >= 0 for k in SPEEDS)
    assert d["questions_per_email"] > 0  # the fake model was really asked in part 1
    assert d["counts"]["questions"] > 0 and d["counts"]["model_loads"] >= 3

    work = tmp_path / "night" / "smoke"
    tiny = d["details"]["tiny"]
    assert (tiny["old_emails"], tiny["feedback"]) == (10, 10)  # 10 old emails, each with its feedback
    assert 1 <= tiny["grid_emails"] <= 6
    assert tiny["filing"] == "model"
    assert d["questions_per_email"] == round(tiny["questions"] / tiny["emails"], 4)
    cfg = json.loads((work / "tiny" / "config.json").read_text())
    assert (cfg["system"], cfg["tier"]) == ("F-R2", "tiny")
    assert json.loads((work / "tiny" / "fresh.json").read_text())["adapter"] is None  # the untrained base

    assert d["details"]["train"]["cases"] == d["details"]["train"]["iters"] == 20
    assert Path(d["details"]["train"]["adapter"]).is_dir()
    assert d["details"]["train"]["load_taken_off"] >= 0 and "sec_per_step_whole" in d["details"]["train"]
    assert len(d["details"]["adapter"]["p_yes"]) == 3
    assert d["details"]["filing"]["chosen"] == d["details"]["filing"]["right_card"]
    # parts 6 to 8: the night's scripts ran, and only into the work folder
    scripts = work / "scripts"
    assert d["details"]["practice"]["cases"] == 20 and d["details"]["practice"]["adapter"].startswith(str(scripts))
    assert {g: d["details"]["gates"][g]["tier"] for g in "ABC"} == {"A": None, "B": "tiny", "C": "tiny"}
    assert d["details"]["run"]["adapter_from"] == d["details"]["run"]["thresholds_from"] == "chosen"
    assert d["details"]["run"]["feedback"] == 10
    for name in ("practice", "gateA", "gateB", "gateC", "choose", "run"):
        assert d["details"]["scripts"][name]["exit"] == 0 and (scripts / f"{name}.out").is_file()
    for run_id in fs.IDS.values():
        assert not (REPO / "runs" / run_id).exists() and not (REPO / "results" / "fresh" / "gates" / run_id).exists()
    # nothing went into the real folders or the roots of the runs
    assert not (tmp_path / "runs").exists() and not (tmp_path / "results").exists()


@needs_world
def test_the_weekly_part_really_calls_the_trainer_once(tmp_path, monkeypatch):
    import argo.fresh.system as system_mod

    calls = []
    real = system_mod.fake_trainer

    def spy(examples, work_dir, *args, **kw):
        calls.append((len(examples), Path(work_dir), kw.get("resume_from")))
        return real(examples, work_dir, *args, **kw)

    monkeypatch.setattr(system_mod, "fake_trainer", spy)
    code, d = run(tmp_path)
    assert code == 0
    work = tmp_path / "night" / "smoke"
    assert [c[1] for c in calls] == [work / "train", work / "weekly" / "weekly" / "week01"]  # part 2, then the week
    n, _, resume = calls[1]
    assert n >= 1  # the made-up correction gave at least one case
    assert resume == str(work / "train" / "adapter")  # the weekly training goes on from the adapter of part 2
    w = d["details"]["weekly"]
    assert w["trainer_calls"] == 1 and w["examples"] == n and w["error"] is None
    assert w["adapter"] == str(work / "weekly" / "weekly" / "week01" / "adapter")
    assert 1 <= w["cases"] <= fs.WEEKLY_MAX_CASES
    assert w["message"].startswith("Customer rule for ") and "they do not take" in w["message"]
    filed = lines(work / "weekly" / "filing.jsonl")
    assert len(filed) == 1 and filed[0]["way"] == "key" and filed[0]["chosen"].startswith("customer:")
    assert json.loads((work / "weekly" / "fresh.json").read_text())["system"] == "F-R4"


@needs_world
def test_no_test_week_email_gets_feedback(tmp_path):
    from argo.sim.course import Course

    code, d = run(tmp_path)
    assert code == 0
    course = Course.from_config(load_config(fs.DEFAULT_CONFIG))
    old = {r.request_id for r in course.requests("dev")}
    history = {r.request.request_id for r in course.history("train")}
    test_weeks = {
        r.request_id for split in course.splits if split not in ("train", "dev") for r in course.requests(split)
    }
    assert test_weeks and not (old | history) & test_weeks

    log = lines(tmp_path / "night" / "smoke" / "tiny" / "log.jsonl")
    feedback = {r["request_id"] for r in log if r["kind"] == "feedback"}
    assert len(feedback) == 10
    assert feedback <= old and not feedback & test_weeks
    grid = [r for r in log if r["kind"] == "decision" and r["split"] == "grid"]
    assert grid and len(grid) <= 6 and all(r["round"] == "smoke" for r in grid)
    assert not {r["request_id"] for r in grid} & feedback  # asked, never answered by the operator
    assert {r["split"] for r in log if r["kind"] == "decision"} == {"dev", "grid"}
    # the one correction of the weekly part is on a history request
    assert d["details"]["weekly"]["request_id"] in history
    weekly_filed = lines(tmp_path / "night" / "smoke" / "weekly" / "filing.jsonl")
    assert {f["request_id"] for f in weekly_filed} <= history


@needs_world
@pytest.mark.parametrize("bad", fs.PARTS)
def test_a_failing_part_gives_exit_1_and_failed_in_the_file(tmp_path, monkeypatch, bad):
    def boom(s):
        raise ValueError("boom in the part")

    monkeypatch.setattr(fs, f"part_{bad}", boom)
    code, d = run(tmp_path)
    assert code == 1
    assert d["failed"].startswith(f"{bad}: ") and "boom in the part" in d["failed"]
    assert all(k in d for k in KEYS)
    done = list(fs.PARTS)[: fs.PARTS.index(bad) + 1]
    assert list(d["parts"]) == done  # the parts after the failed one did not run


@needs_world
def test_a_failed_weekly_training_fails_the_smoke_step(tmp_path, monkeypatch):
    import argo.fresh.system as system_mod

    real = system_mod.fake_trainer
    calls = []

    def second_fails(examples, work_dir, *args, **kw):
        calls.append(work_dir)
        if len(calls) == 2:
            raise RuntimeError("mlx_lora.py failed with exit 137")
        return real(examples, work_dir, *args, **kw)

    monkeypatch.setattr(system_mod, "fake_trainer", second_fails)
    code, d = run(tmp_path)
    assert code == 1
    assert d["failed"].startswith("weekly: ") and "exit 137" in d["failed"]
    assert "filing" not in d["parts"]
    assert d["questions_per_email"] is not None  # what was measured before the failure stays in the file


@needs_world
def test_a_second_run_starts_clean_and_a_killed_run_is_not_a_pass(tmp_path, monkeypatch):
    work = tmp_path / "night" / "smoke"
    (work / "tiny").mkdir(parents=True)
    (work / "tiny" / "left_over.txt").write_text("from an earlier try")
    seen = {}

    def look(s):  # the file a kill from outside would leave behind, read while part 1 "runs"
        seen.update(json.loads((tmp_path / "night" / "smoke.json").read_text()))
        raise KeyboardInterrupt

    monkeypatch.setattr(fs, "part_tiny", look)
    with pytest.raises(KeyboardInterrupt):
        run(tmp_path)
    assert seen["failed"] == fs.NOT_FINISHED and seen["failed"] is not None
    assert not (work / "tiny" / "left_over.txt").exists()
    monkeypatch.undo()
    monkeypatch.setenv("ARGO_FRESH_FAKE", "1")
    code, d = run(tmp_path)
    assert code == 0 and d["failed"] is None


@needs_world
def test_each_model_load_gets_the_right_adapter(tmp_path, monkeypatch):
    seen = []
    real = fs.timed_factory

    def recording(factory, clock):
        load = real(factory, clock)

        def recorded(adapter):
            seen.append(adapter)
            return load(adapter)

        return recorded

    monkeypatch.setattr(fs, "timed_factory", recording)
    code, d = run(tmp_path)
    assert code == 0
    work = tmp_path / "night" / "smoke"
    first, new = str(work / "train" / "adapter"), str(work / "weekly" / "weekly" / "week01" / "adapter")
    assert seen == [
        None,  # part 1: the untrained base model
        first,  # part 3: the adapter of part 2
        first,  # part 4, before the end of the week
        new,  # part 4, after the weekly training: the new adapter, one question with it (and part 5)
    ]
    assert d["counts"]["model_loads"] == 4


@needs_world
def test_relative_paths_become_absolute(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # not the repo folder
    code = fs.main(["--fake", "--out", "rel/smoke.json"])
    assert code == 0
    d = json.loads((tmp_path / "rel" / "smoke.json").read_text())
    work = (tmp_path / "rel" / "smoke").resolve()
    adapter = Path(d["details"]["train"]["adapter"])
    assert adapter.is_absolute() and adapter == work / "train" / "adapter"
    assert Path(d["details"]["tiny"]["run_dir"]).is_absolute()
    weekly = json.loads((work / "weekly" / "fresh.json").read_text())
    assert Path(weekly["adapter"]).is_absolute()  # the system gets the same folder the trainer wrote
    assert Path(d["details"]["weekly"]["adapter"]).is_absolute()
    # --work is made absolute too
    code = fs.main(["--fake", "--out", "rel2/smoke.json", "--work", "w2"])
    d = json.loads((tmp_path / "rel2" / "smoke.json").read_text())
    assert code == 0 and Path(d["details"]["train"]["adapter"]) == (tmp_path / "w2").resolve() / "train" / "adapter"


@needs_world
def test_the_real_like_train_speed_uses_the_warm_load_of_part_3(tmp_path, monkeypatch):
    import argo.fresh.system as system_mod

    real_trainer = system_mod.fake_trainer
    monkeypatch.setattr(
        system_mod, "fake_trainer", lambda *a, **kw: real_trainer(*a, **kw) | {"seconds": 19.0}
    )  # the child took 19 s
    loads = iter([15.0, 5.0, 6.0, 6.0, 6.0, 6.0])  # a cold first load, then warm ones
    real_note = fs.Clock.note_load
    monkeypatch.setattr(fs.Clock, "note_load", lambda self, sec: real_note(self, next(loads)))
    code, d = run(tmp_path)
    assert code == 0
    assert d["sec_per_train_step"] == 0.7  # (19 - 5) / 20, not (19 - 15) / 20 = 0.2
    assert d["details"]["train"]["load_taken_off"] == 5.0
    assert d["details"]["train"]["sec_per_step_whole"] == 0.95


@needs_world
def test_the_night_library_reads_the_speeds(tmp_path):
    lib_spec = importlib.util.spec_from_file_location(
        "fresh_nightlib_for_smoke", REPO / "scripts" / "fresh_nightlib.py"
    )
    lib = importlib.util.module_from_spec(lib_spec)
    sys.modules[lib_spec.name] = lib
    lib_spec.loader.exec_module(lib)
    _, d = run(tmp_path)
    assert set(lib.DEFAULT_SPEED) == set(SPEEDS)  # the same four names on both sides
    _, measured = lib.read_speed(d)
    assert measured is False  # a fake run has speeds of about 0: the night must not plan with them
    real_like = d | {
        "sec_per_question": 0.3,
        "questions_per_email": 2.0,
        "sec_per_train_step": 0.7,
        "sec_model_load": 15.0,
    }
    speed, measured = lib.read_speed(real_like)
    assert measured is True and speed["sec_per_question"] == 0.3


# ---------------------------------------------------------------------------- parts 6 to 8: the night's scripts


def night_flags() -> dict[str, set[str]]:
    """The flags the night passes to each script, read from scripts/fresh_night.sh (retry lines with a "b" id
    left out: they only make a step smaller after a kill)."""
    import re

    text = (REPO / "scripts" / "fresh_night.sh").read_text().replace("\\\n", " ")
    out: dict[str, set[str]] = {"practice": set(), "A": set(), "B": set(), "C": set(), "run": set()}
    for line in (x.strip() for x in text.splitlines()):
        if line.startswith("#") or '}b"' in line or "F-S2" in line:
            continue
        flags = set(re.findall(r"(?<![\w$-])--[a-z][a-z-]*", line))
        gate = re.search(r"--gate ([ABC])\b", line)
        if gate:
            out[gate.group(1)] |= flags | {"--run-id"}  # the gate() helper adds --run-id
        elif "scripts/fresh_practice.py" in line or line.startswith("ARGS=(--round"):
            out["practice"] |= flags
        elif "scripts/run.py" in line:
            out["run"] |= flags
    return out


def test_the_scripts_get_the_flags_the_night_gives_them(tmp_path):
    want = night_flags()
    assert want["C"] >= {"--system", "--thresholds-from"} and "--config" in want["B"] and "--runs-dir" in want["run"]
    s = fs.Smoke(cfg={}, cfg_path=Path("x"), course=None, work=tmp_path)
    have = {"practice": set(fs.practice_cmd(s)), "run": set(fs.run_cmd(s))}
    have |= {gate: set(cmd) for gate, cmd in fs.gate_cmds(s, "/a/work/adapter")}
    for name, flags in want.items():
        assert flags <= have[name], (name, flags - have[name])


@needs_world
@pytest.mark.parametrize("part, builder", [("practice", "practice_cmd"), ("gates", "gate_cmds"), ("run", "run_cmd")])
def test_a_script_that_fails_fails_its_part(tmp_path, monkeypatch, part, builder):
    real = getattr(fs, builder)
    if builder == "gate_cmds":
        monkeypatch.setattr(fs, builder, lambda s, a: [(g, [*c, "--no-such-flag"] if g == "C" else c) for g, c in real(s, a)])
    else:
        monkeypatch.setattr(fs, builder, lambda s: [*real(s), "--no-such-flag"])
    code, d = run(tmp_path)
    assert code == 1
    assert d["failed"].startswith(f"{part}: ") and "exit 2" in d["failed"]
    assert list(d["parts"])[-1] == part


@needs_world
def test_the_dry_switches_never_reach_the_scripts(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESH_FAKE_GATES", "a")  # would force gate A of round 1 to fail
    code, d = run(tmp_path)
    assert code == 0 and d["details"]["gates"]["A"]["passed"] is True
