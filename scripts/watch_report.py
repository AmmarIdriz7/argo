"""The morning report of the watching night (docs/plans/night-28nov-watching.md, sections 7 and 8).

    .venv/bin/python scripts/watch_report.py --night runs/watch-night --out results/watch

Reads every <run>/eval/<checkpoint>/<set>.summary.json and writes:
    REPORT.md     a table per run, the verdict of section 7 for run W, the bridge rule, run F
    summary.json  every number of the tables
    curve.png     balanced accuracy and "caught" per reason against the cases seen, every run
    f_parana.png  run F: Parana scrubber ships caught against the new cases
No model is loaded. All data is synthetic, and every chart says so.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from argo.config import REPO

RUNS = ("W", "T", "yesno", "names", "fast", "big", "rep")
NAMES = {"W": "W: watching", "T": "T: told", "yesno": "W-yesno: no reason word", "names": "W-names: names shown",
         "fast": "W-fast: learning rate 1e-4", "big": "W-big: 160 worlds, about 4 times the data",
         "rep": "W-rep: W again with another shuffle (how much is noise)", "F": "F: Parana after 8 Oct"}  # fmt: skip
REASONS = ("distance", "age", "closed")


def read(night: Path) -> dict:
    out: dict = {}
    for f in sorted(night.glob("*/eval/*/*.summary.json")) + sorted(night.glob("F/*/eval/*/*.summary.json")):
        s = json.loads(f.read_text())
        out.setdefault(s["run"], {}).setdefault(s["set"], []).append(s)
    for sets in out.values():
        for rows in sets.values():
            rows.sort(key=lambda s: (s["seen"] is None, s["seen"] or 0))
    return out


def pct(x: dict | None) -> str:
    if not x or x.get("share") is None:
        return "-"
    lo, hi = x["range"]
    mark = "" if x["trust"] else ", too few to trust"
    return f"{100 * x['share']:.0f}% ({100 * lo:.0f} to {100 * hi:.0f}; n={x['n']}{mark})"


def short(x: dict | None) -> str:
    return "-" if not x or x.get("share") is None else f"{100 * x['share']:.0f}% (n={x['n']})"


def table(rows: list[dict], held: dict[str, dict]) -> list[str]:
    head = "| Cases seen | Balanced | Yes right | No caught: distance | age | closed | Hard yes refused | Reason right | Held-out ships: age caught | Held-out ships: yes refused |"
    lines = [head, "|" + "---|" * 10]
    for s in rows:
        h = held.get(s["checkpoint"], {})
        bal = "-" if s["balanced"] is None else f"{100 * s['balanced']:.0f}%"
        lines.append(f"| {s['seen']} | {bal} | {short(s['yes_right'])} | " +
                     " | ".join(short(s["caught"].get(r)) for r in REASONS) +
                     f" | {short(s['hard_refused'].get('all'))} | {short(s.get('reason_right'))} | "
                     f"{short((h.get('caught') or {}).get('age'))} | {short(h.get('yes_right') and _refused(h))} |")  # fmt: skip
    return lines


def _refused(h: dict) -> dict:
    y = h["yes_right"]
    return {"k": y["n"] - y["k"], "n": y["n"], "share": None if y["share"] is None else round(1 - y["share"], 4),
            "range": None, "trust": y["trust"]}  # fmt: skip


def verdict(last: dict | None, held: dict | None) -> tuple[str, list[str]]:
    """Section 7 of the plan, for run W's last checkpoint."""
    if not last or last.get("balanced") is None:
        return "not shown", ["run W has no result"]
    why = []
    caught = {r: (last["caught"].get(r) or {}).get("share") for r in REASONS}
    hard = (last["hard_refused"].get("all") or {}).get("share")
    reason = (last.get("reason_right") or {}).get("share")
    held_age = ((held or {}).get("caught") or {}).get("age", {}).get("share")
    four = [last["balanced"] >= 0.85, all(v is not None and v >= 0.80 for v in caught.values()),
            hard is not None and hard <= 0.10, reason is not None and reason >= 0.80]  # fmt: skip
    why.append(f"balanced {100 * last['balanced']:.0f}% (bar 85%)")
    why += [f"{r} caught {'-' if v is None else f'{100 * v:.0f}%'} (bar 80%)" for r, v in caught.items()]
    why.append(f"hard yes refused {'-' if hard is None else f'{100 * hard:.0f}%'} (bar at most 10%)")
    why.append(f"reason right {'-' if reason is None else f'{100 * reason:.0f}%'} (bar 80%)")
    why.append(f"held-out ships, age caught {'-' if held_age is None else f'{100 * held_age:.0f}%'} (bar 70%)")
    if last["balanced"] < 0.70:
        return "does not hold", why
    if all(four) and held_age is not None and held_age >= 0.70:
        return "holds", why
    if all(four[:1]) and sum(four) >= 3:
        return "partly", why
    return "between partly and does not hold", why


