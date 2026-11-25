"""V3-hand (argo.models.system_hand): a fixed notebook of hand notes. Fake rankers only; no model is loaded."""

from __future__ import annotations

import importlib.util
import json
from datetime import UTC, datetime, timedelta

import pytest
import yaml

from argo.config import REPO, load_config
from argo.models.prompt import build_prompt, set_layout
from argo.models.system_hand import HandSystem, load_notes, note_from_dict
from argo.models.system_notebook import LINE_CHARS, NOTE_RULE, estimate_tokens
from argo.schemas import Day, Document, Feedback
from test_contracts import T, make_cargo, make_quote, make_request
from test_system_notebook import CLOSE, HANDBOOK, FakeRanker, alex_request, news

NOTES_FILES = ("configs/notes/look_claude_a.yaml", "configs/notes/look_claude_b.yaml")
HAND_CONFIGS = {f"configs/ext_hand_{s}_{b}.yaml": b for s in "ab" for b in ("r", "n6b", "t8")}
ADAPTERS = {"r": "runs/brain2/try5/best", "n6b": "runs/brain2/try6b/best", "t8": "runs/brain2/try8/best"}


@pytest.fixture(autouse=True)
def switches_off():
    """make_system sets the prompt switches (module globals): every test leaves them off."""
    yield
    NOTE_RULE["on"] = False
    set_layout()


def note(nid="n1", text="A note.", start="2026-10-01", until=None, **scope) -> dict:
    d = {"id": nid, "text": text, "from": start, "source": "test"}
    return d | ({"until": until} if until else {}) | ({"scope": scope} if scope else {})


def system(*notes: dict, lines: int = 5) -> HandSystem:
    s = HandSystem([note_from_dict(d) for d in notes], ranker=FakeRanker(), lines=lines)
    s.start(HANDBOOK, [], [], [])
    s.notebook_events()  # the add lines of the start
    return s


def shown(notes: list[dict], request) -> list[str]:
    s = system(*notes)
    s.decide(request)
    return s.last_notebook_ids


def at(y, m, d, h=0, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=UTC)


# ---------------------------------------------------------------- what is shown


def test_only_the_file_notes_are_shown_never_news_or_documents():
    s = HandSystem([note_from_dict(note("delta", "Delta Fert: decline."))], ranker=FakeRanker())
    memo = Document(doc_id="DOC-004", available_at=T - timedelta(days=1), kind="memo", title="Memo: Delta Fert",
                    text="With immediate effect we do not quote Delta Fert cargoes.")  # fmt: skip
    s.start(HANDBOOK, [], [memo], [news("NEWS-0067", T - timedelta(days=1), CLOSE)])
    ev = s.notebook_events()
    assert [(e["op"], e["entry"]["id"], e["entry"]["type"]) for e in ev] == [("add", "delta", "rule")]
    s.begin_day(Day(date=T.date(), week=1, news=[news("NEWS-0068", T, CLOSE)], documents=[], requests=[], probes=[]))
    assert s.notebook_events() == [] and s.notebook_size() == 1
    s.decide(alex_request())
    assert s.last_notebook_ids == ["delta"]
    assert "Notebook:\n- [rule] Delta Fert: decline.\n" in s.ranker.prompts[-1]
    assert "port closed" not in s.ranker.prompts[-1] and "Memo" not in s.ranker.prompts[-1]


def test_from_date_hides_a_note_before_its_day_and_until_after():
    n = [note("alex", start="2026-10-02", until="2026-11-05")]
    assert shown(n, alex_request(at=at(2026, 10, 1, 23, 59))) == []
    assert shown(n, alex_request(at=at(2026, 10, 2))) == ["alex"]
    assert shown(n, alex_request(at=at(2026, 11, 4, 23, 59))) == ["alex"]
    assert shown(n, alex_request(at=at(2026, 11, 5))) == []


