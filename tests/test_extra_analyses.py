"""scripts/extra_analyses.py on tiny hand-made runs over the ext-1 world. No model; every expected value is counted
by hand from the rows written here."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from argo.eval import metrics
from argo.schemas import NO_SHIP
from argo.sim.course import Course

REPO = Path(__file__).resolve().parents[1]
WORLD = REPO / "data" / "worlds" / "ext-1"
SYSTEMS = {"V4b replay": "v4b-replay-r-full", "V4b no replay": "v4b-noreplay-r-full", "V4c-move-r": "v4c-move-r-full",
           "V4c-r": "v4c-r-full"}  # fmt: skip
PAIRS = [("V4b replay", "V4b no replay")]

pytestmark = pytest.mark.skipif(not (WORLD / "manifest.json").exists(), reason="ext-1 world not generated")


@pytest.fixture(scope="module")
def ea():
    spec = importlib.util.spec_from_file_location("extra_analyses", REPO / "scripts" / "extra_analyses.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["extra_analyses"] = mod  # the module's dataclass looks itself up there
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def course():
    return Course.from_world(WORLD)


def table(course, rid):
    return [q.vessel_id for q in course.request(rid).table]


def dec(course, split, rid, week, choice, rnd=None):
    t = table(course, rid)
    row = {"kind": "decision", "split": split, "request_id": rid, "week": week, "choice": choice,
           "ranking": [choice] + [x for x in [*t, NO_SHIP] if x != choice], "table": t, "automatic": False,
           "seconds": 0.1, "notebook_ids": []}  # fmt: skip
    if rnd:
        row["round"] = rnd
    return row


def pick(course):
    """Two Parana decides emails (one decline, one ship), two stream emails where line A is right, one retention."""
    parana = {"decline": None, "ship": None}
    for rid in course.ids("change"):
        info = course.change_info(rid)
        if info["change"] != "parana_no_scrubber" or info["control"]:
            continue
        correct = course.truth(rid).correct
        typ = "decline" if correct == NO_SHIP else "ship"
        if parana[typ] is None and len(table(course, rid)) >= 2:
            parana[typ] = (rid, correct)
    stream = [rid for rid in course.ids("stream")
              if len(t := table(course, rid)) >= 2 and course.truth(rid).correct == t[0]][:2]  # fmt: skip
    ret = next(rid for rid in course.ids("retention") if len(table(course, rid)) >= 2)
    return parana, stream, ret


def write_run(runs: Path, run_id: str, system: str, rows: list[dict], course) -> Path:
    d = runs / run_id
    d.mkdir(parents=True)
    cfg = {"run_id": run_id, "system": system, "tier": "full", "git_commit": "test",
           "data_version": course.manifest["version"]} | course.describe()  # fmt: skip
    (d / "config.json").write_text(json.dumps(cfg))
    (d / "log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (d / "done.json").write_text("{}")
    metrics.score_run(d, course)
    return d


@pytest.fixture(scope="module")
def result(ea, course, tmp_path_factory):
    runs = tmp_path_factory.mktemp("runs")
    parana, stream, ret = pick(course)
    (dec_rid, _), (ship_rid, ship) = parana["decline"], parana["ship"]
    wrong_ship = next(v for v in table(course, ship_rid) if v != ship)
    s1, s2 = stream
    t_ret = table(course, ret)

    def fb(rid, ok):
        return {"kind": "feedback", "request_id": rid, "accepted": ok, "final": "x", "message": "x"}

    # no replay: Parana right at `own` (decline and ship), wrong at `end`; line B on both week-6 stream emails
    noreplay = [
        dec(course, "change", dec_rid, 2, NO_SHIP, "own"), dec(course, "change", ship_rid, 2, ship, "own"),
        dec(course, "change", dec_rid, 9, table(course, dec_rid)[0], "end"),
        dec(course, "change", ship_rid, 9, NO_SHIP, "end"),
        dec(course, "stream", s1, 1, table(course, s1)[0]), fb(s1, True),
        dec(course, "stream", s2, 6, table(course, s2)[1]), fb(s2, False),
        dec(course, "retention", ret, 0, t_ret[0]), dec(course, "retention", ret, 4, t_ret[0]),
    ]  # fmt: skip
    # replay: Parana wrong at `own`, the same stream emails on line A, one old-skills answer different
    replay = [
        dec(course, "change", dec_rid, 2, table(course, dec_rid)[0], "own"),
        dec(course, "change", ship_rid, 2, wrong_ship, "own"),
        dec(course, "stream", s1, 1, table(course, s1)[0]), fb(s1, True),
        dec(course, "stream", s2, 6, table(course, s2)[0]), fb(s2, True),
        dec(course, "retention", ret, 0, t_ret[0]), dec(course, "retention", ret, 4, t_ret[1]),
    ]  # fmt: skip
    moves = [
        {"kind": "train", "week": 1, "examples": 5, "seconds": 1.0,
         "moves": [{"week": 1, "entry": "r1", "type": "rule", "result": "moved to brain"},
                   {"week": 1, "entry": "f1", "type": "fact", "result": "kept"}]},
        {"kind": "train", "week": 2, "examples": 7, "seconds": 1.0,
         "moves": [{"week": 2, "entry": "f2", "type": "fact", "result": "moved to brain"}]},
        dec(course, "stream", s1, 1, table(course, s1)[0]),
    ]  # fmt: skip
    write_run(runs, "t-v4b-noreplay-r-full", "V4b-no-replay", noreplay, course)
    write_run(runs, "t-v4b-replay-r-full", "V4b-replay", replay, course)
    write_run(runs, "t-v4c-move-r-full", "V4c-move", moves, course)
    running = runs / "t-v4c-r-full"  # a run still going: no done.json, a log that is not even valid JSON
    running.mkdir()
    (running / "log.jsonl").write_text("{not json\n")
    return ea.build(runs, ["t"], PAIRS, SYSTEMS)


def num(result, nid):
    return next(e for e in result["numbers"] if e["id"] == nid)


def test_unfinished_run_is_skipped(result):
    skipped = result["worlds"]["t"]["skipped"]
    assert [s["run_id"] for s in skipped] == ["t-v4c-r-full"]
    assert "done.json" in skipped[0]["reason"]


def test_parana_split_and_backward_transfer(result):
    per = result["worlds"]["t"]["per_run"]
    assert per["V4b no replay"]["parana_split"] == {
        "own": {"decline": {"right": 1, "n": 1}, "ship": {"right": 1, "n": 1}},
        "end": {"decline": {"right": 0, "n": 1}, "ship": {"right": 0, "n": 1}},
    }
    bt = per["V4b no replay"]["backward_transfer"]["parana_no_scrubber"]["decides"]
    assert (bt["own"], bt["end"], bt["diff"], bt["diff_whole"], bt["n_own"]) == (100.0, 0.0, -100.0, -100, 2)
    assert bt["matches_scores_json"]
    assert per["V4b replay"]["backward_transfer"] == {}  # no `end` round


def test_week6_line_b_alarm_moves(result):
    e = num(result, "t.v4b_noreplay.stream_week6_line_b")
    assert (e["value"], e["n"]) == (1, 1)
    assert "cited" not in e  # only ext-1 numbers are checked against the paper
    assert num(result, "t.v4b_noreplay.stream_week6_right")["value"] == 0  # line A was right
    a = num(result, "t.v4b_noreplay.alarm_week6")
    assert (a["value"], a["n"]) == ([0, True], 1)  # every earlier suggestion accepted, this week none
    m = num(result, "t.v4c_move.moves")["value"]
    assert m == {"checked": 3, "moved": 2, "moved_by_type": {"rule": 1, "fact": 1}, "not_moved": {"fact: kept": 1}}
    t = num(result, "t.training_examples.V4c-move-r")
    assert (t["value"], t["n"]) == (12, 2)


def test_same_choices_and_paired(result):
    sc = num(result, "t.v4b.retention_same_choices")
    assert (sc["value"], sc["n"]) == (1, 2)
    p = result["worlds"]["t"]["paired"]["V4b replay vs V4b no replay"]
    assert (p["parana@own"]["n"], p["parana@own"]["diff"]) == (2, -100.0)
    assert (p["stream"]["n"], p["stream"]["diff"]) == (2, 50.0)  # replay right on s2, no replay wrong
    assert "change@end" not in p  # replay has no `end` round: no common emails


def test_rounding_half_up(ea):
    assert [ea.round_half_up(x) for x in (29.5, -29.5, 8.8, -0.4, 0.5)] == [30, -30, 9, 0, 1]
