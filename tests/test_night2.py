"""docs/plans/night-23nov.md: the four quick fixes and the tools of the night. No model loads here.

fix 1  the note rule (only notes about this email)
fix 2  every surprise is used several times in the weekly retraining
fix 3  the exceptions are used several times in training
fix 4  the notebook block last, an age column
plus: near misses, config files that build on another one, the check script, the choice and the morning table.
"""

from __future__ import annotations

import importlib.util
import json
import random
from datetime import timedelta
from pathlib import Path

import pytest

from argo.config import REPO, load_config
from argo.context.librarian import Item
from argo.context.router import route_names
from argo.models.prompt import build_prompt, set_layout
from argo.models.system_notebook import NOTE_RULE, NotebookKeeper, about, names_of
from argo.models.system_v4b import V4bSystem
from argo.models.train2 import (
    NEAR,
    NEAR_MIX,
    STAYS,
    Fake2,
    Obey2,
    exceptions,
    fake2,
    shown_lines,
)
from argo.schemas import NO_SHIP, Feedback, HistoryRecord
from test_brain import FakeRanker as BrainRanker
from test_brain import FakeTrainer, history
from test_contracts import T, make_cargo, make_quote, make_request
from test_prompt import request
from test_system_notebook import CLOSE, HANDBOOK, FakeRanker, alex_request, rades_request


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(autouse=True)
def switches_off():
    """The switches are module globals: every test leaves them off."""
    yield
    NOTE_RULE["on"] = False
    set_layout()


def three_ships(i: int = 1, chosen: str = "V0") -> HistoryRecord:
    """Three ships named Ship 0..2 (all built 2009, with a scrubber); the person chose `chosen`."""
    table = [make_quote(label="ABC"[k], vid=f"V{k}").model_copy(update={"name": f"Ship {k}", "nickname": f"S{k}xx"})
             for k in range(3)]  # fmt: skip
    return HistoryRecord(request=make_request(request_id=f"REQ-0{i:04d}", table=table), chosen=chosen)


# ---------------------------------------------------------------------------- config files that build on another


def test_config_extends_merges_key_by_key(tmp_path):
    (tmp_path / "base.yaml").write_text("a: 1\nbrain: {x: 1, y: 2}\n")
    (tmp_path / "child.yaml").write_text("extends: base.yaml\nbrain: {y: 3, z: 4}\n")
    assert load_config(tmp_path / "child.yaml") == {"a": 1, "brain": {"x": 1, "y": 3, "z": 4}}
    assert load_config(tmp_path / "base.yaml") == {"a": 1, "brain": {"x": 1, "y": 2}}


def test_the_run_configs_of_the_night():
    from argo.eval.systems import apply_prompt_options, surprise_copies

    base = load_config(REPO / "configs" / "ext_r.yaml")
    n6b = load_config(REPO / "configs" / "ext_n6b.yaml")
    assert n6b["data"] == base["data"] and n6b["brain"]["v2_adapter"] == base["brain"]["v2_adapter"]
    assert n6b["brain"]["notebook_adapter"] == "runs/brain2/try6b/best" and n6b["brain"]["work_subdir"] == "ext-1-n6b"
    assert apply_prompt_options(n6b) == {"note_rule": True, "notebook_last": False, "age": False}
    t8 = load_config(REPO / "configs" / "seed2_t8.yaml")
    assert t8["data"]["dir"] == "data/worlds/ext-seed2"
    assert apply_prompt_options(t8) == {"note_rule": True, "notebook_last": True, "age": True}
    s10 = load_config(REPO / "configs" / "ext_s10.yaml")
    assert surprise_copies(s10) == 10 and surprise_copies(base) == 1
    assert apply_prompt_options(s10) == {"note_rule": False, "notebook_last": False, "age": False}  # the old prompt
    work = {load_config(p)["brain"]["work_subdir"] for p in (REPO / "configs").glob("*_*.yaml")
            if "brain" in load_config(p) and "work_subdir" in load_config(p)["brain"]}  # fmt: skip
    assert {"ext-1-r", "ext-1-n6b", "ext-1-s10", "ext-1-t8", "ext-1-n6b-s10", "ext-1-t8-s10"} <= work  # no shared folder


