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

Every dev check also splits the dev emails in two (docs/plans/delta-plan.md, "Two new numbers"): delta = the operator's
final choice is not the calculator's first ship (money rank 1; "no ship" counts when the table has a ship), safe = the
others. For each: n, right, pct and a 95% Wilson range, for the sorted and the shuffled table. Automatic emails are
left out of both, as in pct.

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

Tries T1 and T2 (docs/plans/delta-plan.md step 4): train on the delta, the 136 old emails where the calculator's first
ship is not the answer. T1: each delta email once plus 1 email where the first ship is right, per delta email
(1 to 1 instead of 1 to 4). T2: only the delta emails, starting from the try-5 brain. Both pick the checkpoint by
overall dev accuracy (--pick all, see score) and check try 5 on the same dev emails (--reference), so the morning
report can say "delta on dev before and after". --age gives the age column that the 15-year rule needs.

    # T1: delta-heavy
    ... scripts/train_brain2.py --name t1 --shuffle --rank --age --delta-mix 1 --epochs 3 --pick all --save-every 136 \
        --reference runs/brain2/try5/best
    # T2: delta only, from try 5
    ... scripts/train_brain2.py --name t2 --shuffle --rank --age --delta-only --start-from runs/brain2/try5/best \
        --epochs 3 --pick all --save-every 68 --reference runs/brain2/try5/best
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
from argo.models.brain import (  # noqa: E402
    CONFIG_FILE,
    LoraSettings,
    checkpoint_dir,
    checkpoints,
    copy_adapter,
    has_adapter,
    lora_config,
    train_adapter,
)
from argo.models.prompt import set_layout  # noqa: E402
from argo.models.system_notebook import NOTE_RULE, names_of  # noqa: E402
from argo.models.train import Example, drop_long, target_label  # noqa: E402
from argo.models.train2 import (  # noqa: E402
    CHANGING,
    MIXES,
    RANK,
    STAYS,
    augmented2,
    delta_mix,
    exceptions,
    history_examples2,
    is_delta,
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
PICK_ALL_NOTE = "pick all: the highest dev sorted all_pct, then more delta emails right (sorted), then the earlier step"


def notebook_source(course: Course, cfg: dict):
    from argo.models.train import NotebookAt

    far = ts("2100-01-01T00:00:00Z")
    known = set()  # the names in the old emails; only the note rule reads them
    for split in ("train", "dev"):
        for r in course.history(split):
            known |= names_of(r.request)
    return NotebookAt(course.documents_at(far), course.news_at(far), course.handbook,
                      limit=cfg.get("brain", {}).get("notebook_lines", 5), known=known)  # fmt: skip


def share(right: int, n: int) -> dict:
    """n, right, pct and the 95% Wilson range of one group of dev emails."""
    return {"n": n, "right": right, "pct": round(100 * right / max(n, 1), 1), "range95": wilson(right, n)}


def dev_eval(ranker, records, handbook: str, nb, shuffle_key: str | None) -> dict:
    """Top-1 against the operator's final choice. all_pct counts automatic emails as right when the final choice
    was no ship (the harness answers those without the model), like B3 dev 89.1.
    delta / safe: the same top-1 on the emails where the final choice is not / is the calculator's first ship
    (is_delta: the money-rank-1 ship, also for the shuffled table, never the label A). Automatic emails are left out."""
    right = n = first = 0
    parts = {"delta": [0, 0], "safe": [0, 0]}  # [right, n]
    for r in records:
        if r.request.automatic or target_label(r.request, r.chosen) is None:
            continue
        prompt, shown = prompt_for(r.request, handbook, nb.lines(r.request) if nb else (), shuffle_key)
        top = ranker.rank(prompt)[0]
        ok = top == label_of(shown, r.chosen)
        right += ok
        first += top == "A"
        n += 1
        part = parts["delta" if is_delta(r) else "safe"]
        part[0] += ok
        part[1] += 1
    auto_right = sum(1 for r in records if r.request.automatic and r.chosen == "NO_SHIP")
    return {"n": n, "pct": round(100 * right / max(n, 1), 1), "all_n": len(records),
            "all_pct": round(100 * (right + auto_right) / max(len(records), 1), 1),
            "label_A_pct": round(100 * first / max(n, 1), 1),
            "delta": share(*parts["delta"]), "safe": share(*parts["safe"])}  # fmt: skip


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
    """Does this checkpoint pass the gates the pick rule needs on dev? r1: R1 only. r1r2: R1 and R2.
    all: R1 only, for the record (the pick itself needs no gate, and only the chosen checkpoint has a shuffled check)."""
    r1 = ev["sorted"]["all_pct"] >= GATES["R1_dev_sorted_min"]
    if rule in ("r1", "all"):
        return r1
    return r1 and ev["shuffled"]["all_pct"] >= GATES["R2_dev_shuffled_min"]


def score(ev: dict, rule: str = "r1") -> tuple:
    """Pick: checkpoints passing the rule's gates first (r1 = R1, tries 1-5; r1r2 = R1 and R2, try 6 on); then the
    higher of (obey - fooled) on the pick set if measured, then min(sorted, shuffled), then the earlier step.

    all (tries T1 and T2): the highest dev sorted all_pct, then more delta emails right (sorted), then the earlier step.
    Why overall accuracy and not the delta score: overall dev accuracy weighs delta and safe emails by how often they
    come, so a checkpoint that wins delta emails by breaking safe emails does not win. Why sorted: the stream always
    shows a sorted table."""
    if rule == "all":
        return (ev["sorted"]["all_pct"], ev["sorted"]["delta"]["right"], -ev["step"])
    both = min(ev["sorted"]["all_pct"], ev["shuffled"]["all_pct"])
    nb = ev.get("obey", {})
    return (passes(ev, rule), nb.get("obey_pct", 0) - nb.get("fooled_pct", 0), both, -ev["step"])


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--shuffle", action="store_true", help="shuffled rows in training prompts (fix 1)")
    ap.add_argument("--notebook", action="store_true", help="real notebook block in training prompts")
    ap.add_argument("--rank", action="store_true", help="add the calculator's money rank column (1 = best) to every row")
    ap.add_argument("--augment", type=int, default=0, help="made-up line examples, new mix (fix 2)")
    ap.add_argument("--oversample-fake", type=int, default=1, help="repeat each made-up example this many times")
    ap.add_argument("--mix", choices=sorted(MIXES), default="new", help="made-up note mix: new (tries 2-5), fair (try 6), nodistract (try 6b)")
    ap.add_argument("--pick", choices=("r1", "r1r2", "all"), default="r1",
                    help="checkpoint pick: R1 first (tries 1-5), R1 and R2 (try 6 on), or all: best dev sorted all_pct (T1, T2)")  # fmt: skip
    ap.add_argument("--note-rule", action="store_true", help="only notes about this email (try 8, fix 1)")
    ap.add_argument("--notebook-last", action="store_true", help="the notebook block right before the answer (try 8, fix 4)")
    ap.add_argument("--age", action="store_true", help="an age column in the ship table (try 8, fix 4)")
    ap.add_argument("--exceptions", type=int, default=1, help="use each old email where the top row was wrong this many times (try 8, fix 3)")
    ap.add_argument("--delta-mix", type=int, default=None, metavar="K",
                    help="T1: only the delta emails once, plus K emails per delta email where the top row is right")  # fmt: skip
    ap.add_argument("--delta-only", action="store_true", help="T2: only the delta emails")
    ap.add_argument("--start-from", default=None, metavar="PATH", help="start from this adapter folder (same LoRA settings)")
    ap.add_argument("--reference", action="append", default=[], metavar="PATH",
                    help="also check this adapter on sorted dev, as a reference row, never picked (repeatable)")  # fmt: skip
    ap.add_argument("--lr", type=float, default=None)
    ap.add_argument("--epochs", type=float, default=None)
    ap.add_argument("--save-every", type=int, default=None)
    ap.add_argument("--obey-n", type=int, default=60, help="dev emails for the R3/R4 test (fewer if dev has fewer)")
    ap.add_argument("--pick-n", type=int, default=30, help="other dev emails used to pick the checkpoint")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    return ap


def conflicts(a: argparse.Namespace) -> str | None:
    """A clear message for flags that do not go together, else None. The delta tries stay pure: no made-up notes,
    no notebook block, no extra copies of the delta emails."""
    if a.delta_mix is not None and a.delta_mix < 1:
        return "--delta-mix needs K >= 1 (for no line-A emails at all, use --delta-only)"
    if a.delta_mix is not None and a.delta_only:
        return "--delta-mix and --delta-only cannot be used together"
    if a.delta_mix is None and not a.delta_only:
        return None
    flag = "--delta-only" if a.delta_only else "--delta-mix"
    if a.augment:
        return f"{flag} cannot be used with --augment (the delta tries have no made-up notes)"
    if a.exceptions > 1:
        return f"{flag} cannot be used with --exceptions > 1 (every delta email is in once already)"
    if a.notebook:
        return f"{flag} cannot be used with --notebook (the delta tries have no notebook block)"
    return None


def build_examples(a: argparse.Namespace, train_recs, handbook: str, nb, seed: int):
    """(examples, exception emails, made-up examples, sentence counts). Without --delta-mix and --delta-only the
    examples are exactly the ones of the runs before these flags existed."""
    notebook_for = nb.lines if nb else None
    key = "train" if a.shuffle else None
    recs = train_recs
    if a.delta_mix is not None or a.delta_only:  # T1, T2: each email once, with the same row order as in every run
        recs = delta_mix(train_recs, 0 if a.delta_only else a.delta_mix, seed)
    examples = history_examples2(recs, handbook, key, notebook_for)
    exc = exceptions(train_recs) if a.exceptions > 1 else []
    for i in range(1, a.exceptions):  # fix 3: the exceptions again, each copy with its own row order
        again = history_examples2(exc, handbook, f"{key}:x{i}" if key else None, notebook_for)
        examples += [Example(e.request_id, e.label, e.text, "exception_copy") for e in again]
    fakes = augmented2(train_recs, handbook, nb.lines, a.augment, seed, key, MIXES[a.mix]) if a.augment else []
    sentences = sentence_counts([fk for _, fk in made_up(train_recs, a.augment, seed, MIXES[a.mix])]) if a.augment else {}
    examples += [ex for ex in fakes for _ in range(a.oversample_fake)]
    return examples, exc, fakes, sentences


def lora_mismatch(path: Path, s: LoraSettings) -> list[str]:
    """What differs between a saved adapter (its adapter_config.json) and this run: LoRA rank, scale, layers and keys
    (the parts of a layer LoRA changes), and the base model. An empty list: they match. mlx-lm loads a resumed
    adapter with strict=False, so a mismatch would not fail there; it would quietly load only part of it."""
    have = json.loads((Path(path) / CONFIG_FILE).read_text())
    lp, want = have.get("lora_parameters", {}), lora_config(s)["lora_parameters"]
    pairs = (("rank", lp.get("rank"), want["rank"]), ("scale", lp.get("scale"), want["scale"]),
             ("keys", lp.get("keys"), want.get("keys")), ("num_layers", have.get("num_layers"), s.num_layers),
             ("model", have.get("model"), s.model))  # fmt: skip
    return [f"{name}: adapter {x!r}, this run {y!r}" for name, x, y in pairs if x != y]


def repo_path(p: str) -> Path:
    return Path(p) if Path(p).is_absolute() else REPO / p


def main() -> int:
    ap = parser()
    a = ap.parse_args()
    msg = conflicts(a)
    if msg:
        ap.error(msg)

    RANK["on"] = a.rank
    NOTE_RULE["on"] = a.note_rule
    set_layout(notebook_last=a.notebook_last, age=a.age)
    cfg = load_config(a.config)
    brain, seed = cfg.get("brain", {}), cfg["seeds"]["global"]
    course = Course.from_config(cfg)
    handbook = course.handbook
    out = REPO / "runs" / "brain2" / a.name
    nb = notebook_source(course, cfg) if (a.notebook or a.augment) else None
    train_recs, dev_recs = course.history("train"), course.history("dev")
    examples, exc, fakes, sentences = build_examples(a, train_recs, handbook, nb, seed)

    from transformers import AutoTokenizer

    s = LoraSettings.from_config(brain)
    if a.lr is not None:
        s = LoraSettings(**(s.__dict__ | {"learning_rate": a.lr}))
    start = repo_path(a.start_from) if a.start_from else None
    references = [repo_path(p) for p in a.reference]
    for p in ([start] if start else []) + references:  # checked before any training, also in a dry run
        bad = lora_mismatch(p, s) if has_adapter(p) else [f"no {CONFIG_FILE} and adapters.safetensors there"]
        if bad:
            ap.error(f"adapter {p} does not fit this run: " + "; ".join(bad))
    tok = AutoTokenizer.from_pretrained(s.model)
    kept, dropped, longest = drop_long(examples, tok, s.max_seq_length)
    labels: dict[str, int] = {}
    for ex in kept:
        labels[ex.label] = labels.get(ex.label, 0) + 1
    delta_ids = {r.request.request_id for r in exceptions(train_recs)}
    old = [ex for ex in kept if not ex.kind.startswith("fake:")]  # the real old emails and their copies
    n_delta = sum(1 for ex in old if ex.request_id in delta_ids)
    stats = {"name": a.name, "rank": a.rank, "shuffle": a.shuffle, "notebook": a.notebook, "augment": a.augment, "mix": a.mix, "pick": a.pick,
             "note_rule": a.note_rule, "notebook_last": a.notebook_last, "age": a.age, "exceptions": a.exceptions,
             "exception_emails": len(exc), "exception_copies": sum(1 for ex in examples if ex.kind == "exception_copy"),
             "made_up_kinds": {k: sum(1 for ex in fakes if ex.kind == k) for k in sorted({ex.kind for ex in fakes})},
             "made_up_sentences": sentences, "oversample_fake": a.oversample_fake, "examples": len(examples), "kept": len(kept),
             "dropped_for_length": dropped, "dropped_pct": round(100 * dropped / max(1, len(examples)), 2),
             "longest_tokens": longest, "labels": dict(sorted(labels.items())),
             "delta_mix": a.delta_mix, "delta_only": a.delta_only, "start_from": a.start_from, "reference_adapters": a.reference,
             "delta_examples": n_delta, "line_a_examples": len(old) - n_delta}  # fmt: skip
    print(json.dumps(stats), flush=True)
    if a.dry_run:
        return 0

    out.mkdir(parents=True, exist_ok=True)
    random.Random(seed).shuffle(kept)
    epochs = a.epochs if a.epochs is not None else brain.get("epochs", 2)
    save_every = a.save_every or max(100, len(kept) // 2)
    s = LoraSettings(**(s.__dict__ | {"save_every": save_every, "seed": seed % 10000}))
    work = out / "work"
    if work.exists():
        shutil.rmtree(work)
    t0 = time.time()
    result = train_adapter(kept, work, s, epochs=epochs, resume_from=start)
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
        ev = {"step": st, "adapter": str(path), "sorted": dev_eval(ranker, dev_recs, handbook, nb, None)}
        if a.pick != "all":  # --pick all: only the chosen checkpoint gets the shuffled check (below)
            ev["shuffled"] = dev_eval(ranker, dev_recs, handbook, nb, "dev")
        if nb is not None:
            ev["obey"] = obey_eval(ranker, pick_cases, handbook, nb)
        evals.append(ev)
        print(json.dumps(ev), flush=True)
    best = max(evals, key=lambda ev: score(ev, a.pick))
    passed = [ev["step"] for ev in evals if passes(ev, a.pick)]
    best_dir = copy_adapter(Path(best["adapter"]), out / "best")
    ranker.load_adapter_weights(str(best_dir))
    if "shuffled" not in best:
        best["shuffled"] = dev_eval(ranker, dev_recs, handbook, nb, "dev")
        print(json.dumps({"step": best["step"], "shuffled": best["shuffled"]}), flush=True)
    test = obey_eval(ranker, test_cases, handbook, nb)
    refs = []
    # The layout of THIS run's prompts. A reference may have been trained with another one (try 5: a notebook block,
    # no age column), so its numbers here can differ from its own gates.json.
    layout = {"rank_column": a.rank, "age_column": a.age, "notebook_block": nb is not None, "notebook_last": a.notebook_last}
    for p in references:  # never picked: only to compare on the same dev emails and the same prompt layout
        ranker.load_adapter_weights(str(p))
        refs.append({"adapter": str(p.relative_to(REPO)) if p.is_relative_to(REPO) else str(p), "layout": layout,
                     "sorted": dev_eval(ranker, dev_recs, handbook, nb, None)})  # fmt: skip
        print(json.dumps({"reference": refs[-1]}), flush=True)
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
        "pick_note": PICK_ALL_NOTE if a.pick == "all" else ("" if passed else f"no checkpoint passes {a.pick} on dev: took the best obey - fooled on the pick set"),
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
    gates |= {"delta_sorted": best["sorted"]["delta"], "safe_sorted": best["sorted"]["safe"],
              "delta_shuffled": best["shuffled"]["delta"], "safe_shuffled": best["shuffled"]["safe"],
              "references": [{"adapter": r["adapter"], "layout": r["layout"], "R1_dev_sorted": r["sorted"]["all_pct"],
                              "delta_sorted": r["sorted"]["delta"], "safe_sorted": r["sorted"]["safe"]} for r in refs],
              "delta_mix": a.delta_mix, "delta_only": a.delta_only, "start_from": a.start_from}  # fmt: skip
    (out / "summary.json").write_text(json.dumps(stats | {"settings": s.__dict__, "epochs": epochs, "iters": result["iters"],
                                                          "train_minutes": minutes, "evals": evals, "obey_test": test,
                                                          "chosen_step": best["step"], "references": refs}, indent=1))  # fmt: skip
    (out / "gates.json").write_text(json.dumps(gates, indent=1))
    print(json.dumps(gates), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
