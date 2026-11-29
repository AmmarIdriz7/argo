"""The morning report of the fresh night: RESULTS/REPORT.md (docs/plans/fresh-start-27nov.md 13; build design 1.10).

    PYTHONPATH=src .venv/bin/python scripts/fresh_report.py

No model, no guard, no hidden label: this script only reads files that other steps wrote, and writes one page.

    RESULTS/scores.json            scripts/fresh_scores.py        the runs and the calculator row
    RESULTS/gates/*/result.json    scripts/fresh_gate.py          gates A, B, C of every round
    RESULTS/chosen.json            scripts/fresh_nightlib.py      which adapter the runs used, mode and why
    RESULTS/funnel_*.json          scripts/fresh_funnel.py        where the delta emails were lost
    RESULTS/figures/index.json     scripts/fresh_figures.py       the charts that were drawn
    RESULTS/removed.json           the fresh start                what was taken out of the branch
    NIGHT/STATUS.md, plan.json, smoke.json                        what ran, what was cut, the smoke step
    RUNS/*practice*/done.json      scripts/fresh_practice.py      the practice rounds

The 8 parts of plan 13: (1) does it work, (2) the ladder, (3) the six proofs, (4) per kind of rule, (5) solution
1 against solution 2, (6) what still fails, (7) one line per try, (8) what ran and what did not.

Rules:
    - The report is ALWAYS written, also when every input is missing. A missing piece is written as "did not
      run" with the reason from NIGHT/STATUS.md when there is one. It is never written as 0.
    - Every number has its n and the file it came from.
    - A number with n below 20 is marked "too few to trust".
    - B4 and B5 are left out. The calculator (B3) is the only baseline.
    - Dry runs and real runs are never mixed. The mode is decided once (FRESH_FAKE=1 or --dry, the same switch
      as scripts/fresh_scores.py): a real report uses only fresh-* names, a dry report only dry-fresh-* names.
      Names of the other kind are counted in one line and not used.
    - A run folder that is there but could not be read is written as "could not be scored", not as "did not run".
    - Exit code 0, unless RESULTS cannot be written.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "src"))  # so the script also runs without PYTHONPATH=src
sys.path.insert(0, str(SCRIPTS))

import fresh_nightlib as nl  # noqa: E402
import fresh_scores as fs  # noqa: E402

if __name__ == "__main__":  # scripts/queue.py would shadow the standard library's queue (as in scripts/run.py)
    sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != str(SCRIPTS)]

from argo.config import runs_root  # noqa: E402

# The kinds of fresh_eval.RULE_KINDS and OPERATOR_KINDS. The named-ship rule is out (decision of 28 Nov, as EU
# carbon): it is not counted, so it has no row and no column anywhere in the report.
KINDS = ("closed_port", "age_limit", "blocked_customer", "parana_scrubber", "ballast_habit")
OPERATOR_KINDS = ("parana_scrubber", "ballast_habit")
KIND_WORDS = {"closed_port": "closed port", "age_limit": "age limit", "blocked_customer": "blocked customer",
              "parana_scrubber": "no scrubber ships (Parana)", "ballast_habit": "ballast limit (ship too far away)"}  # fmt: skip
KIND_SOURCE = {"closed_port": "news", "age_limit": "handbook", "blocked_customer": "memo",
               "parana_scrubber": "the operator", "ballast_habit": "the operator"}  # fmt: skip
# role (from the run id) -> (name in the report, what memory is on, course word)
ROLES = {
    "r1": ("R1", "frozen: no correction is used, only the cards it is given", "context memory, no experience"),
    "r2": ("R2", "R1 + corrections go on cards at once", "context memory"),
    "r3": ("R3", "R1 + weekly training on the corrections with replay, no note kept", "parameter memory, replay"),
    "r4": ("R4", "both: corrections on cards and weekly training (the main system)", "both memories"),
    "r5": ("R5", "like R3, without replay", "no replay: catastrophic forgetting"),
    "r4file": ("R4file", "R4, but the model decides the card of each correction, plain operator",
               "the memory takes its own notes"),  # fmt: skip
}
LADDER = ("r1", "r2", "r3", "r4")
STAGES = ("could_know", "filed_right", "found", "asked", "right")
STAGE_WORDS = {"could_know": "could know", "filed_right": "filed right", "found": "found", "asked": "asked",
               "right": "right"}  # fmt: skip
NO_NOTE_STAGE = {  # funnel "filed_right_means" -> (the stage in words, the next step) for a system without notes
    "not_trained_yet": ("not trained yet (the rule waits for the week's training)",
                        "nothing to fix in filing: this system keeps no note by design, the rule waits for the "
                        "week's training. To lose fewer emails here, train more often than once a week, or keep "
                        "the note until the training (that is R4)"),  # fmt: skip
    "no_correction_kept": ("no correction kept (by design)",
                           "nothing to fix: this system keeps no correction by design. It is the reference for "
                           "the systems that learn"),  # fmt: skip
}
NEXT_STEP = {
    "could_know": "nothing to fix: the rule was not given yet (the first email of an operator rule stays wrong, "
                  "plan decision 10)",  # fmt: skip
    "filed_right": "filing: the rule did not get on the right card. Look at filing.jsonl of the run; more filing "
                   "cases in practice",  # fmt: skip
    "found": "finding: the note was on a card but not on the table. Check the dates of the notes and the names "
             "the cards know",  # fmt: skip
    "asked": "the question that the rule decides was not reached. Look at the answers to question 1 on these emails",
    "right": "applying: the model had the note on the table and still answered wrong. More practice of this "
             "shape (the loop that practices the hard cases), or another \"sure enough\" line",  # fmt: skip
}
BAD_STATES = ("skipped", "cut", "killed", "timeout", "failed", "retried")
STATE_WORDS = {"done": "ran", "retried": "ran after a second try", "skipped": "skipped", "cut": "cut",
               "killed": "killed by the memory guard", "timeout": "timed out (stopped by the time limit)",
               "failed": "failed"}  # fmt: skip


# ---------------------------------------------------------------- small helpers


def frac(right, n, few: bool = True) -> str:
    """"54 of 98". With n below 20: "3 of 7 (too few to trust)". Missing numbers: "no number"."""
    if not isinstance(right, (int, float)) or not isinstance(n, (int, float)):
        return "no number"
    mark = " (too few to trust)" if few and n < fs.TOO_FEW else ""
    return f"{int(right)} of {int(n)}{mark}"


def has_numbers(s: dict | None) -> bool:
    return bool(s) and "stream" in s


def no_numbers(state: str) -> str:
    """The word for a table cell of a run without numbers: "did not run" or "could not be scored"."""
    return fs.COULD_NOT if state.startswith(fs.COULD_NOT) else fs.DID_NOT_RUN


def part_error(s: dict | None, part: str) -> str:
    """Why one part of a run's scores is missing ("" when it is there), from "errors" in scores.json."""
    why = ((s or {}).get("errors") or {}).get(part)
    return f"could not be scored ({why})" if why else ""


