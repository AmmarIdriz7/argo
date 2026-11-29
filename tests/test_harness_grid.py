"""The harness hooks of the fresh start (docs/plans/fresh-build-design.md 1.8): the tiers "gate" and "tiny", the
grid round after every week, set_run_dir, play(cfg=) and run.py --set. No model: a tiny fake system that takes the
first ship of the table. Played on the look world ext-1 (it has change exams).
"""

from __future__ import annotations

import importlib.util
import json
from collections import Counter
from datetime import UTC, datetime

import pytest

from argo.config import REPO, apply_sets, load_config, merged_hash
from argo.eval import fresh_eval as fe
from argo.eval import metrics
from argo.eval.harness import CHANGE_TIERS, TIERS, Harness, RunLog, grid_round, play, quick_scores
from argo.schemas import NO_SHIP, Decision
from argo.sim.course import Course
from argo.sim.operator import OperatorDoor

pytestmark = pytest.mark.skipif(not (REPO / "data/worlds/ext-1/manifest.json").exists(), reason="ext-1 not built here")


@pytest.fixture(scope="module")
def course() -> Course:
    return Course.from_config(load_config(REPO / "configs/ext.yaml"))


@pytest.fixture(scope="module")
def operator(course) -> OperatorDoor:
    return OperatorDoor.for_course(course, explain=True)


class Fake:
    """Takes the first ship. Counts set_run_dir calls and notes the order of the calls."""

    name = "FAKE"
    grid_after_week = True
    grid_per_kind = 1

    def __init__(self):
        self.calls: list[str] = []
        self.run_dirs: list = []
        self.learned: list[tuple[str, str]] = []
        self.decided: list[str] = []

    def set_run_dir(self, run_dir):
        self.calls.append("set_run_dir")
        self.run_dirs.append(run_dir)

    def start(self, handbook, history, documents, news):
        self.calls.append("start")

    def begin_day(self, day):
        pass

    def decide(self, request):
        self.decided.append(request.request_id)
        return Decision(request_id=request.request_id, system=self.name, ranking=[request.table[0].vessel_id, NO_SHIP])

    def learn(self, request, feedback):
        self.learned.append((request.request_id, feedback.message))

    def end_day(self, day):
        pass

    def end_week(self, week):
        self.calls.append(f"end_week {week}")


class Plain(Fake):
    """A system of the old kind: no grid hook, no set_run_dir."""

    grid_after_week = False
    set_run_dir = None


def rows(run_dir) -> list[dict]:
    return [json.loads(line) for line in (run_dir / "log.jsonl").read_text().splitlines()]


@pytest.fixture(scope="module")
def full_run(course, operator, tmp_path_factory):
    run_dir = tmp_path_factory.mktemp("full")
    system = Fake()
    cfg = play(system, course, operator, run_dir, "full", "t-full")
    return system, cfg, run_dir, rows(run_dir)


def test_tiers():
    assert TIERS["gate"] == {"splits": ["stream", "weekly"], "weeks": 8}
    assert TIERS["tiny"] == {"splits": ["dev"], "weeks": 0, "max_emails": 10, "grid_max": 6}
    assert "gate" not in CHANGE_TIERS and "tiny" not in CHANGE_TIERS


def test_grid_round_after_every_week(course, full_run):
    system, cfg, run_dir, log = full_run
    grid = [r for r in log if r["kind"] == "decision" and r["split"] == "grid"]
    want = [q.request_id for q in fe.grid_set(course, 1)]
    assert len(want) == 10 and len(grid) == 8 * 10  # 5 kinds (the named-ship rule is out), 1 delta + 1 control
    assert Counter(r["round"] for r in grid) == {f"after{w}": 10 for w in range(1, 9)}
    for w in range(1, 9):
        mine = [r for r in grid if r["round"] == f"after{w}"]
        assert [r["request_id"] for r in mine] == want and {r["week"] for r in mine} == {w}
    # each round comes right after the end_week row of its week
    for i, r in enumerate(log):
        if r["kind"] == "end_week":
            nxt = log[i + 1 : i + 11]
            assert [x.get("round") for x in nxt] == [f"after{r['week']}"] * 10
    assert sum(r["kind"] == "end_week" for r in log) == 8
    assert cfg["splits"] == ["stream", "weekly", "retention", "change"]  # the grid is not a split of its own
    # no grid_reopened hook: the grid is as before and config.json has no "grid" (tests/test_fresh_scores.py has a
    # run with the hook: configs/fresh_look.yaml sets fresh.grid.reopened)
    assert "grid" not in cfg and "grid" not in json.loads((run_dir / "config.json").read_text())


