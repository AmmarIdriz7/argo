"""Filing by the model (src/argo/fresh/filing.py): which card gets an operator sentence. No model is loaded."""

from __future__ import annotations

from argo.fresh.cards import HOUSE, NameIndex
from argo.fresh.filing import candidates, file_by_model
from argo.fresh.questions import FakeScoreModel, ReadingFake
from argo.schemas import NO_SHIP
from fresh_helpers import T0, assert_no_money, feedback, quote, request

PARANA = "customer:parana grains"


def two_ports():
    table = [quote("AB-01", "Nordic Crest", scrubber=True), quote("AB-02", "Silver Crest", label="B")]
    return request("REQ-1", "Parana Grains", load="NLRTM", discharge=("TRALI", "EGALY"), table=table)


def index_of(req) -> NameIndex:
    index = NameIndex()
    index.add_request(req)
    return index


def test_candidates_for_a_request_with_two_discharge_ports():
    req = two_ports()
    assert candidates(req, "AB-01", index_of(req)) == [
        (PARANA, "customer", "Parana Grains"),
        ("port:NLRTM", "port", "Rotterdam"),
        ("port:TRALI", "port", "Aliaga"),
        ("port:EGALY", "port", "Alexandria"),
        ("ship:AB-01", "ship", "Nordic Crest"),
        (HOUSE, "house", "House rules"),
    ]


def test_no_ship_card_when_the_answer_was_no_ship_and_a_port_is_listed_once():
    req = request("REQ-2", "Parana Grains", load="NLRTM", discharge=("NLRTM",))
    keys = [c[0] for c in candidates(req, NO_SHIP, index_of(req))]
    assert keys == [PARANA, "port:NLRTM", HOUSE]
    assert [c[0] for c in candidates(req, "", index_of(req))] == keys


def test_a_port_without_a_name_in_the_request_takes_the_name_of_the_index():
    known = two_ports()
    req = request("REQ-3", "Parana Grains", discharge=("EGALY",), port_names={"NLRTM": "Rotterdam"})
    assert ("port:EGALY", "port", "Alexandria") in candidates(req, NO_SHIP, index_of(known))
    assert ("port:EGALY", "port", "EGALY") in candidates(req, NO_SHIP, NameIndex())


def test_the_highest_p_yes_gets_the_sentence_and_the_log_is_written():
    req = two_ports()
    p = {"the customer Parana Grains": 0.6, "the ship Nordic Crest": 0.8, "all requests of our house": 0.3}

    def fn(prompt: str, cont: str) -> float:
        return next((v for k, v in p.items() if f"about {k}?" in prompt), 0.1)

    model = FakeScoreModel(fn)
    log: list[dict] = []
    fb = feedback("No. They never take that one. Take Silver Crest.")
    out = file_by_model(model, req, fb, "AB-01", index_of(req), 0.5, log)
    assert len(out) == 1
    f = out[0]
    assert (f.card, f.display, f.way, f.p_yes) == ("ship:AB-01", "Nordic Crest", "model", 0.8)
    assert (f.request_id, f.sentence, f.at) == ("REQ-1", "They never take that one.", T0)
    assert log == [{
        "sentence": "They never take that one.",
        "candidates": [{"card": PARANA, "p_yes": 0.6}, {"card": "port:NLRTM", "p_yes": 0.1},
                       {"card": "port:TRALI", "p_yes": 0.1}, {"card": "port:EGALY", "p_yes": 0.1},
                       {"card": "ship:AB-01", "p_yes": 0.8}, {"card": HOUSE, "p_yes": 0.3}],
        "chosen": "ship:AB-01",
    }]  # fmt: skip
    assert len(model.prompts) == 6  # one question per candidate card
    assert model.prompts[0] == (
        "The operator corrected an answer.\n"
        "Request: Parana Grains, scrap, Rotterdam to Aliaga and Alexandria\n"
        "Ship we answered: Nordic Crest\n"
        "Operator: They never take that one.\n\n"
        "Is this a rule about the customer Parana Grains? Answer yes or no."
    )
    for prompt in model.prompts:
        assert_no_money(prompt, req.table)


def test_under_the_line_the_sentence_goes_on_no_card():
    req = two_ports()
    log: list[dict] = []
    out = file_by_model(FakeScoreModel(default=0.4), req, feedback("They are odd."), "AB-01", index_of(req), 0.5, log)
    assert [(f.card, f.display, f.p_yes) for f in out] == [("", "", 0.4)]
    assert log[0]["chosen"] == "" and len(log[0]["candidates"]) == 6
    at_line = file_by_model(FakeScoreModel(default=0.5), req, feedback("They are odd."), "AB-01", index_of(req), 0.5)
    assert at_line[0].card == PARANA  # equal P(yes): the first candidate, the customer


def test_nothing_is_filed_for_an_accepted_answer_or_a_reply_without_a_rule():
    req = two_ports()
    model = FakeScoreModel(default=0.99)
    assert file_by_model(model, req, feedback("They are odd.", accepted=True), "AB-01", index_of(req), 0.5) == []
    for message in ("Silver Crest earns more. Go with Silver Crest.", "We can do this one with Silver Crest.",
                    "No. Take Silver Crest.", "No ship for this one."):  # fmt: skip
        assert file_by_model(model, req, feedback(message), "AB-01", index_of(req), 0.5) == []
    assert model.prompts == []


def test_plain_speech_is_filed_by_reading():
    """The dry-run reader: a customer rule goes on the customer card, a closed port on the port card, a
    distance rule on the house card. Each message has a "Take X." part that is never filed."""
    req = two_ports()
    index = index_of(req)
    cases = [
        ("They do not accept ships with a scrubber. Take Silver Crest.", PARANA),
        ("They do not take Nordic Crest. Take Silver Crest.", PARANA),  # about the customer, not about the ship
        ("Alexandria is closed, we do not quote there.", "port:EGALY"),
        ("We do not ballast more than 4,500 nm. Take Silver Crest.", HOUSE),
    ]
    for message, card in cases:
        out = file_by_model(ReadingFake(), req, feedback(message), "AB-01", index, 0.5)
        assert [(f.card, f.p_yes) for f in out] == [(card, 0.95)], message
        assert out[0].sentence == message.split(". Take")[0].rstrip(".") + "."


def test_two_rule_sentences_give_two_filings():
    req = two_ports()
    message = "They do not accept ships with a scrubber. We do not ballast more than 4,500 nm. No ship for this one."
    out = file_by_model(ReadingFake(), req, feedback(message, correct=NO_SHIP), "AB-01", index_of(req), 0.5)
    assert [f.card for f in out] == [PARANA, HOUSE]
