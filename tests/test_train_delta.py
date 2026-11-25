"""Tries T1 and T2 of docs/plans/delta-plan.md step 4: training on the delta (src/argo/models/train2.py and
scripts/train_brain2.py). Hand-made emails and fake rankers. No model loads here."""

from __future__ import annotations

import importlib.util
import json
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

import argo.models.ranker as ranker_module
from argo.config import DEFAULT_CONFIG, REPO, load_config
from argo.models.brain import LoraSettings
from argo.models.prompt import LAYOUT, set_layout
from argo.models.train import Example, target_label
from argo.models.train2 import (
    MIXES,
    augmented2,
    delta_mix,
    exceptions,
    history_examples2,
    is_delta,
    label_of,
    line_a,
    shuffled,
    wilson,
)
from argo.schemas import NO_SHIP, HistoryRecord
from test_contracts import make_quote, make_request


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tb = load("train_brain2")


def record(i: int, chosen: str = "V0") -> HistoryRecord:
    """Three ships, best money first: V0 (money rank 1), V1, V2."""
    table = [make_quote(label="ABC"[k], vid=f"V{k}", money=300.0 - 100 * k).model_copy(update={"name": f"Ship {k}"})
             for k in range(3)]  # fmt: skip
    return HistoryRecord(request=make_request(request_id=f"REQ-0{i:04d}", table=table), chosen=chosen)


def automatic(i: int) -> HistoryRecord:
    return HistoryRecord(request=make_request(request_id=f"REQ-0{i:04d}", table=[], automatic=True), chosen=NO_SHIP)


def history(n_delta: int = 4, n_a: int = 12) -> list[HistoryRecord]:
    """n_a emails where line A is right, n_delta delta emails (another ship and no ship in turn) between them, and
    one automatic email."""
    recs = [record(i) for i in range(n_a)]
    for j in range(n_delta):
        recs.insert(3 * j + 1, record(100 + j, "V1" if j % 2 else NO_SHIP))
    return [*recs, automatic(999)]


def args(*extra: str):
    return tb.parser().parse_args(["--name", "x", *extra])


class FakeNotebook:
    def lines(self, request):
        return [f"[fact] Port Velmora (XVLM) is closed. ({request.request_id})"]


# ---------------------------------------------------------------------------- which emails are the delta


def test_is_delta_and_line_a():
    assert not is_delta(record(1, "V0"))
    assert is_delta(record(2, "V1")) and is_delta(record(3, NO_SHIP))  # no ship counts when the table has a ship
    assert not is_delta(automatic(4))  # no table: the calculator's answer is no ship too
    recs = history()
    assert len(exceptions(recs)) == 4 and len(line_a(recs)) == 12  # the automatic email is in neither
    assert {r.request.request_id for r in exceptions(recs)}.isdisjoint(r.request.request_id for r in line_a(recs))
    old = [r for r in recs if target_label(r.request, r.chosen) is not None and r.request.table
           and r.chosen != r.request.table[0].vessel_id]  # fmt: skip
    assert exceptions(recs) == old  # the same emails as before is_delta existed


def test_delta_mix_counts_ratio_and_seed():
    recs = history(4, 12)
    one = delta_mix(recs, 1, 7)
    assert [is_delta(r) for r in one] == [True] * 4 + [False] * 4  # T1: 1 to 1
    assert len({r.request.request_id for r in one}) == 8  # never an email twice
    two = delta_mix(recs, 2, 7)
    assert len(two) == 12 and sum(map(is_delta, two)) == 4  # K = 2: 2 line-A emails per delta email
    assert delta_mix(recs, 1, 7) == one  # the same seed gives the same list
    assert any(delta_mix(recs, 1, s) != one for s in range(8))  # another seed, another draw
    assert len(delta_mix(recs, 5, 7)) == 4 + 12  # never more line-A emails than there are
    assert delta_mix(recs, 0, 7) == exceptions(recs)  # T2: the delta emails only


