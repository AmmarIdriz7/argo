"""scripts/fresh_gate.py: gates A, B and C, the flags that win over chosen.json, and the dry-run switches.

No model is loaded: every test runs in dry-run mode (ARGO_FRESH_FAKE=1), with the results root and the runs
root in a temp folder. Tests that play a world need data/worlds/ext-1.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys

import pytest

from argo.config import REPO, load_config
from argo.fresh import practice
from argo.fresh.cards import NameIndex
from argo.fresh.cases import Case, write_cases
from argo.fresh.filing import candidates
from argo.fresh.questions import FILE_INTRO, FakeScoreModel, ReadingFake, Thresholds, p_yes
from argo.fresh.system import fresh_config
from argo.schemas import NO_SHIP

spec = importlib.util.spec_from_file_location("fresh_gate_script", REPO / "scripts" / "fresh_gate.py")
fg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fg)

needs_world = pytest.mark.skipif(not (REPO / "data/worlds/ext-1/manifest.json").exists(), reason="world not built here")
BARS_A = {"catch": 0.9, "false_no": 0.03, "shape_min": 0.8}
TH = Thresholds(0.5, 0.5)


@pytest.fixture(autouse=True)
def _dry(tmp_path, monkeypatch):
    """Temp roots, and dry-run mode for every test (so no test can load a model). The two switches that force
    a gate result are taken out of the environment."""
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.setenv("ARGO_FRESH_FAKE", "1")
    monkeypatch.delenv("FRESH_FAKE_GATES", raising=False)
    monkeypatch.delenv("FRESH_FAKE_UNTRAINED", raising=False)


def result_of(tmp_path, run_id: str) -> dict:
    return json.loads((tmp_path / "results" / "gates" / run_id / "result.json").read_text())


# ---------------------------------------------------------------------------- gate A, by hand


def made(shape: str, answer: str, n: int, question: str = "q2") -> list[Case]:
    return [Case(f"{shape}-{i}", question, shape, answer, f"{shape} {answer} prompt {i}") for i in range(n)]


def gate_a_with(cases: list[Case], wrong: set[str]) -> dict:
    """Gate A with a fake model that is right on every case but those in `wrong`."""
    truth = {c.prompt: c.answer for c in cases}
    flip = {c.prompt for c in cases if c.case_id in wrong}

    def fn(prompt: str, cont: str) -> float:
        says_yes = (truth[prompt] == "yes") != (prompt in flip)
        return 0.9 if says_yes else 0.1

    model = FakeScoreModel(fn)
    return fg.gate_a(cases, [p_yes(model, c.prompt) for c in cases], TH, BARS_A)


def test_gate_a_passes_when_every_bar_is_met():
    cases = made("age_limit", "no", 10) + made("scrubber", "no", 10) + made("rule_passed", "yes", 40)
    out = gate_a_with(cases, {"age_limit-0", "scrubber-0", "rule_passed-0"})  # 18 of 20 caught, 1 of 40 wrong no
    assert out["passed"] is True and out["weak_shapes"] == {}
    n = out["numbers"]
    assert (n["catch"], n["false_no"], n["n"], n["no_n"], n["yes_n"]) == (0.9, 0.025, 60, 20, 40)
    assert n["by_shape"] == {"age_limit": 0.9, "rule_passed": 0.975, "scrubber": 0.9}


def test_gate_a_fails_by_catch():
    cases = made("age_limit", "no", 10) + made("scrubber", "no", 10) + made("rule_passed", "yes", 40)
    out = gate_a_with(cases, {"age_limit-0", "age_limit-1", "scrubber-0"})  # 17 of 20 caught: 0.85 < 0.9
    assert out["passed"] is False and out["numbers"]["catch"] == 0.85
    assert out["numbers"]["by_shape"]["age_limit"] == 0.8  # no shape is under 0.8: the catch bar alone fails
    assert out["weak_shapes"] == {"age_limit": 2.0}  # the rule shape under the catch bar gets more practice


def test_gate_a_fails_by_one_shape():
    cases = made("age_limit", "no", 16) + made("scrubber", "no", 4) + made("rule_passed", "yes", 40)
    out = gate_a_with(cases, {"scrubber-0"})  # 19 of 20 caught (0.95), but scrubber is 3 of 4
    assert out["numbers"]["catch"] == 0.95 and out["numbers"]["false_no"] == 0.0
    assert out["numbers"]["by_shape"]["scrubber"] == 0.75
    assert out["passed"] is False and out["weak_shapes"] == {"scrubber": 2.0}


def test_gate_a_fails_by_wrong_no_and_names_the_yes_shape():
    cases = made("age_limit", "no", 20) + made("rule_passed", "yes", 20) + made("title_only", "yes", 20)
    out = gate_a_with(cases, {"title_only-0", "title_only-1"})  # 2 of 40 wrong no: 0.05 > 0.03
    assert out["passed"] is False and out["numbers"]["false_no"] == 0.05
    assert out["weak_shapes"] == {"title_only": 2.0}
    very = gate_a_with(cases, {f"title_only-{i}" for i in range(11)})  # under half right: a bigger factor
    assert very["weak_shapes"] == {"title_only": 3.0}


def test_gate_a_uses_the_threshold_of_each_question():
    cases = made("port_closed", "no", 1, "q1") + made("age_limit", "no", 1, "q2")
    ps = [0.3, 0.3]  # P(no) is 0.7 for both
    out = fg.gate_a(cases, ps, Thresholds(q1=0.8, q2=0.5), BARS_A)
    assert out["numbers"]["by_shape"] == {"age_limit": 1.0, "port_closed": 0.0}  # q1 needs 0.8 to say no


def test_gate_a_leaves_out_cases_the_adapter_was_trained_on(tmp_path):
    cases = made("age_limit", "no", 3)
    run = tmp_path / "runs" / "fresh-practice-ext1-1"
    write_cases(run / "cases.jsonl", [cases[1]])
    kept, dropped = fg.unseen(cases, str(run / "work" / "adapter"))
    assert [c.case_id for c in kept] == ["age_limit-0", "age_limit-2"] and dropped == 1
    assert fg.unseen(cases, None) == (cases, 0)


# ---------------------------------------------------------------------------- gate A, the filing part


def test_filing_trials_are_made_up_and_know_their_right_card():
    trials = fg.filing_trials(60, seed=3)
    assert len(trials) == 60 and {t["kind"] for t in trials} == {"customer", "port", "house"}
    for t in trials:
        req, fb = t["request"], t["feedback"]
        assert req.customer in practice.NAMES["customers"] and all(q.name in practice.NAMES["ships"] for q in req.table)
        assert set(req.port_names) <= set(practice.NAMES["locodes"])
        assert not fb.accepted and "4,500" not in fb.message
        cards = [c for c, _, _ in candidates(req, t["proposed"], NameIndex())]
        assert t["right"] in cards
    assert trials[0]["request"].request_id != fg.filing_trials(60, seed=4)[0]["request"].request_id


def test_filing_part_counts_the_right_card():
    trials = fg.filing_trials(40, seed=3)
    good = fg.filing_part(ReadingFake(), trials, file_min=0.5, bar=0.9)
    assert (good["n"], good["right"], good["bar"], good["bar_met"]) == (40, 40, 0.9, True)
    assert sum(cell["n"] for cell in good["by_kind"].values()) == 40
    nothing = fg.filing_part(FakeScoreModel(default=0.1), trials, file_min=0.5, bar=0.9)  # no card is likely enough
    assert (nothing["right"], nothing["bar_met"]) == (0, False)
    # a model that files everything on the ship card is wrong every time
    on_ship = FakeScoreModel(lambda prompt, cont: 0.9 if "about the ship" in prompt else 0.2)
    assert fg.filing_part(on_ship, trials, file_min=0.5, bar=0.9)["right"] == 0


def test_gate_a_reports_filing_but_filing_never_fails_the_gate(tmp_path, monkeypatch):
    """A model that answers every made-up case right and files nothing: gate A passes, the filing bar is missed."""
    cfg = load_config(REPO / "configs" / "fresh_look.yaml")
    seed = cfg["seeds"]["global"] + cfg["fresh"]["gates"]["a"]["seed_offset"] + 1
    out = cfg["fresh"]["practice"]["shapes_out"]  # gate A makes no case of these shapes, as practice
    truth = {c.prompt: c.answer for c in practice.make_cases(cfg["fresh"]["gates"]["a"]["cases"], seed, shapes_out=out)}

    def fn(prompt: str, cont: str) -> float:
        if prompt.startswith(FILE_INTRO):
            return 0.1
        return 0.9 if truth[prompt] == "yes" else 0.1

    seen = []

    def factory(fc, adapter):
        seen.append(adapter)
        return FakeScoreModel(fn)

    monkeypatch.setattr("argo.fresh.questions.make_score_model", factory)
    assert fg.main(["--gate", "A", "--round", "1", "--run-id", "ga-1", "--adapter", "/some/adapter"]) == 0
    r = result_of(tmp_path, "ga-1")
    assert r["gate"] == "A" and r["passed"] is True and r["forced"] is None and r["round"] == 1
    assert r["numbers"]["catch"] == 1.0 and r["numbers"]["false_no"] == 0.0 and r["numbers"]["n"] == 600
    assert r["filing"] == {"n": 200, "right": 0, "bar": 0.9, "bar_met": False, "by_kind": r["filing"]["by_kind"]}
    assert r["adapter"] == "/some/adapter" and seen == ["/some/adapter"] and "thresholds" not in r
    folder = tmp_path / "results" / "gates" / "ga-1"
    assert (folder / "done.json").exists() and len((folder / "cases.jsonl").read_text().splitlines()) == 600


def test_gate_a_writes_weak_shapes_when_it_fails(tmp_path, monkeypatch):
    monkeypatch.setattr("argo.fresh.questions.make_score_model", lambda fc, adapter: FakeScoreModel(default=0.9))
    assert fg.main(["--gate", "A", "--round", "2", "--run-id", "ga-2"]) == 0  # exit 0 also when the gate fails
    r = result_of(tmp_path, "ga-2")
    assert r["passed"] is False and r["numbers"]["catch"] == 0.0 and r["adapter"] is None
    # every rule shape was missed ("port_reopened" is the "yes" twin of a closed port, so it is not one of them).
    # The named-ship shape is out in the fresh configs (fresh.practice.shapes_out): gate A has no case of it
    assert set(r["weak_shapes"]) == set(practice.SHAPES) - {"port_reopened", "named_ship"}
    shapes = {json.loads(line)["shape"] for line in (tmp_path / "results/gates/ga-2/cases.jsonl").read_text().splitlines()}
    assert not shapes & {"named_ship", "other_ship"} and "scrubber" in shapes
    assert not any("do not take" in t["feedback"].message for t in fg.filing_trials(200, 7, ["named_ship"]))
    assert json.loads((tmp_path / "results" / "gates" / "ga-2" / "done.json").read_text())["passed"] is False


# ---------------------------------------------------------------------------- gate B, by hand


def q(rid: str, kind: str, p: float | None, vessel: str | None = None, call: int = 1, extra: bool = False) -> dict:
    return {"call": call, "request_id": rid, "q": kind, "vessel_id": vessel, "asked": p is not None, "p_yes": p,
            "answer": "?", "extra": extra}  # fmt: skip


def tiny_log(tmp_path, e2_p: float = 0.4):
    """Three old emails. E1: the calculator's ship S1 is wrong, S2 is right (a delta email); question 1 got
    P(yes) 0.3, so the run itself said "no ship" and logged the ships as extra. E2: S1 is right (safe), its
    P(yes) is `e2_p`. E3: no ship can do the job (automatic)."""
    lines = [
        q("E1", "q1", 0.3, call=1),
        q("E1", "q2", 0.1, "S1", call=1, extra=True),
        q("E1", "q2", 0.9, "S2", call=1, extra=True),
        q("E2", "q1", None, call=2),
        q("E2", "q2", e2_p, "S1", call=2),
        q("E2", "q2", None, "S2", call=2, extra=True),
    ]
    path = tmp_path / "questions.jsonl"
    path.write_text("".join(json.dumps(x) + "\n" for x in lines))
    rows = [
        {"kind": "decision", "request_id": "E1", "choice": NO_SHIP, "automatic": False},
        {"kind": "decision", "request_id": "E2", "choice": "S2", "automatic": False},
        {"kind": "decision", "request_id": "E3", "choice": NO_SHIP, "automatic": True},
    ]
    return rows, fg.read_questions(path)


TRUTH = {"E1": "S2", "E2": "S1", "E3": NO_SHIP}


def tiny_score(rows: list[dict]) -> dict:
    """The counted numbers of the three emails (the form of fresh_eval.counted): E1 is the delta email."""
    out = {"n": 3, "delta_n": 1, "delta_right": 0, "safe_n": 2, "safe_broken": 0, "automatic": 1, "by_kind": {}}
    for r in rows:
        right = r["choice"] == TRUTH[r["request_id"]]
        if r["request_id"] == "E1":
            out["delta_right"] += right
        else:
            out["safe_broken"] += not right
    return out


def test_replay_picks_a_ship_from_the_logged_q2_lines_when_q1_turns_to_yes(tmp_path):
    rows, questions = tiny_log(tmp_path)
    e1 = questions["E1"]
    assert fg.replay_choice(e1, 0.5, 0.5) == NO_SHIP  # P(no) of question 1 is 0.7: at 0.5 it says no
    assert fg.replay_choice(e1, 0.8, 0.5) == "S2"  # at 0.8 it says yes; S1 gets a no (P(no) 0.9), S2 a yes
    assert fg.replay_choice(e1, 0.8, 0.95) == "S1"  # at 0.95 even S1 is not refused
    e2 = questions["E2"]
    assert fg.replay_choice(e2, 0.5, 0.5) == "S2"  # S1 is refused (P(no) 0.6), S2 was not asked: yes
    assert fg.replay_choice(e2, 0.5, 0.8) == "S1"
    replayed = fg.replay_rows(rows, questions, 0.8, 0.8)
    assert [r["choice"] for r in replayed] == ["S2", "S1", NO_SHIP]  # the automatic email keeps its answer


def test_gate_b_picks_the_pair_with_the_most_delta_right_over_the_safe_bar(tmp_path):
    rows, questions = tiny_log(tmp_path)
    out = fg.pick_thresholds(rows, questions, [0.5, 0.8], tiny_score, safe_min=0.97, delta_min=0.5)
    # q2 = 0.5 breaks the safe email E2; of the two pairs with q2 = 0.8 only q1 = 0.8 gets the delta email
    assert out["thresholds"] == {"q1": 0.8, "q2": 0.8} and out["passed"] is True
    n = out["numbers"]
    assert (n["safe_right"], n["safe_n"], n["delta_right"], n["delta_n"]) == (1, 1, 1, 1)  # safe without E3
    assert n["pairs_tried"] == 4 and n["pairs_safe"] == 2
    assert n["q1_same"] == [0.8] and n["q2_same"] == [0.8]  # both lines were decided by the emails
    by_pair = {(p["q1"], p["q2"]): (p["safe_right"], p["delta_right"]) for p in n["pairs"]}
    assert by_pair == {(0.5, 0.5): (0, 0), (0.5, 0.8): (1, 0), (0.8, 0.5): (0, 1), (0.8, 0.8): (1, 1)}


def test_gate_b_a_line_without_evidence_stays_at_the_config_value(tmp_path):
    """The bug of 28 Nov: no old email needs a question-1 "no", so every q1 value tied and the line was frozen
    at the top of the grid (0.98). It must stay at the config's value."""
    lines = [  # question 1 was never asked; D1 is a delta email (S1 must be refused), F1 a safe one (S1 is right)
        q("D1", "q1", None, call=1), q("D1", "q2", 0.3, "S1", call=1), q("D1", "q2", 0.9, "S2", call=1, extra=True),
        q("F1", "q1", None, call=2), q("F1", "q2", 0.45, "S1", call=2), q("F1", "q2", 0.9, "S2", call=2, extra=True),
    ]  # fmt: skip
    path = tmp_path / "questions.jsonl"
    path.write_text("".join(json.dumps(x) + "\n" for x in lines))
    rows = [{"kind": "decision", "request_id": r, "choice": "S1", "automatic": False} for r in ("D1", "F1")]
    truth = {"D1": "S2", "F1": "S1"}

    def score(rs: list[dict]) -> dict:
        right = {r["request_id"]: r["choice"] == truth[r["request_id"]] for r in rs}
        return {"n": 2, "delta_n": 1, "delta_right": int(right["D1"]), "safe_n": 1, "safe_broken": int(not right["F1"]),
                "automatic": 0, "by_kind": {}}  # fmt: skip

    grid = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.98]
    out = fg.pick_thresholds(rows, fg.read_questions(path), grid, score, safe_min=0.97, delta_min=0.5,
                             default={"q1": 0.5, "q2": 0.5})  # fmt: skip
    n = out["numbers"]
    assert n["q1_same"] == grid and n["q1_by"] == "config"  # no evidence for question 1
    assert out["thresholds"]["q1"] == 0.5  # the config's value, not 0.98
    # question 2: P(no) is 0.7 for the ship to refuse and 0.55 for the safe ship, so only 0.6 and 0.7 work
    assert n["q2_same"] == [0.6, 0.7] and n["q2_by"] == "middle"
    assert out["thresholds"]["q2"] == 0.6  # the lower of the two middle values, not the highest
    assert n["edge_pair"] == {"q1": 0.98, "q2": 0.7}  # what the old tie rule picked
    assert out["passed"] is True and (n["safe_right"], n["delta_right"]) == (1, 1)


