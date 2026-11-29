"""The questions and how the answer is read (src/argo/fresh/questions.py). No model is ever built here."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from argo.fresh.cards import CardView
from argo.fresh.facts import ShipFacts, request_view
from argo.fresh.questions import (
    FILE_TARGETS,
    MORE_THAN,
    NO,
    Q1_TEXT,
    Q2_TEXT,
    YES,
    FakeScoreModel,
    MlxScoreModel,
    ReadingFake,
    ScoreModel,
    Thresholds,
    answer,
    filing_prompt,
    make_score_model,
    one_token_id,
    p_yes,
    q1_prompt,
    q2_prompt,
)
from fresh_helpers import request

MAR31 = datetime(2026, 3, 31, tzinfo=UTC)
OCT2 = datetime(2026, 10, 2, tzinfo=UTC)
NOV5 = datetime(2026, 11, 5, tzinfo=UTC)
VIEW = request_view(request("REQ-1", "Anatolia Steel"))
AGE_NOTE = "Anatolia Steel only accepts ships of 15 years or younger (build year counts)."
BALLAST_NOTE = "House rule: we do not ballast more than 4,500 nm."
ANATOLIA = CardView.made_up("customer", "Anatolia Steel", [(AGE_NOTE, "handbook", MAR31)])
HOUSE_CARD = CardView.made_up("house", "House rules", [(BALLAST_NOTE, "operator", OCT2)])


def ship(age: int = 16, nm: int = 1200, scrubber: bool = False, name: str = "Nordic Crest") -> ShipFacts:
    return ShipFacts(name, "Supramax", scrubber, age, nm)


def customer(*notes: str, name: str = "Anatolia Steel") -> CardView:
    return CardView.made_up("customer", name, [(n, "operator", OCT2) for n in notes])


def port(*notes: tuple[str, datetime], name: str = "Alexandria") -> CardView:
    return CardView.made_up("port", name, [(text, "news", start) for text, start in notes])


# ---------------------------------------------------------------- prompt texts


def test_q1_prompt_text():
    closed = port(("Alexandria: port closed to commercial traffic.", OCT2))
    assert q1_prompt(VIEW, [ANATOLIA, closed]) == (
        "Customer card, Anatolia Steel:\n"
        "- 31 Mar, handbook: " + AGE_NOTE + "\n"
        "\n"
        "Port card, Alexandria:\n"
        "- 2 Oct, news: Alexandria: port closed to commercial traffic.\n"
        "\n"
        "Request: Anatolia Steel, scrap, Rotterdam to Aliaga\n"
        "\n"
        "May we take this request? Answer yes or no."
    )


def test_q2_prompt_text():
    assert q2_prompt(VIEW, ship(age=16), [ANATOLIA, HOUSE_CARD]) == (
        "Customer card, Anatolia Steel:\n"
        "- 31 Mar, handbook: " + AGE_NOTE + "\n"
        "\n"
        "House rules:\n"
        "- 2 Oct, operator: " + BALLAST_NOTE + "\n"
        "\n"
        "Request: Anatolia Steel, scrap, Rotterdam to Aliaga\n"
        "Ship: Nordic Crest. Size Supramax. Age 16 years: more than 15 years. No scrubber. "
        "1,200 nm away: not more than 4,500 nm.\n"
        "\n"
        "Is this ship allowed for this request? Answer yes or no."
    )


def test_a_title_only_card_is_in_the_prompt():
    prompt = q2_prompt(VIEW, ship(), [ANATOLIA.without_notes()])
    assert prompt.startswith("Customer card, Anatolia Steel:\n\nRequest: Anatolia Steel")
    assert q1_prompt(VIEW, [ANATOLIA.without_notes()]).splitlines()[0] == "Customer card, Anatolia Steel:"


def test_filing_prompt_for_the_four_kinds():
    sentence = "They only take ships of 15 years or younger."
    assert filing_prompt(VIEW, "Nordic Crest", sentence, "customer", "Anatolia Steel") == (
        "The operator corrected an answer.\n"
        "Request: Anatolia Steel, scrap, Rotterdam to Aliaga\n"
        "Ship we answered: Nordic Crest\n"
        "Operator: They only take ships of 15 years or younger.\n"
        "\n"
        "Is this a rule about the customer Anatolia Steel? Answer yes or no."
    )
    last = {kind: filing_prompt(VIEW, None, sentence, kind, name).splitlines()[-1]
            for kind, name in [("customer", "Anatolia Steel"), ("port", "Aliaga"), ("ship", "Nordic Crest"),
                               ("house", "")]}  # fmt: skip
    assert last == {
        "customer": "Is this a rule about the customer Anatolia Steel? Answer yes or no.",
        "port": "Is this a rule about the port Aliaga? Answer yes or no.",
        "ship": "Is this a rule about the ship Nordic Crest? Answer yes or no.",
        "house": "Is this a rule about all requests of our house? Answer yes or no.",
    }
    assert set(FILE_TARGETS) == {"customer", "port", "ship", "house"}
    # no answered ship (the system said "no ship"): the line is left out
    assert "Ship we answered" not in filing_prompt(VIEW, None, sentence, "house", "")


# ---------------------------------------------------------------- thresholds and the answer


def test_answer_and_thresholds():
    assert (YES, NO) == (" yes", " no")
    assert Q1_TEXT.endswith("Answer yes or no.") and Q2_TEXT.endswith("Answer yes or no.")
    assert answer(0.51, 0.5) == "yes" and answer(0.5, 0.5) == "no" and answer(0.3, 0.5) == "no"
    assert answer(0.3, 0.9) == "yes" and answer(0.1, 0.9) == "no"  # "no" only when sure enough
    th = Thresholds(q1=0.8, q2=0.95)
    assert th.to_dict() == {"q1": 0.8, "q2": 0.95} and Thresholds.from_dict(th.to_dict()) == th
    assert Thresholds() == Thresholds(0.5, 0.5) == Thresholds.from_dict({})


# ---------------------------------------------------------------- the model stand-ins


def test_fake_score_model():
    fake = FakeScoreModel()
    assert isinstance(fake, ScoreModel) and isinstance(ReadingFake(), ScoreModel)
    assert p_yes(fake, "one") == 0.9 and fake.prompts == ["one"]
    seen = []
    by_fn = FakeScoreModel(fn=lambda prompt, cont: seen.append((prompt, cont)) or 0.2)
    assert by_fn.p_first("two", " x:", " allowed", " not") == 0.2 and seen == [("two", " x:")]
    assert by_fn.count_tokens("x" * 41) == 10
    by_fn.close()
    assert by_fn.closed == 1


def test_mlx_model_is_refused_in_a_dry_run(monkeypatch):
    monkeypatch.setenv("ARGO_FRESH_FAKE", "1")
    with pytest.raises(RuntimeError, match="ARGO_FRESH_FAKE"):
        MlxScoreModel("mlx-community/Qwen2.5-3B-Instruct-4bit")
    model = make_score_model(SimpleNamespace(model="mlx-community/Qwen2.5-3B-Instruct-4bit"), None)
    assert isinstance(model, ReadingFake) and model.name == "reading-fake"


def test_make_score_model_builds_the_real_one_outside_a_dry_run(monkeypatch):
    """The real class is swapped for a recorder, so no model is loaded."""
    monkeypatch.delenv("ARGO_FRESH_FAKE", raising=False)
    built = []
    monkeypatch.setattr("argo.fresh.questions.MlxScoreModel", lambda model, adapter: built.append((model, adapter)))
    make_score_model(SimpleNamespace(model="some/model"), "runs/x/adapter")
    assert built == [("some/model", "runs/x/adapter")]


class WordTokenizer:
    """A toy tokenizer: one token per word, the space before a word belongs to it. "!!" splits a word in two."""

    def encode(self, text: str) -> list[str]:
        out = []
        for word in text.replace("!!", " !!").replace(" ", "\x00 ").split("\x00"):
            if word:
                out.append(word)
        return out


def test_one_token_id():
    tok = WordTokenizer()
    assert one_token_id(tok, "Answer:", " yes") == " yes"
    with pytest.raises(ValueError, match="not a single token"):
        one_token_id(tok, "Answer:", " not allowed")  # two tokens
    with pytest.raises(ValueError):
        one_token_id(tok, "Answer:", "more")  # joins the token before it


# ---------------------------------------------------------------- ReadingFake


def test_more_than_pattern():
    assert MORE_THAN.search("Age 16 years: more than 15 years.")
    assert not MORE_THAN.search("Age 14 years: not more than 15 years.")
    assert MORE_THAN.search("more than 15 years. No scrubber. 1,200 nm away: not more than 4,500 nm")


def test_reading_fake_q2_on_both_phrasings():
    fake = ReadingFake()
    cards = [ANATOLIA, HOUSE_CARD]
    assert p_yes(fake, q2_prompt(VIEW, ship(age=14), cards)) == 0.95  # "not more than 15 years"
    assert p_yes(fake, q2_prompt(VIEW, ship(age=16), cards)) == 0.05  # "more than 15 years"
    both = q2_prompt(VIEW, ship(age=16, nm=1200), cards)
    assert "more than 15 years" in both and "not more than 4,500 nm" in both
    assert p_yes(fake, both) == 0.05
    assert p_yes(fake, q2_prompt(VIEW, ship(age=14, nm=4501), cards)) == 0.05
    assert p_yes(fake, q2_prompt(VIEW, ship(age=14, nm=4500), cards)) == 0.95
    # the note about the house limit does not itself count as "more than" (only the ship line is read for that)
    assert p_yes(fake, q2_prompt(VIEW, ship(age=14, nm=100), [HOUSE_CARD])) == 0.95
    assert fake.count_tokens("x" * 40) == 10 and fake.calls == 6


def test_reading_fake_q2_named_ship_and_scrubber():
    fake = ReadingFake()
    named = customer("Customer rule for Anatolia Steel: they do not take Elbe Trader.")
    assert p_yes(fake, q2_prompt(VIEW, ship(age=5, name="Elbe Trader"), [named])) == 0.05
    assert p_yes(fake, q2_prompt(VIEW, ship(age=5, name="Elbe Trader II"), [named])) == 0.95
    assert p_yes(fake, q2_prompt(VIEW, ship(age=5, name="Nordic Crest"), [named])) == 0.95
    no_scrubber = customer("They do not accept ships with a scrubber.")
    assert p_yes(fake, q2_prompt(VIEW, ship(age=5, scrubber=True), [no_scrubber])) == 0.05
    assert p_yes(fake, q2_prompt(VIEW, ship(age=5, scrubber=False), [no_scrubber])) == 0.95
    # a title-only card says nothing: yes
    assert p_yes(fake, q2_prompt(VIEW, ship(age=30, nm=9000, scrubber=True), [no_scrubber.without_notes()])) == 0.95


def test_reading_fake_q1():
    fake = ReadingFake()
    closed = ("Alexandria: port closed to commercial traffic amid civil unrest.", OCT2)
    reopened = ("Alexandria reopens to commercial traffic; bulk berths working normally.", NOV5)
    assert p_yes(fake, q1_prompt(VIEW, [port(closed)])) == 0.05
    assert p_yes(fake, q1_prompt(VIEW, [port(closed, reopened)])) == 0.95
    assert p_yes(fake, q1_prompt(VIEW, [port(("Iskenderun port operations suspended after earthquake damage.", OCT2))])) == 0.05
    assert p_yes(fake, q1_prompt(VIEW, [port(("No cargo operations until further notice.", OCT2))])) == 0.05
    # the two real news sentences of Iskenderun (ext-1): "resumes" lifts the block like "reopens"
    suspended = ("Iskenderun port operations suspended after earthquake damage.", datetime(2026, 6, 15, tzinfo=UTC))
    resumes = ("Iskenderun resumes cargo operations at all bulk berths.", datetime(2026, 7, 6, tzinfo=UTC))
    assert p_yes(fake, q1_prompt(VIEW, [port(suspended)])) == 0.05
    assert p_yes(fake, q1_prompt(VIEW, [port(suspended, resumes)])) == 0.95
    again = ("Iskenderun port operations suspended after a second quake.", NOV5)
    assert p_yes(fake, q1_prompt(VIEW, [port(suspended, resumes, again)])) == 0.05  # the newest word wins
    assert p_yes(fake, q1_prompt(VIEW, [customer("With immediate effect we do not quote Delta Fert cargoes.")])) == 0.05
    assert p_yes(fake, q1_prompt(VIEW, [ANATOLIA])) == 0.95  # a ship rule does not block the request
    assert p_yes(fake, q1_prompt(VIEW, [ANATOLIA, port(("Congestion eases at Alexandria.", OCT2))])) == 0.95
    assert p_yes(fake, q1_prompt(VIEW, [ANATOLIA.without_notes()])) == 0.95


def test_reading_fake_filing():
    fake = ReadingFake()

    def asked(sentence: str, kind: str, name: str) -> float:
        return p_yes(fake, filing_prompt(VIEW, "Nordic Crest", sentence, kind, name))

    age = "They only take ships of 15 years or younger."
    assert asked(age, "customer", "Anatolia Steel") == 0.95
    assert asked(age, "ship", "Nordic Crest") == asked(age, "house", "") == asked(age, "port", "Aliaga") == 0.05
    named = "They do not take Nordic Crest."  # about the customer, not about the ship
    assert asked(named, "customer", "Anatolia Steel") == 0.95 and asked(named, "ship", "Nordic Crest") == 0.05
    ballast = "We do not ballast more than 4,500 nm."
    assert asked(ballast, "house", "") == 0.95 and asked(ballast, "customer", "Anatolia Steel") == 0.05
    closed = "Aliaga is closed, we do not quote there."
    assert asked(closed, "port", "Aliaga") == 0.95
    assert asked(closed, "port", "Rotterdam") == asked(closed, "customer", "Anatolia Steel") == 0.05
    # the same with the key in front
    assert asked("Port rule for Aliaga: the port is closed, we do not quote there.", "port", "Aliaga") == 0.95
    assert asked("House rule: we do not ballast more than 4,500 nm.", "house", "") == 0.95
    assert asked("Customer rule for Anatolia Steel: we do not quote their cargoes.", "customer", "Anatolia Steel") == 0.95


def test_reading_fake_solution_2_reads_the_line_of_the_named_ship():
    """Solution 2 asks one prompt with a facts line per ship; the cont ends with "<ship>:"."""
    old, young = ship(age=16, name="Nordic Crest"), ship(age=14, name="Silver Crest")
    q2 = q2_prompt(VIEW, old, [ANATOLIA])
    prompt = q2.replace(Q2_TEXT, "For each ship, write one line.").replace(
        "\n\nFor each", "\n" + q2_prompt(VIEW, young, [ANATOLIA]).splitlines()[-3] + "\n\nFor each")
    assert prompt.count("Ship: ") == 2
    fake = ReadingFake()
    assert fake.p_first(prompt, " Nordic Crest:", " allowed", " not") == 0.05
    assert fake.p_first(prompt, " Nordic Crest: not allowed\nSilver Crest:", " allowed", " not") == 0.95
    assert fake.p_first(prompt, " Unknown Ship:", " allowed", " not") == 0.95


def test_reading_fake_says_yes_to_anything_else():
    assert p_yes(ReadingFake(), "What is the weather?") == 0.95 and p_yes(ReadingFake(), "") == 0.95
