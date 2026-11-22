"""V2-shuffled and V1-shuffled: V2 / V1 with the ship rows in a random order (docs/NIGHT_RUN.md B6 job 9, stretch).

Question: V2 picks the first table line on every non-automatic dev email, so V2 = B3. Does it read the numbers, or
only the position? Here the rows are permuted before they are labelled A..H; everything else is the same request,
the same prompt builder (argo.models.prompt.build_prompt), the same adapter. Each row keeps its own money column.
"N | no ship" stays last. The prompt text is unchanged otherwise, including the header line "best money first"
(the adapter was trained on that text; changing it would test two things at once).

configs `brain.prompt_rank` (default off): with it on, the shuffled rows also carry the calculator's money rank
column (argo.models.prompt.money_ranks), computed per vessel, so each row keeps its true rank wherever it is shown.
This is the shuffle test for the brain2 adapters, which were trained with that column (critique item 5a). With the
flag off (the night configs) the prompt is byte for byte the night one.

The permutation is a pure function of (seed, request_id, vessel ids in table order), so a rerun gives the same order
and an analysis can rebuild which label each ship had (`shown_order`). The harness still logs the original table
order, so "picked the calculator's best" = choice == logged table[0], and "picked label A" = choice == shown_order[0].

Behind the wall: public types only. Run any process that builds the MlxRanker through scripts/guard.py (B1a).
"""

from __future__ import annotations

import random
from collections.abc import Sequence

from argo.models.ranker import OPTION_LABELS
from argo.models.system_v1 import V1System
from argo.models.system_v2 import V2System
from argo.schemas import Decision, Request


def shown_order(request_id: str, vessel_ids: Sequence[str], seed: int) -> list[str]:
    """The vessel ids in the order the shuffled prompt shows them (label A first). Deterministic."""
    order = list(vessel_ids)
    random.Random(f"shuffle:{seed}:{request_id}").shuffle(order)
    return order


def shuffle_table(request: Request, seed: int) -> Request:
    """A copy of the request whose table rows are permuted and relabelled A, B, ... in the new order."""
    if not request.table:
        return request
    by_id = {q.vessel_id: q for q in request.table}
    order = shown_order(request.request_id, [q.vessel_id for q in request.table], seed)
    table = [by_id[vid].model_copy(update={"label": OPTION_LABELS[i]}) for i, vid in enumerate(order)]
    return request.model_copy(update={"table": table})


class _Shuffled:
    """Mixin: decide on the shuffled request. The ranking is in vessel ids, so it needs no mapping back."""

    seed = 0

    def decide(self, request: Request) -> Decision:
        d = super().decide(shuffle_table(request, self.seed))
        return Decision(request_id=request.request_id, system=self.name, ranking=list(d.ranking))


class V2ShuffledSystem(_Shuffled, V2System):
    name = "V2-shuffled"

    def __init__(self, *args, seed: int = 0, rank_column: bool = False, **kw):
        super().__init__(*args, rank_column=rank_column, **kw)
        self.seed = seed


class V1ShuffledSystem(_Shuffled, V1System):
    name = "V1-shuffled"

    def __init__(self, *args, seed: int = 0, rank_column: bool = False, **kw):
        super().__init__(*args, rank_column=rank_column, **kw)
        self.seed = seed
