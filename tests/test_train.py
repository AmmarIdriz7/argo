"""Training data for the brain (argo.models.train). No model loads here."""

from __future__ import annotations

import json
import random
from datetime import timedelta

from argo import schemas as s
from argo.models.ranker import ANSWER_PREFIX
from argo.models.train import (
    Example,
    NotebookAt,
    augmented_examples,
    drop_long,
    fake_line,
    history_examples,
    is_excluded,  # fmt: skip
    make_example,
    target_label,
    write_data_dir,
)
from test_prompt import T, request


def record(chosen: str, table=None, rid: str = "REQ-00001") -> s.HistoryRecord:
    r = request(table=table).model_copy(update={"request_id": rid, "week": None})
    return s.HistoryRecord(request=r, chosen=chosen)


def test_target_label_is_table_label_or_n():
    r = request()
    assert target_label(r, "AB-07") == "A"
    assert target_label(r, "AB-09") == "B"
    assert target_label(r, s.NO_SHIP) == "N"
    assert target_label(r, "AB-99") is None  # chosen ship not in the table: no target


def test_automatic_emails_are_not_trained():
    rec = record(s.NO_SHIP, table=[])
    assert history_examples([rec], "hb") == []


def test_example_is_test_time_prompt_and_answer():
    ex = make_example(request(), "AB-09", "Handbook text.")
    chat = ex.chat()["messages"]
    assert chat[0]["role"] == "user" and "Handbook text." in chat[0]["content"]
    assert chat[1] == {"role": "assistant", "content": f"{ANSWER_PREFIX} B"}
    assert "Notebook:" not in chat[0]["content"]


def test_notebook_lines_go_into_the_prompt():
    ex = make_example(request(), "AB-07", "hb", ["[fact] Port Rades is closed."])
    assert "Notebook:\n- [fact] Port Rades is closed." in ex.text


def test_notebook_at_uses_only_items_available_by_the_email():
    before = s.NewsItem(news_id="NEWS-1", available_at=T - timedelta(days=1), text="Gdansk port closed after a strike.")
    after = s.NewsItem(news_id="NEWS-2", available_at=T + timedelta(hours=1), text="Rades port closed, strike.")
    nb = NotebookAt([], [before, after], handbook="hb")
    lines = nb.lines(request())
    assert any("Gdansk" in x for x in lines)
    assert not any("Rades" in x for x in lines)


def test_fake_lines_change_the_answer():
    r, rng = request(), random.Random(0)
    others = {"ports": ["Abidjan (CIABJ)"], "customers": ["Baltic Feed"], "ships": ["Nordic Star"]}
    assert fake_line(r, "A", "closed_load", rng, others).label == "N"
    assert "Gdansk (PLGDN)" in fake_line(r, "A", "closed_load", rng, others).line
    assert fake_line(r, "A", "blocked_customer", rng, others).label == "N"
    refused = fake_line(r, "A", "refused_ship", rng, others)
    assert "Hanse Pioneer" in refused.line and refused.label == "B" and refused.changes
    d = fake_line(r, "A", "distractor", rng, others)
    assert d.label == "A" and not d.changes


def test_fake_lines_avoid_excluded_names():
    assert is_excluded(request(), ["Maghreb"])
    assert not is_excluded(request(), ["Delta Fert"])
    recs = [record("AB-07", rid=f"REQ-{i:05d}") for i in range(5)]
    assert augmented_examples(recs, "hb", lambda r: [], 10, seed=1, exclude=["Gdansk"]) == []
    ex = augmented_examples(recs, "hb", lambda r: [], 10, seed=1)
    assert len(ex) == 10 and all(e.kind.startswith("fake:") for e in ex)
    assert all(e.text.count("Notebook:") == 1 for e in ex)


def test_augmentation_is_seeded():
    recs = [record("AB-07", rid=f"REQ-{i:05d}") for i in range(5)]
    a = augmented_examples(recs, "hb", lambda r: [], 6, seed=3)
    b = augmented_examples(recs, "hb", lambda r: [], 6, seed=3)
    assert a == b


class FakeTok:
    """One token per word, chat template = join of contents."""

    def apply_chat_template(self, messages, tokenize=False):
        return " ".join(m["content"] for m in messages)

    def encode(self, text):
        return text.split()


def test_drop_long_counts_dropped_examples():
    short = Example("R1", "A", "a b c")
    long = Example("R2", "A", " ".join(["w"] * 50))
    kept, dropped, longest = drop_long([short, long], FakeTok(), max_len=10)
    assert kept == [short] and dropped == 1 and longest == 52


def test_write_data_dir(tmp_path):
    exs = [Example("R1", "A", "p1"), Example("R2", "N", "p2")]
    counts = write_data_dir(tmp_path, exs)
    lines = (tmp_path / "train.jsonl").read_text().splitlines()
    assert counts == {"train": 2, "valid": 0, "labels": {"A": 1, "N": 1}}
    assert json.loads(lines[1])["messages"][1]["content"] == "Answer: N"
    assert not (tmp_path / "valid.jsonl").exists()



def test_obey_cases_change_the_answer_and_skip_ids():
    from argo.models.train import obey_cases, obey_prompt

    recs = [record("AB-07", rid=f"REQ-{i:05d}") for i in range(6)] + [record(s.NO_SHIP, rid="REQ-NOSHIP")]
    cases = obey_cases(recs, 6, seed=1)
    assert len(cases) == 6 and "REQ-NOSHIP" not in {c.record.request.request_id for c in cases}
    assert [c.fake.kind for c in cases[:3]] == ["closed_load", "blocked_customer", "refused_ship"]
    for c in cases:
        assert c.fake.changes
        assert not c.follows(c.label) and c.follows(c.fake.label)
        text = obey_prompt(c, "hb", ["[fact] real line"]).text
        assert text.index(c.fake.line) < text.index("[fact] real line")
    assert len(obey_cases(recs, 6, seed=1, skip_ids={"REQ-00000", "REQ-00001"})) == 4


def test_reopened_line_keeps_the_answer():
    fl = fake_line(request(), "A", "reopened", random.Random(0), {})
    assert fl.label == "A" and not fl.changes and "reopened" in fl.line