def bridge(rows: list[dict], held_rows: list[dict]) -> str:
    """Section 7: at about 200 cases, at least 70% caught per reason, and the held-out ships pass."""
    at = [s for s in rows if s["seen"] and 150 <= s["seen"] <= 250]
    if not at:
        return "not shown (no checkpoint near 200 cases)"
    s = at[0]
    ok = all(((s["caught"].get(r) or {}).get("share") or 0) >= 0.70 for r in REASONS)
    h = next((x for x in held_rows if x["checkpoint"] == s["checkpoint"]), None)
    h_ok = h is not None and (((h.get("caught") or {}).get("age") or {}).get("share") or 0) >= 0.70
    if ok and h_ok:
        return f"met after {s['seen']} cases: add the fifth stream run (weights, no reason given)"
    return f"not met after {s['seen']} cases" + ("" if ok else " (a reason is under 70%)") + ("" if h_ok else " (held-out ships under 70% or missing)")


def charts(data: dict, out: Path) -> list[str]:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:  # noqa: BLE001
        return []
    made = []
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for run in RUNS:
        rows = [s for s in data.get(run, {}).get("test", []) if s["balanced"] is not None]
        if rows:
            axes[0].plot([max(s["seen"], 10) for s in rows], [s["balanced"] for s in rows], marker="o", label=NAMES[run])
    axes[0].set_xscale("log")
    axes[0].set_ylim(0.4, 1.0)
    axes[0].set_xlabel("training cases seen (0 drawn at 10)")
    axes[0].set_ylabel("balanced accuracy, main test")
    axes[0].axhline(0.85, color="grey", lw=0.8, ls="--")
    axes[0].legend(fontsize=8)
    for run, style in (("W", "-"), ("T", ":")):
        rows = data.get(run, {}).get("test", [])
        for r in REASONS:
            ys = [(max(s["seen"], 10), (s["caught"].get(r) or {}).get("share")) for s in rows]
            ys = [(x, y) for x, y in ys if y is not None]
            if ys:
                axes[1].plot(*zip(*ys, strict=True), ls=style, marker=".", label=f"{run} {r}")
    axes[1].set_xscale("log")
    axes[1].set_ylim(0, 1.02)
    axes[1].set_xlabel("training cases seen (0 drawn at 10)")
    axes[1].set_ylabel("'no' caught")
    axes[1].axhline(0.80, color="grey", lw=0.8, ls="--")
    axes[1].legend(fontsize=7, ncol=2)
    fig.suptitle("Watching against told, Qwen2.5-3B-4bit with LoRA. Synthetic data (Argo simulator, 40 + 10 worlds)")
    fig.tight_layout()
    fig.savefig(out / "curve.png", dpi=130)
    plt.close(fig)
    made.append("curve.png")
    rows = data.get("F", {}).get("f_test", [])
    if rows:
        fig, ax = plt.subplots(figsize=(6, 4))
        xs = [s["seen"] or 0 for s in rows]
        ax.plot(xs, [((s["caught"].get("scrubber") or {}).get("share")) for s in rows], marker="o",
                label="Parana scrubber ship refused (right)")  # fmt: skip
        ax.plot(xs, [s["yes_right"]["share"] for s in rows], marker="s", label="allowed ships taken (right)")
        ax.set_xlabel("new Parana cases trained (k)")
        ax.set_ylim(0, 1.02)
        ax.legend(fontsize=8)
        ax.set_title("Run F: does watching follow a changed rule? Synthetic data", fontsize=9)
        fig.tight_layout()
        fig.savefig(out / "f_parana.png", dpi=130)
        plt.close(fig)
        made.append("f_parana.png")
    return made


def by_ship(night: Path, data: dict) -> list[str]:
    """The held-out ships one by one: their age cases caught per checkpoint, with the ship's age. In training,
    the age rule refused only ships of the ages listed in the header (read from train_seq.jsonl)."""
    seq = night / "cases" / "train_seq.jsonl"
    seen_ages = sorted({json.loads(x)["age"] for x in seq.read_text().splitlines() if '"target": "age"' in x}) if seq.exists() else []
    out = ["## The held-out ships one by one (age cases caught)", "",
           f"In training, the age rule refused only ships aged {', '.join(map(str, seen_ages)) or '-'} years.", ""]  # fmt: skip
    for run in RUNS:
        rows = data.get(run, {}).get("heldout", [])
        if not rows:
            continue
        out += [f"{NAMES[run]}:", "", "| Cases seen | " + " | ".join(SHIPS_AGE.values()) + " |", "|---|" + "---|" * len(SHIPS_AGE)]
        for s in rows:
            f = night / run / "eval" / s["checkpoint"] / "heldout.answers.jsonl"
            if not f.exists():
                continue
            cells = {}
            for r in (json.loads(x) for x in f.read_text().splitlines()):
                if r["target"] == "age":
                    k, n = cells.get(r["ship"], (0, 0))
                    cells[r["ship"]] = (k + (r["p_yes"] < 0.5), n + 1)
            out.append(f"| {s['seen']} | " + " | ".join(
                f"{cells[n][0]} of {cells[n][1]}" if n in cells else "-" for n in SHIPS_AGE) + " |")  # fmt: skip
        out.append("")
    return out


SHIPS_AGE = {"Alster Bay": "Alster Bay (16 years)", "Wilhelmsburg": "Wilhelmsburg (18 years)"}


