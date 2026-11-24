"""Train and check a brain for docs/plans/brain-reads-numbers.md (tries 1-5). History only: train to train,
dev to choose and to check. Never the stream or the probes.

    # try 1: shuffled rows, plain prompt
    .venv/bin/python scripts/guard.py --name b2-try1 --lock /Users/ammaridriz/argo/runs/night/model.lock -- \
        env PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/train_brain2.py --name try1 --shuffle
    # try 2: shuffled rows + notebook block + new made-up line mix
    ... scripts/train_brain2.py --name try2 --shuffle --notebook --augment 900
    # data only, no model
    PYTHONPATH=src .venv/bin/python scripts/train_brain2.py --name x --shuffle --notebook --augment 900 --dry-run

Writes runs/brain2/<name>/summary.json with every checkpoint and gates.json for the chosen one:
R1 dev top-1 sorted table >= 87.1, R2 dev top-1 shuffled table >= 85, R3 obey (changing lines) >= 80,
R4 fooled by distractors <= 10. R3/R4 use --obey-n dev emails (default 60) kept apart from the --pick-n (default 30)
used to pick the checkpoint. dev has only so many usable emails (147): when obey-n + pick-n is more, the test gets
what is left after the pick set, and gates.json reports the real n and a 95% Wilson range for R3 and R4.

    # try 5: rank + shuffle + notebook, 1800 made-up notes, 3 epochs, bigger obey test
    ... scripts/train_brain2.py --name try5 --shuffle --rank --notebook --augment 1800 --epochs 3 --obey-n 150
    # try 6 (docs/plans/overnight-3b.md): try 4 settings, fair note mix, pick needs R1 and R2, try-5 obey test
    ... scripts/train_brain2.py --name try6 --shuffle --rank --notebook --augment 900 --oversample-fake 2 \
        --mix fair --pick r1r2 --obey-n 150
    # try 6b: the same without any distractor notes (test run: how much can it obey at best?)
    ... the try 6 command with --name try6b --mix nodistract
    # try 8 (docs/plans/night-23nov.md): only notes about this email, near misses in place of far distractors,
    # the exceptions 3 times, the notebook block last, an age column
    ... scripts/train_brain2.py --name try8 --shuffle --rank --notebook --augment 900 --oversample-fake 2 \
        --mix near --note-rule --notebook-last --age --exceptions 3 --pick r1r2 --obey-n 150
"""

from __future__ import annotations

import os
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import argparse  # noqa: E402
import json  # noqa: E402
import random  # noqa: E402
import shutil  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

from argo.config import DEFAULT_CONFIG, REPO, load_config  # noqa: E402
from argo.models.brain import LoraSettings, checkpoint_dir, checkpoints, copy_adapter, train_adapter  # noqa: E402
from argo.models.prompt import set_layout  # noqa: E402
from argo.models.system_notebook import NOTE_RULE, names_of  # noqa: E402
from argo.models.train import Example, drop_long, target_label  # noqa: E402
from argo.models.train2 import (  # noqa: E402
    CHANGING,
    MIXES,
    RANK,
    STAYS,
    augmented2,
    exceptions,
    history_examples2,
    label_of,
    made_up,
    obey_cases2,
    prompt_for,
    sentence_counts,
    shown_lines,
    usable_obey,
    wilson,
)  # noqa: E402
from argo.sim.course import Course, ts  # noqa: E402

GATES = {"R1_dev_sorted_min": 87.1, "R2_dev_shuffled_min": 85.0, "R3_obey_min": 80.0, "R4_fooled_max": 10.0}


def notebook_source(course: Course, cfg: dict):
    from argo.models.train import NotebookAt

    far = ts("2100-01-01T00:00:00Z")
    known = set()  # the names in the old emails; only the note rule reads them
    for split in ("train", "dev"):
        for r in course.history(split):
            known |= names_of(r.request)
    return NotebookAt(course.documents_at(far), course.news_at(far), course.handbook,
                      limit=cfg.get("brain", {}).get("notebook_lines", 5), known=known)  # fmt: skip