def test_gate_b_a_decided_line_takes_the_middle_of_the_tied_values(tmp_path):
    rows, questions = tiny_log(tmp_path)  # question 1 needs a line over 0.7, question 2 a line from 0.7 to 0.9
    grid = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95]
    out = fg.pick_thresholds(rows, questions, grid, tiny_score, safe_min=0.97, delta_min=0.5,
                             default={"q1": 0.5, "q2": 0.5})  # fmt: skip
    n = out["numbers"]
    assert n["q1_same"] == [0.8, 0.9, 0.95] and n["q2_same"] == [0.7, 0.8, 0.9]
    assert out["thresholds"] == {"q1": 0.9, "q2": 0.8} and (n["q1_by"], n["q2_by"]) == ("middle", "middle")
    assert n["edge_pair"] == {"q1": 0.95, "q2": 0.9}
    assert (n["safe_right"], n["delta_right"]) == (1, 1) and out["passed"] is True


def test_gate_b_keeps_the_edge_when_the_config_value_changes_the_numbers(tmp_path):
    rows, questions = tiny_log(tmp_path)
    # every grid value ties, but the config's 0.5 is not in the grid and gives other numbers: the edge stays
    out = fg.pick_thresholds(rows, questions, [0.8, 0.85], tiny_score, safe_min=0.97, delta_min=0.5,
                             default={"q1": 0.5, "q2": 0.5})  # fmt: skip
    n = out["numbers"]
    assert n["pairs_safe"] == 4 and n["q1_same"] == [0.8, 0.85] and n["q2_same"] == [0.8, 0.85]
    assert out["thresholds"] == {"q1": 0.85, "q2": 0.85} and (n["q1_by"], n["q2_by"]) == ("edge", "edge")
    assert (n["safe_right"], n["delta_right"]) == (1, 1)
    # without a config value a tie takes the middle (here the lower of two)
    out = fg.pick_thresholds(rows, questions, [0.8, 0.85], tiny_score, safe_min=0.97, delta_min=0.5)
    assert out["thresholds"] == {"q1": 0.8, "q2": 0.8}


