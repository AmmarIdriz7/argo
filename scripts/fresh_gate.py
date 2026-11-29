"""The three gates before the learning runs (plan 8, build design 1.9). Each gate writes a pass or fail file.

    PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/fresh_gate.py --gate A --round 1 \
        --adapter runs/fresh-practice-ext1-1/work/adapter --run-id fresh-gatea-ext1-1
    ... --gate B --round 1 --adapter ... --config configs/fresh_gateb.yaml --run-id fresh-gateb-ext1-1
    ... --gate C --round 1 --system F-GIVEN --adapter ... --thresholds-from fresh-gateb-ext1-1 --run-id fresh-gatec-ext1-1

* Gate A, the skill: new made-up cases the model never saw. It passes when the model says "no" to at least 9
  of 10 rule cases, says a wrong "no" to at most 3 of 100 allowed cases, and no shape is under 8 of 10.
  It also measures filing (on which card does an operator sentence belong?). That part is reported with its
  bar, but it never fails the gate (decision D30). The shapes of `fresh.practice.shapes_out` are not made
  here either (the fresh configs: the named-ship shape, decision of 28 Nov): practice never trains them.
* Gate B, old emails: the system with the given notes (F-GIVEN) plays history/dev, and every ship is asked.
  Then the two "sure enough" lines (one for question 1, one for question 2) are picked from the question log:
  the pair with the most delta emails right among the pairs that keep at least 97 of 100 safe emails right.
  When many values of a line give the same numbers, the middle one is taken (a margin on both sides). When
  every value does (the old emails say nothing about that line), the line stays at the config's value.
  A delta email is one where the calculator is wrong. The gate passes when that pair gets at least half of
  the delta emails right. The lines are written in any case: they are frozen for the runs that follow.
* Gate C, rules given: the system plays the 8 test weeks without change exams (tier "gate"). It passes when
  at least 59 delta emails are right and at most 6 safe emails are broken (the numbers of `fresh.gates.c`).

`--tier` (gates B and C only) plays another tier than the gate's own (B: "dev", C: "gate"). The smoke step uses
"tiny" (10 old emails with feedback, then 6 exam emails without): the same commands, on a few emails. Gate C on
"dev" or "tiny" counts the old emails (split "dev"), not the test weeks.

The flags win over chosen.json: the script always sets the adapter (`--adapter`, "none" = the untrained
model) and the thresholds (those of `--thresholds-from`, else the config's `fresh.thresholds`) as overrides.
With `--system F-S2`, `--adapter` is the solution-2 adapter; question 1 keeps the adapter of chosen.json.

Files: RESULTS/gates/<id>/result.json, then RESULTS/gates/<id>/done.json. Gates B and C also write the run
folder RUNS/<id>/. Exit 0 also when the gate fails (the night reads `passed`); exit 1 only on a crash.

A real gate loads the model: start it through scripts/guard.py. `--fake` (the dry run) loads no model. Only
with `--fake`, two env switches force the result: FRESH_FAKE_UNTRAINED=pass|fail (round 0, default fail) and
FRESH_FAKE_GATES (rounds 1 and up, default pass): a comma list with one entry per round, each "pass" or the
letter of the gate that fails in that round. The numbers are still computed; `forced` records the switch.
The solution-2 gate C (`--system F-S2`) is never forced: it is not part of the gate loop.
"""

from __future__ import annotations

import os
import sys

if __name__ == "__main__":  # scripts/queue.py would shadow the standard library's queue (as in scripts/run.py)
    sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
if "--fake" in sys.argv[1:]:  # first thing, before any import that could load a model
    os.environ["ARGO_FRESH_FAKE"] = "1"

import argparse  # noqa: E402
import json  # noqa: E402
import random  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
from collections.abc import Callable, Sequence  # noqa: E402
from datetime import UTC, date, datetime  # noqa: E402
from pathlib import Path  # noqa: E402

from argo.config import REPO, apply_sets, load_config, results_root, runs_root  # noqa: E402
from argo.fresh import practice  # noqa: E402
from argo.fresh.cards import HOUSE, NameIndex, card_key  # noqa: E402
from argo.fresh.cases import Case, read_cases  # noqa: E402
from argo.fresh.filing import file_by_model  # noqa: E402
from argo.fresh.questions import ScoreModel, Thresholds, answer, p_yes  # noqa: E402
from argo.schemas import NO_SHIP, Cargo, Email, Feedback, Request, ShipQuote  # noqa: E402

