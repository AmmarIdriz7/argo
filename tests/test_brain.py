"""Brain training (argo.models.brain), V2 and V4b with fake rankers and a fake trainer. No model loads here."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from argo import schemas as s
from argo.models.brain import (
    LoraSettings,
    checkpoint_dir,
    checkpoints,
    lora_command,
    mix,
    replay_sample,
    train_adapter,  # fmt: skip
)
from argo.models.system_v2 import V2System
from argo.models.system_v4b import V4bSystem
from argo.models.train import Example
from test_prompt import request


class FakeRanker:
    def __init__(self, adapter=None, order=None):
        self.adapter = adapter
        self.order = order
        self.closed = False
        self.prompts = []

    def rank(self, prompt):
        self.prompts.append(prompt)
        labels = list(prompt.options)
        return self.order if self.order else labels

    def close(self):
        self.closed = True


def history(n: int) -> list[s.HistoryRecord]:
    out = []
    for i in range(n):
        r = request().model_copy(update={"request_id": f"REQ-H{i:04d}", "week": None})
        out.append(s.HistoryRecord(request=r, chosen="AB-07"))
    return out


def fb(r: s.Request, correct: str) -> s.Feedback:
    return s.Feedback(request_id=r.request_id, accepted=False, correct=correct, message=f"No. Take {correct}.")


# ------------------------------------------------------------------ brain.py


def test_lora_command_keeps_b1a_limits(tmp_path):
    cmd = lora_command(LoraSettings(), tmp_path / "d", tmp_path / "a", 100, tmp_path / "c.yaml", python="py")
    joined = " ".join(cmd)
    for flag in ("--batch-size 1", "--max-seq-length 1024", "--num-layers 8", "--grad-checkpoint", "--mask-prompt"):
        assert flag in joined
    assert cmd[1].endswith("scripts/mlx_lora.py") and "guard.py" not in joined  # no second guard (lock deadlock)
    with pytest.raises(ValueError):
        lora_command(LoraSettings(max_seq_length=2048), tmp_path, tmp_path, 1, tmp_path / "c")
    with pytest.raises(ValueError):
        lora_command(LoraSettings(num_layers=16), tmp_path, tmp_path, 1, tmp_path / "c")


def test_resume_flag(tmp_path):
    cmd = lora_command(LoraSettings(), tmp_path, tmp_path, 5, tmp_path / "c", resume=tmp_path / "x.safetensors")
    assert cmd[cmd.index("--resume-adapter-file") + 1].endswith("x.safetensors")


def test_replay_two_per_new_and_seeded():
    new = [Example(f"N{i}", "A", "t") for i in range(3)]
    hist = [Example(f"H{i}", "B", "t") for i in range(20)]
    a = replay_sample(new, hist, 2, seed=5)
    assert len(a) == 6 and len({e.request_id for e in a}) == 6 and all(e.kind == "replay" for e in a)
    assert a == replay_sample(new, hist, 2, seed=5)
    assert a != replay_sample(new, hist, 2, seed=6)
    assert len(replay_sample(new, hist[:4], 2, seed=5)) == 4  # never more than the history has
    assert sorted(e.request_id for e in mix(new, a, 1)) == sorted([e.request_id for e in new + a])


def test_train_adapter_runs_one_child(tmp_path):
    calls = []

    def runner(cmd, **kw):
        calls.append((cmd, kw))
        return subprocess.CompletedProcess(cmd, 0)

    exs = [Example(f"R{i}", "A", "p") for i in range(4)]
    res = train_adapter(exs, tmp_path / "w", LoraSettings(), epochs=2, runner=runner)
    assert len(calls) == 1 and res["iters"] == 8 and res["train"] == 4
    cmd, kw = calls[0]
    assert kw["env"]["HF_HUB_OFFLINE"] == "1" and kw["env"]["PYTHONPATH"].endswith("src")
    assert json.loads((tmp_path / "w" / "lora_config.yaml").read_text())["lora_parameters"]["rank"] == 8
    assert (tmp_path / "w" / "data" / "train.jsonl").exists()

    def failing(cmd, **kw):
        return subprocess.CompletedProcess(cmd, 137)

    with pytest.raises(RuntimeError):
        train_adapter(exs, tmp_path / "w2", LoraSettings(), runner=failing)


def test_checkpoint_dirs(tmp_path):
    (tmp_path / "0000200_adapters.safetensors").write_bytes(b"w200")
    (tmp_path / "0000400_adapters.safetensors").write_bytes(b"w400")
    (tmp_path / "adapter_config.json").write_text("{}")
    assert checkpoints(tmp_path) == [200, 400]
    d = checkpoint_dir(tmp_path, 200)
    assert (d / "adapters.safetensors").read_bytes() == b"w200" and (d / "adapter_config.json").exists()


# ------------------------------------------------------------------ V2


def test_v2_decides_with_same_prompt_as_v1():
    v2 = V2System(ranker=FakeRanker(order=["B", "A", "N"]))
    v2.start("Handbook text.", [], [], [])
    d = v2.decide(request())
    assert d.ranking == ["AB-09", "AB-07", s.NO_SHIP] and d.system == "V2"
    assert "Notebook:" not in v2.ranker.prompts[0].text


def test_v2_needs_an_adapter(tmp_path):
    with pytest.raises(FileNotFoundError):
        V2System(adapter=tmp_path / "missing").start("hb", [], [], [])


# ------------------------------------------------------------------ V4b


class FakeTrainer:
    def __init__(self):
        self.calls = []

    def __call__(self, examples, out_dir, settings, epochs=1.0, resume_from=None):
        self.calls.append({"examples": list(examples), "out": Path(out_dir), "resume": resume_from})
        return {"adapter": str(out_dir / "adapter"), "seconds": 1.0}


def v4b(replay=True, every=1):
    trainer, loaded = FakeTrainer(), []

    def loader(path):
        loaded.append(path)
        return FakeRanker(path)

    sys = V4bSystem(ranker=FakeRanker("v2"), adapter="v2", replay=replay, work_dir=Path("/tmp/none"),
                    retrain_every=every, seed=2, trainer=trainer, loader=loader)  # fmt: skip
    sys.start("hb", history(30), [], [])
    return sys, trainer, loaded


def stream(sys, n: int, correct: str = "AB-09"):
    for i in range(n):
        r = request().model_copy(update={"request_id": f"REQ-S{i:04d}"})
        sys.decide(r)
        sys.learn(r, fb(r, correct))


def test_v4b_replay_trains_on_new_plus_two_old_each():
    sys, trainer, loaded = v4b(replay=True)
    first = sys.ranker
    stream(sys, 4)
    sys.decide(request().model_copy(update={"request_id": "REQ-PROBE"}))  # an exam email: decide only
    sys.end_week(1)
    assert first.closed  # inference model freed before training
    call = trainer.calls[0]
    kinds = [e.kind for e in call["examples"]]
    assert kinds.count("real") == 4 and kinds.count("replay") == 8
    assert {e.label for e in call["examples"] if e.kind == "real"} == {"B"}  # the person's final answer
    assert "REQ-PROBE" not in {e.request_id for e in call["examples"]}
    assert call["resume"] == "v2"
    assert loaded == [str(Path("/tmp/none/week01/adapter"))]
    ev = sys.train_events()
    assert ev[0]["week"] == 1 and ev[0]["examples"] == 12 and ev[0]["new"] == 4 and ev[0]["replay"] == 8
    assert sys.train_events() == []
    assert sys.brain_changes and sys.name == "V4b-replay"
    # next week continues from the new adapter, only the new week's emails
    stream(sys, 2)
    sys.end_week(2)
    assert trainer.calls[1]["resume"] == str(Path("/tmp/none/week01/adapter"))
    assert [e.kind for e in trainer.calls[1]["examples"]].count("real") == 2


def test_v4b_no_replay_uses_new_emails_only():
    sys, trainer, _ = v4b(replay=False)
    stream(sys, 3)
    sys.end_week(1)
    assert [e.kind for e in trainer.calls[0]["examples"]] == ["real"] * 3
    assert sys.name == "V4b-no-replay"


def test_v4b_every_two_weeks_keeps_emails_until_the_retrain():
    sys, trainer, _ = v4b(every=2)
    stream(sys, 2)
    sys.end_week(1)
    assert trainer.calls == []
    stream(sys, 3)
    sys.end_week(2)
    assert [e.kind for e in trainer.calls[0]["examples"]].count("real") == 5


def test_v4b_replay_is_seeded():
    a, ta, _ = v4b()
    b, tb, _ = v4b()
    for x in (a, b):
        stream(x, 3)
        x.end_week(1)
    assert [e.request_id for e in ta.calls[0]["examples"]] == [e.request_id for e in tb.calls[0]["examples"]]


def test_v4b_keeps_old_adapter_when_training_fails():
    sys, _, loaded = v4b()

    def boom(*a, **k):
        raise RuntimeError("guard killed")

    sys.trainer = boom
    stream(sys, 2)
    sys.end_week(1)
    assert loaded == ["v2"] and sys.ranker is not None
    assert "error" in sys.train_events()[0]


def test_registered_in_the_system_table():
    from argo.eval.systems import SYSTEMS, make_system

    cfg = {"seeds": {"global": 1, "replay": 2}, "brain": {"retrain_every_weeks": 2}}
    for name in ("V2", "V4b-replay", "V4b-no-replay"):
        assert name in SYSTEMS
        sys = make_system(name, None, cfg, ranker=FakeRanker())
        assert sys.name == name
    assert make_system("V4b-replay", None, cfg, ranker=FakeRanker()).retrain_every == 2