def test_gate_b_without_a_pair_over_the_safe_bar_still_writes_thresholds(tmp_path):
    rows, questions = tiny_log(tmp_path, e2_p=0.01)  # the safe ship is refused at every threshold
    out = fg.pick_thresholds(rows, questions, [0.5, 0.8], tiny_score, safe_min=0.97, delta_min=0.5)
    assert out["passed"] is False and out["numbers"]["pairs_safe"] == 0
    # the best safe share, then most delta right (q1 = 0.8); both q2 values tie, so the middle (the lower of two)
    assert out["thresholds"] == {"q1": 0.8, "q2": 0.5} and out["numbers"]["edge_pair"] == {"q1": 0.8, "q2": 0.8}
    assert out["numbers"]["safe_right"] == 0 and out["numbers"]["delta_right"] == 1


def test_gate_b_fails_when_too_few_delta_emails_are_right(tmp_path):
    rows, questions = tiny_log(tmp_path)
    out = fg.pick_thresholds(rows, questions, [0.5], tiny_score, safe_min=0.0, delta_min=0.5)
    assert out["thresholds"] == {"q1": 0.5, "q2": 0.5} and out["passed"] is False  # 0 of 1 delta right


def test_read_questions_keeps_the_last_call_of_an_email(tmp_path):
    path = tmp_path / "questions.jsonl"
    lines = [q("E1", "q1", 0.2, call=1), q("E1", "q2", 0.3, "S1", call=1), q("E1", "q1", 0.9, call=7)]
    path.write_text("".join(json.dumps(x) + "\n" for x in lines))
    got = fg.read_questions(path)
    assert got["E1"]["q1"]["p_yes"] == 0.9 and got["E1"]["q2"] == []


