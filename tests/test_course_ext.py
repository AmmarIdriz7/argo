"""The data door on our extended worlds (docs/DATA_EXT.md): load any world folder, its own operator, the change
exam split, gate G1 against the world's own validation report, and the change exam scores. No model loads here.

The world is data/worlds/ext-1 (git-ignored). If it is missing, the fixture builds it into a temp folder with the
command of docs/DATA_EXT.md and validates it (about 30 s).
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from datetime import UTC, datetime

import pytest

from argo.config import REPO, load_config
from argo.eval import metrics, report
from argo.eval.harness import play, quick_scores
from argo.eval.metrics import Key, change_exam_scores
from argo.eval.systems import B3FirstLine
from argo.schemas import NO_SHIP, Decision
from argo.sim.course import EXT_DIR, SIM_DIR, Course, code_dir_for, public_change_id
from argo.sim.operator import OperatorDoor

EXT1 = REPO / "data" / "worlds" / "ext-1"
EXT_CFG = REPO / "configs" / "ext.yaml"


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    if (EXT1 / "validation-report.json").exists():
        return EXT1
    out = tmp_path_factory.mktemp("worlds") / "ext-1"
    gen = [sys.executable, str(EXT_DIR / "generate_course.py"), "--out", str(out), "--seed", "20261201",
           "--parana-boost", "30", "--change-exams", "50", "--silent-scrubber"]  # fmt: skip
    subprocess.run(gen, check=True, capture_output=True)
    subprocess.run([sys.executable, str(EXT_DIR / "validate_course.py"), str(out)], check=True, capture_output=True)
    return out


@pytest.fixture(scope="module")
def course(world) -> Course:
    return Course.from_world(world)


@pytest.fixture(scope="module")
def vreport(world) -> dict:
    return json.loads((world / "validation-report.json").read_text())


@pytest.fixture(scope="module")
def b3_run(course, tmp_path_factory):
    d = tmp_path_factory.mktemp("runs") / "ext1-b3-full"
    play(B3FirstLine(course), course, OperatorDoor.for_course(course), d, "full", "ext1-b3-full")
    return d


def rows(run_dir) -> list[dict]:
    return [json.loads(line) for line in (run_dir / "log.jsonl").read_text().splitlines()]


# ---------------------------------------------------------------- the door


def test_world_has_its_code_folder_and_change_split(course):
    assert course.sim_dir == EXT_DIR and code_dir_for(course.manifest) == EXT_DIR
    assert course.splits == ["train", "dev", "stream", "weekly", "retention", "change"]
    assert len(course.ids("change")) == course.manifest["counts"]["probes/change"] == 600
    # Paul's default world is unchanged
    paul = Course()
    assert paul.sim_dir == SIM_DIR and paul.data == SIM_DIR / "data" and "change" not in paul.splits


def test_from_config_ext_yaml():
    if not EXT1.exists():
        pytest.skip("data/worlds/ext-1 not built (configs/ext.yaml points at it)")
    c = Course.from_config(load_config(EXT_CFG))
    assert c.manifest["version"] == "argo-ext-1.0"
    assert c.describe() == {"data_dir": "data/worlds/ext-1", "sim_dir": "sim-ext", "data_version": "argo-ext-1.0"}


def test_from_config_checks_version_and_code_folder():
    if not EXT1.exists():
        pytest.skip("data/worlds/ext-1 not built")
    cfg = load_config(EXT_CFG)
    wrong_version = cfg | {"data": cfg["data"] | {"version": "course-1.0"}}
    with pytest.raises(ValueError, match="data.version"):
        Course.from_config(wrong_version)
    wrong_code = cfg | {"data": cfg["data"] | {"sim_dir": "argo-sim"}}
    with pytest.raises(ValueError, match="made by sim-ext"):
        Course.from_config(wrong_code)


def test_hashes_of_a_world_are_checked(world, tmp_path):
    copy = tmp_path / "w"
    shutil.copytree(world, copy)
    Course.from_world(copy)  # an exact copy passes
    with (copy / "probes/change_labels.jsonl").open("a") as f:
        f.write("\n")
    with pytest.raises(ValueError, match="hash mismatch: data/probes/change_labels.jsonl"):
        Course.from_world(copy)


def test_change_labels_stay_hidden(course):
    rid = course.ids("change")[0]
    view = course.request(rid).model_dump_json()
    for needle in ("deciding_changes", "alexandria_closed", "control", "hidden_exclusion", "naive_best"):
        assert needle not in view
    info = course.change_info(rid)
    assert set(info) == {"change", "control", "deciding_changes"}
    assert course.change_info(course.ids("stream")[0]) == {}


def test_no_public_view_says_change_exam(course):
    """The file ids CHG-xxxx would tell a system that an email is an exam: no public view of any split has them."""
    assert "change" in course.splits
    for split in course.splits:
        ids = course.ids(split)
        assert not any("CHG-" in rid for rid in ids)
        for q in course.requests(split):
            assert "CHG-" not in q.model_dump_json()
    for split in ("train", "dev"):
        assert not any("CHG-" in h.model_dump_json() for h in course.history(split))
    for day in course.days():
        assert "CHG-" not in day.model_dump_json()
    docs, news = course.before_stream()
    assert not any("CHG-" in x.model_dump_json() for x in [*docs, *news])


def test_change_exam_public_ids_map_back(course):
    pub = course.ids("change")
    assert pub[0] == "REQ-90001" and public_change_id("CHG-0001") == "REQ-90001"
    others = {rid for s in course.splits if s != "change" for rid in course.ids(s)}
    assert len(set(pub)) == 600 and not set(pub) & others  # collision-free
    for p in pub[:20]:
        hid = course.hidden_id(p)
        assert hid.startswith("CHG-") and course.public_id(hid) == p
        assert course.change_info(p) == course.change_info(hid) and course.change_info(p)
        assert course.truth(p).correct == course.truth(hid).correct
        assert course.request(hid).request_id == p
    assert course.hidden_id("REQ-01475") == "REQ-01475"  # other ids are unchanged


def test_change_periods_match_the_exam_dates(course):
    periods = course.change_periods()
    for rid in course.ids("change"):
        start, end = periods[course.change_info(rid)["change"]]
        at = course.request(rid).received_at
        assert start <= at and (end is None or at < end)
    assert [k for k, (_, end) in periods.items() if end is not None] == ["alexandria_closed"]


# ---------------------------------------------------------------- the operator


def test_world_operator_is_silent_by_itself(course):
    door = OperatorDoor.for_course(course)
    assert door.built_in_silent
    silent = 0
    for rid in course.ids("stream"):
        t = course.truth(rid)
        if "customer_no_scrubber" not in t.rules_applied:
            continue
        rec = door.feedback(Decision(request_id=rid, system="t", ranking=[t.naive_best]))
        if rec.reason_code == "customer_no_scrubber":
            silent += 1
            raw = door.op.feedback(rid, t.naive_best)["message"]
            assert rec.feedback.message == raw == f"No. Take {door.op._name(t.correct, rid)}."
    assert silent == course.manifest["stream_counts"]["parana_corrected_stream"]


def test_wrapper_still_silences_an_operator_without_the_rule(course):
    door = OperatorDoor.for_course(course)
    door.op.silent_scrubber, door.built_in_silent = False, False  # as Paul's version 1 operator
    rid = next(r for r in course.ids("stream") if "customer_no_scrubber" in course.truth(r).rules_applied
               and door.op.feedback(r, course.truth(r).naive_best)["reason_code"] == "customer_no_scrubber")  # fmt: skip
    t = course.truth(rid)
    assert "scrubber" in door.op.feedback(rid, t.naive_best)["message"].lower()
    assert door.feedback(Decision(request_id=rid, system="t", ranking=[t.naive_best])).feedback.message.startswith("No. Take")


# ---------------------------------------------------------------- gate G1 on the world


def test_gate_g1_matches_the_world_report(course):
    spec = importlib.util.spec_from_file_location("check_g1", REPO / "scripts" / "check_g1.py")
    g1 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g1)
    rows_, ok = g1.compare(course)
    bad = [r for r in rows_ if not r["match"]]
    assert ok and not bad
    assert sum(r["split"] == "change" and "group" in r for r in rows_) == 4 * 12  # 4 baselines x 6 changes x 2


# ---------------------------------------------------------------- the harness on the world


def test_full_tier_asks_change_exams_own_and_end(course, b3_run):
    log = rows(b3_run)
    cfg = json.loads((b3_run / "config.json").read_text())
    assert cfg["splits"] == ["stream", "weekly", "retention", "change"]
    assert cfg["data_version"] == "argo-ext-1.0" and cfg["sim_dir"] == "sim-ext"
    dec = [r for r in log if r["kind"] == "decision"]
    ch = [r for r in dec if r["split"] == "change"]
    own = [r for r in ch if r["round"] == "own"]
    end = [r for r in ch if r["round"] == "end"]
    assert len(own) == 600 and len(end) == 500  # Alexandria closed (100 emails) is not asked again
    assert {course.change_info(r["request_id"])["change"] for r in end} == {
        "parana_no_scrubber", "lindqvist_ships", "delta_fert_blocked", "eu_ets", "alexandria_reopens"}  # fmt: skip
    assert all("round" not in r for r in dec if r["split"] != "change")
    # own round in time order with the stream and weekly emails, at the email's own week; end round after week 8
    timed = [r for r in dec if r["split"] in ("stream", "weekly") or r.get("round") == "own"]
    assert [r["received_at"] for r in timed] == sorted(r["received_at"] for r in timed)
    assert all(r["week"] == course.request(r["request_id"]).week for r in own)
    last_week = max(i for i, r in enumerate(log) if r["kind"] == "end_week")
    assert all(log.index(r) > last_week and r["week"] == 8 for r in end)
    # exams never get feedback; the log has only public ids
    change_ids = {r["request_id"] for r in ch}
    assert not any(r["kind"] == "feedback" and r["request_id"] in change_ids for r in log)
    assert "CHG-" not in (b3_run / "log.jsonl").read_text()
    assert all(r["request_id"].startswith("REQ-9") for r in ch)


def test_smoke_and_dev_tiers_have_no_change_exams(course, tmp_path):
    play(B3FirstLine(course), course, OperatorDoor.for_course(course), tmp_path, "smoke", "t")
    assert not any(r.get("split") == "change" for r in rows(tmp_path))


def test_b3_through_the_harness_equals_the_world_report(course, b3_run, vreport):
    q = quick_scores(b3_run, course)
    b3 = vreport["baselines_accuracy_pct"]["calculator_only_no_rules"]
    assert q["stream"]["pct"] == b3["stream/stream"] and q["stream"]["n"] == course.manifest["counts"]["stream/stream"]
    assert q["weekly"]["pct"] == b3["probes/weekly"]
    assert q["retention@0"]["pct"] == b3["probes/retention"]
    assert q["change@own"]["pct"] == b3["probes/change"]


# ---------------------------------------------------------------- scores and report


def test_change_exam_scores_by_hand():
    key = {
        "a": Key(correct="S1", exam_change="eu_ets", control=False, deciding=["eu_ets"]),
        "b": Key(correct="S2", exam_change="eu_ets", control=False, deciding=["eu_ets", "lindqvist_ships"]),
        "c": Key(correct="S3", exam_change="eu_ets", control=True, deciding=[]),
        "d": Key(correct="S4", exam_change="eu_ets", control=True, deciding=["lindqvist_ships"]),
        "x": Key(correct=NO_SHIP),
    }

    def dec(rid, choice, rd):
        return {"kind": "decision", "split": "change", "request_id": rid, "choice": choice, "ranking": [choice],
                "week": 5, "round": rd}  # fmt: skip

    rs = [dec("a", "S1", "own"), dec("b", "S9", "own"), dec("c", "S3", "own"), dec("d", "S9", "own"), dec("a", "S9", "end"),
          {"kind": "decision", "split": "stream", "request_id": "x", "choice": NO_SHIP, "ranking": [NO_SHIP]}]  # fmt: skip
    out = change_exam_scores(rs, key)
    assert out["all"]["own"]["n"] == 4 and out["all"]["end"]["n"] == 1
    own = out["changes"]["eu_ets"]["rounds"]["own"]
    assert (own["decides"]["n"], own["decides"]["top1"]) == (2, 50.0)
    assert (own["control"]["n"], own["control"]["top1"]) == (2, 50.0)  # all controls
    assert (own["control_clean"]["n"], own["control_clean"]["top1"]) == (1, 100.0)  # deciding_changes == []
    assert (own["decides_single"]["n"], own["decides_single"]["top1"]) == (1, 100.0)
    assert own["control_clean"]["range"] == [100.0, 100.0] and own["decides"]["range"] is not None
    assert out["changes"]["eu_ets"]["rounds"]["end"]["decides"]["top1"] == 0.0
    assert change_exam_scores(rs[-1:], key) == {}


def test_scores_keep_change_rounds_apart():
    """splits never has one merged "change" number: change@own and change@end, each with its own n and range."""
    key = {"a": Key(correct="S1", exam_change="eu_ets", control=False, deciding=["eu_ets"]),
           "b": Key(correct="S2", exam_change="eu_ets", control=True, deciding=[])}  # fmt: skip

    def dec(rid, choice, rd):
        return {"kind": "decision", "split": "change", "request_id": rid, "choice": choice, "ranking": [choice],
                "week": 8, "round": rd}  # fmt: skip

    rs = [dec("a", "S1", "own"), dec("b", "S2", "own"), dec("a", "S9", "end")]
    s = metrics.score_rows({}, rs, key, {})
    assert set(s["splits"]) == {"change@own", "change@end"}
    own, end = s["splits"]["change@own"]["all"], s["splits"]["change@end"]["all"]
    assert (own["n"], own["top1"], own["range"]) == (2, 100.0, [100.0, 100.0])
    assert (end["n"], end["top1"], end["range"]) == (1, 0.0, [0.0, 0.0])


def test_scores_use_the_run_world(course, b3_run, vreport):
    s = metrics.score_run(b3_run, Course())  # a course of another world is not used for this run
    assert s["data_version"] == "argo-ext-1.0"
    assert s["splits"]["stream"]["all"]["top1"] == vreport["baselines_accuracy_pct"]["calculator_only_no_rules"]["stream/stream"]
    ce = s["change_exams"]["changes"]
    paul = vreport["change_exam_baselines_accuracy_pct"]["calculator_only_no_rules"]
    for c, v in ce.items():
        assert v["rounds"]["own"]["decides"]["top1"] == paul[f"{c}/decides"]
        assert v["rounds"]["own"]["control"]["top1"] == paul[f"{c}/control"]
    assert "change" not in s["splits"]
    assert (s["splits"]["change@own"]["all"]["n"], s["splits"]["change@end"]["all"]["n"]) == (600, 500)
    assert s["splits"]["change@own"]["all"]["top1"] == vreport["baselines_accuracy_pct"]["calculator_only_no_rules"]["probes/change"]
    # clean controls: counted from the labels (deciding_changes == [])
    labs = [json.loads(x) for x in (course.data / "probes/change_labels.jsonl").read_text().splitlines() if x.strip()]
    for c, v in ce.items():
        clean = sum(lab["change"] == c and lab["control"] and not lab["deciding_changes"] for lab in labs)
        single = sum(lab["change"] == c and not lab["control"] and lab["deciding_changes"] == [c] for lab in labs)
        assert v["rounds"]["own"]["control_clean"]["n"] == clean
        assert v["rounds"]["own"]["decides_single"]["n"] == single
    assert ce["parana_no_scrubber"]["rounds"]["own"]["control_clean"]["top1"] == 100.0


def test_report_has_change_exams_only_for_runs_with_the_split(course, b3_run, tmp_path):
    runs = tmp_path / "runs"
    shutil.copytree(b3_run, runs / "ext1-b3-full")
    paul = Course()
    play(B3FirstLine(paul), paul, OperatorDoor(), runs / "b3-smoke", "smoke", "b3-smoke")
    out = report.build_all(runs, tmp_path / "results", tmp_path / "viewer", course=paul)
    table = (tmp_path / "results/table.md").read_text()
    assert "## Change exams" in table
    assert ("| ext1-b3-full | B3 | argo-ext-1.0 | Alexandria closes | own | 0.0 (50) | 0.0 (50) | 87.5 (32) | "
            "86.0 (50) |") in table  # decides, decides only this change, clean controls, all controls
    assert "| change@own | 600 |" in table and "| change@end | 500 |" in table and "| full | - | change |" not in table
    assert "| b3-smoke | B3 | smoke | - | stream | 85 |" in table  # Paul's run, old row format
    assert "world argo-ext-1.0" in table and "b3-smoke | B3 | course-1.0" not in table
    assert tmp_path / "results/figures/change_exams.png" in out["figures"]
    viewer = (tmp_path / "viewer/data.js").read_text()
    assert '"run_id":"b3-smoke"' in viewer and '"run_id":"ext1-b3-full"' not in viewer
    ext = (tmp_path / "viewer/data_ext.js").read_text()
    assert out["viewer_data_ext"] == tmp_path / "viewer/data_ext.js"
    assert '"run_id":"ext1-b3-full"' in ext and '"run_id":"b3-smoke"' not in ext
    assert '"world":"argo-ext-1.0"' in ext and '"world":"course-1.0"' in viewer
    assert "CHG-" not in ext
    # no change exam run: no table, no figure
    shutil.rmtree(runs / "ext1-b3-full")
    out = report.build_all(runs, tmp_path / "r2", tmp_path / "v2", course=paul)
    assert "viewer_data_ext" not in out and not (tmp_path / "v2/data_ext.js").exists()
    assert "## Change exams" not in (tmp_path / "r2/table.md").read_text()
    assert not any(p.name == "change_exams.png" for p in out["figures"])


def test_fleet_positions_of_one_email(course):
    """REQ-01475 (first stream email of ext-1): values read by hand from stream_requests.jsonl."""
    pos = course.fleet_positions("REQ-01475")
    assert len(pos) == 14 and not any(v.startswith("LQ-") for v in pos)  # the 8 Lindqvist ships come on 15 Oct
    assert pos["AB-01"] == ("CIABJ", datetime(2026, 10, 1, 7, 17, tzinfo=UTC))
    assert pos["AB-02"] == ("BRRIG", datetime(2026, 11, 19, 0, 58, 49, tzinfo=UTC))
    assert "AB-03" not in course.fleet_positions("REQ-01811")  # Alster Bay is sold on 5 Nov
