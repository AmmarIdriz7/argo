"""Paper figures for the Argo writeup (PNG + SVG + a caption file each). No model loads here.

    PYTHONPATH=src .venv/bin/python scripts/paper_figures.py                  # night run (Paul's data v1)
    PYTHONPATH=src .venv/bin/python scripts/paper_figures.py --world ext      # extended world ext-1, when its runs exist
    PYTHONPATH=src .venv/bin/python scripts/paper_figures.py --world all

The script only READS run folders. It never scores a run again and never writes into a run folder.
Night runs:  /Users/ammaridriz/argo/runs/<id>/scores.json (and log.jsonl for the position test)
Ext runs:    runs/ext1-<id>-full/scores.json in this worktree
Gates:       results/brain2_try*_gates.json in this worktree

Figures (night prefix `night_`, ext prefix `ext1_`):
  F1 stream top-1 per system, with 95% bootstrap range
  F2 position test: V2 on sorted vs shuffled tables (night only, needs v2-shuffled-full)
  F3 brain2 tries 1, 1b, 2 to 5 against the gates R1 to R4 (not tied to a world, made with the night figures)
  F4 learning curve per stream week, change weeks marked
  F5 alarm: accepted share per stream week, flagged weeks marked
  F6 change exams: "decides" vs clean controls per change (ext only)

Every figure gets results/paper/<name>.txt with the caption, n, the source files and the plotted values.
A missing run is skipped and named on stdout and in results/paper/index.txt. Smoke and dev runs are never used.
Ranges: the 95% bootstrap range stored in scores.json where it exists (whole split), otherwise a 95% Wilson range
computed here from right / n (per week, per gate). The caption says which.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
NIGHT_RUNS = Path("/Users/ammaridriz/argo/runs")
EXT_RUNS = REPO / "runs"
RESULTS = REPO / "results"
OUT = RESULTS / "paper"
EXTRA = "extra (post-hoc)"

# ---------------------------------------------------------------- systems, colours, run ids

# family -> colour of each member. Baselines grey, plain brain blue, notebook orange, retrain green.
# Extras (built after seeing the night results) keep their family colour but are hatched or dashed.
COLOR = {
    "B1": "#bdbdbd", "B2": "#969696", "B3": "#636363", "B4": "#252525",
    "V1": "#6baed6", "V2": "#2171b5",
    "V3": "#fdae6b", "V4a": "#e6550d",
    "V4b-replay": "#74c476", "V4c": "#31a354", "V4c-move": "#006d2c",
    "V3-filter": "#fdae6b", "V4a-filter": "#e6550d",
}  # fmt: skip
EXTRAS = {"V3-filter", "V4a-filter"}
FAMILY = {"B1": "baseline", "B2": "baseline", "B3": "baseline", "B4": "baseline", "V1": "plain brain",
          "V2": "plain brain", "V3": "notebook", "V4a": "notebook", "V4b-replay": "retrain", "V4c": "retrain",
          "V4c-move": "retrain", "V3-filter": EXTRA, "V4a-filter": EXTRA}  # fmt: skip
NAME = {"B1": "B1 always no ship", "B2": "B2 cheapest ship", "B3": "B3 calculator", "B4": "B4 ceiling",
        "V1": "V1 base model", "V2": "V2 trained brain", "V3": "V3 notebook", "V4a": "V4a notebook + corr.",
        "V4b-replay": "V4b retrain + replay", "V4c": "V4c retrain + notebook", "V4c-move": "V4c-move",
        "V3-filter": "V3-filter", "V4a-filter": "V4a-filter"}  # fmt: skip

F1_ORDER = ["B1", "B2", "B3", "B4", "V1", "V2", "V3", "V4a", "V4b-replay", "V4c", "V4c-move", "V3-filter",
            "V4a-filter"]  # fmt: skip
F4_SYSTEMS = ["V1", "V2", "V4a", "V4c", "V4a-filter"]
F5_SYSTEMS = ["V2", "V4a-filter"]
F6_SYSTEMS = ["B3", "B4", "V2", "V4a", "V4c", "V4a-filter"]

# system -> run id. Night: planned runs as in docs/STATUS.md section 2 (V3, V4a on the base model, plan B4.6).
NIGHT_IDS = {"B1": "b1-full", "B2": "b2-full", "B3": "b3-full", "B4": "b4-full", "V1": "v1-full", "V2": "v2-full",
             "V3": "v3-full", "V4a": "v4a-full", "V4b-replay": "v4b-replay-full", "V4c": "v4c-full",
             "V4c-move": "v4c-move-full", "V3-filter": "v3-filter-full", "V4a-filter": "v4a-filter-full",
             "V2-shuffled": "v2-shuffled-full"}  # fmt: skip
# Ext: configs/jobs_ext.yaml. "r" = brain2 adapters with the money rank column (configs/ext_r.yaml).
EXT_IDS = {"B1": "ext1-b1-full", "B2": "ext1-b2-full", "B3": "ext1-b3-full", "B4": "ext1-b4-full",
           "V1": "ext1-v1-full", "V2": "ext1-v2r-full", "V3": "ext1-v3r-full", "V4a": "ext1-v4a-r-full",
           "V4b-replay": "ext1-v4b-replay-r-full", "V4c": "ext1-v4c-r-full", "V4c-move": "ext1-v4c-move-r-full",
           "V3-filter": "ext1-v3-filter-r-full", "V4a-filter": "ext1-v4a-filter-r-full",
           "V2-shuffled": "ext1-v2r-shuffled-full"}  # fmt: skip

TRIES = ["1", "1b", "2", "3", "4", "5"]
# Gates from docs/plans/brain-reads-numbers.md: (key in the gates file, n key, bar, "min" or "max", title)
GATES = [("R1_dev_sorted", "dev_n", 87.1, "min", "R1 dev, sorted table"),
         ("R2_dev_shuffled", "dev_n", 85.0, "min", "R2 dev, shuffled table"),
         ("R3_obey", "R3_n", 80.0, "min", "R3 obeys a made-up note"),
         ("R4_fooled", "R4_n", 10.0, "max", "R4 fooled by a distractor")]  # fmt: skip
CHANGE_SHORT = {"port_closure": "closes", "no_scrubber": "no scrubber", "new_ships": "new ships",
                "blacklist": "blocked", "ets": "EU carbon", "port_reopen": "reopens"}  # fmt: skip

EXT_PENDING = [
    ("ext1_F1_stream_top1", "runs/ext1-*-full/scores.json, splits.stream.all (top1, range, n)"),
    ("ext1_F2_position_test", "runs/ext1-v2r-full and runs/ext1-v2r-shuffled-full (no shuffled job in configs/jobs_ext.yaml)"),
    ("ext1_F4_learning_curve", "runs/ext1-{v1,v2r,v4a-r,v4c-r,v4a-filter-r}-full/scores.json, splits.stream.by_week"),
    ("ext1_F5_alarm", "runs/ext1-{v2r,v4a-filter-r}-full/scores.json, alarm"),
    ("ext1_F6_change_exams", "runs/ext1-{b3,b4,v2r,v4a-r,v4c-r,v4a-filter-r}-full/scores.json, "
     "change_exams.changes.<change>.rounds.own (decides, control_clean)"),
]  # fmt: skip

# ---------------------------------------------------------------- small helpers


def wilson(right: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    """95% Wilson range for right / n, in percent. None when n is 0."""
    if n <= 0:
        return None
    p = right / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(100 * max(0.0, c - h), 1), round(100 * min(1.0, c + h), 1)


def label(system: str) -> str:
    return NAME.get(system, system) + (f" [{EXTRA}]" if system in EXTRAS else "")


def load_scores(runs_dir: Path, run_id: str) -> dict | None:
    """scores.json of a finished full run, or None. Never rescored, never written."""
    p = runs_dir / run_id / "scores.json"
    if not p.exists():
        return None
    s = json.loads(p.read_text())
    if s.get("tier") != "full":  # smoke and dev runs never go into a paper figure
        return None
    s["_path"] = str(p)
    return s


def collect(runs_dir: Path, ids: dict[str, str], systems: list[str], skipped: list[str]) -> dict[str, dict]:
    got = {}
    for sys_name in systems:
        s = load_scores(runs_dir, ids[sys_name])
        if s is None:
            skipped.append(f"{sys_name}: {runs_dir / ids[sys_name] / 'scores.json'} missing or not tier full")
        else:
            got[sys_name] = s
    return got


def plt_setup():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7, "xtick.labelsize": 6.5,
                         "ytick.labelsize": 6.5, "legend.fontsize": 6, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True, "grid.color": "#e5e5e5",
                         "grid.linewidth": 0.5, "axes.axisbelow": True, "svg.fonttype": "none",
                         "savefig.dpi": 300, "font.family": "DejaVu Sans"})  # fmt: skip
    return plt


def save(fig, name: str, caption: str, sources: list[str], values: list[str], out: Path) -> list[Path]:
    """Writes <name>.png, <name>.svg and <name>.txt (caption, sources, plotted values)."""
    out.mkdir(parents=True, exist_ok=True)
    paths = [out / f"{name}.png", out / f"{name}.svg"]
    for p in paths:
        fig.savefig(p, bbox_inches="tight")
    txt = [f"Figure {name}", "", " ".join(caption.split()), "", "Source files:"] + [f"- {s}" for s in sources]
    txt += ["", "Plotted values:"] + [f"- {v}" for v in values]
    (out / f"{name}.txt").write_text("\n".join(txt) + "\n")
    import matplotlib.pyplot as plt

    plt.close(fig)
    return paths + [out / f"{name}.txt"]


def fmt_range(r) -> str:
    return f"[{r[0]:.1f}, {r[1]:.1f}]" if r else "[no range]"


# ---------------------------------------------------------------- F1 stream top-1


def fig_stream(scores: dict[str, dict], prefix: str, world_text: str, out: Path) -> list[Path]:
    plt = plt_setup()
    systems = [s for s in F1_ORDER if s in scores]
    fig, ax = plt.subplots(figsize=(3.4, 0.22 * len(systems) + 0.9))
    values, ns = [], set()
    for i, sys_name in enumerate(systems):
        a = scores[sys_name]["splits"]["stream"]["all"]
        y = len(systems) - 1 - i
        extra = sys_name in EXTRAS
        ax.barh(y, a["top1"], height=0.68, color="white" if extra else COLOR[sys_name], edgecolor=COLOR[sys_name],
                hatch="/////" if extra else None, linewidth=0.8)  # fmt: skip
        r = a.get("range")
        if r:
            ax.errorbar(a["top1"], y, xerr=[[a["top1"] - r[0]], [r[1] - a["top1"]]], fmt="none", ecolor="black",
                        elinewidth=0.7, capsize=1.5)  # fmt: skip
        ax.text((r[1] if r else a["top1"]) + 1.2, y, f"{a['top1']:.1f}", va="center", fontsize=6)
        ns.add(a["n"])
        values.append(f"{label(sys_name)}: top-1 {a['top1']:.1f}% ({a['right']}/{a['n']}), 95% bootstrap range "
                      f"{fmt_range(r)}, run {scores[sys_name]['run_id']}")  # fmt: skip
    ax.set_yticks(range(len(systems)))
    ax.set_yticklabels([NAME[s] + (" *" if s in EXTRAS else "") for s in reversed(systems)])
    for sys_name, ls in (("B3", "--"), ("B4", ":")):
        if sys_name in scores:
            ax.axvline(scores[sys_name]["splits"]["stream"]["all"]["top1"], color=COLOR[sys_name], ls=ls, lw=0.8)
    n_txt = f"n = {ns.pop()} emails per system" if len(ns) == 1 else "n differs per system, see caption"
    ax.set_xlabel(f"Stream top-1 (%), {n_txt}")
    ax.set_xlim(0, 108)
    ax.grid(axis="y", visible=False)
    from matplotlib.patches import Patch

    handles = [Patch(color=COLOR["B3"], label="baseline"), Patch(color=COLOR["V2"], label="plain brain"),
               Patch(color=COLOR["V4a"], label="notebook"), Patch(color=COLOR["V4c"], label="retrain"),
               Patch(facecolor="white", edgecolor=COLOR["V4a"], hatch="/////", label="* " + EXTRA)]  # fmt: skip
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.42, -0.1),
              ncol=3, frameon=False, handlelength=1.2, columnspacing=0.8)  # fmt: skip
    b3 = scores.get("B3", {}).get("splits", {}).get("stream", {}).get("all", {})
    b4 = scores.get("B4", {}).get("splits", {}).get("stream", {}).get("all", {})
    caption = f"""
