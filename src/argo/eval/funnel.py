"""The funnel: where a delta email is lost on its way to a right answer. Eval side only (it uses the answer key).

It answers three questions of the team with numbers (27 Nov), and the professor's F4, F5 and F10:

    Could Argo know?      The rule was written down (news, memo, handbook), or the operator had shown it on an
                          earlier email of the same kind (history or stream). "Earlier" counts every email whose
                          right answer the rule decided: the operator's choice is public, with or without a reason.
    Does the table have the numbers?  Of those: the ship table holds what the rule needs. The one rule where it
                          does not is the EU carbon cost: the memo gives the formula, but the fuel a ship burns is
                          not in the table, so nobody can work out the cost per ship from public data
                          (`needs_number`, given by the caller from the answer key).
    Is it in the notebook? The notebook, as it was at that moment, holds notes with which plain code gets the
                          right answer (argo.models.system_filter.find_filters, with the ballast limit, read with
                          whole ship names or the old one-word names).
    Did it reach the decision?  The same, with only the notes that were in the prompt or applied by code.
    Was the answer right?

A stage counts an email only if the stage before did, so the numbers go down and the gaps say where the loss
is: could know -> has the numbers is the public data; has the numbers -> in the notebook is the notebook writer;
in the notebook -> reached is retrieval; reached -> right is the model. For the safe emails (the calculator is right) the same code says how many notes would break the
answer: a harmful note in the notebook, a harmful note that reached the decision, a wrong answer.

The notebook is rebuilt from the run log (the "notebook" lines before each decision). A run with hand notes logs
no dates of end and no scope, so its notes file is read (`notes`).
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from argo.context.notebook import Entry
from argo.context.rule_learner import FAMILIES, families_for
from argo.eval.delta import in_delta
from argo.models.system_filter import find_filters
from argo.schemas import NO_SHIP, Request

WRITTEN = {"closed_port": "news", "blocked_customer": "memo", "ets": "memo", "age_limit": "handbook"}
"""Kinds of delta whose rule is written in a public text. The others show only in the operator's choices."""
LINE_CHARS = 240  # argo.models.system_notebook.LINE_CHARS: a longer notebook line is cut in the prompt
READERS = ({"ballast": True, "full_ship_names": True}, {"ballast": True, "full_ship_names": False})


def code_answer(entries: list[Entry], request: Request, **options) -> str:
    """What plain code answers with these notes: the first row the filters leave, or no ship."""
    f = find_filters(entries, request, **options)
    kept = [q for q in request.table if q.vessel_id not in f.removed]
    return NO_SHIP if f.no_ship or not kept else kept[0].vessel_id


def code_right(entries: list[Entry], request: Request, correct: str) -> bool:
    return any(code_answer(entries, request, **o) == correct for o in READERS)


def code_breaks(entries: list[Entry], request: Request, correct: str) -> bool:
    """On a safe email: would code with these notes leave the right answer? (Read as the newest system reads.)"""
    return code_answer(entries, request, **READERS[0]) != correct


def replay(rows: list[dict]):
    """Yield (decision row, active entries at that moment, entry ids code applied in that decision)."""
    entries: dict[str, Entry] = {}
    out: list[tuple[dict, list[Entry], set[str]]] = []
    for r in rows:
        kind = r.get("kind")
        if kind == "notebook":
            e = r["entry"]
            if e.get("type") == "filter":  # written right after its decision: which notes code applied
                if out and out[-1][0]["request_id"] == e.get("source"):
                    out[-1][2].update(x["from"] for x in e.get("filters", []))
                continue
            entry = Entry.from_dict({k: e[k] for k in ("id", "type", "text", "source", "created", "status",
                                                       "replaces", "uses")})  # fmt: skip
            if r.get("op") == "retire":
                entry.status = "retired"
            entries[entry.id] = entry
        elif kind == "decision":
            at = datetime.fromisoformat(r["received_at"])
            active = [e for e in entries.values() if e.status == "active" and e.created <= at]
            out.append((r, active, set()))
    return out


def hand_active(notes, request: Request) -> list[Entry]:
    """The notes of a hand-notes file that hold for this email (date and scope)."""
    return [n.entry() for n in notes if n.shown(request)]


def seen_before(course, kind_of, groups: dict[str, list[dict]]) -> dict[str, dict[str, int]]:
    """Per group and request id: how many earlier emails the same kind of rule decided (history train and the
    stream strictly before). kind_of(file id) -> kind or None."""
    hist: Counter = Counter()
    for rid in course.ids("train"):
        k = kind_of(rid)
        if k:
            hist[k] += 1
    stream = [(course.request(rid).received_at, kind_of(rid)) for rid in course.ids("stream")]
    out: dict[str, dict[str, int]] = defaultdict(dict)
    for g, rows in groups.items():
        for r in rows:
            k = kind_of(course.hidden_id(r["request_id"]))
            at = datetime.fromisoformat(r["received_at"])
            out[g][r["request_id"]] = hist[k] + sum(1 for t, kk in stream if kk == k and t < at)
    return out


