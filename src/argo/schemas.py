"""Shared data contracts for Argo, fitted to Paul's course simulator (argo-sim/, version 1).

Changing this file changes the contract for everyone, so a change is its own
commit or PR labelled `contract`.

Two families:

* PUBLIC types are what a deployed assistant could see. Systems (V1 to V4) only
  ever receive these.
* HIDDEN types hold ground truth. Only the data door (`argo.sim`), the operator
  wrapper and the evaluation code may use them. Nothing under `argo.context` or
  `argo.models` may import them (tests/test_course.py enforces this).

See docs/NIGHT_RUN.md B4 for what Argo sees for one email.
"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

NO_SHIP = "NO_SHIP"
"""The answer when no ship should take the request. Paul's data calls this 'decline'."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --------------------------------------------------------------------------
# PUBLIC
# --------------------------------------------------------------------------


class Email(_Model):
    sender: str
    subject: str
    body: str


class Cargo(_Model):
    """The email read correctly (label field `cargo`, allowed by Paul). Ports are UN/LOCODEs."""

    commodity: str
    quantity_t: int
    tolerance_pct: float | None = None
    tolerance_option: str | None = None
    load_port: str
    discharge_ports: list[str] = Field(min_length=1)
    discharge_split: list[float] | None = None
    laycan_start: date
    laycan_end: date
    load_rate: float | None = None
    load_terms: str | None = None
    discharge_rate: float | None = None
    discharge_terms: str | None = None
    address_comm_pct: float | None = None
    brokerage_pct: float | None = None
    total_comm_pct: float | None = None
    stowage_factor_m3t: float | None = None
    freight_usd_t: float | None = Field(None, description="None means 'owners to offer'.")
    freight_type: str | None = Field(None, description="'bid', 'idea', 'idea_range' or None when no freight is stated.")

    @model_validator(mode="after")
    def _check(self) -> Cargo:
        if self.laycan_end < self.laycan_start:
            raise ValueError("laycan_end before laycan_start")
        if (self.freight_usd_t is None) != (self.freight_type is None):
            raise ValueError("freight_usd_t and freight_type must be both set or both missing")
        return self


class ShipQuote(_Model):
    """One line of the calculator table. Only ships that can do the job are listed."""

    label: str = Field(description="'A', 'B', ... in table order.")
    vessel_id: str
    name: str
    nickname: str
    size_class: str
    build_year: int
    scrubber: bool
    open_port: str
    open_at: datetime
    ballast_nm: float
    arrival_load: datetime
    margin_days: float = Field(description="Days between arrival at the load port and the end of the laycan (23:59:59 UTC).")
    intake_t: int
    voyage_days: float
    completion: datetime
    result_after_hire_usd: float | None = Field(None, description="None when no freight is stated.")
    tce_usd_day: float | None = Field(None, description="None when no freight is stated.")
    break_even_usd_t: float = Field(description="Break-even freight including hire, USD per tonne.")
    money: float = Field(description="The sort key: result after hire if a freight is stated, else break-even freight.")


class Request(_Model):
    """Everything Argo sees for one email (B4.1)."""

    request_id: str
    received_at: datetime
    week: int | None = Field(None, description="1 to 8 in the stream, None in history.")
    email: Email
    customer: str = Field(description="The charterer named in the email (label field `charterer`, allowed by Paul).")
    cargo: Cargo
    port_names: dict[str, str] = Field(default_factory=dict, description="LOCODE to port name for every port in this view.")
    table: list[ShipQuote] = Field(description="At most 8 ships, best money first. NO_SHIP is always an option too.")
    automatic: bool = Field(description="No ship can do the job. The harness answers NO_SHIP without asking the system.")

    @model_validator(mode="after")
    def _check(self) -> Request:
        if len({q.label for q in self.table}) != len(self.table):
            raise ValueError("duplicate labels")
        if self.automatic != (not self.table):
            raise ValueError("automatic must be true exactly when the table is empty")
        return self

    def options(self) -> dict[str, str]:
        """Label to vessel id, plus the 'no ship' line."""
        return {q.label: q.vessel_id for q in self.table} | {"X": NO_SHIP}


class Document(_Model):
    """A company document (handbook, lexicon, memo). Text only, the structured part stays hidden."""

    doc_id: str
    available_at: datetime
    kind: str
    title: str
    text: str


class NewsItem(_Model):
    """Free text only. A system has to read it."""

    news_id: str
    available_at: datetime
    text: str


class HistoryRecord(_Model):
    """One past decision, for training: what was asked, who went, and the operator's short note if any."""

    request: Request
    chosen: str = Field(description="Vessel id or NO_SHIP. The operator's final choice.")
    operator_note: str | None = None


class Day(_Model):
    """One stream day. News and documents listed here became available after the previous day began and
    by the start of this day (00:00 UTC), so a system never sees an item before a request it could not know it for."""

    date: date
    week: int
    news: list[NewsItem]
    documents: list[Document]
    requests: list[Request] = Field(description="Stream requests, in time order. Feedback follows each one.")
    probes: list[Request] = Field(description="Weekly probe requests of this day. Never feedback, never training.")


class Decision(_Model):
    request_id: str
    system: str
    ranking: list[str] = Field(min_length=1, description="Best first. Vessel ids or NO_SHIP. Top-3 is scored.")
    reason: str = ""

    @model_validator(mode="after")
    def _check(self) -> Decision:
        if len(set(self.ranking)) != len(self.ranking):
            raise ValueError("duplicate entries in ranking")
        return self


class Feedback(_Model):
    """The operator's reaction, as a system receives it. `correct` is what really happens."""

    request_id: str
    accepted: bool
    correct: str = Field(description="Vessel id or NO_SHIP.")
    message: str


class Prompt(_Model):
    """The handoff from the context side to the model side."""

    text: str
    options: dict[str, str] = Field(description="Label shown in the prompt ('A', 'B', ..., 'X') to vessel id or NO_SHIP.")


class LexiconProbe(_Model):
    """A nickname question: which ship does this message mean?"""

    probe_id: str
    sender: str
    received_at: datetime
    text: str


# --------------------------------------------------------------------------
# HIDDEN: ground truth. argo.sim, the operator wrapper and argo.eval only.
# --------------------------------------------------------------------------


class Truth(_Model):
    request_id: str
    split: str
    correct: str = Field(description="Vessel id or NO_SHIP.")
    decline_reason: str | None = None
    rules_applied: list[str] = Field(default_factory=list)
    naive_best: str | None = Field(None, description="The calculator's best ship, no company rules.")
    ets_adjusted_money: dict[str, float] = Field(
        default_factory=dict,
        description="Per feasible vessel: money after the EU ETS memo (equal to `money` before the memo). For B4 only.",
    )


class FeedbackRecord(_Model):
    """What the harness keeps: the public feedback plus the reason code used only for scoring."""

    feedback: Feedback
    reason_code: str


class LexiconAnswer(_Model):
    probe_id: str
    answer: str
    ambiguous_nickname: bool