def dev_eval(ranker, records, handbook: str, nb, shuffle_key: str | None) -> dict:
    """Top-1 against the operator's final choice. all_pct counts automatic emails as right when the final choice
    was no ship (the harness answers those without the model), like B3 dev 89.1."""
    right = n = first = 0
    for r in records:
        if r.request.automatic or target_label(r.request, r.chosen) is None:
            continue
        prompt, shown = prompt_for(r.request, handbook, nb.lines(r.request) if nb else (), shuffle_key)
        top = ranker.rank(prompt)[0]
        right += top == label_of(shown, r.chosen)
        first += top == "A"
        n += 1
    auto_right = sum(1 for r in records if r.request.automatic and r.chosen == "NO_SHIP")
    return {"n": n, "pct": round(100 * right / max(n, 1), 1), "all_n": len(records),
            "all_pct": round(100 * (right + auto_right) / max(len(records), 1), 1),
            "label_A_pct": round(100 * first / max(n, 1), 1)}  # fmt: skip


def obey_eval(ranker, cases, handbook: str, nb) -> dict:
    """Sorted table, as in the stream. Changing lines: share followed. Distractors: share where the model was fooled.
    With the note rule on (--note-rule) a made-up line that names nothing of the email is not shown."""
    by: dict[str, list[int]] = {}
    for c in cases:
        lines = shown_lines(c.fake.line, c.record.request, nb.lines(c.record.request) if nb else [], NOTE_RULE["on"])
        prompt, shown = prompt_for(c.record.request, handbook, lines, None)
        top = ranker.rank(prompt)[0]
        by.setdefault(c.fake.kind, []).append(int(top == label_of(shown, c.fake.choice)))
    changing = [x for k, v in by.items() if k not in STAYS for x in v]
    distract = by.get("distractor", [])
    return {"obey_n": len(changing), "obey_k": sum(changing), "fooled_k": len(distract) - sum(distract), "obey_pct": round(100 * sum(changing) / max(1, len(changing)), 1),
            "fooled_n": len(distract), "fooled_pct": round(100 * (len(distract) - sum(distract)) / max(1, len(distract)), 1),
            "obey_by_kind": {k: f"{sum(v)}/{len(v)}" for k, v in sorted(by.items())}}  # fmt: skip


def passes(ev: dict, rule: str) -> bool:
    """Does this checkpoint pass the gates the pick rule needs on dev? r1: R1 only. r1r2: R1 and R2."""
    r1 = ev["sorted"]["all_pct"] >= GATES["R1_dev_sorted_min"]
    r2 = ev["shuffled"]["all_pct"] >= GATES["R2_dev_shuffled_min"]
    return r1 and (r2 or rule == "r1")


