"""The practice maker and the wall (src/argo/fresh/practice.py, build design 1.6, plan 7.1).

The tests with real names read the two open worlds (ext-1, ext-seed2) on the test side. practice.py itself
never reads the world.
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import pytest

from argo.config import REPO
from argo.fresh import practice
from argo.fresh.cases import Case, write_cases
from argo.fresh.questions import MORE_THAN
from argo.schemas import NO_SHIP, Document, HistoryRecord, NewsItem
from fresh_helpers import assert_no_money, quote, request

WORLDS = [REPO / "data/worlds" / name for name in ("ext-1", "ext-seed2")]
needs_worlds = pytest.mark.skipif(
    not all((w / "manifest.json").exists() for w in WORLDS), reason="worlds not built here"
)
COMPARISON = re.compile(r": (?:not )?more than [^.]*")  # the code's comparison in a ship line


@pytest.fixture(scope="module")
def cases() -> list[Case]:
    return practice.make_cases(3000, seed=1, filing_share=0.2)


@pytest.fixture(scope="module")
def real_names() -> set[str]:
    """Every customer, port, ship and commodity name of ext-1 and ext-seed2: history, stream, probes, change exams."""
    from argo.sim.course import Course

    names: set[str] = set()
    for world in WORLDS:
        course = Course.from_world(world)
        for split in ("train", "dev", "stream", "weekly", "retention", "change"):
            for r in course.requests(split):
                names |= {r.customer, r.cargo.commodity, *r.port_names.values()}
                names |= {q.name for q in r.table}
    return names


def _ship_line(prompt: str) -> str:
    return next((line for line in prompt.splitlines() if line.startswith("Ship: ")), "")


def _notes(prompt: str) -> list[str]:
    return [line for line in prompt.splitlines() if line.startswith("- ")]


# ---------------------------------------------------------------------------- the wall


@needs_worlds
def test_no_real_name_and_no_operator_rule_in_any_made_up_case(cases, real_names):
    assert len(real_names) > 60
    assert practice.wall_problems(cases, real_names) == []
    # stricter than the wall: no made-up name even shares a word with a real name
    real_words = {w for name in real_names for w in re.split(r"[\s_]+", name.lower()) if len(w) > 2}
    for kind in ("customers", "ports", "ships", "commodities"):
        for name in practice.NAMES[kind]:
            assert not set(name.lower().split()) & real_words, name
    assert all(code.startswith("ZZ") and len(code) == 5 for code in practice.NAMES["locodes"])
    assert len(set(practice.NAMES["locodes"])) == len(practice.NAMES["ports"])


def test_wall_problems_finds_each_kind_of_leak():
    def made(prompt: str, **kw) -> Case:
        return Case("X-1", "q2", "named_ship", "no", prompt, **kw)

    names = ["Nordic Crest", "Parana Grains", "steel_scrap", ""]
    clean = made(
        "Customer card, Zz Metals:\n- 2 Oct, memo: Zz Metals does not take Zz Heron.\n\nRequest: Zz Metals, salt"
    )
    assert practice.wall_problems([clean], names) == []
    assert practice.wall_problems([clean], []) == []
    # a real ship name, whole words only and in any case
    assert len(practice.wall_problems([made("Ship: nordic crest. Size supra.")], names)) == 1
    assert practice.wall_problems([made("Ship: Nordic Crestline. Size supra.")], names) == []
    assert len(practice.wall_problems([made("Request: Zz Metals, steel scrap, A to B")], names)) == 1
    # a real old case may show real names
    old = made("Request: Parana Grains, wheat\nShip: Nordic Crest.", source="history")
    assert practice.wall_problems([old], names) == []
    # the three operator rules and the block, also in a real old case and in a filing case
    rules = [
        "Customer card, Parana Grains:\n- 9 Oct, operator: They do not accept ships with a scrubber for Parana.",
        "The operator corrected an answer.\nOperator: Maghreb Milling does not take Elbe Trader.",
        "Customer card, Delta Fert:\n- 20 Oct, memo: Do not quote Delta Fert cargoes.",
    ]
    for prompt in rules:
        assert len(practice.wall_problems([made(prompt, source="history")], [])) == 1, prompt
    assert practice.wall_problems([made("Request: Delta Fert, urea, A to B", source="history")], []) == []


def test_wall_problems_flags_the_house_ballast_limit():
    by_hand = Case("X-1", "q2", "distance_limit", "no",
                   "House rules:\n- 9 Oct, operator: House rule: we do not ballast more than 4,500 nm.\n\nShip: Zz.")  # fmt: skip
    assert len(practice.wall_problems([by_hand], [])) == 1
    for text in ("no more than 4500 nm", "more than 4,500 nautical miles", "Ship: Zz. 4,500 nm away."):
        assert len(practice.wall_problems([Case("X-2", "q2", "distance_limit", "no", text)], [])) == 1, text
    by_limit = Case("X-3", "q2", "distance_limit", "no", "a prompt without the number", limit=(4500.0, "nm"))
    assert len(practice.wall_problems([by_limit], [])) == 1
    fine = Case("X-4", "q2", "distance_limit", "no", "we do not ballast more than 4,400 nm", limit=(4400.0, "nm"))
    assert practice.wall_problems([fine], []) == []
    # a real old ship may be 4,500 nm away: that is a fact of the world, not a made-up limit
    old = Case("REQ-1-q2-0", "q2", "history", "yes", "Ship: Nordic Crest. 4,500 nm away.", source="history")
    assert practice.wall_problems([old], []) == []


def test_no_made_up_case_has_a_4500_nm_limit():
    assert (4500.0, "nm") in practice.FORBIDDEN_LIMITS and 4500 not in practice.NM_LIMITS
    assert practice.NM_LIMITS[0] == 2000 and practice.NM_LIMITS[-1] == 7000 and len(practice.NM_LIMITS) == 50
    assert practice.YEAR_LIMITS[0] == 8 and practice.YEAR_LIMITS[-1] == 25
    seen = Counter()
    for seed in (1, 2, 3):  # many distance cases, so the limit would show up if it could
        made = practice.make_cases(2000, seed, weights={"distance_limit": 8.0}, filing_share=0.3)
        assert practice.wall_problems(made, []) == []
        for case in made:
            assert "4,500 nm" not in case.prompt and "4500 nm" not in case.prompt
            if case.limit is not None:
                assert case.limit not in practice.FORBIDDEN_LIMITS
                seen[case.limit] += 1
    assert (
        seen[(4400.0, "nm")] > 0 and seen[(4600.0, "nm")] > 0 and seen[(15.0, "years")] > 0
    )  # D27: 15 years may appear
    assert practice._nm(4500) == 4501 and practice._nm(4499) == 4499


def test_practice_reads_nothing_from_the_world():
    source = Path(practice.__file__).read_text()
    assert "open(" not in source and "read_text" not in source and "Course" not in source.replace("no Course", "")
    reading = [line for line in source.splitlines() if "read_cases(" in line and "import" not in line]
    assert len(reading) == 1  # the one file read, inside paul_cases
    assert source.index("def paul_cases") < source.index(reading[0]) < source.index("def wall_problems")


# ---------------------------------------------------------------------------- the made-up cases


def test_half_yes_half_no(cases):
    asked = [c for c in cases if c.question in ("q1", "q2")]
    filing = [c for c in cases if c.question == "file"]
    assert len(cases) == 3000 and len(filing) == 600 and {c.question for c in cases} == {"q1", "q2", "file"}
    for group in (
        cases,
        asked,
        filing,
        practice.filing_cases(1001, 4),
        practice.cases_of(practice.make_requests(777, 5)),
    ):
        share = sum(c.answer == "yes" for c in group) / len(group)
        assert abs(share - 0.5) <= 0.02, share
    assert {c.answer for c in cases} == {"yes", "no"} and len({c.case_id for c in cases}) == 3000
    assert all(c.source == "madeup" for c in cases)


def test_shapes_and_answers(cases):
    by_shape: dict[str, set[str]] = {}
    for c in cases:
        by_shape.setdefault(c.shape, set()).add(c.answer)
    assert set(by_shape) == {*practice.SHAPES, *practice.YES_SHAPES, *practice.FILE_SHAPES}
    for shape, answers in by_shape.items():
        yes = shape in practice.YES_SHAPES or shape in ("port_reopened", "file_right")
        assert answers == {"yes" if yes else "no"}, shape
    q1_shapes = {c.shape for c in cases if c.question == "q1"}
    assert {"port_closed", "port_reopened", "customer_blocked", "ship_rule_on_q1", "title_only"} <= q1_shapes


def test_every_no_has_a_reason_that_is_shown(cases):
    for c in cases:
        if c.answer != "no" or c.question == "file":
            continue
        notes = " ".join(_notes(c.prompt)).lower()
        ship = _ship_line(c.prompt)
        assert notes, c.case_id
        if c.shape in ("age_limit", "distance_limit"):
            assert MORE_THAN.search(ship), c.prompt
            assert c.limit is not None
        elif c.shape == "scrubber":
            assert "scrubber" in notes and "Scrubber fitted." in ship
        elif c.shape == "named_ship":
            assert ship[len("Ship: ") :].split(".")[0].lower() in notes
        elif c.shape == "port_closed":
            assert "closed" in notes or "suspended" in notes
        else:
            assert c.shape == "customer_blocked" and ("not quote" in notes or "blocked" in notes)


def test_a_yes_near_a_limit_passes_it(cases):
    passed = [c for c in cases if c.shape == "rule_passed"]
    assert len(passed) > 100
    for c in passed:
        assert not MORE_THAN.search(_ship_line(c.prompt)), c.prompt
    at_limit = [c for c in passed if re.search(r"Age (\d+) years: not more than \1 years", c.prompt)]
    assert at_limit  # the nearest miss: exactly at the limit is still allowed


def test_pairs_differ_in_one_note_or_one_fact(cases):
    pairs: dict[str, list[Case]] = {}
    for c in cases:
        if c.pair_id:
            pairs.setdefault(c.pair_id, []).append(c)
    assert len(pairs) == 1200 and all(len(p) == 2 for p in pairs.values())
    for a, b in pairs.values():
        assert {a.answer, b.answer} == {"yes", "no"} and a.question == b.question

        # the comparison in the ship line follows from the notes, so it is not counted as a difference
        def lines(c: Case) -> Counter:
            return Counter(COMPARISON.sub("", line) for line in c.prompt.splitlines())

        only_a, only_b = lines(a) - lines(b), lines(b) - lines(a)
        changed = sum(only_a.values()) + sum(only_b.values())
        assert 1 <= changed <= 2 and max(sum(only_a.values()), sum(only_b.values())) == 1, (a.prompt, b.prompt)
        for line in [*only_a, *only_b]:
            assert line.startswith(("- ", "Ship: ")) or line.endswith(":"), line  # a note, a fact, or a card's title


def test_title_only_cases_are_all_yes(cases):
    title_only = [c for c in cases if c.shape == "title_only"]
    assert len(title_only) > 100 and all(c.answer == "yes" for c in title_only)
    assert {c.question for c in title_only} == {"q1", "q2"}
    kinds = Counter()
    for c in title_only:
        lines = c.prompt.split("\n\nRequest:")[0].splitlines()
        bare = [
            x
            for i, x in enumerate(lines)
            if x.endswith(":") and (i + 1 == len(lines) or not lines[i + 1].startswith("- "))
        ]
        assert len(bare) == 1, c.prompt  # one card with its title and no note
        kinds[bare[0].split(",")[0]] += 1
    assert set(kinds) == {"Customer card", "Port card", "Ship card", "House rules:"}


def test_prompts_show_no_money_and_fit_the_real_form(cases):
    rows = [quote()]
    for c in cases[:300]:
        assert_no_money(c.prompt, rows)
    q2 = next(c for c in cases if c.question == "q2")
    assert q2.prompt.endswith("Is this ship allowed for this request? Answer yes or no.")
    assert re.search(r"\nRequest: .+, .+, .+ to .+\nShip: .+\. Size (handy|supra|ultra)\. Age \d+ years", q2.prompt)
    assert all(c.example().label == c.answer for c in cases[:5])


def test_the_other_ships_carry_a_true_allowed_for_solution_2():
    reqs = practice.make_requests(600, seed=2)
    assert len(reqs) == 600 and reqs[0].group_id == "P2-000000a" and reqs[1].group_id == "P2-000000b"
    assert reqs[0].view == reqs[1].view
    seen_no_other = False
    for req in reqs:
        assert len(req.ships) == 3 and len({s.facts.name for s in req.ships}) == 3
        asked = [s for s in req.ships if s.shape]
        assert len(asked) == (0 if req.q1_shape else 1)
        for ship in req.ships:
            notes = [n.text for c in (req.customer_card, req.house_card, ship.card) if c for n in c.notes]
            ended = any("no longer" in t or "again" in t or "dropped" in t or "lifted" in t for t in notes)
            limits = [
                float(x.replace(",", "")) for t in notes for x in re.findall(r"more than ([\d,]+) (?:nm|naut)", t)
            ]
            if limits and not ended:  # a shown distance limit: checked by hand here
                assert ship.allowed <= (ship.facts.ballast_nm <= min(limits))
                if ship.facts.ballast_nm > min(limits):
                    assert not ship.allowed
                    seen_no_other = seen_no_other or not ship.shape
    assert seen_no_other
    assert practice.make_requests(5, seed=2)[:4] == reqs[:4] and len(practice.make_requests(5, seed=2)) == 5


def test_weights_raise_the_share_of_a_weak_shape():
    plain = Counter(c.shape for c in practice.make_cases(2000, 7))
    weak = Counter(c.shape for c in practice.make_cases(2000, 7, weights={"named_ship": 5.0, "title_only": 5.0}))
    assert weak["named_ship"] > 2 * plain["named_ship"] and weak["title_only"] > 2 * plain["title_only"]
    assert weak["other_ship"] > plain["other_ship"]  # the yes twin of the weak shape comes along
    assert sum(weak.values()) == 2000
    assert practice.make_cases(50, 7, weights={"history": 3.0, "file_right": 2.0}) == practice.make_cases(50, 7)


def test_weights_of_zero_do_not_stop_the_draw():
    # every "no" shape at 0, and every "yes" partner at 0: the draw used to fail with "Total of weights must be
    # greater than zero". A factor under the floor counts as the floor.
    for zeros in (dict.fromkeys(practice.PARTNERS, 0.0), dict.fromkeys(practice.YES_SHAPES + ("port_reopened",), 0.0),
                  dict.fromkeys(practice.SHAPES + practice.YES_SHAPES, -1.0)):  # fmt: skip
        made = practice.make_cases(200, 7, weights=zeros)
        assert len(made) == 200 and sum(c.answer == "yes" for c in made) == 100
    # one shape at 0 becomes rare, the others stay
    rare = Counter(c.shape for c in practice.make_cases(2000, 7, weights={"scrubber": 0.0}))
    plain = Counter(c.shape for c in practice.make_cases(2000, 7))
    assert rare["scrubber"] < plain["scrubber"] / 10 and rare["age_limit"] > 0


def test_a_blocked_customer_allows_no_ship():
    """Solution 2 shows the customer card. Under a block note no ship may be labelled "allowed"."""
    reqs = practice.make_requests(3000, seed=1)
    blocked = [r for r in reqs if r.q1_shape == "customer_blocked"]
    assert len(blocked) > 50
    for r in blocked:
        assert not r.may_take and r.customer_card is not None and not any(s.allowed for s in r.ships)
    # the "yes" twin of a block (the rule ended, another note, title only) has no block any more
    by_id = {r.group_id: r for r in reqs}
    twins = [by_id[r.group_id[:-1] + "b"] for r in blocked if r.group_id[:-1] + "b" in by_id]
    assert twins and all(t.may_take for t in twins)
    assert any(all(s.allowed for s in t.ships) for t in twins)
    # a closed port is on the port card, which solution 2 does not show: it does not change the ships
    closed = [r for r in reqs if r.q1_shape == "port_closed"]
    assert closed and any(all(s.allowed for s in r.ships) for r in closed)
    # every request where no ship is allowed shows a reason on a card that solution 2 shows
    for r in reqs:
        if not any(s.allowed for s in r.ships):
            assert any(c is not None and c.notes for c in (r.customer_card, r.house_card, *(s.card for s in r.ships)))


def test_make_cases_is_the_same_for_the_same_seed():
    a = practice.make_cases(400, seed=11, filing_share=0.2)
    assert a == practice.make_cases(400, seed=11, filing_share=0.2)
    assert a != practice.make_cases(400, seed=12, filing_share=0.2)
    assert len(a) == 400 and sum(c.question == "file" for c in a) == 80
    assert len(practice.make_cases(401, seed=11, filing_share=0.2)) == 401
    assert practice.make_cases(0, seed=1) == []


# ---------------------------------------------------------------------------- shapes that are out (28 Nov)

OUT = ("named_ship",)  # the fresh configs: fresh.practice.shapes_out (PLAN_ABLATION.md change 8)
# Every wording of a named-ship note, of its end and of its filing sentence (RULE_NOTES, ENDED, FILE_RULE_OF):
# "do not take", "does not take", "Do not offer <ship>", "takes <ship> again", "may be offered again", "The rule
# about <ship>". ("We do not offer a ship that is more than ..." is a distance rule: "a" is not a ship name.)
NAMED_SHIP_WORDS = re.compile(r"do(es)? not take|[Dd]o not offer [A-Z]|takes [A-Z]\w+ [A-Z]\w+ again|"
                              r"may be offered again|[Tt]he rule about [A-Z]")  # fmt: skip


def _rule_lines(case: Case) -> str:
    return "\n".join(line for line in case.prompt.splitlines() if line.startswith(("- ", "Operator: ")))


def test_no_made_up_named_ship_case_with_shapes_out(monkeypatch):
    made: list[str] = []
    make_rule = practice._make_rule

    def noted(rng, shape, *args, **kw):  # the real _make_rule, and the shape of every rule it makes
        made.append(shape)
        return make_rule(rng, shape, *args, **kw)

    monkeypatch.setattr(practice, "_make_rule", noted)
    cases = practice.make_cases(3000, seed=1, filing_share=0.2, shapes_out=OUT)
    assert made and "named_ship" not in made  # no rule of the shape is made at all: not as a second rule either
    assert len(cases) == 3000 and sum(c.answer == "yes" for c in cases) == 1500  # still half yes, half no
    shapes = {c.shape for c in cases}
    assert not shapes & {"named_ship", "other_ship"}  # "other_ship" is only the yes twin of a named ship
    assert {"port_closed", "customer_blocked", "age_limit", "scrubber", "distance_limit", "title_only",
            "ship_rule_on_q1", "file_right", "file_wrong_card"} <= shapes  # fmt: skip
    assert not [c.case_id for c in cases if NAMED_SHIP_WORDS.search(_rule_lines(c))]
    # the same check finds the shape when it is in: the default makes it, as before
    plain = practice.make_cases(3000, seed=1, filing_share=0.2)
    assert {"named_ship", "other_ship"} <= {c.shape for c in plain}
    assert sum(bool(NAMED_SHIP_WORDS.search(_rule_lines(c))) for c in plain) > 100
    assert practice.make_cases(500, seed=4, shapes_out=()) == practice.make_cases(500, seed=4)  # () is the default


def test_shapes_out_in_the_filing_cases_and_the_requests():
    assert practice.FILE_RULES == tuple(practice.FILE_RULE_OF.values()) and len(practice.FILE_RULES) == 6
    assert practice.file_rules() == practice.FILE_RULES
    left = practice.file_rules(OUT)
    assert len(left) == 5 and not any("{s}" in key or "{s}" in plain for _, key, plain in left)
    filing = practice.filing_cases(1000, seed=3, shapes_out=OUT)
    assert len(filing) == 1000 and not any("do not take" in c.prompt for c in filing)
    assert any("do not take" in c.prompt for c in practice.filing_cases(1000, seed=3))
    for req in practice.make_requests(600, seed=2, shapes_out=OUT):  # solution 2 uses these requests
        assert req.q1_shape != "named_ship" and not any(s.shape in ("named_ship", "other_ship") for s in req.ships)
        cards = [req.customer_card, req.house_card, *req.port_cards, *(s.card for s in req.ships)]
        assert not any(NAMED_SHIP_WORDS.search(n.text) for c in cards if c is not None for n in c.notes)


def test_shapes_out_with_a_wrong_name_is_an_error():
    with pytest.raises(ValueError, match="not shapes that can be left out"):
        practice.make_cases(10, seed=1, shapes_out=("named-ship",))  # a typo must not leave the shape in
    with pytest.raises(ValueError, match="not shapes that can be left out"):
        practice.filing_cases(10, seed=1, shapes_out=("other_ship",))  # a "yes" shape cannot be left out
    with pytest.raises(ValueError, match="every shape"):
        practice.make_requests(10, seed=1, shapes_out=tuple(practice.PARTNERS))


def test_without_shapes_drops_the_shape_its_twins_and_their_pairs_by_hand():
    """Cases made elsewhere, in the form of Paul's file: his named-ship pairs are a "named_ship" case and an
    "other_ship" twin with the same pair_id."""

    def case(case_id, shape, pair_id=""):
        return Case(case_id, "q2", shape, "yes", f"prompt {case_id}", pair_id=pair_id, source="paul")

    cases = [case("1", "named_ship", "P-a"), case("2", "other_ship", "P-a"),  # one pair: both go
             case("3", "other_ship", "P-b"),  # only ever the twin of a named ship: it goes, also alone
             case("4", "rule_ended", "P-c"), case("5", "named_ship", "P-c"),  # the twin of a named ship goes
             case("6", "rule_ended", "P-d"), case("7", "age_limit", "P-d"),  # the pair of another rule stays
             case("8", "port_reopened", "P-e"), case("9", "history")]  # fmt: skip
    assert [c.case_id for c in practice.without_shapes(cases, ("named_ship",))] == ["6", "7", "8", "9"]
    assert practice.without_shapes(cases) == cases and practice.without_shapes(iter(cases), ()) == cases
    # "port_reopened" is only the twin of a closed port; "rule_ended" is the twin of several shapes and stays
    assert [c.case_id for c in practice.without_shapes(cases, ("named_ship", "port_closed"))] == ["6", "7", "9"]
    with pytest.raises(ValueError, match="not shapes that can be left out"):
        practice.without_shapes(cases, ("named-ship",))


# ---------------------------------------------------------------------------- filing cases


def test_filing_cases_have_the_hard_ones():
    filing = practice.filing_cases(2000, seed=3)
    assert len(filing) == 2000 and {c.shape for c in filing} == set(practice.FILE_SHAPES)
    assert all(c.question == "file" and c.prompt.startswith("The operator corrected an answer.") for c in filing)

    def find(sentence: str, target: str, answer: str) -> list[Case]:
        return [c for c in filing if re.search(rf"\nOperator: {sentence}\n\nIs this a rule about {target}\?", c.prompt)
                and c.answer == answer]  # fmt: skip

    # "They do not take <ship>" belongs to the customer, not to the ship
    assert find(r"They do not take [A-Z][a-z]+ [A-Z][a-z]+\.", "the customer .+", "yes")
    assert find(r"They do not take [A-Z][a-z]+ [A-Z][a-z]+\.", "the ship .+", "no")
    assert not find(r"They do not take [A-Z][a-z]+ [A-Z][a-z]+\.", "the ship .+", "yes")
    # a distance rule belongs to the house, not to the customer
    assert find(r"We do not ballast more than [\d,]+ nm\.", "all requests of our house", "yes")
    assert find(r"We do not ballast more than [\d,]+ nm\.", "the customer .+", "no")
    # both operator styles
    assert find(r"Customer rule for .+: they do not take .+\.", "the customer .+", "yes")
    assert find(r"House rule: we do not ballast more than [\d,]+ nm\.", "all requests of our house", "yes")
    assert find(r"Port rule for (.+): the port is closed, we do not quote there\.", r"the port \1", "yes")
    assert find(r".+ is closed, we do not quote there\.", "the port .+", "yes")
    # a correction without a rule: every card is "no", also when we had answered "no ship"
    no_rule = [c for c in filing if c.shape == "file_no_rule"]
    assert all(c.answer == "no" for c in no_rule) and any("Ship we answered" not in c.prompt for c in no_rule)
    assert any("earns more. Go with" in c.prompt for c in no_rule)
    assert all(c.limit != (4500.0, "nm") and "4,500" not in c.prompt for c in filing)


# ---------------------------------------------------------------------------- real old cases


def _at(month: int, day: int) -> datetime:
    return datetime(2026, month, day, 9, tzinfo=UTC)


HANDBOOK = "Customer rule: Anatolia Steel only accepts ships of 15 years or younger (build year counts). Be polite."
DOCS = [Document(doc_id="DOC-1", available_at=_at(3, 31), kind="handbook", title="Handbook", text=HANDBOOK)]
NEWS = [
    NewsItem(news_id="N-1", available_at=_at(6, 15),
             text="Alexandria port operations suspended after a storm. No cargo operations until further notice."),
    NewsItem(news_id="N-2", available_at=_at(7, 6), text="Alexandria resumes cargo operations at all bulk berths."),
]  # fmt: skip


def _old_emails() -> list[HistoryRecord]:
    """Four old emails, answers computed by hand. Ships: AB-01 built 2005 (21 years), AB-02 built 2014 (12 years)."""
    old, young = (
        quote("AB-01", "Nordic Crest", build_year=2005),
        quote("AB-02", "Silver Crest", build_year=2014, label="B"),
    )
    to_alex = ("EGALY",)
    return [
        # 1. Anatolia, the operator took the second ship: the first one is too old, and the note says so
        HistoryRecord(request=request("H-1", table=[old, young], at=_at(5, 4)), chosen="AB-02", operator_note="x"),
        # 2. another customer, the operator took the second ship for a reason no card shows: only the yes
        HistoryRecord(request=request("H-2", customer="Levant Feed", table=[old, young], at=_at(5, 5)), chosen="AB-02"),
        # 3. to Alexandria while it is closed: no ship
        HistoryRecord(request=request("H-3", customer="Levant Feed", discharge=to_alex, table=[young], at=_at(6, 20)),
                      chosen=NO_SHIP, operator_note="Port closed, not quoting."),
        # 4. to Alexandria after it reopened: the first ship goes
        HistoryRecord(request=request("H-4", customer="Levant Feed", discharge=to_alex, table=[young, old], at=_at(8, 1)),
                      chosen="AB-02"),
        # 5. no ship can do the job: never asked
        HistoryRecord(request=request("H-5", table=[], at=_at(8, 2)), chosen=NO_SHIP),
    ]  # fmt: skip


def test_history_cases_by_hand():
    made = {c.case_id: c for c in practice.history_cases(_old_emails(), HANDBOOK, DOCS, NEWS, seed=1)}
    answers = {case_id: (c.question, c.answer) for case_id, c in made.items()}
    assert answers == {
        "H-1-q1": ("q1", "yes"),  # a customer rule about ships: we may take the request
        "H-1-q2-0": ("q2", "no"),
        "H-1-q2-1": ("q2", "yes"),
        "H-2-q2-1": ("q2", "yes"),
        "H-3-q1": ("q1", "no"),
        "H-4-q1": ("q1", "yes"),  # closed, then reopened
        "H-4-q2-0": ("q2", "yes"),
    }
    assert all(c.shape == "history" and c.source == "history" for c in made.values())
    assert "Age 21 years: more than 15 years." in made["H-1-q2-0"].prompt
    assert "Age 12 years: not more than 15 years." in made["H-1-q2-1"].prompt
    assert made["H-1-q2-0"].prompt.startswith(
        "Customer card, Anatolia Steel:\n- 31 Mar, handbook: Customer rule: Anatolia"
    )
    assert "suspended" in made["H-3-q1"].prompt and "resumes" not in made["H-3-q1"].prompt
    assert "resumes" in made["H-4-q1"].prompt
    assert "Port closed, not quoting" not in "".join(
        c.prompt for c in made.values()
    )  # old operator notes are not filed
    rows = [q for h in _old_emails() for q in h.request.table]
    for c in made.values():
        assert_no_money(c.prompt, rows)
    again = practice.history_cases(_old_emails(), HANDBOOK, DOCS, NEWS, seed=1)
    assert [c.case_id for c in again] == list(made) and practice.history_cases([], HANDBOOK, DOCS, NEWS, 1) == []


def test_history_cases_with_the_old_notes_show_the_cards_the_runs_start_with():
    """Two old emails of another customer. The first ship is 5,000 nm away, the operator took the second one and
    said why. Without the old notes no card explains the refusal, so there is only the yes. With them, the house
    card holds the operator's sentence, the far ship's line says "more than 4,500 nm", and there is a no."""
    far, near = quote("AB-01", "Nordic Crest", ballast_nm=5000.0), quote("AB-02", "Silver Crest", label="B")
    note = "House rule: we do not ballast more than 4,500 nm."
    old = [HistoryRecord(request=request("H-7", customer="Levant Feed", table=[far, near], at=_at(5, 6)),
                         chosen="AB-02", operator_note=note),
           HistoryRecord(request=request("H-8", customer="Levant Feed", table=[far, near], at=_at(5, 9)),
                         chosen="AB-02", operator_note=note)]  # fmt: skip
    start = _at(10, 1)  # the test weeks start on 1 Oct
    plain = {c.case_id: c.answer for c in practice.history_cases(old, HANDBOOK, DOCS, NEWS, seed=1, before=start)}
    assert plain == {"H-7-q2-1": "yes", "H-8-q2-1": "yes"}
    made = {c.case_id: c for c in practice.history_cases(old, HANDBOOK, DOCS, NEWS, seed=1, before=start,
                                                          history_notes=True)}
    assert {k: c.answer for k, c in made.items()} == {"H-7-q2-0": "no", "H-7-q2-1": "yes", "H-8-q2-0": "no",
                                                     "H-8-q2-1": "yes"}  # fmt: skip
    assert "history: House rule: we do not ballast more than 4,500 nm." in made["H-8-q2-0"].prompt
    assert "5,000 nm away: more than 4,500 nm." in made["H-8-q2-0"].prompt
    assert "1,200 nm away: not more than 4,500 nm." in made["H-8-q2-1"].prompt


def test_history_cases_refuse_items_of_the_test_weeks():
    # the last old email is on 2 Aug, so the test weeks start on 1 Oct (the month between is for tuning)
    assert practice._dev_month_end(_at(8, 2)) == datetime(2026, 10, 1, tzinfo=UTC)
    assert practice._dev_month_end(_at(11, 30)) == datetime(2027, 1, 1, tzinfo=UTC)
    in_between = NewsItem(news_id="N-3", available_at=_at(9, 29), text="Bunker prices stable.")
    assert practice.history_cases(_old_emails(), HANDBOOK, DOCS, [*NEWS, in_between], seed=1)
    late = NewsItem(news_id="N-9", available_at=_at(10, 9), text="Alexandria: port closed.")
    with pytest.raises(ValueError, match="N-9"):
        practice.history_cases(_old_emails(), HANDBOOK, DOCS, [*NEWS, late], seed=1)
    late_doc = Document(doc_id="DOC-9", available_at=_at(10, 1), kind="memo", title="t", text="x")
    with pytest.raises(ValueError, match="DOC-9"):
        practice.history_cases(_old_emails(), HANDBOOK, [*DOCS, late_doc], NEWS, seed=1)
    with pytest.raises(ValueError, match="N-2"):  # a cutoff given by hand
        practice.history_cases(_old_emails(), HANDBOOK, DOCS, NEWS, seed=1, before=_at(7, 1))


def test_history_cases_with_the_tuning_emails_need_the_real_start():
    """With the tuning month in the old emails the guess is one month late. `before` gives the real start."""
    tuning = HistoryRecord(request=request("H-6", customer="Levant Feed", table=[quote("AB-02", "Silver Crest", build_year=2014)],
                                           at=_at(9, 20)), chosen="AB-02")  # fmt: skip
    history = [*_old_emails(), tuning]
    late = NewsItem(news_id="N-9", available_at=_at(10, 2), text="Alexandria: port closed.")
    assert practice.history_cases(history, HANDBOOK, DOCS, [*NEWS, late], seed=1)  # the guess (1 Nov) lets it in
    start = datetime(2026, 10, 1, tzinfo=UTC)
    with pytest.raises(ValueError, match="N-9"):
        practice.history_cases(history, HANDBOOK, DOCS, [*NEWS, late], seed=1, before=start)
    assert practice.history_cases(history, HANDBOOK, DOCS, NEWS, seed=1, before=start)
    # `before` also holds when the guess would be too early: news of September with old emails that end in July
    september = NewsItem(news_id="N-3", available_at=_at(9, 29), text="Bunker prices stable.")
    early = [h for h in _old_emails() if h.request.received_at < _at(7, 1)]
    with pytest.raises(ValueError, match="N-3"):
        practice.history_cases(early, HANDBOOK, DOCS, [*NEWS, september], seed=1)
    assert practice.history_cases(early, HANDBOOK, DOCS, [*NEWS, september], seed=1, before=start)
    with pytest.raises(ValueError, match="H-6"):  # an old email of the test weeks is refused too
        practice.history_cases(history, HANDBOOK, DOCS, NEWS, seed=1, before=_at(9, 1))


@needs_worlds
def test_history_cases_of_ext1_have_the_iskenderun_closure(real_names):
    from argo.sim.course import Course

    course = Course.from_world(WORLDS[0])
    history = course.history("train")
    docs, news = course.before_stream()
    made = practice.history_cases(history, course.handbook, docs, news, seed=1)
    closure = [c for c in made if c.question == "q1" and c.answer == "no"]
    assert closure and all("Port card, Iskenderun:" in c.prompt and "suspended" in c.prompt for c in closure)
    assert not any("resumes" in c.prompt for c in closure)
    # every "no" has a reason that is shown; every Q2 "no" is a ship above the one the operator chose
    chosen = {h.request.request_id: h for h in history}
    too_old = [c for c in made if c.question == "q2" and c.answer == "no"]
    assert too_old
    for c in too_old:
        assert MORE_THAN.search(_ship_line(c.prompt)) and "Customer card, Anatolia Steel:" in c.prompt
        rid, row = c.case_id.rsplit("-q2-", 1)
        ids = [q.vessel_id for q in chosen[rid].request.table]
        assert chosen[rid].chosen == NO_SHIP or int(row) < ids.index(chosen[rid].chosen)
    for c in made:
        if c.answer == "yes" and c.question == "q2":
            assert not MORE_THAN.search(_ship_line(c.prompt))
    assert "4,500 nm:" not in "".join(c.prompt for c in made)  # the house limit is on no card of the old emails
    assert practice.wall_problems(made, real_names) == []
    # a news item of the test weeks is refused
    first_test_news = next(n for day in course.days() for n in day.news)
    with pytest.raises(ValueError):
        practice.history_cases(history, course.handbook, docs, [*news, first_test_news], seed=1)
    # with the tuning emails too, the real start of the test weeks must be handed in: then it is still refused
    both = [*history, *course.history("dev")]
    assert practice.history_cases(both, course.handbook, docs, news, seed=1, before=course.stream_start)
    with pytest.raises(ValueError):
        practice.history_cases(both, course.handbook, docs, [*news, first_test_news], 1, before=course.stream_start)
    # exact copies (same prompt, same answer) can be dropped
    unique = practice.drop_copies(made)
    assert 0 < len(unique) < len(made) and len({(c.prompt, c.answer) for c in unique}) == len(unique)


# ---------------------------------------------------------------------------- Paul's pairs


def test_paul_cases(tmp_path):
    assert practice.paul_cases(None) == [] and practice.paul_cases(tmp_path / "missing.jsonl") == []
    path = tmp_path / "pairs.jsonl"
    write_cases(path, [Case("PAUL-1-q2", "q2", "named_ship", "no", "a prompt", pair_id="PAUL-1")])
    assert practice.paul_cases(path) == [
        Case("PAUL-1-q2", "q2", "named_ship", "no", "a prompt", pair_id="PAUL-1", source="paul")
    ]


def test_paul_cases_in_another_form_do_not_stop_the_night(tmp_path, caplog):
    """A file that is there but not in the Case.to_dict() form: an empty list and one log line."""
    for name, text in [("not_json.jsonl", "this is not json\n"), ("other_keys.jsonl", '{"prompt": "a", "label": "no"}\n'),
                       ("a_list.jsonl", '["a", "b"]\n'), ("extra_key.jsonl", '{"case_id": "x", "nonsense": 1}\n')]:  # fmt: skip
        path = tmp_path / name
        path.write_text(text)
        caplog.clear()
        assert practice.paul_cases(path) == []
        assert len(caplog.records) == 1 and name in caplog.text
    assert practice.paul_cases(tmp_path) == []  # a folder, not a file


def test_drop_copies_keeps_the_first_of_each():
    a, b = Case("A", "q2", "history", "yes", "p1"), Case("B", "q2", "history", "yes", "p1")
    c, d = Case("C", "q2", "history", "no", "p1"), Case("D", "q2", "history", "yes", "p2")
    assert practice.drop_copies([a, b, c, d, a]) == [a, c, d] and practice.drop_copies([]) == []