DEFAULT_CONFIG = REPO / "configs" / "fresh_look.yaml"
GATE_B_CONFIG = REPO / "configs" / "fresh_gateb.yaml"
FAKE_ENV = "ARGO_FRESH_FAKE"
OWN_TIER = {"B": "dev", "C": "gate"}  # the tier each gate plays when --tier is not given
COUNTED_SPLIT = {"dev": "dev", "tiny": "dev", "gate": "stream"}  # the split of the emails a gate counts
WEAK, VERY_WEAK = 2.0, 3.0  # the factor a weak shape gets in the next practice round (very weak: under half right)
# Gates B and C: the kind of rule that was missed -> the practice shapes that teach it.
KIND_SHAPES = {
    "closed_port": ("port_closed", "port_reopened"),
    "blocked_customer": ("customer_blocked",),
    "age_limit": ("age_limit",),
    "ballast_habit": ("distance_limit",),
    "maghreb_elbe": ("named_ship",),
    "parana_scrubber": ("scrubber",),
}


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def share(right: int, n: int) -> float:
    return round(right / n, 4) if n else 0.0


# ---------------------------------------------------------------------------- gate A: the skill


def gate_a(cases: Sequence[Case], ps: Sequence[float], th: Thresholds, bars: dict) -> dict:
    """Gate A from the cases and the model's P(yes) of each. Returns {"numbers", "passed", "weak_shapes"}.

    catch = share of the "no" cases the model answers "no"; false_no = share of the "yes" cases it answers
    "no"; by_shape = share right per shape. A shape with no case is not judged."""
    said = [answer(p, th.q1 if c.question == "q1" else th.q2) for c, p in zip(cases, ps, strict=True)]
    no = [s for c, s in zip(cases, said, strict=True) if c.answer == "no"]
    yes = [s for c, s in zip(cases, said, strict=True) if c.answer == "yes"]
    by_n: dict[str, list[int]] = {}
    for c, s in zip(cases, said, strict=True):
        cell = by_n.setdefault(c.shape, [0, 0])
        cell[0] += s == c.answer
        cell[1] += 1
    by_shape = {k: share(r, n) for k, (r, n) in sorted(by_n.items())}
    catch, false_no = share(no.count("no"), len(no)), share(yes.count("no"), len(yes))
    catch_min, false_max, shape_min = float(bars["catch"]), float(bars["false_no"]), float(bars["shape_min"])
    ok_catch, ok_false = catch >= catch_min, false_no <= false_max
    low = {k for k, v in by_shape.items() if v < shape_min}

    no_shapes = {c.shape for c in cases if c.answer == "no"}
    yes_shapes = {c.shape for c in cases if c.answer == "yes"}
    weak = set(low)
    if not ok_catch:  # the rule shapes that pull the catch share under its bar
        weak |= {k for k in no_shapes if by_shape[k] < catch_min} or no_shapes
    if not ok_false:  # the "still yes" shapes with too many wrong "no"
        weak |= {k for k in yes_shapes if by_shape[k] < 1 - false_max} or yes_shapes
    return {
        "numbers": {"catch": catch, "false_no": false_no, "by_shape": by_shape, "n": len(cases),
                    "no_n": len(no), "yes_n": len(yes), "by_shape_n": {k: n for k, (_, n) in sorted(by_n.items())}},
        "passed": bool(ok_catch and ok_false and not low),
        "weak_shapes": {k: (VERY_WEAK if by_shape.get(k, 1.0) < 0.5 else WEAK) for k in sorted(weak)},
    }  # fmt: skip


def unseen(cases: Sequence[Case], adapter: str | None) -> tuple[list[Case], int]:
    """The gate cases without those the adapter was trained on (the same prompt in the cases.jsonl of its
    practice run, <run>/work/adapter). Returns (cases, how many were dropped)."""
    if not adapter:
        return list(cases), 0
    p = Path(adapter)
    if not (p.name == "adapter" and p.parent.name == "work"):
        return list(cases), 0
    seen = {c.prompt for c in read_cases(p.parent.parent / "cases.jsonl")}
    kept = [c for c in cases if c.prompt not in seen]
    return kept, len(cases) - len(kept)