def test_grid_emails_never_get_feedback(course, full_run):
    system, _, _, log = full_run
    stream = set(course.ids("stream"))
    fed = [r["request_id"] for r in log if r["kind"] == "feedback"]
    assert set(fed) <= stream and {rid for rid, _ in system.learned} <= stream
    assert any(msg.startswith(("Customer rule for", "Port rule for", "House rule:")) for _, msg in system.learned)


def test_grid_scores_are_kept_apart(course, full_run):
    _, _, run_dir, log = full_run
    quick = quick_scores(run_dir, course)
    assert {f"grid@after{w}" for w in range(1, 9)} <= set(quick) and "grid" not in quick
    assert quick["grid@after3"]["n"] == 10 and quick["grid@after3"]["right"] == 5  # the calculator: controls only
    dec = metrics.decisions(log)
    keys = metrics.split_keys(dec)
    assert "grid@after1" in keys and "grid@after8" in keys and "grid" not in keys and "change@own" in keys
    assert len(metrics.rows_of(dec, "grid@after5")) == 10
    assert {r["round"] for r in metrics.rows_of(dec, "grid@after5")} == {"after5"}
    scores = metrics.score_run(run_dir, course)  # the old scorer still works on a run with grid rows
    assert scores["splits"]["grid@after1"]["all"]["n"] == 10 and scores["splits"]["stream"]["all"]["n"] == 331
    table = fe.grid_table(log, course)
    assert table["final"]["age_limit"] == {"delta_right": 0, "delta_n": 1, "control_right": 1, "control_n": 1}
    # the closed port: delta emails while it is closed (weeks 1 to 5), the control only after it opened again
    assert table["rows"]["after5"]["closed_port"] == {"delta_right": 0, "delta_n": 1, "control_right": 0, "control_n": 0}
    assert table["rows"]["after6"]["closed_port"] == {"delta_right": 0, "delta_n": 0, "control_right": 1, "control_n": 1}
    assert table["forgetting"]["age_limit"] == 0.0
    # the stream numbers of this run are the calculator's numbers (EU carbon and named-ship emails left out)
    got = fe.counted(metrics.rows_of(dec, "stream"), course)
    assert (got["n"], got["delta_n"], got["delta_right"], got["safe_n"], got["safe_broken"]) == (322, 91, 0, 231, 0)


def test_log_clock_is_put_back_after_the_grid(course, tmp_path):
    log = RunLog(tmp_path / "log.jsonl")
    h = Harness(Fake(), course, None, log)
    before = datetime(2026, 10, 8, tzinfo=UTC)
    log.clock = before
    grid = fe.grid_set(course, 1)
    grid_round(h, grid, 1, "after1")
    assert log.clock == before and log.lines == 10
    assert max(q.received_at for q in grid) > before  # the emails themselves are dated later
    written = rows(tmp_path)
    assert {r["split"] for r in written} == {"grid"} and {r["round"] for r in written} == {"after1"}


def test_end_week_times_do_not_move_with_the_grid(course, operator, full_run, tmp_path):
    """The same run without the grid has the same end_week rows and the same stream answers."""
    _, _, _, with_grid = full_run
    play(Plain(), course, operator, tmp_path, "full", "t-plain")
    plain = rows(tmp_path)
    assert not any(r.get("split") == "grid" for r in plain)
    assert [r for r in plain if r["kind"] == "end_week"] == [r for r in with_grid if r["kind"] == "end_week"]

    def no_grid(log):
        return [{k: v for k, v in r.items() if k != "seconds"} for r in log if r.get("split") != "grid"]

    assert no_grid(plain) == no_grid(with_grid)


def test_set_run_dir_once_before_start(course, operator, full_run, tmp_path):
    system, _, run_dir, _ = full_run
    assert system.calls[:2] == ["set_run_dir", "start"] and system.calls.count("set_run_dir") == 1
    assert system.run_dirs == [run_dir]
    for tier in ("dev", "gate", "tiny"):
        s = Fake()
        play(s, course, operator, tmp_path / tier, tier, f"t-{tier}")
        assert s.calls[:2] == ["set_run_dir", "start"] and s.calls.count("set_run_dir") == 1, tier
        assert s.run_dirs == [tmp_path / tier] and s.calls.count("start") == 1


