"""Build the model prompt for one email from the public view only (docs/NIGHT_RUN.md B4.1).

Behind the wall: this module gets a `Request` (email, parsed cargo, the calculator table), the handbook text and
optional notebook lines. It never sees ground truth.

Layout, best kept short (the 3B tokenizer counts about 600 to 900 tokens; LoRA prompts must stay <= 1024):

    task line
    Handbook: ...
    Notebook: ... (only when there are entries)
    Email: sender, subject, body
    Cargo: the email read correctly
    Ships: one line per table row, labels A..H, best money first, then "N | no ship"
    answer line

The table labels are the ranker's labels (argo.models.ranker: A..H, N). The ranker reads the next-token score of
each label after "Answer:", so the prompt only has to show the labels.
"""

from __future__ import annotations

from collections.abc import Sequence

from argo.models.ranker import NO_SHIP_LABEL, OPTION_LABELS
from argo.schemas import NO_SHIP, Prompt, Request

TASK = f"You are the chartering assistant of Argo Bulk. Choose the ship to offer for this email, or {NO_SHIP_LABEL} for no ship."
ANSWER = "Reply with one letter."
HEADER = "label | ship | size | built | scrubber | open at | ballast nm | days spare | voyage days | money"


def _money(value: float, freight: bool) -> str:
    """Result after hire in thousand USD (freight stated), else break-even freight in USD per tonne."""
    return f"{value / 1000:.0f}k" if freight else f"{value:.2f}"


def cargo_line(request: Request) -> str:
    c, names = request.cargo, request.port_names

    def port(code: str) -> str:
        return f"{names.get(code, code)} ({code})"

    if c.freight_usd_t is None:
        freight = "owners to offer"
    else:
        freight = f"USD {c.freight_usd_t:.2f}/t ({c.freight_type})"
    return (
        f"Customer {request.customer}. {c.quantity_t:,} t {c.commodity}, load {port(c.load_port)}, "
        f"discharge {', '.join(port(p) for p in c.discharge_ports)}, laycan {c.laycan_start} to {c.laycan_end}, "
        f"freight {freight}."
    )


def table_lines(request: Request, sorted_rows: bool = True) -> list[str]:
    """sorted_rows=False: the rows are in random order (shuffled training, plan brain-reads-numbers), so the header
    must not say "best money first"."""
    freight = request.cargo.freight_usd_t is not None
    if sorted_rows:
        if freight:
            basis = "money = result after hire, thousand USD, highest first"
        else:
            basis = "money = break-even freight incl. hire, USD/t, lowest first"
        lines = [f"Ships that can do it, best money first ({basis}):", HEADER]
    else:
        if freight:
            basis = "money = result after hire, thousand USD, higher is better"
        else:
            basis = "money = break-even freight incl. hire, USD/t, lower is better"
        lines = [f"Ships that can do it, in random order ({basis}):", HEADER]
    for q in request.table:
        lines.append(
            " | ".join(
                [
                    q.label,
                    q.name,
                    q.size_class,
                    str(q.build_year),
                    "yes" if q.scrubber else "no",
                    request.port_names.get(q.open_port, q.open_port),
                    f"{q.ballast_nm:.0f}",
                    f"{q.margin_days:.1f}",
                    f"{q.voyage_days:.0f}",
                    _money(q.money, freight),
                ]
            )
        )
    lines.append(f"{NO_SHIP_LABEL} | no ship (decline)")
    return lines


def build_prompt(request: Request, handbook: str, notebook: Sequence[str] = (), sorted_rows: bool = True) -> Prompt:
    """The prompt text and its options: table label -> vessel id, plus N -> NO_SHIP."""
    if request.automatic:
        raise ValueError(f"{request.request_id}: no ship can do it; the harness answers NO_SHIP without a model")
    labels = [q.label for q in request.table]
    if labels != list(OPTION_LABELS[: len(labels)]):
        raise ValueError(f"{request.request_id}: table labels {labels} are not A, B, ... in order")
    e = request.email
    parts = [TASK, "", "Handbook:", handbook.strip()]
    if notebook:
        parts += ["", "Notebook:", *(f"- {line.strip()}" for line in notebook)]
    parts += [
        "",
        f"Email from {e.sender}, {request.received_at:%Y-%m-%d}",
        f"Subject: {e.subject}",
        e.body.strip(),
        "",
        "Cargo: " + cargo_line(request),
        "",
        *table_lines(request, sorted_rows),
        "",
        ANSWER,
    ]
    options = {q.label: q.vessel_id for q in request.table} | {NO_SHIP_LABEL: NO_SHIP}
    return Prompt(text="\n".join(parts), options=options)


def ranking_from_labels(order: Sequence[str], prompt: Prompt) -> list[str]:
    """Ranked labels to ranked choices (vessel ids or NO_SHIP)."""
    return [prompt.options[label] for label in order]
