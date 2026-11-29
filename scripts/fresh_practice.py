"""Practice: make the practice cases of one round and train the adapter on them (plan 7.1, build design 1.9).

    PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/fresh_practice.py --run-id fresh-practice-ext1-1 --round 1
    ... --run-id fresh-practice-ext1-2 --round 2 --resume runs/fresh-practice-ext1-1/work/adapter \
        --weak results/fresh/gates/fresh-gatec-ext1-1/result.json
    ... --run-id fresh-s2practice-ext1-1 --round 1 --solution 2

What one round is made of:

* Round 1: `fresh.practice.cases` cases in total. A share of them are filing cases (`filing_share`), a share are
  real old emails of history/train (`history_share`), the rest are made-up question 1 and question 2 cases.
  Paul's pairs come on top when `fresh.practice.paul_pairs` names a file that is there.
* Round 2 and 3: `extra_cases` new made-up cases, with more of the weak shapes (`--weak` is the result.json of
  the gate that failed, its `weak_shapes`), plus `replay_cases` cases of the earlier rounds.
* `--solution 2`: `s2_cases` made-up requests, one case per request (all ships in one prompt).

`--cases N` replaces the round's own number (cases, extra_cases or s2_cases). The night uses it for a second
try with half the cases.

`fresh.practice.shapes_out` (the fresh configs: `[named_ship]`, decision of 28 Nov) names the made-up shapes that
are not made in any round (practice.make_requests). Paul's cases of such a shape are left out too, with their
twins (practice.without_shapes: his file has 30 "named_ship" cases and their 30 "other_ship" twins).

Before any training the wall is checked (practice.wall_problems, with every real name of the two open worlds).
A wall problem stops the script with exit 2. Cases over 1024 tokens are dropped and counted.
Paul's cases are checked for the three operator rules only, not for real names; done.json says so
(`paul_real_names_checked: false`).

Files: RUNS/<id>/cases.jsonl (our own form), RUNS/<id>/work/ (the trainer's folder, the adapter is in
work/adapter) and RUNS/<id>/done.json. Exit 1 when the training failed (then there is no done.json).

A real run trains a model: start it through scripts/guard.py. `--fake` (the dry run) loads no model and
starts no training: the trainer is the fake one, and tokens are counted as len(prompt) // 4.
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
import re  # noqa: E402
import time  # noqa: E402
from collections import Counter  # noqa: E402
from collections.abc import Callable, Sequence  # noqa: E402
from datetime import UTC, datetime  # noqa: E402
from pathlib import Path  # noqa: E402

from argo.config import REPO, apply_sets, load_config, runs_root  # noqa: E402
from argo.fresh import practice  # noqa: E402
from argo.fresh.cases import Case, read_cases, write_cases  # noqa: E402

DEFAULT_CONFIG = REPO / "configs" / "fresh_look.yaml"
WORLDS = (REPO / "data/worlds/ext-1", REPO / "data/worlds/ext-seed2")  # the two open worlds, never the exam world
FAKE_ENV = "ARGO_FRESH_FAKE"
MAX_TOKENS = 1024


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------- the wall


def real_names(worlds: Sequence[Path] = WORLDS) -> set[str]:
    """Every customer, port, ship and commodity name of the open worlds, from every split. Read here, on the
    script side: the practice maker itself never reads the world."""
    from argo.sim.course import Course

    names: set[str] = set()
    for world in worlds:
        course = Course.from_world(world)
        for split in ("train", "dev", *(s for s in course.splits if s not in ("train", "dev"))):
            for r in course.requests(split):
                names |= {r.customer, r.cargo.commodity, *r.port_names.values()}
                names |= {q.name for q in r.table}
    return names


def paul_path(value: str | None) -> Path | None:
    """The file of Paul's pairs. A relative path is read from the repo folder, not from the folder the script
    was started in."""
    if not value:
        return None
    path = Path(str(value)).expanduser()
    return path if path.is_absolute() else REPO / path


# ---------------------------------------------------------------------------- the cases of a round


def split_counts(total: int, filing_share: float, history_share: float) -> tuple[int, int, int]:
    """(filing, history, made-up) of round 1. 200 cases with shares 0.2 and 0.15 -> (40, 30, 130)."""
    n_file = round(total * filing_share)
    n_hist = round(total * history_share)
    return n_file, n_hist, max(0, total - n_file - n_hist)


def mixed(cases: Sequence[Case], seed: int) -> list[Case]:
    out = list(cases)
    random.Random(seed + 5500).shuffle(out)
    return out


def shapes_out(p: dict) -> tuple[str, ...]:
    """fresh.practice.shapes_out of the practice section `p`: the made-up shapes that are not made (default none)."""
    return tuple(p.get("shapes_out") or ())


def round1_cases(total: int, seed: int, p: dict, history: Sequence[Case], paul: Sequence[Case]) -> list[Case]:
    """Round 1: filing cases, real old cases, made-up Q1 and Q2 cases, and Paul's pairs on top.
    When there are fewer old cases than their share, made-up cases fill the gap. No case of a shape in
    fresh.practice.shapes_out, also none of Paul's: his cases of such a shape and their twins are left out
    (practice.without_shapes)."""
    n_file, n_hist, _ = split_counts(total, float(p.get("filing_share", 0.0)), float(p.get("history_share", 0.0)))
    old = list(history)[:n_hist]
    n_made = max(0, total - n_file - len(old))
    out = shapes_out(p)
    made = practice.cases_of(practice.make_requests(n_made, seed, shapes_out=out))
    made += practice.filing_cases(n_file, seed, shapes_out=out)
    return mixed([*made, *old, *practice.without_shapes(paul, out)], seed)


def weak_weights(path: Path | None) -> dict[str, float]:
    """The `weak_shapes` of a gate result file: shape -> factor. Empty when the file is missing or has none."""
    if path is None:
        return {}
    try:
        weak = json.loads(Path(path).read_text()).get("weak_shapes") or {}
        return {str(k): float(v) for k, v in weak.items()}
    except (OSError, ValueError, TypeError, AttributeError) as err:
        print(f"fresh_practice: cannot read weak shapes from {path} ({err!r}), going on without", file=sys.stderr)
        return {}


def earlier_run_dirs(runs: Path, run_id: str, resume: str | None) -> list[Path]:
    """The run folders of the earlier practice rounds: the one `--resume` points into
    (<run>/work/adapter), and the same run id with a smaller round number at its end
    ("fresh-practice-ext1-3" -> "...-1", "...-1b", "...-2", "...-2b"; "b" is the second try after a guard kill)."""
    out: list[Path] = []
    if resume:
        p = Path(resume)
        if p.name == "adapter" and p.parent.name == "work":
            out.append(p.parent.parent)
    m = re.fullmatch(r"(.*?)(\d+)b?", run_id)
    if m:
        for k in range(1, int(m.group(2))):
            out += [runs / f"{m.group(1)}{k}", runs / f"{m.group(1)}{k}b"]
    seen: set[Path] = set()
    return [d for d in out if not (d.resolve() in seen or seen.add(d.resolve()))]


def replay_of(dirs: Sequence[Path], n: int, seed: int) -> list[Case]:
    """Up to n cases of the earlier rounds' cases.jsonl, each case once, drawn with a fixed seed."""
    pool: dict[str, Case] = {}
    for d in dirs:
        for c in read_cases(d / "cases.jsonl"):
            pool.setdefault(c.case_id, c)
    cases = list(pool.values())
    return random.Random(seed + 5600).sample(cases, min(n, len(cases)))