def test_delta_examples_keep_the_row_order_of_every_run():
    recs = history(4, 12)
    before = {e.request_id: e for e in tb.build_examples(args("--shuffle"), recs, "hb", None, 7)[0]}
    t1 = tb.build_examples(args("--shuffle", "--delta-mix", "1"), recs, "hb", None, 7)[0]
    t2 = tb.build_examples(args("--shuffle", "--delta-only"), recs, "hb", None, 7)[0]
    assert len(t1) == 8 and len(t2) == 4
    assert {e.request_id for e in t2} == {r.request.request_id for r in exceptions(recs)}
    assert all(e == before[e.request_id] for e in t1 + t2)  # one row order per email, the same key as now
    assert sorted(e.label for e in t2) != ["A"] * 4  # the delta answers are not simply line A


def test_age_column_without_notebook():
    old = dict(LAYOUT)
    set_layout(age=True)
    try:
        ex = tb.build_examples(args("--shuffle", "--age", "--delta-only"), history(), "hb", None, 7)[0]
    finally:
        set_layout(**old)
    assert all("| built | age | scrubber |" in e.text and "Notebook" not in e.text for e in ex)


# ---------------------------------------------------------------------------- without the new flags: as before


def old_build(a, train_recs, handbook: str, nb, seed: int) -> list[Example]:
    """The example code of scripts/train_brain2.py before the delta flags (commit 9897dba), frozen here."""
    notebook_for = nb.lines if nb else None
    key = "train" if a.shuffle else None
    examples = history_examples2(train_recs, handbook, key, notebook_for)
    exc = exceptions(train_recs) if a.exceptions > 1 else []
    for i in range(1, a.exceptions):
        again = history_examples2(exc, handbook, f"{key}:x{i}" if key else None, notebook_for)
        examples += [Example(e.request_id, e.label, e.text, "exception_copy") for e in again]
    fakes = augmented2(train_recs, handbook, nb.lines, a.augment, seed, key, MIXES[a.mix]) if a.augment else []
    examples += [ex for ex in fakes for _ in range(a.oversample_fake)]
    return examples


@pytest.mark.parametrize("extra", [(), ("--shuffle",), ("--shuffle", "--exceptions", "3"),
                                   ("--notebook", "--shuffle", "--augment", "30", "--mix", "fair", "--oversample-fake", "2"),
                                   ("--notebook", "--augment", "20", "--mix", "near", "--exceptions", "3")])  # fmt: skip
def test_without_the_new_flags_the_examples_are_as_before(extra):
    a = args(*extra)
    assert a.delta_mix is None and not a.delta_only and a.start_from is None and a.reference == []
    nb = FakeNotebook() if (a.notebook or a.augment) else None
    recs = history(4, 12)
    assert tb.build_examples(a, recs, "hb", nb, 20261120)[0] == old_build(a, recs, "hb", nb, 20261120)


# ---------------------------------------------------------------------------- dev check: delta and safe


class Picks:
    """A fake ranker that always answers one vessel id (or NO_SHIP), wherever its row is."""

    def __init__(self, vid: str):
        self.vid = vid

    def rank(self, prompt):
        top = next(k for k, v in prompt.options.items() if v == self.vid)
        return [top] + [k for k in prompt.options if k != top]


class Letter:
    """A fake ranker that always answers the same label."""

    def __init__(self, label: str):
        self.label = label

    def rank(self, prompt):
        return [self.label] + [k for k in prompt.options if k != self.label]


DEV = [record(1), record(2), record(3, "V1"), record(4, NO_SHIP), automatic(5)]  # safe, safe, delta, delta, left out


@pytest.mark.parametrize("key", [None, "dev"])
def test_dev_eval_splits_delta_and_safe(key):
    ev = tb.dev_eval(Picks("V0"), DEV, "hb", None, key)  # always the calculator's first ship
    assert (ev["n"], ev["pct"], ev["all_n"], ev["all_pct"]) == (4, 50.0, 5, 60.0)  # 2 of 4, plus the automatic one
    assert ev["safe"] == {"n": 2, "right": 2, "pct": 100.0, "range95": wilson(2, 2)}
    assert ev["delta"] == {"n": 2, "right": 0, "pct": 0.0, "range95": wilson(0, 2)}
    no = tb.dev_eval(Picks(NO_SHIP), DEV, "hb", None, key)
    assert (no["delta"]["right"], no["safe"]["right"]) == (1, 0)


