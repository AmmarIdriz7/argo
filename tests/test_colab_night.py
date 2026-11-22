"""scripts/colab/night_7b.py: which steps run, and resume from the newest checkpoint. No Colab, no model."""

from __future__ import annotations

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("night_7b", Path(__file__).parents[1] / "scripts/colab/night_7b.py")
nb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nb)


def _touch(p: Path) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("{}")


def test_fresh_start_runs_the_resume_test_first(tmp_path, monkeypatch):
    monkeypatch.setattr(nb, "LOCAL", tmp_path)
    steps = nb.job_steps()
    assert len(steps) == 7
    assert steps[0][-1] == "out/resume-test-a" and "--resume" in steps[1]
    assert steps[2][0] == "train" and "--resume" not in steps[2] and "--save-every" in steps[2]
    assert len(nb.pending()) == 5  # the resume test is optional: it never keeps the loop going


def test_after_a_stop_training_goes_on_from_the_newest_checkpoint(tmp_path, monkeypatch):
    monkeypatch.setattr(nb, "LOCAL", tmp_path)
    _touch(tmp_path / "resume-test-a/losses.json")  # the test ran half: it is not sent again
    for n in ("checkpoint-00100", "checkpoint-00300"):
        _touch(tmp_path / nb.TRAIN / n / "state.json")
    (tmp_path / nb.TRAIN / "checkpoint-00400").mkdir()  # no state.json: half downloaded, not used
    steps = nb.job_steps()
    assert steps[0][0] == "train"
    assert steps[0][steps[0].index("--resume") + 1] == f"out/{nb.TRAIN}/checkpoint-00300"
    assert all("resume-test" not in " ".join(a) for a in steps)


def test_done_steps_are_skipped(tmp_path, monkeypatch):
    monkeypatch.setattr(nb, "LOCAL", tmp_path)
    for f, _ in nb.steps_wanted():
        if f != "v1-hf4-7b/dev_shuffled.json":
            _touch(tmp_path / f)
    assert [a[-1] for a in nb.job_steps()] == ["out/v1-hf4-7b/dev_shuffled.json"]
    _touch(tmp_path / "v1-hf4-7b/dev_shuffled.json")
    assert nb.pending() == [] and nb.job_steps() == []


def test_only_approved_files_are_uploaded():
    assert nb.FILES == ["train_shuffled.jsonl", "dev_sorted.jsonl", "dev_shuffled.jsonl"]
    src = (Path(__file__).parents[1] / "scripts/colab/night_7b.py").read_text()
    assert "--high-mem" not in src.split('"""', 2)[2] and '"--gpu", "T4"' in src


def test_session_line_reads_the_cli_output():
    out = "[argo3] m-s-abc | Hardware: GPU | Shape: Standard | Variant: T4\n[other] m-s-x | Hardware: CPU"
    assert nb.session_line(out, "argo3").startswith("[argo3]")
    assert nb.session_line(out, "argo") is None  # a prefix of another name is not this session
    assert nb.session_line("[colab] No active sessions found on server.", "argo3") is None


_bc = importlib.util.spec_from_file_location("brain_check", Path(__file__).parents[1] / "scripts/colab/brain_check.py")
bc = importlib.util.module_from_spec(_bc)
_bc.loader.exec_module(bc)


def test_resume_refuses_a_half_checkpoint_before_loading_the_model(tmp_path):
    (tmp_path / "adapter_model.safetensors").write_text("x")  # an old --save-every folder: no optimizer, no state
    import pytest

    with pytest.raises(SystemExit, match="optimizer.pt"):
        bc.check_checkpoint(tmp_path)
    (tmp_path / "optimizer.pt").write_text("x")
    (tmp_path / "state.json").write_text("{}")
    bc.check_checkpoint(tmp_path)  # whole: no error
