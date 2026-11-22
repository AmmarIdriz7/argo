"""scripts/error_analysis.py: one hidden cause per stream miss, on tiny fake runs over Paul's world. No model."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from argo.config import load_config
from argo.schemas import NO_SHIP
from argo.sim.course import Course

REPO = Path(__file__).resolve().parents[1]
# stream emails of Paul's world with a known cause (docs/writeup/sections/error_analysis.md)
LINE_A_RIGHT = "REQ-01475"  # pure calculator: line A AB-07 is right
AGE = "REQ-01482"  # Anatolia Steel, the only ship is 18 years old: no ship
BALLAST = "REQ-01526"  # the only ship ballasts 5,629 nm: no ship
PARANA = "REQ-01639"  # line A Norrland Star has a scrubber: Vasa Trader (line D)


@pytest.fixture(scope="module")
def ea():
    spec = importlib.util.spec_from_file_location("error_analysis", REPO / "scripts" / "error_analysis.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def course():
    return Course.from_config(load_config())


def lab(**over):
    base = {"decline_reason": None, "naive_best": "AB-01", "rules_applied": [],
            "ship_evals": [{"vessel_id": "AB-01", "hidden_exclusion": None}]}  # fmt: skip
    return base | over


def test_cause_rules(ea):
    new = {"LQ-01"}
    assert ea.cause(lab(decline_reason="port_closed"), NO_SHIP, new) == "closed_port"
    assert ea.cause(lab(decline_reason="charterer_blacklisted"), NO_SHIP, new) == "blocked_customer"
    assert ea.cause(lab(decline_reason="no_feasible_ship", naive_best=None), NO_SHIP, new) == "automatic"
    for ex, name in (("customer_max_age_15", "age_limit"), ("house_max_ballast", "ballast_habit"),
                     ("customer_refuses_ship", "maghreb_elbe"), ("customer_no_scrubber", "parana_scrubber")):  # fmt: skip
        excluded = lab(ship_evals=[{"vessel_id": "AB-01", "hidden_exclusion": ex}], rules_applied=[ex])
        assert ea.cause(excluded, "AB-02", new) == name
        assert ea.cause(excluded | {"decline_reason": "no_ship_allowed_by_customer_rules"}, NO_SHIP, new) == name
    assert ea.cause(lab(rules_applied=["ets_changes_winner"]), "AB-02", new) == "ets"
    # a rule listed in rules_applied that did not change the answer is not the cause
    assert ea.cause(lab(rules_applied=["house_max_ballast"]), "AB-01", new) == "pure_calculator"
    assert ea.cause(lab(naive_best="LQ-01"), "LQ-01", new) == "new_ships"


def fake_run(path: Path, system: str, choices: dict[str, str]) -> Path:
    path.mkdir(parents=True)
    cfg = {"run_id": path.name, "system": system, "tier": "full", "data_version": "course-1.0", "git_commit": "x"}
    (path / "config.json").write_text(json.dumps(cfg))
    rows = [{"kind": "decision", "split": "stream", "request_id": rid, "week": 1, "choice": c, "ranking": [c],
             "automatic": False} for rid, c in choices.items()]  # fmt: skip
    if system == "V4a-filter":
        rows.append({"kind": "notebook", "op": "add", "entry": {"id": f"filter-{AGE}", "type": "filter", "source": AGE,
                                                                "filters": [{"filter": "max_age", "from": "x"}]}})
    (path / "log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return path


def test_analyze_and_section_on_tiny_fake_runs(ea, course, tmp_path):
    line_a = {rid: course.request(rid).table[0].vessel_id for rid in (LINE_A_RIGHT, AGE, BALLAST, PARANA)}
    runs = {
        "V2": fake_run(tmp_path / "v2", "V2", line_a),
        "V4a-filter": fake_run(tmp_path / "f", "V4a-filter", line_a | {AGE: NO_SHIP}),
        "B4": fake_run(tmp_path / "b4", "B4", line_a | {AGE: NO_SHIP}),
    }
    res = ea.analyze(runs, course)
    assert res["n_stream"] == 4
    v2, f = res["runs"]["V2"], res["runs"]["V4a-filter"]
    assert (v2["misses"], f["misses"]) == (3, 2)
    assert {c: n for c, n in v2["misses_by_cause"].items() if n} == {"age_limit": 1, "ballast_habit": 1,
                                                                     "parana_scrubber": 1}  # fmt: skip
    assert f["misses_by_cause"]["age_limit"] == 0
    assert {m["request_id"]: m["did"] for m in v2["miss_list"]} == {AGE: "line A", BALLAST: "line A", PARANA: "line A"}
    assert ea.pick_examples(res)[0] == (AGE, "missed by V2, fixed by V4a-filter")
    md = tmp_path / "s.md"
    ea.write_md(res, course, md)
    text = md.read_text()
    assert "| Ballast habit (no ballast over 4,500 nm) |" in text and "**Example 3: REQ-01639" in text
    assert "What was right (eval side, hidden label): Vasa Trader (line D)." in text