# The filing part: made-up corrections as real Request and Feedback objects, so the real filing code runs.
AT = datetime(2026, 6, 1, 8, tzinfo=UTC)
SHIP_RULE = ("{n}", "{s}", "scrubber", "{d}")  # a rule about ships: the operator also says which ship to take


def _quote(i: int, name: str) -> ShipQuote:
    """A table row with a made-up ship. The money fields are zero: the filing prompt never shows them."""
    return ShipQuote(label="ABCDEFGH"[i], vessel_id=f"ZZ-{i + 1:02d}", name=name, nickname="", size_class="supra",
                     build_year=2012, scrubber=False, open_port="ZZAAA", open_at=AT, ballast_nm=1000.0,
                     arrival_load=AT, margin_days=1.0, intake_t=1, voyage_days=1.0, completion=AT,
                     break_even_usd_t=0.0, money=0.0)  # fmt: skip


def filing_trials(n: int, seed: int, shapes_out: Sequence[str] = ()) -> list[dict]:
    """n made-up corrections that carry one rule: {"request", "feedback", "proposed", "right", "kind"}.
    `right` is the card the sentence belongs on. Half are in the operator's plain style, half with the key.
    No sentence of a shape in `shapes_out` (practice.file_rules)."""
    rng = random.Random(seed + 5700)
    names = practice.NAMES
    rules = practice.file_rules(shapes_out)
    out = []
    for i in range(n):
        customer = rng.choice(names["customers"])
        load, discharge = rng.sample(range(len(names["ports"])), 2)
        codes = [names["locodes"][load], names["locodes"][discharge]]
        port_names = {codes[0]: names["ports"][load], codes[1]: names["ports"][discharge]}
        ships = rng.sample(names["ships"], 3)
        closed = rng.choice(codes)
        kind, with_key, plain = rng.choice(rules)
        fill = {"c": customer, "p": port_names[closed], "s": ships[0], "n": rng.choice(practice.YEAR_LIMITS),
                "d": f"{rng.choice(practice.NM_LIMITS):,}"}  # fmt: skip
        message = (plain if rng.random() < 0.5 else with_key).format(**fill)
        takes_ship = any(mark in plain for mark in SHIP_RULE)
        if takes_ship:
            message += f" Take {ships[1]}."
        cargo = Cargo(commodity=rng.choice(names["commodities"]), quantity_t=30000, load_port=codes[0],
                      discharge_ports=[codes[1]], laycan_start=date(2026, 6, 10), laycan_end=date(2026, 6, 15))
        request = Request(request_id=f"GA-{seed}-{i:04d}", received_at=AT, week=None,
                          email=Email(sender="made-up", subject="made-up", body=""), customer=customer, cargo=cargo,
                          port_names=port_names, table=[_quote(j, s) for j, s in enumerate(ships)],
                          automatic=False)  # fmt: skip
        right = {"customer": card_key("customer", customer), "port": card_key("port", closed), "house": HOUSE}[kind]
        out.append({
            "request": request, "proposed": "ZZ-01", "right": right, "kind": kind,
            "feedback": Feedback(request_id=request.request_id, accepted=False,
                                 correct="ZZ-02" if takes_ship else NO_SHIP, message=message),
        })  # fmt: skip
    return out


def filing_part(model: ScoreModel, trials: Sequence[dict], file_min: float, bar: float) -> dict:
    """The share of made-up corrections that the model files on the right card (and on no other card)."""
    by_kind: dict[str, dict[str, int]] = {}
    right = 0
    for t in trials:
        index = NameIndex()
        index.add_request(t["request"])
        filings = file_by_model(model, t["request"], t["feedback"], t["proposed"], index, file_min)
        ok = [f.card for f in filings if f.card] == [t["right"]]
        cell = by_kind.setdefault(t["kind"], {"n": 0, "right": 0})
        cell["n"] += 1
        cell["right"] += ok
        right += ok
    n = len(trials)
    return {"n": n, "right": right, "bar": bar, "bar_met": bool(n and right / n >= bar), "by_kind": by_kind}


# ---------------------------------------------------------------------------- gate B: pick the two lines


