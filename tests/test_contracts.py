"""The contracts load, validate and round-trip."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from pydantic import ValidationError

from argo import schemas as s
from argo.interfaces import Ranker, System

T = datetime(2026, 10, 1, 7, 17, tzinfo=UTC)


def make_cargo(**over) -> s.Cargo:
    base = dict(
        commodity="wheat",
        quantity_t=28_000,
        load_port="PLGDN",
        discharge_ports=["TNRAD", "EGDAM"],
        laycan_start=date(2026, 10, 22),
        laycan_end=date(2026, 11, 1),
        freight_usd_t=46.5,
        freight_type="idea",
    )
    return s.Cargo(**(base | over))


def make_quote(label="A", vid="AB-07", money=126_692.31) -> s.ShipQuote:
    return s.ShipQuote(
        label=label, vessel_id=vid, name="Hanse Pioneer", nickname="the Pioneer", size_class="supra",
        build_year=2009, scrubber=True, open_port="TNSFA", open_at=T, ballast_nm=3295, arrival_load=T,
        margin_days=7.1, intake_t=36_047, voyage_days=46.0, completion=T, result_after_hire_usd=money,
        tce_usd_day=14_595.27, break_even_usd_t=41.8, money=money,
    )  # fmt: skip


def make_request(**over) -> s.Request:
    base = dict(
        request_id="REQ-01475",
        received_at=T,
        week=1,
        email=s.Email(sender="jens@lanyard.example", subject="wheat", body="kindly offer"),
        customer="Maghreb Milling",
        cargo=make_cargo(),
        table=[make_quote("A", "AB-07"), make_quote("B", "AB-09", -90_134.79)],
        automatic=False,
    )
    return s.Request(**(base | over))


def test_request_round_trips_through_json():
    r = make_request()
    assert s.Request.model_validate_json(r.model_dump_json()) == r
    assert r.options() == {"A": "AB-07", "B": "AB-09", "X": s.NO_SHIP}


def test_cargo_allows_several_discharge_ports_and_no_freight():
    c = make_cargo(freight_usd_t=None, freight_type=None)
    assert c.discharge_ports == ["TNRAD", "EGDAM"] and c.freight_usd_t is None
    with pytest.raises(ValidationError):
        make_cargo(freight_type=None)  # a freight without its type
    with pytest.raises(ValidationError):
        make_cargo(laycan_end=date(2026, 10, 1))
    with pytest.raises(ValidationError):
        make_cargo(discharge_ports=[])


def test_request_rejects_bad_input():
    with pytest.raises(ValidationError):
        make_request(table=[make_quote("A"), make_quote("A", "AB-09")])
    with pytest.raises(ValidationError):
        make_request(automatic=True)  # automatic only when the table is empty
    with pytest.raises(ValidationError):
        make_request(surprise_field=1)
    assert make_request(table=[], automatic=True).options() == {"X": s.NO_SHIP}


def test_decision_needs_a_ranking():
    with pytest.raises(ValidationError):
        s.Decision(request_id="r", system="v1", ranking=[])
    with pytest.raises(ValidationError):
        s.Decision(request_id="r", system="v1", ranking=["AB-07", "AB-07"])
    d = s.Decision(request_id="r", system="v1", ranking=["AB-07", s.NO_SHIP])
    assert d.ranking[0] == "AB-07"


def test_feedback_for_systems_has_no_reason_code():
    assert "reason_code" not in s.Feedback.model_fields
    fb = s.Feedback(request_id="r", accepted=False, correct="AB-07", message="No. Take the Pioneer.")
    rec = s.FeedbackRecord(feedback=fb, reason_code="customer_no_scrubber")
    assert rec.feedback == fb
    with pytest.raises(ValidationError):
        s.Feedback(request_id="r", accepted=False, correct="AB-07", message="", reason_code="x")


def test_protocols_are_structural():
    class Dummy:
        name = "dummy"

        def start(self, handbook, history, documents, news): ...
        def begin_day(self, day): ...
        def decide(self, request):
            return s.Decision(request_id=request.request_id, system=self.name, ranking=[s.NO_SHIP])

        def learn(self, request, feedback): ...
        def end_day(self, day): ...
        def end_week(self, week): ...

    class FirstLabel:
        name = "first"

        def rank(self, prompt):
            return list(prompt.options)

    assert isinstance(Dummy(), System)
    assert isinstance(FirstLabel(), Ranker)
