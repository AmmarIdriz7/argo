"""Score the keyword librarian and the keyword router against hidden truth (docs/NIGHT_RUN.md B4.3).

Outside the wall: this script reads hidden fields through argo.sim (the `structured` part of news and documents,
the operator's reason codes). The context code it tests never sees them.

Librarian: every news item and document goes through KeywordLibrarian in time order on one notebook.
  keep truth   = the item's hidden `structured` field is not empty
  cancel truth = an item with `port_reopened: P` must retire the entry made from the `port_closed: P` item
Scored on the history period (before the stream starts), the stream period, and all items.

Router: truth bin per reason code (REASON_BIN below, decided from the B4.3 table), scored on
  templates    Paul's operator sentences (operator_sim.py), filled with sample names
  paraphrases  data/paraphrases.json, 5 new wordings per reason written by Claude after the router
  stream_real  the real corrections through our operator wrapper when Argo answers like B3 (first table line)
               or B1 (always no ship) on every stream request

    PYTHONPATH=src .venv/bin/python scripts/score_context.py [--out results/context_scores.json]
"""

from __future__ import annotations

import argparse
import json
import subprocess
from collections import Counter

from argo.config import DEFAULT_CONFIG, REPO, config_hash, load_config
from argo.context.librarian import KeywordLibrarian, file_item, from_document, from_news
from argo.context.notebook import Notebook
from argo.context.router import KeywordRouter, Router
from argo.schemas import NO_SHIP, Decision
from argo.sim.course import Course, ts
from argo.sim.operator import OperatorDoor

# Hidden truth: which bin each reason code belongs in (B4.3 table).
REASON_BIN = {
    "port_closed": "rule",  # a stated general fact: the port is closed
    "charterer_blacklisted": "rule",  # company rule, from the memo
    "vessel_sold": "rule",  # stated fleet fact
    "customer_max_age_15": "rule",
    "customer_refuses_ship": "rule",
    "customer_no_scrubber": "rule",  # Paul's spoken version states the reason
    "customer_no_scrubber_silent": "example",  # version-1 wrapper: "No. Take X."
    "no_ship_allowed_by_customer_rules": "example",  # vague: "nothing fits this customer"
    "should_offer": "example",  # no reason given
    "house_max_ballast": "example",  # vague: "too far away", the number is never said
    "no_feasible_ship": "nothing",  # calculation: laycan and intake
    "misses_cancelling": "nothing",
    "intake": "nothing",
    "better_economics": "nothing",
    "better_economics_ets": "nothing",
    "unknown_vessel": "nothing",  # a slip, nothing to learn about the world
}

FILL = dict(good="Hanse Pioneer", bad="Elbe Trader", charterer="Anatolia Steel", year=2007, diff="12,400")

# Paul's sentences, copied from argo-sim/operator_sim.py (Operator.feedback), filled with FILL.
TEMPLATES = [
    ("port_closed", "Not this one, a port on this voyage is closed right now. We are not quoting there."),
    ("charterer_blacklisted", "We do not work with {charterer} anymore, see the memo. Decline."),
    ("no_feasible_ship", "None of ours can make this laycan or lift it. Decline."),
    ("no_ship_allowed_by_customer_rules", "Nothing we have fits this customer or this voyage. Decline."),
    ("should_offer", "We can do this one with {good}."),
    ("vessel_sold", "{bad} is not ours anymore, she was sold. Use {good}."),
    ("unknown_vessel", "That is not one of our ships. Use {good}."),
    ("misses_cancelling", "{bad} cannot make the laycan. {good} instead."),
    ("intake", "{bad} cannot lift the cargo, too small for this port and stowage. {good} instead."),
    ("house_max_ballast", "{bad} is too far away, we do not ballast that long. Take {good}."),
    ("customer_max_age_15", "{charterer} only takes ships of 15 years or younger, {bad} is from {year}. {good} instead."),
    ("customer_refuses_ship", "Not {bad} for {charterer}, they had cargo claims with her. {good}."),
    ("customer_no_scrubber", "{charterer} does not accept scrubber ships anymore, receivers banned washwater. {good} instead."),
    ("customer_no_scrubber_silent", "No. Take {good}."),
    ("better_economics", "{good} is about USD {diff} better on the voyage result. Go with {good}."),
    ("better_economics", "{good} is about USD 1.35 per tonne lower break-even. Go with {good}."),
    ("better_economics_ets", "{good} is about USD {diff} better on the voyage result once you count ETS. Go with {good}."),
]  # fmt: skip