# ---------------------------------------------------------------------------- fix 4: notebook last, age column


def test_layout_off_is_the_old_prompt_and_on_moves_the_block_and_adds_the_age():
    r = alex_request()
    old = build_prompt(r, HANDBOOK, ["[fact] a note"]).text
    assert old.index("Notebook:") < old.index("Email from") and "| age |" not in old
    set_layout(notebook_last=True, age=True)
    new = build_prompt(r, HANDBOOK, ["[fact] a note"])
    assert new.text.index("Notebook:") > new.text.index("Ships that can do it")
    assert new.text.endswith("Notebook:\n- [fact] a note\n\nReply with one letter.")
    assert "label | ship | size | built | age | scrubber" in new.text
    age = r.received_at.year - r.table[0].build_year
    assert f"| supra | 2009 | {age} | yes |" in new.text
    assert new.options == build_prompt(r, HANDBOOK).options
    set_layout()
    assert build_prompt(r, HANDBOOK, ["[fact] a note"]).text == old


# ---------------------------------------------------------------------------- fix 1: the note rule


def keeper(rule: bool) -> NotebookKeeper:
    k = NotebookKeeper(handbook=HANDBOOK, note_rule=rule)
    for r in (alex_request(), rades_request()):
        k.see(r)
    k.file([Item("NEWS-0067", T - timedelta(days=2), CLOSE, "news"),
            Item("DOC-005", T - timedelta(days=1), "From today, deduct the carbon cost in every voyage result.", "memo",
                 "Memo: carbon cost")])  # fmt: skip
    return k


def test_note_rule_hides_a_note_about_another_port_and_keeps_a_general_one():
    ids = lambda k, r: [e.id for e in k.select(r)]  # noqa: E731
    assert ids(keeper(True), alex_request()) == ["fact-NEWS-0067", "rule-DOC-005"]  # Alexandria is on this voyage
    assert ids(keeper(True), rades_request()) == ["rule-DOC-005"]  # the closure names a port of another email
    assert ids(keeper(False), rades_request()) == ["fact-NEWS-0067", "rule-DOC-005"]  # as before the rule


def test_about_matches_whole_words_only():
    assert not about("deduct CO2 for the tonnes of fuel burnt", {"onne"})  # port Onne is not in 'tonnes'
    assert not about("Argo Bulk trades in the Med", {"rades"})
    assert about("Onne: port closed after a strike.", {"onne"}) and about("ship AB-07 is sold", {"ab-07"})
    assert about("Rio Grande (BRRIG) closed", {"rio grande"}) and not about("anything", set())


def test_note_rule_shows_a_note_that_names_nothing_we_know():
    k = keeper(True)
    k.file([Item("NEWS-0900", T - timedelta(hours=5), "Port Velmora closed after a strike.", "news")])
    assert "fact-NEWS-0900" in [e.id for e in k.select(rades_request())]  # Velmora is in no email so far: shown
    k.see(make_request(request_id="REQ-09000", port_names={"XVLM": "Velmora"}, cargo=make_cargo(load_port="XVLM")))
    assert "fact-NEWS-0900" not in [e.id for e in k.select(rades_request())]  # now Velmora is a known port


def test_note_rule_is_read_from_the_switch_and_the_system_feeds_the_names():
    from argo.eval.systems import make_system
    from argo.models.system_notebook import V4aSystem

    assert NotebookKeeper().note_rule is False
    s = make_system("V4a", None, {"seeds": {"global": 1}, "brain": {"note_rule": True}}, ranker=FakeRanker())
    assert isinstance(s, V4aSystem) and NOTE_RULE["on"]
    s.start(HANDBOOK, [HistoryRecord(request=alex_request(), chosen="AB-07")], [], [])
    assert s.keeper.note_rule and "alexandria" in s.keeper.known and "nile flour" in s.keeper.known