Stream top-1 accuracy per system on {world_text}. Top-1 is the share of stream emails where the system's first
choice is the right ship, or "no ship" when no ship is right. Bars show the point value; whiskers show the 95%
bootstrap range over emails stored in each run's scores.json (splits.stream.all.range). The dashed line is the
calculator B3 ({b3.get("top1", "missing")}%); the dotted line is the ceiling B4, the calculator plus the written
rules taken from the hidden truth ({b4.get("top1", "missing")}%). Colours mark the system family: baselines grey,
plain brain blue, notebook orange, weekly retrain green. Hatched bars marked * are {EXTRA}: the notebook used as a
keyword filter in code, built after the night results were seen, not tuned, one run each. They are not part of the
planned comparison. {n_txt.capitalize()}.
"""
    sources = [scores[s]["_path"] for s in systems]
    return save(fig, f"{prefix}F1_stream_top1", caption, sources, values, out)


# ---------------------------------------------------------------- F2 position test


def stream_position(run_dir: Path, shuffled: bool, seed: int) -> dict:
    """Share of non-automatic stream choices that are the first row shown (label A) and the calculator's best.
    Same rules as scripts/shuffle_position.py, computed in memory (nothing is written)."""
    from argo.models.system_v2_shuffled import shown_order

    a = best = n = 0
    for line in (run_dir / "log.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r.get("kind") != "decision" or r.get("split") != "stream" or r.get("automatic"):
            continue
        shown = shown_order(r["request_id"], r["table"], seed) if shuffled else list(r["table"])
        n += 1
        a += bool(shown) and r["choice"] == shown[0]
        best += bool(r["table"]) and r["choice"] == r["table"][0]
    return {"n": n, "label_A": a, "calc_best": best}


def fig_position(runs_dir: Path, ids: dict, prefix: str, seed: int, out: Path, skipped: list[str]) -> list[Path]:
    s_sorted, s_shuf = load_scores(runs_dir, ids["V2"]), load_scores(runs_dir, ids["V2-shuffled"])
    if s_sorted is None or s_shuf is None:
        skipped.append(f"{prefix}F2: needs {ids['V2']} and {ids['V2-shuffled']} (tier full) in {runs_dir}")
        return []
    plt = plt_setup()
    pos = {"sorted": stream_position(runs_dir / ids["V2"], False, seed),
           "shuffled": stream_position(runs_dir / ids["V2-shuffled"], True, seed)}  # fmt: skip
    top = {"sorted": s_sorted["splits"]["stream"]["all"], "shuffled": s_shuf["splits"]["stream"]["all"]}
    groups = ["Top-1 (all emails)", "Picks the row\nshown first (A)", "Picks the\ncalculator's best"]
    fig, ax = plt.subplots(figsize=(3.4, 2.2))
    values = []
    for j, (cond, col, hatch) in enumerate((("sorted", COLOR["V2"], None), ("shuffled", "white", "....."))):
        vals, lo, hi = [], [], []
        t = top[cond]
        vals.append(t["top1"])
        lo.append(t["top1"] - t["range"][0])
        hi.append(t["range"][1] - t["top1"])
        values.append(f"{cond}: top-1 {t['top1']}% ({t['right']}/{t['n']}), bootstrap {fmt_range(t['range'])}")
        for k in ("label_A", "calc_best"):
            p = pos[cond]
            v = 100 * p[k] / p["n"]
            w = wilson(p[k], p["n"])
            vals.append(v)
            lo.append(v - w[0])
            hi.append(w[1] - v)
            values.append(f"{cond}: {k} {v:.1f}% ({p[k]}/{p['n']} non-automatic stream emails), Wilson {fmt_range(w)}")
        xs = [i + (j - 0.5) * 0.38 for i in range(3)]
        ax.bar(xs, vals, width=0.36, color=col, edgecolor=COLOR["V2"], hatch=hatch, linewidth=0.8,
               label=f"V2, {cond} table")  # fmt: skip
        ax.errorbar(xs, vals, yerr=[lo, hi], fmt="none", ecolor="black", elinewidth=0.7, capsize=1.5)
        for x, v, h in zip(xs, vals, hi, strict=True):
            ax.text(x, v + h + 1.5, f"{v:.0f}", ha="center", va="bottom", fontsize=6)
    ax.set_xticks(range(3))
    ax.set_xticklabels(groups)
    ax.set_ylabel("Share of stream emails (%)")
    ax.set_ylim(0, 115)
    ax.set_yticks(range(0, 101, 20))
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=2, frameon=False)
    caption = f"""
