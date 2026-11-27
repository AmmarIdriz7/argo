"""The exam world is sealed (argo.sim.course.check_seal; docs/plans/delta-plan.md, step 0). No model."""

from __future__ import annotations

import subprocess
import sys

import pytest

from argo.config import REPO, load_config
from argo.sim.course import FINAL_ENV, SEALED, Course, SealedWorld, check_seal

EXAM = "argo-ext-1.0-seed20261203"


def test_the_exam_world_is_sealed_and_the_look_worlds_are_not():
    assert EXAM in SEALED
    assert check_seal("argo-ext-1.0", env={}) is False and check_seal("argo-ext-1.0-seed20261202", env={}) is False
    with pytest.raises(SealedWorld, match="sealed"):
        check_seal(EXAM, env={})
    with pytest.raises(SealedWorld):
        check_seal(EXAM, env={FINAL_ENV: "yes"})  # only "1" opens it


def test_the_final_switch_opens_it_and_writes_one_line_to_the_log(tmp_path):
    log = tmp_path / "runs" / "exam_opens.log"
    assert check_seal(EXAM, env={FINAL_ENV: "1"}, log=log, argv=["scripts/run.py", "--final"]) is True
    assert check_seal(EXAM, env={FINAL_ENV: "1"}, log=log, argv=["x"]) is True
    lines = log.read_text().splitlines()
    assert len(lines) == 2 and lines[0].split("\t")[1:] == [EXAM, "scripts/run.py --final"]


def test_the_exam_config_points_to_the_sealed_world():
    cfg = load_config(REPO / "configs/exam.yaml")
    assert cfg["data"]["version"] == EXAM and cfg["data"]["dir"] == "data/worlds/ext-seed3"
    assert cfg["brain"]["model"]  # the rest comes from ext_r.yaml


@pytest.mark.skipif(not (REPO / "data/worlds/ext-seed3/manifest.json").exists(), reason="exam world not built here")
def test_loading_the_real_exam_world_is_refused_also_through_the_run_script(monkeypatch):
    monkeypatch.delenv(FINAL_ENV, raising=False)
    with pytest.raises(SealedWorld):
        Course.from_config(load_config(REPO / "configs/exam.yaml"))
    env = {"PYTHONPATH": str(REPO / "src"), "PATH": "/usr/bin:/bin"}
    p = subprocess.run([sys.executable, str(REPO / "scripts/run.py"), "--system", "B3", "--tier", "smoke", "--run-id",
                        "exam-refused-test", "--config", str(REPO / "configs/exam.yaml")], env=env,
                       capture_output=True, text=True)  # fmt: skip
    assert p.returncode != 0 and "sealed" in p.stderr and not (REPO / "runs/exam-refused-test").exists()
