"""The charts of the fresh night (docs/plans/fresh-start-27nov.md 9.3; build design 1.10). No model.

    PYTHONPATH=src .venv/bin/python scripts/fresh_figures.py

Reads RESULTS/scores.json (scripts/fresh_scores.py) and RESULTS/gates/*/result.json. Writes one chart per file
into RESULTS/figures/, and RESULTS/figures/index.json: for every chart its file, its caption, its source and the
plotted numbers, or the reason why it was not drawn. It reads no run folder and no hidden label.

    ladder.png         switch-off test: delta emails right for the calculator, R1, R2, R3, R4
    weekly.png         the main run week by week: delta right, safe right, a mark at each change of the world
    before_after.png   per kind of rule: right before the first correction, and after it
    grid_<run>.png     the forgetting grid of one run: weeks by kinds of rule (one file per run with a grid)
    replay.png         replay against no replay: the end of the grid for R3 and R5, per kind of rule
    practice.png       gate A per shape of made-up rule (learning to learn)
    gate_c.png         the test with given rules: untrained model, each practice round, solution 2

Rules:
    - The calculator is the baseline in every chart.
    - A run that did not run is not drawn as 0. It is named "did not run" in the chart or the chart is left out
      (then index.json says why).
    - A number with n below 20 is marked "too few to trust" in the caption.
    - Dry runs and real runs are never mixed: a real night draws only fresh-* runs, a dry night (FRESH_FAKE=1 or
      --dry) only dry-fresh-* runs.
    - Exit code 0, unless the figures folder cannot be written.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))  # so the script also runs without PYTHONPATH=src
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import fresh_scores as fs  # noqa: E402

if __name__ == "__main__":  # scripts/queue.py would shadow the standard library's queue (as in scripts/run.py)
    sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != str(SCRIPTS)]

# The kinds of fresh_eval.RULE_KINDS. The named-ship rule is out (decision of 28 Nov, as EU carbon): no chart has it.
KINDS = ("closed_port", "age_limit", "blocked_customer", "parana_scrubber", "ballast_habit")
KIND_WORDS = {"closed_port": "closed port", "age_limit": "age limit", "blocked_customer": "blocked customer",
              "parana_scrubber": "no scrubber (Parana)", "ballast_habit": "ballast limit"}  # fmt: skip
LADDER = (("r1", "R1\ncards from\ndocuments"), ("r2", "R2\n+ corrections\non cards"),
          ("r3", "R3\nweekly training,\nno notes kept"), ("r4", "R4\nboth memories"))  # fmt: skip
MAIN_ORDER = ("r4", "r4file", "r2", "r3", "r5", "r1")  # the run of the weekly and the before/after chart
GRID_ROLES = ("r4", "r3", "r5", "r4file", "r2", "r1")
GREY = "#636363"  # the calculator, in every chart
COLOR = {"r1": "#9ecae1", "r2": "#fdae6b", "r3": "#74c476", "r4": "#2171b5", "r5": "#e6550d", "r4file": "#6a51a3"}
# Gate A: the calculator reads no note, so it says "yes, allowed" to everything. It is wrong on every made-up
# case whose answer is "no" and right on every case whose answer is "yes".
NO_SHAPES = ("port_closed", "port_reopened", "customer_blocked", "age_limit", "scrubber", "distance_limit",
             "named_ship")  # fmt: skip


def has_numbers(s: dict | None) -> bool:
    return bool(s) and "stream" in s


def share(right, n) -> float | None:
    return right / n if n else None


def few(n: int) -> str:
    return " (too few to trust)" if n < fs.TOO_FEW else ""


class Maker:
    """Draws the charts and keeps the index. `plt` is matplotlib.pyplot."""

    def __init__(self, plt, out: Path, scores: dict, gates: list[dict], dry: bool = False):
        self.plt, self.out, self.scores, self.dry = plt, out, scores, dry
        self.gates = [g for g in gates if fs.of_this_night(g["id"], dry)]
        self.runs: dict[str, dict] = scores.get("runs") or {}
        self.calc: dict = scores.get("calculator") or {}
        self.drawn: list[dict] = []
        self.not_drawn: list[dict] = []

    # ------------------------------------------------------------ helpers
    def run(self, role: str) -> tuple[str | None, dict | None]:
        name, s = fs.pick(self.runs, role, dry=self.dry)
        return (name, s) if has_numbers(s) else (name, None)

    def main_run(self) -> tuple[str | None, str | None, dict | None]:
        for role in MAIN_ORDER:
            name, s = self.run(role)
            if s:
                return role, name, s
        return None, None, None

    def skip(self, name: str, why: str) -> None:
        self.not_drawn.append({"name": name, "why": why})

    def save(self, fig, name: str, caption: str, source: str, values) -> None:
        path = self.out / f"{name}.png"
        fig.tight_layout()
        fig.savefig(path, dpi=160)
        self.plt.close(fig)
        self.drawn.append({"name": name, "file": str(path), "caption": caption, "source": source, "values": values})

    def calc_note(self) -> str:
        if has_numbers(self.calc):
            st = self.calc["stream"]
            return (f"Calculator: {st['delta_right']} of {st['delta_n']} delta emails right, "
                    f"{st['safe_broken']} of {st['safe_n']} safe emails broken (run {self.calc.get('run')}).")  # fmt: skip
        return f"Calculator: {self.calc.get('state', fs.DID_NOT_RUN)} ({self.calc.get('why', 'no calculator row')})."

    # ------------------------------------------------------------ the charts
    def ladder(self) -> None:
        bars = [("calculator", "calculator\n(B3)", self.calc if has_numbers(self.calc) else None, self.calc.get("run"))]
        for role, label in LADDER:
            name, s = self.run(role)
            bars.append((role, label, s, name))
        if not any(s for role, _, s, _ in bars if role != "calculator"):
            return self.skip("ladder", "no learning run (R1 to R4) has numbers")
        fig, ax = self.plt.subplots(figsize=(7.5, 4.2))
        values, top = [], 91  # the counted delta emails of the look world
        for i, (role, _label, s, name) in enumerate(bars):
            if s is None:
                ax.text(i, 1, "did not run", ha="center", va="bottom", fontsize=8, color=GREY, rotation=90)
                values.append({"bar": role, "state": fs.DID_NOT_RUN})
                continue
            st = s["stream"]
            top = max(top, st["delta_n"])
            ax.bar(i, st["delta_right"], color=GREY if role == "calculator" else COLOR[role], width=0.65)
            star = "" if s.get("state") == fs.FINISHED else "*"
            ax.text(i, st["delta_right"] + 1, f"{st['delta_right']} of {st['delta_n']}{star}", ha="center", fontsize=9)
            values.append({"bar": role, "run": name, "state": s.get("state"), "delta_right": st["delta_right"],
                           "delta_n": st["delta_n"], "safe_broken": st["safe_broken"], "safe_n": st["safe_n"]})  # fmt: skip
        ax.set_xticks(range(len(bars)), [label for _, label, _, _ in bars], fontsize=8)
        ax.set_ylim(0, top * 1.12)
        ax.set_ylabel("delta emails right")
        ax.set_title("Switch-off test: which memory is on")
        ax.spines[["top", "right"]].set_visible(False)
        caption = ("Delta emails (the calculator's ship is wrong) answered right over the 8 test weeks, per memory "
                   "setting. * = the run did not finish. " + self.calc_note())  # fmt: skip
        self.save(fig, "ladder", caption, "scores.json: runs.<id>.stream, calculator.stream", values)

    def weekly(self) -> None:
        role, name, s = self.main_run()
        if not s or not s.get("weeks"):
            return self.skip("weekly", "no learning run has numbers per week")
        weeks = sorted(s["weeks"], key=int)
        xs = [int(w) for w in weeks]
        delta = [share(s["weeks"][w]["delta_right"], s["weeks"][w]["delta_n"]) for w in weeks]
        safe = [share(s["weeks"][w]["safe_n"] - s["weeks"][w]["safe_broken"], s["weeks"][w]["safe_n"]) for w in weeks]
        fig, ax = self.plt.subplots(figsize=(7.5, 4.2))
        ax.plot(xs, [100 * v if v is not None else float("nan") for v in delta], "o-", color=COLOR[role],
                label=f"{role.upper()}: delta emails right")  # fmt: skip
        ax.plot(xs, [100 * v if v is not None else float("nan") for v in safe], "s--", color=COLOR[role], alpha=0.6,
                label=f"{role.upper()}: safe emails still right")  # fmt: skip
        values = {"run": name, "weeks": {w: s["weeks"][w] for w in weeks}}
        if has_numbers(self.calc) and self.calc.get("weeks"):
            cw = self.calc["weeks"]
            cx = sorted(cw, key=int)
            cd = [share(cw[w]["delta_right"], cw[w]["delta_n"]) for w in cx]
            ax.plot([int(w) for w in cx], [100 * v if v is not None else float("nan") for v in cd], "o-", color=GREY,
                    label="calculator: delta emails right")  # fmt: skip
            values["calculator_weeks"] = cw
        else:
            ax.plot([], [], color=GREY, label=f"calculator: {self.calc.get('state', fs.DID_NOT_RUN)}")
        columns = (s.get("grid") or {}).get("columns") or self.calc.get("grid_columns") or {}
        for kind, (first, last) in columns.items():  # a mark at each change of the world
            if first and first > 1:
                ax.axvline(first - 0.5, color="#bdbdbd", linestyle=":", linewidth=1)
                ax.text(first - 0.45, 3, f"{KIND_WORDS.get(kind, kind)} starts", rotation=90, fontsize=7, va="bottom")
            if last:
                ax.axvline(last + 0.5, color="#bdbdbd", linestyle=":", linewidth=1)
                ax.text(last + 0.55, 3, f"{KIND_WORDS.get(kind, kind)} ends", rotation=90, fontsize=7, va="bottom")
        ax.set_xticks(xs)
        ax.set_ylim(-3, 105)
        ax.set_xlabel("test week")
        ax.set_ylabel("percent right")
        ax.set_title(f"The curve over the test weeks ({name})")
        ax.legend(fontsize=8, loc="center right")
        ax.spines[["top", "right"]].set_visible(False)
        ns = ", ".join(f"week {w}: {s['weeks'][w]['delta_n']} delta, {s['weeks'][w]['safe_n']} safe" for w in weeks)
        caption = (f"Run {name} ({s.get('state')}), week by week: share of delta emails right and share of safe emails "
                   f"still right. Dotted lines: the world changes. n per week: {ns}. Every weekly delta n is below "
                   f"20: too few to trust alone, read the line as a direction. " + self.calc_note())  # fmt: skip
        self.save(fig, "weekly", caption, "scores.json: runs.<id>.weeks, calculator.weeks", values)

    def before_after(self) -> None:
        role, name, s = self.main_run()
        if not s or not s.get("before_after"):
            return self.skip("before_after", "no learning run has numbers before and after a correction")
        ba = s["before_after"]
        kinds = [k for k in KINDS if k in ba and ba[k]["first_correction"]]
        if not kinds:
            return self.skip("before_after", f"in {name} the operator never corrected a delta email, so there is no before and after")
        fig, ax = self.plt.subplots(figsize=(7.5, 4.2))
        values, notes = {"run": name}, []
        for i, k in enumerate(kinds):
            b, a = ba[k]["before"], ba[k]["after"]
            for x, c, colour in ((i - 0.2, b, "#c6dbef"), (i + 0.2, a, COLOR[role])):
                v = share(c["right"], c["n"])
                if v is None:
                    ax.text(x, 2, "no email", ha="center", fontsize=7, rotation=90, color=GREY)
                    continue
                ax.bar(x, max(100 * v, 0.8), width=0.38, color=colour)  # a 0 is drawn as a thin line, so it is seen
                ax.text(x, 100 * v + 1.5, f"{c['right']} of {c['n']}", ha="center", fontsize=8)
            values[k] = ba[k]
            notes += [f"{KIND_WORDS[k]} before n={b['n']}{few(b['n'])}, after n={a['n']}{few(a['n'])}"]
        ax.axhline(0, color=GREY, linewidth=2)
        from matplotlib.lines import Line2D
        from matplotlib.patches import Patch

        handles = [Patch(color="#c6dbef", label="up to and with the first correction"),
                   Patch(color=COLOR[role], label="after the first correction"),
                   Line2D([], [], color=GREY, linewidth=2, label="calculator: 0 of its delta emails, by definition")]  # fmt: skip
        ax.set_xticks(range(len(kinds)), [KIND_WORDS[k] for k in kinds], fontsize=8)
        ax.set_ylim(0, 135)
        ax.set_yticks(range(0, 101, 20))
        ax.set_ylabel("percent of delta emails right")
        ax.set_title(f"Before and after the first correction ({name})", fontsize=11)
        ax.legend(handles=handles, fontsize=8, loc="upper left", ncol=1)
        ax.spines[["top", "right"]].set_visible(False)
        caption = (f"Run {name} ({s.get('state')}). Per kind of rule that the operator corrected: delta emails right up "
                   f"to and with the first correction, and after it. {'; '.join(notes)}. A delta email is by "
                   "definition an email the calculator gets wrong, so the calculator is 0 everywhere. "
                   + self.calc_note())  # fmt: skip
        self.save(fig, "before_after", caption, "scores.json: runs.<id>.before_after", values)

    def grids(self) -> None:
        any_grid = False
        for role in GRID_ROLES:
            name, s = self.run(role)
            if s and s.get("grid") and s["grid"].get("rows"):
                any_grid = True
                self.grid(role, name, s)
        if not any_grid:
            self.skip("grid", "no run asked a grid round (the grid is asked only in the full tier)")

    def grid(self, role: str, name: str, s: dict) -> None:
        rows = s["grid"]["rows"]
        names = list(rows)
        calc = self.calc.get("grid")
        lines = [(n, rows[n]) for n in names] + ([("calculator", calc)] if calc else [])
        fig, ax = self.plt.subplots(figsize=(8, 0.5 * len(lines) + 1.6))
        cmap = self.plt.get_cmap("Blues")
        for y, (_label, line) in enumerate(lines):
            for x, kind in enumerate(KINDS):
                c = (line or {}).get(kind)
                if c is None:
                    text, colour = "rule not\nstarted", "#f0f0f0"
                elif not c["delta_n"]:
                    text, colour = "not asked", "#f0f0f0"
                else:
                    v = c["delta_right"] / c["delta_n"]
                    text, colour = f"{c['delta_right']} of {c['delta_n']}", cmap(0.15 + 0.6 * v)
                ax.add_patch(self.plt.Rectangle((x, y), 1, 1, facecolor=colour, edgecolor="white"))
                ax.text(x + 0.5, y + 0.5, text, ha="center", va="center", fontsize=7)
        ax.set_xlim(0, len(KINDS))
        ax.set_ylim(len(lines), 0)
        ax.set_xticks([x + 0.5 for x in range(len(KINDS))], [KIND_WORDS[k] for k in KINDS], fontsize=7)
        ax.set_yticks([y + 0.5 for y in range(len(lines))],
                      [n.replace("after", "after week ") for n, _ in lines], fontsize=8)  # fmt: skip
        ax.set_title(f"Forgetting grid: the same exam emails after every week ({name})", fontsize=10)
        for side in ("top", "right", "left", "bottom"):
            ax.spines[side].set_visible(False)
        ax.tick_params(length=0)
        forgetting = s["grid"].get("forgetting") or {}
        early = s["grid"].get("delta_weeks") or {}
        caption = (f"Run {name} ({s.get('state')}). Each cell: delta exam emails of that kind answered right after "
                   "that week (the same emails every week, never with feedback). \"Not asked\": the rule does not "
                   "hold in that week (the closed port reopens after week 5). Every cell has n below 20: too few to "
                   "trust alone, the grid shows a direction. Forgetting (best earlier share minus final share): "
                   + ", ".join(f"{KIND_WORDS[k]} {forgetting.get(k)}" for k in KINDS)
                   + ". Weeks the grid's delta emails are dated in (an email dated before its rule could be known "
                   "can never become right): " + ", ".join(f"{KIND_WORDS[k]} {early.get(k)}" for k in KINDS)
                   + ".")  # fmt: skip
        if calc:
            caption += " Last line: the calculator, from the ship tables (it answers the same every week)."
        self.save(fig, f"grid_{role}", caption, "scores.json: runs.<id>.grid, calculator.grid",
                  {"run": name, "rows": rows, "forgetting": forgetting, "calculator": calc})  # fmt: skip

    def replay(self) -> None:
        got = {role: self.run(role) for role in ("r3", "r5")}
        finals = {role: (s["grid"].get("final") if s and s.get("grid") else None) for role, (_, s) in got.items()}
        if not any(finals.values()):
            return self.skip("replay", "neither R3 (replay) nor R5 (no replay) has a grid")
        fig, ax = self.plt.subplots(figsize=(7.5, 4.2))
        values: dict = {}
        from matplotlib.patches import Patch

        handles = []
        series = [("r3", "R3: weekly training with replay", -0.27), ("r5", "R5: without replay", 0.0)]
        for role, label, dx in series:
            final = finals[role]
            if not final:
                handles.append(Patch(color=COLOR[role], label=f"{label}: did not run"))
                values[role] = fs.DID_NOT_RUN
                continue
            for i, k in enumerate(KINDS):
                c = final.get(k)
                v = share(c["delta_right"], c["delta_n"]) if c else None
                if v is not None:
                    ax.bar(i + dx, max(100 * v, 0.8), width=0.26, color=COLOR[role])  # a 0 is a thin line
                    ax.text(i + dx, 100 * v + 1.5, f"{c['delta_right']}/{c['delta_n']}", ha="center", fontsize=7)
            handles.append(Patch(color=COLOR[role], label=label))
            values[role] = {"run": got[role][0], "final": final, "forgetting": got[role][1]["grid"].get("forgetting")}
        calc = self.calc.get("grid")
        if calc:
            for i, k in enumerate(KINDS):
                c = calc.get(k)
                v = share(c["delta_right"], c["delta_n"]) if c else None
                if v is not None:
                    ax.bar(i + 0.27, max(100 * v, 0.8), width=0.26, color=GREY)
                    ax.text(i + 0.27, 100 * v + 1.5, f"{c['delta_right']}/{c['delta_n']}", ha="center", fontsize=7)
            values["calculator"] = calc
        handles.append(Patch(color=GREY, label="calculator" if calc else "calculator: grid not computed"))
        ax.set_xticks(range(len(KINDS)), [KIND_WORDS[k] for k in KINDS], fontsize=7)
        ax.set_ylim(0, 135)
        ax.set_yticks(range(0, 101, 20))
        ax.set_ylabel("percent of the grid's delta emails right")
        ax.set_title("Replay against no replay: what is still known at the end")
        ax.legend(handles=handles, fontsize=8, loc="upper right")
        ax.spines[["top", "right"]].set_visible(False)
        caption = ("The last grid round in which each rule holds: delta exam emails right, for weekly training with "
                   "replay (R3), without replay (R5) and the calculator. Every bar has n below 20: too few to trust "
                   "alone. The full grids are grid_r3.png and grid_r5.png.")  # fmt: skip
        self.save(fig, "replay", caption, "scores.json: runs.<id>.grid.final, calculator.grid", values)

    def practice(self) -> None:
        a = [g for g in self.gates if str(g.get("gate")).upper() == "A" and (g.get("numbers") or {}).get("by_shape")]
        if not a:
            return self.skip("practice", "no gate A result (no practice round reached gate A)")
        fig, ax = self.plt.subplots(figsize=(8.5, 4.4))
        shapes = sorted({k for g in a for k in g["numbers"]["by_shape"]}, key=lambda k: (k not in NO_SHAPES, k))
        width = 0.8 / (len(a) + 1)
        values = {}
        blues = self.plt.get_cmap("Blues")
        for j, g in enumerate(a):
            by = g["numbers"]["by_shape"]
            xs = [i + (j + 1) * width - 0.4 + width / 2 for i, k in enumerate(shapes) if k in by]
            ax.bar(xs, [100 * by[k] for k in shapes if k in by], width=width, color=blues(0.4 + 0.5 * (j + 1) / len(a)),
                   label=f"practice round {g.get('round')} ({'passed' if g.get('passed') else 'not passed'})")  # fmt: skip
            values[g["id"]] = {"round": g.get("round"), "passed": g.get("passed"), "forced": g.get("forced"),
                               "by_shape": by, "by_shape_n": g["numbers"].get("by_shape_n"), "n": g["numbers"].get("n")}  # fmt: skip
        ax.bar([i - 0.4 + width / 2 for i in range(len(shapes))], [0.8 if k in NO_SHAPES else 100 for k in shapes],
               width=width, color=GREY, label="calculator (reads no note: always \"yes\")")  # fmt: skip
        ax.set_xticks(range(len(shapes)), [k.replace("_", "\n") for k in shapes], fontsize=7)
        ax.set_ylim(0, 125)
        ax.set_ylabel("percent of made-up cases right")
        ax.set_title("Learning to learn: gate A per shape of made-up rule")
        ax.legend(fontsize=7, loc="upper left", ncol=2)
        ax.spines[["top", "right"]].set_visible(False)
        caption = ("Gate A: new made-up cases the model never saw, share right per shape, for each practice round. "
                   "The first shapes are rules that must be caught (answer no), the others are notes on the table "
                   "where the answer is still yes. The calculator reads no note, so it says yes to everything: 0 on "
                   "the first group, 100 on the second. n per round: "
                   + ", ".join(f"round {g.get('round')}: {g['numbers'].get('n')}" for g in a) + ".")  # fmt: skip
        self.save(fig, "practice", caption, "gates/<id>/result.json: numbers.by_shape", values)

    def gate_c(self) -> None:
        c = [g for g in self.gates if str(g.get("gate")).upper() == "C" and "delta_right" in (g.get("numbers") or {})]
        if not c:
            return self.skip("gate_c", "no gate C result (the test with given rules did not run)")
        fig, ax = self.plt.subplots(figsize=(7.5, 4.2))
        labels, values = ["calculator"], []
        calc_n = self.calc["stream"]["delta_n"] if has_numbers(self.calc) else None
        ax.bar(0, 0.4, color=GREY, width=0.65)
        ax.text(0, 2, f"0 of {calc_n}" if calc_n else "0\n(by definition)", ha="center", fontsize=8)
        for i, g in enumerate(c, start=1):
            n = g["numbers"]
            s2 = g.get("system") == "F-S2"
            ax.bar(i, n["delta_right"], color=COLOR["r5"] if s2 else COLOR["r4"], width=0.65)
            ax.text(i, n["delta_right"] + 1.5, f"{n['delta_right']} of {n.get('delta_n')}\n"
                    f"safe broken {n.get('safe_broken')} of {n.get('safe_n')}", ha="center", fontsize=7)  # fmt: skip
            who = "solution 2" if s2 else ("untrained" if not g.get("round") else f"practice\nround {g['round']}")
            labels.append(f"{who}\n{'passed' if g.get('passed') else 'not passed'}")
            values.append({"id": g["id"], "round": g.get("round"), "system": g.get("system"), "passed": g.get("passed"),
                           "forced": g.get("forced"), **{k: n.get(k) for k in ("delta_right", "delta_n", "safe_broken", "safe_n")}})  # fmt: skip
        ax.set_xticks(range(len(labels)), labels, fontsize=8)
        ax.set_ylim(0, max([91, *(g["numbers"].get("delta_n") or 0 for g in c)]) * 1.2)
        ax.set_ylabel("delta emails right")
        ax.set_title("The test with given rules (gate C): untrained against practised")
        ax.spines[["top", "right"]].set_visible(False)
        bar = {**fs.GATE_C_BAR, **(self.scores.get("gate_c_bar") or fs.gate_c_bar())}
        bar_from = (f"scores.json: gate_c_bar, read from {self.scores.get('bars_from')}" if self.scores.get("gate_c_bar")
                    else f"config key fresh.gates.c of {fs.DEFAULT_CONFIG.name}")  # fmt: skip
        caption = ("Gate C: the 8 test weeks with the hand-written notes on the cards and no learning. Bars: the "
                   "untrained model, the model after each practice round, and solution 2 when it ran. The bar to "
                   f"pass is at least {bar['delta_min']} delta emails right and at most {bar['safe_broken_max']} safe "
                   f"emails broken ({bar_from}). The calculator gets 0 delta emails right by definition.")  # fmt: skip
        self.save(fig, "gate_c", caption, "gates/<id>/result.json: numbers; the bar: scores.json: gate_c_bar", values)

    def all(self) -> None:
        for draw in (self.ladder, self.weekly, self.before_after, self.grids, self.replay, self.practice, self.gate_c):
            try:
                draw()
            except Exception as e:  # noqa: BLE001  one chart that fails must not cost the others
                self.skip(draw.__name__, f"could not be drawn: {type(e).__name__}: {e}")


def make_figures(results: Path, dry: bool | None = None) -> dict:
    """Draw every chart that has its numbers. Returns the index (also written to figures/index.json).
    `dry`: None reads FRESH_FAKE (the same switch as scripts/fresh_scores.py)."""
    dry = fs.dry_mode(dry)
    out = results / "figures"
    out.mkdir(parents=True, exist_ok=True)
    scores = fs.read_json(results / "scores.json")
    index: dict = {"figures": [], "not_drawn": []}
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as e:  # noqa: BLE001  no matplotlib: no chart, but the night goes on
        index["not_drawn"].append({"name": "all", "why": f"matplotlib could not be loaded: {e}"})
        plt = None
    if plt is not None:
        if scores is None:
            index["not_drawn"].append({"name": "scores", "why": "scores.json is missing: scripts/fresh_scores.py "
                                                               "did not run, so the run charts have no numbers"})  # fmt: skip
        maker = Maker(plt, out, scores or {}, fs.read_gates(results), dry)
        maker.all()
        index["figures"], index["not_drawn"] = maker.drawn, index["not_drawn"] + maker.not_drawn
    (out / "index.json").write_text(json.dumps(index, indent=1) + "\n")
    return index


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Charts of the fresh runs (no model).")
    ap.add_argument("--results", type=Path, default=None, help="default: env FRESH_RESULTS or results/fresh")
    ap.add_argument("--dry", action="store_true", default=None,
                    help="draw the dry-fresh-* runs of a dry night (default: only when FRESH_FAKE=1)")
    args = ap.parse_args(argv)
    results = args.results or fs.results_dir()
    try:
        index = make_figures(results, args.dry)
    except OSError as e:
        print(f"fresh_figures: cannot write into {results / 'figures'}: {e}", file=sys.stderr)
        return 1
    for f in index["figures"]:
        print(f"drew {f['file']}")
    for x in index["not_drawn"]:
        print(f"not drawn: {x['name']}: {x['why']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