def test_shown_lines_drops_a_made_up_line_about_someone_else_only_with_the_rule():
    r = alex_request()
    far, own = "[rule] Memo: we do not offer any ship to Kestrel Trading.", "[rule] Nile Flour does not accept the ship Hanse Pioneer."
    assert shown_lines(far, r, ["real 1", "real 2"], rule=False) == [far, "real 1", "real 2"]
    assert shown_lines(far, r, ["real 1", "real 2"], rule=True) == ["real 1", "real 2"]
    assert shown_lines(own, r, ["a", "b", "c", "d", "e"], rule=True) == [own, "a", "b", "c", "d"]


# ---------------------------------------------------------------------------- near misses


@pytest.mark.parametrize("what", NEAR)
def test_a_near_miss_names_the_email_and_keeps_the_answer(what):
    rec = three_ships()
    fk = fake2(rec.request, "V0", what, random.Random(3))
    assert (fk.kind, fk.choice, fk.changes) == ("near", "V0", False) and fk.kind in STAYS
    assert about(fk.line, names_of(rec.request))  # the note rule shows it
    assert Obey2(rec, fk).follows("V0") and not Obey2(rec, fk).follows("V1")


def test_near_miss_details_by_hand():
    rec, rng = three_ships(), random.Random(0)
    age = rec.request.received_at.year - 2009
    limit = int(fake2(rec.request, "V0", "near:age", rng).line.split(" of ")[1].split()[0])
    assert age <= limit <= age + 3  # the chosen ship is young enough
    assert "Ship 0" not in fake2(rec.request, "V0", "near:ship", rng).line  # another ship of the table
    line = fake2(rec.request, "V0", "near:customer", rng).line
    assert "Ship 0" in line and "Maghreb Milling" not in line  # another customer refuses the chosen ship
    assert "does not accept the ship" in fake2(rec.request, "V0", "near:scrubber", rng).line  # V0 has a scrubber: falls back
    assert route_names(rec.request) not in fake2(rec.request, "V0", "near:route", rng).line
    none = fake2(rec.request, NO_SHIP, "near:age", rng)  # the answer is no ship: still a note about a table ship
    assert none.choice == NO_SHIP and "does not accept the ship Ship" in none.line


def test_closed_route_is_the_changing_twin_of_the_route_near_miss():
    rec = three_ships()
    fk = fake2(rec.request, "V0", "closed_route", random.Random(0))
    assert (fk.choice, fk.changes) == (NO_SHIP, True)
    assert fk.line.startswith(f"[rule] Maghreb Milling ({route_names(rec.request)}): a port on this voyage is closed")


def test_near_mix_has_no_far_distractors():
    assert len(NEAR_MIX) == 92 and not any(k.startswith("distractor") for k in NEAR_MIX)
    assert sum(k.startswith("near:") for k in NEAR_MIX) == 32 and {k for k in NEAR_MIX if k.startswith("near:")} == set(NEAR)
    assert NEAR_MIX.count("closed_route") == NEAR_MIX.count("near:route") == 6


# ---------------------------------------------------------------------------- fix 3: exceptions


def test_exceptions_are_the_emails_where_the_top_row_was_not_the_answer():
    recs = [three_ships(1, "V0"), three_ships(2, "V1"), three_ships(3, NO_SHIP), three_ships(4, "V9")]
    assert [r.request.request_id for r in exceptions(recs)] == ["REQ-00002", "REQ-00003"]  # V9 is not in the table


# ---------------------------------------------------------------------------- fix 2: every surprise several times