Position test for the trained brain V2. The same adapter answers the stream twice: once with the ship table sorted
by money (best first, as in training) and once with the rows in a seeded random order (V2-shuffled). Left: top-1
accuracy on all {top["sorted"]["n"]} stream emails, with the 95% bootstrap range from scores.json. Middle and right:
on the {pos["sorted"]["n"]} stream emails that need a model decision (not answered automatically), the share of
choices that are the first row shown (label A) and the share that are the calculator's best ship, with 95% Wilson
ranges. With sorted rows both shares are the same thing. With shuffled rows V2 still takes the first row shown in
{100 * pos["shuffled"]["label_A"] / pos["shuffled"]["n"]:.1f}% of emails, but that row is the calculator's best in
only {100 * pos["shuffled"]["calc_best"] / pos["shuffled"]["n"]:.1f}%. V2 learned the position of the answer, not
the numbers in the table. The shares are recomputed from log.jsonl with the rules of scripts/shuffle_position.py
(shuffle seed {seed}); nothing is written to the run folders.
"""
    sources = [s_sorted["_path"], s_shuf["_path"], str(runs_dir / ids["V2"] / "log.jsonl"),
               str(runs_dir / ids["V2-shuffled"] / "log.jsonl")]  # fmt: skip
    return save(fig, f"{prefix}F2_position_test", caption, sources, values, out)


# ---------------------------------------------------------------- F3 brain2 tries


def fig_tries(results_dir: Path, out: Path, skipped: list[str], reference: dict | None = None) -> list[Path]:
    gates = {}
    for t in TRIES:
        p = results_dir / f"brain2_try{t}_gates.json"
        if p.exists():
            gates[t] = (json.loads(p.read_text()), p)
        else:
            skipped.append(f"F3: try {t}: {p} missing")
    if not gates:
        return []
    plt = plt_setup()
    from matplotlib.patches import Patch

    fig, axes = plt.subplots(2, 2, figsize=(3.4, 3.4), sharex=True)
    values = []
    tries = list(gates)
    for ax, (key, nkey, bar, kind, title) in zip(axes.flat, GATES, strict=True):
        for i, t in enumerate(tries):
            g = gates[t][0]
            v, n = g[key], g[nkey]
            w = wilson(round(v * n / 100), n)
            passed = v >= bar if kind == "min" else v <= bar
            ax.bar(i, v, width=0.7, color=COLOR["V2"] if passed else "white", edgecolor=COLOR["V2"], linewidth=0.8)
            ax.errorbar(i, v, yerr=[[v - w[0]], [w[1] - v]], fmt="none", ecolor="black", elinewidth=0.6, capsize=1.2)
            ax.text(i, min(w[1] + 3, 104), f"{v:.0f}", ha="center", fontsize=5.5)
            values.append(f"try {t} {key}: {v}% (n={n}), Wilson {fmt_range(w)}, {'pass' if passed else 'fail'} "
                          f"(bar {'>=' if kind == 'min' else '<='} {bar})")  # fmt: skip
        if reference and key in reference:
            ax.axhline(reference[key], color=COLOR["V2"], ls="-.", lw=0.8)
        ax.axhline(bar, color="#b2182b", ls="--", lw=0.8)
        ax.set_title(f"{title}\n(bar {'≥' if kind == 'min' else '≤'} {bar:g}%)", pad=3)
        ax.set_ylim(0, 110)
        ax.set_yticks([0, 50, 100])
        ax.grid(axis="x", visible=False)
        ax.set_xticks(range(len(tries)))
        ax.set_xticklabels(tries)
    for ax in axes[1]:
        ax.set_xlabel("try")
    for ax in axes[:, 0]:
        ax.set_ylabel("%")
    from matplotlib.lines import Line2D

    handles = [Line2D([], [], color="#b2182b", ls="--", lw=0.8, label="gate bar")]
    if reference:
        handles.append(Line2D([], [], color=COLOR["V2"], ls="-.", lw=0.8, label="night V2 brain (dev)"))
    handles += [
        Patch(color=COLOR["V2"], label="passes"),
        Patch(facecolor="white", edgecolor=COLOR["V2"], label="fails"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.04),
               handlelength=1.4, columnspacing=0.8)  # fmt: skip
    fig.tight_layout(rect=(0, 0.04, 1, 1), h_pad=0.6, w_pad=0.6)
    n_dev = {gates[t][0]["dev_n"] for t in tries}
    r3 = sorted({gates[t][0]["R3_n"] for t in tries})
    r4 = sorted({gates[t][0]["R4_n"] for t in tries})
    ref = ""
    if reference:
        ref = (
            f" The dash-dotted line is the night V2 brain on the same dev emails (sorted {reference['R1_dev_sorted']}%,"
            f" shuffled {reference['R2_dev_shuffled']}%; runs/v2-dev and runs/v2-shuffled-dev of the night run)."
        )
    passes = "; ".join(
        f"{k[:2]} tries {', '.join(t for t in tries if gates[t][0]['pass'].get(k[:2])) or 'none'}" for k, *_ in GATES
    )
    caption = f"""