# ---------------------------------------------------------------------------- gate C and the weak shapes, by hand


def counted(delta_right: int, safe_broken: int, by_kind: dict | None = None) -> dict:
    return {"n": 329, "delta_n": 98, "delta_right": delta_right, "safe_n": 231, "safe_broken": safe_broken,
            "automatic": 54, "carbon_left_out": 2, "named_ship_left_out": 7, "by_kind": by_kind or {}}  # fmt: skip


def test_gate_c_passes_and_fails_by_the_bar():
    bars = {"delta_min": 59, "safe_broken_max": 6}
    assert fg.gate_c(counted(59, 6), bars)["passed"] is True
    assert fg.gate_c(counted(58, 0), bars)["passed"] is False
    broken = fg.gate_c(counted(98, 7), bars)
    assert broken["passed"] is False and set(broken["weak_shapes"]) == set(practice.YES_SHAPES)
    n = fg.gate_c(counted(59, 6), bars)["numbers"]
    assert (n["delta_right"], n["delta_n"], n["safe_broken"], n["safe_n"]) == (59, 98, 6, 231)
    assert (n["carbon_left_out"], n["named_ship_left_out"]) == (2, 7)  # both rules that are out are said


def test_gate_c_weak_shapes_come_from_the_kinds_that_missed():
    by_kind = {"closed_port": {"n": 20, "right": 2}, "age_limit": {"n": 20, "right": 20},
               "blocked_customer": {"n": 14, "right": 8}, "ballast_habit": {"n": 9, "right": 5},
               "maghreb_elbe": {"n": 7, "right": 0}, "parana_scrubber": {"n": 28, "right": 17},
               "other": {"n": 0, "right": 0}}  # fmt: skip
    out = fg.gate_c(counted(52, 0, by_kind), {"delta_min": 59, "safe_broken_max": 6})
    # needed share 59/98 = 0.60: closed port 0.10 and named ship 0.00 are very weak, blocked 0.57 and
    # ballast 0.56 are weak, scrubber 0.61 and age 1.00 are fine
    assert out["weak_shapes"] == {"customer_blocked": 2.0, "distance_limit": 2.0, "named_ship": 3.0,
                                  "port_closed": 3.0, "port_reopened": 3.0}  # fmt: skip