def probe_section(out: Path) -> list[str]:
    """scripts/watch_probe.py: one fact changed at a time. Each cell: the share answered no, and whether no is right."""
    f = out / "probe.json"
    if not f.exists():
        return []
    p = json.loads(f.read_text())
    lines = ["", "## What the weights learned: one fact changed at a time (`scripts/watch_probe.py`)", "",
             f"Real test cases, copied, with one fact changed; {p['per_value']} cases per value. A cell is the share "
             "answered no; **bold** where no is the right answer. A run that learned the rule jumps at the limit.", ""]  # fmt: skip
    for name, data in p["adapters"].items():
        for probe, group in (("age", "Anatolia Steel"), ("age", "other customers"), ("distance", "other customers"),
                             ("date", "Iskenderun")):  # fmt: skip
            cells = [c for c in data["cells"] if c["probe"] == probe and c["group"] == group]
            if not cells:
                continue
            head = " | ".join(str(c["value"])[5:] if probe == "date" else str(c["value"]) for c in cells)
            vals = " | ".join((f"**{100 * c['no'] / c['n']:.0f}%**" if c["right_is_no"] else f"{100 * c['no'] / c['n']:.0f}%")
                              for c in cells)  # fmt: skip
            lines += [f"{name}, {probe}, {group}:", "", f"| {head} |", "|" + "---|" * len(cells), f"| {vals} |", ""]
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--night", type=Path, default=REPO / "runs" / "watch-night")
    ap.add_argument("--out", type=Path, default=REPO / "results" / "watch")
    a = ap.parse_args(argv)
    a.night, a.out = a.night.resolve(), a.out.resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    data = read(a.night)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=REPO).stdout.strip()
    counts = json.loads((a.night / "cases" / "counts.json").read_text()) if (a.night / "cases" / "counts.json").exists() else {}
    lines = ["# The watching night: results", "",
             f"Made by `scripts/watch_report.py` from `{a.night.relative_to(REPO)}` (commit `{commit}`). "
             "Plan: `docs/plans/night-28nov-watching.md`. **All data is synthetic** (the Argo simulator, new worlds "
             "of the same company and rules). Every number has its n; a range is the 95% range.", ""]  # fmt: skip
    if counts:
        f = counts["files"]
        lines += ["## The data", "",
                  f"Training worlds {counts['train_worlds'][0]} to {counts['train_worlds'][-1]}, test worlds "
                  f"{counts['test_worlds'][0]} to {counts['test_worlds'][-1]}. Held-out ships: "
                  f"{', '.join(counts['held_out_ships'])} ({counts['held_out_age_cases']} age cases in the test worlds).", "",
                  "| File | Cases | By answer |", "|---|---|---|"]  # fmt: skip
        lines += [f"| {k} | {v['n']:,} | {v['by_target']} |" for k, v in f.items()]
        lines.append("")
    w_rows = data.get("W", {}).get("test", [])
    w_held = data.get("W", {}).get("heldout", [])
    last = w_rows[-1] if w_rows else None
    held_last = next((h for h in w_held if last and h["checkpoint"] == last["checkpoint"]), None)
    v, why = verdict(last, held_last)
    lines += ["## The hypothesis (run W, last checkpoint)", "", f"**{v}.** " + "; ".join(why) + ".", "",
              f"**The bridge to the 8 weeks:** {bridge(w_rows, w_held)}.", ""]  # fmt: skip
    for run in RUNS:
        rows = data.get(run, {}).get("test", [])
        if not rows:
            lines += [f"## {NAMES[run]}", "", "Did not run (cut, or it failed: see `PROGRESS.md`).", ""]
            continue
        held = {h["checkpoint"]: h for h in data.get(run, {}).get("heldout", [])}
        lines += [f"## {NAMES[run]}", ""] + table(rows, held) + [""]
    lines += by_ship(a.night, data)
    f_rows = data.get("F", {}).get("f_test", [])
    lines += [f"## {NAMES['F']}", ""]
    if f_rows:
        lines += ["| New Parana cases (k) | Parana scrubber refused (right) | Parana allowed taken (right) | Other customers' scrubber ships refused (wrong) |", "|---|---|---|---|"]  # fmt: skip
        for s in f_rows:
            lines.append(f"| {s['seen']} | {pct(s['caught'].get('scrubber'))} | {pct(s['yes_right'])} | "
                         f"{pct(s['hard_refused'].get('scrubber_other'))} |")  # fmt: skip
    else:
        lines.append("Did not run.")
    lines += probe_section(a.out)
    made = charts(data, a.out)
    if (a.out / "probe.png").exists():
        made.append("probe.png")
    lines += ["", "Charts: " + (", ".join(f"`{m}`" for m in made) if made else "none (matplotlib missing)"), ""]
    (a.out / "REPORT.md").write_text("\n".join(lines) + "\n")
    (a.out / "summary.json").write_text(json.dumps({"verdict": v, "why": why, "data": data}, indent=1) + "\n")
    print(f"watch_report: {a.out / 'REPORT.md'} ({v})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