def v4b(copies: int):
    trainer = FakeTrainer()
    s = V4bSystem(ranker=BrainRanker("v2"), adapter="v2", replay=True, work_dir=Path("/tmp/none"), seed=2,
                  trainer=trainer, loader=lambda p: BrainRanker(p), surprise_copies=copies)  # fmt: skip
    s.start("hb", history(200), [], [])
    for i, accepted in enumerate([False, True, False, True, True]):
        r = request().model_copy(update={"request_id": f"REQ-S{i:04d}"})
        s.decide(r)
        s.learn(r, Feedback(request_id=r.request_id, accepted=accepted, correct="AB-09", message="x"))
    s.end_week(1)
    return trainer.calls[0]["examples"], s.train_events()[0]


def test_v4b_uses_a_corrected_email_ten_times_and_keeps_two_old_per_example():
    examples, ev = v4b(10)
    kinds = [e.kind for e in examples]
    assert kinds.count("real") == 5 and kinds.count("surprise_copy") == 18 and kinds.count("replay") == 46
    assert {e.request_id for e in examples if e.kind == "surprise_copy"} == {"REQ-S0000", "REQ-S0002"}
    assert (ev["new"], ev["surprise_copies"], ev["replay"], ev["examples"]) == (5, 18, 46, 69)


def test_v4b_one_copy_is_the_old_behaviour():
    examples, ev = v4b(1)
    assert [e.kind for e in examples].count("real") == 5 and ev["surprise_copies"] == 0 and ev["replay"] == 10


def test_v4c_copies_a_surprise_and_counts_it_for_replay(tmp_path):
    from test_system_v4c import fb, make

    s, trainer, _ = make(tmp=tmp_path, n_history=40)
    s.surprise_copies = 10
    r = rades_request("REQ-02100")
    s.decide(r)
    s.learn(r, fb(r, correct="AB-09", msg="OK", accepted=True))
    r2 = rades_request("REQ-02101")
    s.decide(r2)
    s.learn(r2, fb(r2, correct="AB-09", msg="No. Take Vasa Trader.", accepted=False))
    s.end_week(1)
    ev = s.train_events()[0]
    kinds = [e.kind for e in trainer.calls[0]["examples"]]
    assert kinds.count("surprise_copy") == 9 and ev["surprise_copies"] == 9 and ev["new"] == 2
    assert ev["replay"] == 2 * (2 + 9)


# ---------------------------------------------------------------------------- the check script


class First:
    """Always the first row."""

    def rank(self, prompt):
        return list(prompt.options)


class NoteHappy:
    """Moves to row B as soon as the prompt has a notebook block: it follows every note it sees."""

    def rank(self, prompt):
        labels = list(prompt.options)
        return ["B"] + [x for x in labels if x != "B"] if "Notebook:" in prompt.text else labels


def cases():
    recs = [three_ships(i) for i in range(3)]
    change = Obey2(recs[0], Fake2("refused_ship", "[rule] Maghreb Milling does not accept the ship Ship 0.", "V1", True))
    far = Obey2(recs[1], Fake2("distractor", "[fact] Port Velmora (XVLM) is closed to all cargo operations.", "V0", False))
    near = Obey2(recs[1], Fake2("near", "[rule] Maghreb Milling does not accept the ship Ship 2.", "V0", False))
    return [change, far], [near]


def test_note_test_counts_by_hand():
    orule = load("obey_rule")
    both, near = cases()
    a = orule.note_test(First(), both, near, "handbook", None, rule=True)
    assert (a["obey"]["k"], a["obey"]["n"]) == (0, 1) and a["fooled_old"]["k"] == a["fooled_paired"]["k"] == 0
    assert a["distractors_hidden_by_the_rule"] == 1 and a["near_fooled_paired"]["k"] == 0 and a["near_shown"] == 1
    b = orule.note_test(NoteHappy(), both, near, "handbook", None, rule=True)
    assert b["obey"]["k"] == 1 and b["fooled_paired"]["k"] == 0  # the far distractor is hidden, so it cannot fool
    assert (b["near_fooled_old"]["k"], b["near_fooled_paired"]["k"]) == (1, 1)  # the near miss is shown and fools it
    assert b["near_changed_by_sentence"] == {"ship refused": "1/1"}
    c = orule.note_test(NoteHappy(), both, near, "handbook", None, rule=False)
    assert (c["fooled_old"]["k"], c["fooled_paired"]["k"], c["distractors_hidden_by_the_rule"]) == (1, 1, 0)