def test_dev_eval_shuffled_uses_the_money_rank_1_ship_not_label_a():
    shown = {r.request.request_id: shuffled(r.request, "dev") for r in DEV[:4]}
    moved = [rid for rid, s in shown.items() if s.table[0].vessel_id != "V0"]
    assert moved  # in the shuffled table, label A is not always the calculator's first ship
    ev = tb.dev_eval(Letter("A"), DEV, "hb", None, "dev")
    want = {"delta": 0, "safe": 0}
    for r in DEV[:4]:
        if label_of(shown[r.request.request_id], r.chosen) == "A":
            want["delta" if is_delta(r) else "safe"] += 1
    assert (ev["delta"]["n"], ev["safe"]["n"]) == (2, 2)  # the same emails as on the sorted table
    assert (ev["delta"]["right"], ev["safe"]["right"]) == (want["delta"], want["safe"])
    srt = tb.dev_eval(Letter("A"), DEV, "hb", None, None)
    assert (srt["delta"]["right"], srt["safe"]["right"]) == (0, 2)


# ---------------------------------------------------------------------------- --pick all


def ev(step: int, all_pct: float, delta_right: int) -> dict:
    return {"step": step, "sorted": {"all_pct": all_pct, "delta": {"right": delta_right}}}  # no shuffled check


def test_pick_all_order():
    evals = [ev(1, 88.0, 2), ev(2, 89.0, 1), ev(3, 89.0, 3), ev(4, 89.0, 3), ev(5, 87.0, 9)]
    # highest sorted all_pct (89.0), then more delta right (3 > 1), then the earlier step (3 before 4).
    # Step 5 wins the most delta emails but loses overall: it does not win.
    assert max(evals, key=lambda e: tb.score(e, "all"))["step"] == 3
    assert [e["step"] for e in evals if tb.passes(e, "all")] == [1, 2, 3, 4]  # R1 >= 87.1, for the record


def test_old_pick_rules_unchanged():
    a = {"step": 1, "sorted": {"all_pct": 88.0}, "shuffled": {"all_pct": 80.0}, "obey": {"obey_pct": 60, "fooled_pct": 0}}
    b = {"step": 2, "sorted": {"all_pct": 88.0}, "shuffled": {"all_pct": 86.0}, "obey": {"obey_pct": 40, "fooled_pct": 0}}
    assert max([a, b], key=lambda e: tb.score(e, "r1"))["step"] == 1
    assert max([a, b], key=lambda e: tb.score(e, "r1r2"))["step"] == 2


# ---------------------------------------------------------------------------- flags


@pytest.mark.parametrize("extra,part", [(("--delta-mix", "1", "--augment", "10"), "--augment"),
                                        (("--delta-only", "--exceptions", "3"), "--exceptions"),
                                        (("--delta-mix", "1", "--notebook"), "--notebook"),
                                        (("--delta-mix", "1", "--delta-only"), "together"),
                                        (("--delta-mix", "0"), "K >= 1")])  # fmt: skip
def test_flag_conflicts(extra, part):
    msg = tb.conflicts(args(*extra))
    assert msg and part in msg


T1 = "--shuffle --rank --age --delta-mix 1 --epochs 3 --pick all --save-every 136 --reference runs/brain2/try5/best"
T2 = ("--shuffle --rank --age --delta-only --start-from runs/brain2/try5/best --epochs 3 --pick all --save-every 68 "
      "--reference runs/brain2/try5/best")  # fmt: skip


@pytest.mark.parametrize("extra", ["", T1, T2, "--shuffle --notebook --augment 900 --exceptions 3 --pick r1r2"])
def test_allowed_flags(extra):
    assert tb.conflicts(args(*extra.split())) is None


