"""Which adapter and which thresholds a run uses (fresh_config, build design 1.5 and section 3).

The order is: override, then the chosen file (chosen.json in the results root), then the config. The adapter
and the thresholds are resolved apart, so an adapter override keeps the frozen gate-B thresholds. Every test
has its own temporary results root: the real results/fresh/chosen.json is never read.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from argo.config import REPO, apply_sets, load_config
from argo.fresh.questions import FakeScoreModel, Thresholds
from argo.fresh.system import FreshConfig, WeeklyConfig, fresh_config, make_fresh_system

CHOSEN = {"adapter": "/runs/fresh-practice-ext1-2/work/adapter", "thresholds": {"q1": 0.8, "q2": 0.7},
          "practice_run": "fresh-practice-ext1-2", "gate_b_run": "fresh-gateb-ext1-2", "round": 2, "mode": "full",
          "why": "passed gate C in round 2"}  # fmt: skip


@pytest.fixture(autouse=True)
def roots(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.delenv("ARGO_FRESH_FAKE", raising=False)
    (tmp_path / "results").mkdir()
    return tmp_path


def write_chosen(roots, name="chosen.json", **over) -> None:
    (roots / "results" / name).write_text(json.dumps(CHOSEN | over))


def cfg(**fresh) -> dict:
    base = {"model": "m", "adapter": "config-adapter", "chosen_file": "chosen.json", "thresholds": {"q1": 0.5, "q2": 0.6}}
    return {"fresh": base | fresh, "brain": {"rank": 8}, "seeds": {"global": 7}}


def test_config_values_when_nothing_else_is_set():
    fc = fresh_config(cfg())
    assert isinstance(fc, FreshConfig)
    assert (fc.adapter, fc.adapter_from) == ("config-adapter", "config")
    assert (fc.thresholds, fc.thresholds_from) == (Thresholds(0.5, 0.6), "config")
    assert fc.chosen is None and fc.weekly == WeeklyConfig() and fc.weekly.practice_file is None
    assert (fc.filing, fc.filing_min, fc.ask_all_ships, fc.log_prompts, fc.grid_per_kind) == ("key", 0.5, False, False, 15)
    assert (fc.brain, fc.seed, fc.model) == ({"rank": 8}, 7, "m")
    assert fresh_config(cfg(adapter=None)).adapter is None  # null = the untrained base


def test_the_chosen_file_wins_over_the_config(roots):
    write_chosen(roots)
    fc = fresh_config(cfg())
    assert (fc.adapter, fc.adapter_from) == (CHOSEN["adapter"], "chosen")
    assert (fc.thresholds, fc.thresholds_from) == (Thresholds(0.8, 0.7), "chosen")
    assert fc.chosen["why"] == "passed gate C in round 2"
    assert fc.weekly.practice_file == str(roots / "runs/fresh-practice-ext1-2/cases.jsonl")


def test_a_chosen_file_that_says_base_model_means_base_model(roots):
    write_chosen(roots, adapter=None, practice_run=None)  # row 1 of the choose table: the untrained model passed
    fc = fresh_config(cfg())
    assert (fc.adapter, fc.adapter_from) == (None, "chosen")  # NOT the config's adapter
    assert fc.thresholds == Thresholds(0.8, 0.7) and fc.weekly.practice_file is None


def test_the_chosen_file_is_found_by_its_name_in_the_results_root(roots):
    write_chosen(roots, name="other.json")
    assert fresh_config(cfg()).chosen is None
    assert fresh_config(cfg(chosen_file="other.json")).adapter == CHOSEN["adapter"]


def test_an_adapter_override_changes_only_the_adapter(roots):
    write_chosen(roots)  # a stale chosen.json: it must not change the adapter
    fc = fresh_config(cfg(adapter_override="runs/r4/weekly/week08/adapter"))
    assert (fc.adapter, fc.adapter_from) == ("runs/r4/weekly/week08/adapter", "override")
    assert (fc.thresholds, fc.thresholds_from) == (Thresholds(0.8, 0.7), "chosen")  # the frozen gate-B lines stay
    none = fresh_config(cfg(adapter_override="none"))
    assert (none.adapter, none.adapter_from) == (None, "override")  # "none" really runs the base model


def test_a_thresholds_override_changes_only_the_thresholds(roots):
    write_chosen(roots)
    fc = fresh_config(cfg(thresholds_override={"q1": 0.95, "q2": 0.9}))
    assert (fc.thresholds, fc.thresholds_from) == (Thresholds(0.95, 0.9), "override")
    assert (fc.adapter, fc.adapter_from) == (CHOSEN["adapter"], "chosen")


def test_a_thresholds_override_with_one_key_changes_only_that_key(roots):
    write_chosen(roots)  # the chosen file says q1 0.8, q2 0.7
    fc = fresh_config(apply_sets(cfg(), ["fresh.thresholds_override.q1=0.9"]))
    assert (fc.thresholds, fc.thresholds_from) == (Thresholds(0.9, 0.7), "override")  # q2 is NOT back at 0.5
    (roots / "results/chosen.json").unlink()
    fc = fresh_config(cfg(thresholds_override={"q2": 0.9}))
    assert fc.thresholds == Thresholds(0.5, 0.9)  # no chosen file: q1 comes from the config
    with pytest.raises(ValueError, match="thresholds_override"):
        fresh_config(cfg(thresholds_override={"q3": 0.9}))


def test_both_overrides_win_over_a_stale_chosen_file(roots):
    write_chosen(roots)
    fc = fresh_config(cfg(adapter_override="none", thresholds_override={"q1": 0.5, "q2": 0.5}))
    assert (fc.adapter, fc.thresholds) == (None, Thresholds(0.5, 0.5))
    assert (fc.adapter_from, fc.thresholds_from) == ("override", "override")
    without_file = cfg(adapter_override="x", thresholds_override={"q1": 0.9, "q2": 0.9})
    (roots / "results/chosen.json").unlink()
    fc = fresh_config(without_file)
    assert (fc.adapter, fc.thresholds) == ("x", Thresholds(0.9, 0.9))


def test_a_set_flag_reaches_the_override(roots):
    """The night passes paths with --set (argo.config.apply_sets): the flag wins over chosen.json."""
    write_chosen(roots)
    config = apply_sets(load_config(REPO / "configs/fresh_look.yaml"),
                        ["fresh.adapter_override=none", "fresh.weekly.max_cases=300", "fresh.solution2.adapter=/a/s2"])  # fmt: skip
    fc = fresh_config(config)
    assert fc.adapter is None and fc.thresholds == Thresholds(0.8, 0.7)
    assert fc.weekly.max_cases == 300 and fc.s2_adapter == "/a/s2"
    assert fc.hand_notes == "configs/notes/look_claude_a.yaml"
    assert fc.hand_notes_drop == ("eu-carbon-cost", "maghreb-elbe-trader")  # the two rules that are out (28 Nov)


@pytest.mark.parametrize("name", ["fresh_noteout.yaml", "fresh_wrongnote.yaml"])
def test_noteout_and_wrongnote_keep_the_chosen_thresholds(roots, name):
    write_chosen(roots)
    fc = fresh_config(load_config(REPO / "configs" / name))
    assert fc.adapter == "runs/fresh-r4-ext1-1/weekly/week08/adapter" and fc.adapter_from == "override"
    assert fc.thresholds == Thresholds(0.8, 0.7) and fc.thresholds_from == "chosen"  # the same lines as in R4
    assert fc.from_json == "runs/fresh-r4-ext1-1/cards/week08/cards.json" and fc.drop_sources == ("operator",)
    assert (fc.extra_notes == "configs/notes/fresh_wrong.yaml") == (name == "fresh_wrongnote.yaml")


def test_gate_b_and_filing_configs(roots):
    gate_b = fresh_config(load_config(REPO / "configs/fresh_gateb.yaml"))
    assert gate_b.ask_all_ships and gate_b.log_prompts
    assert gate_b.hand_notes_always == ("anatolia-age", "maghreb-elbe-trader", "ballast-limit")
    assert fresh_config(load_config(REPO / "configs/fresh_filing.yaml")).filing == "model"
    look = fresh_config(load_config(REPO / "configs/fresh_look.yaml"))
    assert look.adapter is None and look.thresholds == Thresholds(0.5, 0.5) and look.chosen is None
    # the numbers are the defaults; train_ended is on (PLAN_CENTRAL.md change 5, default off = decision D14)
    assert look.weekly == WeeklyConfig(train_ended=True) and look.brain["max_seq_length"] == 1024
    assert look.seed == 20261120 and look.stream_docs is False and gate_b.stream_docs is False


def test_the_system_runs_with_what_was_resolved(roots, tmp_path):
    write_chosen(roots)
    s = make_fresh_system("F-R1", cfg(adapter_override="none"), score_model=FakeScoreModel())
    s.set_run_dir(tmp_path / "run")
    info = json.loads((tmp_path / "run/fresh.json").read_text())
    assert s.adapter is None and s.thresholds == Thresholds(0.8, 0.7)
    assert (info["adapter"], info["adapter_from"], info["thresholds_from"]) == (None, "override", "chosen")
    assert info["thresholds"] == {"q1": 0.8, "q2": 0.7} and info["adapter_sha256"] is None
    assert info["chosen"]["gate_b_run"] == "fresh-gateb-ext1-2"


def test_the_adapter_file_hash_is_written_when_the_file_exists(roots, tmp_path):
    adapter = tmp_path / "adapter"
    adapter.mkdir()
    (adapter / "adapters.safetensors").write_bytes(b"weights")
    s = make_fresh_system("F-R1", cfg(adapter_override=str(adapter)), score_model=FakeScoreModel())
    s.set_run_dir(tmp_path / "run")
    info = json.loads((tmp_path / "run/fresh.json").read_text())
    assert info["adapter_sha256"] == hashlib.sha256(b"weights").hexdigest()


def test_bad_values_fail_early():
    with pytest.raises(ValueError, match="fresh.filing"):
        fresh_config(cfg(filing="magic"))
    with pytest.raises(ValueError, match="unknown keys"):
        fresh_config(cfg(weekly={"max_case": 300}))  # a typo must not pass silently