def stage_text(funnel: dict | None, stage: str) -> tuple[str, str]:
    """(the stage in words, the next step). "filed right" of a system that keeps no notes is worded as what it is."""
    case = (funnel or {}).get("filed_right_means")
    if stage == "filed_right" and case in NO_NOTE_STAGE:
        return NO_NOTE_STAGE[case]
    return STAGE_WORDS[stage], NEXT_STEP[stage]


def code(path) -> str:
    """A path or a name in code marks. A path inside the repo is written from the repo root, so it stays short."""
    text = str(path)
    if text.startswith(str(REPO) + os.sep):
        text = text[len(str(REPO)) + 1:]
    return f"`{text}`"


def times(n) -> str:
    return "once" if n == 1 else f"{n} times"


def pairs(d: dict | None, word: str = "") -> str:
    """{"3": 1, "5": 2} -> "week 3: 1, week 5: 2" (with word="week "). An empty dict -> "none"."""
    return ", ".join(f"{word}{k}: {v}" for k, v in (d or {}).items()) or "none"


class Night:
    """Everything the report reads. Every piece may be missing (then it is None or empty)."""

    def __init__(self, results: Path, night: Path, runs: Path, dry: bool | None = None):
        self.results, self.night, self.runs_dir = Path(results), Path(night), Path(runs)
        # the mode is decided once, by the switch (--dry or FRESH_FAKE=1), never by the names that happen to be there
        self.dry = fs.dry_mode(dry)
        self.prefix = "dry-" if self.dry else ""
        self.scores = fs.read_json(self.results / "scores.json")
        all_runs: dict[str, dict] = (self.scores or {}).get("runs") or {}
        all_gates = fs.read_gates(self.results)
        # names of the other kind of night (a leftover dry run in a real night) are never used, only counted
        self.runs = {k: v for k, v in all_runs.items() if fs.of_this_night(k, self.dry)}
        self.gates = [g for g in all_gates if fs.of_this_night(g["id"], self.dry)]
        self.other_kind = sorted({*all_runs, *(g["id"] for g in all_gates)} - {*self.runs, *(g["id"] for g in self.gates)})
        self.calc: dict = (self.scores or {}).get("calculator") or {}
        self.chosen = fs.read_json(self.results / "chosen.json")
        self.figures = fs.read_json(self.results / "figures" / "index.json") or {}
        self.removed = fs.read_json(self.results / "removed.json")
        self.plan = fs.read_json(self.night / "plan.json")
        self.smoke = fs.read_json(self.night / "smoke.json")
        self.status_rows = nl.read_status(self.night / "STATUS.md")
        self.funnels = {}
        for path in sorted(self.results.glob("funnel_*.json")) if self.results.is_dir() else []:
            d = fs.read_json(path)
            if d is not None:
                self.funnels[d.get("run") or path.stem[len("funnel_"):]] = d
        self.status: dict[str, dict] = {}  # step -> its last status line
        for r in self.status_rows:
            if r["step"] in self.status and r["state"].startswith("skipped (done)"):
                continue  # the "skipped (done)" of a restart: the earlier line holds the real state
            self.status[r["step"]] = r

    # ------------------------------------------------------------ why something did not run
    def why(self, step: str) -> str:
        """The reason a step has no result, from STATUS.md, plan.json or chosen.json. Never empty."""
        for name in (step + "b", step):
            r = self.status.get(name)
            if r and not r["state"].startswith("done"):
                number = "" if r["number"] in ("-", "") else f": {r['number']}"
                return f"{r['state']}{number} (from {code(self.night / 'STATUS.md')})"
            if r:
                return (f"the step is marked done in {code(self.night / 'STATUS.md')}, but its result is not in the "
                        "result files this report reads (run the score scripts again)")  # fmt: skip
        if step in ((self.plan or {}).get("cut") or []):
            return f"cut to fit the night (from {code(self.night / 'plan.json')})"
        # Since 29 Nov the night runs R1, R2, R3, R5 and R4 after the gate loop, in both modes (limited mode no
        # longer skips a run); R4file, solution 2, the bonus runs and the check world are not in its step list.
        # A changed second try "<id>b" (after a guard kill) belongs to the night when <id> does.
        night_steps = {s["name"] for s in nl.steps(self.prefix)}
        if step not in night_steps and step.removesuffix("b") not in night_steps:
            return ("not part of this night: after the gate loop the night runs only R1, R2, R3, R5 and R4 "
                    "(PLAN_CENTRAL.md, sections 6 and 9)")  # fmt: skip
        if not self.status_rows:
            return "no reason on file (the night's STATUS.md is missing or empty)"
        return "no status line for this step: the night did not reach it"

    def run(self, role: str, world: str = "ext1") -> tuple[str, dict | None, str]:
        """(run id, its scores or None, a text that says its state). A run without numbers is "did not run", or
        "could not be scored" when its folder is there but could not be read."""
        name, s = fs.pick(self.runs, role, world, self.dry)
        expected = name or f"{self.prefix}fresh-{role}-{world}-1"
        if has_numbers(s):
            if s["state"] == fs.FINISHED:
                return expected, s, "finished"
            return expected, s, f"not finished ({s.get('weeks_played', 0)} of 8 weeks played); {self.why(expected)}"
        if s and s.get("state") == fs.COULD_NOT:  # the folder is there with answers in it, but it could not be read
            return expected, None, f"{fs.COULD_NOT}: {s.get('why', '')}; {self.why(expected)}"
        if s:  # a folder is there, but it has no numbers
            return expected, None, f"did not run: {s.get('why', '')}; {self.why(expected)}"
        return expected, None, f"did not run: {self.why(expected)}"

    def figure(self, name: str) -> str:
        for f in self.figures.get("figures") or []:
            if f.get("name") == name:
                return f"Chart: {code('figures/' + name + '.png')}."
        for x in self.figures.get("not_drawn") or []:
            if x.get("name") in (name, name.split("_")[0], "all", "scores"):
                return f"Chart not drawn: {x.get('why')}."
        return "Chart not drawn: scripts/fresh_figures.py did not run or had no numbers for it."

    def source(self, s: dict | None = None) -> str:
        return code(self.results / "scores.json") + (f", run log {code(s['file'])}" if s and s.get("file") else "")


