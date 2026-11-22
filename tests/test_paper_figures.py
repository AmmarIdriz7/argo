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
