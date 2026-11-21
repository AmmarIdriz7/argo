"""argo.eval.report: builds table, figures and play-page data from run folders, and skips what is not finished."""

from __future__ import annotations

import json

from argo.eval import report
from argo.sim.course import Course

COURSE = Course()


def write_run(root, run_id, system, choices, finished=True, tier="smoke"):
    """A tiny run on real stream ids: `choices` maps request id to the choice."""
    d = root / run_id
    d.mkdir(parents=True)
    cfg = {"run_id": run_id, "system": system, "tier": tier, "git_commit": "abc", "config_hash": "h", "model": None,
           "data_version": "course-1.0", "splits": ["stream"], "started": "2026-11-21T00:00:00Z",
           "finished": "2026-11-21T00:01:00Z" if finished else None}  # fmt: skip
    (d / "config.json").write_text(json.dumps(cfg))
    rows = []
    for rid, choice in choices.items():
        req = COURSE.request(rid)
        table = [q.vessel_id for q in req.table]
        rows.append({"kind": "decision", "split": "stream", "request_id": rid, "received_at": "", "week": req.week,
                     "choice": choice, "ranking": [choice], "table": table, "automatic": req.automatic,
                     "seconds": 0.5, "notebook_ids": []})  # fmt: skip
        rows.append({"kind": "feedback", "request_id": rid, "accepted": choice == COURSE.truth(rid).correct,
                     "final": COURSE.truth(rid).correct, "message": "ok"})  # fmt: skip
    rows.append({"kind": "notebook", "op": "add", "at": "", "entry": {"id": "n1", "type": "rule", "text": "a note",
                 "source": next(iter(choices)), "created": "", "status": "active", "replaces": None, "uses": 0}})  # fmt: skip
    rows.append({"kind": "end_week", "week": 1, "at": ""})
    (d / "log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return d


def first_five():
    return COURSE.ids("stream")[:5]


def test_find_runs_skips_unfinished_fake_and_non_runs(tmp_path):
    ids = first_five()
    write_run(tmp_path, "b3-smoke", "B3", {r: "NO_SHIP" for r in ids})
    write_run(tmp_path, "v1-smoke", "V1", {r: "NO_SHIP" for r in ids}, finished=False)
    write_run(tmp_path, "fake-x", "FAKE", {r: "NO_SHIP" for r in ids})
    (tmp_path / "night").mkdir()
    runs, notes = report.find_runs(tmp_path)
    assert [d.name for d in runs] == ["b3-smoke"]
    assert notes == ["v1-smoke: not finished, skipped"]
    assert [d.name for d in report.find_runs(tmp_path, include_fake=True)[0]] == ["b3-smoke", "fake-x"]
    assert report.find_runs(tmp_path / "missing")[0] == []


def test_build_all_writes_table_figures_and_viewer_data(tmp_path):
    ids = first_five()
    right = {r: COURSE.truth(r).correct for r in ids}
    wrong = dict(right)
    wrong[ids[0]] = "NO_SHIP" if right[ids[0]] != "NO_SHIP" else COURSE.request(ids[0]).table[0].vessel_id
    write_run(tmp_path / "runs", "b3-smoke", "B3", wrong)
    write_run(tmp_path / "runs", "v2-smoke", "V2", right)
    out = report.build_all(tmp_path / "runs", tmp_path / "results", tmp_path / "viewer", course=COURSE)

    assert out["runs"] == ["b3-smoke", "v2-smoke"]
    table = (tmp_path / "results/table.md").read_text()
    assert "| b3-smoke | B3 | smoke | - | stream | 5 | 80.0 |" in table  # 4 of 5 right, by hand
    assert "| v2-smoke | V2 | smoke | - | stream | 5 | 100.0 |" in table
    assert "too few to trust" in table  # n = 5 < 20
    assert "## Against the calculator" in table and "| v2-smoke | V2 | smoke | 5 (too few to trust) | 20.0 |" in table
    names = {p.name for p in out["figures"]}
    assert {"learning_curve.png", "bars.png"} <= names
    assert "router.png" not in names  # no results/context_scores.json

    js = (tmp_path / "viewer/data.js").read_text()
    data = json.loads(js[js.index("=") + 1 :].strip().rstrip(";"))
    assert set(data["requests"]) == set(ids)
    assert data["requests"][ids[0]]["correct"] == right[ids[0]]
    run = data["runs"][1]
    assert run["system"] == "V2" and len(run["events"]) == 5
    assert run["events"][0]["f"]["ok"] is True
    # the note's source is the first request, so it is shown with that email
    assert run["events"][0]["nb"] == [{"op": "add", "id": "n1", "type": "rule", "text": "a note"}]
    assert run["notebook_by_week"] == {"1": 1, "final": 1}


def test_build_all_with_no_runs_still_writes_files(tmp_path):
    out = report.build_all(tmp_path / "runs", tmp_path / "results", tmp_path / "viewer", course=COURSE)
    assert out["runs"] == [] and out["figures"] == []
    assert "No finished runs yet." in (tmp_path / "results/table.md").read_text()
    assert "window.ARGO_DATA" in (tmp_path / "viewer/data.js").read_text()


def test_router_figure_reads_any_nested_numbers(tmp_path):
    p = tmp_path / "context_scores.json"
    data = {"router": {"keyword": {"templates": {"n": 17, "accuracy": 1.0, "per_bin": {"rule": {"n": 6}}},
                                   "paraphrases": {"n": 80, "accuracy": 0.5}}}}  # fmt: skip
    assert report.router_bars(data) == {"keyword / templates (n=17)*": 100.0, "keyword / paraphrases (n=80)": 50.0}
    p.write_text(json.dumps(data))
    assert report.fig_router(p, tmp_path / "router.png").exists()
    assert report.fig_router(tmp_path / "missing.json", tmp_path / "r2.png") is None
