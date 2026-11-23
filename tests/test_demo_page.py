"""The demo page in viewer/demo/ (docs/plans/demo-map.md, section 10.1). The self-test part comes in step 3b."""

import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent  # this checkout, not the one the shared .venv points to

DEMO = REPO / "viewer/demo"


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