def funnel(rows: list[dict], course, key, group_rows: dict[str, list[dict]], kind_of, before: dict, notes=None,
           needs_number=None) -> dict:  # fmt: skip
    """The funnel of one run. group_rows: group name -> its decision rows (argo.eval.metrics.rows_of).
    needs_number(file id) -> True when the answer needs a number the public table does not hold (EU carbon cost)."""
    states = {id(r): (active, applied) for r, active, applied in replay(rows)}
    out = {}
    for g, drows in group_rows.items():
        d = Counter()
        kinds: dict[str, Counter] = defaultdict(Counter)
        for r in drows:
            rid = r["request_id"]
            request = course.request(rid)
            correct = key[rid].correct
            active, applied = states.get(id(r), ([], set()))
            if notes is not None:
                active = hand_active(notes, request)
            ids = set(r.get("notebook_ids") or []) | applied
            reached = [e for e in active if e.id in ids]
            right = r["choice"] == correct
            cut = sum(1 for e in active if e.id in set(r.get("notebook_ids") or []) and len(e.line()) > LINE_CHARS)
            d["lines_shown"] += len(r.get("notebook_ids") or [])
            d["lines_cut"] += cut
            if in_delta(r, key):
                kind = kind_of(course.hidden_id(rid)) or "other"
                know = kind in WRITTEN or before[g].get(rid, 0) >= 1
                numbers = know and not (needs_number and needs_number(course.hidden_id(rid)))
                written = numbers and code_right(active, request, correct)
                got = written and code_right(reached, request, correct)
                for name, yes in (("n", True), ("could_know", know), ("has_numbers", numbers),
                                  ("in_notebook", written), ("reached", got),
                                  ("right", right), ("right_through_funnel", got and right),
                                  ("cut_line", cut > 0)):  # fmt: skip
                    d[f"delta_{name}"] += yes
                    kinds[kind][name] += yes
            else:
                for name, yes in (("n", True), ("harm_in_notebook", code_breaks(active, request, correct)),
                                  ("harm_reached", code_breaks(reached, request, correct)), ("wrong", not right)):  # fmt: skip
                    d[f"safe_{name}"] += yes
        out[g] = dict(d) | {"by_kind": {k: dict(v) for k, v in kinds.items()}}
    return out


def knowable(course, key, group_rows: dict[str, list[dict]], kind_of, before: dict, replies: dict[str, str],
             needs_number=None) -> dict:  # fmt: skip
    """Run-independent: per group and kind, how many delta emails had 0, 1 or 2+ earlier emails of their kind, how
    many need a number the public table does not hold, and how many of the operator's replies (calculator run,
    stream) give no reason."""
    out = {}
    for g, drows in group_rows.items():
        kinds: dict[str, Counter] = defaultdict(Counter)
        for r in drows:
            if not in_delta(r, key):
                continue
            rid = r["request_id"]
            kind = kind_of(course.hidden_id(rid)) or "other"
            n = before[g].get(rid, 0)
            c = kinds[kind]
            c["n"] += 1
            c["before_0" if n == 0 else "before_1" if n == 1 else "before_2plus"] += 1
            c["could_not_know"] += kind not in WRITTEN and n == 0
            c["needs_number"] += bool(needs_number and needs_number(course.hidden_id(rid)))
            if rid in replies:
                c["replies"] += 1
                c["reply_no_reason"] += families_for(replies[rid]) == FAMILIES
        out[g] = {k: dict(v) | {"written": WRITTEN.get(k, "only the operator's choices")} for k, v in kinds.items()}
    return out


def notes_for(run_id: str, repo: Path):
    """The hand-notes file of a look-world run id (ext1-hand-a-r-full, ext1-handfilter-a-calc-full), else None."""
    from argo.models.system_hand import load_notes

    parts = run_id.split("-")
    if len(parts) > 2 and parts[1] in ("hand", "handfilter"):
        path = repo / "configs" / "notes" / f"look_claude_{parts[2]}.yaml"
        return load_notes(path) if path.exists() else None
    return None


def splits(course, kind_of) -> dict:
    """Train, dev and test side by side: emails with a ship table, delta emails among them, and the delta by kind.
    The delta of a split = the right answer is not the first row of the table."""
    out = {}
    for name, split in (("history train (training)", "train"), ("history dev (picking the model)", "dev"),
                        ("test weeks (stream)", "stream")):  # fmt: skip
        n = delta = 0
        kinds: Counter = Counter()
        for rid in course.ids(split):
            request = course.request(rid)
            if not request.table:
                continue
            n += 1
            if course.truth(rid).correct != request.table[0].vessel_id:
                delta += 1
                kinds[kind_of(rid) or "other"] += 1
        out[name] = {"n": n, "delta": delta, "by_kind": dict(kinds)}
    return out