def test_tier_gate(course, operator, tmp_path):
    s = Fake()
    cfg = play(s, course, operator, tmp_path, "gate", "t-gate")
    log = rows(tmp_path)
    dec = [r for r in log if r["kind"] == "decision"]
    assert cfg["splits"] == ["stream", "weekly"] and cfg["tier"] == "gate"
    assert Counter(r["split"] for r in dec) == {"stream": 331, "weekly": 189}  # no change, no retention, no grid
    assert [r["week"] for r in log if r["kind"] == "end_week"] == list(range(1, 9))
    assert s.calls.count("end_week 8") == 1 and len(s.learned) == 331 - 54  # feedback as in a full run


def test_tier_tiny(course, operator, tmp_path):
    s = Fake()
    cfg = play(s, course, operator, tmp_path, "tiny", "t-tiny")
    log = rows(tmp_path)
    dec = [r for r in log if r["kind"] == "decision"]
    dev = [r for r in dec if r["split"] == "dev"]
    grid = [r for r in dec if r["split"] == "grid"]
    assert {r["split"] for r in dec} == {"dev", "grid"} and cfg["splits"] == ["dev"]
    assert sum(not r["automatic"] for r in dev) == 10  # stops after 10 emails that were really asked
    assert dev == [r for r in dec[: len(dev)]] and not dev[-1]["automatic"]  # the 10th asked email is the last
    assert [r["request_id"] for r in dev] == course.ids("dev")[: len(dev)]  # the first emails of history/dev
    # every asked old email got its feedback, after its answer was written
    fed = [r["request_id"] for r in log if r["kind"] == "feedback"]
    assert fed == [r["request_id"] for r in dev if not r["automatic"]] == [rid for rid, _ in s.learned]
    for rid in fed:
        kinds = [r["kind"] for r in log if r.get("request_id") == rid]
        assert kinds == ["decision", "feedback"]
    # one grid round "smoke" on 6 exam emails, at the end, without feedback
    assert [r["round"] for r in grid] == ["smoke"] * 6 and dec[-6:] == grid
    assert [r["request_id"] for r in grid] == [q.request_id for q in fe.grid_set(course, 1)[:6]]
    assert not any(r["kind"] == "end_week" for r in log)
    test_weeks = set(course.ids("stream")) | set(course.ids("weekly"))
    assert not test_weeks & {r["request_id"] for r in dec}  # no test-week email is spent
    assert list(quick_scores(tmp_path, course)) == ["dev", "grid@smoke"]


def test_tier_tiny_without_the_grid_hook(course, operator, tmp_path):
    play(Plain(), course, operator, tmp_path, "tiny", "t-tiny-plain")
    dec = [r for r in rows(tmp_path) if r["kind"] == "decision"]
    assert {r["split"] for r in dec} == {"dev"} and sum(not r["automatic"] for r in dec) == 10


def test_dev_tier_is_as_before(course, operator, tmp_path):
    """Tier "dev" still asks all of history/dev and gives no feedback."""
    s = Fake()
    play(s, course, operator, tmp_path, "dev", "t-dev")
    log = rows(tmp_path)
    assert Counter(r["kind"] for r in log) == {"decision": 238} and s.learned == []


def test_play_writes_the_merged_hash(course, operator, tmp_path):
    cfg = apply_sets(load_config(REPO / "configs/ext.yaml"), ["seeds.global=7"])
    cfg["_sets"] = ["seeds.global=7"]
    out = play(Fake(), course, operator, tmp_path / "a", "tiny", "t-a", cfg_path=REPO / "configs/ext.yaml", cfg=cfg)
    on_disk = json.loads((tmp_path / "a" / "config.json").read_text())
    want = merged_hash({k: v for k, v in cfg.items() if k != "_sets"})
    assert out["config_merged_hash"] == on_disk["config_merged_hash"] == want
    assert on_disk["sets"] == ["seeds.global=7"] and on_disk["finished"]
    # the same file without the --set: the file hash is the same, the merged hash is not
    plain = load_config(REPO / "configs/ext.yaml")
    out2 = play(Fake(), course, operator, tmp_path / "b", "tiny", "t-b", cfg_path=REPO / "configs/ext.yaml", cfg=plain)
    assert out2["config_hash"] == out["config_hash"] and out2["config_merged_hash"] != want and out2["sets"] == []
    # without cfg (old callers) nothing new is written
    out3 = play(Fake(), course, operator, tmp_path / "c", "tiny", "t-c", cfg_path=REPO / "configs/ext.yaml")
    assert "config_merged_hash" not in out3 and "sets" not in out3


