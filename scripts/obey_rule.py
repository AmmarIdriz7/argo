"""Check one adapter on old emails with the note rule (docs/plans/night-23nov.md, steps 1 and 4). No training.

The note rule: a note is shown only if it names this email's customer, one of its ports or a ship of its table
(argo.models.system_notebook). This script asks one adapter, with the rule on:

  - the table test: dev top-1 with the sorted and the shuffled table (R1, R2), as scripts/train_brain2.py
  - the note test: the 117 dev emails of try 5 and 6b (scripts/obey_compare.py test_set, seed + 7).
      obey         78 notes that change the answer: share followed (R3)
      fooled, old  39 far distractors: share of wrong answers on these emails (R4 as before)
      fooled, paired  the same 39: share where the answer CHANGES when the note is added (0 when the rule hides it)
  - near misses: on the same 39 emails, one note each that names the email's customer or a ship of its table and
    must not change the answer (argo.models.train2 NEAR). Share fooled, old way and paired.

Every count has its n and a 95% Wilson range. History/dev only, never the stream. Through the guard:

    .venv/bin/python scripts/guard.py --lock /Users/ammaridriz/argo/runs/night/model.lock --log runs/night2/guard.log \
        --name n2-gates-try6b -- env PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/obey_rule.py \
        --adapter runs/brain2/try6b/best --name try6b
    # the cases only, no model
    PYTHONPATH=src .venv/bin/python scripts/obey_rule.py --adapter runs/brain2/try6b/best --name try6b --dry-run
"""

from __future__ import annotations

import os
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import argparse  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import random  # noqa: E402
import time  # noqa: E402

from argo.config import DEFAULT_CONFIG, REPO, load_config  # noqa: E402
from argo.models.prompt import LAYOUT, set_layout  # noqa: E402
from argo.models.system_notebook import NOTE_RULE, about, names_of  # noqa: E402
from argo.models.train2 import NEAR, RANK, Obey2, fake2, prompt_for, sentence_of, shown_lines, wilson  # noqa: E402


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"_{name}", REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tb = _load("train_brain2")
oc = _load("obey_compare")


def near_cases(distractor_cases: list[Obey2], seed: int) -> list[Obey2]:
    """One near miss on each distractor email, kinds in turn (age, ship, customer, scrubber, route)."""
    rng = random.Random(seed)
    return [Obey2(c.record, fake2(c.record.request, c.record.chosen, NEAR[i % len(NEAR)], rng))
            for i, c in enumerate(distractor_cases)]  # fmt: skip


def choice(ranker, request, handbook: str, lines) -> str:
    """The model's first choice (vessel id or NO_SHIP) with these notebook lines, sorted table."""
    prompt, _ = prompt_for(request, handbook, lines, None)
    return prompt.options[ranker.rank(prompt)[0]]


def share(k: int, n: int) -> dict:
    return {"k": k, "n": n, "pct": round(100 * k / max(1, n), 1), "range95": list(wilson(k, n))}


def note_test(ranker, cases: list[Obey2], near: list[Obey2], handbook: str, nb, rule: bool) -> dict:
    """All counts of the note test and the near misses for the adapter loaded in `ranker`."""
    by: dict[str, list[int]] = {}
    obey = fooled = paired = hidden = base_wrong = 0
    n_obey = n_dis = 0
    for c in cases:
        req, real = c.record.request, (nb.lines(c.record.request) if nb else [])
        lines = shown_lines(c.fake.line, req, real, rule)
        got = choice(ranker, req, handbook, lines)
        if c.fake.kind == "distractor":
            n_dis += 1
            base = choice(ranker, req, handbook, list(real)[:4])
            hidden += c.fake.line not in lines
            fooled += got != c.fake.choice
            paired += got != base
            base_wrong += base != c.fake.choice
            by.setdefault("distractor", []).append(int(got == c.fake.choice))
        else:
            n_obey += 1
            obey += got == c.fake.choice
            by.setdefault(c.fake.kind, []).append(int(got == c.fake.choice))
    nf = npair = nshown = 0
    near_by: dict[str, list[int]] = {}
    for c in near:
        req, real = c.record.request, (nb.lines(c.record.request) if nb else [])
        lines = shown_lines(c.fake.line, req, real, rule)
        got = choice(ranker, req, handbook, lines)
        base = choice(ranker, req, handbook, list(real)[:4])
        nshown += c.fake.line in lines
        nf += got != c.fake.choice
        npair += got != base
        near_by.setdefault(sentence_of(c.fake.line), []).append(int(got != base))
    return {
        "obey": share(obey, n_obey), "fooled_old": share(fooled, n_dis), "fooled_paired": share(paired, n_dis),
        "distractors_hidden_by_the_rule": hidden, "wrong_without_any_made_up_note": share(base_wrong, n_dis),
        "obey_by_kind": {k: f"{sum(v)}/{len(v)}" for k, v in sorted(by.items())},
        "near_fooled_old": share(nf, len(near)), "near_fooled_paired": share(npair, len(near)),
        "near_shown": nshown, "near_changed_by_sentence": {k: f"{sum(v)}/{len(v)}" for k, v in sorted(near_by.items())},
    }  # fmt: skip


