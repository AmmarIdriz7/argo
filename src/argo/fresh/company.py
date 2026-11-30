"""Company weights: a second memory for R8 and R9 (~/argo/PLAN_FINAL_NIGHT.md, section 3).

Weights that were trained every week on the decisions of many desks of the same company (the stream-watch recipe,
yes or no only, scripts/sw_train.py). They see one request line and one ship line: no ship name, no note, no rule.
In R8 and R9 a ship is offered only if the card model AND these weights say yes.

System side of the wall: only public facts of the email and of the ship are used. The prompt is the same text as
the stream-watch "yesno" prompt (argo.eval.watch.render); tests/test_company.py checks that they are equal.

The adapter for an email: the one after the last finished week, but never one trained past the email's own week
(the emails of week N are answered by the adapter after week N-1, as in the stream-watch test)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

STREAM_START = date(2026, 10, 1)  # the first day of week 1 (argo.eval.streamwatch.STREAM_START)
QUESTION = "Is this ship allowed for this request? Answer yes or no."
ADAPTER_FILE = "adapters.safetensors"


def week_of(day: date) -> int:
    """1 for 1 to 7 Oct, ... 8 for 19 to 25 Nov; 0 or less before the test weeks."""
    return (day - STREAM_START).days // 7 + 1


def _day(d: date) -> str:
    return f"{d.day} {d.strftime('%B')} {d.year}"


def company_prompt(request, quote) -> str:
    """The yes/no prompt of one ship for one email, from public fields only."""
    names = request.port_names
    load = names.get(request.cargo.load_port, request.cargo.load_port)
    discharge = " and ".join(names.get(p, p) for p in request.cargo.discharge_ports)
    received = request.received_at.date()
    age = request.received_at.year - quote.build_year
    scrubber = "Scrubber fitted." if quote.scrubber else "No scrubber."
    line1 = f"Request: {request.customer}, {request.cargo.commodity}, {load} to {discharge}. Received {_day(received)}."
    line2 = f"Ship: Size {quote.size_class}. Age {age} years. {scrubber} {round(quote.ballast_nm):,} nm away."
    return f"{line1}\n{line2}\n\n{QUESTION}"


class CompanyWeights:
    """The weekly adapters of one company-weights run: <run_dir>/weekNN/adapter (week00 is the base)."""

    def __init__(self, run_dir: str | Path, threshold: float = 0.5) -> None:
        self.run_dir = Path(run_dir)
        self.threshold = threshold
        self.weeks = sorted(
            int(p.parent.parent.name[4:]) for p in self.run_dir.glob(f"week[0-9][0-9]/adapter/{ADAPTER_FILE}")
        )
        if 0 not in self.weeks:
            raise FileNotFoundError(f"no week00 adapter in {self.run_dir}")

    def week_for(self, received: date, weeks_done: int) -> int:
        """Which adapter answers an email: after week min(weeks done, the email's week - 1), at least 0, and the
        newest one that exists at or below that."""
        want = max(0, min(weeks_done, week_of(received) - 1))
        return max(w for w in self.weeks if w <= want)

    def adapter(self, week: int) -> Path:
        return self.run_dir / f"week{week:02d}" / "adapter"


def swap_adapter(model, adapter: str | Path) -> None:
    """Put another adapter of the same LoRA shape into a loaded model (argo.models.ranker.load_adapter_weights).
    A score model without a ranker (the fakes in tests) is left as it is."""
    ranker = getattr(model, "ranker", None)
    if ranker is None:
        return
    if str(getattr(ranker, "adapter_path", "")) == str(adapter):
        return
    ranker.load_adapter_weights(adapter)
    model.adapter_path = str(adapter)
