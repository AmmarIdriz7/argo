"""The four config helpers of the fresh start (argo.config, docs/plans/fresh-build-design.md 1.0)."""

from __future__ import annotations

import hashlib
import json

import pytest

from argo.config import REPO, apply_sets, load_config, merged_hash, results_root, runs_root


def test_apply_sets_reads_four_kinds_of_values():
    cfg = {"fresh": {"weekly": {"max_cases": 600}, "adapter": "x"}, "operator": {"explain": True}}
    out = apply_sets(cfg, ["fresh.weekly.max_cases=300", "fresh.adapter=null", "operator.explain=plain",
                           "fresh.thresholds={q1: 0.8, q2: 0.7}", "fresh.cards.drop_sources=[operator, news]",
                           "fresh.log_prompts=true", "fresh.weekly.sure=0.5"])  # fmt: skip
    assert out["fresh"]["weekly"] == {"max_cases": 300, "sure": 0.5}  # a number, and a new key next to an old one
    assert out["fresh"]["adapter"] is None  # null
    assert out["operator"]["explain"] == "plain"  # a plain string
    assert out["fresh"]["thresholds"] == {"q1": 0.8, "q2": 0.7}  # a map
    assert out["fresh"]["cards"] == {"drop_sources": ["operator", "news"]}  # a list, parents are made
    assert out["fresh"]["log_prompts"] is True
    # the config that was given is not changed
    assert cfg == {"fresh": {"weekly": {"max_cases": 600}, "adapter": "x"}, "operator": {"explain": True}}


def test_apply_sets_small_things():
    cfg = {"fresh": {"adapter": None}, "brain": {"learning_rate": 1.0}}
    assert apply_sets(cfg, []) == cfg and apply_sets(cfg, []) is not cfg
    assert apply_sets(cfg, ["brain.learning_rate=2e-5"])["brain"]["learning_rate"] == 2e-5  # not the string "2e-5"
    assert apply_sets(cfg, ["fresh.adapter=runs/a=b/adapter"])["fresh"]["adapter"] == "runs/a=b/adapter"
    assert apply_sets(cfg, ["fresh.adapter=none"])["fresh"]["adapter"] == "none"  # "none" is a word, not null
    assert apply_sets(cfg, ["fresh.a=1", "fresh.a=2"])["fresh"]["a"] == 2  # the last one wins
    assert apply_sets(cfg, ["fresh={x: 1}"])["fresh"] == {"x": 1}  # a whole top-level key
    assert apply_sets(cfg, ["fresh.adapter.deep=1"])["fresh"]["adapter"] == {"deep": 1}  # a value becomes a map


@pytest.mark.parametrize("bad", ["frehs.weekly.max_cases=300", "nokey", "=3", "_sets=[a]"])
def test_apply_sets_refuses(bad):
    with pytest.raises(ValueError):
        apply_sets({"fresh": {}}, [bad])


def test_merged_hash():
    cfg = {"b": 1, "a": {"y": [1, 2], "x": None}}
    want = hashlib.sha256(json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest()[:12]
    assert merged_hash(cfg) == want and len(want) == 12
    assert merged_hash({"a": {"x": None, "y": [1, 2]}, "b": 1}) == want  # the key order does not matter
    assert merged_hash(apply_sets(cfg, ["b=2"])) != want
    assert merged_hash({"p": REPO}) == merged_hash({"p": str(REPO)})  # things JSON does not know become text


def test_roots_follow_the_env(monkeypatch, tmp_path):
    monkeypatch.delenv("FRESH_RESULTS", raising=False)
    monkeypatch.delenv("FRESH_RUNS", raising=False)
    assert results_root() == REPO / "results" / "fresh" and runs_root() == REPO / "runs"
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "res"))
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    assert results_root() == tmp_path / "res" and runs_root() == tmp_path / "runs"
    monkeypatch.setenv("FRESH_RUNS", "")  # an empty value means: not set
    assert runs_root() == REPO / "runs"


def test_sets_on_a_real_config_with_extends():
    """A chain of `extends` is merged first, then the sets are applied on top."""
    cfg = load_config(REPO / "configs/ext_hand_a_r.yaml")  # extends ext_r.yaml
    out = apply_sets(cfg, ["brain.epochs=7", "data.version=other"])
    assert out["brain"]["epochs"] == 7 and out["data"]["version"] == "other"
    assert out["brain"]["rank"] == cfg["brain"]["rank"] and out["table"] == cfg["table"]
    assert merged_hash(out) != merged_hash(cfg)


def test_apply_sets_values_do_not_change_silently():
    """YAML 1.1 reads "0123" as 83 and "12:30" as 750. A run id or a hash must stay what was typed."""
    cfg = {"a": {"x": None}}

    def one(raw):
        return apply_sets(cfg, [f"a.x={raw}"])["a"]["x"]

    assert one("0123") == "0123" and one("12:30") == "12:30" and one("0x1F") == "0x1F" and one("1_000") == "1_000"
    assert one("300") == 300 and one("-1") == -1 and one("0") == 0 and one("0.5") == 0.5 and one("2.") == 2.0
    assert one("2e-5") == 2e-5 and one("1e5") == 100000.0  # written as a number, read as a number
    assert one('"1e5"') == "1e5" and one("'12e3'") == "12e3"  # in quotes: always a string
    assert one('"true"') == "true" and one('"300"') == "300"
    assert one("on") is True and one("off") is False and one("true") is True  # YAML words stay YAML (see the help)
    assert one("null") is None and one("plain") == "plain" and one("[1, 2]") == [1, 2]


def test_apply_sets_refuses_a_key_below_a_plain_value():
    """`s.t=3` where `s` is a string must not replace the string by a map."""
    cfg = {"s": "text", "fresh": {"model": "m", "weekly": {"max_cases": 600}, "override": None}}
    for bad in ("s.t=3", "fresh.model.x=1", "fresh.weekly.max_cases.deep=1"):
        with pytest.raises(ValueError, match="not a map"):
            apply_sets(cfg, [bad])
    assert apply_sets(cfg, ["fresh.override.q1=0.8"])["fresh"]["override"] == {"q1": 0.8}  # null may become a map
    assert cfg["s"] == "text"


def test_apply_sets_names_every_key_it_had_to_make(capsys):
    """A typo below the top level (`fresh.wekly.max_cases`) is made, but it is said out loud and written down."""
    cfg = {"fresh": {"weekly": {"max_cases": 600}, "override": None}}
    ok = apply_sets(cfg, ["fresh.weekly.max_cases=300", "fresh.override=x"])
    assert "_new_keys" not in ok and capsys.readouterr().err == ""  # keys that are there: no warning
    out = apply_sets(cfg, ["fresh.wekly.max_cases=300", "fresh.weekly.max_case=1", "fresh.override.q1=0.5",
                           "fresh.wekly.max_cases=200"])  # fmt: skip
    assert out["_new_keys"] == ["fresh.wekly.max_cases", "fresh.weekly.max_case", "fresh.override.q1"]
    assert out["fresh"]["weekly"]["max_cases"] == 600  # the typo did not reach the real key
    err = capsys.readouterr().err
    assert err.count("new key created") == 3 and "new key created: fresh.wekly.max_cases" in err
    # a second round of sets keeps the list; the list is no part of the hash; "_new_keys" cannot be set by hand
    again = apply_sets(out, ["fresh.other=1"])
    assert again["_new_keys"][-1] == "fresh.other" and len(again["_new_keys"]) == 4
    with pytest.raises(ValueError):
        apply_sets(out, ["_new_keys=[]"])
