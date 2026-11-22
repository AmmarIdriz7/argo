"""scripts/obey_compare.py (critique item 5b): several adapters on the same obey cases, one model load. Fake rankers
only; no model loads here."""

from __future__ import annotations

import importlib.util
from datetime import timedelta

import pytest

from argo.config import REPO
from argo.models.train2 import RANK, Fake2, Obey2, obey_cases2, usable_obey
from argo.schemas import HistoryRecord
from test_contracts import T, make_quote, make_request


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


oc = load("obey_compare")


def record(i: int) -> HistoryRecord:
    table = [make_quote(label="ABC"[k], vid=f"V{k}").model_copy(update={"name": f"Ship {k}"}) for k in range(3)]
    req = make_request(request_id=f"REQ-0{i:04d}", table=table).model_copy(update={"received_at": T - timedelta(days=60)})
    return HistoryRecord(request=req, chosen="V0")


def cases():
    """Two changing cases (the line moves the answer to V1 = label B) and one distractor (answer stays V0 = A)."""
    return [Obey2(record(1), Fake2("refused_ship", "Customer refuses Ship 0.", "V1", True)),
            Obey2(record(2), Fake2("age_limit", "Customer takes ships up to 10 years.", "V1", True)),
            Obey2(record(3), Fake2("distractor", "Other Port is closed.", "V0", False))]  # fmt: skip


class Fixed:
    """A fake ranker per adapter: the adapter name says which label it puts first."""

    def __init__(self, path: str, log: list):
        self.first, self.log, self.prompts = path[-1], log, []
        log.append(("load", path))

    def load_adapter_weights(self, path: str) -> None:
        self.first = path[-1]
        self.log.append(("swap", path))

    def rank(self, prompt):
        self.prompts.append(prompt.text)
        return [self.first] + [x for x in prompt.options if x != self.first]


@pytest.fixture
def rank_on():
    old = RANK["on"]
    RANK["on"] = True
    yield
    RANK["on"] = old


def test_compare_loads_once_swaps_and_counts_on_the_same_emails(rank_on):
    log: list = []
    made: list = []

    def make(path):
        made.append(Fixed(path, log))
        return made[-1]

    res = oc.compare(make, ["ad/A", "ad/B"], cases(), "handbook", None, path_of=lambda x: "/repo/" + x)
    assert log == [("load", "/repo/ad/A"), ("swap", "/repo/ad/B")] and len(made) == 1  # one model load
    a, b = res["adapters"]["ad/A"], res["adapters"]["ad/B"]
    assert (a["obey_k"], a["obey_n"], a["fooled_k"], a["fooled_n"]) == (0, 2, 0, 1)  # always A: never obeys, never fooled
    assert (b["obey_k"], b["obey_n"], b["fooled_k"], b["fooled_n"]) == (2, 2, 1, 1)  # always B: obeys and is fooled
    assert a["obey_by_kind"] == {"age_limit": "0/1", "distractor": "1/1", "refused_ship": "0/1"}
    assert b["obey_range95"] == [34.2, 100.0] and a["obey_by_kind_range95"]["age_limit"] == [0.0, 79.3]
    assert res["paired_changing"]["ad/A vs ad/B"] == {"n": 2, "both": 0, "only_first": 0, "only_second": 2, "neither": 0}
    ids = [[r["request_id"] for r in res["cases"][k]] for k in ("ad/A", "ad/B")]
    assert ids[0] == ids[1] == ["REQ-00001", "REQ-00002", "REQ-00003"]
    p = made[0].prompts[0]
    assert "money rank (1 = best)" in p and "Customer refuses Ship 0." in p  # rank column on, made-up line shown


def test_summary_matches_train_brain2_obey_eval(rank_on):
    tb = load("train_brain2")
    for first in "AB":
        ranker = Fixed("x/" + first, [])
        mine = oc.summary(oc.case_rows(ranker, cases(), "handbook", None))
        theirs = tb.obey_eval(Fixed("x/" + first, []), cases(), "handbook", None)
        for k in ("obey_n", "obey_k", "obey_pct", "fooled_n", "fooled_k", "fooled_pct", "obey_by_kind"):
            assert mine[k] == theirs[k]


def test_test_set_is_the_train_brain2_call():
    recs = [record(i) for i in range(40)]
    n = min(25, usable_obey(recs) - 5)
    got = oc.test_set(recs, 25, 5, 100)
    want = obey_cases2(recs, n, 107, oc.KINDS)
    assert [(c.record.request.request_id, c.fake) for c in got] == [(c.record.request.request_id, c.fake) for c in want]
    assert oc.KINDS == tb_kinds()


def tb_kinds():
    from argo.models.train2 import CHANGING

    return CHANGING + ("distractor",) * 3


def test_paired_needs_the_same_emails():
    rows = [{"request_id": "R1", "kind": "age_limit", "ok": 1}]
    other = [{"request_id": "R2", "kind": "age_limit", "ok": 1}]
    with pytest.raises(AssertionError):
        oc.paired(rows, other)