# ---------------------------------------------------------------------------- the dry-run switches


def test_forced_follows_the_two_switches():
    assert fg.forced("C", 0, {}) == "fail"  # the untrained model fails by default
    assert fg.forced("B", 0, {"FRESH_FAKE_UNTRAINED": "pass"}) == "pass"
    assert fg.forced("C", 0, {"FRESH_FAKE_GATES": "pass"}) == "fail"  # round 0 never reads the list
    assert [fg.forced(g, 1, {}) for g in "ABC"] == ["pass", "pass", "pass"]  # the default list is "pass"
    env = {"FRESH_FAKE_GATES": "c,pass"}
    assert [fg.forced(g, 1, env) for g in "ABC"] == ["pass", "pass", "fail"]
    assert [fg.forced(g, 2, env) for g in "ABC"] == ["pass", "pass", "pass"]
    assert fg.forced("C", 3, env) == "pass"  # past the end of the list: the last entry
    env = {"FRESH_FAKE_GATES": "a, B ,a"}
    assert [fg.forced("A", r, env) for r in (1, 2, 3, 4)] == ["fail", "pass", "fail", "fail"]
    assert fg.forced("B", 2, env) == "fail"


def test_an_unknown_switch_entry_counts_as_pass_with_a_warning(capsys):
    assert fg.forced("C", 1, {"FRESH_FAKE_GATES": "fail,x"}) == "pass"
    err = capsys.readouterr().err
    assert "'fail'" in err and "'x'" in err and "counts as pass" in err
    assert fg.forced("C", 1, {"FRESH_FAKE_GATES": "c,pass"}) == "fail"
    assert capsys.readouterr().err == ""  # known entries: no warning
    assert fg.forced("C", 0, {"FRESH_FAKE_UNTRAINED": "yes"}) == "fail"
    assert "counts as fail" in capsys.readouterr().err