def later_cases(total: int, seed: int, p: dict, weights: dict[str, float], replay: Sequence[Case]) -> list[Case]:
    """Round 2 and 3: new made-up cases with more of the weak shapes (filing cases at their usual share),
    plus cases of the earlier rounds. No new case of a shape in fresh.practice.shapes_out. The rounds of one
    night are all made with the key, so their cases have none; a replayed case of such a shape (a round made
    before the key was set) is left out with its twin (practice.without_shapes)."""
    out = shapes_out(p)
    new = practice.make_cases(total, seed, weights or None, filing_share=float(p.get("filing_share", 0.0)),
                              shapes_out=out)  # fmt: skip
    return mixed([*new, *practice.without_shapes(replay, out)], seed)


def s2_round_cases(total: int, seed: int, out: Sequence[str] = ()) -> list[Case]:
    from argo.fresh.solution2 import s2_cases

    return s2_cases(practice.make_requests(total, seed, shapes_out=out), seed)


def history_part(cfg: dict, seed: int) -> list[Case]:
    """The real old cases: history/train of the config's world, with the handbook and the documents and news
    from before the test weeks. Nothing else of the world is handed to the practice maker."""
    from argo.sim.course import Course

    course = Course.from_config(cfg)
    docs, news = course.before_stream()
    notes = bool(((cfg.get("fresh") or {}).get("cards") or {}).get("history_notes", False))
    cases = practice.history_cases(course.history("train"), course.handbook, docs, news, seed,
                                   before=course.stream_start, history_notes=notes)  # fmt: skip
    return practice.drop_copies(cases)


