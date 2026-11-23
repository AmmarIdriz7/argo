"""docs/plans/overnight-3b.md steps 1 to 3: the fair note mix, the stricter checkpoint pick, the checkpoint scan.
No model loads here."""

from __future__ import annotations

import importlib.util
import random

from argo.config import REPO
from argo.models.train2 import (
    DISTRACTOR_TWIN,
    FAIR_MIX,
    NODISTRACT_MIX,
    fake2,
    made_up,
    sentence_counts,
    sentence_of,
)
from argo.schemas import HistoryRecord
from test_contracts import make_quote, make_request


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def record(i: int) -> HistoryRecord:
    """Every made-up kind can change this email: the chosen ship V0 has a scrubber and is 17 years old."""
    table = [make_quote(label="ABC"[k], vid=f"V{k}").model_copy(update={"name": f"Ship {k}"}) for k in range(3)]
    return HistoryRecord(request=make_request(request_id=f"REQ-0{i:04d}", table=table), chosen="V0")


# ---------------------------------------------------------------------------- step 2: fair mix


def test_fair_mix_shares():
    assert len(FAIR_MIX) == 80
    want = {"refused_ship": 16, "age_limit": 12, "no_scrubber": 8, "closed_load": 8, "closed_discharge": 8,
            "blocked_customer": 8, "distractor:port": 5, "distractor:customer": 5, "distractor:ship": 5,
            "distractor:age": 5}  # fmt: skip
    assert {k: FAIR_MIX.count(k) for k in want} == want
    # shares in percent: 20 / 15 / 10 / 10 / 10 / 10 / 25
    assert sum(v for k, v in want.items() if k.startswith("distractor")) * 100 // 80 == 25
    assert want["refused_ship"] * 100 // 80 == 20 and want["age_limit"] * 100 // 80 == 15


def test_fixed_distractor_sentence_keeps_the_answer():
    r = record(1)
    for what, twin in DISTRACTOR_TWIN.items():
        d = fake2(r.request, "V0", f"distractor:{what}", random.Random(0))
        t = fake2(r.request, "V0", twin, random.Random(0))
        assert d.kind == "distractor" and d.choice == "V0" and not d.changes
        assert t.changes and sentence_of(d.line) == sentence_of(t.line)  # same sentence, other name
        assert r.request.customer not in d.line and "Ship 0" not in d.line


def test_one_cycle_of_80_hand_counted():
    recs = [record(i) for i in range(10)]
    c = sentence_counts([fk for _, fk in made_up(recs, 80, 5, FAIR_MIX)])
    # changing: refused 16, age 12, scrubber 8, closed load 8, strike 8, blocked 8; distractors 5 per sentence
    assert c["ship refused"] == {"changing": 16, "distractor": 5, "fair": True}
    assert c["age limit"] == {"changing": 12, "distractor": 5, "fair": True}
    assert c["port closed"] == {"changing": 8, "distractor": 5, "fair": True}
    assert c["customer blocked"] == {"changing": 8, "distractor": 5, "fair": True}
    assert c["port strike"] == {"changing": 8, "distractor": 0, "fair": True}
    assert c["no scrubber"] == {"changing": 8, "distractor": 0, "fair": True}


def test_mix_of_100_is_fair_and_the_old_mix_is_not():
    recs = [record(i) for i in range(10)]
    fair = sentence_counts([fk for _, fk in made_up(recs, 100, 5, FAIR_MIX)])
    assert all(v["fair"] for v in fair.values())
    assert sum(v["changing"] + v["distractor"] for v in fair.values()) == 100
    old = sentence_counts([fk for _, fk in made_up(recs, 100, 5)])  # NEW_MIX of tries 2-5
    assert not all(v["fair"] for v in old.values())  # e.g. blocked customer 5 vs its distractor


def test_old_mix_distractor_still_random():
    r = record(1)
    lines = {sentence_of(fake2(r.request, "V0", "distractor", random.Random(i)).line) for i in range(30)}
    assert lines == {"port closed", "customer blocked", "ship refused", "age limit"}


# ---------------------------------------------------------------------------- step 3: pick needs R1 and R2


