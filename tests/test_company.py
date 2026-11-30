"""R8 and R9: the company weights as a second memory (argo.fresh.company, PLAN_FINAL_NIGHT.md section 3)."""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from argo.config import REPO
from argo.fresh.company import CompanyWeights, company_prompt, week_of
from argo.fresh.questions import FakeScoreModel
from argo.fresh.system import COMPANY_SYSTEMS, GUESS_SYSTEMS, PRESETS, make_fresh_system
from argo.schemas import NO_SHIP
from fresh_helpers import quote, request

HAS_WORLD = (REPO / "data/worlds/ext-1/manifest.json").exists()


@pytest.fixture(autouse=True)
def _temp_roots(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.delenv("ARGO_FRESH_FAKE", raising=False)


def company_dir(tmp_path: Path, weeks=(0, 1, 2, 3)) -> Path:
    d = tmp_path / "company"
    for w in weeks:
        a = d / f"week{w:02d}" / "adapter"
        a.mkdir(parents=True)
        (a / "adapters.safetensors").write_bytes(b"x")
    return d


def test_week_of_by_hand():
    assert week_of(date(2026, 10, 1)) == 1 and week_of(date(2026, 10, 7)) == 1
    assert week_of(date(2026, 10, 8)) == 2 and week_of(date(2026, 11, 25)) == 8
    assert week_of(date(2026, 9, 30)) == 0


def test_the_adapter_is_never_trained_past_the_emails_week(tmp_path):
    c = CompanyWeights(company_dir(tmp_path))
    assert c.week_for(date(2026, 10, 1), weeks_done=0) == 0  # week 1, nothing trained yet
    assert c.week_for(date(2026, 10, 15), weeks_done=2) == 2  # week 3: the adapter after week 2
    assert c.week_for(date(2026, 10, 15), weeks_done=3) == 2  # a later look at a week-3 email: still after week 2
    assert c.week_for(date(2026, 11, 20), weeks_done=8) == 3  # week 8 wants 7; the newest that exists is 3
    assert c.week_for(date(2026, 10, 30), weeks_done=1) == 1  # week 5, only one week done


def test_a_run_without_week00_is_refused(tmp_path):
    with pytest.raises(FileNotFoundError):
        CompanyWeights(company_dir(tmp_path, weeks=(1, 2)))


def test_the_prompt_has_public_facts_only():
    q = quote("AB-01", "Nordic Crest", build_year=2005, scrubber=True, ballast_nm=1234.4)
    r = request("REQ-9", "Anatolia Steel", table=[q], at=datetime(2026, 10, 9, 8, 0, tzinfo=UTC))
    text = company_prompt(r, q)
    names = r.port_names
    assert text == (f"Request: Anatolia Steel, scrap, {names.get('NLRTM', 'NLRTM')} to {names.get('TRALI', 'TRALI')}. "
                    "Received 9 October 2026.\nShip: Size Supramax. Age 21 years. Scrubber fitted. 1,234 nm away."
                    "\n\nIs this ship allowed for this request? Answer yes or no.")  # fmt: skip
    assert "Nordic Crest" not in text and "46.5" not in text and "USD" not in text


@pytest.mark.skipif(not HAS_WORLD, reason="the look world is not built here")
def test_the_prompt_is_the_stream_watch_prompt():
    from argo.eval import watch as W
    from argo.sim.course import Course

    course = Course.from_world(REPO / "data/worlds/ext-1")
    n = 0
    for req in course.requests("stream")[:40]:
        for q in req.table:
            assert company_prompt(req, q) == W.render(W.make_case("ext-1", req, q, "?", "stream"), "yesno")
            n += 1
    assert n > 40


def test_presets():
    assert COMPANY_SYSTEMS == ("F-R8", "F-R9") and "F-R9" in GUESS_SYSTEMS
    assert PRESETS["F-R8"] == PRESETS["F-R2"] and PRESETS["F-R9"] == PRESETS["F-R6"]


def cfg(company: str | None) -> dict:
    fresh = {"model": "test-model"} | ({"company": {"dir": company}} if company else {})
    return {"fresh": fresh, "brain": {"rank": 8}, "seeds": {"global": 7}}


def test_r8_needs_a_company_run():
    with pytest.raises(ValueError, match="fresh.company.dir"):
        make_fresh_system("F-R8", cfg(None), score_model=FakeScoreModel())


def two_ships():
    return request("REQ-1", "Baltic Timber", table=[quote("AB-01", "One"), quote("AB-02", "Two", build_year=2015,
                                                                                    label="B")])  # fmt: skip


def test_the_company_weights_can_veto_a_ship(tmp_path):
    # No card is on the table, so the card model says yes to both ships without being asked. The company weights
    # say no to the 16-year-old ship (built 2010) and yes to the 11-year-old one (built 2015): AB-02 is offered.
    model = FakeScoreModel(lambda prompt, cont: 0.1 if "Age 16 years" in prompt else 0.9)
    s = make_fresh_system("F-R8", cfg(str(company_dir(tmp_path))), score_model=model)
    d = s.decide(two_ships())
    assert d.ranking == ["AB-02", "AB-01", NO_SHIP]
    assert len(model.prompts) == 2 and all(p.endswith("Answer yes or no.") for p in model.prompts)


def test_both_vetoed_gives_no_ship(tmp_path):
    model = FakeScoreModel(default=0.2)
    s = make_fresh_system("F-R9", cfg(str(company_dir(tmp_path))), score_model=model)
    assert s.decide(two_ships()).ranking == [NO_SHIP, "AB-01", "AB-02"]


def test_r2_never_asks_the_company_weights():
    model = FakeScoreModel(default=0.2)
    s = make_fresh_system("F-R2", cfg(None), score_model=model)
    assert s.decide(two_ships()).ranking[0] == "AB-01" and model.prompts == []