def read_questions(path: Path) -> dict[str, dict]:
    """questions.jsonl -> request id -> {"q1": line or None, "q2": [lines in table order]}.
    When an email was asked twice, the last time counts."""
    out: dict[str, dict] = {}
    calls: dict[str, int] = {}
    for text in Path(path).read_text().splitlines():
        if not text.strip():
            continue
        line = json.loads(text)
        rid = line["request_id"]
        if calls.get(rid) != line.get("call"):  # a new decide call for this email: start again
            calls[rid] = line.get("call")
            out[rid] = {"q1": None, "q2": []}
        if line["q"] == "q1":
            out[rid]["q1"] = line
        elif line["q"] == "q2":
            out[rid]["q2"].append(line)
    return out


def _says(line: dict | None, threshold: float) -> str:
    """The answer of one logged question at a threshold. A question that was not asked is a "yes"."""
    if line is None or not line.get("asked") or line.get("p_yes") is None:
        return "yes"
    return answer(float(line["p_yes"]), threshold)


def replay_choice(q: dict, q1: float, q2: float) -> str:
    """What the system would have answered for one email with these two thresholds, from its logged P(yes):
    question 1 "no" -> no ship; else the first ship (table order) with a "yes"; no such ship -> no ship."""
    if _says(q.get("q1"), q1) == "no":
        return NO_SHIP
    for line in q.get("q2", []):
        if _says(line, q2) == "yes":
            return line["vessel_id"]
    return NO_SHIP


def replay_rows(rows: Sequence[dict], questions: dict[str, dict], q1: float, q2: float) -> list[dict]:
    """The decision rows with the choice replayed. Emails the system was not asked (no ship can do the job)
    keep their answer."""
    out = []
    for r in rows:
        if r.get("automatic") or r["request_id"] not in questions:
            out.append(r)
        else:
            out.append({**r, "choice": replay_choice(questions[r["request_id"]], q1, q2)})
    return out


def tied_run(grid: Sequence[float], same: Sequence[float], at: float) -> list[float]:
    """The grid values around `at` that are all in `same`, without a gap (sorted)."""
    values = sorted(set(grid))
    lo = hi = values.index(at)
    while lo > 0 and values[lo - 1] in same:
        lo -= 1
    while hi < len(values) - 1 and values[hi + 1] in same:
        hi += 1
    return values[lo : hi + 1]


