"""The shared case types (src/argo/fresh/cases.py)."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from argo.fresh.cards import CardView
from argo.fresh.cases import Case, MadeUpRequest, MadeUpShip, read_cases, write_cases
from argo.fresh.facts import RequestView, ShipFacts

OCT2 = datetime(2026, 10, 2, tzinfo=UTC)


def test_case_round_trip_through_a_file(tmp_path):
    cases = [
        Case("P1-000001-q1", "q1", "port_closed", "no", "Port card, Zzport:\n- 2 Oct, news: closed\n\nRequest: ..."),
        Case("P1-000001-q2-0", "q2", "distance_limit", "no", "prompt two", pair_id="P1-000001-a", limit=(3000.0, "nm")),
        Case("w02-REQ-9-q2-1", "q2", "open_book", "yes", "prompt three", source="weekly", card="customer:parana grains",
             week=2, open_p_yes=0.97),  # fmt: skip
        Case("P1-000002-s2", "s2", "s2", "Zz Star: allowed\nZz Moon: not allowed", "prompt four"),
    ]
    path = tmp_path / "weekly" / "week02" / "cases.jsonl"
    write_cases(path, cases)
    lines = path.read_text().splitlines()
    assert len(lines) == 4 and json.loads(lines[1])["limit"] == [3000.0, "nm"]
    back = read_cases(path)
    assert back == cases
    assert back[1].limit == (3000.0, "nm") and isinstance(back[1].limit, tuple)
    assert back[0].limit is None and back[2].open_p_yes == 0.97


def test_read_cases_of_a_missing_file_is_empty(tmp_path):
    assert read_cases(tmp_path / "nothing.jsonl") == []
    write_cases(tmp_path / "empty.jsonl", [])
    assert read_cases(tmp_path / "empty.jsonl") == []


def test_case_defaults_and_dict():
    case = Case("g-q1", "q1", "title_only", "yes", "p")
    assert case.to_dict() == {
        "case_id": "g-q1", "question": "q1", "shape": "title_only", "answer": "yes", "prompt": "p", "pair_id": "",
        "source": "madeup", "card": "", "week": 0, "open_p_yes": None, "limit": None}  # fmt: skip
    assert Case.from_dict(case.to_dict()) == case
    assert Case.from_dict({"case_id": "g-q1", "question": "q1", "shape": "title_only", "answer": "yes", "prompt": "p"}) == case


def test_case_example_is_the_training_line():
    example = Case("g-q2-0", "q2", "age_limit", "no", "the prompt").example()
    assert (example.request_id, example.label, example.text, example.kind) == ("g-q2-0", "no", "the prompt", "age_limit")
    assert example.chat() == {"messages": [{"role": "user", "content": "the prompt"},
                                           {"role": "assistant", "content": "Answer: no"}]}  # fmt: skip


def test_made_up_request_holds_cards_and_ships():
    card = CardView.made_up("customer", "Zz Mills", [("They only take ships of 12 years or younger.", "operator", OCT2)])
    old = MadeUpShip(ShipFacts("Zz Star", "Handysize", False, 14, 900), None, allowed=False, shape="age_limit")
    young = MadeUpShip(ShipFacts("Zz Moon", "Handysize", True, 5, 2100), None, allowed=True, shape="")
    req = MadeUpRequest("P1-000123", RequestView("Zz Mills", "grain", "ZZAAA", "Zzport", ("ZZBBB",), ("Zzbay",)),
                        customer_card=card, port_cards=(), house_card=None, may_take=True, q1_shape="",
                        ships=(old, young))  # fmt: skip
    assert [s.allowed for s in req.ships] == [False, True] and req.customer_card.display == "Zz Mills"
    assert hash(req) == hash(req)  # frozen all the way down, so it can be a dict key
