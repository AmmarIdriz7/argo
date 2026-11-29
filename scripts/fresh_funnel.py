"""The funnel of one fresh run: where a delta email is lost on its way to a right answer. No model.

    PYTHONPATH=src .venv/bin/python scripts/fresh_funnel.py --run fresh-r4-ext1-1

Writes RESULTS/funnel_<run id>.md and RESULTS/funnel_<run id>.json (build design 1.10). In the talk this is
"what makes the delta hard": memory has three steps (file, find, apply), and the funnel says at which step an
email was lost.

For every counted delta email of the stream (91 in the look world: the emails of EU carbon and the named-ship rule
are left out, fresh_eval.rule_is_out), by kind of rule, five stages. A stage counts an email only when the stage
before counted it, so the numbers go down and the gap says where the loss is:

    could know    the rule is in a document or the news, or the operator has already given it on an earlier
                  email, or a note with it is on the card (a hand-written note in the test with given rules).
                  A run where only the operator teaches (fresh.json "stream_docs": false, PLAN_CENTRAL.md change
                  3) is given no news or memo of the 8 weeks: there only the handbook counts as "written"
    filed right   a note that carries the rule is on the right card, or that card carries a trained-card mark
    found         that note or mark was on the table (in a prompt) for this email
    asked         the question that the rule decides was asked with it on the table: "May we take this request?"
                  for a closed port and a blocked customer; "Is this ship allowed?" for the calculator's ship
                  for the other kinds (solution 2: the one ship-list question)
    right         the final answer is right

`right_any` is every right answer of the kind, also the ones that did not come through the funnel.

"A note carries the rule" is measured, not guessed. A note on the right card carries the rule of an email when
    - it says the rule in the operator's own fixed words for this kind (fresh_eval.sentence_kind; a named-ship
      sentence must name the calculator's ship), or
    - plain keyword code that reads only this note, with the title of its card, would no longer take the
      calculator's ship (argo.eval.funnel.code_answer). This is for documents, news and hand-written notes.
That keyword code is only the ruler here. It answers no email.

A system that keeps no operator note on the cards (R3 and R5 train every week instead; R1 uses no correction at
all) cannot have such an email "filed right" before the week's training has put a mark on the card. For these
runs the stage is worded "not trained yet" (or "no correction kept"), not as a filing mistake: `keeps_notes`,
`weekly_training` and `filed_right_means` in the json say which case it is.

Plus two numbers of the run, over the asked questions of the counted stream emails (the emails of EU carbon and
the named-ship rule left out, as everywhere):
    unneeded notes per prompt   notes on the table that do not carry the rule that decides the email (on a safe
                                email every note is unneeded), mean and largest
    prompt tokens per question  mean and largest, from "tokens" in the question log

This script is on the eval side (it reads the hidden labels). A missing run is written as "did not run". Exit
code 0, unless the output folder cannot be written.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))  # so the script also runs without PYTHONPATH=src
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import fresh_scores as fs  # noqa: E402

if __name__ == "__main__":  # scripts/queue.py would shadow the standard library's queue (as in scripts/run.py)
    sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != str(SCRIPTS)]

from argo.config import runs_root  # noqa: E402
from argo.context.notebook import Entry  # noqa: E402
from argo.eval import fresh_eval as fe  # noqa: E402
from argo.eval import metrics  # noqa: E402
from argo.eval.funnel import READERS, WRITTEN, code_answer  # noqa: E402
from argo.fresh.cards import rule_sentences  # noqa: E402

STAGES = ("could_know", "filed_right", "found", "asked", "right")
STAGE_WORDS = {"could_know": "could know", "filed_right": "filed right", "found": "found", "asked": "asked",
               "right": "right"}  # fmt: skip
Q1_KINDS = ("closed_port", "blocked_customer")  # the rule decides question 1; the other kinds decide question 2
NO_NOTES = {"F-R1": (False, False), "F-R3": (False, True), "F-R5": (False, True)}  # (keeps notes, weekly training)
FILED_MEANS = {
    "filing": "a note with the rule is on the right card (or the card was trained: it has a mark)",
    "not_trained_yet": "this system keeps no operator note by design; the rule waits for the week's training, which "
                       "puts a mark on the card. An email lost here came before that training: it was not trained "
                       "yet, it is no filing mistake",  # fmt: skip
    "no_correction_kept": "this system keeps no correction at all by design (no note, no training), so every "
                          "operator rule is lost here. It is no filing mistake",  # fmt: skip
}


def memory_of(info: dict, system: str | None) -> tuple[bool, bool]:
    """(keeps operator notes on the cards, trains every week), from the switches in fresh.json. Without that
    file: from the system name."""
    sw = info.get("switches")
    if isinstance(sw, dict) and "corrections_on_cards" in sw:
        return bool(sw["corrections_on_cards"]), bool(sw.get("weekly_train"))
    return NO_NOTES.get(system or "", (True, False))


def written_kinds(info: dict) -> set[str]:
    """The kinds of rule that a public text gives the run (argo.eval.funnel.WRITTEN). When only the operator
    teaches (fresh.json "stream_docs": false), the news and memos of the 8 weeks never reach the cards: only the
    handbook, filed before the weeks, is left. A run without the key filed every text."""
    if info.get("stream_docs", True):
        return set(WRITTEN)
    return {kind for kind, where in WRITTEN.items() if where == "handbook"}


def filed_case(keeps_notes: bool, weekly_training: bool) -> str:
    if keeps_notes:
        return "filing"
    return "not_trained_yet" if weekly_training else "no_correction_kept"


def when(text: str | None) -> datetime | None:
    return datetime.fromisoformat(text) if text else None


class Book:
    """The cards of a run at one moment, rebuilt from the "notebook" lines of log.jsonl (add, retire, mark)."""

    def __init__(self) -> None:
        self.notes: dict[str, dict] = {}  # note id -> note
        self.marks: dict[str, datetime] = {}  # card -> start

    def apply(self, row: dict) -> None:
        entry = row.get("entry") or {}
        op = row.get("op")
        if op == "mark":
            start = when(entry.get("start"))
            if entry.get("card") and start and start <= self.marks.get(entry["card"], start):
                self.marks[entry["card"]] = start
        elif op == "add" and entry.get("note_id"):
            self.notes[entry["note_id"]] = entry
        elif op == "retire":
            self.notes.pop(entry.get("note_id"), None)

    def visible(self, card: str, at: datetime) -> list[dict]:
        out = []
        for n in self.notes.values():
            start, until = when(n.get("start")), when(n.get("until"))
            if n.get("card") == card and start and start <= at and (until is None or at < until):
                out.append(n)
        return out

    def marked(self, card: str, at: datetime) -> bool:
        return card in self.marks and self.marks[card] <= at


def card_title(card: str, request) -> str:
    """The name in the title of a card, as the model sees it above the notes ("" for the house card)."""
    kind, _, ident = card.partition(":")
    if kind == "customer":
        return request.customer
    if kind == "port":
        return request.port_names.get(ident, ident)
    return ""


def carries(note_text: str, card: str, request, kind: str) -> bool:
    """Does this one note (on the right card of the email) carry the rule of kind `kind` for this email?
    Yes when it is the operator's sentence for this kind, or when plain code that reads only this note with the
    title of its card would no longer take the calculator's ship (the first ship of the table)."""
    first = request.table[0] if request.table else None
    if fe.sentence_kind(note_text) == kind and (kind != "maghreb_elbe" or (first and first.name in note_text)):
        return True
    if first is None:
        return False
    title = card_title(card, request)
    text = f"{title}: {note_text}" if title else note_text
    entry = Entry(id="note", type="rule", text=text, source="card", created=request.received_at)
    return any(code_answer([entry], request, **reader) != first.vessel_id for reader in READERS)


