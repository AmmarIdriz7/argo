"""Solution 2 (src/argo/fresh/solution2.py): one prompt with all ships, one "allowed / not allowed" line per
ship, and which adapter answers which question. No model is loaded."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from argo.fresh.cards import CardView
from argo.fresh.cases import Case, MadeUpRequest, MadeUpShip
from argo.fresh.facts import RequestView, ShipFacts, facts_of, request_view
from argo.fresh.questions import FakeScoreModel, ReadingFake
from argo.fresh.solution2 import (
    ALLOWED,
    NOT_ALLOWED,
    S2_TEXT,
    Solution2System,
    read_allowed,
    s2_answer,
    s2_cases,
    s2_prompt,
)
from argo.fresh.system import PRESETS, fresh_config, make_fresh_system
from argo.schemas import NO_SHIP, HistoryRecord
from fresh_helpers import T0, assert_no_money, feedback, quote, request

MAR31 = datetime(2026, 3, 31, tzinfo=UTC)
AGE = "Anatolia Steel only accepts ships of 15 years or younger."
ANATOLIA = CardView.made_up("customer", "Anatolia Steel", [(AGE, "handbook", MAR31)])
NAMES = ("Nordic Crest", "Silver Crest", "Grey Heron", "Baltic Wind", "Red Kite")
BUILT = (2005, 2015, 2000, 2012, 2018)  # ages in 2026: 21, 11, 26, 14, 8


@pytest.fixture(autouse=True)
def _temp_roots(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.delenv("ARGO_FRESH_FAKE", raising=False)


def table():
    return [quote(f"AB-0{i + 1}", NAMES[i], build_year=BUILT[i], label="ABCDE"[i]) for i in range(5)]


def ships(req) -> list[tuple[ShipFacts, CardView | None]]:
    return [(facts_of(q, req.received_at), None) for q in req.table]


# ---------------------------------------------------------------- the prompt


def test_prompt_shows_all_ships_in_a_seeded_order_and_no_money():
    req = request(table=table())
    prompt, order = s2_prompt(request_view(req), ANATOLIA, None, ships(req), "7:REQ-1")
    assert sorted(order) == [0, 1, 2, 3, 4] and order != [0, 1, 2, 3, 4]  # not the calculator's order
    assert s2_prompt(request_view(req), ANATOLIA, None, ships(req), "7:REQ-1") == (prompt, order)  # same seed
    assert s2_prompt(request_view(req), ANATOLIA, None, ships(req), "7:REQ-2")[1] != order  # another request
    lines = prompt.splitlines()
    assert lines[0] == "Customer card, Anatolia Steel:" and lines[-1] == S2_TEXT
    ship_lines = [x for x in lines if x.startswith("Ship: ")]
    assert [x.split(".")[0][6:] for x in ship_lines] == [NAMES[i] for i in order]
    assert "Ship: Nordic Crest. Size Supramax. Age 21 years: more than 15 years. No scrubber. 1,200 nm away." in lines
    assert "Ship: Silver Crest. Size Supramax. Age 11 years: not more than 15 years. No scrubber. 1,200 nm away." in lines
    assert lines[lines.index(ship_lines[0]) - 1] == "Request: Anatolia Steel, scrap, Rotterdam to Aliaga"
    assert_no_money(prompt, req.table)
    assert req.email.body not in prompt


def test_prompt_puts_ship_cards_and_the_house_card_on_the_table():
    req = request(table=table()[:2])
    crest = CardView.made_up("ship", "Silver Crest", [("Silver Crest is in dry dock.", "news", MAR31)])
    house = CardView.made_up("house", "House rules", [("We do not ballast more than 1,000 nm.", "operator", MAR31)])
    facts = ships(req)
    prompt, _ = s2_prompt(request_view(req), None, house, [facts[0], (facts[1][0], crest)], 1)
    assert "Ship card, Silver Crest:\n- 31 Mar, news: Silver Crest is in dry dock." in prompt
    assert "House rules:\n- 31 Mar, operator: We do not ballast more than 1,000 nm." in prompt
    assert prompt.count("1,200 nm away: more than 1,000 nm.") == 2 and "Customer card" not in prompt


# ---------------------------------------------------------------- reading the lines


def test_answer_text():
    assert s2_answer(["Nordic Crest", "Silver Crest"], [True, False]) == "Nordic Crest: allowed\nSilver Crest: not allowed"
    with pytest.raises(ValueError):
        s2_answer(["Nordic Crest"], [True, False])


def test_read_allowed_with_a_fake_that_refuses_one_name():
    conts: list[str] = []

    def fn(prompt: str, cont: str) -> float:
        conts.append(cont)
        return 0.1 if cont.endswith("Silver Crest:") else 0.9

    names = ["Nordic Crest", "Silver Crest", "Grey Heron"]
    assert read_allowed(FakeScoreModel(fn), "PROMPT", names) == [True, False, True]
    assert conts == [
        " Nordic Crest:",
        " Nordic Crest: allowed\nSilver Crest:",
        " Nordic Crest: allowed\nSilver Crest: not allowed\nGrey Heron:",
    ]
    # the training label is exactly what is read: every cont plus the read word starts the label line
    label = " " + s2_answer(names, [True, False, True])  # the chat line is "Answer:" + label
    for cont, ok in zip(conts, [True, False, True], strict=True):
        assert label.startswith(cont + (ALLOWED if ok else NOT_ALLOWED))
    assert (ALLOWED, NOT_ALLOWED) == (" allowed", " not")


def test_the_reading_fake_reads_each_ship_line():
    req = request(table=table())
    prompt, order = s2_prompt(request_view(req), ANATOLIA, None, ships(req), "7:REQ-1")
    allowed = read_allowed(ReadingFake(), prompt, [NAMES[i] for i in order])
    assert {NAMES[i]: a for i, a in zip(order, allowed, strict=True)} == {
        "Nordic Crest": False, "Silver Crest": True, "Grey Heron": False, "Baltic Wind": True, "Red Kite": True}  # fmt: skip


# ---------------------------------------------------------------- training cases


def test_s2_cases_are_case_objects():
    view = RequestView("Made Up Mills", "grain", "ZZAAA", "Port Alpha", ("ZZBBB",), ("Port Beta",))
    card = CardView.made_up("customer", "Made Up Mills", [("Made Up Mills only takes ships of 12 years or younger.",
                                                           "memo", MAR31)])  # fmt: skip
    fleet = tuple(MadeUpShip(ShipFacts(n, "Supramax", False, age, 900), None, age <= 12, "age_limit" if age > 12 else "")
                  for n, age in (("Ship One", 20), ("Ship Two", 9), ("Ship Three", 13), ("Ship Four", 5)))  # fmt: skip
    reqs = [MadeUpRequest(f"P1-00000{i}", view, card, (), None, True, "", fleet) for i in range(3)]
    cases = s2_cases(reqs, seed=5)
    assert all(isinstance(c, Case) for c in cases)
    assert [(c.case_id, c.question, c.shape) for c in cases] == [(f"P1-00000{i}-s2", "s2", "s2") for i in range(3)]
    assert s2_cases(reqs, seed=5) == cases and len({c.prompt for c in cases}) > 1  # seeded, an order per request
    truth = {"Ship One": "not allowed", "Ship Two": "allowed", "Ship Three": "not allowed", "Ship Four": "allowed"}
    for c in cases:
        shown = [x.split(".")[0][6:] for x in c.prompt.splitlines() if x.startswith("Ship: ")]
        assert c.answer.splitlines() == [f"{name}: {truth[name]}" for name in shown]  # label lines in the shown order
        assert read_allowed(ReadingFake(), c.prompt, shown) == [truth[n] == "allowed" for n in shown]
        chat = c.example().chat()["messages"]
        assert chat[0]["content"] == c.prompt and chat[1]["content"] == "Answer: " + c.answer


# ---------------------------------------------------------------- the system


class Recorder:
    """A model factory that notes which adapter was loaded and which adapter answered which prompt."""

    def __init__(self, fn=None):
        self.loaded: list[str | None] = []
        self.asked: list[tuple[str | None, str]] = []  # (adapter, "q1" | "s2")
        self.open = 0
        self.fn = fn

    def __call__(self, adapter):
        rec = self
        rec.loaded.append(adapter)
        rec.open += 1

        class Model(ReadingFake):
            def p_first(self, prompt, cont, a, b):
                assert rec.open == 1, "two models are loaded at the same time"
                rec.asked.append((adapter, "s2" if cont.strip() else "q1"))
                return rec.fn(prompt, cont) if rec.fn else super().p_first(prompt, cont, a, b)

            def close(self):
                rec.open -= 1

        return Model()


def system(tmp_path, factory=None, model=None, **solution2) -> Solution2System:
    cfg = {"fresh": {"model": "m", "adapter": "s1-adapter", "solution2": {"adapter": "s2-adapter", **solution2}},
           "seeds": {"global": 7}}  # fmt: skip
    s = Solution2System("F-S2", PRESETS["F-S2"], fresh_config(cfg), score_model=model, model_factory=factory)
    s.set_run_dir(tmp_path / "run")
    history = [HistoryRecord(request=request("H-1", table=table(), at=MAR31), chosen="AB-02")]
    s.start(AGE, history, [], [])
    return s


def log_lines(tmp_path) -> list[dict]:
    return [json.loads(x) for x in (tmp_path / "run/questions.jsonl").read_text().splitlines()]


def test_make_fresh_system_builds_solution_2():
    s = make_fresh_system("F-S2", {"fresh": {"model": "m"}}, score_model=FakeScoreModel())
    assert isinstance(s, Solution2System) and s.switches.solution == 2 and not s.brain_changes


def test_q1_by_the_solution_1_adapter_and_the_ships_by_the_solution_2_adapter(tmp_path):
    rec = Recorder()
    s = system(tmp_path, factory=rec)
    d = s.decide(request(table=table()))
    assert d.ranking == ["AB-02", "AB-01", "AB-03", "AB-04", "AB-05", NO_SHIP]  # the best-money allowed ship
    assert rec.loaded == ["s1-adapter", "s2-adapter"]
    assert rec.asked == [("s1-adapter", "q1")] + [("s2-adapter", "s2")] * 5
    log = log_lines(tmp_path)
    assert [(x["q"], x["adapter"], x.get("from")) for x in log] == [("q1", "s1-adapter", "model")] + [
        ("s2", "s2-adapter", None)] * 5  # fmt: skip
    assert [(x["vessel_id"], x["answer"]) for x in log[1:]] == [
        ("AB-01", "no"), ("AB-02", "yes"), ("AB-03", "no"), ("AB-04", "yes"), ("AB-05", "yes")]  # fmt: skip
    assert sorted(x["shown_at"] for x in log[1:]) == [0, 1, 2, 3, 4]
    s.decide(request("REQ-2", table=table()))  # the next email: back to the solution-1 model for Q1
    assert rec.loaded == ["s1-adapter", "s2-adapter", "s1-adapter", "s2-adapter"] and s.q1_swaps == 2
    assert json.loads((tmp_path / "run/fresh.json").read_text())["q1_swaps"] == 2
    s.learn(request("REQ-2", table=table()), feedback("Customer rule for Anatolia Steel: they are odd."))
    assert s.week_records == [] and len(s.cards.notes_on("customer:anatolia steel")) == 1  # nothing is learned


def test_q1_is_read_from_the_solution_1_log_when_it_is_there(tmp_path):
    gate_c = tmp_path / "gatec"
    gate_c.mkdir()
    rows = [{"q": "q1", "request_id": "REQ-1", "asked": True, "p_yes": 0.2},
            {"q": "q2", "request_id": "REQ-2", "asked": True, "p_yes": 0.1},
            {"q": "q1", "request_id": "REQ-3", "asked": False, "p_yes": None}]  # fmt: skip
    (gate_c / "questions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    rec = Recorder()
    s = system(tmp_path, factory=rec, q1_from=str(gate_c))
    assert s.decide(request("REQ-1", table=table())).ranking[0] == NO_SHIP  # P(yes) 0.2 from the log: "no"
    assert rec.loaded == [] and s.q1_swaps == 0  # no model was needed at all
    line = log_lines(tmp_path)[0]
    assert (line["from"], line["p_yes"], line["answer"], line["adapter"]) == ("log", 0.2, "no", "s1-adapter")
    assert s.decide(request("REQ-2", table=table())).ranking[0] == "AB-02"  # not in the log: the model is asked
    assert rec.loaded == ["s1-adapter", "s2-adapter"] and s.q1_swaps == 1
    assert [x.get("from") for x in log_lines(tmp_path) if x["q"] == "q1"] == ["log", "model"]


def test_all_ships_not_allowed_gives_no_ship(tmp_path):
    s = system(tmp_path, factory=Recorder(lambda prompt, cont: 0.1 if cont.strip() else 0.9))
    assert s.decide(request(table=table())).ranking == [NO_SHIP, "AB-01", "AB-02", "AB-03", "AB-04", "AB-05"]


def test_no_card_no_question_in_solution_2(tmp_path):
    rec = Recorder()
    s = system(tmp_path, factory=rec)
    d = s.decide(request(customer="Baltic Timber", table=table()))
    assert d.ranking[0] == "AB-01" and rec.loaded == []  # the calculator's ship, no model
    assert [(x["q"], x["asked"]) for x in log_lines(tmp_path)] == [("q1", False), ("s2", False)]


def test_one_given_model_serves_both_questions_in_tests(tmp_path):
    model = FakeScoreModel(lambda prompt, cont: 0.1 if cont.endswith("Silver Crest:") else 0.9)
    s = system(tmp_path, model=model)
    d = s.decide(request(table=table(), at=T0))
    assert d.ranking[0] == "AB-01" and d.ranking[-1] == NO_SHIP
    assert_no_money(model.prompts[-1], table())
