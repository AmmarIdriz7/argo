"""The mail preview in viewer/outlook/ and its data builder scripts/build_outlook_demo.py."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import build_outlook_demo as bod  # noqa: E402

PAGE = REPO / "viewer/outlook"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


@pytest.fixture(scope="module")
def demo():
    return bod.load_source()


@pytest.fixture(scope="module")
def page_data():
    text = (PAGE / "data.js").read_text(encoding="utf-8")
    return json.loads(text[text.index("{") :].rstrip().rstrip(";"))


def test_data_file_is_what_the_builder_makes(demo, page_data):
    out, _ = bod.build(demo)
    assert page_data == out  # data.js is not edited by hand and not out of date


def test_extract_equals_the_source(demo, page_data):
    for key, rid in (("first", "REQ-01479"), ("later", "REQ-01655")):
        scene, req, dec = page_data[key], demo["requests"][rid], demo["decisions"]["reads"][rid]
        assert scene["rid"] == rid
        for field in ("body", "table", "sender", "subject", "t", "customer"):
            assert scene["request"][field] == req[field]
        assert scene["answer"] == dec["c"]
        assert scene["reply"] == dec["reply"]
    for key in page_data["scores"]:
        assert page_data["scores"][key] == demo["scores"][key]["stream"]


def test_the_story_by_hand(page_data):
    # read off viewer/demo/data.js by hand
    first, later = page_data["first"], page_data["later"]
    assert (first["answer"], first["reply"]["final"], first["reply"]["ok"]) == ("AB-10", "AB-04", False)
    assert (later["answer"], later["reply"]["final"], later["reply"]["ok"]) == ("AB-06", "AB-06", True)
    assert later["without_notebook"] == {"once": "AB-10", "calc": "AB-10"}
    assert page_data["note"]["id"] == "rule-REQ-01479"
    assert page_data["note"]["text"].endswith("Wilhelmsburg is from 2008. KW instead.")
    assert page_data["days_later"] == 20  # 1 Oct to 21 Oct
    for scene in (first, later):  # the page says "earns most" about the first row of the ship table
        assert scene["request"]["table"][0][7] == max(row[7] for row in scene["request"]["table"])
    assert (first["request"]["table"][0][1], later["request"]["table"][0][1]) == ("AB-10", "AB-10")
    assert page_data["too_old"] == ["AB-10", "AB-12"]  # built 2008 and 2010: older than 15 years in 2026
    assert [e["id"] for e in page_data["same_rule"]][0] == "rule-REQ-01479"
    assert (page_data["scores"]["base"]["right"], page_data["scores"]["once"]["right"]) == (108, 230)
    assert (page_data["scores"]["reads"]["right"], page_data["scores"]["calc"]["right"]) == (213, 231)
    assert (page_data["scores"]["replay"]["right"], page_data["scores"]["both"]["right"]) == (224, 223)
    assert max(s["right"] for k, s in page_data["scores"].items() if k != "calc") < 231  # "do not beat the calculator"
    assert page_data["rule_group"] == {"key": "old_age_15", "n": 20, "right": 2}
    assert page_data["vessels"]["AB-06"] == {"name": "Ottensen", "built": 2011, "size": "handy"}


def test_every_score_has_n(page_data):
    scores = [*page_data["scores"].values(), page_data["rule_group"]]
    assert len(scores) == 7
    for score in scores:
        assert score["n"] > 0 and 0 <= score["right"] <= score["n"]
    for score in page_data["scores"].values():  # the percent the page computes is the percent of the run file
        assert round(100 * score["right"] / score["n"], 1) == score["top1"]
    app = (PAGE / "app.js").read_text(encoding="utf-8")
    assert "score: '{right} of {n} emails ({pct}%)'" in app  # the one text every score goes through
    assert "sc.n < 20" in app  # the mark "too few to trust"
    typed = re.findall(
        r"\d{2,}",
        app[
            app.index("var T = {") : app.index("// ---------------------------------------------------------------- 2.")
        ],
    )
    assert typed == []  # no number is typed into the texts: they come from data.js


def test_the_builder_stops_when_the_story_is_not_true(demo):
    broken = json.loads(json.dumps(demo))
    broken["decisions"]["reads"]["REQ-01655"]["reply"]["ok"] = False
    with pytest.raises(SystemExit, match="not right on the later email"):
        bod.build(broken)
    broken = json.loads(json.dumps(demo))
    broken["notebook"]["reads"] = [e for e in broken["notebook"]["reads"] if e["source"] != "REQ-01479"]
    with pytest.raises(SystemExit, match="exactly one rule note"):
        bod.build(broken)


def test_the_hidden_version_is_nowhere():
    for path in sorted(PAGE.iterdir()):
        if not path.is_file() or path.name.startswith("."):
            continue  # the .vercel folder of the publish tool is not part of the page
        text = path.read_text(encoding="utf-8")
        assert "filter" not in text.lower(), path.name
        assert "simple code" not in text.lower(), path.name
        assert "EXTRA" not in text, path.name


def test_page_uses_only_local_files():
    html = (PAGE / "index.html").read_text(encoding="utf-8")
    refs = re.findall(r'(?:src|href)="([^"]+)"', html)
    assert sorted(refs) == ["app.js", "data.js", "style.css"]
    for ref in refs:
        assert (PAGE / ref).exists()
    css = (PAGE / "style.css").read_text(encoding="utf-8")
    assert "url(" not in css and "@import" not in css
    links = re.findall(r"https?://[^'\" )]+", (PAGE / "app.js").read_text(encoding="utf-8"))
    assert links == ["https://argo-harbor.vercel.app"]  # the one link out: the full demo


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_every_step_has_a_state_and_no_early_verdict():
    assert subprocess.run(["node", "--check", str(PAGE / "app.js")], capture_output=True).returncode == 0
    r = subprocess.run(["node", str(REPO / "scripts/outlook_steps.js")], capture_output=True, text=True)
    res = json.loads(r.stdout)
    assert res["ok"], res["problems"]
    assert [s["id"] for s in res["steps"]][:3] == ["start", "inbox", "open"]
    assert len(res["steps"]) == 13
    assert [s["n"] for s in res["steps"] if s["phase"] == "sent"] == [6, 10, 11, 12]


@pytest.mark.skipif(not Path(CHROME).exists(), reason="needs Google Chrome")
@pytest.mark.parametrize("size", ["1280,720", "1440,900"])
def test_page_selfcheck_in_chrome(size):
    from polite import wait_for_memory

    if wait_for_memory(2.5, 600) is None:
        pytest.skip("not enough free memory for headless Chrome")
    url = (PAGE / "index.html").as_uri() + "?check=1"
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        f"--window-size={size}",
        "--virtual-time-budget=5000",
        "--dump-dom",
        url,
    ]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=120).stdout
    m = re.search(r'<pre id="selfcheck">([^<]*)', out)
    assert m, "the page wrote no self-check result"
    res = json.loads(m.group(1).replace("&quot;", '"').replace("&amp;", "&"))
    assert res["ok"] and res["steps"] == 13, res["problems"]