def test_from_with_a_time_keeps_the_time(tmp_path):
    """Review fix: a time in "from" was cut to 00:00, so a note from a reply at 07:08 showed on the emails before."""
    n = [note("parana", start="2026-10-16T07:09:00Z")]
    assert shown(n, alex_request(at=at(2026, 10, 16, 7, 8))) == []
    assert shown(n, alex_request(at=at(2026, 10, 16, 7, 9))) == ["parana"]
    f = tmp_path / "notes.yaml"  # the same as a YAML time (no quotes), and a time without zone is UTC
    f.write_text("notes:\n  - {id: a, text: A, from: 2026-10-16T07:09:00Z, until: 2026-10-20 12:00, source: s}\n")
    (a,) = load_notes(f)
    assert a.start == at(2026, 10, 16, 7, 9) and a.until == at(2026, 10, 20, 12)
    f.write_text("notes:\n  - {id: a, text: A, from: 2026-10-16, source: s}\n")  # a date alone: 00:00 UTC
    assert load_notes(f)[0].start == at(2026, 10, 16)


def test_scope_customer_port_code_port_name_ship_and_empty():
    r = alex_request(customer="Nile Flour")  # Gdansk -> Alexandria (EGALY), ships AB-07 and AB-09, both "Hanse Pioneer"
    notes = [
        note("all"),
        note("cust", customers=["nile flour"]),
        note("code", ports=["egaly"]),
        note("name", ports=["ALEXANDRIA"]),
        note("ship", ships=["Hanse Pioneer"]),
        note("vid", ships=["AB-09"]),
        note("load", ports=["Gdansk"]),
        note("other-cust", customers=["Delta Fert"]),
        note("other-port", ports=["Rades", "TNRAD"]),
        note("other-ship", ships=["Elbe Trader"]),
        note("part-cust", customers=["Nile"]),  # whole names only
        note("part-ship", ships=["Pioneer"]),
    ]
    s = system(*notes, lines=20)
    s.decide(r)
    assert s.last_notebook_ids == ["all", "cust", "code", "name", "ship", "vid", "load"]


def test_open_port_of_a_ship_is_not_a_voyage_port():
    r = make_request(port_names={"PLGDN": "Gdansk", "TNRAD": "Rades", "EGDAM": "Damietta", "TNSFA": "Sfax"})
    assert r.table[0].open_port == "TNSFA"
    assert shown([note("sfax", ports=["TNSFA", "Sfax"]), note("rades", ports=["Rades"])], r) == ["rades"]


def test_at_most_n_lines_in_file_order():
    s = system(*(note(f"n{i}", f"Note number {i}.") for i in range(7)), lines=5)
    s.decide(alex_request())
    assert s.last_notebook_ids == ["n0", "n1", "n2", "n3", "n4"]
    assert s.ranker.prompts[-1].count("\n- [rule] Note number") == 5


def test_token_budget_drops_notes_never_the_email():
    s = system(note("short", "Short."), note("long", "x " * 110), note("also", "Also short."))
    r = alex_request()
    plain = estimate_tokens(build_prompt(r, HANDBOOK).text)
    assert [e.id for e in s.keeper.fit(r, HANDBOOK)[0]] == ["short", "long", "also"]  # all fit 1024
    entries, prompt = s.keeper.fit(r, HANDBOOK, budget=plain + 25)  # two short lines fit, the long one does not
    assert [e.id for e in entries] == ["short", "also"]  # the long note is dropped, the later short one kept
    assert r.email.body in prompt.text and "Ships that can do it" in prompt.text
    assert s.keeper.fit(r, HANDBOOK, budget=plain - 1)[0] == []  # email too long: no notes, the email stays whole


