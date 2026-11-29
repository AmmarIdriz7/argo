"""scripts/fresh_scores.py (build design 1.10): the scores of the fresh runs. No model is loaded.

Two kinds of run folders are used:
  - a HAND-MADE run of six real look-world emails, so every count can be checked by hand (the facts of the six
    emails are written next to `HAND` below);
  - FAKE runs: the real harness over the 8 test weeks with ReadingFake (a reader of the prompt text, no model).
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fresh_scores as fs  # noqa: E402

from argo.config import load_config  # noqa: E402
from argo.eval import fresh_eval as fe  # noqa: E402

HAS_WORLD = (ROOT / "data/worlds/ext-1/manifest.json").exists()
HAS_B3 = (ROOT / "runs/ext1-b3-full/log.jsonl").exists()
needs_world = pytest.mark.skipif(not HAS_WORLD, reason="ext-1 not built here")
LOOK = {"data_version": "argo-ext-1.0", "data_dir": "data/worlds/ext-1", "sim_dir": "sim-ext"}

# Six stream emails of the look world, in time order (facts read from the world on 28 Nov):
#   REQ-01475  week 1  safe                    right answer AB-07 (the calculator's ship)
#   REQ-01483  week 1  safe                    right answer AB-07
#   REQ-01546  week 2  delta, named ship       table AB-01 (Elbe Trader), AB-09, AB-05; right answer AB-09
#   REQ-01609  week 3  delta, Parana scrubber  table AB-12, LQ-07; right answer no ship
#   REQ-01616  week 3  delta, Parana scrubber  table LQ-04, AB-12, LQ-05; right answer LQ-05
#   REQ-01801  week 5  EU carbon decides: never counted
# (request id, week, time, table, the answer our hand-made system gives, the operator's reply or None)
MAGHREB_RULE = "Customer rule for Maghreb Milling: they do not take Elbe Trader."
PARANA_RULE = "Customer rule for Parana Grains: they do not accept ships with a scrubber."
HAND = [
    ("REQ-01475", 1, "2026-10-01T07:17:00+00:00", ["AB-07", "AB-09", "AB-10"], "AB-07", None),  # safe, right
    ("REQ-01483", 1, "2026-10-01T15:59:00+00:00", ["AB-07", "AB-11"], "NO_SHIP", ("AB-07", "We can do this one with Hanse Pioneer.")),
    ("REQ-01546", 2, "2026-10-08T11:06:00+00:00", ["AB-01", "AB-09", "AB-05"], "AB-01", ("AB-09", MAGHREB_RULE + " Take Moorburg.")),
    ("REQ-01609", 3, "2026-10-15T11:50:00+00:00", ["AB-12", "LQ-07"], "AB-12", ("NO_SHIP", PARANA_RULE + " No ship for this one.")),
    ("REQ-01616", 3, "2026-10-16T07:08:00+00:00", ["LQ-04", "AB-12", "LQ-05"], "LQ-05", None),  # delta, right
    ("REQ-01801", 5, "2026-11-04T17:12:00+00:00", ["LQ-04", "AB-01", "AB-12"], "LQ-04", None),  # carbon: left out
]


def write_lines(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def hand_run(runs: Path, name: str = "fresh-r2-ext1-9", system: str = "F-R2", finished: bool = True,
             extra_rows: dict[str, list[dict]] | None = None) -> Path:  # fmt: skip
    """A run folder written by hand from HAND. `extra_rows`: request id -> log rows put right BEFORE its decision
    (the funnel test puts notebook rows there)."""
    run_dir = runs / name
    rows: list[dict] = []
    for rid, week, at, table, choice, reply in HAND:
        rows += (extra_rows or {}).get(rid, [])
        rows.append({"kind": "decision", "split": "stream", "request_id": rid, "received_at": at, "week": week,
                     "choice": choice, "ranking": [choice], "table": table, "automatic": False, "seconds": 0.0,
                     "notebook_ids": []})  # fmt: skip
        if reply is None:
            rows.append({"kind": "feedback", "request_id": rid, "accepted": True, "final": choice, "message": "Ok."})
        else:
            rows.append({"kind": "feedback", "request_id": rid, "accepted": False, "final": reply[0], "message": reply[1]})
    write_lines(run_dir / "log.jsonl", rows)
    config = {"run_id": name, "system": system, "tier": "full", **LOOK, "finished": "2026-11-29T06:00:00+00:00" if finished else None}
    (run_dir / "config.json").write_text(json.dumps(config))
    (run_dir / "fresh.json").write_text(json.dumps({"system": system, "filing": "key", "adapter": None,
                                                    "thresholds": {"q1": 0.5, "q2": 0.5}}))  # fmt: skip
    if finished:
        (run_dir / "done.json").write_text(json.dumps({"run_id": name}))
    return run_dir


def fake_run(runs: Path, results: Path, run_id: str, system: str = "F-R2", tier: str = "full") -> Path:
    """One run of the real harness with ReadingFake (no model), as scripts/run.py would write it."""
    from argo.eval.harness import play
    from argo.fresh.questions import ReadingFake
    from argo.fresh.system import make_fresh_system
    from argo.sim.course import Course
    from argo.sim.operator import OperatorDoor

    with pytest.MonkeyPatch.context() as mp:  # never read the real chosen.json, never write a real run folder
        mp.setenv("FRESH_RESULTS", str(results))
        mp.setenv("FRESH_RUNS", str(runs))
        mp.delenv("ARGO_FRESH_FAKE", raising=False)
        config = load_config(ROOT / "configs/fresh_look.yaml")
        course = Course.from_config(config)
        system_ = make_fresh_system(system, config, score_model=ReadingFake())
        play(system_, course, OperatorDoor.for_course(course, explain=True), runs / run_id, tier, run_id, cfg=config)
    (runs / run_id / "done.json").write_text(json.dumps({"run_id": run_id}))
    return runs / run_id


@pytest.fixture(scope="module")
def night(tmp_path_factory):
    """A small night: R2 over the 8 test weeks (no weekly training, so no other package is needed) and R1."""
    root = tmp_path_factory.mktemp("night")
    runs, results = root / "runs", root / "results"
    fake_run(runs, results, "fresh-r2-ext1-1", "F-R2")
    fake_run(runs, results, "fresh-r1-ext1-1", "F-R1")
    return root


# ---------------------------------------------------------------- small pieces, no world needed


def test_a_number_with_n_below_20_is_marked_too_few():
    assert fs.cell(3, 7) == {"right": 3, "n": 7, "too_few": True}
    assert fs.cell(19, 20)["too_few"] is False


def test_read_jsonl_leaves_out_a_half_written_last_line(tmp_path):
    path = tmp_path / "log.jsonl"
    path.write_text('{"a": 1}\n{"a": 2}\n{"a": 3, "b"')
    assert fs.read_jsonl(path) == [{"a": 1}, {"a": 2}]
    assert fs.read_jsonl(tmp_path / "missing.jsonl") == []
    assert fs.read_json(tmp_path / "missing.json") is None


def test_role_of_and_pick():
    assert fs.role_of("fresh-r4-ext1-1") == ("r4", "ext1")
    assert fs.role_of("dry-fresh-r4file-ext1-1", dry=True) == ("r4file", "ext1")
    # the "dry-" in front is never dropped silently: each kind of night knows only its own names
    assert fs.role_of("dry-fresh-r4file-ext1-1") is None and fs.role_of("fresh-r4-ext1-1", dry=True) is None
    assert fs.role_of("fresh-r4-seed2-1b") == ("r4", "seed2")
    assert fs.role_of("ext1-b3-full") is None
    runs = {"fresh-r4-ext1-1": {"state": fs.NOT_FINISHED}, "fresh-r4-ext1-1b": {"state": fs.FINISHED},
            "fresh-r1-ext1-1": {"state": fs.FINISHED}}  # fmt: skip
    assert fs.pick(runs, "r4")[0] == "fresh-r4-ext1-1b"  # the finished try wins
    assert fs.pick(runs, "r3") == (None, None)
    assert fs.pick(runs, "r4", "seed2") == (None, None)


def test_a_leftover_dry_run_is_never_picked_for_a_real_night():
    runs = {"fresh-r4-ext1-1": {"state": fs.NOT_FINISHED}, "dry-fresh-r4-ext1-1": {"state": fs.FINISHED}}
    assert fs.pick(runs, "r4")[0] == "fresh-r4-ext1-1"  # the finished dry run does not win over the real half run
    assert fs.pick(runs, "r4", dry=True)[0] == "dry-fresh-r4-ext1-1"
    assert fs.pick({"dry-fresh-r4-ext1-1": {"state": fs.FINISHED}}, "r4") == (None, None)


def test_find_runs_takes_only_the_runs_of_its_own_kind_of_night(tmp_path, monkeypatch):
    for name in ("fresh-r4-ext1-1", "dry-fresh-r4-ext1-1", "dry-fresh-r1-ext1-1", "ext1-b3-full"):
        write_lines(tmp_path / name / "log.jsonl", [{"kind": "decision"}])
    assert [p.name for p in fs.find_runs(tmp_path)] == ["fresh-r4-ext1-1"]
    assert [p.name for p in fs.find_runs(tmp_path, dry=True)] == ["dry-fresh-r1-ext1-1", "dry-fresh-r4-ext1-1"]
    # the switch: FRESH_FAKE=1 or an explicit flag; build() writes the mode into scores.json
    monkeypatch.delenv("FRESH_FAKE", raising=False)
    assert fs.dry_mode() is False and fs.dry_mode(True) is True
    out = fs.build(tmp_path, b3_dir=tmp_path / "none", config=tmp_path / "no.yaml", write_run_files=False)
    assert out["dry"] is False and list(out["runs"]) == ["fresh-r4-ext1-1"]
    monkeypatch.setenv("FRESH_FAKE", "1")
    assert fs.dry_mode() is True and fs.dry_mode(False) is False
    out = fs.build(tmp_path, b3_dir=tmp_path / "none", config=tmp_path / "no.yaml", write_run_files=False)
    assert out["dry"] is True and sorted(out["runs"]) == ["dry-fresh-r1-ext1-1", "dry-fresh-r4-ext1-1"]


def test_the_gate_c_bar_is_read_from_the_config(tmp_path):
    assert fs.gate_c_bar(tmp_path / "no.yaml") == {"delta_min": 59, "safe_broken_max": 6}  # the fallback
    assert fs.gate_c_bar() == {"delta_min": 59, "safe_broken_max": 6}  # configs/fresh_look.yaml today
    other = tmp_path / "other.yaml"
    other.write_text("fresh:\n  gates:\n    c: {delta_min: 70, safe_broken_max: 3}\n")
    assert fs.gate_c_bar(other) == {"delta_min": 70, "safe_broken_max": 3}
    assert fs.works_bar(other) == fs.WORKS_BAR  # a bar the config does not give keeps its fallback


def test_read_gates_sorts_by_round_and_ignores_broken_files(tmp_path):
    for name, d in (("fresh-gatec-ext1-1", {"gate": "C", "round": 1}), ("fresh-gatea-ext1-1", {"gate": "A", "round": 1}),
                    ("fresh-gatec-ext1-0", {"gate": "C", "round": 0})):  # fmt: skip
        (tmp_path / "gates" / name).mkdir(parents=True)
        (tmp_path / "gates" / name / "result.json").write_text(json.dumps(d))
    (tmp_path / "gates" / "half").mkdir()
    (tmp_path / "gates" / "half" / "result.json").write_text('{"gate": "B", "rou')
    assert [g["id"] for g in fs.read_gates(tmp_path)] == ["fresh-gatec-ext1-0", "fresh-gatea-ext1-1", "fresh-gatec-ext1-1"]
    assert fs.read_gates(tmp_path / "nothing") == []


def test_question_counts_by_hand():
    rows = [{"kind": "decision", "split": "stream", "automatic": False},  # call 1
            {"kind": "decision", "split": "stream", "automatic": True},  # no call: the harness answered
            {"kind": "decision", "split": "weekly", "automatic": False},  # call 2
            {"kind": "decision", "split": "stream", "automatic": False}]  # call 3  # fmt: skip
    questions = [
        {"call": 1, "q": "q1", "asked": False},
        {"call": 1, "q": "q2", "asked": False},
        {"call": 2, "q": "q1", "asked": True, "tokens": 50, "title_only": []},
        {"call": 3, "q": "q1", "asked": True, "tokens": 60, "title_only": []},
        {"call": 3, "q": "q2", "asked": True, "tokens": 100, "title_only": ["customer:parana grains"]},
        {"call": 3, "q": "q2", "asked": True, "tokens": 90, "title_only": [], "extra": True},
    ]
    got = fs.question_counts(questions, rows)
    assert got["stream"]["per_question"] == {"q1": {"asked": 1, "skipped": 1}, "q2": {"asked": 1, "skipped": 1}}
    assert (got["stream"]["emails"], got["stream"]["emails_asked"]) == (2, 1)
    assert got["stream"]["title_only_questions"] == 1 and got["stream"]["extra_questions"] == 1
    assert (got["stream"]["tokens_mean"], got["stream"]["tokens_max"]) == (80.0, 100)
    assert got["all"]["per_question"]["q1"] == {"asked": 2, "skipped": 1} and got["all"]["emails"] == 3


def test_repeat_counts_by_hand():
    got = fs.repeat_counts([{"week": 3, "sentence": "House rule: we do not ballast more than 4,500 nm."},
                            {"week": 3, "sentence": PARANA_RULE}, {"week": 5, "sentence": PARANA_RULE}])  # fmt: skip
    assert got == {"n": 3, "by_week": {"3": 2, "5": 1}, "by_kind": {"ballast_habit": 1, "parana_scrubber": 2}}


def test_it_works_needs_all_three_bars_and_a_finished_run():
    def stream(delta, broken, parana):
        return {"delta_right": delta, "safe_broken": broken, "by_kind": {"parana_scrubber": {"n": 28, "right": parana}}}

    assert fs.works(stream(49, 6, 22), fs.WORKS_BAR, True)["works"] is True
    assert fs.works(stream(48, 6, 22), fs.WORKS_BAR, True)["works"] is False  # one delta email too few
    assert fs.works(stream(49, 7, 22), fs.WORKS_BAR, True)["works"] is False  # one safe email too many
    assert fs.works(stream(49, 6, 21), fs.WORKS_BAR, True)["works"] is False  # too few operator-only emails
    assert fs.works(stream(98, 0, 28), fs.WORKS_BAR, False)["works"] is None  # not finished: no verdict
    assert fs.works_bar(ROOT / "configs/fresh_look.yaml") == {"delta_min": 49, "safe_broken_max": 6, "operator_min": 22}
    assert fs.works_bar(Path("/no/such/config.yaml")) == fs.WORKS_BAR


# ---------------------------------------------------------------- the hand-made run: counts checked by hand


@needs_world
def test_hand_made_run_counts(tmp_path):
    s = fs.score_run(hand_run(tmp_path))
    assert s["state"] == fs.FINISHED and s["system"] == "F-R2" and s["filing_label"] == "filing by key (given)"
    st = s["stream"]
    # 6 emails: 1 carbon left out; of the 5 counted, 3 delta (1 right) and 2 safe (1 broken)
    assert (st["n"], st["carbon_left_out"]) == (5, 1)
    assert (st["delta_n"], st["delta_right"], st["safe_n"], st["safe_broken"]) == (3, 1, 2, 1)
    assert s["by_kind"]["parana_scrubber"] == {"right": 1, "n": 2, "too_few": True}
    assert s["by_kind"]["maghreb_elbe"] == {"right": 0, "n": 1, "too_few": True}
    assert s["by_kind"]["closed_port"]["n"] == 0
    assert s["operator_only"] == {"right": 1, "n": 3, "too_few": True}
    # per week: week 1 has the two safe emails, week 3 the two Parana emails, week 5 only the carbon email
    assert (s["weeks"]["1"]["safe_n"], s["weeks"]["1"]["safe_broken"]) == (2, 1)
    assert (s["weeks"]["3"]["delta_n"], s["weeks"]["3"]["delta_right"]) == (2, 1)
    assert s["weeks"]["5"]["n"] == 0 and s["weeks"]["5"]["carbon_left_out"] == 1
    # what it did on the wrong ones
    assert s["wrong"]["delta"] == {"maghreb_elbe": {"calculator_ship": 1, "no_ship": 0, "other_ship": 0},
                                   "parana_scrubber": {"calculator_ship": 1, "no_ship": 0, "other_ship": 0}}  # fmt: skip
    assert s["wrong"]["safe"] == {"no_ship": 1, "other_ship": 0}
    # before and after the first correction: the corrected email itself is "before"
    parana = s["before_after"]["parana_scrubber"]
    assert (parana["first_correction"], parana["week"]) == ("REQ-01609", 3)
    assert (parana["before"]["right"], parana["before"]["n"]) == (0, 1)
    assert (parana["after"]["right"], parana["after"]["n"]) == (1, 1)
    named = s["before_after"]["maghreb_elbe"]
    assert named["first_correction"] == "REQ-01546" and named["after"]["n"] == 0
    assert s["before_after"]["closed_port"]["first_correction"] is None  # never corrected: nothing "after"
    # the correction of the safe email REQ-01483 is not a correction of a kind of rule
    assert all(v["first_correction"] != "REQ-01483" for v in s["before_after"].values())
    assert s["grid"] is None and s["works"]["works"] is False and s["works"]["delta_ok"] is False


@needs_world
def test_a_half_written_run_is_scored_and_marked_not_finished(tmp_path):
    run_dir = hand_run(tmp_path, finished=False)
    with (run_dir / "log.jsonl").open("a") as f:
        f.write('{"kind": "decision", "split": "stream", "request_id": "REQ-019')  # the run died in this line
    s = fs.score_run(run_dir)
    assert s["state"] == fs.NOT_FINISHED
    assert s["stream"]["n"] == 5  # the half line is not counted
    assert s["works"]["works"] is None  # no verdict from half a run


FILING_LINE = {"request_id": "REQ-01609", "sentence": PARANA_RULE, "chosen": "customer:parana grains"}


@needs_world
def test_a_half_written_filing_file_costs_the_run_no_number(tmp_path, monkeypatch, capsys):
    """A run that was killed in the middle (H4): the last line of filing.jsonl is half written."""
    run_dir = hand_run(tmp_path, "fresh-r4-ext1-1", system="F-R4", finished=False)
    (run_dir / "filing.jsonl").write_text(json.dumps(FILING_LINE) + "\n" + '{"request_id": "REQ-01616", "sent')
    s = fs.safe_score(run_dir)
    assert s["state"] == fs.NOT_FINISHED and s["errors"] == {}
    assert (s["stream"]["delta_right"], s["stream"]["delta_n"]) == (1, 3)  # the stream numbers are all there
    f = s["filing_scores"]
    assert (f["n"], f["right"], f["lines_left_out"]) == (1, 1, 1)  # the whole line is counted, the half one is not
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path))
    assert fs.main(["--note", "fresh-r4-ext1-1"]) == 0
    assert capsys.readouterr().out == "delta 1/3, safe broken 1/2\n"  # the status note is not an empty line


@needs_world
def test_one_part_that_raises_costs_only_that_part(tmp_path, monkeypatch):
    def boom(*_a, **_k):
        raise KeyError("week")

    monkeypatch.setattr(fs, "before_after", boom)
    monkeypatch.setattr(fs, "filing_scores", boom)
    s = fs.safe_score(hand_run(tmp_path))
    assert s["state"] == fs.FINISHED and s["stream"]["n"] == 5 and s["by_kind"]["parana_scrubber"]["n"] == 2
    assert s["before_after"] is None and s["filing_scores"] is None
    assert s["errors"] == {"before_after": "KeyError: 'week'", "filing_scores": "KeyError: 'week'"}
    assert s["wrong"]["safe"] == {"no_ship": 1, "other_ship": 0} and s["repeats"]["n"] == 0  # the other parts stay


def test_a_missing_run_did_not_run_and_has_no_numbers(tmp_path):
    s = fs.score_run(tmp_path / "fresh-r4-ext1-1")
    assert s["state"] == fs.DID_NOT_RUN and s["why"]
    assert "stream" not in s  # never a 0 for a run that did not run
    (tmp_path / "fresh-r3-ext1-1").mkdir()
    (tmp_path / "fresh-r3-ext1-1" / "config.json").write_text('{"system": "F-R3"')  # half-written config
    assert fs.score_run(tmp_path / "fresh-r3-ext1-1")["state"] == fs.DID_NOT_RUN


@needs_world
@pytest.mark.parametrize("system", ["B4", "B5"])
def test_b4_and_b5_are_left_out(tmp_path, system):
    hand_run(tmp_path, "fresh-b-ext1-1", system=system)
    hand_run(tmp_path, "fresh-r2-ext1-9")
    out = fs.build(tmp_path, ["fresh-b-ext1-1", "fresh-r2-ext1-9"], b3_dir=tmp_path / "none", write_run_files=False)
    assert list(out["runs"]) == ["fresh-r2-ext1-9"]
    assert [x["run"] for x in out["left_out"]] == ["fresh-b-ext1-1"] and system in out["left_out"][0]["why"]


def test_a_run_on_the_exam_world_is_never_opened(tmp_path):
    from argo.sim.course import SEALED

    run_dir = tmp_path / "fresh-r4-seed3-1"
    write_lines(run_dir / "log.jsonl", [{"kind": "decision", "split": "stream", "request_id": "REQ-1", "choice": "X"}])
    (run_dir / "config.json").write_text(json.dumps({"system": "F-R4", "data_version": next(iter(SEALED))}))
    s = fs.score_run(run_dir)  # would raise SealedWorld if it tried to load the world
    assert s["state"] == "left out" and "sealed" in s["why"]


# ---------------------------------------------------------------- fake runs through the real harness


@needs_world
def test_fake_r2_run_gives_the_numbers_of_plan_5(night):
    s = fs.score_run(night / "runs" / "fresh-r2-ext1-1")
    st = s["stream"]
    # plan 5: 331 test emails, 2 not counted, 329 counted = 231 safe + 98 delta
    assert (st["n"], st["carbon_left_out"], st["safe_n"], st["delta_n"]) == (329, 2, 231, 98)
    assert {k: v["n"] for k, v in s["by_kind"].items()} == {
        "closed_port": 20, "age_limit": 20, "blocked_customer": 14, "parana_scrubber": 28, "ballast_habit": 9,
        "maghreb_elbe": 7}  # fmt: skip
    # a careful reader with corrections on cards gets the "best possible" column of plan 5: 20, 20, 14, 27, 8, 6
    assert {k: v["right"] for k, v in s["by_kind"].items()} == {
        "closed_port": 20, "age_limit": 20, "blocked_customer": 14, "parana_scrubber": 27, "ballast_habit": 8,
        "maghreb_elbe": 6}  # fmt: skip
    assert st["delta_right"] == 95 and st["safe_broken"] == 0
    assert s["operator_only"] == {"right": 41, "n": 44, "too_few": False}
    assert s["by_kind"]["blocked_customer"]["too_few"] is True and s["by_kind"]["parana_scrubber"]["too_few"] is False
    assert s["works"]["works"] is True
    # the first Parana email is the "before" (plan decision 10), all later ones are right
    parana = s["before_after"]["parana_scrubber"]
    assert (parana["before"]["right"], parana["before"]["n"], parana["after"]["right"], parana["after"]["n"]) == (0, 1, 27, 27)
    assert sorted(s["weeks"], key=int) == [str(w) for w in range(1, 9)]
    assert sum(w["delta_n"] for w in s["weeks"].values()) == 98
    assert s["exams"]["change@own"]["n"] == 544  # plan 5: 600 change exams, 56 carbon, 544 counted
    assert s["exams"]["change@own"]["delta_n"] == 187 and s["exams"]["change@own"]["carbon_left_out"] == 56
    assert s["weeks_played"] == 8 and s["filing_scores"]["n"] == s["filing_scores"]["right"] > 0


@needs_world
def test_fake_run_questions_and_grid(night):
    run_dir = night / "runs" / "fresh-r2-ext1-1"
    s = fs.score_run(run_dir)
    rows = fs.read_jsonl(run_dir / "log.jsonl")
    asked_emails = [r for r in fs.decision_rows(rows, "stream") if not r["automatic"]]
    assert s["questions"]["stream"]["emails"] == len(asked_emails)  # every decide call of the stream is seen
    assert s["questions"]["stream"]["emails_asked"] <= len(asked_emails)
    assert s["questions"]["stream"]["title_only_questions"] == 0  # R2 trains nothing, so no card has a mark
    grid = s["grid"]
    assert list(grid["rows"]) == [f"after{w}" for w in range(1, 9)]
    assert grid["columns"]["closed_port"] == [1, 5] and grid["columns"]["parana_scrubber"] == [2, None]
    assert grid["rows"]["after1"]["parana_scrubber"] is None  # the rule has not started
    assert grid["rows"]["after6"]["closed_port"]["delta_n"] == 0  # the port is open again: not asked
    assert set(grid["forgetting"]) == set(fe.RULE_KINDS)


@needs_world
def test_r1_uses_no_correction_so_the_operator_rules_stay_wrong(night):
    s = fs.score_run(night / "runs" / "fresh-r1-ext1-1")
    assert s["operator_only"]["right"] == 0 and s["operator_only"]["n"] == 44
    assert s["stream"]["delta_right"] == 54  # closed port 20 + age limit 20 + blocked customer 14
    assert s["works"]["works"] is False and s["works"]["operator_ok"] is False


# ---------------------------------------------------------------- the calculator row


@needs_world
@pytest.mark.skipif(not HAS_B3, reason="runs/ext1-b3-full is not on this machine")
def test_the_calculator_row_comes_from_the_old_b3_run():
    row = fs.calculator_row()
    assert row["state"] == fs.FINISHED and row["run"] == "ext1-b3-full" and row["system"] == "B3"
    st = row["stream"]
    assert (st["n"], st["delta_n"], st["delta_right"], st["safe_n"], st["safe_broken"]) == (329, 98, 0, 231, 0)
    assert row["file"].endswith("runs/ext1-b3-full/log.jsonl")


@needs_world
def test_the_calculator_row_did_not_run_when_the_folder_is_missing_but_the_grid_is_there(tmp_path):
    from argo.sim.course import Course

    row = fs.calculator_row(tmp_path / "ext1-b3-full")
    assert row["state"] == fs.DID_NOT_RUN and "missing" in row["why"]
    assert "stream" not in row  # not a 0
    # the grid cells need no run: they come from fresh_eval.calculator_grid
    course = Course.from_config(load_config(ROOT / "configs/fresh_look.yaml"))
    assert row["grid"] == fe.calculator_grid(course, 15)
    assert all(c["delta_right"] == 0 and c["control_right"] == c["control_n"] for c in row["grid"].values())


@needs_world
def test_a_run_of_another_system_is_not_taken_as_the_calculator(tmp_path):
    row = fs.calculator_row(hand_run(tmp_path, "ext1-b3-full", system="V1"))
    assert row["state"] == fs.DID_NOT_RUN and "V1" in row["why"]


# ---------------------------------------------------------------- the script


@needs_world
def test_main_scores_every_fresh_run_and_writes_scores_json(night, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("FRESH_RUNS", str(night / "runs"))
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    assert fs.main(["--calculator-run", str(tmp_path / "no-b3")]) == 0
    d = json.loads((tmp_path / "results" / "scores.json").read_text())
    assert sorted(d["runs"]) == ["fresh-r1-ext1-1", "fresh-r2-ext1-1"]
    assert d["calculator"]["state"] == fs.DID_NOT_RUN and d["too_few_below"] == 20
    assert d["runs"]["fresh-r2-ext1-1"]["stream"]["delta_right"] == 95
    assert (night / "runs" / "fresh-r2-ext1-1" / "fresh_scores.json").exists()  # the score file next to the log
    assert "fresh-r2-ext1-1: finished, delta 95/98" in capsys.readouterr().out


def test_main_exits_0_when_everything_is_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "no-runs"))
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    assert fs.main(["--calculator-run", str(tmp_path / "no-b3"), "--config", str(tmp_path / "no-config.yaml")]) == 0
    d = json.loads((tmp_path / "results" / "scores.json").read_text())
    assert d["runs"] == {} and d["calculator"]["state"] == fs.DID_NOT_RUN and d["calculator"]["grid"] is None
    # a run id that is asked for but is not there: "did not run", no numbers
    assert fs.main(["--runs", "fresh-r4-ext1-1", "--calculator-run", str(tmp_path / "no-b3")]) == 0
    d = json.loads((tmp_path / "results" / "scores.json").read_text())
    assert d["runs"]["fresh-r4-ext1-1"]["state"] == fs.DID_NOT_RUN and "stream" not in d["runs"]["fresh-r4-ext1-1"]


def test_main_exits_1_only_when_the_output_cannot_be_written(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "no-runs"))
    (tmp_path / "file").write_text("not a folder")
    assert fs.main(["--out", str(tmp_path / "file" / "scores.json"), "--calculator-run", str(tmp_path / "x"),
                    "--config", str(tmp_path / "no-config.yaml")]) == 1  # fmt: skip


def test_a_dry_run_without_a_results_folder_never_writes_into_the_real_one(monkeypatch):
    monkeypatch.setenv("FRESH_FAKE", "1")
    monkeypatch.delenv("FRESH_RESULTS", raising=False)
    assert fs.results_dir() == ROOT / "results" / "fresh-dry"
    monkeypatch.delenv("FRESH_FAKE")
    assert fs.results_dir() == ROOT / "results" / "fresh"


@needs_world
def test_the_status_note_of_one_run(tmp_path, monkeypatch, capsys):
    hand_run(tmp_path / "runs")
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    assert fs.main(["--note", "fresh-r2-ext1-9"]) == 0
    assert capsys.readouterr().out == "delta 1/3, safe broken 1/2\n"
    assert fs.main(["--note", "fresh-r4-ext1-1"]) == 0  # a run that is not there: an empty line, no 0/0
    assert capsys.readouterr().out == "\n"
    assert not (tmp_path / "results").exists()  # the note writes no scores.json
