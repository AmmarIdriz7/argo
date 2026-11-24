"""argo.eval.demo: the data builder of the demo page, on tiny fake runs (values worked out by hand).

The fake runs use three real stream emails of Paul's world (argo-sim/data), like tests/test_report.py:
REQ-01475 (table AB-07, AB-09, AB-10; right AB-07), REQ-01476 (automatic, right NO_SHIP) and
REQ-01479 (table AB-10, AB-04; right AB-04).
"""

from __future__ import annotations

import json

import pytest

from argo.eval import demo, demo_story, metrics
from argo.sim.course import Course

COURSE = Course()
IDS = ["REQ-01475", "REQ-01476", "REQ-01479"]


def note(op, nid, typ, text, source, created, at=None, replaces=None, **extra):
    entry = {"id": nid, "type": typ, "text": text, "source": source, "created": created, "status": "active",
             "replaces": replaces, "uses": 0, **extra}  # fmt: skip
    return {"kind": "notebook", "op": op, "entry": entry, "at": at}


def decision(rid, choice, ranking):
    req = COURSE.request(rid)
    return {"kind": "decision", "split": "stream", "request_id": rid, "received_at": "", "week": req.week,
            "choice": choice, "ranking": ranking, "table": [q.vessel_id for q in req.table],
            "automatic": req.automatic, "seconds": 0.5, "notebook_ids": []}  # fmt: skip


def feedback(rid, ok, final, msg):
    return {"kind": "feedback", "request_id": rid, "accepted": ok, "final": final, "message": msg}