def test_the_switches_are_read_only_with_the_fake_flag(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESH_FAKE_GATES", "a")
    monkeypatch.setattr("argo.fresh.questions.make_score_model", lambda fc, adapter: ReadingFake())
    assert fg.main(["--gate", "A", "--round", "1", "--run-id", "sw-plain"]) == 0
    plain = result_of(tmp_path, "sw-plain")
    assert plain["forced"] is None and plain["passed"] == plain["passed_by_numbers"]
    assert fg.main(["--fake", "--gate", "A", "--round", "1", "--run-id", "sw-fake"]) == 0
    forced = result_of(tmp_path, "sw-fake")
    assert forced["forced"] == "fail" and forced["passed"] is False
    assert forced["numbers"] == plain["numbers"]  # the numbers are still computed
    monkeypatch.setenv("FRESH_FAKE_GATES", "c,pass")
    assert fg.main(["--fake", "--gate", "A", "--round", "1", "--run-id", "sw-fake-2"]) == 0
    assert result_of(tmp_path, "sw-fake-2")["forced"] == "pass" and result_of(tmp_path, "sw-fake-2")["passed"] is True


def test_the_fake_flag_sets_dry_run_mode_before_the_fresh_imports():
    code = ("import os, sys; sys.argv = ['fresh_gate.py', '--fake']; sys.path.insert(0, 'scripts'); "
            "os.environ.pop('ARGO_FRESH_FAKE', None); import fresh_gate; print(os.environ.get('ARGO_FRESH_FAKE'))")  # fmt: skip
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True,
                         env={"PYTHONPATH": str(REPO / "src"), "HF_HUB_OFFLINE": "1", "PATH": "/usr/bin:/bin"})  # fmt: skip
    assert out.stdout.strip() == "1", out.stderr


# ---------------------------------------------------------------------------- the flags win over chosen.json


def stale_chosen(tmp_path) -> None:
    (tmp_path / "results").mkdir(parents=True, exist_ok=True)
    (tmp_path / "results" / "chosen.json").write_text(json.dumps(
        {"adapter": "/stale/adapter", "thresholds": {"q1": 0.11, "q2": 0.22}, "practice_run": None}))  # fmt: skip


def test_gate_config_overrides_adapter_and_thresholds(tmp_path):
    stale_chosen(tmp_path)
    base = load_config(REPO / "configs" / "fresh_look.yaml")
    assert fresh_config(base).adapter == "/stale/adapter"  # without the gate's overrides the stale file wins
    th = {"q1": 0.8, "q2": 0.7}
    fc = fresh_config(fg.gate_config(base, "C", "F-GIVEN", None, th))
    assert fc.adapter is None and fc.adapter_from == "override"  # --adapter none really is the base model
    assert fc.thresholds == Thresholds(0.8, 0.7) and fc.thresholds_from == "override"
    fc = fresh_config(fg.gate_config(base, "A", "F-GIVEN", "/new/adapter", th))
    assert fc.adapter == "/new/adapter" and not fc.ask_all_ships
    assert fresh_config(fg.gate_config(base, "B", "F-GIVEN", None, th)).ask_all_ships  # gate B asks every ship
    # solution 2: the flag is the solution-2 adapter, question 1 keeps the adapter of chosen.json
    fc = fresh_config(fg.gate_config(base, "C", "F-S2", "/s2/adapter", th))
    assert (fc.s2_adapter, fc.adapter, fc.thresholds) == ("/s2/adapter", "/stale/adapter", Thresholds(0.8, 0.7))
    assert "adapter_override" not in base["fresh"] or base["fresh"]["adapter_override"] is None  # base untouched