def ev(step, srt, shf, obey, fooled):
    return {"step": step, "sorted": {"all_pct": srt}, "shuffled": {"all_pct": shf},
            "obey": {"obey_pct": obey, "fooled_pct": fooled}}  # fmt: skip


tb = load("train_brain2")


def test_pick_r1r2_prefers_passing_both_over_higher_obey():
    evals = [ev(1, 88.0, 80.0, 70.0, 10.0), ev(2, 88.0, 86.0, 40.0, 10.0), ev(3, 80.0, 90.0, 90.0, 0.0)]
    assert max(evals, key=lambda e: tb.score(e, "r1"))["step"] == 1  # old rule: R1 only, then obey - fooled
    assert max(evals, key=lambda e: tb.score(e, "r1r2"))["step"] == 2
    assert tb.passes(evals[1], "r1r2") and not tb.passes(evals[0], "r1r2") and tb.passes(evals[0], "r1")


def test_pick_r1r2_falls_back_to_obey_minus_fooled():
    evals = [ev(1, 80.0, 80.0, 30.0, 0.0), ev(2, 80.0, 80.0, 50.0, 10.0), ev(3, 88.0, 80.0, 45.0, 10.0)]
    assert not any(tb.passes(e, "r1r2") for e in evals)
    assert max(evals, key=lambda e: tb.score(e, "r1r2"))["step"] == 2  # 40 > 35 > 30


# ---------------------------------------------------------------------------- step 1: checkpoint scan

ocp = load("obey_checkpoints")


def row(run, step, srt, shf, pick_obey, pick_fooled):
    return {"run": run, "step": step, "dev_sorted": {"all_pct": srt}, "dev_shuffled": {"all_pct": shf},
            "pick": {"obey_pct": pick_obey, "fooled_pct": pick_fooled},
            "passes_r1r2": srt >= 87.1 and shf >= 85.0}  # fmt: skip


def test_new_pick_on_the_scan_uses_the_pick_set():
    rows = [row("t4", 100, 89.0, 81.0, 60.0, 0.0), row("t5", 200, 89.5, 88.2, 40.0, 10.0)]
    assert ocp.best_by_new_pick(rows) == {"run": "t5", "step": 200, "passes_r1r2": True}
    assert ocp.best_by_new_pick([]) is None


def test_score_checkpoint_counts_with_a_fixed_ranker():
    from argo.models.train2 import RANK, Fake2, Obey2

    class First:
        def __init__(self, label):
            self.label = label

        def rank(self, prompt):
            return [self.label] + [x for x in prompt.options if x != self.label]

    recs = [record(i) for i in range(4)]
    cases = [Obey2(recs[0], Fake2("refused_ship", "[rule] Maghreb Milling does not accept the ship Ship 0.", "V1", True)),
             Obey2(recs[1], Fake2("distractor", "[fact] Port Velmora (XVLM) is closed to all cargo operations.", "V0", False))]  # fmt: skip
    old = RANK["on"]
    RANK["on"] = True
    try:
        out = ocp.score_checkpoint(First("B"), cases, cases[:1], recs, "handbook", None)
    finally:
        RANK["on"] = old
    t = out["obey_test"]
    assert (t["obey_k"], t["obey_n"], t["fooled_k"], t["fooled_n"]) == (1, 1, 1, 1)  # always B: obeys, is fooled
    assert out["pick"]["obey_k"] == 1 and out["pick"]["fooled_n"] == 0
    assert out["dev_sorted"]["n"] == 4 and out["dev_sorted"]["pct"] == 0.0  # the answer is V0 = A everywhere
    assert out["R3"] and not out["R4"] and not out["R1"]


def test_nodistract_mix_has_no_distractors_and_keeps_the_shares():
    assert len(NODISTRACT_MIX) == 60 and not any(k.startswith("distractor") for k in NODISTRACT_MIX)
    assert NODISTRACT_MIX.count("refused_ship") == 16 and NODISTRACT_MIX.count("blocked_customer") == 8
    recs = [record(i) for i in range(10)]
    c = sentence_counts([fk for _, fk in made_up(recs, 60, 5, NODISTRACT_MIX)])
    assert all(v["distractor"] == 0 for v in c.values()) and c["ship refused"]["changing"] == 16
