"""Tables, figures and play-page data from finished runs (docs/NIGHT_RUN.md B4.7, P7).

    python -m argo.eval.report [--runs runs] [--fake]

Reads every runs/<run_id>/ that has config.json with `finished` set and a log.jsonl. Scores a run first when its
scores.json is missing or older than its log (argo.eval.metrics). Writes:

* results/table.md            all runs: tier, n, top-1, noise range, top-3, without automatic, vs the B3 run
* results/figures/*.png       learning curve, bars with ranges, change-decided emails, retention, router placement,
                              and change_exams.png (only when a run has the change exam split)
* viewer/data.js              `window.ARGO_DATA = {...}` for viewer/index.html, runs of Paul's world (works from file://)
* viewer/data_ext.js          the same for viewer/ext.html, runs of our extended world ext-1 (EXT_VIEW_VERSION)

Runs can come from different worlds (Paul's argo-sim/data or our data/worlds/*, docs/DATA_EXT.md). Each run is
scored against its own world; the table names the world in the note column for runs not on Paul's world; a run
is compared only with the B3 run of the same tier and world; each play page shows the runs of one world only (the
request ids of different worlds overlap): index.html Paul's, ext.html ext-1.

Change exams: the rounds own and end are separate rows (split change@own, change@end), never one merged number.
The change exam table and figure put "decides" next to the clean controls (no change decides them).

Every number comes from a file in runs/ (or results/context_scores.json for the router). n < 20 is marked.
Missing runs are skipped with a note. Fake runs (run id 'fake-...') are left out unless --fake is given; then the table and figures go to
runs/fake-results/ so results/ never holds fake numbers.
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from argo.config import REPO
from argo.eval import metrics

TOO_FEW_MARK = "too few to trust"
REFERENCE_SYSTEM = "B3"  # the calculator: the bar every model version must beat (B4.1)
DEFAULT_VERSION = "course-1.0"  # Paul's world
EXT_VIEW_VERSION = "argo-ext-1.0"  # the extended world shown on viewer/ext.html (data/worlds/ext-1)


# ---------------------------------------------------------------- loading


def find_runs(runs_dir: Path, include_fake: bool = False) -> tuple[list[Path], list[str]]:
    """Finished run folders, sorted by run id, and notes about folders that were skipped."""
    ok, notes = [], []
    if not runs_dir.exists():
        return ok, [f"no folder {runs_dir}"]
    for d in sorted(p for p in runs_dir.iterdir() if p.is_dir()):
        if d.name.startswith("fake-") and not include_fake:
            continue
        cfg_path, log_path = d / "config.json", d / "log.jsonl"
        if not cfg_path.exists():
            continue  # not a run folder (night/, speed/)
        try:
            cfg = json.loads(cfg_path.read_text())
        except json.JSONDecodeError:
            notes.append(f"{d.name}: config.json does not parse, skipped")
            continue
        if not cfg.get("finished") or not log_path.exists():
            notes.append(f"{d.name}: not finished, skipped")
            continue
        ok.append(d)
    return ok, notes


def load_scores(run_dirs: list[Path], course=None, rescore: bool = False) -> list[dict]:
    """scores.json of each run, scored again when missing, older than the log, or when `rescore` is set."""
    out = []
    for d in run_dirs:
        s_path, log_path = d / "scores.json", d / "log.jsonl"
        if rescore or not s_path.exists() or s_path.stat().st_mtime < log_path.stat().st_mtime:
            if course is None:
                from argo.sim.course import Course

                course = Course()
            metrics.score_run(d, course)
        s = json.loads(s_path.read_text())
        s["run_id"] = s.get("run_id") or d.name
        s["_dir"] = str(d)
        out.append(s)
    return out


def split_of(s: dict, split: str) -> dict | None:
    return s.get("splits", {}).get(split)


def label(s: dict) -> str:
    return f"{s.get('system') or '?'} ({s.get('tier') or '?'}, {s['run_id']})"


# ---------------------------------------------------------------- table


def fmt(x, unit: str = "") -> str:
    return "-" if x is None else f"{x}{unit}"


def fmt_range(r) -> str:
    return "-" if not r else f"{r[0]} to {r[1]}"


def world(s: dict) -> str:
    return s.get("data_version") or DEFAULT_VERSION


def reference_runs(scores: list[dict]) -> dict[tuple, dict]:
    """The B3 run per (tier, world) (the last one by run id, if there are several)."""
    return {(s.get("tier"), world(s)): s for s in scores if s.get("system") == REFERENCE_SYSTEM}


def change_exam_lines(scores: list[dict]) -> list[str]:
    """The 'change exams' table: per run, change and round, top-1 on decides emails, decides emails of this change
    only, clean controls (no change decides them) and all controls, each with n. Empty when no run has the split."""
    runs = [s for s in scores if s.get("change_exams")]
    if not runs:
        return []
    lines = ["", "## Change exams", "",
             "Each change exam email is asked on its own date (round own) and, for changes that still hold at the end, "
             "once more after week 8 (round end). The two rounds are never added together. No feedback, no learning. "
             "Decides = the change decides the answer. Decides, only this change = no other change also decides it. "
             "Clean control = a similar email that no change decides (compare this with decides). All controls = "
             "every control email, including the ones another change of the stream decides.", "",
             "| run | system | world | change | round | decides % (n) | decides, only this change % (n) | "
             "clean control % (n) | all controls % (n) |",
             "|---|---|---|---|---|---|---|---|---|"]  # fmt: skip

    def cell(a: dict | None) -> str:
        if not a:
            return "-"
        mark = f", {TOO_FEW_MARK}" if a["n"] and a["n"] < metrics.TOO_FEW else ""
        return f"{fmt(a['top1'])} ({a['n']}{mark})"

    for s in runs:
        ce = s["change_exams"]
        for rd, a in ce["all"].items():
            lines.append(f"| {s['run_id']} | {s.get('system')} | {world(s)} | all change exam emails | {rd} | "
                         f"{cell(a)} | | | |")  # fmt: skip
        for c in ce["changes"].values():
            for rd, v in c["rounds"].items():
                lines.append(f"| {s['run_id']} | {s.get('system')} | {world(s)} | {c['label']} | {rd} | "
                             f"{cell(v['decides'])} | {cell(v.get('decides_single'))} | {cell(v.get('control_clean'))} | "
                             f"{cell(v.get('control'))} |")  # fmt: skip
    return lines


def build_table(scores: list[dict], notes: list[str], course=None) -> str:
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Results",
        "",
        f"Built {now} by `python -m argo.eval.report` from the run folders in `runs/`. "
        f"Top-1 = right answer first. Range = 95% bootstrap range over emails. n below 20 is marked '{TOO_FEW_MARK}'.",
        "",
    ]
    if not scores:
        lines += ["No finished runs yet.", ""]
    lines += ["| run | system | tier | model | split | n | top-1 % | range | top-3 % | top-1 without automatic % (n) | note |",
              "|---|---|---|---|---|---:|---:|---|---:|---|---|"]  # fmt: skip
    for s in scores:
        for split, v in sorted(s.get("splits", {}).items()):
            a, w = v["all"], v["without_automatic"]
            note = TOO_FEW_MARK if a["n"] < metrics.TOO_FEW else ""
            if world(s) != DEFAULT_VERSION:
                note = "; ".join(x for x in (note, f"world {world(s)}") if x)
            lines.append(
                f"| {s['run_id']} | {s.get('system')} | {s.get('tier')} | {s.get('model') or '-'} | {split} | {a['n']} | "
                f"{fmt(a['top1'])} | {fmt_range(a.get('range'))} | {fmt(a['top3'])} | {fmt(w['top1'])} ({w['n']}) | {note} |"
            )
    refs = reference_runs(scores)
    pairs = [(s, refs[(s.get("tier"), world(s))]) for s in scores
             if (s.get("tier"), world(s)) in refs and s is not refs[(s.get("tier"), world(s))]]  # fmt: skip
    if pairs:
        lines += ["", f"## Against the calculator ({REFERENCE_SYSTEM}) on the same stream emails", "",
                  "| run | system | tier | n | points better than B3 | range | share of resamples not better |",
                  "|---|---|---|---:|---:|---|---:|"]  # fmt: skip
        for s, ref in pairs:
            c = metrics.compare_runs(s["_dir"], ref["_dir"], "stream", course)  # each run's own world
            note = f" ({TOO_FEW_MARK})" if c["too_few"] else ""
            lines.append(f"| {s['run_id']} | {s.get('system')} | {s.get('tier')} | {c['n']}{note} | {fmt(c['diff'])} | "
                         f"{fmt_range(c['range'])} | {fmt(c['p_a_not_better'])} |")  # fmt: skip
    lines += change_exam_lines(scores)
    lines += ["", "## Alarm (share of suggestions the person accepted, per stream week)", "",
              "A week is flagged (!) when it is clearly below the weeks before (one-sided binomial, p < 0.05).", ""]  # fmt: skip
    for s in scores:
        al = s.get("alarm") or {}
        if al:
            weeks = ", ".join(f"w{w} {fmt(v['share'])}% (n={v['n']}){' !' if v['flag'] else ''}" for w, v in al.items())
            lines.append(f"- {s['run_id']}: {weeks}")
    lines += ["", "## Costs", "", "| run | corrections used | training minutes | notebook entries at the end | seconds per email (n) |",
              "|---|---:|---:|---:|---|"]  # fmt: skip
    for s in scores:
        c = s.get("costs") or {}
        lines.append(f"| {s['run_id']} | {fmt(c.get('corrections_used'))} | {fmt(c.get('training_minutes'))} | "
                     f"{fmt(c.get('notebook_final'))} | {fmt(c.get('seconds_per_email'))} ({c.get('seconds_n', 0)}) |")  # fmt: skip
    if notes:
        lines += ["", "## Skipped", ""] + [f"- {n}" for n in notes]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- figures


def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def _change_marks(ax, change_weeks: dict) -> None:
    for key, w in sorted(change_weeks.items(), key=lambda kv: kv[1] or 0):
        if w is None:
            continue
        ax.axvline(w, color="grey", ls=":", lw=1)
        ax.text(w + 0.05, 0.02, metrics.CHANGES.get(key, key), rotation=90, va="bottom", ha="left", fontsize=7,
                color="grey", transform=ax.get_xaxis_transform())  # fmt: skip


def fig_learning_curve(scores: list[dict], out: Path) -> Path | None:
    runs = [s for s in scores if split_of(s, "stream")]
    if not runs:
        return None
    plt = _plt()
    fig, ax = plt.subplots(figsize=(8, 5.5))
    for s in runs:
        bw = {int(w): v for w, v in split_of(s, "stream")["by_week"].items() if w != "None"}
        ws = sorted(bw)
        ax.plot(ws, [bw[w]["top1"] for w in ws], marker="o", label=label(s))
    _change_marks(ax, runs[0].get("change_weeks") or {})
    ax.set_xlabel("stream week")
    ax.set_ylabel("right answer first (%)")
    ax.set_title("Stream emails: right answers per week (dotted line = a change)")
    ax.set_ylim(0, 100)
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_bars(scores: list[dict], out: Path) -> Path | None:
    runs = [s for s in scores if split_of(s, "stream")]
    if not runs:
        return None
    plt = _plt()
    fig, ax = plt.subplots(figsize=(max(5, 1.0 * len(runs) + 2), 4.5))
    vals, lo, hi, names = [], [], [], []
    for s in runs:
        a = split_of(s, "stream")["all"]
        r = a.get("range") or [a["top1"], a["top1"]]
        vals.append(a["top1"])
        lo.append(a["top1"] - r[0])
        hi.append(r[1] - a["top1"])
        names.append(f"{s.get('system')}\n{s.get('tier')}, n={a['n']}")
    ax.bar(range(len(runs)), vals, yerr=[lo, hi], capsize=4, color="#4C78A8")
    ax.set_xticks(range(len(runs)), names, fontsize=7)
    ax.set_ylabel("right answer first (%)")
    ax.set_ylim(0, 100)
    ax.set_title("Stream emails, all 8 weeks: top-1 with 95% bootstrap range")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_changes(scores: list[dict], out: Path, split: str = "weekly") -> Path | None:
    runs = [s for s in scores if split_of(s, split) and split_of(s, split)["changes"]]
    if not runs:
        return None
    changes = [c for c in metrics.CHANGES if any(c in split_of(s, split)["changes"] for s in runs)]
    plt = _plt()
    fig, ax = plt.subplots(figsize=(max(7, 1.2 * len(changes) + 2), 4.5))
    width = 0.8 / len(runs)
    for i, s in enumerate(runs):
        ch = split_of(s, split)["changes"]
        xs = [j + i * width for j in range(len(changes))]
        ys = [ch[c]["all"]["top1"] if c in ch else 0 for c in changes]
        ax.bar(xs, ys, width, label=label(s))
        for x, c in zip(xs, changes, strict=True):
            if c in ch:
                n = ch[c]["all"]["n"]
                ax.text(x, 2, f"n={n}" + ("*" if n < metrics.TOO_FEW else ""), rotation=90, fontsize=6, ha="center")
    ax.set_xticks([j + 0.4 - width / 2 for j in range(len(changes))],
                  [metrics.CHANGES[c] for c in changes], rotation=25, ha="right", fontsize=7)  # fmt: skip
    ax.set_ylabel("right answer first (%)")
    ax.set_ylim(0, 100)
    ax.set_title(f"Emails that a change decides ({split} split). * = n below 20, too few to trust")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


EXAM_COLORS = {"decides": "#2a78d6", "control_clean": "#eb6834"}  # categorical slots 1 and 2 (dataviz default palette)
EXAM_NAMES = {"decides": "decides", "control_clean": "clean control"}


def fig_change_exams(scores: list[dict], out: Path) -> Path | None:
    """One panel per run with change exams: per change, top-1 on decides vs clean control emails (no change decides
    them); round own solid, round end hatched. n above each bar, '*' = n below 20."""
    runs = [s for s in scores if s.get("change_exams")]
    if not runs:
        return None
    plt = _plt()
    fig, axes = plt.subplots(len(runs), 1, figsize=(9, 3.6 * len(runs) + 0.6), squeeze=False)
    for ax, s in zip(axes[:, 0], runs, strict=True):
        changes = list(s["change_exams"]["changes"].values())
        bars = [(kind, rd) for rd in ("own", "end") for kind in ("decides", "control_clean")]
        width = 0.8 / len(bars)
        for i, (kind, rd) in enumerate(bars):
            xs, ys, ns = [], [], []
            for j, c in enumerate(changes):
                v = c["rounds"].get(rd)
                if v is None or not v.get(kind, {}).get("n"):
                    continue
                xs.append(j + i * width)
                ys.append(v[kind]["top1"])
                ns.append(v[kind]["n"])
            if not xs:
                continue
            ax.bar(xs, ys, width * 0.92, color=EXAM_COLORS[kind], hatch="//" if rd == "end" else None,
                   edgecolor="white", linewidth=0.5, label=f"{EXAM_NAMES[kind]}, round {rd}")  # fmt: skip
            for x, y, n in zip(xs, ys, ns, strict=True):
                ax.text(x, y + 1.5, f"{n}" + ("*" if n < metrics.TOO_FEW else ""), ha="center", fontsize=6,
                        color="#555555")  # fmt: skip
        ax.set_xticks([j + 0.4 - width / 2 for j in range(len(changes))], [c["label"] for c in changes],
                      rotation=20, ha="right", fontsize=7)  # fmt: skip
        ax.set_ylim(0, 108)
        ax.set_ylabel("right answer first (%)")
        ax.set_title(f"{label(s)}, world {world(s)}", fontsize=9)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#e5e5e5", lw=0.6)
        ax.set_axisbelow(True)
        ax.legend(fontsize=7, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.32), frameon=False)
    fig.suptitle("Change exams: emails the change decides vs clean controls (number on a bar = n, * = below 20)",
                 fontsize=10)  # fmt: skip
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_retention(scores: list[dict], out: Path) -> Path | None:
    runs = [s for s in scores if split_of(s, "retention")]
    if not runs:
        return None
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6, 4))
    for s in runs:
        bw = {int(w): v for w, v in split_of(s, "retention")["by_week"].items() if w != "None"}
        ws = sorted(bw)
        ax.plot(ws, [bw[w]["top1"] for w in ws], marker="o", label=f"{label(s)} n={bw[ws[0]]['n'] if ws else 0}")
    ax.set_xlabel("asked after stream week (0 = before the stream)")
    ax.set_ylabel("right answer first (%)")
    ax.set_ylim(0, 100)
    ax.set_title("Old skills (retention exam): with and without replay")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def router_bars(data: dict) -> dict[str, float]:
    """Placement score per router and wording set, in percent, from results/context_scores.json.

    Expected shape (written by the context builder): {"router": {<router>: {<set>: {"accuracy": 0..1, "n": int}}}}.
    The bar name carries n, and n < 20 is marked with '*'."""
    out: dict[str, float] = {}
    for router, sets in (data.get("router") or {}).items():
        if not isinstance(sets, dict):
            continue
        for name, v in sets.items():
            if isinstance(v, dict) and isinstance(v.get("accuracy"), (int, float)):
                n = v.get("n", 0)
                star = "*" if n < metrics.TOO_FEW else ""
                out[f"{router} / {name} (n={n}){star}"] = round(100 * v["accuracy"], 1)
    return out


def fig_router(path: Path, out: Path) -> Path | None:
    """Router placement, if the context builder wrote results/context_scores.json."""
    if not path.exists():
        return None
    bars = router_bars(json.loads(path.read_text()))
    if not bars:
        return None
    plt = _plt()
    fig, ax = plt.subplots(figsize=(7, max(3, 0.45 * len(bars) + 1.2)))
    names = list(bars)
    ax.barh(range(len(names)), [bars[k] for k in names], color="#F58518")
    for i, k in enumerate(names):
        ax.text(bars[k] + 1, i, f"{bars[k]}%", va="center", fontsize=8)
    ax.set_yticks(range(len(names)), names, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 110)
    ax.set_xlabel("corrections put in the right place (%)")
    ax.set_title("Router placement (results/context_scores.json). * = n below 20")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def build_figures(scores: list[dict], fig_dir: Path, context_scores: Path) -> list[Path]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    made = [
        fig_learning_curve(scores, fig_dir / "learning_curve.png"),
        fig_bars(scores, fig_dir / "bars.png"),
        fig_changes(scores, fig_dir / "changes.png", "weekly"),
        fig_changes(scores, fig_dir / "changes_stream.png", "stream"),
        fig_retention(scores, fig_dir / "retention.png"),
        fig_change_exams(scores, fig_dir / "change_exams.png"),
        fig_router(context_scores, fig_dir / "router.png"),
    ]
    return [p for p in made if p]


# ---------------------------------------------------------------- play-page data


VIEW_SPLITS = ("stream", "weekly")


def _iso(t) -> str:
    return t.strftime("%Y-%m-%d %H:%M")


def request_view(course, rid: str) -> dict:
    """What the play page shows for one email: the public view plus the right answer (eval side)."""
    r = course.request(rid)
    c = r.cargo
    pn = r.port_names
    freight = "owners to offer" if c.freight_usd_t is None else f"{c.freight_usd_t} USD/t ({c.freight_type})"
    return {
        "received_at": _iso(r.received_at),
        "week": r.week,
        "sender": r.email.sender,
        "subject": r.email.subject,
        "body": r.email.body,
        "customer": r.customer,
        "cargo": f"{c.quantity_t:,} t {c.commodity}, {pn.get(c.load_port, c.load_port)} to "
        + " + ".join(pn.get(p, p) for p in c.discharge_ports)
        + f", laycan {c.laycan_start} to {c.laycan_end}, freight {freight}",
        "money_kind": "result after hire, USD" if c.freight_usd_t is not None else "break-even, USD/t (lower is better)",
        "table": [[q.label, q.vessel_id, q.name, q.size_class, q.build_year, q.scrubber, pn.get(q.open_port, q.open_port),
                   round(q.ballast_nm), q.margin_days, q.intake_t, round(q.money, 2)] for q in r.table],  # fmt: skip
        "automatic": r.automatic,
        "correct": course.truth(rid).correct,
    }


def run_view(s: dict, rows: list[dict]) -> dict:
    """Compact replay of one run: decisions on the shown splits, the reply, and notebook changes.

    Notebook ops are attached to a decision: an op whose source is a request already decided goes to that decision
    (a correction became a note); any other op goes to the next decision (news arrived before it), or to the last
    one at the end of the log."""
    events, pending, last, by_rid = [], [], None, {}
    for r in rows:
        if r["kind"] == "decision":
            if r["split"] not in VIEW_SPLITS:
                continue
            ev = {"r": r["request_id"], "s": r["split"], "w": r.get("week"), "c": r["choice"],
                  "k": r["ranking"][:3], "a": bool(r.get("automatic")), "nb": pending, "nbn": len(r.get("notebook_ids", []))}  # fmt: skip
            pending = []
            events.append(ev)
            last = by_rid[r["request_id"]] = ev
        elif r["kind"] == "feedback" and last is not None and last["r"] == r["request_id"]:
            last["f"] = {"ok": r["accepted"], "final": r["final"], "msg": r["message"]}
        elif r["kind"] == "notebook":
            op = {"op": r["op"], "id": r["entry"]["id"], "type": r["entry"].get("type"), "text": r["entry"].get("text", "")}
            src = by_rid.get(r["entry"].get("source"))
            if src is not None:
                src["nb"] = src["nb"] + [op]
            else:
                pending.append(op)
    if pending and last is not None:
        last["nb"] = last["nb"] + pending
    st, wk = split_of(s, "stream") or {}, split_of(s, "weekly") or {}
    return {
        "run_id": s["run_id"], "system": s.get("system"), "tier": s.get("tier"), "model": s.get("model"),
        "top1": {sp: (split_of(s, sp) or {}).get("all", {}).get("top1") for sp in VIEW_SPLITS},
        "n": {sp: (split_of(s, sp) or {}).get("all", {}).get("n", 0) for sp in VIEW_SPLITS},
        "by_week": {"stream": {w: [v["top1"], v["n"]] for w, v in st.get("by_week", {}).items()},
                    "weekly": {w: [v["top1"], v["n"]] for w, v in wk.get("by_week", {}).items()}},
        "alarm": s.get("alarm", {}),
        "notebook_by_week": s.get("notebook_by_week", {}),
        "events": events,
    }  # fmt: skip


def build_viewer_data(scores: list[dict], course=None) -> dict:
    """Play-page data for the runs of one world (default Paul's; request ids of different worlds overlap)."""
    if course is None:
        from argo.sim.course import Course

        course = Course()
    version = course.manifest.get("version")
    scores = [s for s in scores if world(s) == version]
    runs, rids = [], {}
    for s in scores:
        _, rows = metrics.read_run(s["_dir"])
        rv = run_view(s, rows)
        runs.append(rv)
        for e in rv["events"]:
            rids[e["r"]] = True
    weeks = scores[0].get("change_weeks", {}) if scores else metrics.change_weeks(course)
    return {
        "generated": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "world": version,
        "changes": [{"key": k, "label": metrics.CHANGES[k], "week": w} for k, w in weeks.items() if w is not None],
        "vessels": {vid: v["name"] for vid, v in course.vessels.items()},
        "requests": {rid: request_view(course, rid) for rid in rids},
        "runs": runs,
    }


def write_viewer_data(data: dict, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("// generated by python -m argo.eval.report; do not edit\nwindow.ARGO_DATA = "
                   + json.dumps(data, separators=(",", ":")) + ";\n")  # fmt: skip
    return out


# ---------------------------------------------------------------- main


def build_all(runs_dir: Path, results_dir: Path, viewer_dir: Path, include_fake: bool = False, course=None,
              rescore: bool = False) -> dict:  # fmt: skip
    run_dirs, notes = find_runs(runs_dir, include_fake)
    if run_dirs and course is None:
        from argo.sim.course import Course

        course = Course()
    scores = load_scores(run_dirs, course, rescore)
    results_dir.mkdir(parents=True, exist_ok=True)
    table = results_dir / "table.md"
    table.write_text(build_table(scores, notes, course))
    figs = build_figures(scores, results_dir / "figures", results_dir / "context_scores.json")
    data = write_viewer_data(build_viewer_data(scores, course), viewer_dir / "data.js")
    out = {"runs": [s["run_id"] for s in scores], "skipped": notes, "table": table, "figures": figs, "viewer_data": data}
    if any(world(s) == EXT_VIEW_VERSION for s in scores):
        out["viewer_data_ext"] = write_viewer_data(build_viewer_data(scores, metrics.course_for_run(
            {"data_version": EXT_VIEW_VERSION})), viewer_dir / "data_ext.js")  # fmt: skip
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Build results/table.md, results/figures, viewer/data.js and data_ext.js.")
    ap.add_argument("--runs", default=str(REPO / "runs"))
    ap.add_argument("--results", default=None, help="default results/, or runs/fake-results with --fake")
    ap.add_argument("--viewer", default=str(REPO / "viewer"))
    ap.add_argument("--fake", action="store_true", help="include fake-* runs (for trying the play page)")
    ap.add_argument("--rescore", action="store_true", help="score every run again (after a change to metrics.py)")
    a = ap.parse_args(argv)
    results = Path(a.results) if a.results else (REPO / "runs/fake-results" if a.fake else REPO / "results")
    out = build_all(Path(a.runs), results, Path(a.viewer), a.fake, rescore=a.rescore)
    print(f"runs: {', '.join(out['runs']) or 'none'}")
    for n in out["skipped"]:
        print(f"skipped: {n}")
    print(f"wrote {out['table']}, {len(out['figures'])} figures, {out['viewer_data']}"
          + (f", {out['viewer_data_ext']}" if out.get("viewer_data_ext") else ""))


if __name__ == "__main__":
    main()
