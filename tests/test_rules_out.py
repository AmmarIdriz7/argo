"""The decision of 28 Nov (PLAN_ABLATION.md change 8, PLAN_CENTRAL.md change 2): EU carbon and the named-ship rule
(Maghreb Milling refuses Elbe Trader) are out of the project.

    not counted       argo.eval.fresh_eval.rule_is_out: counted(), the grid and the scores leave them out
    no feedback       config key operator.rules_out: the harness gives their emails no feedback, like exam emails
    no memo           the same key: the EU ETS memo of week 5 is in no public view (Course.is_out_memo)
    no practice case  config key fresh.practice.shapes_out (tests/test_fresh_practice.py)

The look world ext-1 counts 322 test emails (231 safe + 91 delta) and 538 change exams (357 + 181). The 9 stream
emails that are left out were read by hand from data/worlds/ext-1/stream/stream_labels.jsonl (eval side: this
file may read the labels to count). No model is loaded.
"""

from __future__ import annotations

import json

import pytest

from argo.config import REPO, load_config
from argo.eval import fresh_eval as fe
from argo.eval.harness import play
from argo.schemas import NO_SHIP, Decision
from argo.sim.course import ETS_MEMO_KEY, Course
from argo.sim.operator import OperatorDoor

pytestmark = pytest.mark.skipif(not (REPO / "data/worlds/ext-1/manifest.json").exists(), reason="ext-1 not built here")

# The named-ship rule decides 7 stream emails (Maghreb Milling, the calculator takes Elbe Trader AB-01) and EU
# carbon 2. REQ-01567 is also Maghreb Milling with Elbe Trader first, but Alexandria is closed that day: the port
# rule decides it, so it is counted (a closed-port delta email).
NAMED_SHIP = ["REQ-01546", "REQ-01558", "REQ-01572", "REQ-01778", "REQ-01917", "REQ-01927", "REQ-01960"]
CARBON = ["REQ-01801", "REQ-01975"]
LEFT_OUT = sorted(NAMED_SHIP + CARBON)  # in time order, too
ETS_MEMO = "DOC-005"  # 'Memo: count EU ETS in voyage results', 29 Oct (week 5)
OTHER_DOCS_OF_THE_WEEKS = ["DOC-003", "DOC-004", "DOC-006"]  # the Lindqvist packet, the Delta Fert memo, the sale


@pytest.fixture(scope="module")
def course() -> Course:
    return Course.from_config(load_config(REPO / "configs/ext.yaml"))


@pytest.fixture(scope="module")
def look() -> Course:
    return Course.from_config(load_config(REPO / "configs/fresh_look.yaml"))


def calculator_rows(course, split: str) -> list[dict]:
    return [{"request_id": q.request_id, "automatic": q.automatic, "choice": fe.calculator_choice(q)}
            for q in course.requests(split)]  # fmt: skip


# ---------------------------------------------------------------- not counted


def test_the_left_out_stream_emails_are_the_nine_read_by_hand(course):
    out = [rid for rid in course.ids("stream") if fe.rule_is_out(course, rid)]
    assert out == LEFT_OUT
    assert [rid for rid in out if fe.carbon_decides(course, rid)] == CARBON
    assert {fe.rule_kind(course, rid) for rid in NAMED_SHIP} == {"maghreb_elbe"}
    assert fe.rule_kind(course, "REQ-01567") == "closed_port" and not fe.rule_is_out(course, "REQ-01567")
    assert course.rule_is_out("REQ-01546") and not course.rule_is_out("REQ-01567")  # the course asks the same code


def test_stream_and_change_exams_count_322_and_538(course):
    stream = fe.counted(calculator_rows(course, "stream"), course)
    assert (stream["n"], stream["safe_n"], stream["delta_n"]) == (322, 231, 91)
    assert (stream["carbon_left_out"], stream["named_ship_left_out"]) == (2, 7)  # 331 = 322 + 2 + 7
    assert set(stream["by_kind"]) == set(fe.RULE_KINDS) and "maghreb_elbe" not in stream["by_kind"]
    assert sum(c["n"] for c in stream["by_kind"].values()) == 91
    change = fe.counted(calculator_rows(course, "change"), course)
    assert (change["n"], change["safe_n"], change["delta_n"]) == (538, 357, 181)
    assert (change["carbon_left_out"], change["named_ship_left_out"]) == (56, 6)  # 600 = 538 + 56 + 6