def test_feedback_changes_nothing():
    s = system(note("cust", "Maghreb Milling: do not offer Elbe Trader.", customers=["Maghreb Milling"]))
    r = make_request(customer="Maghreb Milling")
    s.decide(r)
    before, book = s.ranker.prompts[-1], s.notebook.to_dict()
    s.learn(r, Feedback(request_id=r.request_id, accepted=False, correct="AB-09",
                        message="Not the Trader for Maghreb Milling, they had cargo claims with her. Moor."))  # fmt: skip
    s.decide(r)
    s.learn(r, Feedback(request_id=r.request_id, accepted=True, correct="AB-07", message="OK, going with that."))
    s.end_day(T.date())
    s.end_week(1)
    s.decide(r)
    assert s.ranker.prompts[-1] == before and s.notebook.to_dict() == book and s.notebook_events() == []


# ---------------------------------------------------------------- the notes file


def test_bad_notes_do_not_load():
    with pytest.raises(ValueError, match="missing"):
        note_from_dict({"id": "x", "text": "t", "from": "2026-10-01"})
    with pytest.raises(ValueError, match="unknown keys"):
        note_from_dict(note() | {"to": "2026-11-01"})
    with pytest.raises(ValueError, match="scope"):
        note_from_dict(note(vessels=["Elbe Trader"]))
    with pytest.raises(ValueError, match="limit"):
        note_from_dict(note(text="x" * LINE_CHARS))
    with pytest.raises(ValueError, match="until"):
        note_from_dict(note(start="2026-10-02", until="2026-10-02"))
    with pytest.raises(ValueError, match="must be a list"):  # review fix: it matched single letters, so never
        note_from_dict(note(customers="Delta Fert"))


def test_load_notes_reads_yaml_dates_and_refuses_two_same_ids(tmp_path):
    f = tmp_path / "notes.yaml"
    f.write_text("notes:\n  - {id: a, text: 'A.', from: 2026-10-02, source: s, scope: {ports: [EGALY]}}\n")
    (n,) = load_notes(f)
    assert n.start == at(2026, 10, 2) and n.ports == {"egaly"} and n.until is None
    assert n.entry().line() == "[rule] A." and n.entry().created == at(2026, 10, 2)
    two = "  - {id: a, text: A, from: 2026-10-02, source: s}\n  - {id: a, text: B, from: 2026-10-03, source: s}\n"
    f.write_text("notes:\n" + two)
    with pytest.raises(ValueError, match="same id"):
        load_notes(f)


@pytest.mark.parametrize("path", NOTES_FILES)
def test_both_notes_files_load_with_every_field_and_short_lines(path):
    text = (REPO / path).read_text()
    assert text.startswith("# Written by Claude (lead session) on 25 Nov 2026 from the public material of the look "
                           "world ext-1.")  # fmt: skip
    raw = yaml.safe_load(text)["notes"]
    assert 7 <= len(raw) <= 9
    for d in raw:
        assert {"id", "text", "from", "source"} <= set(d) and all(str(d[k]).strip() for k in ("id", "text", "source"))
    notes = load_notes(REPO / path)
    assert all(len(n.entry().line()) <= LINE_CHARS for n in notes)
    assert all(n.start >= at(2026, 10, 1) for n in notes)  # nothing before the first test day


def test_shape_b_names_the_scrubber_ships_and_the_old_ships():
    b = {n.id: n for n in load_notes(REPO / NOTES_FILES[1])}
    for ship in ("Hanse Pioneer", "Moorburg", "Altona Spirit", "Baakenhafen", "Norrland Star", "Kattegat Bay"):
        assert ship in b["parana-no-scrubber"].text
    assert "Norrland Star" in b["anatolia-age"].text and "Norrland Star" not in b["anatolia-age-before-lindqvist"].text
    assert b["anatolia-age-before-lindqvist"].until == b["anatolia-age"].start == at(2026, 10, 15)


# ---------------------------------------------------------------- configs and registry


