"""sim-ext/, our fork of Paul's course simulator: faithful to version 1, and the extras do what they say.

No model is loaded here. Each test runs the fork's generator as a subprocess into tmp_path (about 1 to 2 s each,
the extended world about 20 s because the Parana boost tries a few levels).
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
FORK = REPO / "sim-ext"
PAUL = REPO / "argo-sim"
NOT_GENERATED = {"validation-report.json"}  # written by the validator, not by the generator


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tree(root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): sha(p) for p in sorted(root.rglob("*")) if p.is_file() and p.name not in NOT_GENERATED}


def generate(out: Path, *args: str) -> None:
    subprocess.run([sys.executable, str(FORK / "generate_course.py"), "--out", str(out), *args], check=True,
                   capture_output=True)  # fmt: skip


def jl(p: Path) -> list[dict]:
    return [json.loads(line) for line in p.read_text().splitlines()]


def test_fork_is_byte_identical_to_paul_v1(tmp_path):
    """Paul's seed, no extras: every file the generator writes equals argo-sim/data, manifest included."""
    generate(tmp_path, "--seed", "20261201")
    mine, paul = tree(tmp_path), tree(PAUL / "data")
    assert set(mine) == set(paul)
    assert [f for f in paul if mine[f] != paul[f]] == []


def test_vendor_is_unchanged_copy():
    for p in sorted((PAUL / "vendor").rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            assert sha(FORK / p.relative_to(PAUL)) == sha(p), p


@pytest.fixture(scope="module")
def ext(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("ext")
    generate(out, "--seed", "20261201", "--parana-boost", "30", "--change-exams", "6", "--silent-scrubber")
    return out


def test_ext_manifest(ext):
    m = json.loads((ext / "manifest.json").read_text())
    assert m["version"] == "argo-ext-1.0" and m["synthetic"] is True and m["not_paul_v2"] is True
    assert m["options"] == {"seed": 20261201, "parana_boost": 30, "change_exams": 6, "silent_scrubber": True}
    assert m["files"] == {f: h for f, h in tree(ext).items() if f != "manifest.json"}
    assert "probes/change_requests.jsonl" in m["files"]


def test_parana_boost_reaches_target_without_too_many_hidden_rules(ext):
    c = json.loads((ext / "manifest.json").read_text())["stream_counts"]
    assert 24 <= c["parana_decides_stream"] <= 36  # "about 30"; Paul's version 1 has 11
    assert c["hidden_rule_share_stream"] <= 0.3


def test_history_untouched_by_extras(ext):
    """The boost only acts from week 2 on, so history and its probes stay Paul's."""
    paul = tree(PAUL / "data")
    for f in ["history/train_requests.jsonl", "history/train_labels.jsonl", "history/dev_labels.jsonl",
              "probes/retention_labels.jsonl", "world/vessels.json", "world/documents.jsonl"]:  # fmt: skip
        assert tree(ext)[f] == paul[f], f


def test_change_exams_have_k_decides_and_k_controls(ext):
    reqs, labs = jl(ext / "probes/change_requests.jsonl"), jl(ext / "probes/change_labels.jsonl")
    assert [r["request_id"] for r in reqs] == [lab["request_id"] for lab in labs]
    counts: dict[tuple[str, bool], int] = {}
    for r, lab in zip(reqs, labs, strict=True):
        counts[lab["change"], lab["control"]] = counts.get((lab["change"], lab["control"]), 0) + 1
        assert "change" not in r and "control" not in r and "charterer" not in r  # nothing hidden in the request
        assert (lab["change"] in lab["deciding_changes"]) == (not lab["control"])
        if lab["control"]:
            assert lab["correct_action"] == "offer"
    names = {"alexandria_closed", "parana_no_scrubber", "lindqvist_ships", "delta_fert_blocked", "eu_ets",
             "alexandria_reopens"}  # fmt: skip
    assert {n for n, _ in counts} == names
    assert all(counts.get((n, c)) == 6 for n in names for c in (False, True)), counts


def test_silent_scrubber_operator(ext):
    sys.path.insert(0, str(FORK))
    try:
        from operator_sim import Operator  # the fork's operator, not Paul's
    finally:
        sys.path.remove(str(FORK))
    op = Operator(ext)
    labs = [lab for lab in jl(ext / "stream/stream_labels.jsonl") if lab["correct_action"] == "offer"]
    hit = 0
    for lab in labs:
        bad = [e["vessel_id"] for e in lab["ship_evals"] if e.get("hidden_exclusion") == "customer_no_scrubber"]
        if bad:
            fb = op.feedback(lab["request_id"], bad[0])
            assert fb["message"].startswith("No. Take ") and "scrubber" not in fb["message"]
            hit += 1
    assert hit > 0


def test_seed_changes_world_not_company(tmp_path):
    generate(tmp_path, "--seed", "20261202")
    paul = tree(PAUL / "data")
    mine = tree(tmp_path)
    assert mine["world/vessels.json"] == paul["world/vessels.json"]  # same company
    assert mine["stream/stream_requests.jsonl"] != paul["stream/stream_requests.jsonl"]  # new emails
    assert json.loads((tmp_path / "manifest.json").read_text())["version"] == "argo-ext-1.0-seed20261202"


def validate(data: Path) -> dict:
    subprocess.run([sys.executable, str(FORK / "validate_course.py"), str(data)], check=True, capture_output=True)
    return json.loads((data / "validation-report.json").read_text())


def test_fork_validator_reproduces_paul_report(tmp_path):
    """On a copy of Paul's data the fork's validator writes Paul's validation-report.json, byte for byte."""
    data = tmp_path / "data"
    shutil.copytree(PAUL / "data", data)
    (data / "validation-report.json").unlink()
    validate(data)
    assert sha(data / "validation-report.json") == sha(PAUL / "data" / "validation-report.json")


def test_fork_validator_passes_on_extended_data(ext):
    r = validate(ext)
    assert r["passed"], r["failures"][:5]
    assert r["data_version"] == "argo-ext-1.0"
    assert "probes/change" in r["baselines_accuracy_pct"]["calculator_only_no_rules"]
    # the calculator alone never gets a "decides" email right for a rule that removes its first choice
    acc = r["change_exam_baselines_accuracy_pct"]["calculator_only_no_rules"]
    assert acc["parana_no_scrubber/decides"] == 0.0 and acc["delta_fert_blocked/decides"] == 0.0
