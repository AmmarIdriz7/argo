"""V3-filter / V4a-filter (extra after the results): notebook entries become filters. Fake ranker, made-up names."""

from __future__ import annotations

from datetime import timedelta

from argo.models.system_filter import V3FilterSystem, V4aFilterSystem, find_filters
from argo.schemas import NO_SHIP, Day, Document, Feedback, NewsItem
from test_contracts import T, make_cargo, make_quote, make_request

NAMES = {"PLGDN": "Gdansk", "XXFOO": "Fooport", "XXBAR": "Barhaven"}


class FakeRanker:
    """Takes the first table line; keeps every prompt."""

    name = "fake"

    def __init__(self):
        self.prompts = []

    def rank(self, prompt):
        self.prompts.append(prompt.text)
        return list(prompt.options)


def quote(label, vid, name, year=2018, scrubber=False, money=100_000.0):
    return make_quote(label, vid, money).model_copy(update={"name": name, "build_year": year, "scrubber": scrubber})


def request(rid="REQ-09001", customer="Zeta Grain", dport="XXFOO", table=None, at=T):
    table = table or [quote("A", "AB-01", "Old Duke", 2005, True), quote("B", "AB-02", "Young Star", 2020, False)]
    return make_request(request_id=rid, received_at=at, customer=customer, port_names=NAMES,
                        cargo=make_cargo(discharge_ports=[dport]), table=table)  # fmt: skip


def started(cls=V3FilterSystem):
    s = cls(ranker=FakeRanker())
    s.start("Handbook.", [], [], [])
    s.notebook_events()
    return s


def news(s, nid, text, at=T - timedelta(hours=2)):
    s.begin_day(Day(date=at.date(), week=1, news=[NewsItem(news_id=nid, available_at=at, text=text)], documents=[],
                    requests=[], probes=[]))  # fmt: skip


def memo(s, did, title, text, at=T - timedelta(hours=2)):
    doc = Document(doc_id=did, available_at=at, kind="memo", title=title, text=text)
    s.begin_day(Day(date=at.date(), week=1, news=[], documents=[doc], requests=[], probes=[]))


def correction(s, req, message, correct):
    s.decide(req)
    s.learn(req, Feedback(request_id=req.request_id, accepted=False, correct=correct, message=message))


def test_no_filter_asks_the_ranker_as_before():
    s = started()
    d = s.decide(request())
    assert d.ranking[0] == "AB-01" and len(s.ranker.prompts) == 1
    assert s.notebook_events() == []


def test_port_closure_gives_no_ship_and_logs_a_note():
    s = started()
    news(s, "NEWS-9001", "Fooport: port closed after a strike. Owners advised to avoid calls.")
    s.notebook_events()
    d = s.decide(request())
    assert d.ranking[0] == NO_SHIP
    assert s.ranker.prompts == []  # the ranker is not asked
    assert s.filter_counts["port_closed"] == 1
    ev = s.notebook_events()
    assert [e["op"] for e in ev] == ["add", "retire"]
    assert ev[0]["entry"]["type"] == "filter" and ev[0]["entry"]["filters"][0] == {"filter": "port_closed",
                                                                                   "from": "fact-NEWS-9001"}
    # another port is not touched
    assert s.decide(request(rid="REQ-09002", dport="XXBAR")).ranking[0] == "AB-01"


def test_reopening_retires_the_closure_so_no_filter():
    s = started()
    news(s, "NEWS-9001", "Fooport: port closed to commercial traffic.")
    news(s, "NEWS-9002", "Fooport reopens; berths working normally.", at=T - timedelta(hours=1))
    d = s.decide(request())
    assert d.ranking[0] == "AB-01" and s.filter_counts["port_closed"] == 0


def test_blocked_customer_gives_no_ship_only_for_that_customer():
    s = started()
    memo(s, "DOC-901", "Memo: Zeta Grain", "With immediate effect we do not quote Zeta Grain cargoes.")
    assert s.decide(request()).ranking[0] == NO_SHIP
    assert s.decide(request(rid="REQ-09002", customer="Omega Feed")).ranking[0] == "AB-01"
    assert s.filter_counts["customer_blocked"] == 1


def test_age_limit_from_a_correction_removes_old_rows():
    s = V4aFilterSystem(ranker=FakeRanker())
    s.start("Handbook.", [], [], [])
    correction(s, request(rid="REQ-09001"),
               "Zeta Grain only takes ships of 15 years or younger, Old Duke is from 2005. Young Star instead.", "AB-02")
    s.notebook_events()
    d = s.decide(request(rid="REQ-09002"))
    assert d.ranking[0] == "AB-02" and d.ranking[-1] == "AB-01"
    assert "A | Young Star" in s.ranker.prompts[-1] and "| Old Duke |" not in s.ranker.prompts[-1]
    assert s.filter_counts["max_age"] == 1
    # other customers keep the old ship
    assert s.decide(request(rid="REQ-09003", customer="Omega Feed")).ranking[0] == "AB-01"


def test_scrubber_refusal_and_named_ship():
    s = V4aFilterSystem(ranker=FakeRanker())
    s.start("Handbook.", [], [], [])
    correction(s, request(rid="REQ-09001"), "Zeta Grain does not accept scrubber ships. Take Young Star.", "AB-02")
    assert s.decide(request(rid="REQ-09002")).ranking[0] == "AB-02"
    assert s.filter_counts["no_scrubber"] == 1
    s2 = V4aFilterSystem(ranker=FakeRanker())
    s2.start("Handbook.", [], [], [])
    correction(s2, request(rid="REQ-09001"), "Not the Duke for Zeta Grain, they had claims with her.", "AB-02")
    assert s2.decide(request(rid="REQ-09002")).ranking[0] == "AB-02"
    assert s2.filter_counts["named_ship"] == 1


def test_sold_ship_is_removed_and_empty_table_means_no_ship():
    s = started()
    memo(s, "DOC-902", "Memo: Young Star sold", "Young Star has been delivered to her new owners and leaves our fleet.")
    d = s.decide(request())
    assert d.ranking[0] == "AB-01" and "| Young Star |" not in s.ranker.prompts[-1]
    one = [quote("A", "AB-02", "Young Star")]
    assert s.decide(request(rid="REQ-09002", table=one)).ranking[0] == NO_SHIP


def test_vague_port_correction_names_no_port():
    s = V4aFilterSystem(ranker=FakeRanker())
    s.start("Handbook.", [], [], [])
    correction(s, request(rid="REQ-09001"), "Not this one, a port on this voyage is closed right now.", NO_SHIP)
    f = find_filters(s.notebook.active(), request(rid="REQ-09002", dport="XXFOO"))
    assert f.fired == []


def test_make_system_no_longer_knows_the_filter_versions():
    """Fresh start (docs/plans/fresh-start-27nov.md 12.3): the code solution has no system name any more. The
    classes stay in this file's module, because the funnel uses its `find_filters`."""
    import pytest

    from argo.eval.systems import SYSTEMS, make_system

    cfg = {"seeds": {"global": 1}, "brain": {}}
    for name in (V3FilterSystem.name, V4aFilterSystem.name):
        assert name not in SYSTEMS
        with pytest.raises(ValueError):
            make_system(name, None, cfg, ranker=FakeRanker())