Training tries for a brain that reads the table and its notebook (docs/plans/brain-reads-numbers.md). Each panel is
one gate; the red dashed line is the bar the gate needs. Filled bars pass the gate, open bars fail. R1 and R2: top-1
on the {"/".join(map(str, n_dev))} history dev emails with the table sorted by money or shuffled. R3: share of
made-up notebook notes that change the answer and are followed (n = {", ".join(map(str, r3))} cases). R4: share of
distractor notes (about other ports, customers or ships) that wrongly change the answer (n = {", ".join(map(str, r4))}).
Try 1 shuffles the rows in training; try 1b adds the calculator's money rank as a column; tries 2 to 5 add made-up
notes (2: lr 2e-5; 3: lr 5e-5; 4: notes x2; 5: 1,800 notes, 3 epochs, larger obey test). Whiskers are 95% Wilson
ranges computed from the rate and n in each gates file.{ref} Passed, per gate: {passes}.
"""
    sources = [str(gates[t][1]) for t in tries]
    if reference:
        sources += reference["_sources"]
    return save(fig, "F3_brain2_tries", caption, sources, values, out)


def night_reference(runs_dir: Path) -> dict | None:
    """Night V2 on dev, sorted and shuffled, from position.json (dev tier: used only as a reference line in F3)."""
    out = {}
    for key, run in (("R1_dev_sorted", "v2-dev"), ("R2_dev_shuffled", "v2-shuffled-dev")):
        p = runs_dir / run / "position.json"
        if not p.exists():
            return None
        out[key] = json.loads(p.read_text())["top1_all"]["top1"]
        out.setdefault("_sources", []).append(str(p))
    return out


# ---------------------------------------------------------------- F4 learning curve and F5 alarm


def change_marks(ax, change_weeks: dict) -> list[str]:
    seen = []
    for key, w in sorted(((k, w) for k, w in change_weeks.items() if w is not None and k in CHANGE_SHORT),
                         key=lambda kv: kv[1]):  # fmt: skip
        ax.axvline(w, color="#9e9e9e", ls=":", lw=0.7, zorder=0)
        ax.text(w + 0.06, 1.01, CHANGE_SHORT[key], rotation=55, fontsize=5.5, color="#616161", ha="left", va="bottom",
                transform=ax.get_xaxis_transform())  # fmt: skip
        seen.append(f"{CHANGE_SHORT[key]} = week {w}")
    return seen


def line_style(sys_name: str) -> dict:
    markers = {"V1": "o", "V2": "s", "V4a": "^", "V4c": "D", "V4a-filter": "v", "B3": "x", "B4": "+"}
    return {"color": COLOR.get(sys_name, "black"), "ls": "--" if sys_name in EXTRAS else "-", "lw": 1.3,
            "marker": markers.get(sys_name, "o"), "ms": 3.2}  # fmt: skip


def fig_curve(scores: dict[str, dict], prefix: str, world_text: str, out: Path) -> list[Path]:
    plt = plt_setup()
    systems = [s for s in F4_SYSTEMS if s in scores]
    fig, ax = plt.subplots(figsize=(3.4, 2.5))
    values, n_week = [], {}
    dodge = {s: (i - (len(systems) - 1) / 2) * 0.07 for i, s in enumerate(systems)}
    for sys_name in systems:
        bw = {int(w): v for w, v in scores[sys_name]["splits"]["stream"]["by_week"].items() if w.isdigit()}
        ws = sorted(bw)
        xs = [w + dodge[sys_name] for w in ws]
        ys = [bw[w]["top1"] for w in ws]
        rs = [wilson(bw[w]["right"], bw[w]["n"]) for w in ws]
        ax.fill_between(xs, [r[0] for r in rs], [r[1] for r in rs], color=COLOR[sys_name], alpha=0.10, lw=0)
        ax.plot(xs, ys, label=label(sys_name), **line_style(sys_name))
        for w in ws:
            n_week.setdefault(w, bw[w]["n"])
        values += [f"{label(sys_name)} week {w}: {bw[w]['top1']}% ({bw[w]['right']}/{bw[w]['n']}), Wilson "
                   f"{fmt_range(r)}" for w, r in zip(ws, rs, strict=True)]  # fmt: skip
    marks = change_marks(ax, next(iter(scores.values())).get("change_weeks") or {}) if scores else []
    weeks = sorted(n_week)
    ax.set_xticks(weeks)
    ax.set_xticklabels([f"{w}\nn={n_week[w]}" for w in weeks], fontsize=5.5)
    ax.set_xlabel("Stream week (n = emails in that week)")
    ax.set_ylabel("Stream top-1 (%)")
    ax.set_ylim(0, 100)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=2, frameon=False)
    same = ""
    if "V2" in scores and "V4c" in scores:
        same = (
            " V4c and V2 lie almost on top of each other: on the night run they give the same first choice on all "
            "343 stream emails (docs/STATUS.md, section 3)."
            if prefix == "night_"
            else ""
        )
    caption = f"""
