"""scripts/fresh_funnel.py (build design 1.10): where a delta email is lost. No model is loaded.

The stages are checked on the hand-made run of tests/test_fresh_scores.py. It has two counted delta emails:
    REQ-01609  Parana scrubber                             the operator has not said the rule yet
    REQ-01616  Parana scrubber                             the operator said the rule one email before
So only REQ-01616 "could know". What happens to it then is set by the question lines each test writes. Its
named-ship email REQ-01546 is not counted: that rule is out (decision of 28 Nov, PLAN_ABLATION.md change 8).
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fresh_funnel as ff  # noqa: E402
import fresh_scores as fs  # noqa: E402

from test_fresh_scores import PARANA_RULE, fake_run, hand_run, needs_world, write_lines  # noqa: E402

PARANA = "customer:parana grains"
NOTE = "customer:parana grains#1"
AT = "2026-10-16T07:08:00+00:00"  # REQ-01616, the 5th decide call of the hand-made run


def note_row(text: str = PARANA_RULE, card: str = PARANA, note_id: str = NOTE,
             start: str = "2026-10-15T11:50:00+00:00") -> dict:  # fmt: skip
    """The log line the harness writes when a note is put on a card."""
    return {"kind": "notebook", "op": "add", "at": start,
            "entry": {"id": note_id, "note_id": note_id, "card": card, "text": text, "source": "operator",
                      "start": start, "until": None, "origin": "REQ-01609"}}  # fmt: skip


def question(q: str, vessel: str | None, note_ids: list[str], asked: bool = True, tokens: int = 60, **more) -> dict:
    return {"call": 5, "request_id": "REQ-01616", "at": AT, "q": q, "vessel_id": vessel, "asked": asked,
            "p_yes": 0.1 if asked else None, "answer": "no", "cards": [PARANA] if note_ids or more else [],
            "note_ids": note_ids, "title_only": [], "tokens": tokens, "extra": False, **more}  # fmt: skip


def run_with(tmp_path: Path, notebook: list[dict], questions: list[dict]) -> dict:
    run_dir = hand_run(tmp_path, extra_rows={"REQ-01616": notebook})
    write_lines(run_dir / "questions.jsonl", questions)
    return ff.funnel_of(run_dir)


def stages(f: dict, kind: str = "parana_scrubber") -> tuple:
    c = f["by_kind"][kind]
    return tuple(c[s] for s in ("n", *ff.STAGES, "right_any"))


# ---------------------------------------------------------------- the five stages, one loss at a time


@needs_world
def test_the_whole_way_through(tmp_path):
    f = run_with(tmp_path, [note_row()], [
        question("q1", None, [NOTE], tokens=60),
        question("q2", "LQ-04", [NOTE, "house#1"], tokens=90),  # LQ-04 is the calculator's ship
    ])  # fmt: skip
    # Parana: 2 delta emails, 1 could know, and that one is filed right, found, asked and right
    assert stages(f) == (2, 1, 1, 1, 1, 1, 1)
    assert f["lost_at"]["parana_scrubber"]["could_know"] == ["REQ-01609"]
    # the named-ship email is left out: no kind of its own, and not in the total
    assert "maghreb_elbe" not in f["by_kind"]
    assert f["total"] == {"n": 2, "could_know": 1, "filed_right": 1, "found": 1, "asked": 1, "right": 1, "right_any": 1}
    # two asked questions: the first shows only the needed note (0 unneeded), the second also a house note (1)
    assert f["unneeded_notes_per_prompt"] == {"n": 2, "mean": 0.5, "max": 1}
    assert f["prompt_tokens_per_question"] == {"n": 2, "mean": 75.0, "max": 90}
    assert f["state"] == fs.FINISHED and f["filing_label"] == "filing by key (given)"


@needs_world
def test_lost_at_filed_right_when_no_note_is_on_the_card(tmp_path):
    # R1 or R3 before the week's training: the operator said the rule, but nothing was kept on the card
    f = run_with(tmp_path, [], [question("q1", None, [], asked=False), question("q2", "LQ-04", [], asked=False)])
    assert stages(f) == (2, 1, 0, 0, 0, 0, 1)  # the hand-made answer was right anyway: "right, any way" counts it
    assert f["lost_at"]["parana_scrubber"]["filed_right"] == ["REQ-01616"]
    assert f["unneeded_notes_per_prompt"] == {"n": 0, "mean": None, "max": None}  # no asked question: no number


@needs_world
def test_a_note_on_the_wrong_card_is_not_filed_right(tmp_path):
    wrong = note_row(card="ship:LQ-04", note_id="ship:LQ-04#1")
    f = run_with(tmp_path, [wrong], [question("q2", "LQ-04", ["ship:LQ-04#1"])])
    assert stages(f) == (2, 1, 0, 0, 0, 0, 1)


@needs_world
def test_a_note_that_does_not_carry_the_rule_is_not_filed_right(tmp_path):
    other = note_row(text="Parana Grains pays on time.")
    f = run_with(tmp_path, [other], [question("q2", "LQ-04", [NOTE])])
    assert stages(f) == (2, 1, 0, 0, 0, 0, 1)
    assert f["unneeded_notes_per_prompt"]["max"] == 1  # it was on the table and is not needed


@needs_world
def test_lost_at_found_when_the_note_was_not_on_the_table(tmp_path):
    f = run_with(tmp_path, [note_row()], [question("q1", None, [], asked=False), question("q2", "LQ-04", ["house#1"])])
    assert stages(f) == (2, 1, 1, 0, 0, 0, 1)
    assert f["lost_at"]["parana_scrubber"]["found"] == ["REQ-01616"]


@needs_world
def test_lost_at_asked_when_the_deciding_question_was_never_reached(tmp_path):
    # the note was on the table for question 1, but the question about the calculator's ship was not asked
    f = run_with(tmp_path, [note_row()], [question("q1", None, [NOTE])])
    assert stages(f) == (2, 1, 1, 1, 0, 0, 1)
    assert f["lost_at"]["parana_scrubber"]["asked"] == ["REQ-01616"]
    # a question about ANOTHER ship does not count either
    f = run_with(tmp_path, [note_row()], [question("q1", None, [NOTE]), question("q2", "AB-12", [NOTE])])
    assert stages(f) == (2, 1, 1, 1, 0, 0, 1)


@needs_world
def test_a_mark_counts_as_filed_and_a_title_only_card_as_found(tmp_path):
    # R3: no note is kept, the card carries a mark, and the question shows the card's title only
    mark = {"kind": "notebook", "op": "mark", "at": None, "entry": {"card": PARANA, "start": "2026-10-15T00:00:00+00:00"}}
    f = run_with(tmp_path, [mark], [question("q2", "LQ-04", [], title_only=[PARANA])])
    assert stages(f) == (2, 1, 1, 1, 1, 1, 1)
    # a mark dated after the email is not there yet
    late = {"kind": "notebook", "op": "mark", "at": None, "entry": {"card": PARANA, "start": "2026-10-20T00:00:00+00:00"}}
    f = run_with(tmp_path, [late], [question("q2", "LQ-04", [], title_only=[PARANA])])
    assert stages(f) == (2, 1, 0, 0, 0, 0, 1)


@needs_world
def test_lost_at_right_when_the_answer_is_wrong(tmp_path):
    run_dir = hand_run(tmp_path, extra_rows={"REQ-01616": [note_row()]})
    rows = fs.read_jsonl(run_dir / "log.jsonl")
    for r in rows:
        if r["kind"] == "decision" and r["request_id"] == "REQ-01616":
            r["choice"] = "LQ-04"  # the model read the note and still took the calculator's ship
    write_lines(run_dir / "log.jsonl", rows)
    write_lines(run_dir / "questions.jsonl", [question("q2", "LQ-04", [NOTE])])
    f = ff.funnel_of(run_dir)
    assert stages(f) == (2, 1, 1, 1, 1, 0, 0)
    assert f["lost_at"]["parana_scrubber"]["right"] == ["REQ-01616"]


@needs_world
def test_a_retired_note_and_a_note_dated_later_are_not_on_the_card(tmp_path):
    retire = {"kind": "notebook", "op": "retire", "at": None, "entry": {"note_id": NOTE}}
    f = run_with(tmp_path, [note_row(), retire], [question("q2", "LQ-04", [NOTE])])
    assert stages(f)[2] == 0
    f = run_with(tmp_path, [note_row(start="2026-10-17T00:00:00+00:00")], [question("q2", "LQ-04", [NOTE])])
    assert stages(f)[2] == 0


# ---------------------------------------------------------------- "a note carries the rule"


@needs_world
def test_carries_reads_operator_words_documents_and_hand_notes(tmp_path):
    from argo.eval import metrics

    course = metrics.course_for_run({"data_version": "argo-ext-1.0", "data_dir": "data/worlds/ext-1", "sim_dir": "sim-ext"})
    parana = course.request("REQ-01616")
    assert ff.carries(PARANA_RULE, PARANA, parana, "parana_scrubber")
    assert ff.carries("They do not accept ships with a scrubber.", PARANA, parana, "parana_scrubber")  # plain speech
    assert ff.carries("Parana Grains does not take scrubber ships.", PARANA, parana, "parana_scrubber")  # a hand note
    assert not ff.carries("Parana Grains pays on time.", PARANA, parana, "parana_scrubber")
    maghreb = course.request("REQ-01546")  # the calculator's ship is Elbe Trader
    card = "customer:maghreb milling"
    assert ff.carries("They do not take Elbe Trader.", card, maghreb, "maghreb_elbe")
    assert not ff.carries("They do not take Moorburg.", card, maghreb, "maghreb_elbe")  # another ship
    far = course.request("REQ-01526")  # the only ship is more than 4,500 nm away
    assert ff.carries("We do not ballast more than 4,500 nm.", "house", far, "ballast_habit")
    assert ff.card_title("port:EGALY", course.request("REQ-01487")) == "Alexandria"
    assert ff.card_title("house", parana) == "" and ff.card_title(PARANA, parana) == "Parana Grains"


# ---------------------------------------------------------------- fake runs through the real harness


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    root = tmp_path_factory.mktemp("funnel")
    fake_run(root / "runs", root / "results", "fresh-r2-ext1-1", "F-R2")
    fake_run(root / "runs", root / "results", "fresh-r1-ext1-1", "F-R1")
    return root / "runs"


@needs_world
def test_r2_keeps_what_the_operator_says_and_r1_loses_it_at_filing(runs):
    r2 = ff.funnel_of(runs / "fresh-r2-ext1-1")
    # 91 counted delta emails (the named-ship rule is out); 1 is the first email of the operator rule of the test
    # weeks (Parana): nobody could know it. The ballast rule is on the house card from the start (the old notes,
    # fresh.cards.history_notes). The careful reader gets the rest
    assert r2["total"] == {"n": 91, "could_know": 90, "filed_right": 90, "found": 90, "asked": 90, "right": 90,
                           "right_any": 90}  # fmt: skip
    assert stages(r2, "closed_port") == (20, 20, 20, 20, 20, 20, 20)  # from the news: known from the start
    assert stages(r2, "ballast_habit") == (9, 9, 9, 9, 9, 9, 9)  # from the old notes: known from the start
    assert stages(r2) == (28, 27, 27, 27, 27, 27, 27)
    assert "maghreb_elbe" not in r2["by_kind"]
    r1 = ff.funnel_of(runs / "fresh-r1-ext1-1")
    # R1 hears the same corrections but keeps none: the 27 Parana emails are lost at "filed right". It keeps the
    # old notes: ballast is filed right, and only REQ-01933 is lost at "right" (it is Parana's, and its other ship
    # has a scrubber)
    assert r1["total"]["could_know"] == 90 and r1["total"]["filed_right"] == 63 and r1["total"]["right"] == 62
    assert stages(r1) == (28, 27, 0, 0, 0, 0, 0)
    assert stages(r1, "ballast_habit") == (9, 9, 9, 9, 9, 8, 8)
    assert r1["prompt_tokens_per_question"]["n"] > 0 and r1["unneeded_notes_per_prompt"]["mean"] is not None


@needs_world
def test_when_only_the_operator_teaches_the_first_email_of_each_new_rule_could_not_be_known(tmp_path):
    """fresh.cards.stream_docs: false (PLAN_CENTRAL.md change 3, configs/fresh_look.yaml). No news or memo of the
    weeks reaches the cards, so the closed port and the blocked customer are no longer "written": their first
    email is lost at "could know", like Parana's. The age limit stays known (the handbook, filed before the
    weeks), the ballast limit too (the old notes). The careful reader then gets every email it could know."""
    fake_run(tmp_path / "runs", tmp_path / "results", "fresh-r2-ext1-1", "F-R2", stream_docs=False)
    r2 = ff.funnel_of(tmp_path / "runs" / "fresh-r2-ext1-1")
    assert r2["only_operator"] is True
    for kind, n in (("closed_port", 20), ("blocked_customer", 14), ("parana_scrubber", 28)):
        assert stages(r2, kind) == (n, n - 1, n - 1, n - 1, n - 1, n - 1, n - 1), kind
        assert len(r2["lost_at"][kind]["could_know"]) == 1
    assert stages(r2, "age_limit") == (20,) * 7 and stages(r2, "ballast_habit") == (9,) * 7
    assert r2["total"]["could_know"] == 88 == r2["total"]["right"]
    assert "only the operator teaches" in ff.to_markdown(r2)
    assert ff.written_kinds({"stream_docs": False}) == {"age_limit"}
    assert ff.written_kinds({}) == {"closed_port", "blocked_customer", "ets", "age_limit"}  # an older run: all


# ---------------------------------------------------------------- EU carbon emails, systems without notes


@needs_world
def test_the_questions_of_a_carbon_email_are_in_neither_prompt_number(tmp_path):
    carbon = {**question("q1", None, ["house#1"], tokens=500), "call": 6, "request_id": "REQ-01801"}  # EU carbon decides
    f = run_with(tmp_path, [note_row()], [question("q1", None, [NOTE], tokens=60), carbon])
    # one asked question is counted; the carbon email's question is left out of BOTH numbers (the same n)
    assert f["prompt_tokens_per_question"] == {"n": 1, "mean": 60.0, "max": 60}
    assert f["unneeded_notes_per_prompt"] == {"n": 1, "mean": 0.0, "max": 0}


@needs_world
@pytest.mark.parametrize(("system", "case", "words"), [
    ("F-R3", "not_trained_yet", "the rule waits for the week's training"),
    ("F-R5", "not_trained_yet", "the rule waits for the week's training"),
    ("F-R1", "no_correction_kept", "keeps no correction at all by design"),
    ("F-R2", "filing", "a note with the rule is on the right card"),
])  # fmt: skip
def test_filed_right_is_worded_for_a_system_that_keeps_no_notes(tmp_path, system, case, words):
    """R3 and R5 keep no note: an email between the operator's sentence and the week's training is "not trained
    yet", not a filing mistake."""
    run_dir = hand_run(tmp_path, system=system)  # no note on any card: REQ-01616 is lost at "filed right"
    f = ff.funnel_of(run_dir)
    assert stages(f) == (2, 1, 0, 0, 0, 0, 1) and f["lost_at"]["parana_scrubber"]["filed_right"] == ["REQ-01616"]
    assert f["filed_right_means"] == case and f["keeps_notes"] is (system == "F-R2")
    md = ff.to_markdown(f)
    assert words in md and ("it is no filing mistake" in md.lower()) is (system != "F-R2")


