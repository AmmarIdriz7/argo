"""The numbers of the F-R6 report (results/guess/REPORT.md). No model. Eval side: it may read the operator's
messages of other runs, to know what the real rules were. The system itself never sees them.

    PYTHONPATH=src .venv/bin/python scripts/guess_analysis.py --run fresh-r6-ext1-1

Reads results/guess/scores.json (written by scripts/fresh_scores.py, the same score code as R2) and the run's
guesses.jsonl and cards. Writes results/guess/summary.json.

"Right" for a guess: its sentence is the same rule (cards.same_sentence) as a rule sentence the operator wrote on
that card in runs R1 or R2 (R1 got 63 corrections, so it holds every rule the operator states in the 8 weeks).
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from argo.fresh.cards import GUESS, CardBook, parse_rule_sentence, rule_sentences, same_sentence

REPO = Path(__file__).resolve().parents[1]
RUNS = REPO / "runs"
OUT = REPO / "results" / "guess"
OTHERS = {"F-R1": "fresh-r1-ext1-1", "F-R2": "fresh-r2-ext1-1", "F-R3": "fresh-r3-ext1-1"}
PORTS = {"alexandria": "port:EGALY"}  # the port names the operator uses in the 8 weeks -> card


def jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


def operator_rules() -> dict[str, list[str]]:
    """card -> the rule sentences the operator wrote in runs R1 and R2 (eval side only)."""
    out: dict[str, list[str]] = {}
    for run in ("fresh-r1-ext1-1", "fresh-r2-ext1-1"):
        for r in jsonl(RUNS / run / "log.jsonl"):
            if r.get("kind") != "feedback" or r.get("accepted", True):
                continue
            for s in rule_sentences(r.get("message") or ""):
                parsed = parse_rule_sentence(s)
                if not parsed:
                    continue
                kind, name = parsed
                card = (
                    "house"
                    if kind == "house"
                    else PORTS.get(name.lower())
                    if kind == "port"
                    else f"customer:{name.lower()}"
                )
                if card and not any(same_sentence(s, x) for x in out.get(card, [])):
                    out.setdefault(card, []).append(s)
    return out


def is_right(card: str, sentence: str, rules: dict[str, list[str]]) -> bool:
    return any(same_sentence(sentence, x) for x in rules.get(card, []))


def overall(stream: dict) -> dict:
    right = stream["delta_right"] + stream["safe_n"] - stream["safe_broken"]
    return {"right": right, "n": stream["n"], "pct": round(100 * right / stream["n"], 1)}


CARDS_OF_EXAMPLES = ("customer:parana grains", "port:EGALY", "customer:delta fert")


def one_run(run: str, scores: dict, rules: dict[str, list[str]]) -> dict:
    """The numbers of one F-R6 run."""
    run_dir = RUNS / run
    me = scores["runs"][run]
    rows = jsonl(run_dir / "guesses.jsonl")
    events = Counter(r["event"] for r in rows)
    log = jsonl(run_dir / "log.jsonl")
    n_corr = sum(1 for r in log if r.get("kind") == "feedback" and not r.get("accepted", True))
    made = [r for r in rows if r["event"] in ("guess", "reguess")]
    made_new = [r for r in made if not r.get("already_on_card")]
    right_made = [r for r in made_new if is_right(r["card"], r["sentence"], rules)]
    by_kind = Counter((r["kind"], is_right(r["card"], r["sentence"], rules)) for r in made_new)
    # Stricter: a first guess is right for ITS correction when the operator's message of that same email says it.
    said = {r["request_id"]: rule_sentences(r.get("message") or "") for r in log
            if r.get("kind") == "feedback" and not r.get("accepted", True)}  # fmt: skip
    first = [r for r in made_new if r["event"] == "guess"]
    first_right = [r for r in first if any(same_sentence(r["sentence"], x) for x in said.get(r["request_id"], []))]
    last = sorted((run_dir / "cards").glob("week*/cards.json"))[-1]
    book = CardBook.from_json(json.loads(last.read_text()))
    final = [{"card": n.card, "sentence": n.text, "from": n.origin, "right": is_right(n.card, n.text, rules)}
             for c in book.cards() for n in book.notes_on(c) if n.source == GUESS]  # fmt: skip
    trace = {card: [{k: r.get(k) for k in ("event", "request_id", "week", "sentence", "p_yes", "same_again",
                                           "reopening") if r.get(k) is not None}
                    for r in rows if r.get("card") == card and r["event"] != "candidate"]
             for card in CARDS_OF_EXAMPLES}  # fmt: skip
    done = json.loads((run_dir / "done.json").read_text()) if (run_dir / "done.json").exists() else {}
    return {
        "files": {
            "guesses": str(run_dir / "guesses.jsonl"),
            "log": str(run_dir / "log.jsonl"),
            "final_cards": str(last),
        },
        "minutes": round(done.get("seconds", 0) / 60, 1),
        "overall": overall(me["stream"]),
        "stream": {k: me["stream"][k] for k in ("n", "delta_n", "delta_right", "safe_n", "safe_broken")},
        "by_kind": me["by_kind"],
        "wrong": me["wrong"],
        "before_after": me["before_after"],
        "let_go": me["let_go"],
        "weeks": {
            w: {
                **overall(v),
                "delta_right": v["delta_right"],
                "delta_n": v["delta_n"],
                "safe_broken": v["safe_broken"],
                "safe_n": v["safe_n"],
            }
            for w, v in me["weeks"].items()
        },
        "corrections": n_corr,
        "events": dict(events),
        "guesses_made": len(made_new),
        "guesses_already_on_card": len(made) - len(made_new),
        "guesses_right": len(right_made),
        "first_guesses": len(first),
        "first_guesses_right_for_their_email": len(first_right),
        "guesses_by_kind": {f"{k} {'right' if ok else 'wrong'}": v for (k, ok), v in sorted(by_kind.items())},
        "dropped": events.get("drop", 0),
        "reguessed": events.get("reguess", 0),
        "reguessed_same_again": sum(1 for r in rows if r["event"] == "reguess" and r.get("same_again")),
        "final_guessed_notes": final,
        "trace": trace,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", default=["fresh-r6-ext1-1"])
    ap.add_argument("--scores", type=Path, default=OUT / "scores.json")
    args = ap.parse_args()
    scores = json.loads(args.scores.read_text())
    fresh_file = REPO / "results" / "fresh" / "scores.json"
    fresh = json.loads(fresh_file.read_text())
    rules = operator_rules()
    table = {name: overall(fresh["runs"][run]["stream"]) for name, run in OTHERS.items()}
    table["calculator"] = overall(scores["calculator"]["stream"])
    weeks = {name: {w: overall(v) for w, v in fresh["runs"][run]["weeks"].items()} for name, run in OTHERS.items()}
    weeks["calculator"] = {w: overall(v) for w, v in scores["calculator"]["weeks"].items()}
    summary = {
        "files": {"scores": str(args.scores), "other_runs": str(fresh_file)},
        "main_run": args.runs[-1],  # the last run named: the design as written
        "others": table,
        "others_weeks": weeks,
        "others_corrections": {
            name: sum(
                1
                for r in jsonl(RUNS / run / "log.jsonl")
                if r.get("kind") == "feedback" and not r.get("accepted", True)
            )
            for name, run in OTHERS.items()
        },  # fmt: skip
        "runs": {run: one_run(run, scores, rules) for run in args.runs},
        "operator_rules": rules,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for k, v in table.items():
        print(f"{k}: {v['right']}/{v['n']} = {v['pct']}%")
    for run, r in summary["runs"].items():
        print(f"{run}: {r['overall']}, {r['minutes']} min")
        print(json.dumps({k: r[k] for k in ("corrections", "events", "guesses_made", "guesses_right",
                                            "first_guesses", "first_guesses_right_for_their_email", "guesses_by_kind", "dropped", "reguessed", "reguessed_same_again")}))  # fmt: skip
        for n in r["final_guessed_notes"]:
            print("  final:", n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