# ---------------------------------------------------------------- the parts


def stream_text(s: dict) -> str:
    st = s["stream"]
    op = s.get("operator_only") or {}
    return (f"{frac(st['delta_right'], st['delta_n'])} delta emails right, "
            f"{frac(st['safe_broken'], st['safe_n'])} safe emails broken, "
            f"{frac(op.get('right'), op.get('n'))} of the emails that only the operator can teach")  # fmt: skip


def part1(n: Night) -> list[str]:
    out = ["## 1. Does it work?", ""]
    name, s, state = n.run("r4")
    bar = (n.scores or {}).get("works_bar") or fs.WORKS_BAR
    bar_text = (f"The bar (plan 5): at least {bar['delta_min']} delta emails right, at most {bar['safe_broken_max']} "
                f"safe emails broken, at least {bar['operator_min']} of the emails that only the operator can teach.")  # fmt: skip
    if not s:
        out += [f"**No verdict: the main run R4 ({code(name)}) {state}.**", "", bar_text, ""]
        return out
    w = s.get("works") or {}
    if w.get("works") is None:
        verdict = f"**No verdict yet: the main run R4 ({code(name)}) is {state}.** So far: {stream_text(s)}."
    elif w["works"]:
        verdict = f"**Yes, it works by the bar of plan 5.** Main run R4 ({code(name)}): {stream_text(s)}."
    else:
        missed = [word for key, word in (("delta_ok", "too few delta emails right"),
                                         ("safe_ok", "too many safe emails broken"),
                                         ("operator_ok", "too few of the emails that only the operator can teach"))
                  if not w.get(key)]  # fmt: skip
        verdict = (f"**No, it does not work yet by the bar of plan 5** ({', '.join(missed)}). Main run R4 "
                   f"({code(name)}): {stream_text(s)}.")  # fmt: skip
    label = f" This run used {s['filing_label']}." if s.get("filing_label") else ""
    out += [verdict + label, "", bar_text + f" Source: {n.source(s)}.", ""]
    return out


def calc_cells(n: Night) -> tuple[str, str, str, str]:
    c = n.calc
    if has_numbers(c):
        st = c["stream"]
        op = sum(c["by_kind"].get(k, {}).get("right", 0) for k in OPERATOR_KINDS)
        op_n = sum(c["by_kind"].get(k, {}).get("n", 0) for k in OPERATOR_KINDS)
        return (frac(st["delta_right"], st["delta_n"]), frac(st["safe_n"] - st["safe_broken"], st["safe_n"]),
                frac(op, op_n), f"finished, old run {code(c.get('file'))}")  # fmt: skip
    why = c.get("why") or f"{code(n.results / 'scores.json')} is missing (scripts/fresh_scores.py did not run)"
    return "did not run", "did not run", "did not run", f"did not run: {why}"


def part2(n: Night) -> list[str]:
    out = ["## 2. The ladder: which memory is on", "",
           "| Row | What is on | Filing | Delta emails right | Safe emails right | Only-the-operator emails right | State |",
           "|---|---|---|---|---|---|---|"]  # fmt: skip
    d, s_, o, state = calc_cells(n)
    out.append(f"| Calculator (B3) | the calculator alone, it never learns: the only baseline | - | {d} | {s_} | {o} | {state} |")
    for role in (*LADDER, "r5", "r4file"):
        title, what, _course = ROLES[role]
        name, s, state = n.run(role)
        if s:
            st, op = s["stream"], s.get("operator_only") or {}
            cells = (frac(st["delta_right"], st["delta_n"]), frac(st["safe_n"] - st["safe_broken"], st["safe_n"]),
                     frac(op.get("right"), op.get("n")))  # fmt: skip
        else:
            cells = (no_numbers(state),) * 3
        out.append(f"| {title} ({code(name)}) | {what} | {(s or {}).get('filing_label') or '-'} | "
                   + " | ".join(cells) + f" | {state} |")  # fmt: skip
    out += ["", "Counted the same way for every row: the stream emails of the 8 test weeks, the emails of the two "
            "rules that are out (EU carbon and the named-ship rule, decision of 28 Nov) left out. "
            f"Source: {n.source()}. Runs: `log.jsonl` in each run folder under {code(n.runs_dir)}.", ""]  # fmt: skip
    name, s, state = n.run("r4", "seed2")
    check = f"{stream_text(s)} ({state})" if s else state
    out += [f"**Check world** (the same company, new emails; R4, {code(name)}): {check}. The calculator gets 0 delta "
            "emails right in every world: a delta email is by definition one it gets wrong.", ""]  # fmt: skip
    return out


def proof1(n: Night) -> list[str]:
    name, s, state = n.run("r4")
    head = "**Proof 1. Before and after a correction** (learning from feedback; the operator's overrule is the signal)."
    if not s:
        return [f"{head} R4 ({code(name)}) {state}. {n.figure('before_after')}", ""]
    if part_error(s, "before_after"):
        return [f"{head} R4 ({code(name)}, {state}): this part {part_error(s, 'before_after')}. Source: {n.source(s)}.", ""]
    parts = []
    for k in OPERATOR_KINDS:
        ba = (s.get("before_after") or {}).get(k)
        if not ba:
            continue
        if ba["first_correction"]:
            parts.append(f"{KIND_WORDS[k]}: {frac(ba['before']['right'], ba['before']['n'])} up to and with the first "
                         f"correction (week {ba['week']}), then {frac(ba['after']['right'], ba['after']['n'])}")  # fmt: skip
        else:
            parts.append(f"{KIND_WORDS[k]}: never corrected ({frac(ba['before']['right'], ba['before']['n'])} right)")
    return [f"{head} R4 ({code(name)}, {state}): " + "; ".join(parts) + f". {n.figure('before_after')} "
            f"Source: {n.source(s)}.", ""]  # fmt: skip