def test_the_kinds_of_the_scores(course):
    assert fe.OUT_KINDS == ("maghreb_elbe",) and not set(fe.OUT_KINDS) & set(fe.RULE_KINDS)
    assert set(fe.OPERATOR_KINDS) < set(fe.RULE_KINDS) and len(fe.RULE_KINDS) == 5
    stream = fe.counted(calculator_rows(course, "stream"), course)
    assert sum(stream["by_kind"][k]["n"] for k in fe.OPERATOR_KINDS) == 37  # Parana 28 + ballast 9
    # a named-ship email has no right card: it never gets a correction
    assert fe.right_card(course, "REQ-01546") == ""


def test_says_out_rule_by_hand():
    named = "Customer rule for Maghreb Milling: they do not take Elbe Trader."
    assert fe.says_out_rule(f"{named} Take Moorburg.", "customer_refuses_ship")
    assert fe.says_out_rule("They do not take Elbe Trader. Take Moorburg.")  # the words alone, plain style
    # a "no ship" reply that lists every rule: the named-ship sentence is in the middle
    assert fe.says_out_rule(f"House rule: we do not ballast more than 4,500 nm. {named} No ship for this one.",
                            "no_ship_allowed_by_customer_rules")  # fmt: skip
    assert fe.says_out_rule("Not Elbe Trader for Maghreb Milling, they had cargo claims with her. Moorburg.",
                            "customer_refuses_ship")  # the old reply (explain off): by the reason code  # fmt: skip
    assert fe.says_out_rule("Hanse Pioneer earns more. Go with Hanse Pioneer.", "better_economics_ets")  # carbon
    assert not fe.says_out_rule("Hanse Pioneer earns more. Go with Hanse Pioneer.", "better_economics")
    assert not fe.says_out_rule("Customer rule for Anatolia Steel: they only take ships of 15 years or younger. "
                                "Take Moorburg.", "customer_max_age_15")  # fmt: skip
    assert not fe.says_out_rule("We can do this one with Moorburg.", "should_offer")


# ---------------------------------------------------------------- the memo


def test_the_ets_memo_is_found_by_its_hidden_part_in_every_open_world():
    """One document per world has the allowance price: the EU ETS memo, dated at the world's "ets" event."""
    for world in (REPO / "data/worlds/ext-1", REPO / "data/worlds/ext-seed2", REPO / "argo-sim/data"):  # read only
        if not (world / "manifest.json").exists():
            continue
        docs = [json.loads(line) for line in (world / "world/documents.jsonl").read_text().splitlines() if line]
        ets = json.loads((world / "world/events.json").read_text())["ets"]
        memo = [d for d in docs if ETS_MEMO_KEY in (d.get("structured") or {})]
        assert [(d["title"], d["available_at"]) for d in memo] == [("Memo: count EU ETS in voyage results", ets)]


def test_the_course_hands_over_no_ets_memo_with_the_key(course, look):
    far = course.stream_start.replace(year=2100)
    assert ETS_MEMO in [d.doc_id for d in course.documents_at(far)]  # old configs: every document, as before
    assert not course.rules_out and look.rules_out
    seen = [d.doc_id for d in look.documents_at(far)]
    assert ETS_MEMO not in seen and len(seen) == len(course.documents_at(far)) - 1
    in_days = [d.doc_id for day in look.days() for d in day.documents]
    assert in_days == OTHER_DOCS_OF_THE_WEEKS
    assert ETS_MEMO in [d.doc_id for day in course.days() for d in day.documents]
    assert "EU ETS" not in look.handbook and look.before_stream()[0] == course.before_stream()[0]


# ---------------------------------------------------------------- no feedback: the harness


class Recorder:
    """Takes the first ship of the table, or Elbe Trader when `elbe` is set and she is in the table. Notes every
    document it is handed and every email it learns from."""

    name = "REC"

    def __init__(self, elbe: bool = False):
        self.elbe = elbe
        self.docs: list[str] = []
        self.handbook = ""
        self.learned: dict[str, str] = {}

    def start(self, handbook, history, documents, news):
        self.handbook = handbook
        self.docs += [d.doc_id for d in documents]

    def begin_day(self, day):
        self.docs += [d.doc_id for d in day.documents]

    def decide(self, request):
        pick = request.table[0].vessel_id
        if self.elbe:
            pick = next((q.vessel_id for q in request.table if q.name == "Elbe Trader"), pick)
        return Decision(request_id=request.request_id, system=self.name, ranking=[pick, NO_SHIP])

    def learn(self, request, feedback):
        self.learned[request.request_id] = feedback.message

    def end_day(self, day):
        pass

    def end_week(self, week):
        pass


