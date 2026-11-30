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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="fresh-r6-ext1-1")
    ap.add_argument("--scores", type=Path, default=OUT / "scores.json")
    args = ap.parse_args()
    scores = json.loads(args.scores.read_text())
    fresh = json.loads((REPO / "results" / "fresh" / "scores.json").read_text())
    run_dir = RUNS / args.run
    me = scores["runs"][args.run]
    rows = jsonl(run_dir / "guesses.jsonl")
    rules = operator_rules()

    events = Counter(r["event"] for r in rows)
    corrections = {r["request_id"] for r in rows if r["event"] in ("candidate", "no_candidate", "drop")}
    log = jsonl(run_dir / "log.jsonl")
    n_corr = sum(1 for r in log if r.get("kind") == "feedback" and not r.get("accepted", True))
    made = [r for r in rows if r["event"] in ("guess", "reguess")]
    made_new = [r for r in made if not r.get("already_on_card")]
    right_made = [r for r in made_new if is_right(r["card"], r["sentence"], rules)]
    by_kind = Counter((r["kind"], is_right(r["card"], r["sentence"], rules)) for r in made_new)

    last = sorted((run_dir / "cards").glob("week*/cards.json"))[-1]
    book = CardBook.from_json(json.loads(last.read_text()))
    final = [{"card": n.card, "sentence": n.text, "from": n.origin, "right": is_right(n.card, n.text, rules)}
             for c in book.cards() for n in book.notes_on(c) if n.source == GUESS]  # fmt: skip

    table = {"F-R6": overall(me["stream"]), "calculator": overall(scores["calculator"]["stream"])}
    for name, run in OTHERS.items():
        table[name] = overall(fresh["runs"][run]["stream"])
    weeks = {}
    for name, sc in (("F-R6", me), *((k, fresh["runs"][v]) for k, v in OTHERS.items()),
                     ("calculator", scores["calculator"])):  # fmt: skip
        weeks[name] = {w: overall(v) for w, v in sc["weeks"].items()}
    summary = {
        "run": args.run,
        "files": {
            "scores": str(args.scores),
            "guesses": str(run_dir / "guesses.jsonl"),
            "final_cards": str(last),
            "other_runs": str(REPO / "results" / "fresh" / "scores.json"),
        },
        "overall": table,
        "stream": {k: me["stream"][k] for k in ("n", "delta_n", "delta_right", "safe_n", "safe_broken")},
        "by_kind": me["by_kind"],
        "before_after": me["before_after"],
        "weeks": weeks,
        "corrections": n_corr,
        "corrections_seen_by_guess": len(corrections),
        "events": dict(events),
        "guesses_made": len(made_new),
        "guesses_already_on_card": len(made) - len(made_new),
        "guesses_right": len(right_made),
        "guesses_by_kind": {f"{k} {'right' if ok else 'wrong'}": v for (k, ok), v in sorted(by_kind.items())},
        "dropped": events.get("drop", 0),
        "reguessed": events.get("reguess", 0),
        "reguessed_same_again": sum(1 for r in rows if r["event"] == "reguess" and r.get("same_again")),
        "final_guessed_notes": final,
        "operator_rules": rules,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for k, v in table.items():
        print(f"{k}: {v['right']}/{v['n']} = {v['pct']}%")
    print(json.dumps({k: summary[k] for k in ("corrections", "events", "guesses_made", "guesses_right",
                                              "guesses_by_kind", "dropped", "reguessed", "reguessed_same_again")}))  # fmt: skip
    for n in final:
        print("final:", n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