def proof2(n: Night) -> list[str]:
    name, s, state = n.run("r4")
    head = "**Proof 2. The curve over 8 weeks, with the safe line** (distribution shift; reliable)."
    if not s or not s.get("weeks"):
        return [f"{head} R4 ({code(name)}) {state}. {n.figure('weekly')}", ""]
    weeks = sorted(s["weeks"], key=int)
    line = "; ".join(f"week {w}: {frac(s['weeks'][w]['delta_right'], s['weeks'][w]['delta_n'], few=False)} delta, "
                     f"{frac(s['weeks'][w]['safe_broken'], s['weeks'][w]['safe_n'], few=False)} safe broken"
                     for w in weeks)  # fmt: skip
    return [f"{head} R4 ({code(name)}, {state}): {line}. Each weekly delta n is below 20: too few to trust alone, "
            f"read it as a direction. {n.figure('weekly')} Source: {n.source(s)}.", ""]  # fmt: skip


def proof3(n: Night) -> list[str]:
    cells = [f"calculator {calc_cells(n)[0]}"]
    for role in LADDER:
        name, s, state = n.run(role)
        if s:  # a half run is marked, as the ladder chart does with "*"
            mark = "" if s.get("state") == fs.FINISHED else " (not finished)"
            cells.append(f"{ROLES[role][0]} {frac(s['stream']['delta_right'], s['stream']['delta_n'])}{mark}")
        else:
            cells.append(f"{ROLES[role][0]} {no_numbers(state)}")
    return ["**Proof 3. Switch-off test** (context memory, parameter memory, both). Delta emails right: "
            + ", ".join(cells) + f". The reasons for a missing run are in part 2. {n.figure('ladder')} "
            f"Source: {n.source()}.", ""]  # fmt: skip


def forgetting_text(s: dict) -> str:
    if part_error(s, "grid"):
        return f"the grid {part_error(s, 'grid')}"
    g = s.get("grid") or {}
    forget = g.get("forgetting") or {}
    final = g.get("final") or {}
    parts = []
    for k in KINDS:
        c = final.get(k)
        if c and c.get("delta_n"):
            f = forget.get(k)
            parts.append(f"{KIND_WORDS[k]} {frac(c['delta_right'], c['delta_n'], few=False)} at the end"
                         + (f" (forgetting {f:+.2f})" if isinstance(f, (int, float)) else ""))  # fmt: skip
    return "; ".join(parts) if parts else "no grid round was asked"


def proof4(n: Night) -> list[str]:
    out = ["**Proof 4. Forgetting test** (catastrophic forgetting, replay; weekly training is training on the "
           "delta). Forgetting = best earlier share minus final share, on the same exam emails asked after every "
           "week. Every grid cell has n below 20: too few to trust alone."]  # fmt: skip
    for role in ("r3", "r5"):
        name, s, state = n.run(role)
        if s:
            st = s["stream"]
            out.append(f"- {ROLES[role][0]} ({ROLES[role][1]}; {code(name)}, {state}): {forgetting_text(s)}. Safe emails "
                       f"broken in the stream: {frac(st['safe_broken'], st['safe_n'])}.")  # fmt: skip
        else:
            out.append(f"- {ROLES[role][0]} ({code(name)}) {state}.")
    grid = n.calc.get("grid")
    if grid:
        out.append("- Calculator, from the ship tables: " + "; ".join(
            f"{KIND_WORDS[k]} {frac(grid[k]['delta_right'], grid[k]['delta_n'], few=False)}" for k in KINDS if grid.get(k)) + ".")  # fmt: skip
    else:
        out.append(f"- Calculator grid: not computed ({n.calc.get('grid_file') or 'no scores.json'}).")
    out += [f"{n.figure('replay')} The full grids: {n.figure('grid_r3')} {n.figure('grid_r5')} Source: {n.source()}.", ""]
    return out


def bonus_cells(s: dict) -> str:
    st, op = s["stream"], s.get("operator_only") or {}
    return (f"{frac(op.get('right'), op.get('n'))} of the only-the-operator emails right, "
            f"{frac(st['delta_right'], st['delta_n'])} delta emails right, "
            f"{frac(st['safe_broken'], st['safe_n'])} safe emails broken")  # fmt: skip


def proof5(n: Night) -> list[str]:
    name, s, state = n.run("noteout")
    r4_name, r4, _ = n.run("r4")
    head = ("**Proof 5. Take the note away** (is the rule in the weights?). R4's last adapter, the operator's notes "
            "taken off the cards, the trained-card marks kept.")  # fmt: skip
    if not s:
        return [f"{head} The run ({code(name)}) {state}.", ""]
    with_notes = f" With the notes (R4, {code(r4_name)}): {bonus_cells(r4)}." if r4 else " R4 has no numbers to compare with."
    return [f"{head} Without the notes ({code(name)}, {state}): {bonus_cells(s)}.{with_notes} Source: {n.source(s)}.", ""]


def proof6(n: Night) -> list[str]:
    name, s, state = n.run("wrongnote")
    out_name, out_run, _ = n.run("noteout")
    head = "**Proof 6. Control test: a wrong note in, then out** (controllable: a person can remove a wrong note)."
    if not s:
        return [f"{head} The run with the wrong note ({code(name)}) {state}.", ""]
    after = (f" With the note taken out again ({code(out_name)}): {bonus_cells(out_run)}." if out_run
             else " The run without the wrong note has no numbers to compare with.")  # fmt: skip
    return [f"{head} With the wrong note in ({code(name)}, {state}): {bonus_cells(s)}.{after} Source: {n.source(s)}.", ""]