def test_run_py_set_reaches_the_config_and_the_operator(tmp_path, monkeypatch):
    """scripts/run.py --set: the key is in the run's config.json, and operator.explain changes the replies."""
    spec = importlib.util.spec_from_file_location("argo_run_script", REPO / "scripts" / "run.py")
    run = importlib.util.module_from_spec(spec)
    saved = list(__import__("sys").path)
    try:
        spec.loader.exec_module(run)
    finally:
        __import__("sys").path[:] = saved
    config = tmp_path / "look.yaml"  # ext.yaml plus the operator key, as configs/fresh_look.yaml has it
    config.write_text(f"extends: {REPO / 'configs/ext.yaml'}\noperator:\n  explain: false\n")
    sets = ["operator.explain=true", "seeds.global=7"]
    argv = ["--system", "B3", "--tier", "smoke", "--run-id", "t-set", "--config", str(config),
            "--runs-dir", str(tmp_path), "--set", sets[0], "--set", sets[1]]  # fmt: skip
    assert run.main(argv) == 0
    cfg = json.loads((tmp_path / "t-set" / "config.json").read_text())
    want = apply_sets(load_config(config), sets)
    assert want["operator"] == {"explain": True} and want["seeds"]["global"] == 7
    assert cfg["sets"] == sets and cfg["config_merged_hash"] == merged_hash(want)
    assert (tmp_path / "t-set" / "done.json").exists()
    messages = [r["message"] for r in rows(tmp_path / "t-set") if r["kind"] == "feedback" and not r["accepted"]]
    assert any(m.startswith("Port rule for Alexandria: ") for m in messages)
    assert not any("USD" in m for m in messages)
    # the default folder follows FRESH_RUNS; without --set the old replies come back
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "env"))
    assert run.main(argv[:8]) == 0
    old = [r["message"] for r in rows(tmp_path / "env" / "t-set") if r["kind"] == "feedback" and not r["accepted"]]
    assert any("a port on this voyage is closed right now" in m for m in old)
    with pytest.raises(ValueError):
        run.main([*argv[:8], "--set", "frehs.adapter=x"])


def _load_run_script():
    spec = importlib.util.spec_from_file_location("argo_run_script_2", REPO / "scripts" / "run.py")
    run = importlib.util.module_from_spec(spec)
    saved = list(__import__("sys").path)
    try:
        spec.loader.exec_module(run)
    finally:
        __import__("sys").path[:] = saved
    return run


def test_run_py_builds_the_operator_before_the_system(tmp_path, monkeypatch):
    """A wrong operator.explain must fail before make_system (which loads the model in a night step)."""
    run = _load_run_script()
    made = []
    real = run.make_system
    monkeypatch.setattr(run, "make_system", lambda *a, **k: made.append(a[0]) or real(*a, **k))
    argv = ["--system", "B3", "--tier", "tiny", "--run-id", "t-order", "--config", str(REPO / "configs/fresh_look.yaml"),
            "--runs-dir", str(tmp_path)]  # fmt: skip
    with pytest.raises(ValueError):
        run.main([*argv, "--set", 'operator.explain="true"'])  # the string "true", not the boolean
    assert made == [] and not (tmp_path / "t-order").exists()  # stopped before the system and before any file
    # explain on Paul's world: his operator has no such option
    paul = tmp_path / "paul.yaml"
    paul.write_text(f"extends: {REPO / 'configs/night.yaml'}\noperator:\n  explain: true\n")
    with pytest.raises(TypeError):
        run.main([*argv[:6], "--config", str(paul), "--runs-dir", str(tmp_path)])
    assert made == []
    assert run.main(argv) == 0 and made == ["B3"]  # a good setting still runs


def test_run_py_writes_the_new_keys_of_a_set(tmp_path, capsys):
    """A --set key that the config does not have is listed in config.json (a typo can be found the next day)."""
    run = _load_run_script()
    argv = ["--system", "B3", "--tier", "tiny", "--run-id", "t-new", "--config", str(REPO / "configs/fresh_look.yaml"),
            "--runs-dir", str(tmp_path), "--set", "fresh.wekly.max_cases=300", "--set", "fresh.grid.per_kind=8"]  # fmt: skip
    assert run.main(argv) == 0
    cfg = json.loads((tmp_path / "t-new" / "config.json").read_text())
    assert cfg["sets_new_keys"] == ["fresh.wekly.max_cases"] and len(cfg["sets"]) == 2
    assert "new key created: fresh.wekly.max_cases" in capsys.readouterr().err
