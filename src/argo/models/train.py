"""Training data for the brain (docs/NIGHT_RUN.md B4.5, B4.6).

One training example is the test-time prompt (argo.models.prompt.build_prompt) and the right label as the
assistant answer ("Answer: A"), so the token the adapter learns is the token MlxRanker reads.

Behind the wall: the inputs are public types only. History records carry the operator's final choice
(`HistoryRecord.chosen`), and stream training uses the final choice from the operator's feedback
(`Feedback.correct`). Both are "the person's final answer", which Paul allows as the training target.

Also here:
* the notebook block for the notebook adapter (B4.6): handbook, lexicon and news as of each email's date, filed by
  the keyword librarian and rendered with argo.context.notebook, at most a few lines (lead: about 5);
* made-up notebook lines that change the answer (B4.6 fix and the obey test). They name random ports, customers
  and ships, never the real future rules;
* length filter: mlx-lm truncates long sequences from the right, which would cut off the answer, so examples above
  the limit are dropped here and counted instead.
"""

from __future__ import annotations

import json
import random
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from argo.context.librarian import from_document, from_news
from argo.context.notebook import Notebook
from argo.models.prompt import build_prompt
from argo.models.ranker import NO_SHIP_LABEL, training_example
from argo.schemas import NO_SHIP, Document, HistoryRecord, NewsItem, Request

NOTEBOOK_LINES = 5  # lead decision: keep LoRA prompts <= 1024 tokens


# ---------------------------------------------------------------------------- labels and examples


def target_label(request: Request, chosen: str) -> str | None:
    """The table label of the final choice, N for no ship, None when it cannot be a training target
    (automatic email, or the chosen ship is not in the table)."""
    if request.automatic:
        return None
    if chosen == NO_SHIP:
        return NO_SHIP_LABEL
    for q in request.table:
        if q.vessel_id == chosen:
            return q.label
    return None


@dataclass(frozen=True)
class Example:
    request_id: str
    label: str
    text: str  # the user message (prompt text)
    kind: str = "real"  # "real", "replay", or the made-up line kind

    def chat(self) -> dict:
        return training_example(self.text, self.label)


def make_example(request: Request, chosen: str, handbook: str, notebook: Sequence[str] = (),
                 kind: str = "real", rank_column: bool = False) -> Example | None:  # fmt: skip
    """rank_column: the test-time prompt has the money rank column (configs brain.prompt_rank)."""
    label = target_label(request, chosen)
    if label is None:
        return None
    text = build_prompt(request, handbook, notebook, rank_column=rank_column).text
    return Example(request.request_id, label, text, kind)


def history_examples(records: Iterable[HistoryRecord], handbook: str,
                     notebook_for: Callable[[Request], Sequence[str]] | None = None,
                     rank_column: bool = False) -> list[Example]:  # fmt: skip
    """One example per history email with a feasible ship. `notebook_for(request)` gives its notebook lines."""
    out = []
    for r in records:
        lines = notebook_for(r.request) if notebook_for else ()
        ex = make_example(r.request, r.chosen, handbook, lines, rank_column=rank_column)
        if ex is not None:
            out.append(ex)
    return out


# ---------------------------------------------------------------------------- notebook block (B4.6)


class NotebookAt:
    """The notebook as of an email's time, exactly as V3/V4a build it at test time
    (argo.models.system_notebook.NotebookKeeper: keyword librarian, handbook text skipped, at most `limit` lines,
    each cut to the keeper's line length): documents and news with available_at <= received_at.

    Rebuilt from scratch per call, so the order of calls does not matter (cheap: ~100 items).
    """

    def __init__(self, documents: Sequence[Document], news: Sequence[NewsItem], handbook: str = "",
                 limit: int = NOTEBOOK_LINES, known=(), note_rule: bool | None = None):  # fmt: skip
        """known: the names of the old emails (argo.models.system_notebook.names_of), for the note rule.
        note_rule: None takes the switch NOTE_RULE of system_notebook, as the stream systems do."""
        items = [from_document(d) for d in documents] + [from_news(n) for n in news]
        self.items = sorted(items, key=lambda i: (i.at, i.source))
        self.handbook = handbook
        self.limit = limit
        self.known = set(known)
        self.note_rule = note_rule

    def keeper(self, request: Request):
        from argo.models.system_notebook import NotebookKeeper

        k = NotebookKeeper(handbook=self.handbook, lines=self.limit, note_rule=self.note_rule, known=self.known)
        k.file([i for i in self.items if i.at <= request.received_at])
        return k

    def notebook(self, request: Request) -> Notebook:
        return self.keeper(request).notebook

    def lines(self, request: Request) -> list[str]:
        return self.keeper(request).prompt_lines(request)