def part3(n: Night) -> list[str]:
    out = ["## 3. The six proofs of learning", ""]
    for proof in (proof1, proof2, proof3, proof4, proof5, proof6):
        out += proof(n)
    return out + isolation(n)


def isolation(n: Night) -> list[str]:
    """The "Isolation" row of plan 9.3: one sentence, with R1 as the reference."""
    name, s, state = n.run("r1")
    if s:
        mark = "" if s.get("state") == fs.FINISHED else ", not finished"
        ref = (f"R1 ({code(name)}{mark}) got {frac(s['stream']['delta_right'], s['stream']['delta_n'])} delta emails "
               f"right. Source: {n.source(s)}.")  # fmt: skip
    else:
        ref = f"R1 ({code(name)}) {state}."
    return ["**Isolation** (plan 9.3). The base model is frozen all night: everything that is learned goes into a "
            "small add-on (the LoRA adapter) and onto the cards, never into the base model. Take the learning out "
            "and the system is back at day 0. The reference for day 0 is R1: the chosen adapter, with no learning "
            f"from corrections. {ref}", ""]  # fmt: skip


def main_run(n: Night) -> tuple[str, str, dict | None, str]:
    """The run parts 4 and 6 talk about: R4, or the first other learning run that has numbers."""
    first = None
    for role in ("r4", "r4file", "r2", "r3", "r5", "r1"):
        name, s, state = n.run(role)
        first = first or (role, name, s, state)
        if s:
            return role, name, s, state
    return first


def lost_at(funnel: dict | None, kind: str) -> str:
    """The stage of the funnel where this kind lost the most emails ("" when nothing was lost or no funnel)."""
    c = ((funnel or {}).get("by_kind") or {}).get(kind)
    if not c:
        return ""
    drops = [(c[a] - c[b], b) for a, b in zip(("n", *STAGES), STAGES, strict=False)]
    worst = max(drops, key=lambda d: d[0])
    return worst[1] if worst[0] > 0 else ""


def kind_source(kind: str, s: dict) -> str:
    """Where the run gets the rule of this kind from, by the run's own settings (its scores `s`, from fresh.json).
    When only the operator teaches in the 8 weeks ("stream_docs": false, PLAN_CENTRAL.md change 3), the closed
    port and the blocked customer come from the operator, not from the news and the memo. With the old notes
    ("history_notes": true) the ballast limit is on the house card from the start, in the operator's words of the
    old emails. A run without these settings gets KIND_SOURCE, as before."""
    if kind in ("closed_port", "blocked_customer") and s.get("stream_docs") is False:
        return "the operator"
    if kind == "ballast_habit" and s.get("history_notes"):
        return "the operator, in the old emails"
    return KIND_SOURCE[kind]


def part4(n: Night) -> list[str]:
    role, name, s, state = main_run(n)
    out = ["## 4. Per kind of rule: right, wrong, and what the model did on the wrong ones", ""]
    if not s:
        return [*out, f"No learning run has numbers. The main run R4 ({code(name)}) {state}.", ""]
    funnel = n.funnels.get(name)
    out += [f"Run {ROLES[role][0]} ({code(name)}, {state}).", "",
            "| Kind of rule | The model gets it from | Right | Wrong | On the wrong ones it | Most emails lost at |",
            "|---|---|---|---|---|---|"]  # fmt: skip
    for k in KINDS:
        c = (s.get("by_kind") or {}).get(k)
        if not c:
            continue
        w = ((s.get("wrong") or {}).get("delta") or {}).get(k) or {}
        did = ", ".join(f"{text} {times(w[key])}" for key, text in (("calculator_ship", "took the calculator's ship"),
                                                                   ("no_ship", "said no ship"),
                                                                   ("other_ship", "took another ship")) if w.get(key))  # fmt: skip
        stage = lost_at(funnel, k)
        lost = stage_text(funnel, stage)[0] if stage else ("-" if funnel else "no funnel file")
        out.append(f"| {KIND_WORDS[k]} | {kind_source(k, s)} | {frac(c['right'], c['n'])} | {c['n'] - c['right']} | "
                   f"{did or '-'} | {lost} |")  # fmt: skip
    st = s["stream"]
    safe = (s.get("wrong") or {}).get("safe") or {}
    out += ["", f"Safe emails broken: {frac(st['safe_broken'], st['safe_n'])} (said no ship: {safe.get('no_ship', 0)}, "
            f"took another ship: {safe.get('other_ship', 0)}). Source: {n.source(s)}.", ""]  # fmt: skip
    # what makes the delta hard: the funnel
    if funnel and "total" in funnel:
        t = funnel["total"]
        u, k = funnel.get("unneeded_notes_per_prompt") or {}, funnel.get("prompt_tokens_per_question") or {}
        out += ["**What makes the delta hard (the funnel).** Of " + f"{t['n']} delta emails: "
                + ", ".join(f"{STAGE_WORDS[x]} {t[x]}" for x in STAGES)
                + ". Each stage counts an email only when the stage before did. "
                + (f"In this run \"filed right\" means: {stage_text(funnel, 'filed_right')[0]}. "
                   if funnel.get("filed_right_means") in NO_NOTE_STAGE else "")
                + "Unneeded notes per prompt: mean "
                f"{u.get('mean')}, largest {u.get('max')} (n = {u.get('n')} questions). Prompt tokens per question: "
                f"mean {k.get('mean')}, largest {k.get('max')}. Source: {code(n.results / ('funnel_' + name + '.json'))}.", ""]  # fmt: skip
    else:
        out += [f"**What makes the delta hard (the funnel).** No funnel file for {code(name)}: "
                "scripts/fresh_funnel.py did not run for it.", ""]  # fmt: skip
    q = ((s.get("questions") or {}).get("stream") or {})
    if part_error(s, "questions"):
        out += [f"**How often the model was asked:** this part {part_error(s, 'questions')}.", ""]
    if q.get("emails"):
        per = q.get("per_question") or {}
        asked = "; ".join(f"{name_}: asked {c['asked']}, skipped {c['skipped']}" for name_, c in sorted(per.items()))
        out += [f"**How often the model was asked** (stream emails): {frac(q['emails_asked'], q['emails'], few=False)} "
                f"emails got at least one question. {asked}. Questions with a title-only card (a rule that lives only "
                f"in the weights): {q.get('title_only_questions')}. Source: `questions.jsonl` of the run.", ""]  # fmt: skip
    # the memory takes its own notes: filing
    lines = []
    for r in ("r4", "r4file"):
        r_name, r_s, r_state = n.run(r)
        if r_s and part_error(r_s, "filing_scores"):
            lines.append(f"{ROLES[r][0]} ({code(r_name)}): the filing part {part_error(r_s, 'filing_scores')}")
        elif r_s:
            f = r_s.get("filing_scores") or {}
            lines.append(f"{ROLES[r][0]} ({r_s.get('filing_label') or 'filing not on file'}): "
                         f"{frac(f.get('right'), f.get('n'))} rule sentences on the right card, "
                         f"{f.get('wrong_card')} on a wrong card, {f.get('not_filed')} on no card"
                         + (f" ({f['lines_left_out']} half-written line of `filing.jsonl` left out)"
                            if f.get("lines_left_out") else ""))  # fmt: skip
        else:
            lines.append(f"{ROLES[r][0]} ({code(r_name)}) {r_state}")
    out += ["**The memory takes its own notes (filing).** " + "; ".join(lines) + f". Source: {n.source()}.", ""]
    rep = s.get("repeats") or {}
    if part_error(s, "repeats"):
        out += [f"**The loop that practices the hard cases (repeat mistakes).** This part {part_error(s, 'repeats')}.", ""]
    else:
        out += [f"**The loop that practices the hard cases (repeat mistakes).** In {ROLES[role][0]} the operator had "
                f"to say a rule again {times(rep.get('n', 0))}; per week: {pairs(rep.get('by_week'), 'week ')}; per "
                f"kind: {pairs(rep.get('by_kind'))}. Source: `repeats.jsonl` of the run.", ""]  # fmt: skip
    return out


