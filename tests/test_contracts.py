"""The contracts load, validate and round-trip. Also guards the public/hidden wall."""

from __future__ import annotations

import ast
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from argo import schemas as s
from argo.interfaces import Ranker, System

SRC = Path(__file__).resolve().parents[1] / "src" / "argo"
HIDDEN = {"KnowledgeItem", "KnowledgeKind", "KnowledgeSource", "OracleLabel", "FeedbackTruth", "Violation"}


def make_request(**over) -> s.Request:
    base = dict(
        id="r-0001",
        received=date(2026, 10, 24),
        week=1,
        customer_id="c-indocoal",
        commodity="coal",
        quantity_t=55_000,
        load_port="richards_bay",
        discharge_port="mundra",
        laycan_start=date(2026, 11, 1),
        laycan_end=date(2026, 11, 10),
        freight_usd_per_t=14.5,
        email_text="55k coal RBCT/Mundra 1-10 Nov, pls offer",
        candidates=["alster_bay", "elbe_trader", "nordic_crest"],
    )
    return s.Request(**(base | over))


def test_request_round_trips_through_json():
    r = make_request()
    assert s.Request.model_validate_json(r.model_dump_json()) == r


def test_request_rejects_bad_input():
    with pytest.raises(ValidationError):
        make_request(laycan_end=date(2026, 10, 1))
    with pytest.raises(ValidationError):
        make_request(candidates=["alster_bay", "alster_bay"])
    with pytest.raises(ValidationError):
        make_request(surprise_field=1)


def test_decision_needs_a_ranking():
    with pytest.raises(ValidationError):
        s.Decision(request_id="r-0001", system="v1", ranking=[])
    d = s.Decision(request_id="r-0001", system="v1", ranking=["nordic_crest", s.DECLINE])
    assert d.ranking[0] == "nordic_crest"


def test_oracle_label_and_truth():
    label = s.OracleLabel(
        request_id="r-0001",
        best="nordic_crest",
        value_usd={"nordic_crest": 212_000.0, "elbe_trader": 95_000.0, s.DECLINE: 0.0},
        violations={"alster_bay": ["too_small"]},
        margin_usd=117_000.0,
    )
    assert label.violations["alster_bay"] == ["too_small"]
    with pytest.raises(ValidationError):
        s.OracleLabel(request_id="r", best="x", value_usd={}, violations={"x": ["made_up"]}, margin_usd=0)


def test_protocols_are_structural():
    class Dummy:
        name = "dummy"

        def start(self, world, handbook, history): ...
        def begin_day(self, day): ...
        def decide(self, request, fleet):
            return s.Decision(request_id=request.id, system=self.name, ranking=[request.candidates[0]])

        def learn(self, request, fleet, feedback): ...
        def end_day(self, day): ...
        def end_week(self, week): ...

    class FirstLabel:
        name = "first"

        def rank(self, prompt):
            return list(prompt.options)

    assert isinstance(Dummy(), System)
    assert isinstance(FirstLabel(), Ranker)


@pytest.mark.parametrize("package", ["context", "models"])
def test_systems_never_import_hidden_truth(package):
    """Context and model code must not see ground truth, not even by accident."""
    for path in (SRC / package).rglob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "argo.schemas":
                leaked = {a.name for a in node.names} & HIDDEN
                assert not leaked, f"{path} imports hidden types: {leaked}"
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("argo.sim"):
                raise AssertionError(f"{path} imports from argo.sim")