def settle_line(grid: Sequence[float], same: Sequence[float], edge: float, default: float | None) -> tuple[float, str]:
    """One line after the tie: (value, how it was found).

    * "config": every grid value gives the same numbers, so the old emails did not decide this line. It stays
      at the config's value (`default`), not at the top of the grid.
    * "middle": some values tie. The middle of the tied values around the picked one (the lower of two middle
      values), so the line is not at the edge of what the old emails allow.
    * "emails": only one value gives these numbers."""
    if default is not None and len(set(grid)) > 1 and set(same) == set(grid):
        return float(default), "config"
    run = tied_run(grid, same, edge)
    return run[(len(run) - 1) // 2], "middle" if len(run) > 1 else "emails"


def pick_thresholds(rows: Sequence[dict], questions: dict[str, dict], grid: Sequence[float],
                    score: Callable[[list[dict]], dict], safe_min: float, delta_min: float,
                    default: dict | None = None) -> dict:  # fmt: skip
    """Try every pair of the grid and pick one. `score` is fresh_eval.counted for the world (a test passes
    its own). Safe emails are counted without the automatic ones (no system is asked there).

    The pick: among the pairs with safe share >= safe_min, the most delta emails right. No pair over the safe
    bar: the pair with the highest safe share (then most delta right), and the gate is not passed.

    Ties (changed on 28 Nov, the design said "ties go to the higher thresholds"): the highest tied pair is
    only the starting point ("edge_pair"). Each line is then settled by `settle_line`: a line the old emails
    did not decide stays at `default` (the config's fresh.thresholds), a line with several tied values takes
    the middle one. The reason: the highest value is the last one that still works on the old emails, and a
    line at 0.98 that no old email asked for loses every test email where the model is less sure than that.
    The settled pair is used only when it gives the same numbers as the edge pair; else one line or both go
    back to the edge. Returns {"numbers", "passed", "thresholds", "counted"}."""
    tried = []
    for q1 in grid:
        for q2 in grid:
            c = score(replay_rows(rows, questions, q1, q2))
            safe_n = c["safe_n"] - c.get("automatic", 0)
            tried.append({"q1": q1, "q2": q2, "safe_n": safe_n, "safe_right": safe_n - c["safe_broken"],
                          "delta_n": c["delta_n"], "delta_right": c["delta_right"], "counted": c})  # fmt: skip
    if not tried:
        raise ValueError("fresh.gates.b.grid is empty: no thresholds to try")
    for t in tried:
        t["safe_ok"] = share(t["safe_right"], t["safe_n"]) >= safe_min if t["safe_n"] else True
    ok = [t for t in tried if t["safe_ok"]]
    if ok:
        best = max(ok, key=lambda t: (t["delta_right"], t["q1"] + t["q2"], t["q1"]))
    else:
        best = max(tried, key=lambda t: (share(t["safe_right"], t["safe_n"]), t["delta_right"], t["q1"] + t["q2"], t["q1"]))
    delta_share = share(best["delta_right"], best["delta_n"])

    def same(t: dict) -> bool:
        return (t["safe_right"], t["delta_right"]) == (best["safe_right"], best["delta_right"])

    q1_same = sorted({t["q1"] for t in tried if t["q2"] == best["q2"] and same(t)})
    q2_same = sorted({t["q2"] for t in tried if t["q1"] == best["q1"] and same(t)})
    default = default or {}
    q1, q1_by = settle_line(grid, q1_same, best["q1"], default.get("q1"))
    q2, q2_by = settle_line(grid, q2_same, best["q2"], default.get("q2"))
    want1, want2, counted_at = q1, q2, best["counted"]
    # The settled pair must give the same numbers as the edge pair. Try both lines settled, then one, then none.
    for c1, c2 in ((q1, q2), (q1, best["q2"]), (best["q1"], q2), (best["q1"], best["q2"])):
        if (c1, c2) == (best["q1"], best["q2"]):
            q1, q2 = c1, c2
            break
        c = score(replay_rows(rows, questions, c1, c2))
        safe_n = c["safe_n"] - c.get("automatic", 0)
        if (safe_n - c["safe_broken"], c["delta_right"]) == (best["safe_right"], best["delta_right"]):
            q1, q2, counted_at = c1, c2, c
            break
    q1_by = q1_by if q1 == want1 else "edge"  # the settled value changed the numbers: the edge value stays
    q2_by = q2_by if q2 == want2 else "edge"

    numbers = {
        "safe_right": best["safe_right"], "safe_n": best["safe_n"], "delta_right": best["delta_right"],
        "delta_n": best["delta_n"], "pairs_tried": len(tried), "pairs_safe": len(ok),
        "safe_share": share(best["safe_right"], best["safe_n"]), "delta_share": delta_share,
        "by_kind": best["counted"].get("by_kind", {}),
        # The values of one line that give the same numbers as the edge pair (the other line as in the edge
        # pair). When this is the whole grid, the old emails did not decide that line.
        "q1_same": q1_same, "q2_same": q2_same,
        # The highest tied pair, and how each line of the final pair was found: "emails" (one value only),
        # "middle" (the middle of the tied values), "config" (not decided by the emails: the config's value),
        # "edge" (the settled value changed the numbers, so the highest tied value stayed).
        "edge_pair": {"q1": best["q1"], "q2": best["q2"]}, "q1_by": q1_by, "q2_by": q2_by,
        "pairs": [{k: v for k, v in t.items() if k != "counted"} for t in tried],
    }  # fmt: skip
    return {"numbers": numbers, "passed": bool(ok and best["delta_n"] and delta_share >= delta_min),
            "thresholds": {"q1": q1, "q2": q2}, "counted": counted_at}  # fmt: skip


# ---------------------------------------------------------------------------- gate C and the weak shapes


def weak_from_kinds(by_kind: dict, need_share: float, safe_bad: bool) -> dict[str, float]:
    """Practice shapes for the next round: the shapes of every kind of rule whose share right is under
    `need_share`, and the "still yes" shapes when too many safe emails were broken."""
    weak: dict[str, float] = {}
    for kind, cell in by_kind.items():
        n, right = cell.get("n", 0), cell.get("right", 0)
        if n and right / n < need_share:
            for shape in KIND_SHAPES.get(kind, ()):
                weak[shape] = VERY_WEAK if right / n < need_share / 2 else WEAK
    if safe_bad:
        weak |= {shape: WEAK for shape in practice.YES_SHAPES}
    return dict(sorted(weak.items()))


def gate_c(counted: dict, bars: dict) -> dict:
    """Gate C from the counted stream numbers: enough delta emails right, few safe emails broken."""
    delta_min, broken_max = int(bars["delta_min"]), int(bars["safe_broken_max"])
    ok_delta, ok_safe = counted["delta_right"] >= delta_min, counted["safe_broken"] <= broken_max
    need = delta_min / counted["delta_n"] if counted["delta_n"] else 1.0
    return {
        "numbers": {"delta_right": counted["delta_right"], "delta_n": counted["delta_n"],
                    "safe_broken": counted["safe_broken"], "safe_n": counted["safe_n"],
                    "by_kind": counted.get("by_kind", {}), "n": counted.get("n"),
                    "carbon_left_out": counted.get("carbon_left_out"),
                    "named_ship_left_out": counted.get("named_ship_left_out"), "automatic": counted.get("automatic")},
        "passed": bool(ok_delta and ok_safe),
        "weak_shapes": weak_from_kinds(counted.get("by_kind", {}), need, not ok_safe),
    }  # fmt: skip


# ---------------------------------------------------------------------------- the dry-run switches


def forced(gate: str, round_: int, env: dict | None = None) -> str | None:
    """Only in a dry run: "pass" or "fail" when an env switch forces this gate's result.
    Round 0: FRESH_FAKE_UNTRAINED (default fail). Round r >= 1: entry r of FRESH_FAKE_GATES (default pass; a
    round past the end of the list uses the last entry): "pass", or the letter of the one gate that fails.
    A value that is none of these counts as before (round 0: fail, later rounds: pass), with a warning."""
    env = os.environ if env is None else env
    if round_ <= 0:
        value = str(env.get("FRESH_FAKE_UNTRAINED") or "fail").strip().lower()
        if value not in ("pass", "fail"):
            print(f"fresh_gate: FRESH_FAKE_UNTRAINED={value!r} is not pass or fail, it counts as fail", file=sys.stderr)
        return "pass" if value == "pass" else "fail"
    entries = [e.strip().lower() for e in str(env.get("FRESH_FAKE_GATES") or "pass").split(",") if e.strip()] or ["pass"]
    for e in entries:
        if e not in ("pass", "a", "b", "c"):
            print(f"fresh_gate: FRESH_FAKE_GATES entry {e!r} is not pass, a, b or c, it counts as pass", file=sys.stderr)
    entry = entries[min(round_, len(entries)) - 1]
    return "fail" if entry == gate.lower() else "pass"


# ---------------------------------------------------------------------------- the config a gate runs with


def thresholds_of(gate_b_id: str | None, cfg: dict) -> tuple[dict, str]:
    """The thresholds for this gate and where they came from: the result of the named gate B, else the
    config's fresh.thresholds (also when that gate B left no result: the night goes on)."""
    base = dict((cfg.get("fresh") or {}).get("thresholds") or {})
    config_th = {"q1": float(base.get("q1", 0.5)), "q2": float(base.get("q2", 0.5))}
    if not gate_b_id:
        return config_th, "config"
    try:
        th = json.loads((results_root() / "gates" / gate_b_id / "result.json").read_text())["thresholds"]
        return {"q1": float(th["q1"]), "q2": float(th["q2"])}, f"gate B {gate_b_id}"
    except (OSError, ValueError, KeyError, TypeError) as err:
        print(f"fresh_gate: no thresholds in the result of {gate_b_id} ({err!r}), using the config's", file=sys.stderr)
        return config_th, f"config (no result of {gate_b_id})"


def gate_config(cfg: dict, gate: str, system: str, adapter: str | None, thresholds: dict) -> dict:
    """The config with the flags set as overrides, so that chosen.json cannot change a gate."""
    out = json.loads(json.dumps(cfg))
    fresh = out.setdefault("fresh", {})
    fresh["thresholds_override"] = dict(thresholds)
    if system == "F-S2":  # the flag is the solution-2 adapter; question 1 keeps the adapter of chosen.json
        fresh.setdefault("solution2", {})
        fresh["solution2"] = {**(fresh["solution2"] or {}), "adapter": adapter}
    else:
        fresh["adapter_override"] = adapter or "none"
    if gate == "B":  # the replay needs P(yes) of every ship
        fresh["ask_all_ships"] = True
    out["_sets"] = [*(cfg.get("_sets") or []), f"gate {gate}: adapter={adapter or 'none'}",
                    f"gate {gate}: thresholds={json.dumps(thresholds)}"]  # fmt: skip
    return out


def play_gate(cfg: dict, cfg_path: str, system_name: str, tier: str, run_id: str) -> tuple[Path, object]:
    """Play one tier into RUNS/<run id>/, the same way scripts/run.py does. Returns (run folder, course)."""
    from argo.eval.harness import now_iso as harness_now
    from argo.eval.harness import play, quick_scores
    from argo.eval.systems import make_system
    from argo.sim.course import Course
    from argo.sim.operator import OperatorDoor

    t0 = time.time()
    course = Course.from_config(cfg)
    operator = OperatorDoor.for_course(course, explain=(cfg.get("operator") or {}).get("explain", False))
    system = make_system(system_name, course, cfg)
    run_dir = runs_root() / run_id
    play(system, course, operator, run_dir, tier, run_id, model=getattr(system, "model_desc", None),
         cfg_path=cfg_path, cfg=cfg)  # fmt: skip
    close = getattr(system, "close_model", None)
    if callable(close):
        close()
    done = {"run_id": run_id, "finished": harness_now(), "seconds": round(time.time() - t0, 1),
            "quick_top1": quick_scores(run_dir, course), "scores": "a gate run: see the gate's result.json"}  # fmt: skip
    (run_dir / "done.json").write_text(json.dumps(done, indent=1))
    return run_dir, course


def decision_rows(run_dir: Path, split: str) -> list[dict]:
    rows = [json.loads(line) for line in (run_dir / "log.jsonl").read_text().splitlines() if line.strip()]
    return [r for r in rows if r.get("kind") == "decision" and r.get("split") == split]


# ---------------------------------------------------------------------------- the three gates


def run_a(cfg: dict, a) -> dict:
    from argo.fresh.questions import make_score_model
    from argo.fresh.system import fresh_config

    fc = fresh_config(cfg)
    bars = cfg["fresh"]["gates"]["a"]
    seed = int((cfg.get("seeds") or {}).get("global", 0)) + int(bars.get("seed_offset", 1000)) + a.round_
    out_shapes = tuple((cfg["fresh"].get("practice") or {}).get("shapes_out") or ())  # as in the practice rounds
    cases, seen = unseen(practice.make_cases(int(bars["cases"]), seed, shapes_out=out_shapes), fc.adapter)
    model = make_score_model(fc, fc.adapter)
    try:
        ps = [p_yes(model, c.prompt) for c in cases]
        out = gate_a(cases, ps, fc.thresholds, bars)
        out["numbers"]["seen_dropped"] = seen
        trials = filing_trials(int(bars.get("filing_cases", 0)), seed, out_shapes)
        out["filing"] = filing_part(model, trials, fc.filing_min, float(bars.get("filing_min", 0.9)))
    finally:
        model.close()
    folder = results_root() / "gates" / a.run_id
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "cases.jsonl").open("w") as f:  # every case with the model's P(yes), for a look in the morning
        for c, p in zip(cases, ps, strict=True):
            f.write(json.dumps({"case_id": c.case_id, "question": c.question, "shape": c.shape, "answer": c.answer,
                                "p_yes": round(p, 6)}) + "\n")  # fmt: skip
    return out