def test_the_night_commands_parse():
    a, b = args(*T1.split()), args(*T2.split())
    assert (a.delta_mix, a.delta_only, a.pick, a.reference) == (1, False, "all", ["runs/brain2/try5/best"])
    assert (b.delta_mix, b.delta_only, b.start_from) == (None, True, "runs/brain2/try5/best")
    doc = " ".join(tb.__doc__.split())  # the docstring breaks the long commands over two lines
    assert T1 in doc and T2 in doc


def test_main_stops_on_a_conflict(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["train_brain2.py", "--name", "x", "--delta-only", "--notebook"])
    with pytest.raises(SystemExit) as e:
        tb.main()
    assert e.value.code == 2 and "--notebook" in capsys.readouterr().err


# ---------------------------------------------------------------------------- --start-from: the LoRA settings


def write_adapter(path, **over):
    cfg = {"model": "mlx-community/Qwen2.5-3B-Instruct-4bit", "num_layers": 8,
           "lora_parameters": {"rank": 8, "dropout": 0.0, "scale": 20.0}}  # fmt: skip
    cfg["lora_parameters"] |= {k: v for k, v in over.items() if k in ("rank", "scale", "keys")}
    cfg |= {k: v for k, v in over.items() if k in ("model", "num_layers")}
    path.mkdir(parents=True, exist_ok=True)
    (path / "adapter_config.json").write_text(json.dumps(cfg))
    return path


def test_lora_mismatch(tmp_path):
    s = LoraSettings()
    assert tb.lora_mismatch(write_adapter(tmp_path / "same"), s) == []
    assert [m.split(":")[0] for m in tb.lora_mismatch(write_adapter(tmp_path / "r", rank=16), s)] == ["rank"]
    assert [m.split(":")[0] for m in tb.lora_mismatch(write_adapter(tmp_path / "k", keys=["self_attn.q_proj"]), s)] == ["keys"]
    bad = tb.lora_mismatch(write_adapter(tmp_path / "two", scale=10.0, num_layers=16), s)
    assert [m.split(":")[0] for m in bad] == ["scale", "num_layers"]


def test_try5_fits_the_default_settings():
    path = REPO / "runs" / "brain2" / "try5" / "best"
    if not (path / "adapter_config.json").exists():
        pytest.skip("try 5 adapter not here")
    assert tb.lora_mismatch(path, LoraSettings.from_config(load_config(DEFAULT_CONFIG)["brain"])) == []


# ---------------------------------------------------------------------------- main() end to end, no model


class FakeTok:
    def apply_chat_template(self, messages, tokenize=False):
        return " ".join(m["content"] for m in messages)

    def encode(self, text):
        return text.split()


class FakeMlx:
    """Stands in for MlxRanker. In these tests an adapter's adapters.safetensors holds only the vessel id it answers."""

    def __init__(self, model, adapter_path=None):
        self.load_adapter_weights(adapter_path)

    def load_adapter_weights(self, path):
        self.vid = (Path(path) / "adapters.safetensors").read_text()

    def rank(self, prompt):
        return Picks(self.vid).rank(prompt)


def answering(path, vid: str):
    """A fake adapter folder with the default LoRA settings that always answers `vid`."""
    (write_adapter(path) / "adapters.safetensors").write_text(vid)
    return path


# safe, safe, safe, delta (another ship), delta (no ship), automatic
MAIN_DEV = [record(1), record(2), record(3), record(4, "V1"), record(5, NO_SHIP), automatic(6)]


