"""The unattended commit and push of the exam (scripts/exam_lib.sh, save), on a throwaway repo with a local remote."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "scripts" / "exam_lib.sh"


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def repo(tmp_path: Path, remote: bool = True) -> Path:
    work = tmp_path / "work"
    work.mkdir()
    git(work, "init", "-q", "-b", "final/exam-test")
    git(work, "config", "user.email", "test@example.com")
    git(work, "config", "user.name", "Test")
    (work / ".gitignore").write_text("*.safetensors\n")
    git(work, "add", ".gitignore")
    git(work, "commit", "-q", "-m", "start")
    if remote:
        git(tmp_path, "init", "-q", "--bare", "remote.git")
        git(work, "remote", "add", "origin", str(tmp_path / "remote.git"))
    for d in ("runs/exam-night/logs", "runs/final-exam-r2-1", "results/exam"):
        (work / d).mkdir(parents=True)
    (work / "runs/exam-night/PROGRESS.md").write_text("- R2: done\n")
    (work / "runs/final-exam-r2-1/log.jsonl").write_text("{}\n")
    (work / "runs/final-exam-r2-1/adapters.safetensors").write_text("weights")
    (work / "results/exam/SUMMARY.md").write_text("table\n")
    return work


def save(work: Path, message: str) -> None:
    env = os.environ | {"D": "runs/exam-night", "P": "runs/exam-night/PROGRESS.md", "PLAN": "docs/plans/x.md",
                        "CW": "runs/none"}  # fmt: skip
    subprocess.run(["bash", "-c", f'. "{LIB}"; save "$0"', message], cwd=work, env=env, check=True)


def test_save_commits_the_records_and_pushes_them(tmp_path):
    work = repo(tmp_path)
    save(work, "R2 on the exam world")
    remote = tmp_path / "remote.git"
    assert git(remote, "log", "-1", "--format=%s", "final/exam-test").strip() == "Exam: R2 on the exam world"
    files = git(remote, "ls-tree", "-r", "--name-only", "final/exam-test").split()
    assert "runs/final-exam-r2-1/log.jsonl" in files and "results/exam/SUMMARY.md" in files
    assert "runs/exam-night/PROGRESS.md" in files
    assert "runs/final-exam-r2-1/adapters.safetensors" not in files  # weights never go to git
    assert "pushed: R2 on the exam world" in (work / "runs/exam-night/pushes.md").read_text()


def test_a_failed_push_is_logged_and_the_commit_stays(tmp_path):
    work = repo(tmp_path, remote=False)
    save(work, "R1 on the exam world")
    assert git(work, "log", "-1", "--format=%s").strip() == "Exam: R1 on the exam world"
    assert "git push failed" in (work / "runs/exam-night/PROGRESS.md").read_text()


def test_a_save_with_nothing_new_still_pushes(tmp_path):
    work = repo(tmp_path)
    save(work, "first")
    save(work, "second")  # pushes.md of the first save is new, so it is committed now
    assert git(tmp_path / "remote.git", "log", "-1", "--format=%s", "final/exam-test").strip() == "Exam: second"
