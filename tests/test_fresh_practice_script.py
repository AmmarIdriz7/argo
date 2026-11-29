"""scripts/fresh_practice.py: the cases of a round, the wall stop, replay and weak shapes, solution 2.

No model is loaded and nothing is trained: every test runs in dry-run mode (ARGO_FRESH_FAKE=1), with the
results root and the runs root in a temp folder.
"""

from __future__ import annotations

import importlib.util
import json
from collections import Counter
from pathlib import Path

import pytest

from argo.config import REPO
from argo.fresh import practice
from argo.fresh.cases import Case, read_cases, write_cases

spec = importlib.util.spec_from_file_location("fresh_practice_script", REPO / "scripts" / "fresh_practice.py")
fp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fp)

needs_worlds = pytest.mark.skipif(
    not all((w / "manifest.json").exists() for w in fp.WORLDS), reason="worlds not built here"
)
NO_HISTORY = ["--set", "fresh.practice.history_share=0"]  # round 1 without reading the world


@pytest.fixture(autouse=True)
def _dry(tmp_path, monkeypatch):
    """Temp roots, and dry-run mode for every test (so no test can load a model or start a training)."""
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.setenv("ARGO_FRESH_FAKE", "1")


@pytest.fixture
def no_real_names(monkeypatch):
    """The wall check without the worlds: no real name is known."""
    monkeypatch.setattr(fp, "real_names", lambda: set())


def run(*args: str) -> int:
    return fp.main(["--fake", *args])


def done_of(tmp_path, run_id: str) -> dict:
    return json.loads((tmp_path / "runs" / run_id / "done.json").read_text())


# ---------------------------------------------------------------------------- small parts, by hand


def test_split_counts_by_hand():
    assert fp.split_counts(200, 0.2, 0.15) == (40, 30, 130)
    assert fp.split_counts(6000, 0.2, 0.15) == (1200, 900, 3900)
    assert fp.split_counts(10, 0.0, 0.0) == (0, 0, 10)


def test_round1_fills_up_with_made_up_cases_when_old_cases_are_few():
    old = [Case(f"H-{i}", "q2", "history", "yes", f"old prompt {i}", source="history") for i in range(10)]
    paul = [Case("PAUL-1", "q2", "pair", "no", "paul prompt", source="paul")]
    cases = fp.round1_cases(200, 7, {"filing_share": 0.2, "history_share": 0.15}, old, paul)
    by_source = Counter(c.source for c in cases)
    assert by_source == {"madeup": 190, "history": 10, "paul": 1}  # 30 old ones wanted, 10 there, Paul's on top
    assert sum(c.question == "file" for c in cases) == 40
    assert [c.case_id for c in cases] == [c.case_id for c in fp.round1_cases(200, 7, {"filing_share": 0.2, "history_share": 0.15}, old, paul)]  # fmt: skip


def test_shapes_out_reaches_every_round():
    """fresh.practice.shapes_out (the fresh configs: the named-ship shape, decision of 28 Nov): no case of the shape
    in round 1, rounds 2 and 3 or solution 2. Paul's cases and the replay of an earlier round are cut too."""
    p = {"filing_share": 0.2, "shapes_out": ["named_ship"]}
    assert fp.shapes_out(p) == ("named_ship",) and fp.shapes_out({}) == ()
    # as in Paul's file: a named-ship pair is a "named_ship" case and its "other_ship" twin, with one pair_id
    named = "Customer card, Zavora Works 204:\n- 1 Apr, handbook: Customer rule for Zavora Works 204: do not take Zevora Star 204."  # fmt: skip
    paul = [Case("PAUL-1", "q2", "named_ship", "no", named, pair_id="paul-fresh-named_ship-024", source="paul"),
            Case("PAUL-3", "q2", "other_ship", "yes", named, pair_id="paul-fresh-named_ship-024", source="paul"),
            Case("PAUL-2", "q2", "pair", "no", "paul prompt 2", source="paul")]  # fmt: skip
    first = fp.round1_cases(200, 7, p, [], paul)
    assert len(first) == 201 and [c.case_id for c in first if c.source == "paul"] == ["PAUL-2"]
    assert len(fp.round1_cases(200, 7, {"filing_share": 0.2}, [], paul)) == 203  # without the key: all of Paul's
    replay = [Case("OLD-1", "q2", "named_ship", "no", "old 1", pair_id="P1-000001"),
              Case("OLD-3", "q2", "rule_ended", "yes", "old 3", pair_id="P1-000001"),  # its twin
              Case("OLD-2", "q2", "age_limit", "no", "old 2")]  # fmt: skip
    later = fp.later_cases(100, 8, p, {"named_ship": 5.0}, replay)  # a weak named ship cannot bring it back
    assert len(later) == 101 and {"OLD-1", "OLD-2", "OLD-3"} & {c.case_id for c in later} == {"OLD-2"}
    s2 = fp.s2_round_cases(100, 9, fp.shapes_out(p))
    for cases in (first, later, s2):
        assert not {c.shape for c in cases} & {"named_ship", "other_ship"}
        assert not any("do not take" in c.prompt or "does not take" in c.prompt for c in cases)
    assert any(c.shape == "named_ship" for c in fp.round1_cases(200, 7, {"filing_share": 0.2}, [], []))  # default


