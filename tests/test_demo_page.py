"""The demo page in viewer/demo/ (docs/plans/demo-map.md, sections 10.1 and 10.2)."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent  # this checkout, not the one the shared .venv points to
sys.path.insert(0, str(REPO / "scripts"))
from polite import wait_for_memory  # noqa: E402

DEMO = REPO / "viewer/demo"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_every_js_file_passes_node_check():
    files = sorted(DEMO.rglob("*.js"))
    assert any(f.name == "world.js" for f in files)
    bad = []
    for f in files:
        r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
        if r.returncode:
            bad.append(f"{f.relative_to(REPO)}: {r.stderr.strip()}")
    assert not bad, "\n".join(bad)


@pytest.mark.skipif(not Path(CHROME).exists() or not (DEMO / "data.js").exists(),
                    reason="needs Google Chrome and viewer/demo/data.js")  # fmt: skip
def test_page_selftest_is_ok():
    # a model job may run on this laptop: wait for free memory before starting Chrome (plan rule 13)
    if wait_for_memory(2.5, 1800) is None:
        pytest.skip("not enough free memory for headless Chrome")
    url = (DEMO / "index.html").as_uri() + "?selftest=1&static=1"
    cmd = [CHROME, "--headless=new", "--disable-gpu", "--window-size=1280,720", "--virtual-time-budget=20000",
           "--dump-dom", url]  # fmt: skip
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=180).stdout
    m = re.search(r'<pre id="selftest">([^<]*)', out)
    assert m, "the page wrote no self-test result"
    res = json.loads(m.group(1).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))
    assert res["ok"], json.dumps(res["problems"], indent=1)
    assert {"1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11"} <= set(res["items"])  # 11: the short tour


@pytest.mark.skipif(not Path(CHROME).exists() or not (DEMO / "data.js").exists(),
                    reason="needs Google Chrome and viewer/demo/data.js")  # fmt: skip
@pytest.mark.parametrize("motion", ["full", "reduced"])
def test_page_animations_end_in_their_static_picture(motion):
    # ?animtest=1 plays the story and some modes with animation and compares each end picture with the static
    # one (plan 9.2), and counts redraws while idle (plan 6.7). frames=timer: virtual time runs no frame timer.
    if wait_for_memory(2.5, 1800) is None:
        pytest.skip("not enough free memory for headless Chrome")
    url = (DEMO / "index.html").as_uri() + "?animtest=1&frames=timer"
    flags = ["--force-prefers-reduced-motion"] if motion == "reduced" else []
    cmd = [CHROME, "--headless=new", "--disable-gpu", "--window-size=1280,720", "--virtual-time-budget=600000",
           *flags, "--dump-dom", url]  # fmt: skip
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=180).stdout
    m = re.search(r'<pre id="animtest">([^<]*)', out)
    assert m, "the page wrote no animation check result"
    res = json.loads(m.group(1).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))
    assert res["motion"] == motion
    assert res["ok"], json.dumps(res["problems"], indent=1)
    # the tour (17 steps) and the story (67 beats), each twice with full motion, then free play and the person
    assert res["steps"] >= (175 if motion == "full" else 90)
