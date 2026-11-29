"""The operator with reasons (sim-ext/operator_sim.py `explain`, docs/plans/fresh-build-design.md 1.8). No model.

With explain off the replies must be the old replies. "Old" is the frozen copy of the file at commit cfc143e
(tests/fixtures/operator_sim_cfc143e.py), not the file in git: after a commit that would compare the file with
itself. The hand-checked replies below are emails of the look world ext-1.
"""

from __future__ import annotations

import re
import types
from pathlib import Path

import pytest

from argo.config import REPO, load_config
from argo.schemas import NO_SHIP, Decision
from argo.sim.course import Course
from argo.sim.operator import OperatorDoor

WORLD = REPO / "data/worlds/ext-1"
FROZEN = Path(__file__).parent / "fixtures" / "operator_sim_cfc143e.py"
pytestmark = pytest.mark.skipif(not (WORLD / "manifest.json").exists(), reason="look world ext-1 not built here")

KEY = re.compile(r"^(Customer rule for [^:]+|Port rule for [^:]+|House rule): ")
TAKE = re.compile(r"(?:Take|Go with|We can do this one with) ([^.]+)\.$")


@pytest.fixture(scope="module")
def course() -> Course:
    return Course.from_config(load_config(REPO / "configs/ext.yaml"))


def frozen_operator(silent=None):
    """The old operator, run from the frozen copy. `__file__` points into sim-ext/ so it finds vendor/."""
    module = types.ModuleType("operator_sim_frozen")
    module.__file__ = str(REPO / "sim-ext" / "operator_sim.py")
    exec(compile(FROZEN.read_text(), str(FROZEN), "exec"), module.__dict__)
    return module.Operator(WORLD, silent_scrubber=silent)


def predictions(course, rid) -> list[str]:
    """The calculator's ship, "decline", and every ship that can do the job."""
    lab = course._lab[rid]
    table = course.request(rid).table
    calc = table[0].vessel_id if table else "decline"
    feasible = [e["vessel_id"] for e in lab["ship_evals"] if e["status"] == "feasible"]
    return list(dict.fromkeys([calc, "decline", *feasible]))


def cases(course):
    for split in ("stream", "weekly"):
        for rid in course.ids(split):
            for pred in predictions(course, rid):
                yield rid, pred


def test_explain_off_gives_the_old_replies(course):
    old = frozen_operator()
    new = OperatorDoor.for_course(course).op  # explain is not passed at all
    assert new.explain is False and new.silent_scrubber is True and old.silent_scrubber is True
    n = 0
    for rid, pred in cases(course):
        assert new.feedback(rid, pred) == old.feedback(rid, pred), (rid, pred)
        n += 1
    assert n > 1500  # 520 emails, about 4 predictions each


def test_explain_off_also_with_the_spoken_scrubber_rule(course):
    old = frozen_operator(silent=False)
    new = _operator_class(course)(WORLD, silent_scrubber=False, explain=False)
    said = 0
    for rid, pred in cases(course):
        a = new.feedback(rid, pred)
        assert a == old.feedback(rid, pred), (rid, pred)
        said += "scrubber ships anymore" in a["message"]
    assert said > 0


def _operator_class(course):
    return type(OperatorDoor.for_course(course).op)


