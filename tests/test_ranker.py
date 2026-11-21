"""Ranker label handling and the P2 bench gates. No model is loaded here."""

from __future__ import annotations

import importlib.util
import json
import math
import re
from pathlib import Path

import pytest

from argo.models.ranker import (
    ANSWER_PREFIX,
    NO_SHIP_LABEL,
    OPTION_LABELS,
    MlxRanker,
    RankPrompt,
    check_labels,
    is_full_ranking,
    prompt_labels,
    sort_labels,
    training_example,
)

ROOT = Path(__file__).resolve().parents[1]


def _bench():
    spec = importlib.util.spec_from_file_location("bench_speed", ROOT / "scripts" / "bench_speed.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bench = _bench()


# ---------------------------------------------------------------- sort_labels and labels


def test_sort_labels_best_first():
    assert sort_labels({"A": -2.0, "B": -0.1, "N": -1.0}, ["A", "B", "N"]) == ["B", "N", "A"]


def test_sort_labels_ties_keep_input_order():
    assert sort_labels({"A": -1.0, "B": -1.0, "C": -1.0}, ["C", "A", "B"]) == ["C", "A", "B"]


def test_sort_labels_missing_and_nan_go_last():
    order = sort_labels({"A": math.nan, "B": -3.0}, ["A", "B", "N"])
    assert order[0] == "B" and set(order[1:]) == {"A", "N"}
    assert is_full_ranking(order, ["A", "B", "N"])


def test_sort_labels_always_full_permutation():
    labels = [*OPTION_LABELS, NO_SHIP_LABEL]
    scores = {lab: -i * 0.3 for i, lab in enumerate(reversed(labels))}
    order = sort_labels(scores, labels)
    assert is_full_ranking(order, labels)
    assert order[0] == NO_SHIP_LABEL


def test_is_full_ranking():
    assert is_full_ranking(["B", "A"], ["A", "B"])
    assert not is_full_ranking(["A"], ["A", "B"])
    assert not is_full_ranking(["A", "A"], ["A", "B"])


def test_check_labels():
    assert check_labels(("A", "B", "N")) == ["A", "B", "N"]
    for bad in ([], ["A", "A"], ["A", "Z"]):
        with pytest.raises(ValueError):
            check_labels(bad)


def test_prompt_labels_from_prompt_or_options():
    assert prompt_labels(RankPrompt("t", ("A", "N"))) == ["A", "N"]

    class P:
        options = {"A": 1, "B": 2}

    assert prompt_labels(P()) == ["A", "B"]


def test_training_example_matches_answer_prefix():
    ex = training_example("hello", "C")
    assert ex["messages"][0] == {"role": "user", "content": "hello"}
    assert ex["messages"][1]["content"] == f"{ANSWER_PREFIX} C"


# ---------------------------------------------------------------- single-token check, fake tokenizer


class FakeTokenizer:
    """Splits ' X' (space + one capital) into one token, everything else into chunks."""

    def __init__(self):
        self.vocab: dict[str, int] = {}

    def apply_chat_template(self, msgs, add_generation_prompt=True, tokenize=False):
        return f"<user>{msgs[0]['content']}</user><assistant>"

    def encode(self, s):
        return [self.vocab.setdefault(t, len(self.vocab)) for t in re.findall(r" [A-Z]|[^ ]+| ", s)]


def _fake_ranker():
    r = object.__new__(MlxRanker)
    r.tokenizer = FakeTokenizer()
    r._label_ids = {}
    return r


def test_label_token_id_single_token():
    r = _fake_ranker()
    ids = {lab: r.label_token_id(lab) for lab in (*OPTION_LABELS, NO_SHIP_LABEL)}
    assert len(set(ids.values())) == len(ids)


def test_label_token_id_rejects_multi_token():
    with pytest.raises(ValueError):
        _fake_ranker().label_token_id("AB")


# ---------------------------------------------------------------- bench gates


def _guard(model, stage, peak, event="end"):
    name = bench.guard_name(model, stage)
    return {name: {"name": name, "event": event, "peak_gb": peak}}


def test_first_step_always_allowed_for_small():
    assert bench.may_start("infer1", {}, {}, bench.SMALL) is None


def test_next_step_needs_previous_ok_and_guarded():
    m = bench.SMALL
    assert "not passed" in bench.may_start("infer5", {}, {}, m)
    recs = {"infer1": {"ok": True, "peak_gb_mlx": 1.7}}
    assert "no guard record" in bench.may_start("infer5", recs, {}, m)
    assert bench.may_start("infer5", recs, _guard(m, "infer1", 2.0), m) is None


def test_next_step_blocked_at_5gb_or_kill():
    m = bench.SMALL
    recs = {"infer20": {"ok": True, "peak_gb_mlx": 1.7}}
    assert "peak" in bench.may_start("lora50", recs, _guard(m, "infer20", 5.0), m)
    assert "killed" in bench.may_start("lora50", recs, _guard(m, "infer20", 1.0, "killed"), m)


def test_big_model_needs_small_lora_below_3_5():
    small = {"lora50": {"ok": True, "peak_gb_mlx": None}}
    assert "not passed" in bench.may_start("infer1", {}, {}, bench.BIG, {})
    assert "3.5" in bench.may_start("infer1", {}, _guard(bench.SMALL, "lora50", 3.6), bench.BIG, small)
    assert bench.may_start("infer1", {}, _guard(bench.SMALL, "lora50", 3.0), bench.BIG, small) is None


def test_guard_peaks_last_record_wins():
    lines = [
        {"event": "start", "name": "x"},
        {"event": "end", "name": "x", "peak_gb": 1.0},
        "not json",
        {"event": "killed", "name": "x", "peak_gb": 8.1},
    ]
    text = "\n".join(line if isinstance(line, str) else json.dumps(line) for line in lines)
    assert bench.guard_peaks(text)["x"]["peak_gb"] == 8.1


def test_parse_lora_log():
    lines = [
        (5.0, "Trainable parameters: 0.171%"),
        (10.0, "  \x1b[1miter   train_loss     tok/s     tokens\x1b[0m"),
        (12.0, "     1    \x1b[1mval\x1b[0m \x1b[1m2.500\x1b[0m    2.00s"),
        (17.0, "    10    \x1b[1m2.000 ▼\x1b[0m    \x1b[1m    6\x1b[0m      0.1k"),
        (21.0, "    20    \x1b[1mval\x1b[0m \x1b[1m1.400\x1b[0m    1.00s"),
        (21.0, "    20    \x1b[1m1.500 ▲\x1b[0m    \x1b[1m   14\x1b[0m      0.1k"),
    ]
    p = bench.parse_lora_log(lines)
    assert p["iters_seen"] == 20
    assert p["train_seconds"] == pytest.approx(21.0 - 10.0 - 3.0)
    assert p["sec_per_step"] == pytest.approx(0.4)
    assert p["train_loss_first_last"] == [2.0, 1.5]
    assert p["val_loss_first_last"] == [2.5, 1.4]


def test_estimate_and_choice():
    est = bench.estimate_b6(1.0, 1.0, load_s=0.0)
    assert est["model_calls"] == 1150 * 8 + 165 * 4 + 60
    assert est["hours_raw"] == pytest.approx((est["model_calls"] + est["lora_steps"]) / 3600, abs=0.01)
    fast = {"gate_g2": True, "peak_gb_inference": 2, "peak_gb_lora": 3, "b6_estimate": {"hours_with_overhead": 4}}
    slow = {**fast, "b6_estimate": {"hours_with_overhead": 9}}
    assert (
        bench.choose_model({"Qwen2.5-1.5B-Instruct-4bit": fast, "Qwen2.5-3B-Instruct-4bit": fast})["chosen_model"]
        == bench.BIG
    )
    assert (
        bench.choose_model({"Qwen2.5-1.5B-Instruct-4bit": fast, "Qwen2.5-3B-Instruct-4bit": slow})["chosen_model"]
        == bench.SMALL
    )