def test_thresholds_come_from_the_named_gate_b_or_the_config(tmp_path):
    cfg = {"fresh": {"thresholds": {"q1": 0.5, "q2": 0.6}}}
    assert fg.thresholds_of(None, cfg) == ({"q1": 0.5, "q2": 0.6}, "config")
    folder = tmp_path / "results" / "gates" / "gb-7"
    folder.mkdir(parents=True)
    (folder / "result.json").write_text(json.dumps({"gate": "B", "thresholds": {"q1": 0.9, "q2": 0.95}}))
    assert fg.thresholds_of("gb-7", cfg) == ({"q1": 0.9, "q2": 0.95}, "gate B gb-7")
    th, where = fg.thresholds_of("gb-missing", cfg)  # gate B left no result: the config's lines, and it says so
    assert th == {"q1": 0.5, "q2": 0.6} and "gb-missing" in where


@needs_world
def test_a_stale_chosen_file_does_not_change_a_gate_run(tmp_path):
    stale_chosen(tmp_path)
    assert fg.main(["--gate", "C", "--round", "0", "--run-id", "gc-stale", "--adapter", "none"]) == 0
    fresh = json.loads((tmp_path / "runs" / "gc-stale" / "fresh.json").read_text())
    assert fresh["adapter"] is None and fresh["adapter_from"] == "override"
    assert fresh["thresholds"] == {"q1": 0.5, "q2": 0.5} and fresh["thresholds_from"] == "override"
    assert result_of(tmp_path, "gc-stale")["adapter"] is None


# ---------------------------------------------------------------------------- gates B and C on the look world


@needs_world
def test_gate_b_and_c_on_the_look_world_with_the_reading_fake(tmp_path):
    assert fg.main(["--gate", "B", "--round", "0", "--run-id", "gb-0", "--set", "fresh.gates.b.grid=[0.5, 0.9]"]) == 0
    b = result_of(tmp_path, "gb-0")
    n = b["numbers"]
    # history/dev of the look world: 238 emails = 140 safe + 26 delta + 72 that no ship can do
    assert (n["safe_n"], n["delta_n"], n["automatic"], n["pairs_tried"]) == (140, 26, 72, 4)
    assert b["gate"] == "B" and b["forced"] is None and b["system"] == "F-GIVEN" and b["adapter"] is None
    assert set(b["thresholds"]) == {"q1", "q2"} and b["config"].endswith("fresh_gateb.yaml")
    assert b["passed"] is (n["safe_share"] >= 0.97 and n["delta_share"] >= 0.5)
    run_dir = tmp_path / "runs" / "gb-0"
    config = json.loads((run_dir / "config.json").read_text())
    assert config["system"] == "F-GIVEN" and config["tier"] == "dev"
    asked = [json.loads(x) for x in (run_dir / "questions.jsonl").read_text().splitlines()]
    assert any(x["extra"] for x in asked) and all("prompt" in x for x in asked if x["asked"])  # every ship, with prompts

    # gate C takes its lines from that gate B
    assert fg.main(["--gate", "C", "--round", "0", "--run-id", "gc-0", "--thresholds-from", "gb-0"]) == 0
    c = result_of(tmp_path, "gc-0")
    assert c["thresholds_used"] == b["thresholds"] and "thresholds" not in c
    n = c["numbers"]
    assert (n["delta_n"], n["safe_n"], n["n"]) == (91, 231, 322)  # the counted stream (EU carbon, named ship out)
    assert c["passed"] is (n["delta_right"] >= 59 and n["safe_broken"] <= 6) and c["forced"] is None
    config = json.loads((tmp_path / "runs" / "gc-0" / "config.json").read_text())
    assert config["tier"] == "gate" and "change" not in config["splits"]
    fresh = json.loads((tmp_path / "runs" / "gc-0" / "fresh.json").read_text())
    assert fresh["thresholds"] == b["thresholds"]
    assert (tmp_path / "results" / "gates" / "gc-0" / "done.json").exists()

    # a bar out of reach: the gate fails, the exit code is still 0
    assert fg.main(["--gate", "C", "--round", "1", "--run-id", "gc-hard", "--set", "fresh.gates.c.delta_min=99"]) == 0
    hard = result_of(tmp_path, "gc-hard")
    assert hard["passed"] is False and hard["weak_shapes"]

    # nothing went outside the temp roots
    for run_id in ("gb-0", "gc-0", "gc-hard"):
        assert not (REPO / "runs" / run_id).exists() and not (REPO / "results" / "fresh" / "gates" / run_id).exists()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["results", "runs"]


