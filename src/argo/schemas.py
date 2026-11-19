"""Shared data contracts for Argo.

Every workstream reads and writes these types. Changing this file changes the
contract for everyone, so a change needs a PR labelled `contract` and the tech
lead's approval.

Two families:

* PUBLIC types are what a deployed assistant could see. Systems (V1 to V4) only
  ever receive these.
* HIDDEN types hold ground truth. Only the simulator, the operator model and the
  evaluation code may import them. Nothing under `argo.context` or `argo.models`
  may.

See docs/EXPERIMENT_DESIGN.md for what each field means in the experiment.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

DECLINE = "DECLINE"
"""The answer when no ship should take the request (blacklisted customer, closed port, nothing fits)."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --------------------------------------------------------------------------
# PUBLIC: static world
# --------------------------------------------------------------------------


class ShipClass(StrEnum):
    HANDYSIZE = "handysize"
    SUPRAMAX = "supramax"
    PANAMAX = "panamax"


class Port(_Model):
    id: str = Field(description="Stable slug, e.g. 'richards_bay'.")
    name: str
    country: str
    region: str
    lat: float
    lon: float
    max_draft_m: float | None = None
    needs_geared: bool = Field(False, description="No shore cranes: only ships with their own gear can work here.")
    aliases: list[str] = Field(default_factory=list, description="Nicknames used in emails, e.g. 'RBCT'.")


class Ship(_Model):
    id: str
    name: str
    ship_class: ShipClass
    dwt: int = Field(description="Carrying capacity in tonnes.")
    built_year: int
    geared: bool
    speed_kn: float
    fuel_tpd: float = Field(description="Fuel burned at sea, tonnes per day.")
    draft_m: float
    flag: str
    aliases: list[str] = Field(default_factory=list)


class Customer(_Model):
    id: str
    name: str
    aliases: list[str] = Field(default_factory=list)


class World(_Model):
    """Everything that is fixed for one simulated company. Ships bought later arrive through FleetSnapshot."""

    name: str
    seed: int
    history_start: date
    stream_start: date
    ports: list[Port]
    ships: list[Ship] = Field(description="Every ship that ever exists in this world, including ones bought later.")
    customers: list[Customer]


# --------------------------------------------------------------------------
# PUBLIC: what changes day to day
# --------------------------------------------------------------------------


class ShipStatus(_Model):
    ship_id: str
    open_port: str = Field(description="Port id where the ship next becomes free.")
    open_date: date


class FleetSnapshot(_Model):
    """The fleet table on one day. Only ships the company owns on that day appear."""

    as_of: date
    ships: list[ShipStatus]


class NewsItem(_Model):
    """Free text only. A system has to read it; there is no structured payload on purpose."""

    id: str
    published: date
    text: str


class Request(_Model):
    id: str
    received: date
    week: int = Field(description="1 to 8 in the learning stream, 0 or negative in the training history.")
    customer_id: str
    commodity: str
    quantity_t: int
    load_port: str
    discharge_port: str
    laycan_start: date
    laycan_end: date
    freight_usd_per_t: float
    email_text: str = Field(description="The request as the operator receives it. Uses nicknames and shorthand.")
    candidates: list[str] = Field(description="Ship ids offered for this request, in random order. DECLINE is always allowed too.")

    @model_validator(mode="after")
    def _check(self) -> Request:
        if self.laycan_end < self.laycan_start:
            raise ValueError("laycan_end before laycan_start")
        if len(set(self.candidates)) != len(self.candidates):
            raise ValueError("duplicate candidates")
        return self


class Day(_Model):
    """One day of the stream, in the order a system experiences it: facts first, then requests."""

    date: date
    week: int
    fleet: FleetSnapshot
    news: list[NewsItem]
    requests: list[Request]


class HistoryRecord(_Model):
    """One past decision from the training history: what was asked, what the fleet looked like, who went."""

    request: Request
    fleet: FleetSnapshot
    chosen: str = Field(description="Ship id or DECLINE. The operator's final choice.")


# --------------------------------------------------------------------------
# PUBLIC: what a system says and what it hears back
# --------------------------------------------------------------------------


class Decision(_Model):
    request_id: str
    system: str
    ranking: list[str] = Field(min_length=1, description="Best first. Ship ids or DECLINE. Top-3 is scored.")
    reason: str = ""


class Feedback(_Model):
    """The operator's reaction. `chosen` is always what really happens, so the world is the same for every system."""

    request_id: str
    accepted: bool
    chosen: str
    reason_text: str = Field("", description="Only set when overruled. May be clear, vague or empty.")


class Prompt(_Model):
    """The handoff from the context side to the model side."""

    text: str
    options: dict[str, str] = Field(description="Label shown in the prompt ('A', 'B', ...) to ship id or DECLINE.")


# --------------------------------------------------------------------------
# HIDDEN: ground truth. Simulator, operator and eval only.
# --------------------------------------------------------------------------


class KnowledgeKind(StrEnum):
    FACT = "fact"  # discrete and announced: port closed, ships bought
    RULE = "rule"  # can be said in one sentence: "customer X only takes ships under 15 years"
    PATTERN = "pattern"  # a shift in trade-offs nobody states as a rule: emission costs


KnowledgeSource = Literal["handbook", "news", "fleet_table", "unwritten"]
"""Where an assistant could first learn the item. `unwritten` means only through corrections."""

Violation = Literal[
    "not_in_fleet",
    "too_small",
    "misses_laycan",
    "draft",
    "needs_geared",
    "port_closed",
    "customer_blacklisted",
    "customer_requirement",
]


class KnowledgeItem(_Model):
    id: str
    kind: KnowledgeKind
    source: KnowledgeSource
    statement: str = Field(description="Canonical wording, for the writeup and for scoring rule extraction.")
    valid_from: date
    valid_to: date | None = None
    event_id: str | None = Field(None, description="Set when the item belongs to a scheduled stream event.")


class OracleLabel(_Model):
    request_id: str
    best: str
    value_usd: dict[str, float] = Field(description="Value of each feasible option, DECLINE included (0).")
    violations: dict[str, list[Violation]] = Field(default_factory=dict, description="Hard constraints broken, per infeasible candidate.")
    margin_usd: float = Field(description="Gap between best and second best. The generator drops requests below a minimum.")
    knowledge_ids: list[str] = Field(default_factory=list, description="Items that change the answer compared with the public-only oracle.")
    best_without_event: dict[str, str] = Field(default_factory=dict, description="Event id to the best answer had that event not happened.")


class FeedbackTruth(_Model):
    """What really explains a correction. Used to score the router and rule extraction."""

    request_id: str
    knowledge_ids: list[str]
    reason_was_explicit: bool