Stream top-1 per week on {world_text}. Each point is one stream week; the shaded band is the 95% Wilson range from
right / n of that week. Points are shifted slightly sideways so that lines that agree stay visible. Dotted vertical
lines mark the week in which a change happens in the simulated company ({"; ".join(marks)}). Colours as in F1:
plain brain blue, notebook orange, weekly retrain green; the dashed line is V4a-filter, an {EXTRA} system (built
after the night results were seen, not tuned, one run). A learning system should recover after each change; a system that only
copies the calculator moves with the calculator.{same} Weekly n is between {min(n_week.values()) if n_week else 0}
and {max(n_week.values()) if n_week else 0}, so single weeks have wide ranges.
"""
    sources = [scores[s]["_path"] for s in systems]
    return save(fig, f"{prefix}F4_learning_curve", caption, sources, values, out)


def fig_alarm(scores: dict[str, dict], prefix: str, world_text: str, out: Path) -> list[Path]:
    plt = plt_setup()
    systems = [s for s in F5_SYSTEMS if s in scores]
    fig, ax = plt.subplots(figsize=(3.4, 2.3))
    values, n_week, flagged = [], {}, []
    for sys_name in systems:
        al = {int(w): v for w, v in scores[sys_name]["alarm"].items() if str(w).isdigit()}
        ws = sorted(al)
        ys = [al[w]["share"] for w in ws]
        rs = [wilson(al[w]["accepted"], al[w]["n"]) for w in ws]
        ax.fill_between(ws, [r[0] for r in rs], [r[1] for r in rs], color=COLOR[sys_name], alpha=0.12, lw=0)
        ax.plot(ws, ys, label=label(sys_name), **line_style(sys_name))
        fw = [w for w in ws if al[w]["flag"]]
        ax.scatter(fw, [al[w]["share"] for w in fw], s=46, facecolors="none", edgecolors="#b2182b", linewidths=1.0,
                   zorder=5)  # fmt: skip
        flagged.append(f"{NAME[sys_name]}: week {', '.join(map(str, fw)) or 'none'}")
        for w in ws:
            n_week.setdefault(w, al[w]["n"])
        values += [f"{label(sys_name)} week {w}: accepted {al[w]['share']}% ({al[w]['accepted']}/{al[w]['n']}), "
                   f"p={al[w]['p']}, flag={al[w]['flag']}, Wilson {fmt_range(r)}" for w, r in zip(ws, rs, strict=True)]  # fmt: skip
    marks = change_marks(ax, next(iter(scores.values())).get("change_weeks") or {}) if scores else []
    week6 = (
        " In the night run, week 6 is the week Alexandria reopens and the ship Alster Bay is sold (memo DOC-006; "
        "docs/STATUS.md, section 7)."
        if prefix == "night_"
        else ""
    )
    ax.scatter([], [], s=46, facecolors="none", edgecolors="#b2182b", linewidths=1.0, label="alarm flag (p < 0.05)")
    weeks = sorted(n_week)
    ax.set_xticks(weeks)
    ax.set_xticklabels([f"{w}\nn={n_week[w]}" for w in weeks], fontsize=5.5)
    ax.set_xlabel("Stream week (n = emails with an operator reply)")
    ax.set_ylabel("Suggestions accepted (%)")
    ax.set_ylim(0, 105)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=2, frameon=False)
    caption = f"""