def test_drop_long_counts_what_it_drops():
    short = Case("a", "q2", "age_limit", "no", "x" * 400)  # 100 "tokens"
    long = Case("b", "q2", "age_limit", "no", "x" * 5000)  # 1250 "tokens"
    kept, dropped = fp.drop_long([short, long], fp.token_counter("no-model", fake=True))
    assert [c.case_id for c in kept] == ["a"] and dropped == 1


def test_earlier_run_dirs(tmp_path):
    runs = tmp_path / "runs"
    dirs = fp.earlier_run_dirs(runs, "fresh-practice-ext1-3", None)
    assert [d.name for d in dirs] == [f"fresh-practice-ext1-{x}" for x in ("1", "1b", "2", "2b")]
    dirs = fp.earlier_run_dirs(runs, "x-2", str(runs / "x-1b" / "work" / "adapter"))
    assert [d.name for d in dirs] == ["x-1b", "x-1"]  # the resumed one first, each folder once
    assert fp.earlier_run_dirs(runs, "x-1", None) == []


def test_weak_weights_reads_the_gate_result(tmp_path):
    f = tmp_path / "result.json"
    f.write_text(json.dumps({"weak_shapes": {"scrubber": 2.0, "title_only": 3}}))
    assert fp.weak_weights(f) == {"scrubber": 2.0, "title_only": 3.0}
    assert fp.weak_weights(tmp_path / "missing.json") == {}
    assert fp.weak_weights(None) == {}


# ---------------------------------------------------------------------------- the script, round 1


def test_fake_round_writes_cases_done_and_a_fake_adapter(tmp_path, no_real_names):
    assert run("--run-id", "tp-1", "--round", "1", "--cases", "120", *NO_HISTORY) == 0
    run_dir = tmp_path / "runs" / "tp-1"
    cases = read_cases(run_dir / "cases.jsonl")
    done = done_of(tmp_path, "tp-1")
    assert len(cases) == done["cases"] == 120 and done["dropped_long"] == 0
    assert done["run_id"] == "tp-1" and done["round"] == 1 and done["iters"] == 120
    assert done["by_shape"] == dict(sorted(Counter(c.shape for c in cases).items()))
    assert done["by_question"]["file"] == 24  # filing_share 0.2 of 120
    adapter = Path(done["adapter"])
    assert adapter == run_dir / "work" / "adapter"
    assert json.loads((adapter / "adapter_config.json").read_text()) == {"fake": True, "examples": 120}
    # the dry run trained nothing: no data folder of the real trainer, no weights
    assert not (run_dir / "work" / "data").exists() and not list(run_dir.rglob("*.safetensors"))


@needs_worlds
def test_round_1_has_real_old_cases_and_passes_the_real_wall(tmp_path):
    assert run("--run-id", "tp-h", "--round", "1", "--cases", "200") == 0
    cases = read_cases(tmp_path / "runs" / "tp-h" / "cases.jsonl")
    assert Counter(c.source for c in cases) == {"madeup": 170, "history": 30}  # history_share 0.15 of 200
    assert done_of(tmp_path, "tp-h")["history"] == 30
    assert sum(c.question == "file" for c in cases) == 40
    assert len(fp.real_names()) > 60


def test_nothing_is_written_outside_the_temp_roots(tmp_path, no_real_names):
    assert run("--run-id", "tp-outside-check", "--round", "1", "--cases", "40", *NO_HISTORY) == 0
    assert (tmp_path / "runs" / "tp-outside-check" / "done.json").exists()
    assert not (REPO / "runs" / "tp-outside-check").exists()
    assert not (REPO / "results" / "fresh" / "tp-outside-check").exists()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["runs"]


# ---------------------------------------------------------------------------- the wall stops the script


def test_a_planted_real_name_stops_with_exit_2(tmp_path, monkeypatch):
    # pretend the made-up commodity names are real names of the world: every case has one in its request line
    monkeypatch.setattr(fp, "real_names", lambda: set(practice.NAMES["commodities"]))
    assert run("--run-id", "tp-wall", "--round", "1", "--cases", "40", *NO_HISTORY) == 2
    run_dir = tmp_path / "runs" / "tp-wall"
    assert "real name" in (run_dir / "wall_problems.txt").read_text()
    assert not (run_dir / "done.json").exists() and not (run_dir / "cases.jsonl").exists()
    assert not (run_dir / "work").exists()  # nothing was trained


