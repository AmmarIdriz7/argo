import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("study", Path(__file__).parents[1] / "scripts/paul_context_study.py")
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


def test_reopening_does_not_remove_customer_block():
    f = study.facts("C", "P", 12, False)
    notes = [
        {"scope": "P", "slot": "port_status", "version": 1, "text": "P closed"},
        {"scope": "P", "slot": "port_status", "version": 2, "text": "P reopened"},
        {"scope": "C", "slot": "customer", "version": 1, "text": "C blocked"},
    ]
    current = study.select_notes(notes, f, "current")
    assert "P closed" not in current
    assert "P reopened" in current and "C blocked" in current


def test_key_retrieval_excludes_other_customers():
    f = study.facts("C", "P", 12, False)
    notes = [{"scope": "Other", "slot": "customer", "version": 1, "text": "Other blocked"}]
    assert "Other blocked" in study.select_notes(notes, f, "all")
    assert "Other blocked" not in study.select_notes(notes, f, "cards")


def test_labels_and_contrast_controls():
    data = study.build()
    assert len(data["architecture"]) == 160
    pairs = {}
    for c in data["architecture"]:
        pairs.setdefault(c["pair"], []).append(c["answer"])
    assert all(sorted(x) == [False, True] for x in pairs.values())
    for ep in data["episodes"]:
        assert len(ep["events"]) == 2
        assert True in ep["answers"] and False in ep["answers"]
        assert all(ep["truth_rule"] not in e["memory_text"] for e in ep["events"])
        for event in ep["events"]:
            sent = event["sent"]
            if "cannot offer" in sent:
                assert not study.allowed(ep["truth_kind"], ep["customer"], ep["port"], event["facts"])
            elif event["alternative"]:
                assert study.allowed(ep["truth_kind"], ep["customer"], ep["port"], event["alternative"])


def test_age_boundary():
    assert study.allowed("age", "C", "P", study.facts("C", "P", 15, False))
    assert not study.allowed("age", "C", "P", study.facts("C", "P", 16, False))
    assert study.allowed("age", "C", "P", study.facts("Other", "P", 22, True))