def run_b(cfg: dict, a) -> dict:
    from argo.eval.fresh_eval import counted

    bars = cfg["fresh"]["gates"]["b"]
    run_dir, course = play_gate(cfg, a.config, "F-GIVEN", a.tier, a.run_id)
    rows = decision_rows(run_dir, COUNTED_SPLIT[a.tier])
    questions = read_questions(run_dir / "questions.jsonl")
    out = pick_thresholds(rows, questions, [float(x) for x in bars["grid"]], lambda rs: counted(rs, course),
                          float(bars["safe_min"]), float(bars["delta_min"]),
                          default=thresholds_of(None, cfg)[0])  # fmt: skip
    c = out.pop("counted")
    safe_bad = out["numbers"]["safe_share"] < float(bars["safe_min"])
    out["weak_shapes"] = weak_from_kinds(c.get("by_kind", {}), float(bars["delta_min"]), safe_bad)
    out["numbers"] |= {"automatic": c.get("automatic"), "carbon_left_out": c.get("carbon_left_out"),
                       "named_ship_left_out": c.get("named_ship_left_out")}  # fmt: skip
    return out


def run_c(cfg: dict, a) -> dict:
    from argo.eval.fresh_eval import counted

    run_dir, course = play_gate(cfg, a.config, a.system, a.tier, a.run_id)
    return gate_c(counted(decision_rows(run_dir, COUNTED_SPLIT[a.tier]), course), cfg["fresh"]["gates"]["c"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gate", required=True, type=str.upper, choices=("A", "B", "C"))
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--round", type=int, required=True, dest="round_")
    ap.add_argument("--system", default="F-GIVEN", choices=("F-GIVEN", "F-S2"), help="gate C only")
    ap.add_argument("--adapter", default="none", help='an adapter folder, or "none" for the untrained model')
    ap.add_argument("--thresholds-from", default=None, metavar="GATE_B_ID")
    ap.add_argument("--tier", default=None, choices=sorted(COUNTED_SPLIT),
                    help='gates B and C: the tier to play (default: B "dev", C "gate"; the smoke step: "tiny")')
    ap.add_argument("--config", default=None, help="default: configs/fresh_look.yaml (gate B: fresh_gateb.yaml)")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", dest="sets")
    ap.add_argument("--fake", action="store_true", help="dry run: no model")
    a = ap.parse_args(argv)
    if a.fake:
        os.environ[FAKE_ENV] = "1"
    fake = bool(a.fake)  # the two env switches below are read ONLY with --fake
    a.config = a.config or str(GATE_B_CONFIG if a.gate == "B" else DEFAULT_CONFIG)
    if a.gate != "C":
        a.system = "F-GIVEN"
    a.tier = None if a.gate == "A" else (a.tier or OWN_TIER[a.gate])
    adapter = None if str(a.adapter).strip().lower() in ("", "none", "null") else a.adapter

    try:
        t0 = time.time()
        cfg = apply_sets(load_config(a.config), a.sets)
        cfg["_sets"] = list(a.sets)
        thresholds, th_from = thresholds_of(a.thresholds_from, cfg)
        cfg = gate_config(cfg, a.gate, a.system, adapter, thresholds)
        out = {"A": run_a, "B": run_b, "C": run_c}[a.gate](cfg, a)

        # The solution-2 gate C is not part of the gate loop: the round switches never force it.
        force = forced(a.gate, a.round_) if fake and a.system != "F-S2" else None
        result = {
            "gate": a.gate, "run_id": a.run_id, "round": a.round_,
            "passed": out["passed"] if force is None else force == "pass", "forced": force,
            "numbers": out["numbers"], "weak_shapes": out.get("weak_shapes", {}),
            "adapter": adapter, "system": a.system, "tier": a.tier, "at": now_iso(),
            "passed_by_numbers": out["passed"], "thresholds_used": thresholds, "thresholds_from": th_from,
            "config": str(a.config), "sets": list(a.sets), "fake": fake, "seconds": round(time.time() - t0, 1),
        }  # fmt: skip
        if a.gate == "B":
            result["thresholds"] = out["thresholds"]  # the two lines, frozen for what follows
        if a.gate == "A":
            result["filing"] = out["filing"]
        folder = results_root() / "gates" / a.run_id
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "result.json").write_text(json.dumps(result, indent=1) + "\n")
        (folder / "done.json").write_text(json.dumps({"run_id": a.run_id, "gate": a.gate, "passed": result["passed"],
                                                      "finished": now_iso()}, indent=1) + "\n")  # fmt: skip
        print(json.dumps({k: v for k, v in result.items() if k != "numbers"}))
        return 0
    except Exception:  # noqa: BLE001 - a crash: exit 1, no done.json (the night tries the step once more)
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
