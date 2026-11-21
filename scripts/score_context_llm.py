"""Score the model router and the model librarian (docs/NIGHT_RUN.md B4.3, P5) and merge into
results/context_scores.json next to the keyword numbers (which stay as they are).

Model: the 3B base model, no adapter (MlxRanker). No free text: argo.models.llm_ask turns each stub prompt into a
multiple-choice question and reads the letter log-probabilities.

    router     Paul's templates, data/paraphrases.json, the real stream corrections (same cases as score_context.py)
    librarian  history news and documents (before the stream), same truth as the keyword librarian

Outside the wall (reads hidden truth to score). Loads a model, so run it through the guard:

    .venv/bin/python scripts/guard.py --name context-llm -- .venv/bin/python scripts/score_context_llm.py
"""

from __future__ import annotations

import os
import sys

sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
sys.path.append(os.path.dirname(os.path.abspath(__file__)))  # for score_context, after the stdlib (queue.py)

import argparse  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402

from score_context import FILL, TEMPLATES, paraphrase_cases, score_librarian, score_messages, stream_cases  # noqa: E402

from argo.config import REPO, load_config  # noqa: E402
from argo.context.librarian import LlmLibrarian  # noqa: E402
from argo.context.router import LlmRouter  # noqa: E402
from argo.models.llm_ask import librarian_ask, router_ask  # noqa: E402
from argo.sim.course import Course  # noqa: E402

MODEL = "mlx-community/Qwen2.5-3B-Instruct-4bit"


def short(r: dict) -> dict:
    return {"n": r["n"], "correct": r["correct"], "accuracy": r["accuracy"],
            "per_bin_recall": {b: v["recall"] for b, v in r["per_bin"].items()}}  # fmt: skip


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "results" / "context_scores.json"))
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--no-stream", action="store_true", help="skip the real stream corrections (faster)")
    a = ap.parse_args()

    from argo.models.ranker import MlxRanker

    t0 = time.time()
    ranker = MlxRanker(a.model)
    load_s = round(time.time() - t0, 1)
    cfg = load_config()
    course = Course.from_config(cfg)
    router = LlmRouter(router_ask(lambda: ranker))

    t1 = time.time()
    res = {"templates": score_messages(router, [(c, t.format(**FILL)) for c, t in TEMPLATES]),
           "paraphrases": score_messages(router, paraphrase_cases())}  # fmt: skip
    print("router", {k: short(v) for k, v in res.items()}, flush=True)
    if not a.no_stream:
        real, n_acc = stream_cases(course)
        sr = score_messages(router, real)
        sr["accepted_skipped"] = n_acc
        sr["wrong_distinct"] = sorted({(w["code"], w["want"], w["got"], w["message"]) for w in sr.pop("wrong")})
        res["stream_real"] = sr
    router_s = round(time.time() - t1, 1)

    t2 = time.time()
    lib = score_librarian(course, LlmLibrarian(librarian_ask(lambda: ranker)), until=course.stream_start)
    lib.pop("stream", None)  # empty: only history items were given
    lib.pop("not_scored_after_stream_end", None)
    lib_s = round(time.time() - t2, 1)

    path = a.out if a.out.startswith("/") else str(REPO / a.out)
    with open(path) as f:
        out = json.load(f)
    kw = out["router"]["keyword"]
    out["router"]["llm"] = res
    out["librarian"]["llm"] = lib
    out["llm_router"] = {k: short(v) for k, v in res.items()}
    out["llm_router_beats_keyword_on_paraphrases"] = res["paraphrases"]["accuracy"] > kw["paraphrases"]["accuracy"]
    h = lib["history"]
    out["llm_librarian"] = {"history": {k: h[k] for k in ("n", "n_news", "n_documents", "keep_accuracy",
                                                           "keep_precision", "keep_recall", "n_reopen",
                                                           "reopen_retired_right_entry", "wrong_retirements")}}  # fmt: skip
    out["llm_model"] = a.model + " (base, no adapter; letters scored by log-prob, no free text)"
    out["llm_seconds"] = {"load": load_s, "router": router_s, "librarian": lib_s}
    out["note"] = ("keyword numbers from scripts/score_context.py; llm_* and router.llm / librarian.llm from "
                   "scripts/score_context_llm.py (librarian: history items only)")  # fmt: skip
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
        f.write("\n")
    print("librarian history", out["llm_librarian"]["history"])
    print("keyword router paraphrases", kw["paraphrases"]["accuracy"], "llm", res["paraphrases"]["accuracy"])
    print(f"wrote {path} in {round(time.time() - t0, 1)} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