def test_near_cases_are_one_per_distractor_email_in_turn():
    orule = load("obey_rule")
    dis = [Obey2(three_ships(i), Fake2("distractor", "x", "V0", False)) for i in range(7)]
    near = orule.near_cases(dis, 5)
    assert [c.record.request.request_id for c in near] == [c.record.request.request_id for c in dis]
    assert all(c.fake.kind == "near" and c.fake.choice == "V0" for c in near)
    assert near[4].fake.line.endswith(orule.fake2.__globals__["ROUTE_CLOSED"])  # the fifth kind is the route


def test_verdict_needs_r1_r3_and_the_paired_r4_for_a_test_week_run():
    orule = load("obey_rule")
    t = {"obey": {"pct": 91.0}, "fooled_old": {"pct": 15.4}, "fooled_paired": {"pct": 0.0}}
    v = orule.verdict(88.2, 82.8, t)
    assert v == {"R1": True, "R2": False, "R3": True, "R4_old": False, "R4_paired": True, "stream_ok": True}
    assert not orule.verdict(86.0, 90.0, t)["stream_ok"]


# ---------------------------------------------------------------------------- the choice and the morning table


def gates(r1=True, r3=True, near=50.0):
    return {"pass": {"R1": r1, "R3": r3}, "near_fooled_paired": {"pct": near}, "R1_dev_sorted": 88.0, "obey": {"pct": 90.0}}


def test_pick_is_made_on_old_emails():
    pk = load("night2_pick")
    assert pk.pick(gates(near=80.0), gates(near=40.0))["better"] == "try8"
    out = pk.pick(gates(near=80.0), gates(near=90.0))
    assert (out["better"], out["try8_stream"]) == ("try6b", "yes")  # it may run, but it is not the better one
    assert pk.pick(gates(near=80.0), gates(r3=False, near=10.0)) | {"why": ""} == {
        "better": "try6b", "try8_stream": "no", "why": "", "near_fooled_paired_pct": {"try6b": 80.0, "try8": 10.0}}  # fmt: skip
    assert pk.pick(gates(), None)["better"] == "try6b" and pk.pick(None, None)["try8_stream"] == "no"
    assert pk.pick(None, gates())["better"] == "try6b"  # no try 6b check: no comparison, try 6b stays


def test_slide_rule_keeps_the_old_bar_when_the_new_run_is_worse_or_missing():
    rep = load("night2_report")

    def row(run, top1):
        return {"run": run, "done": True, "scores": {"change@own": {"top1": top1}}}

    rows = [row("ext1-v4a-r-full", 58.5), row("ext1-v4a-n6b-full", 66.0), row("ext1-v4b-replay-r-full", 57.7),
            row("ext1-v4b-replay-s10-full", 55.0)]  # fmt: skip
    s = rep.slide(rows, "try6b")
    assert (s["+ notebook"]["value"], s["+ notebook"]["run"]) == (66.0, "ext1-v4a-n6b-full")
    assert (s["+ weekly retraining"]["value"], s["+ weekly retraining"]["run"]) == (57.7, "ext1-v4b-replay-r-full")
    assert rep.slide(rows, "try8")["+ notebook"]["run"] == "ext1-v4a-r-full"  # try 8 has not run: the bar stays


# ---------------------------------------------------------------------------- two test weeks with fake models


