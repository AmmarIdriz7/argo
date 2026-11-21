"""V4c and V4c-move with a fake ranker and a fake trainer (never loads a model), plus the model ask callables."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

from argo.context.librarian import Item, LlmLibrarian
from argo.context.notebook import Notebook
from argo.context.router import LlmRouter
from argo.models.llm_ask import librarian_ask, parse_librarian_prompt, router_ask
from argo.models.system_v4c import MOVE_COPIES, V4cMoveSystem, V4cSystem, start_adapter
from argo.schemas import Document, Feedback, HistoryRecord
from test_contracts import T
from test_system_notebook import CLOSE, HANDBOOK, alex_request, day, news, rades_request


class FakeRanker:
    """Takes the first label, or `pick(prompt_text)` when given; keeps every prompt; can be closed."""

    name = "fake"

    def __init__(self, adapter=None, pick=None):
        self.adapter = adapter
        self.pick = pick
        self.prompts = []
        self.closed = False

    def rank(self, prompt):
        self.prompts.append(prompt.text)
        labels = list(prompt.options) if hasattr(prompt, "options") else list(prompt.labels)
        first = self.pick(prompt.text) if self.pick else None
        return [first, *[x for x in labels if x != first]] if first in labels else labels

    def close(self):
        self.closed = True


class FakeTrainer:
    def __init__(self):
        self.calls = []

    def __call__(self, examples, out_dir, settings, epochs=1.0, resume_from=None):
        self.calls.append({"examples": list(examples), "resume": resume_from})
        return {"adapter": str(Path(out_dir) / "adapter"), "seconds": 1.0}


def make(cls=V4cSystem, tmp=Path("/tmp/none"), n_history=10):
    trainer, loaded = FakeTrainer(), []

    def loader(path):
        loaded.append(path)
        return FakeRanker(path)

    s = cls(ranker=FakeRanker("start"), adapter_path="start", work_dir=tmp, seed=2, trainer=trainer, loader=loader)
    hb = Document(doc_id="DOC-001", available_at=T - timedelta(days=200), kind="handbook",
                  title="Argo Bulk chartering handbook v1", text="How we choose a ship. Quote the best one.")  # fmt: skip
    hist = [HistoryRecord(request=rades_request(f"REQ-0{i:04d}", at=T - timedelta(days=60)), chosen="AB-07")
            for i in range(n_history)]  # fmt: skip
    s.start(HANDBOOK, hist, [hb], [])
    s.notebook_events()
    return s, trainer, loaded


def fb(r, correct="AB-09", msg="No. Take Vasa Trader.", accepted=False):
    return Feedback(request_id=r.request_id, accepted=accepted, correct=correct, message=msg)


def test_routes_and_trains_every_email_with_replay():
    s, trainer, loaded = make()
    first = s.ranker
    rule = "Anatolia Steel only takes ships of 15 years or younger, Hanse Pioneer is from 2009. Take Elbe Bright."
    cases = [("REQ-02002", "Anatolia Steel", rule, False),  # rule
             ("REQ-02003", "Parana Grains", "No. Take Vasa Trader.", False),  # example
             ("REQ-02004", "Maghreb Milling", "Vasa is about USD 10,033 better on the voyage result.", False),  # nothing
             ("REQ-02005", "Maghreb Milling", "Good, go ahead.", True)]  # fmt: skip
    for rid, cust, msg, ok in cases:
        r = rades_request(rid, customer=cust)
        s.decide(r)
        s.learn(r, fb(r, "AB-07" if ok else "AB-09", msg, ok))
    assert s.bins == {"rule": 1, "example": 1, "nothing": 1}
    assert {e.id for e in s.notebook.active()} == {"rule-REQ-02002", "example-REQ-02003"}
    s.decide(rades_request("REQ-PROBE"))  # an exam email: decide only, never trained on
    s.end_week(1)
    assert first.closed
    ex = trainer.calls[0]["examples"]
    kinds = [e.kind for e in ex]
    assert kinds.count("real") == 4 and kinds.count("routed_example") == 1 and kinds.count("replay") == 8
    assert [e.request_id for e in ex if e.kind == "routed_example"] == ["REQ-02003"]
    assert "REQ-PROBE" not in {e.request_id for e in ex}
    assert {e.label for e in ex if e.request_id == "REQ-02004"} == {"B"}  # the person's final answer
    assert trainer.calls[0]["resume"] == "start" and loaded == [str(Path("/tmp/none/week01/adapter"))]
    ev = s.train_events()
    assert ev[0]["week"] == 1 and ev[0]["new"] == 4 and ev[0]["replay"] == 8 and ev[0]["moves"] == []
    assert s.brain_changes and s.name == "V4c"


def test_training_prompt_is_the_decide_prompt_with_notebook_lines():
    s, trainer, _ = make()
    s.begin_day(day(T, [news("NEWS-0067", T - timedelta(hours=1), CLOSE)]))
    r = alex_request()
    first = s.ranker
    s.decide(r)
    s.learn(r, fb(r, "AB-07", "ok", True))
    s.end_week(1)
    real = [e for e in trainer.calls[0]["examples"] if e.kind == "real"]
    assert real[0].text == first.prompts[-1] and "port closed" in real[0].text


def test_v4c_move_retires_an_old_used_entry_when_still_right(tmp_path):
    s, trainer, _ = make(V4cMoveSystem, tmp_path)
    s.begin_day(day(T, [news("NEWS-0067", T - timedelta(hours=1), CLOSE)]))
    for i in range(3):
        r = alex_request(f"REQ-021{i:02d}", at=T + timedelta(days=i))
        s.decide(r)
        s.learn(r, fb(r, "AB-07", "ok", True))
    s.end_week(1)  # entry only 3 days old: not moved
    assert [e.kind for e in trainer.calls[0]["examples"]].count("moved") == 0
    r = alex_request("REQ-02200", at=T + timedelta(days=15))
    s.decide(r)
    s.learn(r, fb(r, "AB-09", "Vasa is about USD 10,033 better on the voyage result."))
    s.end_week(3)
    moved = [e for e in trainer.calls[1]["examples"] if e.kind == "moved"]
    assert len(moved) == 3 * MOVE_COPIES and all("port closed" not in e.text for e in moved)
    ev = s.train_events()[-1]
    assert ev["moves"][0]["entry"] == "fact-NEWS-0067" and ev["moves"][0]["result"] == "moved to brain"
    assert s.notebook.get("fact-NEWS-0067").status == "retired"
    nb = s.notebook_events()
    assert [(x["op"], x.get("reason")) for x in nb if x["op"] == "retire"] == [("retire", "moved to brain")]
    assert json.loads((tmp_path / "moves.jsonl").read_text().splitlines()[0])["uses"] == 3


def test_v4c_move_keeps_the_entry_when_wrong_without_it(tmp_path):
    s, trainer, _ = make(V4cMoveSystem, tmp_path)
    s.loader = lambda path: FakeRanker(path, pick=lambda text: "B")  # the retrained brain picks B without help
    s.begin_day(day(T - timedelta(days=20), [news("NEWS-0067", T - timedelta(days=20), CLOSE)]))
    for i in range(3):
        r = alex_request(f"REQ-021{i:02d}", at=T + timedelta(days=i))
        s.decide(r)
        s.learn(r, fb(r, "AB-07", "ok", True))
    s.end_week(1)
    ev = s.train_events()[-1]
    assert ev["moves"][0]["result"] == "kept" and ev["moves"][0]["right_without"] == 0
    assert s.notebook.get("fact-NEWS-0067").status == "active"
    # tried once only
    r = alex_request("REQ-02300", at=T + timedelta(days=5))
    s.decide(r)
    s.learn(r, fb(r, "AB-07", "ok", True))
    s.end_week(2)
    assert s.train_events()[-1]["moves"] == []


def test_plain_v4c_never_moves():
    s, trainer, _ = make()
    s.begin_day(day(T - timedelta(days=20), [news("NEWS-0067", T - timedelta(days=20), CLOSE)]))
    for i in range(3):
        r = alex_request(f"REQ-021{i:02d}", at=T + timedelta(days=i))
        s.decide(r)
        s.learn(r, fb(r, "AB-07", "ok", True))
    s.end_week(1)
    assert s.train_events()[-1]["moves"] == [] and s.notebook.get("fact-NEWS-0067").status == "active"


def test_start_adapter_order(tmp_path):
    for name in ("nb", "v2"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "adapter_config.json").write_text("{}")
        (tmp_path / name / "adapters.safetensors").write_text("")
    assert start_adapter(str(tmp_path / "nb"), tmp_path / "v2")[1] == "notebook adapter"
    assert start_adapter(None, tmp_path / "v2") == (str(tmp_path / "v2"), "v2 adapter (notebook adapter missing)")
    assert start_adapter(None, tmp_path / "missing")[0] is None


def test_registered_in_the_system_table():
    from argo.eval.systems import SYSTEMS, make_system

    cfg = {"seeds": {"global": 1, "replay": 2}, "brain": {"retrain_every_weeks": 2}}
    for name, cls in (("V4c", V4cSystem), ("V4c-move", V4cMoveSystem)):
        assert name in SYSTEMS
        s = make_system(name, None, cfg, ranker=FakeRanker())
        assert type(s) is cls and s.name == name and s.retrain_every == 2 and s.adapter_note in s.model_desc


def test_router_ask_reads_letters():
    pick = {"No. Take X.": "B", "We do not work with Acme anymore, see the memo.": "A", "USD 100 cheaper.": "C"}
    r = FakeRanker(pick=lambda t: next(v for k, v in pick.items() if k in t))
    router = LlmRouter(router_ask(lambda: r))
    assert [router.route(m) for m in pick] == ["example", "rule", "nothing"]
    assert "Reply with one letter." in r.prompts[0]


def test_librarian_ask_keeps_and_retires():
    nb = Notebook()
    closed = nb.add("fact", CLOSE, "NEWS-0067", T)
    item = Item(source="NEWS-0076", at=T + timedelta(days=3), text="Alexandria reopens.", kind="news")
    lib = LlmLibrarian(librarian_ask(lambda: FakeRanker(pick=lambda t: "A" if "cancel" in t else "B")))
    entries, block = parse_librarian_prompt(lib.prompt(item, nb))
    assert entries == [(closed.id, closed.line())] and "Alexandria reopens." in block
    v = lib.judge(item, nb)
    assert v.keep and v.type == "fact" and v.retires == [closed.id]
    ignore = LlmLibrarian(librarian_ask(lambda: FakeRanker(pick=lambda t: "A")))
    assert not ignore.judge(item, nb).keep


def test_smoke_tier_with_fake_ranker_and_trainer(tmp_path):
    """The real course, two stream weeks, V4c-move: notebook entries, two weekly retrains, train lines in the log."""
    from argo.config import load_config
    from argo.eval.harness import play
    from argo.eval.systems import make_system
    from argo.sim.course import Course
    from argo.sim.operator import OperatorDoor

    cfg = load_config()
    course = Course.from_config(cfg)
    s = make_system("V4c-move", course, cfg, ranker=FakeRanker())
    s.work_dir, s.trainer, s.loader = tmp_path / "brain", FakeTrainer(), lambda p: FakeRanker(p)
    play(s, course, OperatorDoor(), tmp_path, "smoke", "t-v4c")
    rows = [json.loads(x) for x in (tmp_path / "log.jsonl").read_text().splitlines()]
    trains = [r for r in rows if r["kind"] == "train"]
    assert [t["week"] for t in trains] == [1, 2] and all(t["replay"] == 2 * t["new"] for t in trains)
    assert any(r["kind"] == "notebook" and r["op"] == "add" for r in rows)
    assert len(s.trainer.calls) == 2 and s.trainer.calls[1]["resume"].endswith("week01/adapter")