# One hand-checked reply per row of the table in the design (1.8): email, prediction, right answer, reason code,
# the reply with the key, the plain reply.
HAND = [
    ("REQ-01531", "AB-07", "decline", "port_closed",  # Cerrado Agro, Alexandria (EGALY) to Santos, 7 Oct
     "Port rule for Alexandria: the port is closed, we do not quote there.",
     "Alexandria is closed, we do not quote there."),
    ("REQ-01685", "AB-10", "decline", "charterer_blacklisted",  # Delta Fert, 22 Oct
     "Customer rule for Delta Fert: we do not quote their cargoes.",
     "We do not quote their cargoes."),
    ("REQ-01479", "AB-10", "AB-04", "customer_max_age_15",  # Anatolia Steel; AB-10 Wilhelmsburg is from 2008
     "Customer rule for Anatolia Steel: they only take ships of 15 years or younger. Take Kehrwieder.",
     "They only take ships of 15 years or younger. Take Kehrwieder."),
    ("REQ-01546", "AB-01", "AB-09", "customer_refuses_ship",  # Maghreb Milling refuses AB-01 Elbe Trader
     "Customer rule for Maghreb Milling: they do not take Elbe Trader. Take Moorburg.",
     "They do not take Elbe Trader. Take Moorburg."),
    ("REQ-01616", "AB-09", "LQ-05", "customer_no_scrubber",  # Parana Grains; AB-09 has a scrubber
     "Customer rule for Parana Grains: they do not accept ships with a scrubber. Take Vasa Trader.",
     "They do not accept ships with a scrubber. Take Vasa Trader."),
    ("REQ-01475", "AB-11", "AB-07", "house_max_ballast",  # AB-11 is too far away
     "House rule: we do not ballast more than 4,500 nm. Take Hanse Pioneer.",
     "We do not ballast more than 4,500 nm. Take Hanse Pioneer."),
    ("REQ-01482", "AB-10", "decline", "no_ship_allowed_by_customer_rules",  # the only ship is too old
     "Customer rule for Anatolia Steel: they only take ships of 15 years or younger. No ship for this one.",
     "They only take ships of 15 years or younger. No ship for this one."),
    ("REQ-01609", "AB-12", "decline", "no_ship_allowed_by_customer_rules",  # two ships, two rules, each once
     "Customer rule for Parana Grains: they do not accept ships with a scrubber. House rule: we do not ballast "
     "more than 4,500 nm. No ship for this one.",
     "They do not accept ships with a scrubber. We do not ballast more than 4,500 nm. No ship for this one."),
    ("REQ-01479", "decline", "AB-04", "should_offer",  # no rule: the same in both modes, full name (not "KW")
     "We can do this one with Kehrwieder.", "We can do this one with Kehrwieder."),
    ("REQ-01811", "decline", "LQ-04", "should_offer",  # Atlas Cement from Alexandria, 5 Nov: reopened that day
     "Port rule for Alexandria: the port has reopened. We can do this one with Norrland Star.",
     "Alexandria has reopened. We can do this one with Norrland Star."),
    ("REQ-01483", "decline", "AB-07", "should_offer",  # Atlas Cement from Iskenderun, 1 Oct: closed in June
     "Port rule for Iskenderun: the port has reopened. We can do this one with Hanse Pioneer.",
     "Iskenderun has reopened. We can do this one with Hanse Pioneer."),
    ("REQ-01487", "decline", "AB-07", "should_offer",  # to Alexandria on 1 Oct, before it closed: nothing ended
     "We can do this one with Hanse Pioneer.", "We can do this one with Hanse Pioneer."),
    ("REQ-01475", "AB-04", "AB-07", "better_economics",  # no rule and no money number
     "Hanse Pioneer earns more. Go with Hanse Pioneer.", "Hanse Pioneer earns more. Go with Hanse Pioneer."),
]


@pytest.mark.parametrize("rid,pred,correct,code,keyed,plain", HAND)
def test_hand_checked_replies(course, rid, pred, correct, code, keyed, plain):
    for explain, want in ((True, keyed), ("plain", plain)):
        reply = OperatorDoor.for_course(course, explain=explain).op.feedback(rid, pred)
        assert reply == {"accepted": False, "message": want, "correct": correct, "reason_code": code}


def test_same_sentence_three_times_is_said_once(course):
    """REQ-01598: two scrubber ships and one ship too far away -> the scrubber sentence once."""
    msg = OperatorDoor.for_course(course, explain=True).op.feedback("REQ-01598", "AB-09")["message"]
    assert msg.count("they do not accept ships with a scrubber") == 1 and msg.endswith("No ship for this one.")