@pytest.mark.parametrize("path", sorted(HAND_CONFIGS))
def test_six_configs_load_and_point_to_adapters_that_exist(path):
    c = load_config(REPO / path)
    brain = c["brain"]
    assert c["data"]["dir"] == "data/worlds/ext-1" and brain["prompt_rank"] is True
    assert brain["notebook_adapter"] == ADAPTERS[HAND_CONFIGS[path]]
    assert (REPO / brain["notebook_adapter"] / "adapter_config.json").exists()
    assert brain["hand_notes"] == f"configs/notes/look_claude_{path.split('_')[2]}.yaml"
    assert load_notes(REPO / brain["hand_notes"])
    assert brain["work_subdir"] == "ext-1-" + path.removeprefix("configs/ext_").removesuffix(".yaml").replace("_", "-")
    layout = brain.get("prompt_layout") or {}
    assert layout == ({"notebook_last": True, "age": True} if HAND_CONFIGS[path] == "t8" else {})
    assert not brain.get("note_rule")


def test_make_system_builds_v3_hand_from_the_config():
    from argo.eval.systems import SYSTEMS, make_system

    assert "V3-hand" in SYSTEMS
    cfg = load_config(REPO / "configs/ext_hand_b_t8.yaml")
    s = make_system("V3-hand", None, cfg, ranker=FakeRanker())
    assert isinstance(s, HandSystem) and s.name == "V3-hand" and s.lines == cfg["brain"]["notebook_lines"] == 5
    assert s.adapter_path == str(REPO / "runs/brain2/try8/best") and s.model == cfg["brain"]["model"]
    assert s.rank_column is True and [n.id for n in s.notes][0] == "alexandria-closed"
    with pytest.raises(ValueError, match="hand_notes"):
        make_system("V3-hand", None, {"seeds": {"global": 1}, "brain": {}}, ranker=FakeRanker())


def test_layout_of_t8_puts_the_notes_last():
    from argo.eval.systems import make_system

    s = make_system("V3-hand", None, load_config(REPO / "configs/ext_hand_a_t8.yaml"), ranker=FakeRanker())
    s.start(HANDBOOK, [], [], [])
    r = make_request(received_at=at(2026, 10, 3, 9), customer="Maghreb Milling",
                     cargo=make_cargo(discharge_ports=["TNRAD"]), table=[make_quote("A", "AB-01")])  # fmt: skip
    s.decide(r)
    text = s.ranker.prompts[-1]
    assert s.last_notebook_ids == ["maghreb-elbe-trader", "ballast-limit"]
    assert text.index("N | no ship") < text.index("Notebook:") < text.index("Reply with one letter.")
    assert "built | age |" in text


# ---------------------------------------------------------------- scripts/hand_notes_check.py (no model)


def load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_check_script_counts_notes_drops_and_tokens():
    check = load_script("hand_notes_check")
    ranker = check.FirstLine()  # no tokenizer: the rough estimate, and no `encode`
    assert not hasattr(ranker, "encode")
    s = HandSystem([note_from_dict(note("alex", start="2026-10-02", ports=["EGALY"])), note_from_dict(note("all"))],
                   ranker=ranker, lines=1)  # fmt: skip
    s.start(HANDBOOK, [], [], [])
    reqs = {"REQ-1": alex_request("REQ-1", at=at(2026, 10, 3)), "REQ-2": make_request(request_id="REQ-2")}
    rows = [{"kind": "notebook", "op": e["op"], "entry": e["entry"]} for e in s.notebook_events()]
    for rid, r in reqs.items():
        s.decide(r)
        rows.append({"kind": "decision", "split": "stream", "request_id": rid, "automatic": False,
                     "notebook_ids": s.last_notebook_ids})  # fmt: skip
    rows.append({"kind": "decision", "split": "weekly", "request_id": "REQ-3", "automatic": True, "notebook_ids": []})

    class Course:
        def request(self, rid):
            return reqs[rid]

    out = check.summarize(rows, ranker.tokens, s, Course())
    assert out["asked"] == {"stream": 2} and out["automatic_not_asked"] == 1 and out["notebook_add_lines_in_log"] == 2
    assert {k: (v["sees"], v["in_prompt"]) for k, v in out["per_note"].items()} == {"alex": (1, 1), "all": (2, 1)}
    assert out["notes_per_prompt"] == {"1": 2} and out["prompts_with_notes"] == 2
    assert out["dropped_for_line_limit"] == {"prompts": 1, "notes": 1, "line_limit": 1}
    assert out["dropped_for_token_budget"] == {"prompts": 0, "notes": 0}
    assert out["longest_prompt_tokens"] == max(ranker.tokens) < 1024 and out["ok"] is True
    assert out["notes_never_shown"] == []