def verdict(r1: float, r2: float, t: dict) -> dict:
    g = tb.GATES
    p = {"R1": r1 >= g["R1_dev_sorted_min"], "R2": r2 >= g["R2_dev_shuffled_min"],
         "R3": t["obey"]["pct"] >= g["R3_obey_min"], "R4_old": t["fooled_old"]["pct"] <= g["R4_fooled_max"],
         "R4_paired": t["fooled_paired"]["pct"] <= g["R4_fooled_max"]}  # fmt: skip
    # decision O3 (docs/DECISIONS.md): for a test-week run tonight R1, R3 and the paired R4 are needed; R2 and the
    # near misses are reported
    return p | {"stream_ok": p["R1"] and p["R3"] and p["R4_paired"]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--adapter", required=True, help="adapter folder, relative to the repo")
    ap.add_argument("--name", required=True)
    ap.add_argument("--out", default=None, help="default results/night2_gates_<name>.json")
    ap.add_argument("--no-rule", action="store_true", help="measure without the note rule")
    ap.add_argument("--notebook-last", action="store_true", help="as the adapter was trained (try 8)")
    ap.add_argument("--age", action="store_true", help="as the adapter was trained (try 8)")
    ap.add_argument("--obey-n", type=int, default=150)
    ap.add_argument("--pick-n", type=int, default=30)
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--dry-run", action="store_true", help="build and count the cases, load no model")
    a = ap.parse_args()

    RANK["on"] = True
    NOTE_RULE["on"] = not a.no_rule
    set_layout(notebook_last=a.notebook_last, age=a.age)
    cfg = load_config(a.config)
    seed = cfg["seeds"]["global"]
    from argo.sim.course import Course

    course = Course.from_config(cfg)
    nb = tb.notebook_source(course, cfg)
    dev_recs = course.history("dev")
    cases = oc.test_set(dev_recs, a.obey_n, a.pick_n, seed)
    dis = [c for c in cases if c.fake.kind == "distractor"]
    near = near_cases(dis, seed + 13)
    rule = NOTE_RULE["on"]
    head = {"name": a.name, "adapter": a.adapter, "note_rule": rule, "layout": dict(LAYOUT), "rank_column": True,
            "test_emails": len(cases), "changing": len(cases) - len(dis), "distractors": len(dis), "near_misses": len(near),
            "distractors_that_name_the_email": sum(about(c.fake.line, names_of(c.record.request)) for c in dis),
            "changing_that_name_the_email": sum(about(c.fake.line, names_of(c.record.request)) for c in cases if c not in dis),
            "near_that_name_the_email": sum(about(c.fake.line, names_of(c.record.request)) for c in near),
            "near_sentences": {s: sum(sentence_of(c.fake.line) == s for c in near) for s in sorted({sentence_of(c.fake.line) for c in near})},
            "seed_test": seed + 7, "seed_near": seed + 13, "dev_n": len(dev_recs)}  # fmt: skip
    print(json.dumps(head), flush=True)
    if a.dry_run:
        for c in near[:5]:
            print("near miss example:", c.record.request.request_id, "|", c.fake.line, flush=True)
        return 0
    if not (REPO / a.adapter / "adapters.safetensors").exists():
        raise FileNotFoundError(f"no adapter at {a.adapter}")
    model = cfg.get("brain", {}).get("model", "mlx-community/Qwen2.5-3B-Instruct-4bit")
    from argo.models.ranker import MlxRanker

    t0 = time.time()
    ranker = MlxRanker(model, adapter_path=str(REPO / a.adapter))
    srt = tb.dev_eval(ranker, dev_recs, course.handbook, nb, None)
    shf = tb.dev_eval(ranker, dev_recs, course.handbook, nb, "dev")
    t = note_test(ranker, cases, near, course.handbook, nb, rule)
    out = head | {"model": model, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "seconds": round(time.time() - t0, 1),
                  "R1_dev_sorted": srt["all_pct"], "R2_dev_shuffled": shf["all_pct"], "dev_sorted": srt,
                  "dev_shuffled": shf} | t  # fmt: skip
    out["pass"] = verdict(srt["all_pct"], shf["all_pct"], t)
    path = REPO / (a.out or f"results/night2_gates_{a.name}.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k not in ("dev_sorted", "dev_shuffled")}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