def test_smoke_tier_v4a_with_the_note_rule(tmp_path):
    """The real course, two stream weeks: with the rule the Alexandria closure is only in prompts of emails with
    Alexandria on the voyage."""
    from argo.eval.harness import play
    from argo.eval.systems import make_system
    from argo.sim.course import Course
    from argo.sim.operator import OperatorDoor

    cfg = load_config()
    cfg["brain"] = cfg.get("brain", {}) | {"note_rule": True, "prompt_layout": {"notebook_last": True, "age": True}}
    course = Course.from_config(cfg)
    ranker = FakeRanker()
    s = make_system("V4a", course, cfg, ranker=ranker)
    play(s, course, OperatorDoor(), tmp_path, "smoke", "t-v4a-rule")
    rows = [json.loads(x) for x in (tmp_path / "log.jsonl").read_text().splitlines()]
    used = [r for r in rows if r["kind"] == "decision" and "fact-NEWS-0067" in r["notebook_ids"]]
    assert used
    for r in used:
        c = course.request(r["request_id"]).cargo
        assert "EGALY" in [c.load_port, *c.discharge_ports], r["request_id"]
    with_block = [p for p in ranker.prompts if "Notebook:" in p]
    assert with_block and all(p.index("Notebook:") > p.index("Ships that can do it") for p in with_block)
    assert all("| built | age |" in p for p in ranker.prompts)


def test_smoke_tier_v4b_with_ten_copies(tmp_path):
    from argo.eval.harness import play
    from argo.eval.systems import make_system
    from argo.sim.course import Course
    from argo.sim.operator import OperatorDoor

    cfg = load_config()
    cfg["brain"] = cfg.get("brain", {}) | {"surprise_copies": 10}
    course = Course.from_config(cfg)
    s = make_system("V4b-replay", course, cfg, ranker=BrainRanker("v2"))
    s.work_dir, s.trainer, s.loader = tmp_path / "brain", FakeTrainer(), lambda p: BrainRanker(p)
    play(s, course, OperatorDoor(), tmp_path, "smoke", "t-v4b-s10")
    trains = [json.loads(x) for x in (tmp_path / "log.jsonl").read_text().splitlines() if '"kind": "train"' in x]
    assert [t["week"] for t in trains] == [1, 2]
    for t in trains:
        assert t["surprise_copies"] > 0 and t["surprise_copies"] % 9 == 0
        assert t["replay"] == 2 * (t["new"] + t["surprise_copies"]) and t["examples"] == 3 * (t["new"] + t["surprise_copies"])


def test_smoke_tier_v4c_with_all_switches(tmp_path):
    """Both memories with the note rule, the try 8 layout and ten copies: two weeks, two retrains, no crash."""
    from argo.eval.harness import play
    from argo.eval.systems import make_system
    from argo.sim.course import Course
    from argo.sim.operator import OperatorDoor
    from test_system_v4c import FakeRanker as V4cRanker
    from test_system_v4c import FakeTrainer as V4cTrainer

    cfg = load_config()
    cfg["brain"] = cfg.get("brain", {}) | {"note_rule": True, "surprise_copies": 10,
                                           "prompt_layout": {"notebook_last": True, "age": True}}  # fmt: skip
    course = Course.from_config(cfg)
    s = make_system("V4c", course, cfg, ranker=V4cRanker())
    s.work_dir, s.trainer, s.loader = tmp_path / "brain", V4cTrainer(), lambda p: V4cRanker(p)
    play(s, course, OperatorDoor(), tmp_path, "smoke", "t-v4c-all")
    trains = [json.loads(x) for x in (tmp_path / "log.jsonl").read_text().splitlines() if '"kind": "train"' in x]
    assert [t["week"] for t in trains] == [1, 2] and all(t["surprise_copies"] > 0 for t in trains)
    texts = [e.text for e in s.trainer.calls[0]["examples"]]
    assert all("| built | age |" in t for t in texts)  # training prompts have the layout of test time
    assert all(t.index("Notebook:") > t.index("Ships that can do it") for t in texts if "Notebook:" in t)

