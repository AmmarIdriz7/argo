"""The prompt builder (argo.models.prompt) and V1 with a fake ranker. No model loads here."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from argo import schemas as s
from argo.models.prompt import build_prompt, cargo_line, ranking_from_labels, table_lines
from argo.models.ranker import sort_labels
from argo.models.system_v1 import V1System

T = datetime(2026, 10, 1, 7, 17, tzinfo=UTC)


def quote(label: str, vid: str, money: float, name: str = "Hanse Pioneer", freight: bool = True) -> s.ShipQuote:
    return s.ShipQuote(
        label=label, vessel_id=vid, name=name, nickname="", size_class="supra", build_year=2009, scrubber=True,
        open_port="TNSFA", open_at=T, ballast_nm=3295.4, arrival_load=T, margin_days=7.1, intake_t=36_047,
        voyage_days=46.0, completion=T, result_after_hire_usd=money if freight else None,
        tce_usd_day=14_595.27 if freight else None, break_even_usd_t=41.8 if freight else money, money=money,
    )  # fmt: skip


def request(freight: float | None = 46.5, table=None) -> s.Request:
    cargo = s.Cargo(commodity="wheat", quantity_t=28_000, load_port="PLGDN", discharge_ports=["TNRAD", "EGDAM"],
                    laycan_start="2026-10-22", laycan_end="2026-11-01", freight_usd_t=freight,
                    freight_type="idea" if freight is not None else None)  # fmt: skip
    if table is None:
        table = [quote("A", "AB-07", 126_692.31), quote("B", "AB-09", -90_134.79, "Elbe Trader")]
    return s.Request(
        request_id="REQ-01475", received_at=T, week=1,
        email=s.Email(sender="jens@lanyard.example", subject="wheat Gdansk", body="kindly offer firm"),
        customer="Maghreb Milling", cargo=cargo,
        port_names={"PLGDN": "Gdansk", "TNRAD": "Rades", "EGDAM": "Damietta", "TNSFA": "Sfax"},
        table=table, automatic=not table,
    )  # fmt: skip


def test_options_are_table_labels_plus_n():
    p = build_prompt(request(), "Handbook text.")
    assert p.options == {"A": "AB-07", "B": "AB-09", "N": s.NO_SHIP}


def test_table_rows_by_hand():
    lines = table_lines(request())
    # 126,692.31 USD -> 127 thousand; 3295.4 nm -> 3295; 46.0 days -> 46
    assert lines[2] == "A | Hanse Pioneer | supra | 2009 | yes | Sfax | 3295 | 7.1 | 46 | 127k"
    assert lines[3].endswith("| -90k")
    assert lines[-1] == "N | no ship (decline)"
    assert "highest first" in lines[0]


def test_break_even_table_when_no_freight():
    r = request(freight=None, table=[quote("A", "AB-07", 41.8, freight=False), quote("B", "AB-09", 43.125, freight=False)])
    lines = table_lines(r)
    assert "lowest first" in lines[0]
    assert lines[2].endswith("| 41.80") and lines[3].endswith("| 43.12")
    assert "owners to offer" in cargo_line(r)


def test_cargo_line_by_hand():
    assert cargo_line(request()) == (
        "Customer Maghreb Milling. 28,000 t wheat, load Gdansk (PLGDN), discharge Rades (TNRAD), Damietta (EGDAM), "
        "laycan 2026-10-22 to 2026-11-01, freight USD 46.50/t (idea)."
    )


def test_notebook_block_only_when_given():
    assert "Notebook:" not in build_prompt(request(), "H").text
    p = build_prompt(request(), "H", ["Alexandria is closed.", "Parana Grains refuses scrubber ships."])
    assert "Notebook:\n- Alexandria is closed.\n- Parana Grains refuses scrubber ships." in p.text
    assert p.text.index("Notebook:") < p.text.index("Email from")


def test_prompt_has_no_hidden_or_nickname_text():
    text = build_prompt(request(), "H").text
    for needle in ["nickname", "score", "ets_cost", "hidden", "reason_code", "the pioneer"]:
        assert needle not in text.lower()


def test_automatic_request_is_refused():
    with pytest.raises(ValueError, match="no ship can do it"):
        build_prompt(request(table=[]), "H")


def test_ranking_from_labels():
    p = build_prompt(request(), "H")
    assert ranking_from_labels(["N", "B", "A"], p) == [s.NO_SHIP, "AB-09", "AB-07"]


class FakeRanker:
    name = "fake"

    def __init__(self, scores: dict[str, float]):
        self.scores = scores
        self.prompts: list[s.Prompt] = []

    def rank(self, prompt):
        self.prompts.append(prompt)
        return sort_labels(self.scores, list(prompt.options))


def test_v1_maps_the_ranker_order_to_vessel_ids():
    ranker = FakeRanker({"A": -2.0, "B": -0.5, "N": -1.0})
    v1 = V1System(ranker=ranker)
    v1.start("Handbook text.", [], [], [])
    d = v1.decide(request())
    assert d.system == "V1" and d.ranking == ["AB-09", s.NO_SHIP, "AB-07"]
    assert ranker.prompts[0].text.startswith("You are the chartering assistant")
    assert "Handbook text." in ranker.prompts[0].text


def test_real_prompts_fit_the_token_budget():
    """With the 3B tokenizer (no weights): every stream prompt without notebook stays under 1000 tokens."""
    transformers = pytest.importorskip("transformers")
    import os

    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    try:
        tok = transformers.AutoTokenizer.from_pretrained("mlx-community/Qwen2.5-3B-Instruct-4bit")
    except OSError:
        pytest.skip("tokenizer not in the local cache")
    from argo.sim.course import Course

    course = Course(verify=False)
    worst = 0
    for r in course.requests("stream"):
        if r.automatic:
            continue
        text = build_prompt(r, course.handbook).text
        chat = tok.apply_chat_template([{"role": "user", "content": text}], add_generation_prompt=True, tokenize=False)
        worst = max(worst, len(tok.encode(chat + "Answer:")))
    assert worst < 1000