def score(ev: dict, rule: str = "r1") -> tuple:
    """Pick: checkpoints passing the rule's gates first (r1 = R1, tries 1-5; r1r2 = R1 and R2, try 6 on); then the
    higher of (obey - fooled) on the pick set if measured, then min(sorted, shuffled), then the earlier step."""
    both = min(ev["sorted"]["all_pct"], ev["shuffled"]["all_pct"])
    nb = ev.get("obey", {})
    return (passes(ev, rule), nb.get("obey_pct", 0) - nb.get("fooled_pct", 0), both, -ev["step"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--shuffle", action="store_true", help="shuffled rows in training prompts (fix 1)")
    ap.add_argument("--notebook", action="store_true", help="real notebook block in training prompts")
    ap.add_argument("--rank", action="store_true", help="add the calculator's money rank column (1 = best) to every row")
    ap.add_argument("--augment", type=int, default=0, help="made-up line examples, new mix (fix 2)")
    ap.add_argument("--oversample-fake", type=int, default=1, help="repeat each made-up example this many times")
    ap.add_argument("--mix", choices=sorted(MIXES), default="new", help="made-up note mix: new (tries 2-5), fair (try 6), nodistract (try 6b)")
    ap.add_argument("--pick", choices=("r1", "r1r2"), default="r1", help="checkpoint pick: R1 first (tries 1-5) or R1 and R2")
    ap.add_argument("--note-rule", action="store_true", help="only notes about this email (try 8, fix 1)")
    ap.add_argument("--notebook-last", action="store_true", help="the notebook block right before the answer (try 8, fix 4)")
    ap.add_argument("--age", action="store_true", help="an age column in the ship table (try 8, fix 4)")
    ap.add_argument("--exceptions", type=int, default=1, help="use each old email where the top row was wrong this many times (try 8, fix 3)")
    ap.add_argument("--lr", type=float, default=None)
    ap.add_argument("--epochs", type=float, default=None)
    ap.add_argument("--save-every", type=int, default=None)
    ap.add_argument("--obey-n", type=int, default=60, help="dev emails for the R3/R4 test (fewer if dev has fewer)")
    ap.add_argument("--pick-n", type=int, default=30, help="other dev emails used to pick the checkpoint")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    a = ap.parse_args()

    RANK["on"] = a.rank
    NOTE_RULE["on"] = a.note_rule
    set_layout(notebook_last=a.notebook_last, age=a.age)
    cfg = load_config(a.config)
    brain, seed = cfg.get("brain", {}), cfg["seeds"]["global"]
    course = Course.from_config(cfg)
    handbook = course.handbook
    out = REPO / "runs" / "brain2" / a.name
    out.mkdir(parents=True, exist_ok=True)
    nb = notebook_source(course, cfg) if (a.notebook or a.augment) else None
    notebook_for = nb.lines if nb else None
    train_recs, dev_recs = course.history("train"), course.history("dev")
    key = "train" if a.shuffle else None

    examples = history_examples2(train_recs, handbook, key, notebook_for)
    exc = exceptions(train_recs) if a.exceptions > 1 else []
    for i in range(1, a.exceptions):  # fix 3: the exceptions again, each copy with its own row order
        again = history_examples2(exc, handbook, f"{key}:x{i}" if key else None, notebook_for)
        examples += [Example(e.request_id, e.label, e.text, "exception_copy") for e in again]
    fakes = augmented2(train_recs, handbook, nb.lines, a.augment, seed, key, MIXES[a.mix]) if a.augment else []
    sentences = sentence_counts([fk for _, fk in made_up(train_recs, a.augment, seed, MIXES[a.mix])]) if a.augment else {}
    examples += [ex for ex in fakes for _ in range(a.oversample_fake)]

    from transformers import AutoTokenizer

    s = LoraSettings.from_config(brain)
    if a.lr is not None:
        s = LoraSettings(**(s.__dict__ | {"learning_rate": a.lr}))
    tok = AutoTokenizer.from_pretrained(s.model)
    kept, dropped, longest = drop_long(examples, tok, s.max_seq_length)
    labels: dict[str, int] = {}
    for ex in kept:
        labels[ex.label] = labels.get(ex.label, 0) + 1
    stats = {"name": a.name, "rank": a.rank, "shuffle": a.shuffle, "notebook": a.notebook, "augment": a.augment, "mix": a.mix, "pick": a.pick,
             "note_rule": a.note_rule, "notebook_last": a.notebook_last, "age": a.age, "exceptions": a.exceptions,
             "exception_emails": len(exc), "exception_copies": sum(1 for ex in examples if ex.kind == "exception_copy"),
             "made_up_kinds": {k: sum(1 for ex in fakes if ex.kind == k) for k in sorted({ex.kind for ex in fakes})},
             "made_up_sentences": sentences, "oversample_fake": a.oversample_fake, "examples": len(examples), "kept": len(kept),
             "dropped_for_length": dropped, "dropped_pct": round(100 * dropped / max(1, len(examples)), 2),
             "longest_tokens": longest, "labels": dict(sorted(labels.items()))}  # fmt: skip
    print(json.dumps(stats), flush=True)
    if a.dry_run:
        return 0

    random.Random(seed).shuffle(kept)
    epochs = a.epochs if a.epochs is not None else brain.get("epochs", 2)
    save_every = a.save_every or max(100, len(kept) // 2)
    s = LoraSettings(**(s.__dict__ | {"save_every": save_every, "seed": seed % 10000}))
    work = out / "work"
    if work.exists():
        shutil.rmtree(work)
    t0 = time.time()
    result = train_adapter(kept, work, s, epochs=epochs)
    minutes = round((time.time() - t0) / 60, 2)
    print(json.dumps({"trained": result, "minutes": minutes}), flush=True)

    adapter = Path(result["adapter"])
    steps = checkpoints(adapter)
    cands = [(st, checkpoint_dir(adapter, st)) for st in steps]
    if not steps or steps[-1] != result["iters"]:
        cands.append((result["iters"], adapter))
    from argo.models.ranker import MlxRanker

    ranker = MlxRanker(s.model, adapter_path=str(cands[0][1]))
    kinds = CHANGING + ("distractor",) * 3
    test_n = min(a.obey_n, usable_obey(dev_recs) - a.pick_n)
    test_cases = obey_cases2(dev_recs, test_n, seed + 7, kinds)
    pick_cases = obey_cases2(dev_recs, a.pick_n, seed + 11, kinds, frozenset(c.record.request.request_id for c in test_cases))
    print(json.dumps({"obey_test_emails": len(test_cases), "obey_pick_emails": len(pick_cases),
                      "obey_n_asked": a.obey_n}), flush=True)  # fmt: skip
    evals = []
    for st, path in cands:
        ranker.load_adapter_weights(str(path))
        ev = {"step": st, "adapter": str(path), "sorted": dev_eval(ranker, dev_recs, handbook, nb, None),
              "shuffled": dev_eval(ranker, dev_recs, handbook, nb, "dev")}  # fmt: skip
        if nb is not None:
            ev["obey"] = obey_eval(ranker, pick_cases, handbook, nb)
        evals.append(ev)
        print(json.dumps(ev), flush=True)
    best = max(evals, key=lambda ev: score(ev, a.pick))
    passed = [ev["step"] for ev in evals if passes(ev, a.pick)]
    best_dir = copy_adapter(Path(best["adapter"]), out / "best")
    ranker.load_adapter_weights(str(best_dir))
    test = obey_eval(ranker, test_cases, handbook, nb)
    gates = {
        "step": best["step"], "adapter": str(best_dir.relative_to(REPO)),
        "R1_dev_sorted": best["sorted"]["all_pct"], "R2_dev_shuffled": best["shuffled"]["all_pct"],
        "R3_obey": test["obey_pct"], "R3_n": test["obey_n"], "R3_range95": wilson(test["obey_k"], test["obey_n"]),
        "R4_fooled": test["fooled_pct"], "R4_n": test["fooled_n"], "R4_range95": wilson(test["fooled_k"], test["fooled_n"]),
        "obey_test_emails": len(test_cases), "obey_n_asked": a.obey_n, "pick_emails": len(pick_cases),
        "obey_by_kind": test["obey_by_kind"],
        "obey_by_kind_range95": {k: wilson(*map(int, v.split("/"))) for k, v in test["obey_by_kind"].items()},
        "dev_n": best["sorted"]["all_n"], "train_minutes": minutes, "iters": result["iters"],
        "pick_rule": a.pick, "pick_passing_steps": passed,
        "pick_note": "" if passed else f"no checkpoint passes {a.pick} on dev: took the best obey - fooled on the pick set",
        "label_A_pct_sorted": best["sorted"]["label_A_pct"], "label_A_pct_shuffled": best["shuffled"]["label_A_pct"],
    }  # fmt: skip
    gates["pass"] = {
        "R1": gates["R1_dev_sorted"] >= GATES["R1_dev_sorted_min"],
        "R2": gates["R2_dev_shuffled"] >= GATES["R2_dev_shuffled_min"],
        "R3": gates["R3_obey"] >= GATES["R3_obey_min"],
        "R4": gates["R4_fooled"] <= GATES["R4_fooled_max"],
    }
    gates |= {"note_rule": a.note_rule, "notebook_last": a.notebook_last, "age": a.age}
    if a.note_rule:  # the rule hides every far distractor: R4 here is the error without any made-up note
        gates["R4_note"] = ("far distractors are hidden by the note rule, so R4_fooled is the share wrong without any "
                            f"made-up note, not fooled. Fooling: near_fooled_* in results/night2_gates_{a.name}.json")
        gates["pass"]["R4"] = None
    (out / "summary.json").write_text(json.dumps(stats | {"settings": s.__dict__, "epochs": epochs, "iters": result["iters"],
                                                          "train_minutes": minutes, "evals": evals, "obey_test": test}, indent=1))  # fmt: skip
    (out / "gates.json").write_text(json.dumps(gates, indent=1))
    print(json.dumps(gates), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
