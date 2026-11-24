"""Screenshots of the demo page with headless Chrome (docs/plans/demo-map.md, section 10.3).

    .venv/bin/python scripts/polite.py -- .venv/bin/python scripts/demo_shots.py [--only <name part>]

Takes one picture per entry of SHOTS into results/demo_shots/ (git-ignored). One Chrome at a time, one after
another, never in parallel. Before each Chrome call it waits until enough memory is free (a model job may run
on this laptop at the same time, rule 13). Then open the pictures and look at them.
"""

from __future__ import annotations

import argparse
import json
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
    ("whole", "mode=story&c=0&b=2&static=1", (1280, 720)),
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

# step 3b: the episode screens. Every beat of two emails (each opens its own tab), finished states, the three tabs,
# an automatic email, a table with 8 ships, and two pictures at 1920 x 1080.
EP = "mode=free&static=1&r=REQ-{}&s={}"
BEATS = {"01479": ["mail", "table", "answer", "reply", "note"], "01539": ["mail", "table", "filter", "answer", "reply"]}
for _rid, _kinds in BEATS.items():
    SHOTS += [
        (f"ep-{_rid}-filter-{i + 1}-{k}", EP.format(_rid, "filter") + f"&p={k}", (1280, 720))
        for i, k in enumerate(_kinds)
    ]
SHOTS += [
    ("ep-01539-filter-done", EP.format("01539", "filter"), (1280, 720)),
    ("ep-01539-filter-done-email", EP.format("01539", "filter") + "&tab=email", (1280, 720)),
    ("ep-01539-filter-done-notebook", EP.format("01539", "filter") + "&tab=notebook", (1280, 720)),
    ("ep-01539-calc-done-notebook", EP.format("01539", "calc") + "&tab=notebook", (1280, 720)),
    ("ep-01573-filter-filter", EP.format("01573", "filter") + "&p=filter", (1280, 720)),
    ("ep-01573-filter-done", EP.format("01573", "filter"), (1280, 720)),
    ("ep-01573-calc-done", EP.format("01573", "calc"), (1280, 720)),
    ("ep-01616-filter-done", EP.format("01616", "filter"), (1280, 720)),
    ("ep-01476-auto", EP.format("01476", "filter"), (1280, 720)),
    ("ep-01521-8ships", EP.format("01521", "reads"), (1280, 720)),
    ("ep-01539-filter-done-big", EP.format("01539", "filter"), (1920, 1080)),
    ("ep-01573-filter-filter-big", EP.format("01573", "filter") + "&p=filter", (1920, 1080)),
]


# step 4: every story beat at 1280 x 720, named in story order (story-c2-b09), and three key beats at 1920 x 1080.
# The list of beats is read from viewer/demo/data.js.
def story_shots() -> list[tuple[str, str, tuple[int, int]]]:
    js = (REPO / "viewer/demo/data.js").read_text()
    chapters = json.loads(js[js.index("{") : js.rindex("}") + 1])["story"]["chapters"]
    out = [(f"story-c{c}-b{b + 1:02d}", f"c={c}&b={b + 1}&static=1", (1280, 720))
           for c, ch in enumerate(chapters) for b in range(len(ch["beats"]))]  # fmt: skip
    return out + [(f"story-big-c{c}-b{b:02d}", f"c={c}&b={b}&static=1", (1920, 1080)) for c, b in BIG]


# at 1920 x 1080 (the 3x pixel scale): one beat per chapter, and the end card
BIG = [(0, 1), (0, 2), (1, 5), (2, 9), (3, 9), (4, 9), (5, 2), (5, 5), (6, 2), (6, 7)]
SHOTS += story_shots()

# step 5: the modes after the story. Free play (three emails, three systems; REQ-01812 is in week 6), one email
# while stepping (before the reply), scores (top, and scrolled to the tables), About, play as the person.
FREE = "mode=free&static=1&r=REQ-{}&s={}"
SHOTS += [
    ("mode-free-01539-filter", FREE.format("01539", "filter"), (1280, 720)),
    ("mode-free-01616-calc", FREE.format("01616", "calc"), (1280, 720)),
    ("mode-free-01812-noreplay", FREE.format("01812", "noreplay"), (1280, 720)),
    ("mode-free-01539-reads-step", FREE.format("01539", "reads") + "&p=answer", (1280, 720)),
    ("mode-scores", "mode=scores&static=1", (1280, 720)),
    ("mode-scores-tables", "mode=scores&static=1&scroll=tables", (1280, 720)),
    ("mode-about", "mode=about&static=1", (1280, 720)),
    ("mode-about-keys", "mode=about&static=1&scroll=keys", (1280, 720)),
    ("mode-person-before", "mode=person&static=1&q=4", (1280, 720)),
    ("mode-person-after", "mode=person&static=1&q=4&pick=A", (1280, 720)),
    ("mode-person-last", "mode=person&static=1&q=8&pick=B", (1280, 720)),
    ("mode-free-01812-noreplay-big", FREE.format("01812", "noreplay"), (1920, 1080)),
    ("mode-scores-big", "mode=scores&static=1", (1920, 1080)),
    ("mode-about-big", "mode=about&static=1", (1920, 1080)),
    ("mode-person-after-big", "mode=person&static=1&q=4&pick=A", (1920, 1080)),
    ("mode-person-last-big", "mode=person&static=1&q=8&pick=B", (1920, 1080)),
]

# step 6: the smallest window of the plan (1100 x 650): a long story text, a table with 8 ships, free play, scores
SMALL = (1100, 650)
SHOTS += [
    ("small-story-c5-b07", "c=5&b=7&static=1", SMALL),
    ("small-story-c3-b13-8ships", "c=3&b=13&static=1", SMALL),
    ("small-story-c3-b09", "c=3&b=9&static=1", SMALL),
    ("small-mode-free-01521-reads", FREE.format("01521", "reads"), SMALL),
    ("small-mode-scores", "mode=scores&static=1", SMALL),
    ("small-mode-person-last", "mode=person&static=1&q=8&pick=B", SMALL),
]


# the short tour (what the page opens with): every step at 1280 x 720, some at the big and at the smallest window
def tour_shots() -> list[tuple[str, str, tuple[int, int]]]:
    js = (REPO / "viewer/demo/data.js").read_text()
    n = len(json.loads(js[js.index("{") : js.rindex("}") + 1])["story"].get("tour", {}).get("beats", []))
    out = [(f"tour-{t:02d}", f"t={t}&static=1", (1280, 720)) for t in range(1, n + 1)]
    out += [(f"tour-big-{t:02d}", f"t={t}&static=1", (1920, 1080)) for t in (1, 3, 8, 13, 14)]
    return out + [(f"tour-small-{t:02d}", f"t={t}&static=1", SMALL) for t in (3, 8, 13, 14)]


SHOTS += tour_shots()


def chrome_cmd(url: str, size: tuple[int, int], png: Path) -> list[str]:
    return [CHROME, "--headless=new", "--disable-gpu", f"--window-size={size[0]},{size[1]}",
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
