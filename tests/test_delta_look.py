"""scripts/delta_look.py: the five tags, the "seen before" count, the plain clustering, and one run on the real
ext-1 logs (skipped when the world or the calculator run is missing). No model; every expected value is by hand."""

from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
WORLD = REPO / "data" / "worlds" / "ext-1"
CALC = REPO / "runs" / "ext1-b3-full"


@pytest.fixture(scope="module")
def dl():
    spec = importlib.util.spec_from_file_location("delta_look", REPO / "scripts" / "delta_look.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def email(rid, kind, group="stream", seen_h=0, seen_c=0, reason="yes", runs=None):
    """A hand-made delta email with only the fields the counting functions read."""
    return {"request_id": rid, "kind": kind, "group": group, "runs": runs or {},
            "tags": {"where": "x", "shape": "y", "seen_history": seen_h, "seen_corrections": seen_c,
                     "reason": reason}}  # fmt: skip


# ---------------------------------------------------------------- the tags


def test_where_and_shape_of_every_kind(dl):
    assert dl.WHERE["closed_port"] == "news" and dl.WHERE["blocked_customer"] == "memo"
    assert dl.WHERE["age_limit"] == "handbook" and dl.WHERE["ets"] == "memo"
    assert dl.WHERE["parana_scrubber"] == "nowhere"
    assert dl.WHERE["ballast_habit"] == dl.WHERE["maghreb_elbe"] == "only in corrections"
    assert dl.SHAPE["closed_port"] == dl.SHAPE["blocked_customer"] == dl.SHAPE["maghreb_elbe"] == "names one thing"
    assert (
        dl.SHAPE["age_limit"]
        == dl.SHAPE["parana_scrubber"]
        == dl.SHAPE["ballast_habit"]
        == "needs a check of every row"
    )
    assert dl.SHAPE["ets"] == "changes the money"
    assert [k for k in dl.KINDS if dl.written(k)] == ["closed_port", "age_limit", "blocked_customer", "ets"]
    # the same as error_analysis.CAUSES: a written rule names its document there, an unwritten one names none
    for k in dl.KINDS:
        text = dl.CAUSES[k][1]
        if dl.written(k):
            assert dl.WHERE[k] in text
        else:
            assert not any(w in text for w in ("news", "memo", "handbook"))


def test_reason_given(dl):
    assert dl.reason_given("No. Take Vasa Trader.") == "no"
    assert dl.reason_given("No. Take the Crest.") == "no"
    assert dl.reason_given("Nothing we have fits this customer or this voyage. Decline.") == "vague"
    assert dl.reason_given("Moor is too far away, we do not ballast that long. Take Skagen Light.") == "yes"
    assert dl.reason_given("We do not work with Delta Fert anymore, see the memo. Decline.") == "yes"
    assert dl.reason_given(None) == "no reply"


def test_seen_before_counts_only_earlier_corrections_of_the_same_kind(dl):
    t0 = datetime(2026, 10, 1)
    day = [t0 + timedelta(days=i) for i in range(5)]
    corrections = [(day[0], "age_limit"), (day[1], "parana_scrubber"), (day[2], "age_limit"), (day[4], "age_limit")]
    assert dl.seen_before("age_limit", day[2], corrections) == 1  # day 0 only: day 2 is not strictly before
    assert dl.seen_before("age_limit", day[3], corrections) == 2
    assert dl.seen_before("parana_scrubber", day[1], corrections) == 0
    assert dl.seen_before("ets", day[4], corrections) == 0


def test_bucket(dl):
    assert [dl.bucket(n) for n in (0, 1, 9, 10, 104)] == ["0", "1 to 9", "1 to 9", "10 or more", "10 or more"]


def test_tag_counts_and_combinations(dl):
    es = [email("R1", "age_limit", seen_h=23, seen_c=0), email("R2", "age_limit", seen_h=23, seen_c=3),
          email("R3", "parana_scrubber", seen_c=12, reason="no")]  # fmt: skip
    out = dl.tag_counts(es)
    assert out["n"] == 3
    assert out["tags"]["kind"] == {"age_limit": 2, "parana_scrubber": 1}
    assert out["tags"]["seen_corrections"] == {"0": 1, "1 to 9": 1, "10 or more": 1}
    assert out["tags"]["reason"] == {"yes": 2, "no": 1}
    assert sum(c["n"] for c in out["combos"]) == 3 and len(out["combos"]) == 3


def test_run_scores_right_over_n_per_kind_and_part(dl):
    es = [email("R1", "closed_port", runs={"a": {"right": True}}), email("R2", "closed_port", runs={"a": {"right": False}}),
          email("R3", "parana_scrubber", runs={"a": {"right": True}}),
          email("R4", "parana_scrubber", group="change@own", runs={"a": {"right": True}})]  # fmt: skip
    out = dl.run_scores(es, {"a": "V2"}, {"a": {"stream": {"right": 5, "n": 6}}})["a"]
    st = out["groups"]["stream"]
    assert st["by_kind"]["closed_port"] == {"right": 1, "n": 2}
    assert st["by_part"]["written"] == {"right": 1, "n": 2} and st["by_part"]["never written"] == {"right": 1, "n": 1}
    assert st["all"] == {"right": 2, "n": 3} and out["groups"]["change@own"]["all"] == {"right": 1, "n": 1}
    assert out["safe"]["stream"] == {"right": 5, "n": 6}


def test_reading_lists_are_spread_and_skip_the_examples(dl):
    es = [email(f"S{k}{i}", k) for k in dl.KINDS for i in range(5)]
    lists = dl.reading_lists(es, skip={"Sclosed_port0"})
    paul, anton = lists["Paul"], lists["Anton"]
    assert len(paul) == len(anton) == 10 and not set(paul) & set(anton)
    assert "Sclosed_port0" not in paul + anton
    picked = {rid[1:-1] for rid in paul + anton}
    assert picked == set(dl.KINDS)  # 20 picks over 7 kinds: every kind is read
    assert dl.reading_lists(es, skip={"Sclosed_port0"}) == lists  # seeded


# ---------------------------------------------------------------- the plain clustering


def test_words_drop_numbers_and_keep_letters(dl):
    assert dl.words("Hello 28.000 mts, Gdańsk! 2SB") == ["hello", "mts", "gdańsk", "sb"]
    assert dl.common_words(["a a a b b c", "a b"], n=2) == ["a", "b"]


def test_count_matrix(dl):
    x, vocab = dl.count_matrix(["port port closed", "closed the"], stop={"the"})
    assert vocab == ["closed", "port"]
    assert x.tolist() == [[1, 2], [1, 0]]


def test_purity_by_hand(dl):
    # cluster 1 holds a, b (best 1); cluster 2 holds b, b (best 2): (1 + 2) / 4
    assert dl.purity([1, 1, 2, 2], ["a", "b", "b", "b"]) == 0.75
    assert dl.purity([1, 2, 3], ["a", "a", "a"]) == 1.0
    assert dl.chance_purity([1, 1, 2, 2], ["a", "a", "a", "a"]) == 1.0


def test_kmeans_finds_two_obvious_groups(dl):
    texts = ["alexandria port closed", "port closed alexandria news", "alexandria closed",
             "parana scrubber grains", "scrubber parana", "grains parana scrubber vasa"]  # fmt: skip
    kinds = ["closed_port"] * 3 + ["parana_scrubber"] * 3
    x, _ = dl.count_matrix(texts, stop=set())
    labels = dl.kmeans_cosine(x, 2, seed=1, restarts=5)
    assert len(set(labels[:3].tolist())) == 1 and len(set(labels[3:].tolist())) == 1 and labels[0] != labels[3]
    rep = dl.cluster_report(texts, kinds, stop=set(), seed=1)
    assert rep["k"] == 2 and rep["purity"] == 1.0 and rep["majority_share"] == 0.5
    assert sorted(sum(row.values()) for row in rep["cluster_x_kind"].values()) == [3, 3]


def test_unit_rows_leave_an_empty_row_at_zero(dl):
    u = dl.unit_rows(np.array([[3.0, 4.0], [0.0, 0.0]]))
    assert u.tolist() == [[0.6, 0.8], [0.0, 0.0]]


# ---------------------------------------------------------------- the real ext-1 logs (fast, no model)

real = pytest.mark.skipif(not (WORLD / "manifest.json").exists() or not (CALC / "log.jsonl").exists(),
                          reason="ext-1 world or runs/ext1-b3-full missing")  # fmt: skip


@real
def test_runs_on_the_real_ext1_logs(dl, tmp_path):
    doc, fig = tmp_path / "docs" / "DELTA_LOOK.md", tmp_path / "docs" / "figures" / "delta_kinds.png"
    assert dl.main(["--results", str(tmp_path), "--doc", str(doc), "--figure", str(fig)]) == 0
    rows = [json.loads(x) for x in (tmp_path / "delta_look.jsonl").read_text().splitlines()]
    # the numbers of results/delta_scores_ext1.md: B3 delta n = 100 (stream) and 243 (change exams, round own)
    assert sum(r["group"] == "stream" for r in rows) == 100
    assert sum(r["group"] == "change@own" and r["round"] == "own" for r in rows) == 243
    stream = {k: sum(r["kind"] == k for r in rows if r["group"] == "stream") for k in dl.KINDS}
    assert stream == {"closed_port": 20, "age_limit": 20, "blocked_customer": 14, "ets": 2, "parana_scrubber": 28,
                      "ballast_habit": 9, "maghreb_elbe": 7}  # fmt: skip
    assert all(r["calculator"] != r["right"] for r in rows)  # every line is a delta email
    assert all(r["operator_reply"] for r in rows if r["group"] == "stream")  # every stream delta email is corrected
    assert {r["tags"]["reason"] for r in rows if r["group"] != "stream"} == {"no reply"}
    first = next(r for r in rows if r["group"] == "stream")
    assert first["tags"]["seen_corrections"] == 0 and first["table"] and first["body"]
    res = json.loads((tmp_path / "delta_clusters.json").read_text())
    assert res["n"] == {"stream": 100, "change@own": 243, "all": 343}
    assert sum(c["n"] for c in res["tags"]["all"]["combos"]) == 343
    assert res["clustering"]["email_text"]["k"] == 7 and 0 < res["clustering"]["customer_route"]["purity"] <= 1
    if "ext1-b4-full" in res["runs"]:  # B4 applies every written rule: all of part 1 right on the stream
        assert res["runs"]["ext1-b4-full"]["groups"]["stream"]["by_part"]["written"] == {"right": 56, "n": 56}
    text = doc.read_text()
    assert "For Paul and Anton" in text and "What is in the delta and why it is hard" in text
    assert len(res["reading"]["Paul"]) == len(res["reading"]["Anton"]) == 10


@real
def test_show_prints_the_email_but_not_the_kind(dl):
    out = dl.show(REPO / "runs", "REQ-01479")
    assert "Anatolia Steel" in out and "The calculator takes:" in out and "The right answer:" in out
    assert "age limit" not in out.lower()
