"""Screenshots of the demo page with headless Chrome (docs/plans/demo-map.md, section 10.3).

    .venv/bin/python scripts/polite.py -- .venv/bin/python scripts/demo_shots.py [--only <name part>]

Takes one picture per entry of SHOTS into results/demo_shots/ (git-ignored). One Chrome at a time, one after
another, never in parallel. Before each Chrome call it waits until enough memory is free (a model job may run
on this laptop at the same time, rule 13). Then open the pictures and look at them.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from polite import wait_for_memory  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
PAGE = REPO / "viewer/demo/index.html"
OUT = REPO / "results/demo_shots"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
MIN_FREE_GB = 2.5
MAX_WAIT_S = 1800

# (name, URL query, window size). Later steps add the story beats here.
SHOTS: list[tuple[str, str, tuple[int, int]]] = [
    ("whole", "static=1", (1280, 720)),
    ("r01539", "r=REQ-01539&static=1", (1280, 720)),
    ("r01573", "r=REQ-01573&static=1", (1280, 720)),
    ("r01616", "r=REQ-01616&static=1", (1280, 720)),
    ("sheet", "sheet=1&static=1", (1280, 1400)),
    ("r01539-big", "r=REQ-01539&static=1", (1920, 1080)),
    ("card-ship", "r=REQ-01539&static=1&pick=AB-04", (1280, 720)),
    ("card-port", "r=REQ-01616&static=1&pick=BRRIG", (1280, 720)),
    # every port on its coast, region by region
    ("coast-northsea", "fit=NLRTM,NLAMS,BEANR,DEHAM,FRURO,GBIMM&static=1", (1280, 720)),
    ("coast-baltic", "fit=DEHAM,PLGDN,LTKLJ,LVRIX&static=1", (1280, 720)),
    ("coast-west", "fit=ESBIO,ESTAR,ESCRS,ESVLC,ESCAR,DZALG,DZORN,MACAS,MAJFL&static=1", (1280, 720)),
    ("coast-east", "fit=TRALI,TRNEM,TRISK,TRDRC,TRMER,ROCND,EGALY,EGDAM,TNSFA,TNRAD,ITRAN&static=1", (1280, 720)),
    ("coast-africa", "fit=SNDKR,CIABJ,GHTEM,NGAPP,NGONN&static=1", (1280, 720)),
    ("coast-brazil", "fit=BRSSZ,BRPNG,BRRIG&static=1", (1280, 720)),
    # routes through the narrow waters: Bosphorus and Dardanelles; Gulf of Izmit to the Bonny river; Danish straits; Seine
    ("route-constanta", "r=REQ-01585&static=1", (1280, 720)),
    ("route-onne", "r=REQ-01570&static=1", (1280, 720)),
    ("route-riga", "r=REQ-01592&static=1", (1280, 720)),
    ("route-rouen", "r=REQ-01813&static=1", (1280, 720)),
]


def chrome_cmd(url: str, size: tuple[int, int], png: Path) -> list[str]:
    return [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={size[0]},{size[1]}",
            "--virtual-time-budget=4000", f"--screenshot={png}", url]  # fmt: skip


def shoot(name: str, query: str, size: tuple[int, int]) -> bool:
    if wait_for_memory(MIN_FREE_GB, MAX_WAIT_S) is None:
        print(f"{name}: not enough free memory after {MAX_WAIT_S} s, skipped", file=sys.stderr)
        return False
    png = OUT / f"{name}.png"
    png.unlink(missing_ok=True)
    try:
        subprocess.run(chrome_cmd(f"{PAGE.as_uri()}?{query}", size, png), capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:  # subprocess.run kills Chrome when the time is up
        print(f"{name}: Chrome took longer than 120 s", file=sys.stderr)
        return False
    ok = png.exists()
    print(f"{name}: {png if ok else 'NO PICTURE'}")
    return ok


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", help="take only the shots whose name contains this text")
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [s for s in SHOTS if not a.only or a.only in s[0]]
    if not todo:
        print(f"no shot name contains {a.only!r}", file=sys.stderr)
        return 2
    good = sum(shoot(*s) for s in todo)  # one after another, never in parallel
    print(f"{good} of {len(todo)} pictures in {OUT}")
    return 0 if good == len(todo) else 1


if __name__ == "__main__":
    sys.exit(main())
