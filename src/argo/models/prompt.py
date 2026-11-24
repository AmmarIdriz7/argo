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
# Layout switches, both off by default so every old run builds the same prompt (docs/plans/night-23nov.md, fix 4).
# Set from configs `brain.prompt_layout` (argo.eval.systems) and by scripts/train_brain2.py --notebook-last / --age.
#   notebook_last: the notebook block comes after the ship table, right before the answer line
#   age:           the table gets an "age" column (year of the email minus the build year)
LAYOUT = {"notebook_last": False, "age": False}


def set_layout(notebook_last: bool = False, age: bool = False) -> None:
    LAYOUT.update(notebook_last=bool(notebook_last), age=bool(age))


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


def money_ranks(request: Request) -> dict[str, int]:
    """Calculator rank of each row by money (1 = best): result after hire, higher is better, when a freight is
    stated, else break-even freight, lower is better. Ties share a rank. Public: the money column is in the table."""
    freight = request.cargo.freight_usd_t is not None
    vals = {q.vessel_id: q.money for q in request.table}
    better = (lambda a, b: a > b) if freight else (lambda a, b: a < b)
    return {v: 1 + sum(better(o, m) for o in vals.values()) for v, m in vals.items()}


def table_lines(request: Request, sorted_rows: bool = True, rank_column: bool = False) -> list[str]:
    """sorted_rows=False: the rows are in random order (shuffled training, plan brain-reads-numbers), so the header
    must not say "best money first". rank_column=True adds the calculator's money rank (1 = best) to each row."""
    freight = request.cargo.freight_usd_t is not None
    ranks = money_ranks(request) if rank_column else {}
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
    age = LAYOUT["age"]
    if age:
        lines[1] = HEADER.replace("built | ", "built | age | ")
    if rank_column:
        lines[1] += " | money rank (1 = best)"
    for q in request.table:
        lines.append(
            " | ".join(
                [
                    q.label,
                    q.name,
                    q.size_class,
                    str(q.build_year),
                    *([str(request.received_at.year - q.build_year)] if age else []),
                    "yes" if q.scrubber else "no",
                    request.port_names.get(q.open_port, q.open_port),
                    f"{q.ballast_nm:.0f}",
                    f"{q.margin_days:.1f}",
                    f"{q.voyage_days:.0f}",
                    _money(q.money, freight),
                    *([str(ranks[q.vessel_id])] if rank_column else []),
                ]
            )
        )
    lines.append(f"{NO_SHIP_LABEL} | no ship (decline)")
    return lines


def build_prompt(request: Request, handbook: str, notebook: Sequence[str] = (), sorted_rows: bool = True,
                 rank_column: bool = False) -> Prompt:  # fmt: skip
    """The prompt text and its options: table label -> vessel id, plus N -> NO_SHIP."""
    if request.automatic:
        raise ValueError(f"{request.request_id}: no ship can do it; the harness answers NO_SHIP without a model")
    labels = [q.label for q in request.table]
    if labels != list(OPTION_LABELS[: len(labels)]):
        raise ValueError(f"{request.request_id}: table labels {labels} are not A, B, ... in order")
    e = request.email
    parts = [TASK, "", "Handbook:", handbook.strip()]
    block = ["", "Notebook:", *(f"- {line.strip()}" for line in notebook)] if notebook else []
    last = LAYOUT["notebook_last"]
    parts += [
        *([] if last else block),
        "",
        f"Email from {e.sender}, {request.received_at:%Y-%m-%d}",
        f"Subject: {e.subject}",
        e.body.strip(),
        "",
        "Cargo: " + cargo_line(request),
        "",
        *table_lines(request, sorted_rows, rank_column),
        *(block if last else []),
        "",
        ANSWER,
    ]
    options = {q.label: q.vessel_id for q in request.table} | {NO_SHIP_LABEL: NO_SHIP}
    return Prompt(text="\n".join(parts), options=options)


def ranking_from_labels(order: Sequence[str], prompt: Prompt) -> list[str]:
    """Ranked labels to ranked choices (vessel ids or NO_SHIP)."""
    return [prompt.options[label] for label in order]