def gate_c_text(g: dict) -> str:
    x = g.get("numbers") or {}
    word = "passed" if g.get("passed") else "not passed"
    forced = f", forced {g['forced']} (dry run)" if g.get("forced") else ""
    return (f"{frac(x.get('delta_right'), x.get('delta_n'))} delta emails right, "
            f"{frac(x.get('safe_broken'), x.get('safe_n'))} safe emails broken, {word}{forced} "
            f"({code(g['file'])})")  # fmt: skip


def part5(n: Night) -> list[str]:
    out = ["## 5. Solution 1 against solution 2 on the test with given rules (gate C)", ""]
    c = [g for g in n.gates if str(g.get("gate")).upper() == "C"]
    s1 = [g for g in c if g.get("system") != "F-S2"]
    s2 = [g for g in c if g.get("system") == "F-S2"]
    want = (n.chosen or {}).get("gate_c_run")
    one = next((g for g in s1 if g["id"] == want), s1[-1] if s1 else None)
    out.append("- Solution 1 (two yes/no questions): " + (gate_c_text(one) if one else
               f"did not run: {n.why(n.prefix + 'fresh-gatec-ext1-1')}."))  # fmt: skip
    out.append("- Solution 2 (one prompt with all ships): " + (gate_c_text(s2[-1]) if s2 else
               f"did not run: {n.why(n.prefix + 'fresh-s2gatec-ext1-1')}."))  # fmt: skip
    bar, bar_from = gate_c_bar(n)
    out += ["", "Both read the same hand-written notes on the same 8 test weeks, with no learning. The bar: at "
            f"least {bar['delta_min']} delta emails right, at most {bar['safe_broken_max']} safe emails broken "
            f"(config key `fresh.gates.c`, from {bar_from}).", ""]  # fmt: skip
    return out


def gate_c_bar(n: Night) -> tuple[dict, str]:
    """The bar of gate C with the file it came from: scores.json (which read the config), else the config."""
    saved = (n.scores or {}).get("gate_c_bar")
    if isinstance(saved, dict):
        return {**fs.GATE_C_BAR, **saved}, f"{code(n.results / 'scores.json')}, read from {code(n.scores.get('bars_from'))}"
    return fs.gate_c_bar(), code(fs.DEFAULT_CONFIG)


def part6(n: Night) -> list[str]:
    out = ["## 6. What still fails, and the next step for each", ""]
    role, name, s, state = main_run(n)
    items = []
    if s:
        funnel = n.funnels.get(name)
        for k in KINDS:
            c = (s.get("by_kind") or {}).get(k)
            if not c or not c["n"] or c["right"] * 2 >= c["n"]:
                continue
            stage = lost_at(funnel, k)
            word, step = stage_text(funnel, stage) if stage else (
                "", "run scripts/fresh_funnel.py for this run to see where the emails are lost")  # fmt: skip
            items.append(f"- **{KIND_WORDS[k]}** in {ROLES[role][0]}: only {frac(c['right'], c['n'])} right"
                         + (f", most lost at \"{word}\"" if stage else "") + f". Next step: {step}.")  # fmt: skip
        w = s.get("works") or {}
        if w.get("safe_ok") is False:
            st = s["stream"]
            items.append(f"- **Safe emails** in {ROLES[role][0]}: {frac(st['safe_broken'], st['safe_n'])} broken, over "
                         f"the bar of {w['bar']['safe_broken_max']}. Next step: a higher \"sure enough\" line for a no, "
                         "and more practice cases where a note is on the table and the answer is still yes.")  # fmt: skip
        for name_, why in (s.get("errors") or {}).items():
            items.append(f"- **Part `{name_}` of {ROLES[role][0]} could not be scored**: {why}. The other numbers of "
                         "the run are not touched by this. Next step: look at the run's files, then run "
                         "scripts/fresh_scores.py again.")  # fmt: skip
        if state != "finished":
            items.append(f"- **{ROLES[role][0]} did not finish**: {state}. Next step: start the night script again, it "
                         "goes on from the done markers.")  # fmt: skip
    else:
        items.append(f"- **The main run R4 has no numbers**: {code(name)} {state}. Next step: fix that step first, "
                     "then start the night script again (it skips what is done).")  # fmt: skip
    failed_gates = [g for g in n.gates if g.get("passed") is False]
    for g in failed_gates[-3:]:
        weak = ", ".join(sorted(g.get("weak_shapes") or {})) or "none named"
        items.append(f"- **Gate {g.get('gate')} of round {g.get('round')} was not passed** ({code(g['file'])}). Weak "
                     f"shapes: {weak}. Next step: more practice cases of these shapes.")  # fmt: skip
    for step, r in n.status.items():
        word = (r["state"].split() or [""])[0]
        second = n.status.get(step + "b")
        if second and (second["state"].split() or [""])[0] in ("done", "retried"):
            continue  # the second try "<id>b" ran fine: nothing still fails here (part 7 keeps the line)
        if word in ("killed", "timeout", "failed"):
            items.append(f"- **Step {code(step)} {STATE_WORDS[word]}**: {r['number']}. Next step: look at "
                         f"{code(n.night / (step + '.out'))}; a restart gives timed-out and failed steps one new try.")  # fmt: skip
    if not items:
        items.append("- Nothing on file fails the bar. Next step: the same system on the check world, then the course check.")
    return [*out, *items, ""]