def write_run(root, run_id, system, rows):
    d = root / run_id
    d.mkdir(parents=True)
    cfg = {"run_id": run_id, "system": system, "tier": "smoke", "git_commit": "abc", "config_hash": "h",
           "model": "base+/Users/someone/x/runs/brain2/try4/best", "data_version": "course-1.0",
           "splits": ["stream"], "started": "2026-11-21T00:00:00Z", "finished": "2026-11-21T00:01:00Z"}  # fmt: skip
    (d / "config.json").write_text(json.dumps(cfg))
    (d / "log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows + [{"kind": "end_week", "week": 1}]))
    metrics.score_run(d, COURSE)
    return d


A_ROWS = [
    note("add", "fact-OLD", "fact", "old news", "NEWS-0001", "2026-06-01T00:00:00Z"),  # retired before the stream
    note("retire", "fact-OLD", "fact", "old news", "NEWS-0001", "2026-06-01T00:00:00Z"),
    note("add", "fact-N1", "fact", "port X closed", "NEWS-0066", "2026-09-29T16:00:00Z"),
    decision("REQ-01475", "AB-07", ["AB-07"]),
    feedback("REQ-01475", True, "AB-07", "OK"),
    note("add", "rule-REQ-01475", "rule", "a rule", "REQ-01475", "2026-10-01T07:17:00Z", at="2026-10-01T07:17:00+00:00"),
    decision("REQ-01476", "NO_SHIP", ["NO_SHIP"]),
    note("retire", "fact-N1", "fact", "port X closed", "NEWS-0066", "2026-09-29T16:00:00Z", at="2026-10-01T12:00:00+00:00"),
    note("add", "fact-N2", "fact", "port X open", "NEWS-0067", "2026-10-01T12:00:00Z", at="2026-10-01T12:00:00+00:00",
         replaces="fact-N1"),
    decision("REQ-01479", "AB-10", ["AB-10", "AB-04"]),
    note("add", "filter-REQ-01479", "filter", "filter", "REQ-01479", "", filters=[{"filter": "max_age",
         "from": "rule-REQ-01475"}], removed={"AB-10": ["max_age"]}, no_ship=False),
    note("add", "filter-REQ-90001", "filter", "filter", "REQ-90001", "", filters=[], removed={}, no_ship=True),
    feedback("REQ-01479", False, "AB-04", "No. Take Kehrwieder."),
]  # fmt: skip
B_ROWS = [decision("REQ-01475", "AB-07", ["AB-07"]), feedback("REQ-01475", True, "AB-07", "OK"),
          decision("REQ-01476", "NO_SHIP", ["NO_SHIP"]),
          decision("REQ-01479", "AB-04", ["AB-04", "AB-10"]), feedback("REQ-01479", True, "AB-04", "OK")]  # fmt: skip
CFG = {
    "world": {"name": "Paul's world"},
    "model_from": "a",
    "systems": {"a": {"run": "a-run", "name": "A", "internal": "B3", "log": True},
                "b": {"run": "b-run", "name": "B", "internal": "X", "tag": "EXTRA", "extra": True, "log": True}},
    "paired": [{"id": "b_vs_a", "a": "b", "b": "a"}],
    "events": [{"key": "mills", "label": "Mills slow down", "source": "NEWS-0066", "effect": {}}],
    "facts": {"week": 1, "silent": {"system": "a", "prefix": "No. Take"}},
    "quiz": ["REQ-01479"],
}  # fmt: skip


STORY = {
    "chapters": [{"id": "one", "title": "1 · One", "beats": [
        {"kind": "say", "text": "A takes line A on {a.stream.top1} of the {a.stream.n} emails: {a.stream}."},
        {"kind": "mail", "rid": "REQ-01479", "system": "b"},  # b answers: an extra system
        {"kind": "answer"},  # still b, still REQ-01479
        {"kind": "compare", "systems": ["a"], "text": "A took {a.ship}. {a.verdict}. The person: {a.final}."},
        {"kind": "say", "text": "B is {paired.b_vs_a.diff} points ahead (range {paired.b_vs_a.range})."},
        {"kind": "say", "text": "Week 1: {facts.week6.a.right of facts.week6.n} right."}]}],
    "glossary": [{"term": "range", "text": "Where the true value probably lies."}],
}  # fmt: skip


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    runs = tmp_path_factory.mktemp("runs")
    write_run(runs, "a-run", "B3", A_ROWS)
    write_run(runs, "b-run", "X", B_ROWS)
    return demo.build(runs, CFG, "cfg", course=COURSE, ids=IDS, story=STORY)


def test_decisions_replies_and_filters_land_on_the_right_email(data):
    a = data["decisions"]["a"]
    assert a["REQ-01475"] == {"c": "AB-07", "top3": ["AB-07"], "reply": {"ok": True, "final": "AB-07", "msg": "OK"},
                              "fired": [], "removed": {}, "no_ship": False}  # fmt: skip
    assert a["REQ-01476"]["reply"] is None  # automatic: no reply
    assert a["REQ-01479"] == {"c": "AB-10", "top3": ["AB-10", "AB-04"],
                              "reply": {"ok": False, "final": "AB-04", "msg": "No. Take Kehrwieder."},
                              "fired": [{"filter": "max_age", "note": "rule-REQ-01475"}],
                              "removed": {"AB-10": ["max_age"]}, "no_ship": False}  # fmt: skip
    assert data["decisions"]["b"]["REQ-01479"]["fired"] == []
    view = demo.episode_view(data, "a", "REQ-01479")
    assert (view["line"], view["right"], view["final"], view["fired"]) == (
        "A",
        False,
        "Kehrwieder",
        ["max_age from rule-REQ-01475"],
    )


def test_notebook_entries_and_what_is_active_at_three_emails(data):
    nb = data["notebook"]["a"]
    assert [x["id"] for x in nb] == ["fact-N1", "rule-REQ-01475", "fact-N2"]  # fact-OLD and filter rows left out
    assert nb[0]["retired_at"] == "2026-10-01T12:00:00Z" and nb[2]["replaces"] == "fact-N1"
    assert demo.active_at(nb, "REQ-01475", IDS) == ["fact-N1"]  # its own correction comes after the answer
    assert demo.active_at(nb, "REQ-01476", IDS) == ["fact-N1", "rule-REQ-01475"]
    assert demo.active_at(nb, "REQ-01479", IDS) == ["rule-REQ-01475", "fact-N2"]
    assert "b" not in data["notebook"] and data["systems"]["a"]["notebook"] and not data["systems"]["b"]["notebook"]


def test_fleet_start_plus_changes_gives_back_the_course():
    ids = COURSE.ids("stream")[:6] + COURSE.ids("stream")[150:153]
    back = demo.replay_fleet(demo.fleet_data(COURSE, ids), ids)
    for rid in ids:
        assert back[rid] == {v: [p, demo.iso(t)] for v, (p, t) in COURSE.fleet_positions(rid).items()}
    fleet = {"start": {"S1": ["P", "d1"], "S2": ["Q", "d2"]},
             "changes": [{"at": "r2", "ship": "S1", "port": "R", "free": "d3"},
                         {"at": "r3", "ship": "S2", "port": None, "free": None}]}  # fmt: skip
    assert demo.replay_fleet(fleet, ["r1", "r2", "r3"]) == {
        "r1": {"S1": ["P", "d1"], "S2": ["Q", "d2"]}, "r2": {"S1": ["R", "d3"], "S2": ["Q", "d2"]}, "r3": {"S1": ["R", "d3"]}}  # fmt: skip


def test_scores_paired_and_facts_by_hand(data):
    assert data["scores"]["a"]["stream"]["n"] == 3 and data["scores"]["a"]["stream"]["right"] == 2
    assert data["scores"]["b"]["stream"]["top1"] == 100.0
    assert data["scores"]["a"]["run"]["model"] == "base+runs/brain2/try4/best"  # no folder of this laptop
    p = data["paired"]["b_vs_a"]
    assert (p["n"], p["diff"]) == (3, 33.3)  # B right on all 3, A on 2: (0 + 0 + 1) / 3
    w = data["facts"]["week6"]
    assert (w["n"], w["nonauto"], w["a"]["right"], w["b"]["right"], w["a"]["line_b"], w["b"]["line_b"]) == (
        3,
        2,
        2,
        3,
        0,
        1,
    )
    assert data["facts"]["silent"] == {"system": "a", "n": 1, "requests": ["REQ-01479"]}
    assert data["meta"]["n"] == 3 and data["meta"]["model"] == "base" and data["quiz"] == ["REQ-01479"]
    ev = data["events"][0]
    assert (ev["day"], ev["week"], ev["public"], ev["text"]) == (
        "2026-09-29",
        0,
        True,
        "Turkish steel mills slow scrap purchases.",
    )


def test_only_correct_comes_from_the_truth_and_no_hidden_key(data):
    req = data["requests"]["REQ-01479"]
    assert set(req) == {"t", "week", "sender", "subject", "body", "customer", "cargo", "money_kind", "table",
                        "automatic", "correct"}  # fmt: skip
    assert req["correct"] == "AB-04" and [row[1] for row in req["table"]] == ["AB-10", "AB-04"]
    assert demo.hidden_keys(data) == []
    assert all("nickname" not in v for v in data["vessels"].values())
    assert demo.hidden_keys({"x": [{"score": 1}], "y": {"structured": {}}}) == [".x.[0].score", ".y.structured"]


def test_extra_system_keeps_its_tag(data):
    assert data["systems"]["b"] == {"name": "B", "internal": "X", "tag": "EXTRA", "extra": True, "log": True,
                                    "notebook": False}  # fmt: skip
    assert data["systems"]["a"]["extra"] is False


def test_a_failing_expect_names_the_check(data):
    assert demo.check(data, {"values": {"scores.a.stream": {"n": 3, "right": 2}}, "episodes": [
        {"request": "REQ-01479", "system": ["a", "b"], "ships": 2}]}) == 4  # fmt: skip
    with pytest.raises(demo.DemoCheckError, match="scores.a.stream.right: expected 3, the run files say 2"):
        demo.check(data, {"values": {"scores.a.stream.right": 3}})
    with pytest.raises(demo.DemoCheckError, match="episode REQ-01479 a line"):
        demo.check(data, {"episodes": [{"request": "REQ-01479", "system": "a", "line": "B"}]})
    with pytest.raises(demo.DemoCheckError, match="note a rule-REQ-01475 retired"):
        demo.check(data, {"notes": [{"system": "a", "id": "rule-REQ-01475", "retired": "2026-10-02"}]})


def test_right_of_marks_too_few():
    assert demo.right_of(7, 20) == "7 of 20"
    assert demo.right_of(14, 14) == "14 of 14 (too few to trust)"


def test_building_twice_gives_the_same_bytes(data, tmp_path_factory):
    runs = tmp_path_factory.mktemp("runs2")
    write_run(runs, "a-run", "B3", A_ROWS)
    write_run(runs, "b-run", "X", B_ROWS)
    again = demo.to_js(demo.build(runs, CFG, "cfg", course=COURSE, ids=IDS, story=STORY))
    assert again == demo.to_js(data) and again.startswith("window.ARGO_DEMO = {") and again.endswith("};\n")
    assert '"story":{"chapters":' in again


def test_story_texts_are_filled_from_the_data(data):
    beats = data["story"]["chapters"][0]["beats"]
    # A is right on 2 of the 3 emails: 66.7 %, and 3 is below 20
    assert beats[0]["text"] == "A takes line A on 66.7% of the 3 emails: 2 of 3 (too few to trust)."
    assert (beats[2]["rid"], beats[2]["system"]) == ("REQ-01479", "b")
    assert beats[3]["text"] == "A took Wilhelmsburg. Wrong. The person: Kehrwieder."  # AB-10 is Wilhelmsburg
    assert (
        beats[4]["text"]
        == "B is +33.3 points ahead (range "
        + demo_story.points(data["paired"]["b_vs_a"]["lo"])
        + " to "
        + demo_story.points(data["paired"]["b_vs_a"]["hi"])
        + ")."
    )
    assert beats[5]["text"] == "Week 1: 2 of 3 (too few to trust) right."
    assert data["story"]["glossary"] == [{"term": "range", "text": "Where the true value probably lies."}]


def test_story_unknown_placeholder_fails_and_names_it(data):
    bad = {"chapters": [{"id": "x", "title": "X", "beats": [{"kind": "say", "text": "Look: {a.stream.nope}."}]}]}
    with pytest.raises(demo_story.StoryError, match=r"chapter 0 \(x\) beat 1: unknown placeholder \{a.stream.nope\}"):
        demo_story.build_story(bad, data)


@pytest.mark.parametrize(
    "text", ["Right on 12.3% of them.", "Right on 12 of 30.", "Right on {a.stream.right} of {a.stream.n}."]
)
def test_story_typed_result_fails(data, text):
    bad = {"chapters": [{"id": "x", "title": "X", "beats": [{"kind": "say", "text": text}]}]}
    with pytest.raises(demo_story.StoryError, match="typed result"):
        demo_story.build_story(bad, data)
    ok = {"chapters": [{"id": "x", "title": "X", "beats": [{"kind": "say", "text": "On 1 October, week 6."}]}]}
    assert demo_story.build_story(ok, data)["chapters"][0]["beats"][0]["text"] == "On 1 October, week 6."


def test_story_extra_system_keeps_its_tag_in_every_beat_that_names_it(data):
    beats = data["story"]["chapters"][0]["beats"]
    # 0 names only A; 1 and 2: B answers; 3: compare (B still answers the email); 4: B named by name and placeholder
    assert [b["extra"] for b in beats] == [[], ["b"], ["b"], ["b"], ["b"], []]


def test_about_and_scores_parts_are_filled_and_checked(data):
    part = {"title": "About", "sections": [{"title": "Runs", "items": ["A: {a.stream}.", "{paired.b_vs_a.clear}."]}],
            "keys": [["0 to 6", "a chapter"]]}  # fmt: skip
    out = demo_story.build_story({"chapters": [], "about": part, "scores": {"intro": "{meta.n} emails."}}, data)
    clear = demo_story.fmt("clear", data["paired"]["b_vs_a"]["clear"])
    assert out["about"]["sections"][0]["items"] == ["A: 2 of 3 (too few to trust).", clear + "."]
    assert out["about"]["keys"] == [["0 to 6", "a chapter"]] and out["scores"] == {"intro": "3 emails."}
    bad = {"chapters": [], "about": {"sections": [{"items": ["ok", "Right on 12 of 30."]}]}}
    with pytest.raises(demo_story.StoryError, match=r"about\.sections\[0\]\.items\[1\]: typed result"):
        demo_story.build_story(bad, data)
    assert "about" not in demo_story.build_story({"chapters": []}, data)


def test_the_short_tour_is_built_like_a_chapter(data):
    tour = {"id": "tour", "title": "Tour", "beats": [
        {"kind": "title", "title": "T", "buttons": [{"mode": "next", "label": "Start"}]},
        {"kind": "mail", "rid": "REQ-01479", "system": "b", "step": 1},
        {"kind": "answer", "text": "I suggest {b.ship}."},
        {"kind": "say", "overview": True, "step": [], "systems": ["a", "b"], "text": "{a.stream.n} emails.",
         "bars": {"title": "Right answers", "rows": [{"system": "a", "label": "No memory"}]}}]}  # fmt: skip
    out = demo_story.build_story({"chapters": [], "tour": tour}, data)["tour"]
    assert (out["id"], out["title"], len(out["beats"])) == ("tour", "Tour", 4)
    assert out["beats"][2] == {"kind": "answer", "text": "I suggest Kehrwieder.", "system": "b", "rid": "REQ-01479",
                               "extra": ["b"]}  # fmt: skip
    assert out["beats"][3]["text"] == "3 emails." and out["beats"][3]["extra"] == ["b"]  # b is in `systems`
    assert out["beats"][3]["bars"] == tour["beats"][3]["bars"] and out["beats"][0]["buttons"] == tour["beats"][0]["buttons"]
    assert "tour" not in demo_story.build_story({"chapters": []}, data)
    bad = {"chapters": [], "tour": {"beats": [{"kind": "say", "text": "Right on 12 of 30."}]}}
    with pytest.raises(demo_story.StoryError, match="tour beat 1: typed result"):
        demo_story.build_story(bad, data)


def test_story_count_below_20_gets_the_mark():
    assert demo_story.fmt("x", {"right": 7, "n": 20}) == "7 of 20"
    assert demo_story.fmt("x", {"k": 14, "n": 14}) == "14 of 14 (too few to trust)"


def test_gate_counts_by_hand():
    """A gates file gives counts per kind; for a distractor "right" means not fooled (worked out by hand)."""
    gates = {"obey_by_kind": {"age_limit": "1/2", "refused_ship": "3/3", "distractor": "1/4"},
             "R3_obey": 80.0, "R4_fooled": 75.0}  # fmt: skip
    assert demo.gate_counts(gates) == ({"k": 4, "n": 5}, {"k": 3, "n": 4})
    with pytest.raises(ValueError, match="R3_obey: the counts 4 of 5 do not give 60.0%"):
        demo.gate_counts(gates | {"R3_obey": 60.0})


def test_try6b_gate_file_matches_the_story_numbers():
    """The real file of try 6b (23 Nov): 71 of 78 notes followed, 36 of 39 distractors followed."""
    g = json.loads((demo.REPO / "results" / "brain2_try6b_gates.json").read_text())
    assert demo.gate_counts(g) == ({"k": 71, "n": 78}, {"k": 36, "n": 39})
    assert g["pass"] == {"R1": True, "R2": False, "R3": True, "R4": False}  # it ran on the stream anyway (decision O3)


def night2_version(right, top1, change_right, change_top1, no_ship, run):
    return {"run": run, "stream": {"right": right, "n": 10, "top1": top1, "range": [0.0, 100.0]},
            "change@own": {"right": change_right, "n": 20, "top1": change_top1, "range": [0.0, 100.0]},
            "stream_no_ship_answers": no_ship, "stream_decisions_by_model": 8}  # fmt: skip


NIGHT2_FAKE = {
    "worlds": {"w": {"nb": night2_version(4, 40.0, 5, 25.0, 6, "nb-run"), "base": night2_version(7, 70.0, 12, 60.0, 0, "calc-run")}},
    "paired": {"w": {"nb - base @ stream": {"n": 10, "diff": -30.0, "lo": -50.0, "hi": -10.0, "clear": True}}},
}  # fmt: skip
NIGHT2_SPEC = {"file": "x.json", "world": "w", "versions": {"notebook": "nb", "calc": "base"},
               "paired": [{"id": "nb_vs_calc", "a": "notebook", "b": "calc"}]}  # fmt: skip


def test_night2_counts_by_hand():
    """The stream runs of 24 Nov from a facts file: counts with their n, 'no ship' of the model's answers, paired."""
    out = demo.night2_data(NIGHT2_FAKE, NIGHT2_SPEC, {"calc-run": {"right": 7, "n": 10}})
    assert out["notebook"] == {"run": "nb-run", "stream": {"right": 4, "n": 10, "top1": 40.0},
                               "change": {"right": 5, "n": 20, "top1": 25.0}, "no_ship": {"k": 6, "n": 8}}  # fmt: skip
    assert out["calc"]["stream"] == {"right": 7, "n": 10, "top1": 70.0} and out["calc"]["no_ship"] == {"k": 0, "n": 8}
    want = {"a": "notebook", "b": "calc", "n": 10, "diff": -30.0, "lo": -50.0, "hi": -10.0, "clear": True}
    assert out["nb_vs_calc"] == want
    # a run that is also in the replay must give the same counts there
    with pytest.raises(ValueError, match="night2 calc: run calc-run gives 6 of 10 in this replay, 7 of 10 in x.json"):
        demo.night2_data(NIGHT2_FAKE, NIGHT2_SPEC, {"calc-run": {"right": 6, "n": 10}})
    # 'clear' must fit the range
    bad = json.loads(json.dumps(NIGHT2_FAKE))
    bad["paired"]["w"]["nb - base @ stream"]["clear"] = False
    with pytest.raises(ValueError, match="night2 nb_vs_calc: 'clear' does not fit the range -50.0 to -10.0"):
        demo.night2_data(bad, NIGHT2_SPEC, {})


def test_night2_facts_file_matches_the_story_numbers():
    """The real copy of results/night2_facts.json and the real config: try 6b said no ship on 236 of 277 stream
    emails (ext1-v4a-n6b-full), 155 of 600 right just after a change; try 6b + weekly retraining 240 of 331 on the
    stream (ext1-v4c-n-s10-full), the calculator 231 of 331, +2.7 points (-1.8 to 7.6), not clear."""
    import yaml

    spec = yaml.safe_load((demo.REPO / "configs" / "demo.yaml").read_text())["facts"]["night2"]
    facts = json.loads((demo.REPO / spec["file"]).read_text())
    out = demo.night2_data(facts, spec, {"ext1-b3-full": {"right": 231, "n": 331}})
    nb, both, calc = out["notebook"], out["both"], out["calc"]
    assert (nb["run"], nb["no_ship"], nb["change"]) == (
        "ext1-v4a-n6b-full", {"k": 236, "n": 277}, {"right": 155, "n": 600, "top1": 25.8})  # fmt: skip
    assert (both["run"], both["stream"]) == ("ext1-v4c-n-s10-full", {"right": 240, "n": 331, "top1": 72.5})
    assert (calc["run"], calc["stream"]) == ("ext1-b3-full", {"right": 231, "n": 331, "top1": 69.8})
    p = out["both_vs_calc"]
    assert (p["n"], p["diff"], p["lo"], p["hi"], p["clear"]) == (331, 2.7, -1.8, 7.6, False)


def test_night2_placeholders_fill_the_story(data):
    view = {**data, "facts": {**data["facts"], "night2": demo.night2_data(NIGHT2_FAKE, NIGHT2_SPEC, {})}}
    beat = {"kind": "say", "text": "No ship {night2.notebook.no_ship} times. {night2.notebook.change.top1} after a change.",
            "small": "{night2.nb_vs_calc.diff} points (range {night2.nb_vs_calc.range}), {night2.nb_vs_calc.clear}."}  # fmt: skip
    out = demo_story.build_story({"chapters": [{"id": "x", "title": "X", "beats": [beat]}]}, view)
    b = out["chapters"][0]["beats"][0]
    assert b["text"] == "No ship 6 of 8 (too few to trust) times. 25.0% after a change."
    assert b["small"] == "−30.0 points (range −50.0 to −10.0), a clear difference."