# ---------------------------------------------------------------- librarian


def score_librarian(course: Course, librarian=None, until=None) -> dict:
    """`librarian` defaults to KeywordLibrarian; `until` (datetime) scores only items before it."""
    hidden = {n["news_id"]: n["structured"] for n in course._news} | {
        d["doc_id"]: d["structured"] for d in course._docs
    }
    end = ts(course.manifest["periods"]["stream"][1])
    items = [from_news(n) for n in course.news_at(end)] + [from_document(d) for d in course.documents_at(end)]
    items = [i for i in items if i.source in hidden]  # everything up to the stream end
    if until is not None:
        items = [i for i in items if i.at < until]
    items.sort(key=lambda i: (i.at, i.source))
    later = [s for s in hidden if s not in {i.source for i in items}]

    nb, lib = Notebook(), librarian or KeywordLibrarian()
    rows, closure_entry = [], {}
    for item in items:
        before = {e.id for e in nb.active()}
        ops = file_item(lib, item, nb)
        added = [op["entry"]["id"] for op in ops if op["op"] == "add"]
        retired = sorted(op["entry"]["id"] for op in ops if op["op"] == "retire")
        truth = hidden[item.source]
        if "port_closed" in truth and added:
            closure_entry[truth["port_closed"]] = added[0]
        want_retire = []
        if "port_reopened" in truth and truth["port_reopened"] in closure_entry:
            want_retire = [closure_entry[truth["port_reopened"]]]
        rows.append(dict(source=item.source, kind=item.kind, at=item.at, keep_true=bool(truth),
                         keep=bool(added), retire_true=want_retire, retired=retired,
                         reopen="port_reopened" in truth, active_before=len(before)))  # fmt: skip

    start = course.stream_start
    periods = {"history": [r for r in rows if r["at"] < start], "stream": [r for r in rows if r["at"] >= start],
               "all": rows}  # fmt: skip
    out = {"n_items_scored": len(rows), "not_scored_after_stream_end": later}
    for name, rs in periods.items():
        tp = sum(r["keep"] and r["keep_true"] for r in rs)
        fp = [r["source"] for r in rs if r["keep"] and not r["keep_true"]]
        fn = [r["source"] for r in rs if not r["keep"] and r["keep_true"]]
        reopen = [r for r in rs if r["reopen"]]
        wrong_retire = [r["source"] for r in rs if not r["reopen"] and r["retired"]]
        out[name] = {
            "n": len(rs),
            "n_news": sum(r["kind"] == "news" for r in rs),
            "n_documents": sum(r["kind"] != "news" for r in rs),
            "n_keep_true": sum(r["keep_true"] for r in rs),
            "keep_accuracy": round(sum(r["keep"] == r["keep_true"] for r in rs) / len(rs), 4) if rs else None,
            "keep_precision": round(tp / (tp + len(fp)), 4) if tp + len(fp) else None,
            "keep_recall": round(tp / (tp + len(fn)), 4) if tp + len(fn) else None,
            "false_keep": fp,
            "missed_keep": fn,
            "n_reopen": len(reopen),
            "reopen_retired_right_entry": sum(
                r["retired"] == r["retire_true"] and bool(r["retire_true"]) for r in reopen
            ),
            "wrong_retirements": wrong_retire,
        }
    out["final_active_entries"] = [e.id for e in nb.active()]
    return out


# ---------------------------------------------------------------- router


