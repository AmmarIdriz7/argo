"""Librarian on fake news and documents: keep, ignore, cancel (reopen retires the closure)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from argo.context.librarian import (
    Item,
    KeywordLibrarian,
    LlmLibrarian,
    file_item,
    from_document,
    from_news,
    names,
    parse_answer,
)
from argo.context.notebook import Notebook
from argo.schemas import Document, NewsItem

T0 = datetime(2026, 6, 1, tzinfo=UTC)


def news(i: int, text: str, day: int = 0) -> Item:
    return from_news(NewsItem(news_id=f"N-{i}", available_at=T0 + timedelta(days=day), text=text))


def test_market_news_is_ignored():
    nb = Notebook()
    for i, t in enumerate(["Handysize rates firm on scrap demand.", "Congestion eases at Tema.",
                           "Bunker prices broadly stable."]):  # fmt: skip
        assert file_item(KeywordLibrarian(), news(i, t), nb) == []
    assert nb.entries == []


def test_closure_then_reopening():
    nb, lib = Notebook(), KeywordLibrarian()
    ops = file_item(lib, news(1, "Port Kemi closed after a strike. Owners advised to avoid calls."), nb)
    assert [(o["op"], o["entry"]["id"]) for o in ops] == [("add", "fact-N-1")]
    file_item(lib, news(2, "Port Lulea closed by ice.", 1), nb)
    ops = file_item(lib, news(3, "Kemi reopens, berths working normally.", 20), nb)
    assert [(o["op"], o["entry"]["id"]) for o in ops] == [("retire", "fact-N-1"), ("add", "fact-N-3")]
    assert nb.get("fact-N-3").replaces == "fact-N-1"
    assert [e.id for e in nb.active()] == ["fact-N-2", "fact-N-3"]  # Lulea stays closed


def test_reopening_without_a_closure_retires_nothing():
    nb = Notebook()
    ops = file_item(KeywordLibrarian(), news(1, "Kemi resumes operations."), nb)
    assert [o["op"] for o in ops] == ["add"]


def test_fleet_news_is_a_fact():
    nb = Notebook()
    file_item(KeywordLibrarian(), news(1, "Baltic Rose sold to new owners, renamed Rose."), nb)
    assert nb.get("fact-N-1").type == "fact"


def test_documents_are_kept_with_type():
    def doc(i: int, kind: str, text: str) -> Item:
        return from_document(Document(doc_id=f"D-{i}", available_at=T0, kind=kind, title=f"Memo {i}", text=text))

    nb, lib = Notebook(), KeywordLibrarian()
    file_item(lib, doc(1, "memo", "We do not quote Acme Grain cargoes."), nb)
    file_item(lib, doc(2, "memo", "Baltic Rose leaves our fleet today, sold."), nb)
    file_item(lib, doc(3, "lexicon", "Names the desk uses."), nb)
    assert [(e.id, e.type) for e in nb.entries] == [("rule-D-1", "rule"), ("fact-D-2", "fact"), ("fact-D-3", "fact")]
    assert nb.get("rule-D-1").text == "Memo 1: We do not quote Acme Grain cargoes."


def test_names():
    assert names("Alexandria: port closed. Owners advised to avoid calls.") == {"Alexandria"}
    assert names("Gulf of Bothnia, Kemi") == {"Gulf", "Bothnia", "Kemi"}


def test_llm_librarian_with_fake_model():
    nb = Notebook()
    nb.add("fact", "Kemi closed.", "N-1", T0)
    seen = []

    def ask(prompt: str) -> str:
        seen.append(prompt)
        return "KEEP fact RETIRE fact-N-1"

    ops = file_item(LlmLibrarian(ask), news(2, "Kemi open again.", 3), nb)
    assert "fact-N-1: [fact] Kemi closed." in seen[0] and "Kemi open again." in seen[0]
    assert [o["op"] for o in ops] == ["retire", "add"] and nb.get("fact-N-1").status == "retired"


def test_parse_answer():
    assert parse_answer("IGNORE", set()).keep is False
    assert parse_answer("", set()).keep is False
    v = parse_answer("KEEP rule RETIRE x RETIRE unknown", {"x"})
    assert (v.keep, v.type, v.retires) == (True, "rule", ["x"])
    assert parse_answer("keep", set()).type == "fact"
