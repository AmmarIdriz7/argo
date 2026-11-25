"""Weekly retraining on the delta (argo.models.system_v4b_delta, configs `brain.retrain_delta`).

docs/plans/delta-plan.md step 4: each week train only on the week's overrules, a few accepted emails of the same
customer as contrast, and replay from the history delta. Fake rankers and a fake trainer only; no model loads here.

The test week (customer, accepted?), hand-counted:
    0 Alpha no   -> overrule
    1 Alpha yes  -> contrast candidate for email 0
    2 Alpha yes  -> contrast candidate for email 0
    3 Beta  yes  -> never trained (Beta has no overrule)
    4 Beta  yes  -> never trained
    5 Gamma no   -> overrule, no accepted Gamma email, so no contrast
    6 Beta  yes  -> never trained
So: 2 overrules + 1 contrast = 3 new examples, replay 2 x 3 = 6 from the history delta, 9 examples in all.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from argo import schemas as s
from argo.config import REPO, load_config
from argo.eval.harness import Harness, RunLog
from argo.eval.systems import delta_contrast, make_system, retrain_delta
from argo.models.system_v4b import V4bSystem
from argo.models.system_v4b_delta import SKIPPED, V4bDeltaSystem
from test_brain import FakeRanker, FakeTrainer
from test_prompt import request
from test_systems_rank import RANK

WEEK =[("Alpha", False), ("Alpha", True), ("Alpha", True), ("Beta", True), ("Beta", True), ("Gamma", False),
        ("Beta", True)]  # fmt: skip
CFG = {"seeds": {"global": 1, "replay": 2}, "brain": {}}


def hist(n_delta: int = 10, n_line_a: int = 20) -> list[s.HistoryRecord]:
    """History: n_delta emails where the operator took row B (the calculator's first ship was wrong), then n_line_a
    emails where the operator took row A (the calculator was right)."""
    out = []
    for i in range(n_delta):
        r = request().model_copy(update={"request_id": f"REQ-HD{i:03d}", "week": None})
        out.append(s.HistoryRecord(request=r, chosen="AB-09"))
    for i in range(n_line_a):
        r = request().model_copy(update={"request_id": f"REQ-HA{i:03d}", "week": None})
        out.append(s.HistoryRecord(request=r, chosen="AB-07"))
    return out


def email(i: int, customer: str, week: int = 1) -> s.Request:
    return request().model_copy(update={"request_id": f"REQ-W{week}-{i:03d}", "customer": customer, "week": week})


def reply(r: s.Request, accepted: bool) -> s.Feedback:
    """Accepted: our first choice AB-07 (row A) was right. Not accepted: the operator takes AB-09 (row B)."""
    if accepted:
        return s.Feedback(request_id=r.request_id, accepted=True, correct="AB-07", message="Ok.")
    return s.Feedback(request_id=r.request_id, accepted=False, correct="AB-09", message="No. Take AB-09.")


def play_week(sys, plan=WEEK, week: int = 1) -> list[s.Request]:
    emails = [email(i, cust, week) for i, (cust, _) in enumerate(plan)]
    for r, (_, accepted) in zip(emails, plan, strict=True):
        sys.decide(r)
        sys.learn(r, reply(r, accepted))
    return emails


def delta(copies: int = 1, contrast: int = 1, replay: bool = True, every: int = 1, history=None):
    trainer, loaded = FakeTrainer(), []

    def loader(path):
        loaded.append(path)
        return FakeRanker(path)

    sys = V4bDeltaSystem(ranker=FakeRanker("v2"), adapter="v2", replay=replay, work_dir=Path("/tmp/none"),
                         retrain_every=every, seed=2, trainer=trainer, loader=loader, surprise_copies=copies,
                         delta_contrast=contrast)  # fmt: skip
    sys.start("hb", hist() if history is None else history, [], [])
    return sys, trainer, loaded


def kinds(examples) -> dict[str, int]:
    out: dict[str, int] = {}
    for e in examples:
        out[e.kind] = out.get(e.kind, 0) + 1
    return out


# ---------------------------------------------------------------------------- what is trained


def test_only_overrules_contrast_and_history_delta_are_trained():
    sys, trainer, loaded = delta()
    first = sys.ranker
    play_week(sys)
    sys.end_week(1)
    assert first.closed and loaded == [str(Path("/tmp/none/week01/adapter"))]
    ex = trainer.calls[0]["examples"]
    assert kinds(ex) == {"overrule": 2, "contrast": 1, "replay": 6}
    by_kind = {k: {e.request_id for e in ex if e.kind == k} for k in ("overrule", "contrast", "replay")}
    assert by_kind["overrule"] == {"REQ-W1-000", "REQ-W1-005"}
    assert by_kind["contrast"] <= {"REQ-W1-001", "REQ-W1-002"}  # an accepted Alpha email
    assert all(i.startswith("REQ-HD") for i in by_kind["replay"])  # replay only from the history delta
    assert not {f"REQ-W1-{i:03d}" for i in (3, 4, 6)} & {e.request_id for e in ex}  # Beta: no overrule, not trained
    assert {e.label for e in ex if e.kind == "overrule"} == {"B"}  # the operator's final choice
    assert {e.label for e in ex if e.kind == "contrast"} == {"A"}  # our accepted choice
    assert trainer.calls[0]["resume"] == "v2"
    assert sys.name == "V4b-replay" and sys.brain_changes


def test_counts_in_the_train_event():
    sys, _, _ = delta()
    play_week(sys)
    sys.end_week(1)
    (ev,) = sys.train_events()
    want = {"week": 1, "examples": 9, "overrules": 2, "contrast": 1, "replay": 6, "new": 3, "surprise_copies": 0,
            "retrain_delta": True, "replay_pool": 10}  # fmt: skip
    assert {k: ev[k] for k in want} == want
    assert "skipped" not in ev


def test_counts_per_week_and_next_week_resumes():
    sys, trainer, _ = delta()
    play_week(sys, week=1)
    sys.end_week(1)
    play_week(sys, [("Alpha", False), ("Beta", False), ("Beta", True)], week=2)
    sys.end_week(2)
    ev = sys.train_events()
    assert [(e["week"], e["overrules"], e["contrast"], e["replay"], e["examples"]) for e in ev] == [
        (1, 2, 1, 6, 9), (2, 2, 1, 6, 9)]  # fmt: skip
    assert trainer.calls[1]["resume"] == str(Path("/tmp/none/week01/adapter"))
    assert {e.request_id for e in trainer.calls[1]["examples"] if e.kind == "contrast"} == {"REQ-W2-002"}


def test_a_week_without_overrules_does_not_train():
    sys, trainer, loaded = delta()
    first = sys.ranker
    play_week(sys, [("Alpha", True), ("Beta", True)])
    sys.end_week(1)
    assert trainer.calls == [] and loaded == [] and sys.ranker is first and not first.closed
    (ev,) = sys.train_events()
    assert ev["skipped"] == SKIPPED and ev["examples"] == 0 and ev["overrules"] == 0 and ev["adapter"] == "v2"
    assert ev["retrain_delta"] is True
    # the accepted emails of week 1 are not kept for week 2
    play_week(sys, [("Alpha", False)], week=2)
    sys.end_week(2)
    assert kinds(trainer.calls[0]["examples"]) == {"overrule": 1, "replay": 2}


def test_surprise_copies_still_work():
    sys, trainer, _ = delta(copies=3, history=hist(n_delta=20))  # 20 old delta emails, enough for 14 replays
    play_week(sys)
    sys.end_week(1)
    ex = trainer.calls[0]["examples"]
    # 2 overrules + 2 x 2 copies + 1 contrast = 7, replay 2 x 7 = 14
    assert kinds(ex) == {"overrule": 2, "surprise_copy": 4, "contrast": 1, "replay": 14}
    assert {e.request_id for e in ex if e.kind == "surprise_copy"} == {"REQ-W1-000", "REQ-W1-005"}
    ev = sys.train_events()[0]
    assert (ev["overrules"], ev["surprise_copies"], ev["contrast"], ev["new"], ev["replay"], ev["examples"]) == (
        2, 4, 1, 3, 14, 21)  # fmt: skip


def test_delta_contrast_sets_how_many_per_overrule():
    for n, want in ((0, 0), (1, 1), (2, 2), (5, 2)):  # Alpha has 2 accepted emails
        sys, trainer, _ = delta(contrast=n)
        play_week(sys)
        sys.end_week(1)
        assert kinds(trainer.calls[0]["examples"]).get("contrast", 0) == want, n


def test_an_accepted_email_is_contrast_once_and_only_in_its_week():
    sys, trainer, _ = delta()
    play_week(sys, [("Alpha", False), ("Alpha", False), ("Alpha", True)])
    sys.end_week(1)
    assert kinds(trainer.calls[0]["examples"])["contrast"] == 1
    sys, trainer, _ = delta(every=2)  # train every 2 weeks: the accepted email of week 1 is not contrast in week 2
    play_week(sys, [("Alpha", True)], week=1)
    sys.end_week(1)
    play_week(sys, [("Alpha", False)], week=2)
    sys.end_week(2)
    assert len(trainer.calls) == 1 and kinds(trainer.calls[0]["examples"]) == {"overrule": 1, "replay": 2}


def test_replay_is_capped_by_the_history_delta():
    sys, trainer, _ = delta(history=hist(n_delta=4))
    play_week(sys)
    sys.end_week(1)
    assert kinds(trainer.calls[0]["examples"])["replay"] == 4 and sys.train_events()[0]["replay_pool"] == 4


def test_no_replay_version_trains_overrules_and_contrast_only():
    sys, trainer, _ = delta(replay=False)
    play_week(sys)
    sys.end_week(1)
    assert kinds(trainer.calls[0]["examples"]) == {"overrule": 2, "contrast": 1}
    assert sys.name == "V4b-no-replay"


def test_seeded():
    runs = []
    for _ in range(2):
        sys, trainer, _ = delta()
        play_week(sys)
        sys.end_week(1)
        runs.append([(e.request_id, e.kind) for e in trainer.calls[0]["examples"]])
    assert runs[0] == runs[1]


# ---------------------------------------------------------------------------- switch off: as before


def test_switch_off_is_the_old_v4b():
    for cfg in (CFG, {**CFG, "brain": {"retrain_delta": False}}):
        sys = make_system("V4b-replay", None, cfg, ranker=FakeRanker("v2"))
        assert type(sys) is V4bSystem and not retrain_delta(cfg)
    old = make_system("V4b-replay", None, CFG, ranker=FakeRanker("v2"))
    direct = V4bSystem(ranker=FakeRanker("v2"), adapter=old.adapter, replay=True, work_dir=old.work_dir, seed=2)
    got = []
    for sys in (old, direct):
        trainer = FakeTrainer()
        sys.trainer, sys.loader = trainer, lambda p: FakeRanker(p)
        sys.start("hb", hist(), [], [])
        play_week(sys)
        sys.end_week(1)
        got.append([(e.request_id, e.label, e.kind) for e in trainer.calls[0]["examples"]])
    assert got[0] == got[1]
    # every email of the week once, 2 random emails of all history/train each (also line-A ones)
    assert [k for _, _, k in got[0]].count("real") == 7 and [k for _, _, k in got[0]].count("replay") == 14
    ev = old.train_events()[0]
    assert not {"retrain_delta", "overrules", "contrast", "replay_pool", "skipped"} & set(ev)


def test_switch_on_through_the_config():
    cfg = {**CFG, "brain": {"retrain_delta": True, "delta_contrast": 0}}
    sys = make_system("V4b-replay", None, cfg, ranker=FakeRanker("v2"))
    assert type(sys) is V4bDeltaSystem and sys.delta_contrast == 0 and sys.name == "V4b-replay"
    assert delta_contrast(cfg) == 0 and delta_contrast(CFG) == 1
    assert type(make_system("V4b-no-replay", None, cfg, ranker=FakeRanker("v2"))) is V4bDeltaSystem


def test_the_run_log_says_what_was_used(tmp_path):
    sys, _, _ = delta()
    h = Harness(sys, None, None, RunLog(tmp_path / "log.jsonl"))
    play_week(sys, week=1)
    sys.end_week(1)
    h._drain()
    play_week(sys, [("Beta", True)], week=2)
    sys.end_week(2)
    h._drain()
    rows = [json.loads(x) for x in (tmp_path / "log.jsonl").read_text().splitlines()]
    assert [r["kind"] for r in rows] == ["train", "train"]
    a, b = rows
    assert (a["retrain_delta"], a["overrules"], a["contrast"], a["replay"], a["examples"]) == (True, 2, 1, 6, 9)
    assert (b["retrain_delta"], b["overrules"], b["examples"], b["skipped"]) == (True, 0, 0, SKIPPED)


@pytest.mark.parametrize("on", [False, True])
def test_delta_examples_have_the_test_time_shape(on):
    """configs brain.prompt_rank: overrule, contrast and replay examples show the money rank column only when on,
    and the overrule's training text is exactly the prompt the model answered."""
    sys = make_system("V4b-replay", None, {**CFG, "brain": {"retrain_delta": True, "prompt_rank": on}},
                      ranker=FakeRanker("v2"))  # fmt: skip
    trainer = FakeTrainer()
    sys.trainer, sys.loader = trainer, lambda p: FakeRanker(p)
    sys.start("hb", hist(), [], [])
    ranker = sys.ranker
    play_week(sys, [("Alpha", False), ("Alpha", True)])
    sys.end_week(1)
    ex = trainer.calls[0]["examples"]
    assert kinds(ex) == {"overrule": 1, "contrast": 1, "replay": 4}
    assert all((RANK in e.text) is on for e in ex)
    assert next(e for e in ex if e.kind == "overrule").text == ranker.prompts[0].text


# ---------------------------------------------------------------------------- the config and the count script


def test_the_config_loads():
    cfg = load_config(REPO / "configs" / "ext_v4b_delta.yaml")
    base = load_config(REPO / "configs" / "ext_r.yaml")
    brain = cfg["brain"]
    assert brain["retrain_delta"] is True and brain["delta_contrast"] == 1 and brain["work_subdir"] == "ext-1-v4b-delta"
    assert brain["v2_adapter"] == base["brain"]["v2_adapter"] == "runs/brain2/try5/best"
    assert brain.get("prompt_layout") == base["brain"].get("prompt_layout") and brain["prompt_rank"] is True
    changed = {k for k in brain if brain[k] != base["brain"].get(k)}
    assert changed == {"retrain_delta", "delta_contrast", "work_subdir"}
    assert {k for k in cfg if cfg[k] != base.get(k)} == {"brain"}
    sys = make_system("V4b-replay", None, cfg, ranker=FakeRanker("v2"))
    assert type(sys) is V4bDeltaSystem and sys.surprise_copies == 1 and sys.replay_per_new == 2
    assert sys.work_dir == REPO / "runs" / "brain" / "ext-1-v4b-delta" / "v4b-replay"


def load_script():
    spec = importlib.util.spec_from_file_location("v4b_delta_counts", REPO / "scripts" / "v4b_delta_counts.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FakeCourse:
    handbook = "hb"

    def __init__(self, emails):
        self.emails = {r.request_id: r for r in emails}

    def history(self, split):
        return hist()

    def request(self, rid):
        return self.emails[rid]


def test_count_script_replays_a_log_and_estimates_the_time(tmp_path):
    mod = load_script()
    emails = [email(i, cust) for i, (cust, _) in enumerate(WEEK)]
    rows = [{"kind": "feedback", "request_id": r.request_id, "accepted": acc, "final": "AB-07" if acc else "AB-09",
             "message": "x"} for r, (_, acc) in zip(emails, WEEK, strict=True)]  # fmt: skip
    rows += [{"kind": "end_week", "week": 1}, {"kind": "end_week", "week": 2}]
    cfg = {**CFG, "brain": {"retrain_delta": True}}
    sys = make_system("V4b-replay", None, cfg, ranker=mod.NoRanker())
    events = mod.count_weeks(sys, FakeCourse(emails), rows)
    assert [(e["week"], e["overrules"], e["contrast"], e["replay"], e["examples"]) for e in events] == [
        (1, 2, 1, 6, 9), (2, 0, 0, 0, 0)]  # fmt: skip
    # reference run: 60 minutes; 2 trainings of 100 examples, 80 s each of which 70 s in the child
    ref = tmp_path / "ref"
    ref.mkdir()
    (ref / "config.json").write_text(json.dumps({"started": "2026-11-24T08:00:00+00:00",
                                                 "finished": "2026-11-24T09:00:00+00:00"}))  # fmt: skip
    t = {"kind": "train", "examples": 100, "seconds": 80.0, "train_seconds": 70.0}
    (ref / "log.jsonl").write_text(json.dumps(t) + "\n" + json.dumps(t) + "\n")
    est = mod.time_estimate(events, ref)
    # 0.7 s per example, 10 s reload; one week trains 9 examples: (9 x 0.7 + 10) / 60 = 0.27 min
    assert (est["seconds_per_example"], est["reload_seconds_per_week"], est["reference_answering_minutes"]) == (
        0.7, 10.0, 57.3)  # fmt: skip
    assert est["training_minutes"] == 0.3 and est["estimated_minutes"] == 57.6