def test_both_modes_on_every_email(course):
    """Every reply of every stream and weekly email: explain changes the words only. Accepted or not, the right
    answer and the reason code are the old ones; the plain reply never starts with a key; no money, no nickname;
    both modes name the same good ship."""
    old = frozen_operator(silent=False)
    keyed = OperatorDoor.for_course(course, explain=True).op
    plain = OperatorDoor.for_course(course, explain="plain").op
    assert keyed.silent_scrubber is False and plain.silent_scrubber is False  # explain says the scrubber rule
    nicknames = {v["nickname"] for v in course.vessels.values()}
    names = {v["name"] for v in course.vessels.values()}
    with_key = reopened = 0
    for rid, pred in cases(course):
        o, k, p = old.feedback(rid, pred), keyed.feedback(rid, pred), plain.feedback(rid, pred)
        for r in (k, p):
            assert (r["accepted"], r["correct"], r["reason_code"]) == (o["accepted"], o["correct"], o["reason_code"])
            assert "USD" not in r["message"] and "$" not in r["message"], r["message"]
            rest = r["message"]
            for name in sorted(names, key=len, reverse=True):  # take the full names out, then look for nicknames
                rest = rest.replace(name, "")
            for nick in nicknames:
                assert not re.search(rf"\b{re.escape(nick)}\b", rest), (nick, r["message"])
        assert not KEY.match(p["message"]), p["message"]
        with_key += bool(KEY.match(k["message"]))
        good_k, good_p = TAKE.search(k["message"]), TAKE.search(p["message"])
        assert (good_k.group(1) if good_k else None) == (good_p.group(1) if good_p else None)
        if good_k:  # the good ship is said with its full name
            assert good_k.group(1) in names and good_k.group(1) == course.vessels[k["correct"]]["name"]
        # the plain reply is the keyed reply without the keys (the port sentences name the port in another place)
        if "Port rule for" not in k["message"]:
            stripped = re.sub(r"(Customer rule for [^:]+|House rule): (\w)", lambda m: m.group(2).upper(), k["message"])
            assert stripped == p["message"]
        if "has reopened" in k["message"]:  # only a wrong "no ship", on an email that a ship can do
            reopened += 1
            assert pred == "decline" and k["reason_code"] == "should_offer" and k["correct"] != "decline"
            assert re.sub(r"Port rule for ([^:]+): the port has", r"\1 has", k["message"]) == p["message"]
    assert with_key > 300
    assert reopened > 20  # stream and weekly emails to Alexandria after 5 Nov and to Iskenderun after 6 Jul


def test_closed_port_is_named_in_every_world(course):
    """D7: every "port closed" email names exactly one port, in the look world and in the check world."""
    worlds = [course]
    if (REPO / "data/worlds/ext-seed2/manifest.json").exists():
        worlds.append(Course.from_config(load_config(REPO / "configs/ext_seed2.yaml")))
    for c in worlds:
        op = OperatorDoor.for_course(c, explain=True).op
        n = 0
        for split in ("dev", "stream", "weekly"):
            for rid in c.ids(split):
                if c._lab[rid]["decline_reason"] == "port_closed":
                    msg = op.feedback(rid, "AB-01")["message"]
                    assert re.fullmatch(r"Port rule for [A-Z][\w' -]+: the port is closed, we do not quote there\.", msg)
                    n += 1
        assert n > 10


