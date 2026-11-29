"""The plain facts of a request and of a ship, as the model reads them (plan 6.4, build design 1.2).

The model never sees money, the rank in the calculator table, the row label or the email text. This file reads
only the five ship fields in FACT_FIELDS, and of the request only the customer, the commodity and the ports.

The code also does the counting: for every number with a unit in the notes on the table ("15 years",
"4,500 nm") it writes the comparison in words next to the ship's fact ("Age 16 years: more than 15 years.").
So the model reads, it does not count.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime

from argo.schemas import Request, ShipQuote

FACT_FIELDS = ("name", "size_class", "scrubber", "build_year", "ballast_nm")
LIMIT = re.compile(r"(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(years?|nm|nautical miles)\b", re.IGNORECASE)


@dataclass(frozen=True)
class ShipFacts:
    name: str
    size_class: str
    scrubber: bool
    age_years: int  # year of the email minus build year (as the operator says: "build year counts")
    ballast_nm: int  # distance to the load port, rounded


@dataclass(frozen=True)
class Limit:
    value: float  # 15, 4500
    unit: str  # "years" | "nm"


@dataclass(frozen=True)
class RequestView:
    customer: str
    commodity: str
    load_port: str  # LOCODE
    load_name: str
    discharge_ports: tuple[str, ...]
    discharge_names: tuple[str, ...]


def facts_of(quote: ShipQuote, received_at: datetime) -> ShipFacts:
    return ShipFacts(
        name=quote.name,
        size_class=quote.size_class,
        scrubber=bool(quote.scrubber),
        age_years=received_at.year - quote.build_year,
        ballast_nm=round(quote.ballast_nm),
    )


def request_view(request: Request) -> RequestView:
    """Customer, commodity and ports. A port without a known name is shown by its LOCODE."""
    cargo, names = request.cargo, request.port_names
    return RequestView(
        customer=request.customer,
        commodity=cargo.commodity,
        load_port=cargo.load_port,
        load_name=names.get(cargo.load_port, cargo.load_port),
        discharge_ports=tuple(cargo.discharge_ports),
        discharge_names=tuple(names.get(p, p) for p in cargo.discharge_ports),
    )


def limits_in(texts: Iterable[str]) -> list[Limit]:
    """Every number with a unit ("15 years", "4,500 nm", "5000 nautical miles"), each once, in reading order."""
    out: list[Limit] = []
    for text in texts:
        for number, unit in LIMIT.findall(text):
            limit = Limit(float(number.replace(",", "")), "years" if unit.lower().startswith("year") else "nm")
            if limit not in out:
                out.append(limit)
    return out


def _num(value: float) -> str:
    """15.0 -> "15", 4500.0 -> "4,500", 12.5 -> "12.5"."""
    return f"{int(value):,}" if float(value).is_integer() else f"{value:,}"


def render_request(view: RequestView) -> str:
    """ "Request: Anatolia Steel, scrap, Rotterdam to Aliaga" (several discharge ports: "A and B")."""
    return f"Request: {view.customer}, {view.commodity}, {view.load_name} to {' and '.join(view.discharge_names)}"


def _compare(value: float, unit: str, limits: Sequence[Limit]) -> str:
    """ ": more than 15 years" for each limit of this unit, "" when the shown notes have none."""
    parts = [f"{'more than' if value > lim.value else 'not more than'} {_num(lim.value)} {unit}"
             for lim in limits if lim.unit == unit]  # fmt: skip
    return ": " + ", ".join(parts) if parts else ""


def render_facts(f: ShipFacts, limits: Sequence[Limit]) -> str:
    """ "Ship: Nordic Crest. Size Supramax. Age 16 years: more than 15 years. No scrubber. 1,200 nm away." """
    age = f"Age {f.age_years} years{_compare(f.age_years, 'years', limits)}."
    scrubber = "Scrubber fitted." if f.scrubber else "No scrubber."
    away = f"{f.ballast_nm:,} nm away{_compare(f.ballast_nm, 'nm', limits)}."
    return f"Ship: {f.name}. Size {f.size_class}. {age} {scrubber} {away}"