def part7(n: Night) -> list[str]:
    out = ["## 7. One line per try: what changed, what came out", ""]
    if n.chosen:
        out += [f"**Chosen for the learning runs** ({code(n.results / 'chosen.json')}): mode `{n.chosen.get('mode')}`, "
                f"round {n.chosen.get('round')}, why: {n.chosen.get('why')}. Adapter: {code(n.chosen.get('adapter'))}; "
                f"thresholds: {n.chosen.get('thresholds')}.", ""]  # fmt: skip
    else:
        out += [f"**Chosen for the learning runs:** {code(n.results / 'chosen.json')} is missing: {n.why('choose')}.", ""]
    practice = []
    # only the practice rounds of this kind of night: a leftover dry-fresh-practice-* is not a real round
    for path in sorted(n.runs_dir.glob(f"{n.prefix}fresh-practice*/done.json")) if n.runs_dir.is_dir() else []:
        d = fs.read_json(path)
        if d:
            sec = d.get("seconds")
            mins = f"{sec / 60:.0f} min training" if isinstance(sec, (int, float)) else "training time not on file"
            practice.append(f"- Practice {code(path.parent.name)}: round {d.get('round')}, {d.get('cases')} cases, "
                            f"{d.get('dropped_long', 0)} dropped as too long, {mins}"
                            + (f", went on from {code(d['resumed_from'])}" if d.get("resumed_from") else "") + ".")  # fmt: skip
    out += practice or ["- Practice: no practice round has a `done.json` "
                        f"({n.why(n.prefix + 'fresh-practice-ext1-1')})."]  # fmt: skip
    if n.gates:
        for g in n.gates:
            out.append(f"- Gate {g.get('gate')} round {g.get('round')} ({code(g['id'])}): {nl.gate_number(g)}.")
    else:
        out.append(f"- Gates: no gate result file under {code(n.results / 'gates')} "
                   f"({n.why(n.prefix + 'fresh-gateb-ext1-0')}).")  # fmt: skip
    gate_runs = []
    for name, s in n.runs.items():
        if (fs.role_of(name, n.dry) or ("",))[0].startswith(("gate", "s2gate")):
            gate_runs.append(name)  # a gate writes a run folder too; its number is the gate line above
            continue
        if not has_numbers(s):
            out.append(f"- Run {code(name)}: {s.get('state')}: {s.get('why', '')}.")
            continue
        st = s["stream"]
        sets = f"; changed settings: {', '.join(s['sets'])}" if s.get("sets") else ""
        bad = [t for t in s.get("training") or [] if t.get("error")]
        train = (f"; {len(s['training'])} weekly trainings" + (f", {len(bad)} failed" if bad else "")) if s.get("training") else ""
        out.append(f"- Run {code(name)} ({s.get('system')}, {s.get('filing_label') or 'no filing'}, {s['state']}): "
                   f"{frac(st['delta_right'], st['delta_n'])} delta right, {frac(st['safe_broken'], st['safe_n'])} "
                   f"safe broken{train}{sets}.")  # fmt: skip
    if gate_runs:
        out.append(f"- Gate runs ({', '.join(code(g) for g in gate_runs)}) are not listed as runs: their numbers are "
                   "the gate lines above.")  # fmt: skip
    if not n.runs:
        out.append(f"- Runs: none scored ({code(n.results / 'scores.json')} "
                   + ("has no run" if n.scores else "is missing") + ").")  # fmt: skip
    trouble = [r for r in n.status_rows if (r["state"].split() or [""])[0] in BAD_STATES
               and not r["state"].startswith("skipped (done)")]  # fmt: skip
    out += ["", "**Guard kills, time limits, crashes, skipped and cut steps** (from "
            f"{code(n.night / 'STATUS.md')}):", ""]  # fmt: skip
    if trouble:
        out += [f"- {code(r['step'])}: {r['state']}" + ("" if r["number"] in ("-", "") else f": {r['number']}")
                + f" ({r['minutes']} min)" for r in trouble]  # fmt: skip
    elif n.status_rows:
        out.append("- None: no step was killed, timed out, failed, skipped or cut.")
    else:
        out.append("- The status file is missing or empty, so nothing is known about kills and skipped steps.")
    return [*out, ""]