def test_door_passes_the_message_on(course):
    """OperatorDoor: with explain the scrubber reply keeps its reason; without it the reply stays silent."""
    d = Decision(request_id="REQ-01616", system="t", ranking=["AB-09", NO_SHIP])
    silent = OperatorDoor.for_course(course).feedback(d)
    assert silent.feedback.message == "No. Take Vasa Trader." and silent.reason_code == "customer_no_scrubber"
    for explain, start in ((True, "Customer rule for Parana Grains: they"), ("plain", "They")):
        rec = OperatorDoor.for_course(course, explain=explain).feedback(d)
        assert rec.feedback.message == f"{start} do not accept ships with a scrubber. Take Vasa Trader."
        assert rec.feedback.correct == "LQ-05" and rec.reason_code == "customer_no_scrubber"
    no = OperatorDoor.for_course(course, explain=True).feedback(Decision(request_id="REQ-01482", system="t", ranking=["AB-10"]))
    assert no.feedback.correct == NO_SHIP and no.feedback.message.endswith("No ship for this one.")


def test_the_reopened_reply_ends_the_closed_note_on_the_port_card(course):
    """PLAN_CENTRAL.md change 4, end to end with the real replies of the look world, filed the key way (as learn
    does in R2 and R4). A ship offered for a cargo from Alexandria on 7 Oct gets the closed-port sentence. A "no
    ship" for a cargo from Alexandria on 5 Nov, after the port reopened that day, gets the reopening. Both go on the
    Alexandria card, nowhere else, and after the second one a careful reader takes the request."""
    from argo.fresh.cards import CardBook, NameIndex
    from argo.fresh.facts import request_view
    from argo.fresh.questions import ReadingFake, p_yes, q1_prompt

    door = OperatorDoor.for_course(course, explain=True)
    book, index, reader = CardBook(), NameIndex(), ReadingFake()
    closed, reopened = course.request("REQ-01531"), course.request("REQ-01811")
    for req, choice in ((closed, "AB-07"), (reopened, NO_SHIP)):
        index.add_request(req)
        reply = door.feedback(Decision(request_id=req.request_id, system="t", ranking=[choice])).feedback
        book.apply_filings(book.plan_correction(req, reply, index))
    assert book.cards() == ["port:EGALY"]
    assert [n.text for n in book.view("port:EGALY", reopened.received_at).notes] == [
        "Port rule for Alexandria: the port is closed, we do not quote there.",
        "Port rule for Alexandria: the port has reopened."]  # fmt: skip

    def may_take(req) -> float:
        return p_yes(reader, q1_prompt(request_view(req), book.q1_cards(req)))

    assert may_take(closed) == 0.05 and may_take(reopened) == 0.95


def test_two_ports_that_reopened_name_the_one_that_reopened_last(course):
    """Made from REQ-01811 (Atlas Cement from Alexandria, 5 Nov, a ship is right) with Iskenderun added as a second
    port. Iskenderun reopened on 6 Jul and Alexandria on 5 Nov: on 5 Nov the reply names Alexandria. On 10 Jul only
    the closure of Iskenderun has ended (Alexandria closes on 2 Oct), so it names Iskenderun."""
    op = OperatorDoor.for_course(course, explain=True).op
    lab = course._lab["REQ-01811"]
    both = {**lab, "cargo": {**lab["cargo"], "discharge_ports": ["NGONN", "TRISK"]}}
    op.labels["REQ-X1"] = both
    op.labels["REQ-X2"] = {**both, "received_at": "2026-07-10T09:00:00Z"}
    nov, jul = op.feedback("REQ-X1", "decline"), op.feedback("REQ-X2", "decline")
    assert nov["message"] == "Port rule for Alexandria: the port has reopened. We can do this one with Norrland Star."
    assert jul["message"] == "Port rule for Iskenderun: the port has reopened. We can do this one with Norrland Star."
    assert nov["reason_code"] == jul["reason_code"] == "should_offer"


def test_pauls_operator_never_gets_the_option():
    """Paul's argo-sim/operator_sim.py has no `explain`: the door must not pass it when it is off."""
    door = OperatorDoor()
    assert door.explain is False and not hasattr(door.op, "explain")
    with pytest.raises(TypeError):
        OperatorDoor(explain=True)


def test_bad_explain_value(course):
    with pytest.raises(ValueError):
        OperatorDoor.for_course(course, explain="loud")
