"""V2-shuffled / V1-shuffled (argo.models.system_v2_shuffled) with fake rankers. No model loads here."""

from __future__ import annotations

from argo import schemas as s
from argo.eval.systems import SYSTEMS, make_system
from argo.models.system_v2_shuffled import V1ShuffledSystem, V2ShuffledSystem, shown_order, shuffle_table
from test_prompt import quote, request

MONEY = [500_000.0, 400_000.0, 300_000.0, 200_000.0, 100_000.0, 0.0]


def big_request(rid: str = "REQ-01475") -> s.Request:
    table = [quote(lab, f"AB-0{i}", m, name=f"Ship {i}") for i, (lab, m) in enumerate(zip("ABCDEF", MONEY, strict=True))]
    return request(table=table).model_copy(update={"request_id": rid})


class FirstLabel:
    """Always ranks the labels in prompt order (A first, N last): a pure 'position' ranker."""

    def __init__(self):
        self.prompts = []

    def rank(self, prompt):
        self.prompts.append(prompt)
        return list(prompt.options)


class PicksLabel:
    def __init__(self, label: str):
        self.label = label

    def rank(self, prompt):
        return [self.label] + [x for x in prompt.options if x != self.label]


def test_permutation_is_deterministic_and_a_permutation():
    r = big_request()
    a, b = shuffle_table(r, 7), shuffle_table(r, 7)
    ids = [q.vessel_id for q in r.table]
    assert [q.vessel_id for q in a.table] == [q.vessel_id for q in b.table]
    assert sorted(q.vessel_id for q in a.table) == sorted(ids)
    assert [q.label for q in a.table] == list("ABCDEF")
    assert [q.vessel_id for q in a.table] == shown_order(r.request_id, ids, 7)
    # the order changes for some request id / seed (6! orders, so 20 tries all equal to the original is impossible)
    orders = {tuple(shown_order(f"REQ-{i:05d}", ids, 7)) for i in range(20)}
    assert len(orders) > 1 and any(o != tuple(ids) for o in orders)


def test_rows_keep_their_own_money_and_original_is_untouched():
    r = big_request()
    sh = shuffle_table(r, 7)
    money = {q.vessel_id: q.money for q in r.table}
    assert all(q.money == money[q.vessel_id] and q.name == f"Ship {q.vessel_id[-1]}" for q in sh.table)
    assert [q.label for q in r.table] == list("ABCDEF") and [q.vessel_id for q in r.table][0] == "AB-00"


def test_labels_map_back_to_the_right_vessel_and_no_ship_unchanged():
    r = big_request()
    order = shown_order(r.request_id, [q.vessel_id for q in r.table], 7)
    fake = FirstLabel()
    sys = V2ShuffledSystem(ranker=fake, seed=7)
    d = sys.decide(r)
    assert d.system == "V2-shuffled" and d.request_id == r.request_id
    assert d.ranking == order + [s.NO_SHIP]  # label A = first shown row, N last
    p = fake.prompts[0]
    assert list(p.options)[-1] == "N" and p.options["N"] == s.NO_SHIP
    assert p.text.splitlines()[-3].startswith("N | no ship")
    for lab, vid in p.options.items():
        if lab != "N":
            row = next(x for x in p.text.splitlines() if x.startswith(f"{lab} | "))
            assert f"Ship {vid[-1]}" in row  # the label in the text points at the same ship as options
    for lab in "CN":
        d = V2ShuffledSystem(ranker=PicksLabel(lab), seed=7).decide(r)
        assert d.ranking[0] == (s.NO_SHIP if lab == "N" else order[2])


def test_v1_shuffled_and_registration():
    assert {"V1-shuffled", "V2-shuffled"} <= set(SYSTEMS)
    cfg = {"seeds": {"global": 7}, "brain": {"v2_adapter": "runs/brain/v2-final"}}
    v2 = make_system("V2-shuffled", None, cfg, ranker=FirstLabel())
    v1 = make_system("V1-shuffled", None, cfg, ranker=FirstLabel())
    assert isinstance(v2, V2ShuffledSystem) and isinstance(v1, V1ShuffledSystem)
    assert v2.seed == v1.seed == 7 and v2.adapter.endswith("runs/brain/v2-final")
    r = big_request()
    assert v1.decide(r).ranking == v2.decide(r).ranking  # same seed, same order
    assert v1.decide(r).system == "V1-shuffled"


def test_single_row_table():
    r = request(table=[quote("A", "AB-07", 1.0)])
    assert V2ShuffledSystem(ranker=FirstLabel(), seed=3).decide(r).ranking == ["AB-07", s.NO_SHIP]


def test_position_scores_on_hand_made_rows():
    import importlib.util

    from argo.config import REPO
    from argo.eval.metrics import Key

    spec = importlib.util.spec_from_file_location("shuffle_position", REPO / "scripts" / "shuffle_position.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    table = ["AB-00", "AB-01", "AB-02", "AB-03"]
    shown = shown_order("R1", table, 7)
    rows = [{"request_id": "R1", "choice": shown[0], "ranking": [shown[0]], "table": table, "automatic": False},
            {"request_id": "R2", "choice": s.NO_SHIP, "ranking": [s.NO_SHIP], "table": [], "automatic": True}]  # fmt: skip
    key = {"R1": Key(correct="AB-00"), "R2": Key(correct=s.NO_SHIP)}
    out = mod.position_scores({"system": "V2-shuffled"}, rows, key, 7)
    assert out["n_non_automatic"] == 1 and out["label_A"] == 100.0 and out["shown_position"] == {"1": 1}
    assert out["calc_best"] == (100.0 if shown[0] == "AB-00" else 0.0)
    plain = mod.position_scores({"system": "V2"}, rows, key, 7)
    assert plain["chance_A_is_best"] == 100.0


def test_prompt_rank_off_keeps_the_night_prompt_and_on_ranks_each_shown_row():
    """configs brain.prompt_rank (critique item 5a). Off (missing or false): the prompt is exactly the night one,
    build_prompt on the shuffled request without a rank column. On: every shown row carries its own money rank."""
    from argo.models.prompt import build_prompt, money_ranks

    r = big_request()
    night = build_prompt(shuffle_table(r, 7), "").text
    for brain in ({"v2_adapter": "runs/brain/v2-final"}, {"v2_adapter": "runs/brain/v2-final", "prompt_rank": False}):
        fake = FirstLabel()
        sys = make_system("V2-shuffled", None, {"seeds": {"global": 7}, "brain": brain}, ranker=fake)
        assert sys.rank_column is False
        d = sys.decide(r)
        assert fake.prompts[0].text == night and "money rank" not in night
        assert d.ranking == shown_order(r.request_id, [q.vessel_id for q in r.table], 7) + [s.NO_SHIP]
    fake = FirstLabel()
    cfg = {"seeds": {"global": 7}, "brain": {"v2_adapter": "runs/brain/v2-final", "prompt_rank": True}}
    sys = make_system("V2-shuffled", None, cfg, ranker=fake)
    d = sys.decide(r)
    p = fake.prompts[0]
    assert sys.rank_column is True and "money rank (1 = best)" in p.text
    ranks = money_ranks(r)
    for lab, vid in p.options.items():
        if lab != "N":
            row = next(x for x in p.text.splitlines() if x.startswith(f"{lab} | "))
            assert row.rsplit(" | ", 1)[1] == str(ranks[vid])  # the true rank travels with the ship
    assert d.ranking[0] == shown_order(r.request_id, [q.vessel_id for q in r.table], 7)[0]  # mapping unchanged
    assert make_system("V1-shuffled", None, cfg, ranker=FirstLabel()).rank_column is True