def played(config: str, tmp_path_factory, elbe: bool = False) -> dict:
    """The 8 test weeks (tier "gate": stream and weekly exams) with the Recorder and the operator with reasons."""
    cfg = load_config(REPO / "configs" / config)
    course = Course.from_config(cfg)
    system = Recorder(elbe)
    run_dir = tmp_path_factory.mktemp(config.replace(".yaml", ""))
    play(system, course, OperatorDoor.for_course(course, explain=True), run_dir, "gate", "t-out", cfg=cfg)
    rows = [json.loads(line) for line in (run_dir / "log.jsonl").read_text().splitlines()]
    asked = [r["request_id"] for r in rows if r["kind"] == "decision" and r["split"] == "stream" and not r["automatic"]]
    fed = [r["request_id"] for r in rows if r["kind"] == "feedback"]
    return {"system": system, "asked": asked, "fed": fed, "rows": rows,
            "config": json.loads((run_dir / "config.json").read_text())}  # fmt: skip


@pytest.fixture(scope="module")
def look_run(tmp_path_factory):
    return played("fresh_look.yaml", tmp_path_factory)


@pytest.fixture(scope="module")
def old_run(tmp_path_factory):
    return played("ext.yaml", tmp_path_factory)


def test_no_feedback_on_the_nine_left_out_stream_emails(look_run):
    asked, fed, system = look_run["asked"], look_run["fed"], look_run["system"]
    assert len(asked) == 277  # 331 stream emails, 54 that no ship can do (the harness answers them, no feedback)
    assert set(LEFT_OUT) <= set(asked)  # they are asked and logged as always: score before feedback
    assert not set(LEFT_OUT) & set(fed) and not set(LEFT_OUT) & set(system.learned)
    assert fed == [rid for rid in asked if rid not in LEFT_OUT] and len(fed) == 268  # every other one: feedback
    assert look_run["config"]["rules_out"] is True and look_run["config"]["no_feedback"] == LEFT_OUT
    assert not any("do not take" in m for m in system.learned.values())


def test_the_memo_never_reaches_the_system(look_run, old_run):
    assert ETS_MEMO not in look_run["system"].docs and "EU ETS" not in look_run["system"].handbook
    assert look_run["system"].docs.count("DOC-004") == 1  # the other memos still come
    assert [d for d in look_run["system"].docs if d in OTHER_DOCS_OF_THE_WEEKS] == OTHER_DOCS_OF_THE_WEEKS
    assert ETS_MEMO in old_run["system"].docs  # without the key, as before


def test_without_the_key_every_email_gets_feedback_as_before(old_run):
    assert old_run["fed"] == old_run["asked"] and len(old_run["fed"]) == 277
    assert "rules_out" not in old_run["config"] and "no_feedback" not in old_run["config"]


@pytest.fixture(scope="module")
def elbe_runs(tmp_path_factory):
    return {name: played(name, tmp_path_factory, elbe=True) for name in ("fresh_look.yaml", "ext.yaml")}


def test_a_reply_that_would_state_the_named_ship_rule_is_held_back(elbe_runs):
    """A system that offers Elbe Trader whenever she is in the table. On 10 counted Maghreb Milling emails the
    calculator's ship is right, so the operator would answer with the named-ship rule. With the key, these
    replies are held back too, and no system ever hears the rule. Without the key the rule is heard."""
    on, off = elbe_runs["fresh_look.yaml"], elbe_runs["ext.yaml"]
    heard = sorted(rid for rid, m in off["system"].learned.items() if "do not take Elbe Trader" in m)
    assert len(heard) == 17 and set(NAMED_SHIP) <= set(heard)  # 7 named-ship emails + 10 safe Maghreb emails
    assert not any("do not take" in m for m in on["system"].learned.values())
    held = on["config"]["no_feedback"]
    assert sorted(held) == sorted(set(heard) | set(CARBON)) and len(held) == 19
    assert "REQ-01567" in on["system"].learned  # Elbe Trader first, port closed: the port rule is heard
    assert "Port rule for Alexandria" in on["system"].learned["REQ-01567"]
