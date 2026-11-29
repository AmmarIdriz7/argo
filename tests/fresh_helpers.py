"""Small builders and checks shared by the tests of the fresh system (src/argo/fresh).

`assert_no_money(text, quotes)` is the money check of the build design (1.2): a prompt must never show money,
a row label or any hidden number of the calculator table.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import UTC, date, datetime

from argo.schemas import Cargo, Email, Feedback, Request, ShipQuote

T0 = datetime(2026, 10, 9, 8, 0, tzinfo=UTC)
PORT_NAMES = {"NLRTM": "Rotterdam", "TRALI": "Aliaga", "EGALY": "Alexandria"}

# The fields of a table row that a prompt must never show. `label` is checked as the word "label".
MONEY_FIELDS = ("result_after_hire_usd", "tce_usd_day", "break_even_usd_t", "money", "margin_days", "voyage_days",
                "intake_t")  # fmt: skip
BANNED_WORDS = ("USD", "$", "label")


def quote(vessel_id: str = "AB-01", name: str = "Nordic Crest", build_year: int = 2010, scrubber: bool = False,
          ballast_nm: float = 1200.0, label: str = "A", **kw) -> ShipQuote:  # fmt: skip
    """A table row. The money fields have fixed, unusual numbers unless given."""
    fields = dict(
        label=label, vessel_id=vessel_id, name=name, nickname="", size_class="Supramax", build_year=build_year,
        scrubber=scrubber, open_port="NLRTM", open_at=T0, ballast_nm=ballast_nm, arrival_load=T0, margin_days=7.77,
        intake_t=55555, voyage_days=33.3, completion=T0, result_after_hire_usd=987654.0, tce_usd_day=24681.0,
        break_even_usd_t=13.579, money=97531.0,
    )  # fmt: skip
    return ShipQuote(**{**fields, **kw})


def request(request_id: str = "REQ-1", customer: str = "Anatolia Steel", load: str = "NLRTM",
            discharge: tuple[str, ...] = ("TRALI",), table: Iterable[ShipQuote] | None = None,
            at: datetime = T0, port_names: dict[str, str] | None = None) -> Request:  # fmt: skip
    """A public request. The email body states a freight in USD, as real emails do: it must never be shown."""
    rows = [quote()] if table is None else list(table)
    cargo = Cargo(commodity="scrap", quantity_t=30000, load_port=load, discharge_ports=list(discharge),
                  laycan_start=date(2026, 10, 20), laycan_end=date(2026, 10, 25), freight_usd_t=46.5,
                  freight_type="bid")  # fmt: skip
    email = Email(sender="broker@example.com", subject="scrap cargo", body="Freight idea USD 46.50 per tonne.")
    return Request(request_id=request_id, received_at=at, week=1, email=email, customer=customer, cargo=cargo,
                   port_names=dict(PORT_NAMES if port_names is None else port_names), table=rows,
                   automatic=not rows)  # fmt: skip


def feedback(message: str, request_id: str = "REQ-1", accepted: bool = False, correct: str = "AB-02") -> Feedback:
    return Feedback(request_id=request_id, accepted=accepted, correct=correct, message=message)


def _forms(value: float) -> set[str]:
    """The ways a number could be printed, also rounded: 24681.37 -> "24681.37", "24,681.37", "24681.4",
    "24,681.4", "24681", "24,681"; 13.579 -> "13.579", "13.58", "13.6"."""
    out = {str(value), f"{value:,}"}
    for digits in (1, 2):
        out |= {f"{value:.{digits}f}", f"{value:,.{digits}f}"}
    if abs(value) >= 1000:
        out |= {str(round(value)), f"{round(value):,}"}
    if abs(value) < 1000:  # small whole numbers ("7", "8.0") are also days of a month or plain words of a note
        out = {form for form in out if not float(form.replace(",", "")).is_integer()}
    return out


def assert_no_money(text: str, quotes: Iterable[ShipQuote] = ()) -> None:
    """Fails when `text` shows money: the words USD, $ or label, or a money number of one of `quotes`."""
    for word in BANNED_WORDS:
        assert word.lower() not in text.lower(), f"prompt shows {word!r}: {text!r}"
    for q in quotes:
        for name in MONEY_FIELDS:
            value = getattr(q, name)
            if value is None:
                continue
            for form in _forms(value):
                found = re.search(rf"(?<![\d.,]){re.escape(form)}(?!\d|,\d)", text)
                assert not found, f"prompt shows {name}={form} of {q.name}: {text!r}"