def run_main(monkeypatch, tmp_path, argv: list[str], answers: dict[int, str]):
    """scripts/train_brain2.py main() with a fake course, trainer, tokenizer and ranker. answers: step -> the vessel
    id that checkpoint answers (the last step is also the final adapter). Returns (summary, gates, train calls)."""
    for d, k in ((LAYOUT, "age"), (LAYOUT, "notebook_last"), (tb.RANK, "on"), (tb.NOTE_RULE, "on")):
        monkeypatch.setitem(d, k, d[k])  # main() sets these; put them back afterwards
    calls = []

    def train(kept, work, s, epochs=1.0, resume_from=None):
        calls.append({"n": len(kept), "epochs": epochs, "resume_from": resume_from})
        adapter = write_adapter(Path(work) / "adapter")
        for step, vid in answers.items():
            (adapter / f"{step:07d}_adapters.safetensors").write_text(vid)
        (adapter / "adapters.safetensors").write_text(answers[max(answers)])
        return {"adapter": str(adapter), "iters": max(answers)}

    course = SimpleNamespace(handbook="hb", history={"train": history(4, 12), "dev": MAIN_DEV}.get)
    fake_transformers = types.ModuleType("transformers")
    fake_transformers.AutoTokenizer = SimpleNamespace(from_pretrained=lambda model: FakeTok())
    monkeypatch.setitem(sys.modules, "transformers", fake_transformers)
    monkeypatch.setattr(ranker_module, "MlxRanker", FakeMlx)
    monkeypatch.setattr(tb, "REPO", tmp_path)
    monkeypatch.setattr(tb, "load_config", lambda path: {"brain": {}, "seeds": {"global": 7}})
    monkeypatch.setattr(tb, "Course", SimpleNamespace(from_config=lambda cfg: course))
    monkeypatch.setattr(tb, "train_adapter", train)
    monkeypatch.setattr(sys, "argv", ["train_brain2.py", "--name", "x", "--pick-n", "1", "--obey-n", "2", *argv])
    assert tb.main() == 0
    out = tmp_path / "runs" / "brain2" / "x"
    return json.loads((out / "summary.json").read_text()), json.loads((out / "gates.json").read_text()), calls


def test_main_t2_pick_all_start_from_and_reference(monkeypatch, tmp_path):
    answering(tmp_path / "ref", "V1")  # the reference (and start) adapter always takes the second ship
    argv = ["--shuffle", "--rank", "--age", "--delta-only", "--start-from", "ref", "--epochs", "3", "--pick", "all",
            "--save-every", "2", "--reference", "ref"]  # fmt: skip
    summary, gates, calls = run_main(monkeypatch, tmp_path, argv, {2: "V0", 4: "V1", 6: "V0"})
    assert calls == [{"n": 4, "epochs": 3.0, "resume_from": tmp_path / "ref"}]  # the 4 delta emails, from the adapter
    # V0 everywhere: 3 safe right + the automatic one = 4 of 6. Steps 2 and 6 tie on all and on delta: step 2.
    assert (gates["step"], summary["chosen_step"], gates["R1_dev_sorted"], gates["R2_dev_shuffled"]) == (2, 2, 66.7, 66.7)
    assert [("shuffled" in ev) for ev in summary["evals"]] == [True, False, False]  # only the chosen one
    assert gates["delta_sorted"] == {"n": 2, "right": 0, "pct": 0.0, "range95": list(wilson(0, 2))}
    assert gates["safe_sorted"] == gates["safe_shuffled"] == {"n": 3, "right": 3, "pct": 100.0, "range95": list(wilson(3, 3))}
    assert {"R1_dev_sorted", "R2_dev_shuffled", "R3_obey", "R4_fooled", "pass"} <= set(gates)  # old fields stay
    ref = gates["references"]
    assert [(r["adapter"], r["R1_dev_sorted"], r["delta_sorted"]["right"], r["safe_sorted"]["right"]) for r in ref] == [
        ("ref", 33.3, 1, 0)]  # fmt: skip
    assert ref[0]["layout"] == {"rank_column": True, "age_column": True, "notebook_block": False, "notebook_last": False}
    assert summary["references"][0]["layout"] == ref[0]["layout"]


def test_main_without_the_new_flags_runs_as_before(monkeypatch, tmp_path):
    summary, gates, calls = run_main(monkeypatch, tmp_path, ["--shuffle", "--save-every", "2"], {2: "V1", 4: "V0", 6: "V0"})
    assert calls == [{"n": 16, "epochs": 2, "resume_from": None}]  # every old email, no start adapter
    assert all("shuffled" in ev for ev in summary["evals"])  # every checkpoint gets both dev checks, as before
    assert (gates["step"], gates["pick_rule"], gates["references"]) == (4, "r1", [])
    assert gates["pick_note"].startswith("no checkpoint passes r1")
