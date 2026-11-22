"""scripts/paper_figures.py runs on fake run folders (scripts/fake_run.py), without a model, and skips what is missing."""

from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

from argo.eval import metrics

REPO = Path(__file__).resolve().parents[1]


def load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_wilson_hand_computed():
    figs = load_script("paper_figures")
    assert figs.wilson(0, 0) is None
    assert figs.wilson(10, 10)[1] == 100.0
    lo, hi = figs.wilson(5, 10)  # p = 0.5, n = 10: 23.7 to 76.3 (textbook value)
    assert (lo, hi) == (23.7, 76.3)


def test_figures_from_fake_runs(tmp_path):
    fake = load_script("fake_run")
    figs = load_script("paper_figures")
    src = tmp_path / "fake"
    fake.main(["--weeks", "2", "--out", str(src)])
    runs = tmp_path / "runs"
    # fake-calc stands in for B3, V2 and V2-shuffled, fake-learner for V4a-filter; the rest is missing on purpose
    for fake_id, run_id in (("fake-calc", "b3-full"), ("fake-calc", "v2-full"), ("fake-calc", "v2-shuffled-full"),
                            ("fake-learner", "v4a-filter-full")):  # fmt: skip
        d = shutil.copytree(src / fake_id, runs / run_id)
        cfg = json.loads((d / "config.json").read_text()) | {"tier": "full", "run_id": run_id}
        (d / "config.json").write_text(json.dumps(cfg))
        metrics.score_run(d)
    results = tmp_path / "results"
    results.mkdir()
    gates = {"dev_n": 238, "R1_dev_sorted": 89.5, "R2_dev_shuffled": 88.2, "R3_obey": 26.9, "R3_n": 78,
             "R4_fooled": 10.3, "R4_n": 39, "pass": {"R1": True, "R2": True, "R3": False, "R4": False}}  # fmt: skip
    (results / "brain2_try5_gates.json").write_text(json.dumps(gates))
    out = tmp_path / "paper"
    figs.main(["--world", "night", "--night-runs", str(runs), "--results", str(results), "--out", str(out)])
    for name in ("night_F1_stream_top1", "night_F2_position_test", "night_F4_learning_curve", "night_F5_alarm",
                 "F3_brain2_tries"):  # fmt: skip
        for ext in ("png", "svg", "txt"):
            assert (out / f"{name}.{ext}").stat().st_size > 0, name
    cap = (out / "night_F1_stream_top1.txt").read_text()
    assert "Source files:" in cap and str(runs / "b3-full" / "scores.json") in cap
    assert "extra (post-hoc)" in cap
    index = (out / "index.txt").read_text()
    assert "B1:" in index and "try 1:" in index  # missing runs and gates are named, not silently dropped
    # the script never writes into a run folder
    assert sorted(p.name for p in (runs / "v2-full").iterdir()) == ["config.json", "log.jsonl", "scores.json"]


def test_smoke_runs_are_ignored(tmp_path):
    figs = load_script("paper_figures")
    d = tmp_path / "b3-full"
    d.mkdir()
    (d / "scores.json").write_text(json.dumps({"tier": "smoke"}))
    assert figs.load_scores(tmp_path, "b3-full") is None


def test_new_figures_from_fake_runs(tmp_path):
    """F7 forgetting (night names), the seed2 world, F8 replication and F9 control test, all on fake inputs."""
    fake = load_script("fake_run")
    figs = load_script("paper_figures")
    src = tmp_path / "fake"
    fake.main(["--weeks", "2", "--out", str(src)])
    night, ext = tmp_path / "night", tmp_path / "ext"
    copies = [("fake-calc", night / "v2-full"), ("fake-learner", night / "v4b-replay-full"),
              ("fake-learner", night / "v4b-noreplay-full"), ("fake-calc", ext / "ext1-b3-full"),
              ("fake-calc", ext / "seed2-b3-full"), ("fake-learner", ext / "ext1-v4a-filter-r-full"),
              ("fake-learner", ext / "seed2-v4a-filter-r-full")]  # fmt: skip
    for fake_id, d in copies:
        shutil.copytree(src / fake_id, d)
        cfg = json.loads((d / "config.json").read_text()) | {"tier": "full", "run_id": d.name}
        (d / "config.json").write_text(json.dumps(cfg))
        metrics.score_run(d)
    results = tmp_path / "results"
    results.mkdir()
    run = {"splits": {"stream": {"n": 343, "right": 317, "top1": 92.4, "range": [89.5, 95.0]}}}
    summary, runs = [], []
    for p, undo, mean, lo, hi, k in ((0.0, False, 92.4, 92.4, 92.4, 1), (0.0, True, 92.4, 92.4, 92.4, 1),
                                     (0.1, False, 65.8, 53.4, 81.0, 2), (0.1, True, 85.2, 81.9, 90.1, 2)):  # fmt: skip
        summary.append({"world": "paul-v1", "p": p, "undo": undo, "n_stream": 343, "n_weekly": 197,
                        "stream_top1": {"mean": mean, "min": lo, "max": hi, "n_seeds": k},
                        "weekly_top1": {"mean": mean}, "injected": {"mean": 28.0 * (p > 0)},
                        "wrong_entries_active_at_end": {"mean": 28.0 * (p > 0) * (not undo)}})  # fmt: skip
        if p == 0 and not undo:
            runs.append({"world": "paul-v1", "p": p, "undo": undo, "seed": 0} | run)
        for s, v in enumerate((lo, hi) if p else ()):
            runs.append({"world": "paul-v1", "p": p, "undo": undo, "seed": s + 1,
                         "splits": {"stream": {"n": 343, "top1": v}}})  # fmt: skip
    control = {"worlds": {"paul-v1": "x"}, "ps": [0.0, 0.1], "kinds": ["age"], "summary": summary, "runs": runs,
               "checks": {}}  # fmt: skip
    (results / "control_test.json").write_text(json.dumps(control))
    out = tmp_path / "paper"
    figs.main(["--world", "all", "--night-runs", str(night), "--ext-runs", str(ext), "--results", str(results),
               "--out", str(out)])  # fmt: skip
    for name in ("night_F7_forgetting", "seed2_F1_stream_top1", "F8_replication", "F9_control_test"):
        for suffix in ("png", "svg", "txt"):
            assert (out / f"{name}.{suffix}").stat().st_size > 0, name
    f7 = (out / "night_F7_forgetting.txt").read_text()
    assert "splits.retention.by_week" not in f7.split("Source files:")[1]  # sources are files, not keys
    assert str(night / "v4b-replay-full" / "scores.json") in f7
    f8 = (out / "F8_replication.txt").read_text()
    assert "V4a-filter-r [extra (post-hoc)]" in f8 and "PREDICTIONS_EXT.md" in f8
    f9 = (out / "F9_control_test.txt").read_text()
    assert "p=0.10 undo=True: stream top-1 mean 85.2%" in f9 and "min to max over 2 seeds" in f9
    index = (out / "index.txt").read_text()
    assert "seed2_F2: no shuffled job planned" in index
    # the ext world never needs a night run name; the night world never gets the "-r" names
    assert "V2-r" not in (out / "night_F7_forgetting.txt").read_text()