def test_an_operator_rule_in_pauls_file_stops_with_exit_2(tmp_path, no_real_names):
    paul = tmp_path / "paul.jsonl"
    prompt = "Customer card, Parana Grains:\n- 1 Jan, note: Parana Grains does not accept ships with a scrubber.\n\nQ"
    write_cases(paul, [Case("PAUL-1", "q2", "pair", "no", prompt)])
    code = run("--run-id", "tp-paul", "--round", "1", "--cases", "40", *NO_HISTORY,
               "--set", f"fresh.practice.paul_pairs={paul}")  # fmt: skip
    assert code == 2
    assert "Parana scrubber rule" in (tmp_path / "runs" / "tp-paul" / "wall_problems.txt").read_text()


def test_pauls_file_is_read_from_the_repo_folder_not_from_the_current_folder(tmp_path, monkeypatch, no_real_names):
    assert fp.paul_path(None) is None and fp.paul_path("") is None
    assert fp.paul_path("data/paul/pairs.jsonl") == REPO / "data/paul/pairs.jsonl"
    assert fp.paul_path(str(tmp_path / "p.jsonl")) == tmp_path / "p.jsonl"  # a full path stays as it is
    # a file with the same relative name in the current folder is NOT picked up
    monkeypatch.chdir(tmp_path)
    write_cases(tmp_path / "wp8-paul-here.jsonl", [Case("PAUL-1", "q2", "pair", "no", "a clean prompt")])
    code = run("--run-id", "tp-paul-rel", "--round", "1", "--cases", "40", *NO_HISTORY,
               "--set", "fresh.practice.paul_pairs=wp8-paul-here.jsonl")  # fmt: skip
    assert code == 0
    done = done_of(tmp_path, "tp-paul-rel")
    assert done["paul"] == 0 and done["cases"] == 40 and "paul_real_names_checked" not in done


def test_done_says_that_pauls_cases_were_not_checked_for_real_names(tmp_path, no_real_names):
    paul = tmp_path / "paul.jsonl"
    write_cases(paul, [Case("PAUL-1", "q2", "pair", "no", "a clean prompt")])
    code = run("--run-id", "tp-paul-ok", "--round", "1", "--cases", "40", *NO_HISTORY,
               "--set", f"fresh.practice.paul_pairs={paul}")  # fmt: skip
    assert code == 0
    done = done_of(tmp_path, "tp-paul-ok")
    assert done["paul"] == 1 and done["cases"] == 41 and done["paul_real_names_checked"] is False
    assert done["paul_left_out"] == 0


def test_done_counts_pauls_named_ship_pair_as_left_out(tmp_path, no_real_names):
    """The look config has fresh.practice.shapes_out [named_ship]: Paul's named-ship case and its "other_ship"
    twin (one pair_id, as in his file) are not trained, and done.json says so."""
    paul = tmp_path / "paul.jsonl"
    write_cases(paul, [Case("PAUL-1", "q2", "named_ship", "no", "a clean prompt 1", pair_id="pn-1", source="paul"),
                       Case("PAUL-2", "q2", "other_ship", "yes", "a clean prompt 2", pair_id="pn-1", source="paul"),
                       Case("PAUL-3", "q2", "pair", "no", "a clean prompt 3", source="paul")])  # fmt: skip
    code = run("--run-id", "tp-paul-out", "--round", "1", "--cases", "40", *NO_HISTORY,
               "--set", f"fresh.practice.paul_pairs={paul}")  # fmt: skip
    assert code == 0
    done = done_of(tmp_path, "tp-paul-out")
    assert (done["paul"], done["paul_left_out"], done["cases"]) == (3, 2, 41)
    assert not set(done["by_shape"]) & {"named_ship", "other_ship"} and done["shapes_out"] == ["named_ship"]
    trained = read_cases(tmp_path / "runs" / "tp-paul-out" / "cases.jsonl")
    assert [c.case_id for c in trained if c.source == "paul"] == ["PAUL-3"]


def test_a_world_that_cannot_be_read_stops_with_exit_2(tmp_path, monkeypatch):
    def broken():
        raise FileNotFoundError("no world here")

    monkeypatch.setattr(fp, "real_names", broken)
    assert run("--run-id", "tp-noworld", "--round", "1", "--cases", "40", *NO_HISTORY) == 2
    assert not (tmp_path / "runs" / "tp-noworld" / "done.json").exists()


# ---------------------------------------------------------------------------- rounds 2 and 3