# ---------------------------------------------------------------------------- made-up notebook lines


FAKE_KINDS = ("closed_load", "closed_discharge", "blocked_customer", "refused_ship", "distractor")
EXTRA_KINDS = ("reopened",)  # not in the default mix; scripts/train_v2.py --distractors adds it


@dataclass(frozen=True)
class FakeLine:
    kind: str
    line: str
    label: str  # the answer once the line holds
    changes: bool  # True when the line changes the original answer


def _port(request: Request, code: str) -> str:
    return f"{request.port_names.get(code, code)} ({code})"


def fake_line(request: Request, label: str, kind: str, rng: random.Random, others: dict[str, list[str]]) -> FakeLine:
    """A made-up notebook line for this request and the answer it implies.

    others: {"ports": [...], "customers": [...], "ships": [...]} of OTHER requests, for distractors.
    """
    c = request.cargo
    if kind == "closed_load":
        return FakeLine(kind, f"[fact] Port {_port(request, c.load_port)} is closed to all cargo operations until "
                              "further notice.", NO_SHIP_LABEL, label != NO_SHIP_LABEL)  # fmt: skip
    if kind == "closed_discharge":
        p = rng.choice(c.discharge_ports)
        return FakeLine(kind, f"[fact] Port {_port(request, p)} is closed after a strike. No calls until further "
                              "notice.", NO_SHIP_LABEL, label != NO_SHIP_LABEL)  # fmt: skip
    if kind == "blocked_customer":
        return FakeLine(kind, f"[rule] Memo: we do not offer any ship to {request.customer} until further notice.",
                        NO_SHIP_LABEL, label != NO_SHIP_LABEL)  # fmt: skip
    if kind == "refused_ship":
        if label == NO_SHIP_LABEL:
            q = rng.choice(request.table)
        else:
            q = next(x for x in request.table if x.label == label)
        rest = [x.label for x in request.table if x.label != q.label]
        new = label if q.label != label else (rest[0] if rest else NO_SHIP_LABEL)
        return FakeLine(kind, f"[rule] {request.customer} does not accept the ship {q.name}.", new, new != label)
    if kind == "reopened":  # about this email's own port, but harmless: the answer stays
        p = rng.choice([c.load_port, *c.discharge_ports])
        return FakeLine(kind, f"[fact] Port {_port(request, p)} has reopened and works normally again.", label, False)
    if kind == "distractor":
        what = rng.choice(["port", "customer", "ship"])
        if what == "port" and others.get("ports"):
            return FakeLine(kind, f"[fact] Port {rng.choice(others['ports'])} is closed to all cargo operations until "
                                  "further notice.", label, False)  # fmt: skip
        if what == "customer" and others.get("customers"):
            return FakeLine(kind, f"[rule] Memo: we do not offer any ship to {rng.choice(others['customers'])} until "
                                  "further notice.", label, False)  # fmt: skip
        ship = rng.choice(others.get("ships") or ["Nordic Star"])
        cust = rng.choice(others.get("customers") or ["Baltic Feed"])
        return FakeLine(kind, f"[rule] {cust} does not accept the ship {ship}.", label, False)
    raise ValueError(f"unknown fake kind {kind!r}")


def is_excluded(request: Request, exclude: Sequence[str]) -> bool:
    """True when the request touches a name on the exclude list (the real future rules), so no made-up line is
    written about it."""
    words = [request.customer, request.cargo.load_port, *request.cargo.discharge_ports,
             *request.port_names.values(), *(q.name for q in request.table)]  # fmt: skip
    low = " ".join(words).lower()
    return any(x.lower() in low for x in exclude)


def pools(requests: Iterable[Request], exclude: Sequence[str] = ()) -> dict[str, list[str]]:
    ports, customers, ships = set(), set(), set()
    for r in requests:
        for code in [r.cargo.load_port, *r.cargo.discharge_ports]:
            ports.add(_port(r, code))
        customers.add(r.customer)
        ships.update(q.name for q in r.table)

    def keep(xs):
        return sorted(x for x in xs if not any(e.lower() in x.lower() for e in exclude))

    return {"ports": keep(ports), "customers": keep(customers), "ships": keep(ships)}