def deciding(lines: list[dict], kind: str, table: list[str]) -> list[dict]:
    """The question lines of one email that the rule of this kind decides."""
    if kind in Q1_KINDS:
        return [q for q in lines if q.get("q") == "q1"]
    first = table[0] if table else None
    return [q for q in lines if q.get("q") == "s2" or (q.get("q") == "q2" and q.get("vessel_id") == first)]


def funnel_of(run_dir: Path, course=None) -> dict:
    """The funnel of one run folder. Raises nothing for missing files: a run without a log is "did not run"."""
    run_dir = Path(run_dir)
    cfg = fs.read_json(run_dir / "config.json")
    rows = fs.read_jsonl(run_dir / "log.jsonl")
    if cfg is None or not fs.decision_rows(rows, "stream"):
        return fs.did_not_run(f"no config.json or no stream email in {run_dir.name}/log.jsonl", run=run_dir.name)
    if cfg.get("system") in fe.EXCLUDED_SYSTEMS:
        return {"state": "left out", "why": f"system {cfg['system']} is not part of the fresh start", "run": run_dir.name}
    if fs.sealed(cfg):
        return {"state": "left out", "why": "this run is on the sealed exam world", "run": run_dir.name}
    course = metrics.course_for_run(cfg, course)

    # question lines per email: the n-th decide call is the n-th decision row that is not automatic
    by_call: dict[int, list[dict]] = {}
    for q in fs.read_jsonl(run_dir / "questions.jsonl"):
        by_call.setdefault(q.get("call"), []).append(q)

    info = fs.read_json(run_dir / "fresh.json") or {}
    written = written_kinds(info)  # the kinds that a public text gives this run
    kinds = {k: dict.fromkeys(("n", *STAGES, "right_any"), 0) for k in fe.RULE_KINDS}
    lost: dict[str, dict[str, list[str]]] = {k: {s: [] for s in STAGES} for k in fe.RULE_KINDS}
    given: set[tuple[str, str]] = set()  # (card, kind) of every rule sentence the operator has said so far
    book = Book()
    unneeded: list[int] = []
    tokens: list[int] = []
    call = 0
    for r in rows:
        what = r.get("kind")
        if what == "notebook":
            book.apply(r)
            continue
        if what == "feedback":
            if not r.get("accepted", True):
                for sentence in rule_sentences(r.get("message") or ""):
                    card = fe.right_card(course, r["request_id"], sentence)
                    if card:
                        given.add((card, fe.sentence_kind(sentence)))
            continue
        if what != "decision":
            continue
        if not r.get("automatic"):
            call += 1
        if r.get("split") != "stream" or r.get("automatic"):
            continue
        rid = r["request_id"]
        lines = [q for q in by_call.get(call, []) if not q.get("extra") and q.get("request_id") == rid]
        asked_lines = [q for q in lines if q.get("asked")]
        if fe.rule_is_out(course, rid):
            continue  # EU carbon and named-ship emails are left out everywhere, also in the two prompt numbers
        tokens += [q["tokens"] for q in asked_lines if isinstance(q.get("tokens"), (int, float))]
        request = course.request(rid)
        at = request.received_at
        kind = fe.rule_kind(course, rid) if fe.is_delta(course, rid) else ""
        needed: set[str] = set()
        card = ""
        if kind in kinds:
            card = fe.right_card(course, rid)
            needed = {n["note_id"] for n in book.visible(card, at) if carries(n["text"], card, request, kind)}
        unneeded += [len(set(q.get("note_ids") or []) - needed) for q in asked_lines]
        if kind not in kinds:
            continue
        marked = book.marked(card, at)

        def on_table(q: dict, needed=needed, card=card, marked=marked) -> bool:
            return bool(needed & set(q.get("note_ids") or [])) or (marked and card in (q.get("title_only") or []))

        right = r["choice"] == course.truth(rid).correct
        filed = bool(needed) or marked
        steps = {
            "could_know": kind in written or (card, kind) in given or filed,  # a note on the card: it was given
            "filed_right": filed,
            "found": any(on_table(q) for q in lines),
            "asked": any(q.get("asked") and on_table(q) for q in deciding(lines, kind, r.get("table") or [])),
            "right": right,
        }
        c = kinds[kind]
        c["n"] += 1
        c["right_any"] += right
        for stage in STAGES:  # a stage counts only when every stage before it did
            if not steps[stage]:
                lost[kind][stage].append(rid)
                break
            c[stage] += 1

    total = {key: sum(c[key] for c in kinds.values()) for key in ("n", *STAGES, "right_any")}
    keeps_notes, weekly_training = memory_of(info, cfg.get("system"))
    return {
        "state": fs.FINISHED if (run_dir / "done.json").exists() or cfg.get("finished") else fs.NOT_FINISHED,
        "run": run_dir.name,
        "file": str(run_dir / "log.jsonl"),
        "system": cfg.get("system"),
        "filing_label": fs.FILING_LABELS.get(info.get("filing"), ""),
        "stages": list(STAGES),
        "keeps_notes": keeps_notes,
        "weekly_training": weekly_training,
        "filed_right_means": filed_case(keeps_notes, weekly_training),
        "only_operator": not info.get("stream_docs", True),  # no news or memo of the 8 weeks reached the cards
        "by_kind": kinds,
        "total": total,
        "lost_at": lost,
        "unneeded_notes_per_prompt": stats(unneeded),
        "prompt_tokens_per_question": stats(tokens),
    }


