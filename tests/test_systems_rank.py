"""configs brain.prompt_rank: every model system shows the money rank column when the flag is on, and only then.
Also the retrain examples (V4b stream + replay, V4c stream + replay + move) use the same prompt shape. Fake rankers
and trainers only; no model is loaded."""

from __future__ import annotations

from datetime import timedelta

import pytest

from argo.eval.systems import make_system, prompt_rank, work_subdir
from argo.models.prompt import money_ranks
from argo.schemas import Document, Feedback, HistoryRecord
from test_contracts import T, make_cargo, make_quote, make_request
from test_system_notebook import HANDBOOK, rades_request

RANK = "money rank (1 = best)"
MODEL_SYSTEMS = ("V1", "V2", "V3", "V4a", "V4b-replay", "V4b-no-replay", "V4c", "V4c-move", "V3-filter", "V4a-filter")


class FakeRanker:
    name = "fake"

    def __init__(self):
        self.prompts = []

    def rank(self, prompt):
        self.prompts.append(prompt.text)
        return list(prompt.options)


def cfg(on: bool | None) -> dict:
    brain = {"retrain_every_weeks": 1} | ({} if on is None else {"prompt_rank": on})
    return {"seeds": {"global": 1, "replay": 2}, "brain": brain}


def history(n=4):
    return [HistoryRecord(request=rades_request(f"REQ-0{i:04d}", at=T - timedelta(days=60)), chosen="AB-07")
            for i in range(n)]  # fmt: skip


def started(name: str, on: bool | None):
    s = make_system(name, None, cfg(on), ranker=FakeRanker())
    hb = Document(doc_id="DOC-001", available_at=T - timedelta(days=200), kind="handbook",
                  title="Argo Bulk chartering handbook v1", text="How we choose a ship. Quote the best one.")  # fmt: skip
    s.start(HANDBOOK, history(), [hb], [])
    return s


def test_flag_default_is_off():
    assert prompt_rank({}) is False and prompt_rank(cfg(None)) is False and prompt_rank(cfg(True)) is True
    assert work_subdir(cfg(None)) == "" and work_subdir({"brain": {"work_subdir": "ext-1-r"}}) == "ext-1-r"


@pytest.mark.parametrize("name", MODEL_SYSTEMS)
@pytest.mark.parametrize("on", [None, False, True])
def test_decide_prompt_has_the_rank_column_only_when_on(name, on):
    s = started(name, on)
    s.decide(rades_request())
    text = s.ranker.prompts[-1]
    assert (RANK in text) is bool(on)
    if on:  # row A has the best money -> rank 1, row B -> rank 2
        rows = [line for line in text.splitlines() if line.startswith(("A |", "B |"))]
        assert [r.rsplit(" | ", 1)[1] for r in rows] == ["1", "2"]


@pytest.mark.parametrize("name", ["V4b-replay", "V4b-no-replay", "V4c", "V4c-move"])
@pytest.mark.parametrize("on", [False, True])
def test_retrain_examples_have_the_test_time_shape(name, on):
    s = started(name, on)
    assert s.history_pool and all((RANK in e.text) is on for e in s.history_pool)  # replay examples
    r = rades_request("REQ-09999")
    s.decide(r)
    s.learn(r, Feedback(request_id=r.request_id, accepted=False, correct="AB-09", message="No. Take Vasa Trader."))
    assert s.pending and all((RANK in e.text) is on for e in s.pending)  # stream examples
    if name.startswith("V4c"):
        assert s.pending[0].text == s.ranker.prompts[-1]  # the training text is exactly the decide prompt
        ex = s.example(r, "AB-07", [])  # move examples (prompt without the moved entry)
        assert (RANK in ex.text) is on


def test_filter_relabels_and_ranks_the_kept_rows():
    """V4a-filter: a 'no scrubber' rule removes row A; the kept rows are relabelled and ranked again from 1."""
    s = started("V4a-filter", True)
    q = [make_quote("A", "AB-01", 300_000.0),
         make_quote("B", "AB-02", 200_000.0).model_copy(update={"scrubber": False, "name": "Young Star"}),
         make_quote("C", "AB-03", 100_000.0).model_copy(update={"scrubber": False, "name": "Old Duke"})]  # fmt: skip

    def req(rid):
        return make_request(request_id=rid, customer="Zeta Grain", cargo=make_cargo(discharge_ports=["TNRAD"]),
                            table=q)  # fmt: skip

    first = req("REQ-09000")
    s.decide(first)
    s.learn(first, Feedback(request_id=first.request_id, accepted=False, correct="AB-02",
                            message="Zeta Grain does not accept scrubber ships. Take Young Star."))  # fmt: skip
    r = req("REQ-09001")
    d = s.decide(r)
    assert d.ranking[0] == "AB-02" and d.ranking[-1] == "AB-01"
    rows = [line for line in s.ranker.prompts[-1].splitlines() if line[:3] in ("A |", "B |", "C |")]
    assert [(x.split(" | ")[0], x.split(" | ")[1], x.rsplit(" | ", 1)[1]) for x in rows] == [
        ("A", "Young Star", "1"), ("B", "Old Duke", "2")]  # fmt: skip
    assert money_ranks(r) == {"AB-01": 1, "AB-02": 2, "AB-03": 3}


def test_ext_r_configs_point_to_the_brain2_adapters():
    from argo.config import REPO, load_config
    from argo.models.system_notebook import notebook_adapter

    for name, world in (("ext_r.yaml", "ext-1"), ("seed2_r.yaml", "ext-seed2")):
        c = load_config(REPO / "configs" / name)
        assert c["brain"]["prompt_rank"] is True and c["data"]["dir"] == f"data/worlds/{world}"
        assert c["brain"]["v2_adapter"] == "runs/brain2/try5/best"
        assert c["brain"]["notebook_adapter"] == "runs/brain2/try4/best"
        raw = c["brain"]["notebook_adapter"]
        path, _ = notebook_adapter(c, REPO)
        assert path in (None, str(REPO / raw))  # relative to this worktree (None when the adapter is not here)