Drift alarm on {world_text}. For each stream week, the share of the system's suggestions that the operator accepted,
with a 95% Wilson band. The alarm needs no hidden labels: it uses only the operator's replies. A week is flagged (red
circle) when its share is clearly below the weeks before it (one-sided binomial test, p < 0.05, stored in
scores.json under alarm). Flagged weeks: {"; ".join(flagged)}. Dotted lines mark the changes ({"; ".join(marks)}).
V4a-filter is {EXTRA} (built after the night results were seen, not tuned, one run).{week6}
"""
    sources = [scores[s]["_path"] for s in systems]
    return save(fig, f"{prefix}F5_alarm", caption, sources, values, out)


# ---------------------------------------------------------------- F6 change exams (ext)


def fig_change_exams(scores: dict[str, dict], prefix: str, world_text: str, out: Path, rnd: str = "own") -> list[Path]:
    systems = [s for s in F6_SYSTEMS if s in scores and scores[s].get("change_exams")]
    if not systems:
        return []
    plt = plt_setup()
    changes = list(scores[systems[0]]["change_exams"]["changes"])
    rows = (len(changes) + 1) // 2
    fig, axes = plt.subplots(rows, 2, figsize=(3.4, 1.05 * rows + 0.6), sharex=True)
    values = []
    for ax, ch in zip(axes.flat, changes, strict=False):
        for i, sys_name in enumerate(systems):
            c = scores[sys_name]["change_exams"]["changes"].get(ch, {}).get("rounds", {}).get(rnd)
            if not c:
                continue
            y = len(systems) - 1 - i
            for kind, off, face in (("decides", 0.17, COLOR[sys_name]), ("control_clean", -0.17, "white")):
                a = c.get(kind)
                if not a or not a["n"]:
                    continue
                r = a.get("range") or wilson(a["right"], a["n"])
                ax.errorbar(a["top1"], y + off, xerr=[[a["top1"] - r[0]], [r[1] - a["top1"]]], fmt="o", ms=3,
                            mfc=face, mec=COLOR[sys_name], ecolor=COLOR[sys_name], elinewidth=0.7,
                            ls="none", capsize=0)  # fmt: skip
                values.append(f"{ch} {rnd} {label(sys_name)} {kind}: {a['top1']}% ({a['right']}/{a['n']}), "
                              f"range {fmt_range(r)}")  # fmt: skip
        lab = scores[systems[0]]["change_exams"]["changes"][ch].get("label", ch)
        ax.set_title(lab, pad=2, fontsize=6.5)
        ax.set_yticks(range(len(systems)))
        ax.set_yticklabels([NAME[s].split(" ")[0] + ("*" if s in EXTRAS else "") for s in reversed(systems)])
        ax.set_xlim(-5, 105)
        ax.set_xticks([0, 50, 100])
        ax.grid(axis="y", visible=False)
    for ax in list(axes.flat)[len(changes) :]:
        ax.set_visible(False)
    for ax in axes[-1]:
        ax.set_xlabel("top-1 (%)")
    from matplotlib.lines import Line2D

    fig.legend(handles=[Line2D([], [], marker="o", ls="none", color="#636363", label="decides (change matters)"),
                        Line2D([], [], marker="o", ls="none", mfc="white", color="#636363", label="clean control")],
               loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, -0.03))  # fmt: skip
    fig.tight_layout(rect=(0, 0.05, 1, 1), h_pad=0.4, w_pad=0.8)
    ns = sorted({v.split("/")[-1].split(")")[0] for v in values if " decides:" in v})
    caption = f"""