def stats(values: list) -> dict:
    """Mean and largest of a list, with n. No value -> None (not 0)."""
    if not values:
        return {"n": 0, "mean": None, "max": None}
    return {"n": len(values), "mean": round(sum(values) / len(values), 2), "max": max(values)}


def few(n: int) -> str:
    return " (too few to trust)" if n < fs.TOO_FEW else ""


def to_markdown(f: dict) -> str:
    """The funnel as a small page in simple English."""
    run = f.get("run", "?")
    out = [f"# What makes the delta hard: the funnel of `{run}`", ""]
    if "by_kind" not in f:
        return "\n".join([*out, f"**This run {f.get('state', fs.DID_NOT_RUN)}.** {f.get('why', '')}", ""])
    label = f" ({f['filing_label']})" if f.get("filing_label") else ""
    case = f.get("filed_right_means") if f.get("filed_right_means") in FILED_MEANS else "filing"
    stage_words = {**STAGE_WORDS, **({} if case == "filing" else {"filed_right": "filed right (" + case.replace("_", " ") + ")"})}
    out += [
        f"System {f.get('system')}{label}. The run is {f['state']}. Source: `{f['file']}` and the question log "
        "next to it.",
        "",
        "A delta email is an email where the calculator's ship is wrong. Each column counts an email only if the "
        "column before counted it. So the place where the number drops is the place where the email was lost.",
        "",
        "- **could know**: the rule is in a document or the news, or the operator has said it before."
        + (" In this run only the operator teaches: no news or memo of the 8 weeks reached the cards, only the "
           "handbook counts." if f.get("only_operator") else ""),  # fmt: skip
        f"- **filed right**: {FILED_MEANS[case]}.",
        "- **found**: that note or mark was on the table for this email.",
        "- **asked**: the question that the rule decides was asked with it on the table.",
        "- **right**: the final answer is right.",
        "",
        "| Kind of rule | Delta emails | could know | filed right | found | asked | right | right, any way |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for kind, c in f["by_kind"].items():
        out.append(f"| {kind}{few(c['n'])} | {c['n']} | " + " | ".join(str(c[s]) for s in STAGES)
                   + f" | {c['right_any']} |")  # fmt: skip
    t = f["total"]
    out.append(f"| **all** | {t['n']} | " + " | ".join(str(t[s]) for s in STAGES) + f" | {t['right_any']} |")
    drops = [(t[a] - t[b], b) for a, b in zip(("n", *STAGES), STAGES, strict=False)]
    worst = max(drops)
    out.append("")
    if t["n"] and worst[0] > 0:
        out.append(f"The biggest loss is at **{stage_words[worst[1]]}**: {worst[0]} of {t['n']} delta emails.")
    elif t["n"]:
        out.append(f"No delta email was lost: all {t['n']} came through.")
    else:
        out.append("This run answered no delta email of the stream.")
    u, k = f["unneeded_notes_per_prompt"], f["prompt_tokens_per_question"]
    out += [
        "",
        "## Two numbers about the prompts (asked questions of the counted stream emails, EU carbon and named-ship "
        "emails left out)",
        "",
        f"- Unneeded notes per prompt: {text_of(u)}. A note is unneeded when it does not carry the rule that "
        "decides the email.",
        f"- Prompt tokens per question: {text_of(k)}.",
        "",
    ]
    return "\n".join(out)


def text_of(s: dict) -> str:
    if not s["n"]:
        return "no asked question, so no number"
    return f"mean {s['mean']}, largest {s['max']} (n = {s['n']} questions)"


def write(f: dict, results: Path) -> tuple[Path, Path]:
    results.mkdir(parents=True, exist_ok=True)
    name = f.get("run", "unknown")
    j, m = results / f"funnel_{name}.json", results / f"funnel_{name}.md"
    j.write_text(json.dumps(f, indent=1) + "\n")
    m.write_text(to_markdown(f))
    return j, m


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="The funnel of one fresh run (no model).")
    ap.add_argument("--run", required=True, help="run id under RUNS")
    ap.add_argument("--runs-dir", type=Path, default=None, help="default: env FRESH_RUNS or runs/")
    ap.add_argument("--out-dir", type=Path, default=None, help="default: RESULTS")
    args = ap.parse_args(argv)
    run_dir = (args.runs_dir or runs_root()) / args.run
    try:
        f = funnel_of(run_dir)
    except Exception as e:  # noqa: BLE001  a broken run folder is reported, it does not stop the night
        f = {"state": "could not be read", "why": f"{type(e).__name__}: {e}", "run": args.run}
    f.setdefault("run", args.run)
    try:
        j, m = write(f, args.out_dir or fs.results_dir())
    except OSError as e:
        print(f"fresh_funnel: cannot write the funnel of {args.run}: {e}", file=sys.stderr)
        return 1
    if "total" in f:
        t = f["total"]
        print(f"{args.run}: " + ", ".join(f"{STAGE_WORDS[s]} {t[s]}" for s in STAGES) + f", of {t['n']} delta emails")
    else:
        print(f"{args.run}: {f['state']} ({f.get('why', '')})")
    print(f"wrote {j} and {m}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