def score_messages(router: Router, cases: list[tuple[str, str]]) -> dict:
    """cases: (reason code, message)."""
    per_code: dict[str, list[int]] = {}
    confusion: Counter = Counter()
    wrong = []
    for code, msg in cases:
        want, got = REASON_BIN[code], router.route(msg)
        per_code.setdefault(code, [0, 0])
        per_code[code][0] += want == got
        per_code[code][1] += 1
        confusion[f"{want}->{got}"] += 1
        if want != got:
            wrong.append({"code": code, "want": want, "got": got, "message": msg})
    n = len(cases)
    right = sum(c for c, _ in per_code.values())
    per_bin = {}
    for b in ("rule", "example", "nothing"):
        nb = sum(v for k, v in confusion.items() if k.startswith(b + "->"))
        per_bin[b] = {
            "n": nb,
            "correct": confusion[f"{b}->{b}"],
            "recall": round(confusion[f"{b}->{b}"] / nb, 4) if nb else None,
        }
    return {"n": n, "correct": right, "accuracy": round(right / n, 4) if n else None,
            "per_bin": per_bin, "per_code": {k: {"correct": c, "n": t} for k, (c, t) in sorted(per_code.items())},
            "confusion_want_to_got": dict(sorted(confusion.items())), "wrong": wrong}  # fmt: skip


def paraphrase_cases() -> list[tuple[str, str]]:
    data = json.loads((REPO / "data" / "paraphrases.json").read_text())
    return [(code, text.format(**FILL)) for code, texts in data.items() if not code.startswith("_") for text in texts]


def stream_cases(course: Course) -> tuple[list[tuple[str, str]], int]:
    """Real corrections from our operator wrapper on the stream, for B3-like and B1-like answers."""
    door = OperatorDoor.for_course(course)  # the operator of the course's own world
    cases, accepted = [], 0
    for req in course.requests("stream"):
        if req.automatic:
            continue
        for pred in (req.table[0].vessel_id, NO_SHIP):
            rec = door.feedback(Decision(request_id=req.request_id, system="score", ranking=[pred]))
            if rec.feedback.accepted:
                accepted += 1
                continue
            code = rec.reason_code
            if code == "customer_no_scrubber":  # the wrapper made it silent
                code = "customer_no_scrubber_silent"
            cases.append((code, rec.feedback.message))
    return cases, accepted


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True,
                              check=True).stdout.strip()  # fmt: skip
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "results" / "context_scores.json"))
    ap.add_argument("--config", default=str(DEFAULT_CONFIG), help="config whose data block names the world")
    args = ap.parse_args()
    cfg = load_config(args.config)
    course = Course.from_config(cfg)
    router = KeywordRouter()
    real, n_acc = stream_cases(course)
    stream_real = score_messages(router, real)
    stream_real["accepted_skipped"] = n_acc
    stream_real["wrong_distinct"] = sorted(
        {(w["code"], w["want"], w["got"], w["message"]) for w in stream_real.pop("wrong")}
    )
    out = {
        "git_commit": git_commit(),
        "config_hash": config_hash(args.config),
        "data_version": cfg["data"]["version"],
        "tier": "full",
        "librarian": {"keyword": score_librarian(course)},
        "router": {"keyword": {
            "templates": score_messages(router, [(c, t.format(**FILL)) for c, t in TEMPLATES]),
            "paraphrases": score_messages(router, paraphrase_cases()),
            "stream_real": stream_real,
        }},
        "reason_bin_truth": REASON_BIN,
        "note": "LLM librarian and LLM router are stubs (they take a callable) and are not scored here.",
    }  # fmt: skip
    path = REPO / args.out if not args.out.startswith("/") else args.out
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
        f.write("\n")
    lib = out["librarian"]["keyword"]
    for p in ("history", "stream", "all"):
        r = lib[p]
        print(f"librarian {p:8s} n={r['n']:3d} keep acc={r['keep_accuracy']} prec={r['keep_precision']} "
              f"rec={r['keep_recall']} reopen {r['reopen_retired_right_entry']}/{r['n_reopen']} "
              f"false_keep={r['false_keep']} missed={r['missed_keep']} wrong_retire={r['wrong_retirements']}")  # fmt: skip
    for k, r in out["router"]["keyword"].items():
        print(
            f"router {k:12s} n={r['n']:3d} acc={r['accuracy']} per_bin={ {b: v['recall'] for b, v in r['per_bin'].items()} }"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