# ---------------------------------------------------------------------------- length


def token_counter(model: str, fake: bool) -> Callable[[Case], int]:
    """Tokens of one training line. Real: the model's tokenizer only (no weights are loaded). Fake: a guess."""
    if fake:
        return lambda case: len(case.prompt) // 4
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    from argo.models.train import n_tokens

    tokenizer = AutoTokenizer.from_pretrained(snapshot_download(model, local_files_only=True))
    return lambda case: n_tokens(case.example(), tokenizer)


def drop_long(cases: Sequence[Case], count: Callable[[Case], int], max_len: int = MAX_TOKENS) -> tuple[list[Case], int]:
    """(kept, dropped). A line that is too long would lose its answer when the trainer cuts it."""
    kept = [c for c in cases if count(c) <= max_len]
    return kept, len(cases) - len(kept)


# ---------------------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--round", type=int, required=True, dest="round_")
    ap.add_argument("--resume", default=None, help="adapter folder of the round before (rounds 2 and 3)")
    ap.add_argument("--weak", default=None, help="result.json of the gate that failed: its weak_shapes get more cases")
    ap.add_argument("--cases", type=int, default=None, help="replaces the round's own number of cases")
    ap.add_argument("--solution", type=int, choices=(1, 2), default=1)
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", dest="sets")
    ap.add_argument("--fake", action="store_true", help="dry run: no model, no training")
    a = ap.parse_args(argv)
    if a.fake:
        os.environ[FAKE_ENV] = "1"
    fake = os.environ.get(FAKE_ENV) == "1"

    t0 = time.time()
    cfg = apply_sets(load_config(a.config), a.sets)
    fresh = cfg.get("fresh") or {}
    p = fresh.get("practice") or {}
    model = str(fresh.get("model") or (cfg.get("brain") or {}).get("model"))
    seed = int((cfg.get("seeds") or {}).get("global", 0)) + a.round_ - 1  # a new round makes new cases
    run_dir = runs_root() / a.run_id
    info: dict = {"seed": seed, "solution": a.solution, "weak": {}, "replay": 0, "history": 0, "paul": 0,
                  "shapes_out": list(shapes_out(p))}  # fmt: skip

    if a.solution == 2:
        cases = s2_round_cases(a.cases or int(p.get("s2_cases", 3000)), seed, shapes_out(p))
    elif a.round_ <= 1:
        history = history_part(cfg, seed) if float(p.get("history_share", 0.0)) > 0 else []
        paul = practice.paul_cases(paul_path(p.get("paul_pairs")))
        cases = round1_cases(a.cases or int(p.get("cases", 6000)), seed, p, history, paul)
        used = sum(c.source == "paul" for c in cases)  # fewer than read when shapes_out leaves some out
        info |= {
            "history": sum(c.source == "history" for c in cases),
            "paul": len(paul),
            "paul_left_out": len(paul) - used,
        }
        if paul:  # the wall checks Paul's cases for the three operator rules only (they are about the real company)
            info["paul_real_names_checked"] = False
    else:
        extra, n_replay = int(p.get("extra_cases", 2000)), int(p.get("replay_cases", 1000))
        total = a.cases or extra
        if a.cases and extra:  # fewer new cases: the same share of old ones
            n_replay = min(n_replay, round(n_replay * a.cases / extra))
        weights = weak_weights(Path(a.weak) if a.weak else None)
        replay = replay_of(earlier_run_dirs(runs_root(), a.run_id, a.resume), n_replay, seed)
        cases = later_cases(total, seed, p, weights, replay)
        info |= {"weak": weights, "replay": len(replay)}
    if not cases:
        print("fresh_practice: no cases were made", file=sys.stderr)
        return 1

    # The wall, before anything is trained.
    run_dir.mkdir(parents=True, exist_ok=True)
    try:
        problems = practice.wall_problems(cases, real_names())
    except (OSError, ValueError, KeyError) as err:  # a world that cannot be read: the wall cannot be proven
        problems = [f"the real names could not be read, so the wall is not proven: {err!r}"]
    if problems:
        (run_dir / "wall_problems.txt").write_text("\n".join(problems) + "\n")
        print(f"fresh_practice: {len(problems)} wall problems, nothing is trained. The first ones:", file=sys.stderr)
        for line in problems[:10]:
            print("  " + line, file=sys.stderr)
        return 2

    max_len = min(MAX_TOKENS, int((cfg.get("brain") or {}).get("max_seq_length", MAX_TOKENS)))
    cases, dropped = drop_long(cases, token_counter(model, fake), max_len)
    if not cases:
        print(f"fresh_practice: all {dropped} cases are over {max_len} tokens, nothing to train on", file=sys.stderr)
        return 1
    write_cases(run_dir / "cases.jsonl", cases)
    print(f"fresh_practice: {len(cases)} cases, {dropped} dropped as too long", flush=True)

    from argo.fresh.system import make_trainer
    from argo.models.brain import LoraSettings, has_adapter

    resume = a.resume
    if resume and not fake and not has_adapter(resume):  # the night must go on: train without the old adapter
        print(f"fresh_practice: no adapter in {resume}, this round starts from the base model", file=sys.stderr)
        info["resume_missing"], resume = resume, None
    settings = LoraSettings.from_config(cfg.get("brain") or {}, model=model)
    try:
        out = make_trainer()([c.example() for c in cases], run_dir / "work", settings,
                             epochs=float(p.get("epochs", 1)), resume_from=resume)  # fmt: skip
    except Exception as err:  # noqa: BLE001 - the training failed: no done.json, exit 1
        print(f"fresh_practice: the training failed: {err!r}", file=sys.stderr)
        return 1
    if out.get("exit", 0) != 0 or (not fake and not has_adapter(out.get("adapter"))):
        print(f"fresh_practice: the training gave no adapter: {out}", file=sys.stderr)
        return 1

    done = {
        "run_id": a.run_id, "round": a.round_, "cases": len(cases), "dropped_long": dropped,
        "by_shape": dict(sorted(Counter(c.shape for c in cases).items())), "iters": out.get("iters"),
        "seconds": out.get("seconds"), "adapter": out.get("adapter"), "resumed_from": resume,
        "by_question": dict(sorted(Counter(c.question for c in cases).items())), "fake": fake,
        "total_seconds": round(time.time() - t0, 1), "finished": now_iso(), **info,
    }  # fmt: skip
    (run_dir / "done.json").write_text(json.dumps(done, indent=1) + "\n")
    print(json.dumps(done))
    return 0


if __name__ == "__main__":
    sys.exit(main())