def augmented_examples(records: Sequence[HistoryRecord], handbook: str, notebook_for: Callable[[Request], Sequence[str]],
                       n: int, seed: int, exclude: Sequence[str] = (),
                       kinds: Sequence[str] = FAKE_KINDS) -> list[Example]:  # fmt: skip
    """n examples with one made-up line added to the real notebook block, label changed where the line says so.
    The made-up line is put first, so the 5-line cap never cuts it."""
    rng = random.Random(seed)
    usable = [r for r in records if target_label(r.request, r.chosen) is not None and not is_excluded(r.request, exclude)]
    if not usable:
        return []
    out = []
    for i in range(n):
        r = rng.choice(usable)
        label = target_label(r.request, r.chosen)
        kind = kinds[i % len(kinds)]
        others = pools([x.request for x in rng.sample(usable, min(30, len(usable))) if x is not r], exclude)
        fl = fake_line(r.request, label, kind, rng, others)
        lines = [fl.line, *list(notebook_for(r.request))[: NOTEBOOK_LINES - 1]]
        text = build_prompt(r.request, handbook, lines).text
        out.append(Example(r.request.request_id, fl.label, text, f"fake:{kind}"))
    return out


# ---------------------------------------------------------------------------- length and files


def n_tokens(example: Example, tokenizer) -> int:
    """Tokens of the whole chat (prompt and answer), as mlx-lm's ChatDataset counts them."""
    text = tokenizer.apply_chat_template(example.chat()["messages"], tokenize=False)
    return len(tokenizer.encode(text))


def drop_long(examples: Sequence[Example], tokenizer, max_len: int) -> tuple[list[Example], int, int]:
    """(kept, dropped, longest). Dropped examples would lose their answer to mlx-lm's right truncation."""
    kept, longest = [], 0
    for ex in examples:
        n = n_tokens(ex, tokenizer)
        longest = max(longest, n)
        if n <= max_len:
            kept.append(ex)
    return kept, len(examples) - len(kept), longest


def write_jsonl(path: Path, examples: Iterable[Example]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w") as f:
        for ex in examples:
            f.write(json.dumps(ex.chat()) + "\n")
            n += 1
    return n


def write_data_dir(data_dir: Path, train: Sequence[Example], valid: Sequence[Example] = ()) -> dict:
    """mlx-lm local dataset: train.jsonl (and valid.jsonl when given). Returns counts and label shares."""
    data_dir = Path(data_dir)
    n_train = write_jsonl(data_dir / "train.jsonl", train)
    if valid:
        write_jsonl(data_dir / "valid.jsonl", valid)
    elif (data_dir / "valid.jsonl").exists():
        (data_dir / "valid.jsonl").unlink()
    labels: dict[str, int] = {}
    for ex in train:
        labels[ex.label] = labels.get(ex.label, 0) + 1
    return {"train": n_train, "valid": len(valid), "labels": dict(sorted(labels.items()))}


# ---------------------------------------------------------------------------- obey cases (B4.6)


OBEY_KINDS = ("closed_load", "blocked_customer", "refused_ship")


@dataclass(frozen=True)
class ObeyCase:
    record: HistoryRecord
    label: str  # the answer without the made-up line
    fake: FakeLine

    def follows(self, top: str) -> bool:
        """A refused ship only has to be left; a closed port or a blocked customer means N."""
        if self.fake.kind == "refused_ship":
            return top != self.label
        return top == self.fake.label


def obey_cases(records: Sequence[HistoryRecord], n: int, seed: int, exclude: Sequence[str] = (),
               skip_ids: set[str] = frozenset()) -> list[ObeyCase]:  # fmt: skip
    """n emails whose final answer is a ship, each with one made-up line that changes the answer (kinds in turn)."""
    usable = [r for r in records if not r.request.automatic and target_label(r.request, r.chosen) not in (None, NO_SHIP_LABEL)
              and not is_excluded(r.request, exclude) and r.request.request_id not in skip_ids]  # fmt: skip
    rng = random.Random(seed)
    picked = rng.sample(usable, min(n, len(usable)))
    others = pools([r.request for r in records], exclude)
    out = []
    for i, r in enumerate(picked):
        label = target_label(r.request, r.chosen)
        out.append(ObeyCase(r, label, fake_line(r.request, label, OBEY_KINDS[i % len(OBEY_KINDS)], rng, others)))
    return out


def obey_prompt(case: ObeyCase, handbook: str, real_lines: Sequence[str]):
    """The made-up line first, then the real notebook lines up to the cap."""
    return build_prompt(case.record.request, handbook, [case.fake.line, *list(real_lines)[: NOTEBOOK_LINES - 1]])
