"""Router on hand-written operator messages, and the entries it writes."""

from __future__ import annotations

import pytest

from argo.context.notebook import Notebook
from argo.context.router import KeywordRouter, LlmRouter, file_correction, has_any, route_feedback
from argo.schemas import Feedback
from test_contracts import make_quote, make_request


@pytest.mark.parametrize(
    "message, bin",
    [
        ("Acme only accepts ships younger than 12 years. Take the Star.", "rule"),
        ("We do not work with Acme anymore, see the memo.", "rule"),
        ("Kemi is closed, we are not quoting there.", "rule"),
        ("Baltic Rose was sold last week. Use the Star.", "rule"),
        ("Acme refuses scrubber ships.", "rule"),
        ("The Star is USD 4,000 better on the result.", "nothing"),
        ("Baltic Rose cannot make the laycan.", "nothing"),
        ("Too small for this cargo, cannot lift it.", "nothing"),
        ("No. Take the Star.", "example"),
        ("She is too far away. Take the Star.", "example"),
        ("We can do this one with the Star.", "example"),
    ],
)
def test_keyword_router(message, bin):
    assert KeywordRouter().route(message) == bin


def test_word_start_matching():
    assert has_any("count the ETS", ("ets",)) and not has_any("lets go", ("ets",))
    assert has_any("receivers banned it", ("ban",)) and has_any("costs $5", ("$",))


def test_accepted_feedback_is_nothing():
    fb = Feedback(request_id="r", accepted=True, correct="AB-07", message="Acme refuses scrubber ships.")
    assert route_feedback(KeywordRouter(), fb) == "nothing"


def test_llm_router_stub():
    assert LlmRouter(lambda p: " Rule.\n").route("x") == "rule"
    assert LlmRouter(lambda p: "maybe").route("x") == "example"  # unclear -> example
    assert LlmRouter(lambda p: "").route("x") == "example"


def test_file_correction_writes_entries():
    req = make_request(table=[make_quote("A", "AB-07"), make_quote("B", "AB-09")])
    nb = Notebook()
    fb = Feedback(request_id=req.request_id, accepted=False, correct="AB-09", message="No. Take the Pioneer.")
    b, e = file_correction(KeywordRouter(), req, "AB-07", fb, nb)
    assert b == "example" and e.id == "example-REQ-01475" and e.type == "example"
    assert e.text.startswith("Maghreb Milling, wheat PLGDN->TNRAD/EGDAM: we proposed Hanse Pioneer (built 2009, "
                             "scrubber yes, ballast 3295 nm), operator took Hanse Pioneer")  # fmt: skip
    fb = Feedback(request_id=req.request_id, accepted=False, correct="AB-09", message="They refuse scrubber ships.")
    b, e = file_correction(KeywordRouter(), req, "AB-07", fb, nb)
    assert b == "rule" and e.text == "Maghreb Milling: They refuse scrubber ships." and e.id == "rule-REQ-01475"
    fb = Feedback(request_id=req.request_id, accepted=False, correct="AB-09", message="USD 900 cheaper.")
    assert file_correction(KeywordRouter(), req, "AB-07", fb, nb) == ("nothing", None)
    assert len(nb.entries) == 2