def part8(n: Night) -> list[str]:
    out = ["## 8. What ran and what did not", ""]
    if not n.status_rows:
        out += [f"**The status file {code(n.night / 'STATUS.md')} is missing or empty.** So the states below come "
                "only from the result files that are there.", ""]  # fmt: skip
    out += ["| Step | What it is | State | Minutes | Main number or reason |", "|---|---|---|---|---|"]
    listed = set()
    gate_ids = {g["id"] for g in n.gates}
    for step in nl.steps(n.prefix):
        name = step["name"]
        listed.add(name)
        out.append(step_row(n, name, step["what"], gate_ids))
    for name in n.status:  # steps the list does not know: a second try "<id>b", the projection
        if name not in listed:
            out.append(step_row(n, name, "extra step (a changed second try, or a helper step)", gate_ids))
    out.append("")
    cut = (n.plan or {}).get("cut") or []
    if n.plan:
        out.append(f"**Plan of the night** ({code(n.night / 'plan.json')}): " + (f"cut to fit the time: {', '.join(cut)}"
                   if cut else "nothing was cut") + f". {n.plan.get('note', '')}")  # fmt: skip
    else:
        out.append(f"**Plan of the night:** {code(n.night / 'plan.json')} is missing (no projection was made).")
    out.append("")
    if n.smoke:
        failed = n.smoke.get("failed")
        out.append("**The smoke step** is a short run on old emails (`history/dev`, with feedback) plus 6 exam emails "
                   "without feedback. No test-week email was spent on it. "
                   + (f"It failed: {failed}." if failed else
                      f"It measured {n.smoke.get('sec_per_question')} s per question, {n.smoke.get('sec_per_train_step')} "
                      f"s per training step and {n.smoke.get('sec_model_load')} s to load the model.")
                   + f" Source: {code(n.night / 'smoke.json')}.")  # fmt: skip
    else:
        out.append("**The smoke step** (a short run on old emails, `history/dev`): no `smoke.json` on file. A dry run "
                   "has no smoke step.")  # fmt: skip
    out.append("")
    left = (n.scores or {}).get("left_out") or []
    if left:
        out += ["**Left out of every score:** " + "; ".join(f"{code(x['run'])} ({x['why']})" for x in left) + ".", ""]
    if n.removed:
        names = ", ".join(n.removed.get("removed_system_names") or [])
        out += [f"**Not part of this night:** the code solution ({names}) was taken out of the branch, and the "
                f"baselines B4 and B5 are not run and not reported ({code(n.results / 'removed.json')}). The exam "
                "world stays sealed.", ""]  # fmt: skip
    else:
        out += ["**Not part of this night:** the code solution and the baselines B4 and B5 (not run, not reported). "
                "The exam world stays sealed.", ""]  # fmt: skip
    return out


def step_row(n: Night, name: str, what: str, gate_ids: set[str]) -> str:
    r = n.status.get(name)
    if r:
        word = (r["state"].split() or [""])[0]
        state = STATE_WORDS.get(word, word) + r["state"][len(word):]
        return f"| {code(name)} | {what} | {state} | {r['minutes']} | {r['number']} |"
    there = (name in gate_ids or has_numbers(n.runs.get(name)) or (n.runs_dir / name / "done.json").exists()
             or (name == "report") or (name == "choose" and n.chosen) or (name == "smoke" and n.smoke))  # fmt: skip
    if name == "report":
        return f"| {code(name)} | {what} | running now | - | this page |"
    if there:
        return f"| {code(name)} | {what} | ran (its result file is there, no status line) | - | - |"
    return f"| {code(name)} | {what} | did not run | - | {n.why(name)} |"


def report(results: Path, night: Path, runs: Path, dry: bool | None = None) -> str:
    """The whole page as text. Works with every input missing. `dry`: None reads FRESH_FAKE."""
    n = Night(results, night, runs, dry)
    dry = " This is a DRY RUN with a fake model: the numbers test the scripts, they say nothing about the model." if n.dry else ""
    out = [
        "# Fresh night: the morning report",
        "",
        f"Written {datetime.now():%d %b %Y %H:%M} by `scripts/fresh_report.py`. Results folder: {code(n.results)}. "
        f"Run folders: {code(n.runs_dir)}. Night folder: {code(n.night)}.{dry}",
        "",
        "Words: a **delta email** is an email where the calculator's ship is wrong; a **safe email** is one where it "
        "is right; **broken** means the model made a safe email wrong. Every number below is counted on the stream "
        "emails of the 8 test weeks unless it says otherwise. \"Did not run\" is never a zero.",
        "",
    ]
    if n.other_kind:
        kind, mine = ("real", "dry") if n.dry else ("dry (fake model)", "real")
        out += [f"**Not used:** {len(n.other_kind)} {kind} run or gate result in the result files "
                f"({', '.join(code(x) for x in n.other_kind[:6])}{', ...' if len(n.other_kind) > 6 else ''}). This is "
                f"the report of a {mine} night, and dry and real numbers are never mixed.", ""]  # fmt: skip
    if n.scores is not None and "dry" in n.scores and bool(n.scores["dry"]) != n.dry:
        out += [f"**{code(n.results / 'scores.json')} was written for a {'dry' if n.scores['dry'] else 'real'} night, "
                f"this report is for a {'dry' if n.dry else 'real'} night.** Run scripts/fresh_scores.py again in the "
                "same mode (FRESH_FAKE=1 or --dry for a dry night).", ""]  # fmt: skip
    if n.scores is None:
        out += [f"**{code(n.results / 'scores.json')} is missing: scripts/fresh_scores.py did not run or wrote nothing. "
                "So this page has no run numbers. It lists what ran and what did not.**", ""]  # fmt: skip
    for part in (part1, part2, part3, part4, part5, part6, part7, part8):
        try:
            out += part(n)
        except Exception as e:  # noqa: BLE001  one part that fails must not cost the page
            out += [f"## Part {part.__name__[4:]} could not be written", "",
                    f"`{type(e).__name__}: {e}`. The other parts are not touched by this.", ""]  # fmt: skip
    return "\n".join(out).rstrip() + "\n"


def night_dir() -> Path:
    return nl.night_dir()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="The morning report of the fresh night (no model).")
    ap.add_argument("--results", type=Path, default=None, help="default: env FRESH_RESULTS or results/fresh")
    ap.add_argument("--night-dir", type=Path, default=None, help="default: env FRESH_NIGHT_DIR or runs/fresh-night")
    ap.add_argument("--runs-dir", type=Path, default=None, help="default: env FRESH_RUNS or runs/")
    ap.add_argument("--dry", action="store_true", default=None,
                    help="the report of a dry night: only dry-fresh-* names (default: only when FRESH_FAKE=1)")
    args = ap.parse_args(argv)
    results = args.results or fs.results_dir()
    text = report(results, args.night_dir or night_dir(), args.runs_dir or runs_root(), args.dry)
    path = results / "REPORT.md"
    try:
        results.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(text)
        tmp.replace(path)
    except OSError as e:
        print(f"fresh_report: cannot write {path}: {e}", file=sys.stderr)
        return 1
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
