"""Fresh start, WP3 (docs/plans/fresh-build-design.md, section 3 and section 4 "WP3"): the fresh configs load and
have their keys, the registry knows the F- systems and no longer knows the code solution, the removed files are
gone, and the jobs files have no B4 or B5 job. No model is loaded and nothing is run."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import warnings

import pytest
import yaml

from argo.config import REPO, load_config
from argo.eval import systems
from argo.models.system_hand import load_notes

CONFIGS = REPO / "configs"
FRESH = ("fresh_look", "fresh_check", "fresh_gateb", "fresh_filing", "fresh_noteout", "fresh_wrongnote", "fresh_guess")
REMOVED_NAMES = ("V3-filter", "V4a-filter", "V3-hand-filter", "V4a-rules")
# The keys of design section 3, written out by hand (not read from the file under test).
FRESH_KEYS = {"model", "adapter", "adapter_override", "chosen_file", "thresholds", "thresholds_override",
              "ask_all_ships", "log_prompts", "filing", "filing_min", "cards", "weekly", "grid", "solution2",
              "practice", "gates"}  # fmt: skip
SUB_KEYS = {
    "thresholds": {"q1", "q2"},
    "cards": {"hand_notes", "hand_notes_drop", "hand_notes_always", "extra_notes", "from_json", "drop_sources",
              "history_notes", "stream_docs"},
    "weekly": {"sure", "other_customers", "frames_per_card", "max_cases", "replay_per_new", "practice_per_new",
               "epochs", "learning_rate", "weak_boost", "train_ended"},
    "grid": {"per_kind", "reopened"},
    "solution2": {"adapter", "q1_from"},
    "practice": {"cases", "extra_cases", "replay_cases", "history_share", "filing_share", "s2_cases", "epochs",
                 "paul_pairs", "shapes_out"},
    "gates": {"a", "b", "c", "works"},
}  # fmt: skip
R4 = "runs/fresh-r4-ext1-1"


def cfg(name: str) -> dict:
    return load_config(CONFIGS / f"{name}.yaml")


def own(name: str) -> dict:
    """Only what the file itself says (without the files it builds on)."""
    return yaml.safe_load((CONFIGS / f"{name}.yaml").read_text())


# ---------------------------------------------------------------- the configs


@pytest.mark.parametrize("name", FRESH)
def test_every_fresh_config_loads_and_has_the_keys_of_section_3(name):
    c = cfg(name)
    assert set(c["fresh"]) == FRESH_KEYS | ({"guess"} if name == "fresh_guess" else set())
    for key, subs in SUB_KEYS.items():
        assert set(c["fresh"][key]) == subs, key
    assert c["operator"]["explain"] in (False, True, "plain")
    assert c["fresh"]["filing"] in ("key", "model")
    assert c["fresh"]["model"] == "mlx-community/Qwen2.5-3B-Instruct-4bit"
    assert c["brain"]["notebook_adapter"] is None
    # the base settings of ext.yaml come through the `extends` chain: seeds, memory limits, LoRA settings
    assert c["seeds"]["global"] == 20261120 and c["data"]["sim_dir"] == "sim-ext"
    assert (c["brain"]["rank"], c["brain"]["num_layers"], c["brain"]["max_seq_length"]) == (8, 8, 1024)
    assert c["memory"]["lora_batch_size"] == 1


def test_the_look_config_has_the_numbers_of_the_design():
    f = cfg("fresh_look")["fresh"]
    assert cfg("fresh_look")["operator"]["explain"] is True
    assert cfg("fresh_look")["data"]["dir"] == "data/worlds/ext-1"
    assert f["thresholds"] == {"q1": 0.5, "q2": 0.5} and f["thresholds_override"] is None
    assert f["adapter"] is None and f["adapter_override"] is None and f["chosen_file"] == "chosen.json"
    assert (f["ask_all_ships"], f["log_prompts"], f["filing"], f["filing_min"]) == (False, False, "key", 0.5)
    assert f["cards"] == {"hand_notes": "configs/notes/look_claude_a.yaml",
                          "hand_notes_drop": ["eu-carbon-cost", "maghreb-elbe-trader"],
                          "hand_notes_always": [], "extra_notes": None, "from_json": None,
                          "drop_sources": [], "history_notes": True, "stream_docs": False}  # fmt: skip
    assert cfg("fresh_look")["operator"]["history_reasons"] is True
    assert cfg("fresh_look")["operator"]["rules_out"] is True
    assert f["weekly"] == {"sure": 0.9, "other_customers": 2, "frames_per_card": 20, "max_cases": 600,
                           "replay_per_new": 1.0, "practice_per_new": 0.5, "epochs": 1, "learning_rate": 2.0e-5,
                           "weak_boost": 2.0, "train_ended": True}  # fmt: skip
    assert f["grid"] == {"per_kind": 15, "reopened": True} and f["solution2"] == {"adapter": None, "q1_from": None}
    assert f["practice"] == {"cases": 6000, "extra_cases": 2000, "replay_cases": 1000, "history_share": 0.15,
                             "filing_share": 0.2, "s2_cases": 3000, "epochs": 1, "paul_pairs": None,
                             "shapes_out": ["named_ship"]}  # fmt: skip
    g = f["gates"]
    assert g["a"] == {"cases": 600, "catch": 0.9, "false_no": 0.03, "shape_min": 0.8, "seed_offset": 1000,
                      "filing_cases": 200, "filing_min": 0.9}  # fmt: skip
    assert g["b"] == {"safe_min": 0.97, "delta_min": 0.5, "grid": [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.98]}
    assert g["c"] == {"delta_min": 59, "safe_broken_max": 6}
    assert g["works"] == {"delta_min": 46, "safe_broken_max": 6, "operator_min": 19}  # half of 91, half of 37


def test_the_hand_notes_named_in_the_configs_exist():
    ids = {n.id for n in load_notes(REPO / cfg("fresh_look")["fresh"]["cards"]["hand_notes"])}
    assert set(cfg("fresh_look")["fresh"]["cards"]["hand_notes_drop"]) <= ids
    always = cfg("fresh_gateb")["fresh"]["cards"]["hand_notes_always"]
    assert always == ["anatolia-age", "maghreb-elbe-trader", "ballast-limit"] and set(always) <= ids


def test_the_check_config_points_at_ext_seed2_and_has_no_hand_notes():
    c = cfg("fresh_check")
    assert c["data"]["dir"] == "data/worlds/ext-seed2"
    assert c["data"]["version"] == "argo-ext-1.0-seed20261202"
    assert c["data"] == load_config(CONFIGS / "ext_seed2.yaml")["data"]
    assert c["fresh"]["cards"]["hand_notes"] is None
    assert c["fresh"]["cards"]["hand_notes_drop"] == ["eu-carbon-cost", "maghreb-elbe-trader"]  # the look config's
    assert c["operator"] == {"explain": True, "history_reasons": True, "rules_out": True}
    assert c["fresh"]["cards"]["history_notes"] is True and c["fresh"]["practice"]["shapes_out"] == ["named_ship"]
    assert own("fresh_check")["operator"]["rules_out"] is True  # said in the file itself too
    assert own("fresh_check")["fresh"]["practice"] == {"shapes_out": ["named_ship"]}
    assert own("fresh_check")["fresh"]["cards"]["stream_docs"] is False  # only the operator teaches, here too
    assert own("fresh_check")["fresh"]["weekly"] == {"train_ended": True}
    assert own("fresh_check")["fresh"]["grid"] == {"reopened": True}  # the column "Alexandria after it reopens"
    assert c["fresh"]["grid"] == {"per_kind": 15, "reopened": True}


@pytest.mark.parametrize("name", FRESH)
def test_the_reopened_column_is_on_in_every_fresh_config(name, tmp_path, monkeypatch):
    """PLAN_CENTRAL.md section 6, change 6: the grid has the column "Alexandria after it reopens". The system only
    hands the switch to the harness (grid_reopened, like grid_per_kind)."""
    from argo.fresh.system import fresh_config

    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path))  # never read the real chosen.json
    c = cfg(name)
    assert c["fresh"]["grid"]["reopened"] is True and fresh_config(c).grid_reopened is True


@pytest.mark.parametrize("name", ["ext", "night", "ext_seed2", "exam", "ext_r", "seed2_r"])
def test_the_reopened_column_is_off_in_the_old_configs(name, tmp_path, monkeypatch):
    """Without the key the grid is as before: no column, and the harness writes no "grid" into config.json."""
    from argo.fresh.system import fresh_config

    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path))  # never read the real chosen.json
    c = cfg(name)
    assert "reopened" not in ((c.get("fresh") or {}).get("grid") or {})
    assert fresh_config(c).grid_reopened is False


@pytest.mark.parametrize("name", FRESH)
def test_the_two_rules_are_out_in_every_fresh_config(name):
    """PLAN_ABLATION.md change 8 (decision of 28 Nov): no feedback and no memo of EU carbon and the named-ship
    rule, no made-up named-ship case, no hand note of either rule."""
    c = cfg(name)
    assert c["operator"]["rules_out"] is True and c["fresh"]["practice"]["shapes_out"] == ["named_ship"]
    assert {"eu-carbon-cost", "maghreb-elbe-trader"} <= set(c["fresh"]["cards"]["hand_notes_drop"])


@pytest.mark.parametrize("name", FRESH)
def test_only_the_operator_teaches_in_every_fresh_config(name, tmp_path, monkeypatch):
    """PLAN_CENTRAL.md section 6, changes 3 and 5 (default 1 of section 8): the news and memos of the 8 weeks are
    not filed, and weekly training also trains port cards and cards with a known end."""
    from argo.fresh.system import fresh_config

    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path))  # never read the real chosen.json
    c = cfg(name)
    assert c["fresh"]["cards"]["stream_docs"] is False and c["fresh"]["weekly"]["train_ended"] is True
    fc = fresh_config(c)
    assert fc.stream_docs is False and fc.weekly.train_ended is True


@pytest.mark.parametrize("name", ["ext", "night", "ext_seed2", "exam", "ext_r", "seed2_r"])
def test_only_the_operator_teaches_is_off_in_the_old_configs(name, tmp_path, monkeypatch):
    """Without the two keys the system files every day's news and memos and leaves out the cards with a known
    end, as before."""
    from argo.fresh.system import fresh_config

    monkeypatch.setenv("FRESH_RESULTS", str(tmp_path))  # never read the real chosen.json
    c = cfg(name)
    assert "stream_docs" not in ((c.get("fresh") or {}).get("cards") or {})
    assert "train_ended" not in ((c.get("fresh") or {}).get("weekly") or {})
    fc = fresh_config(c)
    assert fc.stream_docs is True and fc.weekly.train_ended is False


@pytest.mark.parametrize("name", ["ext", "night", "ext_seed2", "exam", "ext_r", "seed2_r"])
def test_the_old_notes_are_off_in_the_old_configs(name):
    """PLAN_ABLATION.md changes 1, 2 and 8 are switched on only in the fresh configs: an old config gives the old
    emails the label's own notes, no system files them at the start, every email gets feedback, every document is
    handed over and practice makes every shape."""
    c = cfg(name)
    assert not (c.get("operator") or {}).get("history_reasons")
    assert not ((c.get("fresh") or {}).get("cards") or {}).get("history_notes")
    assert not (c.get("operator") or {}).get("rules_out")
    assert not ((c.get("fresh") or {}).get("practice") or {}).get("shapes_out")


def test_no_fresh_config_points_at_the_exam_world():
    exam = load_config(CONFIGS / "exam.yaml")["data"]
    assert exam["dir"] == "data/worlds/ext-seed3"
    for path in sorted(CONFIGS.glob("fresh_*.yaml")):
        c = load_config(path)
        assert c["data"]["dir"] in ("data/worlds/ext-1", "data/worlds/ext-seed2"), path.name
        assert c["data"]["version"] != exam["version"], path.name
        assert "seed3" not in path.read_text() and "exam" not in str(own(path.stem).get("extends")), path.name
    assert {p.stem for p in CONFIGS.glob("fresh_*.yaml")} == set(FRESH)  # this test file knows every fresh config


def test_the_gate_b_config_asks_every_ship_and_logs_the_prompts():
    c = cfg("fresh_gateb")
    assert c["fresh"]["ask_all_ships"] is True and c["fresh"]["log_prompts"] is True
    assert c["operator"]["explain"] is True and c["fresh"]["filing"] == "key"


def test_the_filing_config_has_plain_speech_and_filing_by_the_model():
    c = cfg("fresh_filing")
    assert c["operator"]["explain"] == "plain" and c["fresh"]["filing"] == "model"
    assert own("fresh_filing") == {"extends": "fresh_look.yaml", "operator": {"explain": "plain"},
                                   "fresh": {"filing": "model"}}  # fmt: skip


def test_the_guess_config_is_the_look_config_plus_keep():
    """F-R6 runs with everything of R2 (fresh_look.yaml); it only adds fresh.guess.keep."""
    assert own("fresh_guess") == {"extends": "fresh_look.yaml", "fresh": {"guess": {"keep": 1}}}
    c = cfg("fresh_guess")
    c["fresh"].pop("guess")
    assert c == cfg("fresh_look")


@pytest.mark.parametrize("name", ["fresh_noteout", "fresh_wrongnote"])
def test_the_bonus_configs_keep_the_chosen_file_and_set_only_the_adapter(name):
    """D32: the thresholds stay the frozen gate-B ones (from the chosen file), only the adapter is overridden."""
    f, look = cfg(name)["fresh"], cfg("fresh_look")["fresh"]
    assert f["chosen_file"] == "chosen.json" and f["thresholds_override"] is None
    assert f["thresholds"] == look["thresholds"]
    assert f["adapter_override"] == f"{R4}/weekly/week08/adapter"
    assert f["cards"]["from_json"] == f"{R4}/cards/week08/cards.json"
    assert f["cards"]["drop_sources"] == ["operator"]
    assert f["filing"] == "key" and cfg(name)["operator"]["explain"] is True  # as in R4


def test_wrongnote_is_noteout_plus_one_false_note():
    out, wrong = cfg("fresh_noteout"), cfg("fresh_wrongnote")
    assert out["fresh"]["cards"]["extra_notes"] is None
    assert wrong["fresh"]["cards"]["extra_notes"] == "configs/notes/fresh_wrong.yaml"
    wrong["fresh"]["cards"]["extra_notes"] = None
    assert wrong == out
    notes = load_notes(REPO / "configs/notes/fresh_wrong.yaml")  # the same loader as the hand notes
    assert [n.text for n in notes] == ["Customer rule for Atlas Cement: they do not take ships with a scrubber."]
    assert notes[0].customers == {"atlas cement"} and not notes[0].ports and not notes[0].ships
    assert notes[0].start.date().isoformat() == "2026-10-01" and notes[0].until is None


# ---------------------------------------------------------------- the registry


def test_the_fresh_names_are_in_the_registry_and_the_code_solution_is_not():
    assert systems.FRESH_NAMES == ("F-R1", "F-R2", "F-R3", "F-R4", "F-R5", "F-GIVEN", "F-S2", "F-R6", "F-R8", "F-R9")
    assert set(systems.FRESH_NAMES) <= set(systems.SYSTEMS)
    assert not set(REMOVED_NAMES) & set(systems.SYSTEMS)
    assert len(set(systems.SYSTEMS)) == len(systems.SYSTEMS)
    for old in ("B3", "V1", "V2", "V3", "V4a", "V4b-replay", "V4c", "V3-hand"):  # the old runs can still be rebuilt
        assert old in systems.SYSTEMS


@pytest.mark.parametrize("name", REMOVED_NAMES)
def test_make_system_refuses_a_removed_name(name):
    with pytest.raises(ValueError, match="unknown system"):
        systems.make_system(name, None, {"seeds": {"global": 1}, "brain": {}}, ranker=object())


def test_a_fresh_name_goes_to_make_fresh_system(monkeypatch):
    """make_system hands a fresh name on, with the test's ranker as the score model. A stand-in module is used, so
    this test does not depend on the real argo.fresh.system (another work package)."""
    import sys
    import types

    seen = []
    fake = types.ModuleType("argo.fresh.system")
    fake.make_fresh_system = lambda name, cfg, model=None, score_model=None: seen.append(
        (name, cfg, model, score_model)) or "the system"  # fmt: skip
    monkeypatch.setitem(sys.modules, "argo.fresh.system", fake)
    c, ranker = {"seeds": {"global": 1}}, object()
    assert systems.make_system("F-R4", None, c, model="m", ranker=ranker) == "the system"
    assert seen == [("F-R4", c, "m", ranker)]


def test_the_registry_does_not_import_the_fresh_package_at_module_level():
    text = (REPO / "src/argo/eval/systems.py").read_text()
    top = [line for line in text.splitlines() if line.startswith(("import ", "from "))]
    assert top and not any("argo.fresh" in line for line in top)


# ---------------------------------------------------------------- what was removed


def removed() -> dict:
    return json.loads((REPO / "results/fresh/removed.json").read_text())


def test_the_removed_files_are_gone_and_the_kept_files_are_there():
    r = removed()
    assert r["removed_system_names"] == list(REMOVED_NAMES)
    assert len(r["removed_files"]) == 10
    for item in r["removed_files"]:
        assert not (REPO / item["file"]).exists(), item["file"]
    for item in r["removed_parts"]:
        assert (REPO / item["file"]).exists(), item["file"]
    for path in ("src/argo/models/system_filter.py", "src/argo/context/rule_learner.py",
                 "tests/test_system_filter.py", "tests/test_rule_learner.py"):  # fmt: skip
        assert (REPO / path).exists()  # design D3: the funnel imports these two modules
    assert "HandFilterSystem" not in (REPO / "src/argo/models/system_hand.py").read_text()
    import argo.eval.funnel  # noqa: F401  (still imports after the removal)


def naming_removed(root) -> set[str]:
    """The grep of the design: `grep -rn "V3-filter|V4a-filter|V3-hand-filter|V4a-rules" src scripts configs`."""
    found = set()
    for folder in ("src", "scripts", "configs"):
        for path in (root / folder).rglob("*"):
            if path.is_file() and path.suffix in (".py", ".sh", ".yaml", ".yml", ".md", ".json", ".txt"):
                if any(name in path.read_text(errors="ignore") for name in REMOVED_NAMES):
                    found.add(path.relative_to(root).as_posix())
    return found


def can_start_a_run(file: str) -> bool:
    """A config or a shell script can start a system by its name. A .py file cannot: make_system refuses the name."""
    return file.startswith("configs/") or file.endswith(".sh")


def unlisted(found: set[str], listed: set[str]) -> tuple[set[str], set[str]]:
    """(bad, only a note). Bad: a config or shell script not on the list names a removed system. Only a note: some
    other file does (for example a comment "unlike V4a-filter" in a new script); that must not stop the night."""
    extra = found - listed
    bad = {f for f in extra if can_start_a_run(f)}
    return bad, extra - bad


def test_only_listed_files_still_name_a_removed_system():
    found = naming_removed(REPO)
    listed = {item["file"] for item in removed()["still_names_removed_systems"]}
    assert listed <= found  # the list is not stale: every listed file is there and still names one
    bad, note = unlisted(found, listed)
    assert bad == set()
    if note:  # shown in the pytest summary; the lead adds the file to removed.json or takes the name out
        warnings.warn(f"not in results/fresh/removed.json but names a removed system: {sorted(note)}", stacklevel=1)
    assert not any(can_start_a_run(f) for f in listed)
    assert {f for f in listed if f.startswith("scripts/")} <= set(
        removed()["old_scripts_that_read_old_run_folders_of_removed_systems"])  # fmt: skip


def test_a_comment_in_a_new_script_is_a_note_but_a_config_or_shell_script_is_bad(tmp_path):
    for file, text in (("scripts/new_report.py", "# unlike V4a-filter, the model decides\n"),
                       ("src/argo/x.py", "print('nothing old here')\n"),
                       ("configs/new.yaml", "system: V4a-rules\n"),
                       ("scripts/new_night.sh", "run --system V3-hand-filter\n"),
                       ("scripts/old.py", "NAME = 'V3-filter'\n")):  # fmt: skip
        (tmp_path / file).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / file).write_text(text)
    found = naming_removed(tmp_path)
    assert found == {"scripts/new_report.py", "configs/new.yaml", "scripts/new_night.sh", "scripts/old.py"}
    bad, note = unlisted(found, {"scripts/old.py"})
    assert bad == {"configs/new.yaml", "scripts/new_night.sh"} and note == {"scripts/new_report.py"}


def test_the_removed_list_is_known_to_git():
    """Three tests here read results/fresh/removed.json. If it is not committed with them, they fail on a fresh
    checkout. So the file must be staged or committed, and must not be git-ignored."""
    file = "results/fresh/removed.json"
    if shutil.which("git") is None or not (REPO / ".git").exists():
        pytest.skip("not a git checkout")
    known = subprocess.run(["git", "ls-files", "--", file], cwd=REPO, capture_output=True, text=True)
    assert known.stdout.split() == [file], f"run: git add {file}"
    ignored = subprocess.run(["git", "check-ignore", "-q", "--no-index", file], cwd=REPO)
    assert ignored.returncode == 1


def test_nothing_points_at_a_removed_file():
    names = ("system_rules", "no_model_run", "filter_stats", "ext_rules_", "ext_handfilter_", "HandFilterSystem",
             "RulesSystem")  # fmt: skip
    hits = []
    for folder in ("src", "scripts", "configs", "tests"):
        for path in (REPO / folder).rglob("*"):
            if path.is_file() and path.suffix in (".py", ".sh", ".yaml") and path.name != "test_fresh_configs.py":
                text = path.read_text(errors="ignore")
                hits += [(str(path.relative_to(REPO)), n) for n in names if n in text]
    assert hits == []
    assert not re.search(r"V4a-rules|V3-hand-filter", (REPO / "scripts/night3.sh").read_text())


# ---------------------------------------------------------------- the jobs files and .gitignore


def job_system(job: dict) -> str:
    if "system" in job:
        return job["system"]
    cmd = [str(x) for x in job["cmd"]]
    return cmd[cmd.index("--system") + 1] if "--system" in cmd else ""


@pytest.mark.parametrize("name", ["jobs.yaml", "jobs_ext.yaml"])
def test_the_jobs_files_have_no_b4_b5_and_no_code_solution_job(name):
    jobs = yaml.safe_load((CONFIGS / name).read_text())["jobs"]
    used = [job_system(j) for j in jobs]
    assert "B3" in used and "V2" in used  # the file is still a real job list
    assert not {"B4", "B5", *REMOVED_NAMES} & set(used)
    assert all(s in systems.SYSTEMS for s in used if s)  # every job names a system the registry still knows
    ids = [j["id"] for j in jobs]
    assert not [i for i in ids if re.search(r"(^|-)b[45]-|filter|rules", i)]
    assert len(set(ids)) == len(ids)


def test_gitignore_has_the_dry_run_folders():
    lines = (REPO / ".gitignore").read_text().splitlines()
    for want in ("results/fresh-dry/", "runs/dry-*/", "runs/fresh-night-dry/"):
        assert want in lines