Change exams on {world_text} (round "{rnd}": each exam email is asked on its own date). For each of the six changes
the exam has emails where the change decides the right answer (filled dot) and clean control emails of the same kind
and weeks that no change decides (open dot). A system that learned a change scores high on both; a system that
over-applies it scores high on "decides" but low on the controls; a system that missed it scores low on "decides".
Whiskers are the 95% bootstrap range stored in scores.json (change_exams.changes.<change>.rounds.{rnd}). n for
"decides" per change: {", ".join(ns)}; clean controls have fewer emails (see plotted values). Systems: B3 calculator,
B4 ceiling, V2 brain2 adapter with the money rank column, V4a notebook + corrections on that brain, V4c weekly retrain
with notebook, V4a-filter* = {EXTRA}.
"""
    sources = [scores[s]["_path"] for s in systems]
    return save(fig, f"{prefix}F6_change_exams", caption, sources, values, out)


# ---------------------------------------------------------------- main


def make_world(world: str, runs_dir: Path, out: Path, seed: int, skipped: list[str]) -> list[Path]:
    ids = NIGHT_IDS if world == "night" else EXT_IDS
    prefix = "night_" if world == "night" else "ext1_"
    world_text = ("the night run on Paul's simulated company, data version 1" if world == "night"
                  else "our extended world ext-1 (docs/DATA_EXT.md)")  # fmt: skip
    made: list[Path] = []
    s1 = collect(runs_dir, ids, F1_ORDER, skipped)
    if s1:
        made += fig_stream(s1, prefix, world_text, out)
    made += fig_position(runs_dir, ids, prefix, seed, out, skipped)
    s4 = {k: v for k, v in s1.items() if k in F4_SYSTEMS}
    made += fig_curve(s4, prefix, world_text, out) if s4 else []
    if not s4:
        skipped.append(f"{prefix}F4: none of {', '.join(F4_SYSTEMS)} has a run")
    s5 = {k: v for k, v in s1.items() if k in F5_SYSTEMS}
    made += fig_alarm(s5, prefix, world_text, out) if s5 else []
    if not s5:
        skipped.append(f"{prefix}F5: none of {', '.join(F5_SYSTEMS)} has a run")
    if world == "ext":
        s6 = {k: v for k, v in s1.items() if k in F6_SYSTEMS}
        if s6:
            made += fig_change_exams(s6, prefix, world_text, out)
        else:
            skipped.append("ext1_F6: no change-exam run found")
    return made


def write_index(out: Path, made: list[Path], skipped: list[str]) -> Path:
    lines = ["Paper figures, made by scripts/paper_figures.py. Each figure has a .png, a .svg and a .txt caption.", ""]
    lines += ["Figures in this folder:"] + [f"- {p.name}" for p in sorted(out.glob("*.png"))]
    lines += ["", "Made by the last call:"] + [f"- {p.name}" for p in made if p.suffix == ".png"]
    lines += ["", "Skipped (missing run folders or files):"] + [f"- {s}" for s in skipped or ["nothing"]]
    pending = [(name, src) for name, src in EXT_PENDING if not (out / f"{name}.png").exists()]
    if pending:
        lines += ["", "Extended world, not made yet (the ext queue is still running):"]
        lines += [f"- [[EXT: {name}.png/.svg/.txt, filled by {src}; make with --world ext]]" for name, src in pending]
    p = out / "index.txt"
    p.write_text("\n".join(lines) + "\n")
    return p


def main(argv: list[str] | None = None) -> list[Path]:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--world", choices=["night", "ext", "all"], default="night")
    ap.add_argument("--night-runs", default=str(NIGHT_RUNS))
    ap.add_argument("--ext-runs", default=str(EXT_RUNS))
    ap.add_argument("--results", default=str(RESULTS), help="folder with brain2_try*_gates.json")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--seed", type=int, default=20261120, help="shuffle seed of V2-shuffled (configs/night.yaml)")
    a = ap.parse_args(argv)
    out, skipped, made = Path(a.out), [], []
    if a.world in ("night", "all"):
        made += make_world("night", Path(a.night_runs), out, a.seed, skipped)
        made += fig_tries(Path(a.results), out, skipped, night_reference(Path(a.night_runs)))
    if a.world in ("ext", "all"):
        made += make_world("ext", Path(a.ext_runs), out, a.seed, skipped)
    made.append(write_index(out, made, skipped))
    for p in made:
        print("wrote", p)
    for s in skipped:
        print("skipped", s)
    return made


if __name__ == "__main__":
    main()
