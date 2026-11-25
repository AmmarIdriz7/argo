"""Delta score and safe score (docs/plans/delta-plan.md, "Two new numbers"). Eval side only: it uses the answer key.

The calculator (system B3) takes the first row of the ship table, or "no ship" when the table is empty.
The **delta** is every email where that answer is wrong. Only there can learning show.

- delta score: right answers on the delta emails. The calculator gets 0 by definition.
- safe score: right answers on the other emails. The calculator gets 100 by definition.

A version that wins delta emails by breaking safe emails is not better, so we always show both.
Every decision row of a run log has the table it showed ("table"), so the calculator's answer comes from the row.
"""

from __future__ import annotations

from argo.eval.metrics import TOO_FEW, Key, bootstrap_range, paired_bootstrap, pct
from argo.schemas import NO_SHIP


def calculator_choice(row: dict) -> str:
    """What the calculator answers for this decision row: the first table row, or no ship."""
    table = row.get("table") or []
    return table[0] if table else NO_SHIP


def in_delta(row: dict, key: dict[str, Key]) -> bool:
    """Is the calculator wrong on this email?"""
    return calculator_choice(row) != key[row["request_id"]].correct


def part(rows: list[dict], key: dict[str, Key], seed: int = 1) -> dict:
    """Right answers on these rows: n, right, percent, 95% bootstrap range, and the 'too few' mark."""
    hits = [r["choice"] == key[r["request_id"]].correct for r in rows]
    n, right = len(hits), sum(hits)
    return {"n": n, "right": right, "pct": pct(right, n), "range": bootstrap_range(hits, seed), "too_few": n < TOO_FEW}


def delta_safe(rows: list[dict], key: dict[str, Key], seed: int = 1) -> dict:
    """The delta score and the safe score of one group of decision rows (one split of one run)."""
    delta = [r for r in rows if in_delta(r, key)]
    safe = [r for r in rows if not in_delta(r, key)]
    return {"all": part(rows, key, seed), "delta": part(delta, key, seed), "safe": part(safe, key, seed)}


def paired(rows_a: list[dict], rows_b: list[dict], key: dict[str, Key], seed: int = 1) -> dict:
    """Run A minus run B in points, on the delta and on the safe emails both answered (paired bootstrap)."""
    da = [r for r in rows_a if in_delta(r, key)]
    db = [r for r in rows_b if in_delta(r, key)]
    sa = [r for r in rows_a if not in_delta(r, key)]
    sb = [r for r in rows_b if not in_delta(r, key)]
    return {"delta": paired_bootstrap(da, db, key, seed), "safe": paired_bootstrap(sa, sb, key, seed)}
