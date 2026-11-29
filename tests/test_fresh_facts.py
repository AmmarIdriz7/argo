"""The plain facts and the money wall of the fresh system (src/argo/fresh/facts.py)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from argo.fresh.cards import CardView
from argo.fresh.facts import (
    FACT_FIELDS,
    Limit,
    RequestView,
    ShipFacts,
    facts_of,
    limits_in,
    render_facts,
    render_request,
    request_view,
)
from argo.fresh.questions import filing_prompt, q1_prompt, q2_prompt
from fresh_helpers import T0, assert_no_money, quote, request

OCT2 = datetime(2026, 10, 2, tzinfo=UTC)
AGE_NOTE = "Anatolia Steel only accepts ships of 15 years or younger (build year counts)."
BALLAST_NOTE = "House rule: we do not ballast more than 4,500 nm."


class OnlyFacts:
    """A table row that raises on every attribute outside FACT_FIELDS."""

    def __init__(self, quote):
        self._quote = quote

    def __getattr__(self, name):
        if name not in FACT_FIELDS:
            raise AssertionError(f"facts_of read {name!r}")
        return getattr(self._quote, name)


def ship(age: int = 16, nm: int = 1200, scrubber: bool = False) -> ShipFacts:
    return ShipFacts("Nordic Crest", "Supramax", scrubber, age, nm)


def test_facts_of_reads_only_the_five_plain_fields():
    assert FACT_FIELDS == ("name", "size_class", "scrubber", "build_year", "ballast_nm")
    q = quote("AB-01", "Nordic Crest", build_year=2010, scrubber=True, ballast_nm=1200.4)
    facts = facts_of(OnlyFacts(q), T0)
    assert facts == ShipFacts("Nordic Crest", "Supramax", True, 16, 1200)  # 2026 - 2010 = 16
    assert facts_of(quote(build_year=2011, ballast_nm=4500.5), T0).age_years == 15
    assert facts_of(quote(ballast_nm=4500.6), T0).ballast_nm == 4501


def test_request_view_and_line():
    view = request_view(request("REQ-1", "Anatolia Steel"))
    assert view == RequestView("Anatolia Steel", "scrap", "NLRTM", "Rotterdam", ("TRALI",), ("Aliaga",))
    assert render_request(view) == "Request: Anatolia Steel, scrap, Rotterdam to Aliaga"
    two = request_view(request(discharge=("TRALI", "EGALY", "XXABC")))
    assert two.discharge_names == ("Aliaga", "Alexandria", "XXABC")  # no name known: the LOCODE
    assert render_request(two) == "Request: Anatolia Steel, scrap, Rotterdam to Aliaga and Alexandria and XXABC"


def test_limits_in():
    assert limits_in([AGE_NOTE, BALLAST_NOTE]) == [Limit(15.0, "years"), Limit(4500.0, "nm")]
    assert limits_in(["Not over 5000 nautical miles, or 4500nm.", "1 year max. 15 years."]) == [
        Limit(5000.0, "nm"), Limit(4500.0, "nm"), Limit(1.0, "years"), Limit(15.0, "years")]  # fmt: skip
    assert limits_in([AGE_NOTE, AGE_NOTE]) == [Limit(15.0, "years")]  # each limit once
    assert limits_in(["Two invoices are more than 90 days overdue.", "USD 80 per allowance", "built in 2010"]) == []
    assert limits_in(["12.5 years"]) == [Limit(12.5, "years")]


def test_more_than_and_not_more_than_at_the_edge():
    years, nm = [Limit(15, "years")], [Limit(4500, "nm")]
    assert render_facts(ship(age=16), years) == (
        "Ship: Nordic Crest. Size Supramax. Age 16 years: more than 15 years. No scrubber. 1,200 nm away.")  # fmt: skip
    assert "Age 15 years: not more than 15 years." in render_facts(ship(age=15), years)
    assert render_facts(ship(nm=4500), nm).endswith("No scrubber. 4,500 nm away: not more than 4,500 nm.")
    assert render_facts(ship(nm=4501), nm).endswith("No scrubber. 4,501 nm away: more than 4,500 nm.")
    both = render_facts(ship(age=14, nm=5200, scrubber=True), years + nm)
    assert both == ("Ship: Nordic Crest. Size Supramax. Age 14 years: not more than 15 years. Scrubber fitted. "
                    "5,200 nm away: more than 4,500 nm.")  # fmt: skip
    two = render_facts(ship(age=16), [Limit(15, "years"), Limit(20, "years")])
    assert "Age 16 years: more than 15 years, not more than 20 years." in two


def test_no_comparison_when_no_limit_is_shown():
    assert render_facts(ship(age=16, nm=5200), []) == (
        "Ship: Nordic Crest. Size Supramax. Age 16 years. No scrubber. 5,200 nm away.")  # fmt: skip
    # a title-only card (a trained card, D0) shows no number, so the facts line has no comparison
    closed = CardView.made_up("customer", "Anatolia Steel", [(AGE_NOTE, "handbook", OCT2)]).without_notes()
    prompt = q2_prompt(request_view(request()), ship(age=16), [closed])
    assert "Age 16 years. No scrubber." in prompt and "more than" not in prompt


def test_the_money_test():
    """Unusual money numbers in the table row: none of them, no "USD" and no row label may reach a prompt."""
    q = quote("AB-07", "Nordic Crest", label="G", result_after_hire_usd=987654.0, tce_usd_day=24681.0,
              break_even_usd_t=13.579, money=97531.0, margin_days=7.77, voyage_days=33.3, intake_t=55555)  # fmt: skip
    req = request("REQ-1", "Anatolia Steel", table=[q])
    view, facts = request_view(req), facts_of(q, req.received_at)
    cards = [
        CardView.made_up("customer", "Anatolia Steel", [(AGE_NOTE, "handbook", OCT2)]),
        CardView.made_up("ship", "Nordic Crest", [("Nordic Crest is in dry dock.", "memo", OCT2)]),
        CardView.made_up("house", "House rules", [(BALLAST_NOTE, "operator", OCT2)]),
    ]
    prompts = [
        q1_prompt(view, cards[:1]),
        q2_prompt(view, facts, cards),
        *[filing_prompt(view, "Nordic Crest", "They only take ships of 15 years or younger.", kind, name)
          for kind, name in [("customer", "Anatolia Steel"), ("port", "Rotterdam"), ("ship", "Nordic Crest"),
                             ("house", "")]],
    ]  # fmt: skip
    for prompt in prompts:
        assert_no_money(prompt, [q])
        for hidden in ("987654", "24681", "13.579", "97531", "7.77", "33.3", "55555", "46.5", "30000", "30,000",
                       "USD", "label", "G:", "freight", "2026-10-2"):  # fmt: skip
            assert hidden not in prompt, (hidden, prompt)


def test_assert_no_money_catches_a_leak():
    q = quote(money=97531.0, tce_usd_day=24681.0, margin_days=7.0)
    for bad in ("earns USD a lot", "costs $5", "label A", "result 97,531 a day", "tce 24681.0", "money 97531."):
        with pytest.raises(AssertionError):
            assert_no_money(bad, [q])
    assert_no_money("- 7 Oct, news: 1,975,310 tonnes moved. 24,681,000 nm.", [q])  # other numbers are fine


def test_assert_no_money_catches_a_rounded_leak():
    q = quote(tce_usd_day=24681.37, break_even_usd_t=13.579, margin_days=7.96)
    for bad in ("tce 24,681 a day", "tce 24681", "tce 24681.4", "tce 24,681.37", "break even 13.58", "at 13.6 a tonne"):
        with pytest.raises(AssertionError):
            assert_no_money(bad, [q])
    # a small whole number is not a leak ("8" for 7.96 is also a day of the month), nor is a longer number
    assert_no_money("- 8 Oct, news: 8.0 berths. 124,681 tonnes. 13.61 nm. 113.58.", [q])