def test_check_script_flags_a_note_no_email_sees():
    """Review fix: a wrong name in a scope ("Nile Flour" for "Nile Flour Mills") made a silent note."""
    check = load_script("hand_notes_check")
    ranker = check.FirstLine()
    s = HandSystem([note_from_dict(note("typo", customers=["Nile Flour"]))], ranker=ranker)
    s.start(HANDBOOK, [], [], [])
    r = make_request(request_id="REQ-1", customer="Nile Flour Mills")
    s.decide(r)
    rows = [{"kind": "decision", "split": "stream", "request_id": "REQ-1", "automatic": False,
             "notebook_ids": s.last_notebook_ids}]  # fmt: skip

    class Course:
        def request(self, rid):
            return r

    out = check.summarize(rows, ranker.tokens, s, Course())
    assert out["notes_never_shown"] == ["typo"] and out["ok"] is False


# ---------------------------------------------------------------- the run log (harness and scripts/look.py)


def test_run_log_lets_look_rebuild_the_prompt_lines_and_the_report_reads_it(tmp_path):
    """Paul's world, two stream weeks: one add line per note before the first decision, look.py gets the same
    notebook lines back from the log as the prompt had, and the report and viewer data take the new system name."""
    from argo.eval import report
    from argo.eval.harness import play
    from argo.sim.course import Course
    from argo.sim.operator import OperatorDoor

    look = load_script("look")
    course = Course.from_config(load_config())
    notes = [note("alex", "Alexandria (EGALY): decline.", start="2026-10-02", ports=["Alexandria"]),
             note("ballast", "Ballast nm over 4500: do not offer that ship.")]  # fmt: skip
    s = HandSystem([note_from_dict(d) for d in notes], ranker=FakeRanker())
    run = tmp_path / "runs" / "t-hand"
    play(s, course, OperatorDoor(), run, "smoke", "t-hand")
    out = report.build_all(tmp_path / "runs", tmp_path / "results", tmp_path / "viewer", course=course)
    assert out["runs"] == ["t-hand"] and "| t-hand | V3-hand | smoke |" in (tmp_path / "results/table.md").read_text()
    js = (tmp_path / "viewer/data.js").read_text()
    view = json.loads(js[js.index("=") + 1 :].strip().rstrip(";"))["runs"][0]
    assert view["system"] == "V3-hand" and view["notebook_by_week"]["final"] == 2
    rows = [json.loads(x) for x in (run / "log.jsonl").read_text().splitlines()]
    first = next(i for i, r in enumerate(rows) if r["kind"] == "decision")
    adds = [(r["op"], r["entry"]["id"]) for r in rows[:first] if r["kind"] == "notebook"]
    assert adds == [("add", "alex"), ("add", "ballast")]
    assert not [r for r in rows[first:] if r["kind"] == "notebook"]
    asked = [r for r in rows if r["kind"] == "decision" and not r["automatic"]]
    assert len(asked) == len(s.ranker.prompts)
    with_alex = [(r, p) for r, p in zip(asked, s.ranker.prompts, strict=True) if "alex" in r["notebook_ids"]]
    assert with_alex
    r, prompt = with_alex[0]
    lines, choice = look.notebook_from_run(run / "log.jsonl", r["request_id"])
    assert lines == ["[rule] Alexandria (EGALY): decline.", "[rule] Ballast nm over 4500: do not offer that ship."]
    assert all(f"- {line}" in prompt for line in lines) and choice == r["choice"]