@needs_world
def test_the_untrained_switch_forces_round_0(tmp_path, monkeypatch):
    args = ["--fake", "--gate", "C", "--round", "0", "--adapter", "none"]
    assert fg.main([*args, "--run-id", "un-default"]) == 0
    r = result_of(tmp_path, "un-default")
    assert r["forced"] == "fail" and r["passed"] is False and r["fake"] is True
    monkeypatch.setenv("FRESH_FAKE_UNTRAINED", "pass")
    monkeypatch.setenv("FRESH_FAKE_GATES", "c,c,c")  # not read in round 0
    assert fg.main([*args, "--run-id", "un-pass"]) == 0
    r = result_of(tmp_path, "un-pass")
    assert r["forced"] == "pass" and r["passed"] is True and r["numbers"]["delta_n"] == 91
    assert fg.main(["--fake", "--gate", "C", "--round", "2", "--run-id", "un-r2"]) == 0
    assert result_of(tmp_path, "un-r2")["forced"] == "fail"  # round 2 of "c,c,c": gate C fails


@needs_world
def test_gate_c_with_solution_2(tmp_path):
    code = fg.main(["--fake", "--gate", "C", "--round", "1", "--system", "F-S2", "--adapter", "/s2/adapter",
                    "--run-id", "s2-gc"])  # fmt: skip
    assert code == 0
    r = result_of(tmp_path, "s2-gc")
    assert r["system"] == "F-S2" and r["adapter"] == "/s2/adapter" and r["numbers"]["delta_n"] == 91
    assert json.loads((tmp_path / "runs" / "s2-gc" / "config.json").read_text())["system"] == "F-S2"


@needs_world
def test_the_round_switch_never_forces_the_solution_2_gate(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESH_FAKE_GATES", "c,c,c")  # gate C of the gate loop fails in every round
    args = ["--fake", "--gate", "C", "--round", "1", "--set", "fresh.gates.c.delta_min=0",
            "--set", "fresh.gates.c.safe_broken_max=999"]  # fmt: skip
    assert fg.main([*args, "--system", "F-S2", "--adapter", "/s2/adapter", "--run-id", "s2-free"]) == 0
    r = result_of(tmp_path, "s2-free")
    assert r["forced"] is None and r["passed"] is True and r["passed_by_numbers"] is True
    assert fg.main([*args, "--run-id", "loop-c"]) == 0  # the gate of the loop is still forced to fail
    assert result_of(tmp_path, "loop-c")["forced"] == "fail" and result_of(tmp_path, "loop-c")["passed"] is False


# ---------------------------------------------------------------------------- a crash


def test_a_crash_gives_exit_1_and_no_done_file(tmp_path, capsys):
    assert fg.main(["--fake", "--gate", "A", "--round", "1", "--run-id", "crash-1", "--set", "nokey.x=1"]) == 1
    assert not (tmp_path / "results" / "gates" / "crash-1").exists()
    assert fg.main(["--fake", "--gate", "C", "--round", "1", "--run-id", "crash-2",
                    "--config", str(tmp_path / "no-such.yaml")]) == 1  # fmt: skip
    assert not (tmp_path / "results" / "gates" / "crash-2" / "done.json").exists()
    assert "Traceback" in capsys.readouterr().err


@needs_world
def test_gates_b_and_c_on_another_tier(tmp_path):
    """--tier (the smoke step uses "tiny"); without it gate B plays "dev" and gate C "gate"."""
    assert fg.main(["--fake", "--gate", "B", "--round", "1", "--run-id", "gb-t", "--tier", "tiny"]) == 0
    assert fg.main(["--fake", "--gate", "C", "--round", "1", "--run-id", "gc-t", "--tier", "tiny",
                    "--thresholds-from", "gb-t"]) == 0  # fmt: skip
    for run_id in ("gb-t", "gc-t"):
        r = result_of(tmp_path, run_id)
        assert r["tier"] == "tiny" and r["numbers"]["delta_n"] + r["numbers"]["safe_n"] > 0  # old emails counted
        assert json.loads((tmp_path / "runs" / run_id / "config.json").read_text())["tier"] == "tiny"
    assert fg.main(["--fake", "--gate", "A", "--round", "1", "--run-id", "ga-t", "--tier", "tiny"]) == 0
    assert result_of(tmp_path, "ga-t")["tier"] is None  # gate A plays no tier
    with pytest.raises(SystemExit):
        fg.main(["--fake", "--gate", "C", "--round", "1", "--run-id", "gc-bad", "--tier", "full"])