def test_round_2_mixes_the_weak_shapes_and_the_replay(tmp_path, monkeypatch, no_real_names):
    assert run("--run-id", "tp-practice-1", "--round", "1", "--cases", "120", *NO_HISTORY) == 0
    first = {c.case_id for c in read_cases(tmp_path / "runs" / "tp-practice-1" / "cases.jsonl")}
    weak = tmp_path / "result.json"
    weak.write_text(json.dumps({"gate": "C", "passed": False, "weak_shapes": {"scrubber": 8.0}}))
    resume = str(tmp_path / "runs" / "tp-practice-1" / "work" / "adapter")

    calls = []
    from argo.fresh import system

    def trainer(examples, work_dir, s=None, epochs=1.0, resume_from=None, **kw):
        calls.append({"n": len(examples), "resume_from": resume_from, "epochs": epochs, "model": s.model})
        return system.fake_trainer(examples, work_dir, s, epochs, resume_from)

    monkeypatch.setattr(system, "make_trainer", lambda: trainer)
    assert run("--run-id", "tp-practice-2", "--round", "2", "--cases", "120", "--resume", resume,
               "--weak", str(weak)) == 0  # fmt: skip
    cases = read_cases(tmp_path / "runs" / "tp-practice-2" / "cases.jsonl")
    done = done_of(tmp_path, "tp-practice-2")
    # replay: 1000 old cases go with 2000 new ones, so 60 go with 120
    old = [c for c in cases if c.case_id in first]
    assert len(old) == done["replay"] == 60 and len(cases) == 180
    assert done["weak"] == {"scrubber": 8.0} and done["resumed_from"] == resume
    # the weak shape: more scrubber cases than the same round makes without the weights
    new = [c for c in cases if c.case_id not in first]
    seed, p = done["seed"], {"filing_share": 0.2}
    plain = fp.later_cases(120, seed, p, {}, [])
    assert sum(c.shape == "scrubber" for c in new) > 2 * sum(c.shape == "scrubber" for c in plain)
    assert sum(c.question == "file" for c in new) == 24  # filing cases keep their share in every round
    assert not first & {c.case_id for c in plain}  # a new round makes new cases
    assert calls == [{"n": 180, "resume_from": resume, "epochs": 1.0, "model": "mlx-community/Qwen2.5-3B-Instruct-4bit"}]


def test_round_2_without_earlier_rounds_still_runs(tmp_path, no_real_names):
    assert run("--run-id", "alone-2", "--round", "2", "--cases", "40") == 0
    done = done_of(tmp_path, "alone-2")
    assert done["replay"] == 0 and done["cases"] == 40 and done["weak"] == {}


# ---------------------------------------------------------------------------- solution 2


def test_solution_2_writes_s2_cases(tmp_path, no_real_names):
    assert run("--run-id", "tp-s2", "--round", "1", "--solution", "2", "--cases", "40") == 0
    cases = read_cases(tmp_path / "runs" / "tp-s2" / "cases.jsonl")
    assert len(cases) == 40 and {c.question for c in cases} == {"s2"}
    assert all("allowed" in c.answer for c in cases)
    assert done_of(tmp_path, "tp-s2")["by_question"] == {"s2": 40}
    line = cases[0].example().chat()["messages"][1]["content"]
    assert line == "Answer: " + cases[0].answer  # the training line of build design 2.4


# ---------------------------------------------------------------------------- a failed training


def test_a_failed_training_gives_exit_1_and_no_done_file(tmp_path, monkeypatch, no_real_names):
    from argo.fresh import system

    def crash(*args, **kw):
        raise RuntimeError("mlx_lora.py failed with exit 137")

    monkeypatch.setattr(system, "make_trainer", lambda: crash)
    assert run("--run-id", "tp-fail", "--round", "1", "--cases", "40", *NO_HISTORY) == 1
    assert not (tmp_path / "runs" / "tp-fail" / "done.json").exists()
    assert (tmp_path / "runs" / "tp-fail" / "cases.jsonl").exists()  # the cases stay for a look

    monkeypatch.setattr(system, "make_trainer", lambda: lambda *a, **kw: {"adapter": "x", "iters": 1, "exit": 3})
    assert run("--run-id", "tp-fail2", "--round", "1", "--cases", "40", *NO_HISTORY) == 1
    assert not (tmp_path / "runs" / "tp-fail2" / "done.json").exists()


def test_the_fake_flag_sets_dry_run_mode_before_the_fresh_imports():
    """`--fake` on the command line must switch the dry-run mode on while the script is still importing."""
    import subprocess
    import sys

    code = ("import os, sys; sys.argv = ['fresh_practice.py', '--fake']; sys.path.insert(0, 'scripts'); "
            "os.environ.pop('ARGO_FRESH_FAKE', None); import fresh_practice; print(os.environ.get('ARGO_FRESH_FAKE'))")  # fmt: skip
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True,
                         env={"PYTHONPATH": str(REPO / "src"), "HF_HUB_OFFLINE": "1", "PATH": "/usr/bin:/bin"})  # fmt: skip
    assert out.stdout.strip() == "1", out.stderr