@needs_world
def test_the_switches_in_fresh_json_say_if_notes_are_kept(tmp_path):
    run_dir = hand_run(tmp_path, system="F-R4")
    info = json.loads((run_dir / "fresh.json").read_text())
    (run_dir / "fresh.json").write_text(json.dumps({**info, "switches": {"corrections_on_cards": False, "weekly_train": True}}))
    assert ff.funnel_of(run_dir)["filed_right_means"] == "not_trained_yet"  # the file wins over the system name
    (run_dir / "fresh.json").write_text(json.dumps({**info, "switches": {"corrections_on_cards": True, "weekly_train": True}}))
    assert ff.funnel_of(run_dir)["filed_right_means"] == "filing"


# ---------------------------------------------------------------- the script and missing pieces


@needs_world
def test_main_writes_md_and_json(tmp_path, monkeypatch, capsys):
    run_dir = hand_run(tmp_path / "runs", extra_rows={"REQ-01616": [note_row()]})
    write_lines(run_dir / "questions.jsonl", [question("q2", "LQ-04", [NOTE])])
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    assert ff.main(["--run", run_dir.name]) == 0
    d = json.loads((tmp_path / "results" / f"funnel_{run_dir.name}.json").read_text())
    assert d["total"]["right"] == 1 and d["run"] == run_dir.name
    md = (tmp_path / "results" / f"funnel_{run_dir.name}.md").read_text()
    assert "What makes the delta hard" in md
    assert "| parana_scrubber (too few to trust) | 2 | 1 | 1 | 1 | 1 | 1 | 1 |" in md
    assert "| **all** | 2 | 1 | 1 | 1 | 1 | 1 | 1 |" in md  # the named-ship email is not counted
    assert "The biggest loss is at **could know**: 1 of 2 delta emails." in md
    assert "could know 1, filed right 1, found 1, asked 1, right 1, of 2 delta emails" in capsys.readouterr().out


