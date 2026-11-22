"""Shuffled rows and the new made-up line mix (src/argo/models/train2.py). No model."""

import random

import pytest

from argo.models.prompt import build_prompt
from argo.models.train2 import NEW_MIX, fake2, label_of, shuffled
from argo.schemas import NO_SHIP
from test_contracts import make_quote, make_request


def req(n=4, **kw):
    table = [make_quote(label="ABCDEFGH"[i], vid=f"V{i}").model_copy(update={"name": f"Ship {i}"}) for i in range(n)]
    return make_request(table=table, **kw)


def test_shuffle_is_deterministic_and_relabels():
    r = req(5)
    a, b = shuffled(r, "train"), shuffled(r, "train")
    assert [q.vessel_id for q in a.table] == [q.vessel_id for q in b.table]
    assert [q.label for q in a.table] == list("ABCDE")
    assert sorted(q.vessel_id for q in a.table) == sorted(q.vessel_id for q in r.table)
    assert any(shuffled(r, f"k{i}").table[0].vessel_id != "V0" for i in range(10))


def test_label_maps_back_and_header_is_honest():
    r = shuffled(req(4), "x")
    p = build_prompt(r, "hb", sorted_rows=False)
    assert "in random order" in p.text and "best money first" not in p.text
    for q in r.table:
        assert p.options[label_of(r, q.vessel_id)] == q.vessel_id
    assert label_of(r, NO_SHIP) == "N" and p.options["N"] == NO_SHIP
    assert "best money first" in build_prompt(req(4), "hb").text


def test_refused_ship_moves_to_next_best():
    r = req(3)
    fk = fake2(r, "V0", "refused_ship", random.Random(0))
    assert fk.choice == "V1" and fk.changes and "Ship 0" in fk.line


def test_age_limit_removes_old_ships():
    r = req(3)
    years = {"V0": 2005, "V1": 2010, "V2": 2020}
    r = r.model_copy(update={"table": [q.model_copy(update={"build_year": years[q.vessel_id]}) for q in r.table]})
    fk = fake2(r, "V0", "age_limit", random.Random(0))
    limit = r.received_at.year - 2005 - 1
    assert f"{limit} years or younger" in fk.line
    assert fk.choice == ("V1" if r.received_at.year - 2010 <= limit else "V2")


def test_no_scrubber_and_fallback():
    r = req(3)
    r = r.model_copy(update={"table": [q.model_copy(update={"scrubber": q.vessel_id == "V0"}) for q in r.table]})
    assert fake2(r, "V0", "no_scrubber", random.Random(0)).choice == "V1"
    assert fake2(r, "V1", "no_scrubber", random.Random(0)).kind in ("age_limit", "refused_ship")


@pytest.mark.parametrize("kind", ["closed_load", "closed_discharge", "blocked_customer"])
def test_no_ship_kinds(kind):
    assert fake2(req(2), "V0", kind, random.Random(0)).choice == NO_SHIP


def test_distractor_uses_invented_names_and_keeps_answer():
    r = req(3)
    for i in range(20):
        fk = fake2(r, "V0", "distractor", random.Random(i))
        assert fk.choice == "V0" and not fk.changes
        assert r.customer not in fk.line and not any(q.name in fk.line for q in r.table)


def test_mix_shares():
    assert len(NEW_MIX) == 20
    assert NEW_MIX.count("refused_ship") == 5 and NEW_MIX.count("distractor") == 6


def test_rank_column_survives_shuffle():
    from argo.models.prompt import money_ranks

    r = req(3)
    r = r.model_copy(update={"table": [q.model_copy(update={"money": m}) for q, m in zip(r.table, [300.0, 200.0, 100.0], strict=True)]})
    assert money_ranks(r) == {"V0": 1, "V1": 2, "V2": 3}  # freight stated: higher is better
    s = shuffled(r, "k1")
    assert money_ranks(s) == {"V0": 1, "V1": 2, "V2": 3}
    text = build_prompt(s, "hb", sorted_rows=False, rank_column=True).text
    assert "money rank (1 = best)" in text
    row_v0 = next(line for line in text.splitlines() if line.split(" | ")[1:2] == ["Ship 0"])
    assert row_v0.endswith(" | 1")
    assert "money rank" not in build_prompt(r, "hb").text


def test_wilson_range():
    from argo.models.train2 import wilson

    lo, hi = wilson(23, 42)  # try 4 R3: 54.8%
    assert lo < 54.8 < hi and 38 < lo < 41 and 68 < hi < 71
    assert wilson(0, 7)[0] == 0.0 and wilson(7, 7)[1] == 100.0
    assert wilson(0, 0) == (0.0, 100.0)


def test_distractor_port_line_says_port_once():
    r = req(3)
    for i in range(40):
        line = fake2(r, "V0", "distractor", random.Random(i)).line
        assert "Port Port" not in line