def test_a_missing_run_is_written_as_did_not_run_and_the_script_exits_0(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    assert ff.main(["--run", "fresh-r4-ext1-1"]) == 0
    d = json.loads((tmp_path / "results" / "funnel_fresh-r4-ext1-1.json").read_text())
    assert d["state"] == fs.DID_NOT_RUN and "total" not in d and "by_kind" not in d  # no zeros
    assert "did not run" in (tmp_path / "results" / "funnel_fresh-r4-ext1-1.md").read_text()


@needs_world
def test_b4_is_left_out_and_a_broken_folder_does_not_stop_the_script(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path / "results"))
    hand_run(tmp_path / "runs", "fresh-b4-ext1-1", system="B4")
    assert ff.funnel_of(tmp_path / "runs" / "fresh-b4-ext1-1")["state"] == "left out"
    bad = hand_run(tmp_path / "runs", "fresh-bad-ext1-1")
    (bad / "config.json").write_text(json.dumps({"system": "F-R2", "data_version": "no-such-world"}))
    assert ff.main(["--run", "fresh-bad-ext1-1"]) == 0
    assert json.loads((tmp_path / "results" / "funnel_fresh-bad-ext1-1.json").read_text())["state"] == "could not be read"


def test_main_exits_1_only_when_the_output_cannot_be_written(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESH_RUNS", str(tmp_path / "runs"))
    (tmp_path / "file").write_text("not a folder")
    assert ff.main(["--run", "fresh-r4-ext1-1", "--out-dir", str(tmp_path / "file" / "results")]) == 1
