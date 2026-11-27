"""Look at the delta by hand (docs/plans/delta-plan.md, step 1; the professor's points F2 and F10). No model.

    PYTHONPATH=src .venv/bin/python scripts/delta_look.py                   # writes the four files below
    PYTHONPATH=src .venv/bin/python scripts/delta_look.py --show REQ-01479  # one delta email, to read it by hand

The delta = the emails where the calculator's first ship is wrong (argo.eval.delta.in_delta). Look world ext-1,
stream and change exams round own, read from the calculator run runs/ext1-b3-full. Eval side: it reads the label
files, like scripts/error_analysis.py. Run folders are only read, never scored again. Writes:

  results/delta_look.jsonl      one line per delta email: the email, the ship table, the calculator's ship, the
                                right answer, the kind, the five tags, and what each listed run answered
  results/delta_clusters.json   counts per tag and per combination of tags (with n), right / n per kind for each
                                run, and a plain clustering of the email texts (word counts, cosine k-means, numpy)
  docs/DELTA_LOOK.md            the readable page for Paul, Anton and the paper
  docs/figures/delta_kinds.png  delta emails per kind, written down or never written (only if matplotlib is there)

The five tags of one delta email:
  kind      the hidden rule that decides the right answer (error_analysis.cause)
  where     where the rule is written: news, memo, handbook, only in corrections, nowhere
  shape     names one thing / needs a check of every row / changes the money
  seen      how often the same kind was seen before this email: delta emails of history/train, and the operator's
            corrections (feedback with accepted false) in runs/ext1-b3-full strictly before this email
  reason    does the operator's reply in runs/ext1-b3-full give a reason: yes, vague ("Nothing we have fits ..."),
            no ("No. Take <ship>."), or no reply (change exam emails never get feedback)
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(1, str(REPO / "scripts"))

from error_analysis import CAUSES, SHORT, cause, new_ship_ids, row_text, ship_name  # noqa: E402

from argo.eval import metrics  # noqa: E402
from argo.eval.delta import calculator_choice, in_delta  # noqa: E402
from argo.schemas import NO_SHIP  # noqa: E402

CALC_RUN = "ext1-b3-full"
RUNS = ["ext1-b4-full", "ext1-v2r-full", "ext1-v4a-r-full", "ext1-v4a-filter-r-full", "ext1-v4a-n6b-full",
        "ext1-v4c-n-s10-full"]  # fmt: skip
# later runs, used once done.json exists: the night of 26 to 27 Nov (hand notes, brains trained on the delta) and
# the rules in code of 27 Nov (hand notes or learned rules, with no model "-calc-" or with a model on top)
NIGHT_RUNS = ["ext1-hand-*-full", "ext1-v2-t*-full", "ext1-v4a-filter-calc-full", "ext1-handfilter-*-full",
              "ext1-v4a-rules-*-full"]  # fmt: skip
GROUPS = {"stream": "stream", "change@own": "change exams, round own"}
SEED = 20261125
KINDS = ["closed_port", "age_limit", "blocked_customer", "ets", "parana_scrubber", "ballast_habit", "maghreb_elbe"]
"""The kinds of the delta, in the order of the plan's table: written down first, then never written."""

# Where the rule is written. From CAUSES[kind][1] in error_analysis.py, made sharper for the two rules no document
# states: the operator's corrections state the ballast habit and the Maghreb refusal in words ("only in
# corrections"; for ballast also a few history operator notes), but the Parana correction never says why ("nowhere").
WHERE = {"closed_port": "news", "age_limit": "handbook", "blocked_customer": "memo", "ets": "memo",
         "parana_scrubber": "nowhere", "ballast_habit": "only in corrections", "maghreb_elbe": "only in corrections"}  # fmt: skip
WRITTEN = ("news", "memo", "handbook")  # part 1 of the plan (written down); the rest is part 2 (never written)
SHAPE = {"closed_port": "names one thing", "blocked_customer": "names one thing", "maghreb_elbe": "names one thing",
         "age_limit": "needs a check of every row", "parana_scrubber": "needs a check of every row",
         "ballast_habit": "needs a check of every row", "ets": "changes the money"}  # fmt: skip
TAGS = ("kind", "where", "shape", "seen_history", "seen_corrections", "reason")
STOP_N = 50  # the most common words of all emails are dropped before clustering
RESTARTS = 10


# ---------------------------------------------------------------- the tags (small pure functions)


def written(kind: str) -> bool:
    """Part 1 of the plan: the rule is in a news item, a memo or the handbook."""
    return WHERE[kind] in WRITTEN


def reason_given(message: str | None) -> str:
    """Does the operator's reply say why? 'no reply' for emails without feedback (change exams)."""
    if message is None:
        return "no reply"
    if re.fullmatch(r"No\. Take [^.]+\.", message.strip()):
        return "no"
    if message.startswith("Nothing we have fits"):
        return "vague"
    return "yes"


def seen_before(kind: str, at: datetime, corrections: list[tuple[datetime, str]]) -> int:
    """How many corrections of the same kind came strictly before `at`. corrections = [(received_at, kind)]."""
    return sum(1 for t, k in corrections if k == kind and t < at)


def bucket(n: int) -> str:
    return "0" if n == 0 else "1 to 9" if n < 10 else "10 or more"


def tags_of(e: dict) -> tuple:
    t = e["tags"]
    return (e["kind"], t["where"], t["shape"], bucket(t["seen_history"]), bucket(t["seen_corrections"]), t["reason"])


# ---------------------------------------------------------------- plain clustering (numpy only)


def words(text: str) -> list[str]:
    """Lower case words. Numbers (and the digits inside a word) are dropped."""
    return re.findall(r"[^\W\d_]+", text.lower())


def common_words(texts: list[str], n: int = STOP_N) -> list[str]:
    return [w for w, _ in Counter(w for t in texts for w in words(t)).most_common(n)]


def count_matrix(texts: list[str], stop: set[str]) -> tuple[np.ndarray, list[str]]:
    """One row per text, one column per word (not in `stop`), each cell the count of that word."""
    docs = [[w for w in words(t) if w not in stop] for t in texts]
    vocab = sorted({w for d in docs for w in d})
    col = {w: i for i, w in enumerate(vocab)}
    x = np.zeros((len(docs), len(vocab)))
    for i, d in enumerate(docs):
        for w in d:
            x[i, col[w]] += 1
    return x, vocab


def unit_rows(x: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(x, axis=1, keepdims=True)
    return x / np.where(norm == 0, 1, norm)


def kmeans_cosine(x: np.ndarray, k: int, seed: int = SEED, restarts: int = RESTARTS, steps: int = 100) -> np.ndarray:
    """Cosine k-means: every row and centre gets length 1; a row joins the centre it is most alike (largest dot
    product); a centre is the mean of its rows. Each restart starts from k random rows. Returns the cluster of each
    row for the restart with the largest summed likeness."""
    x = unit_rows(x)
    rng = np.random.default_rng(seed)
    best, best_score = None, -np.inf
    for _ in range(restarts):
        centres = x[rng.choice(len(x), size=k, replace=False)]
        labels = None
        for _ in range(steps):
            sims = x @ centres.T
            new = sims.argmax(axis=1)
            if labels is not None and np.array_equal(new, labels):
                break
            labels = new
            for j in range(k):
                members = x[labels == j]
                # an empty cluster restarts from the row that fits its own centre worst
                centres[j] = members.sum(axis=0) if len(members) else x[sims.max(axis=1).argmin()]
            centres = unit_rows(centres)
        sims = x @ centres.T
        score = float(sims.max(axis=1).sum())
        if score > best_score:
            best, best_score = sims.argmax(axis=1), score
    return best


def purity(clusters: list, kinds: list) -> float:
    """Share of emails whose kind is the most common kind of their cluster (1.0 = every cluster has one kind)."""
    most: dict = defaultdict(int)
    for (c, _), n in Counter(zip(clusters, kinds, strict=True)).items():
        most[c] = max(most[c], n)
    return round(sum(most.values()) / len(kinds), 3)


def chance_purity(clusters: list, kinds: list, seed: int = SEED, times: int = 200) -> float:
    """Purity of clusters of the same sizes with the emails dealt at random (mean of `times` deals)."""
    rng = random.Random(seed)
    deal = list(clusters)
    total = 0.0
    for _ in range(times):
        rng.shuffle(deal)
        total += purity(deal, kinds)
    return round(total / times, 3)


def cluster_report(texts: list[str], kinds: list[str], stop: set[str], seed: int = SEED) -> dict:
    """Cosine k-means with k = the number of kinds; clusters numbered 1, 2, ... from the largest."""
    k = len(set(kinds))
    x, vocab = count_matrix(texts, stop)
    raw = kmeans_cosine(x, k, seed)
    order = [c for c, _ in Counter(raw.tolist()).most_common()]
    clusters = [order.index(c) + 1 for c in raw.tolist()]
    table = {
        c: dict(Counter(kd for cl, kd in zip(clusters, kinds, strict=True) if cl == c)) for c in sorted(set(clusters))
    }
    top = {}
    for c in table:
        mean = x[np.array(clusters) == c].mean(axis=0)
        top[c] = [vocab[i] for i in np.argsort(-mean, kind="stable")[:6]]
    return {"n": len(texts), "k": k, "words": len(vocab), "purity": purity(clusters, kinds),
            "chance_purity": chance_purity(clusters, kinds, seed),
            "majority_share": round(Counter(kinds).most_common(1)[0][1] / len(kinds), 3),
            "cluster_x_kind": table, "top_words": top, "cluster_of": clusters}  # fmt: skip


# ---------------------------------------------------------------- reading the world and the runs


def finished_runs(runs_dir: Path) -> list[str]:
    """The fixed runs of the task, then any finished night run (done.json), skipping missing ones."""
    found = [r for r in RUNS if (runs_dir / r / "done.json").exists()]
    for pattern in NIGHT_RUNS:
        found += sorted(d.name for d in runs_dir.glob(pattern) if (d / "done.json").exists() and d.name not in found)
    return found


def when(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def route(req) -> str:
    c = req.cargo
    return f"{req.port_names.get(c.load_port, c.load_port)} to " + " / ".join(
        req.port_names.get(p, p) for p in c.discharge_ports)  # fmt: skip


def why(kind: str, req, right: str) -> str:
    """Why the calculator's ship (table line A) is wrong, in one line, from the public table and the kind."""
    a, cust = req.table[0], req.customer
    if kind == "closed_port":
        return "A port on this voyage (Alexandria) is closed, says the news item. The answer is no ship."
    if kind == "blocked_customer":
        return f"{cust} is blocked by a memo (overdue invoices). The answer is no ship."
    if kind == "age_limit":
        return f"{a.name} (line A) is built {a.build_year}; {cust} takes only ships of 15 years or younger (handbook)."
    if kind == "ballast_habit":
        return f"{a.name} (line A) must ballast {a.ballast_nm:,.0f} nm; the desk never ballasts over 4,500 nm (no document)."
    if kind == "maghreb_elbe":
        return f"{cust} refuses {a.name} (line A) after cargo claims; only the operator's corrections say so."
    if kind == "parana_scrubber":
        return f"{a.name} (line A) has a scrubber; {cust} takes no scrubber ships. No document says so."
    if kind == "ets":
        return f"With the EU carbon cost (memo) {ship_name(right, req)} earns more than {a.name} (line A)."
    return "Another rule."


def history_counts(course, new: set[str]) -> dict[str, dict]:
    """Delta emails of history/train per kind (the calculator's first ship is wrong), and how many carry a note."""
    out: dict = defaultdict(lambda: {"n": 0, "with_note": 0})
    for rid in course._split_ids["train"]:
        req, correct = course.request(rid), course.truth(rid).correct
        if (req.table[0].vessel_id if req.table else NO_SHIP) == correct:
            continue
        kind = cause(course._lab[rid], correct, new)
        out[kind]["n"] += 1
        out[kind]["with_note"] += bool(course._lab[rid].get("operator_note"))
    return dict(out)


def build(runs_dir: Path, run_ids: list[str]) -> tuple[list[dict], dict]:
    """The delta emails (one dict each) and what the clustering and the tables need. Eval side."""
    cfg, calc_rows = metrics.read_run(runs_dir / CALC_RUN)
    course = metrics.course_for_run(cfg)
    new = new_ship_ids(course)
    dec = metrics.decisions(calc_rows)
    key = metrics.answer_key(course, [r["request_id"] for r in dec])
    kind_of = {r["request_id"]: cause(course._lab[course.hidden_id(r["request_id"])], key[r["request_id"]].correct, new)
               for r in dec}  # fmt: skip
    feedback = {r["request_id"]: r for r in calc_rows if r["kind"] == "feedback"}
    stream_at = {r["request_id"]: when(r["received_at"]) for r in metrics.rows_of(dec, "stream")}
    corrections = [
        (stream_at[rid], kind_of[rid]) for rid, f in feedback.items() if not f["accepted"] and rid in stream_at
    ]
    history = history_counts(course, new)
    answers: dict[str, dict] = {}
    systems = {}
    safe: dict[str, dict] = {}  # right / n on the emails where the calculator is right (the safe score)
    for run in run_ids:
        rcfg, rrows = metrics.read_run(runs_dir / run)
        if rcfg.get("data_version") != cfg.get("data_version"):
            raise SystemExit(f"{run} is on another world ({rcfg.get('data_version')})")
        systems[run] = rcfg.get("system")
        rdec = metrics.decisions(rrows)
        answers[run] = {(g, r["request_id"]): r["choice"] for g in GROUPS for r in metrics.rows_of(rdec, g)}
        safe[run] = {}
        for g in GROUPS:
            hits = [answers[run][(g, r["request_id"])] == key[r["request_id"]].correct
                    for r in metrics.rows_of(dec, g) if not in_delta(r, key) and (g, r["request_id"]) in answers[run]]  # fmt: skip
            safe[run][g] = {"right": sum(hits), "n": len(hits)}
    emails = []
    for g in GROUPS:
        for row in metrics.rows_of(dec, g):
            if not in_delta(row, key):
                continue
            rid = row["request_id"]
            req, k, right = course.request(rid), kind_of[rid], key[rid].correct
            reply = feedback.get(rid, {}).get("message") if g == "stream" else None
            calc = calculator_choice(row)
            said = {run: {"choice": a[(g, rid)], "right": a[(g, rid)] == right} for run, a in answers.items()
                    if (g, rid) in a}  # fmt: skip
            emails.append({
                "request_id": rid, "split": row["split"], "round": row.get("round") if g != "stream" else None,
                "group": g, "received_at": row["received_at"], "week": row.get("week"), "sender": req.email.sender,
                "customer": req.customer,
                "route": route(req), "subject": req.email.subject, "body": req.email.body,
                "table": [row_text(q) for q in req.table], "calculator": calc,
                "calculator_ship": ship_name(calc, req), "right": right, "right_answer": ship_name(right, req),
                "kind": k, "kind_label": CAUSES[k][0], "why": why(k, req, right), "operator_reply": reply,
                "exam_change": key[rid].exam_change,
                "tags": {"where": WHERE.get(k, "other"), "shape": SHAPE.get(k, "other"),
                         "seen_history": history.get(k, {}).get("n", 0),
                         "seen_corrections": seen_before(k, when(row["received_at"]), corrections),
                         "reason": reason_given(reply)},
                "runs": said,
            })  # fmt: skip
    all_texts = [f"{r.email.subject}\n{r.email.body}" for g in GROUPS for r in
                 (course.request(x["request_id"]) for x in metrics.rows_of(dec, g))]  # fmt: skip
    return emails, {"systems": systems, "safe": safe, "history": history, "all_texts": all_texts,
                    "n_emails": {g: len(metrics.rows_of(dec, g)) for g in GROUPS}}  # fmt: skip


# ---------------------------------------------------------------- counts


def tag_counts(emails: list[dict]) -> dict:
    out: dict = {"n": len(emails), "tags": {t: {} for t in TAGS}}
    for e in emails:
        for t, v in zip(TAGS, tags_of(e), strict=True):
            out["tags"][t][v] = out["tags"][t].get(v, 0) + 1
    combos = Counter(tags_of(e) for e in emails)
    out["combos"] = [
        dict(zip(TAGS, c, strict=True)) | {"n": n} for c, n in sorted(combos.items(), key=lambda kv: -kv[1])
    ]
    return out


def by_kind(emails: list[dict], history: dict) -> dict:
    out = {}
    for k in KINDS:
        mine = [e for e in emails if e["kind"] == k]
        per = {}
        for g in GROUPS:
            seen = [e["tags"]["seen_corrections"] for e in mine if e["group"] == g]
            per[g] = {"n": len(seen), "corrections_before": {"min": min(seen), "median": statistics.median(seen),
                                                             "max": max(seen)} if seen else None,
                      "reason": dict(Counter(e["tags"]["reason"] for e in mine if e["group"] == g))}  # fmt: skip
        out[k] = {"label": SHORT[k], "where": WHERE[k], "shape": SHAPE[k], "written": written(k),
                  "history": history.get(k, {"n": 0, "with_note": 0}), "groups": per}  # fmt: skip
    return out


def run_scores(emails: list[dict], systems: dict, safe: dict | None = None) -> dict:
    """Right / n per run, group and kind, on the delta emails the run answered; plus the safe score if given."""
    out = {}
    for run, system in systems.items():
        res = {"system": system, "groups": {}, "safe": (safe or {}).get(run, {})}
        for g in GROUPS:
            mine = [e for e in emails if e["group"] == g and run in e["runs"]]
            per = {k: {"right": sum(e["runs"][run]["right"] for e in mine if e["kind"] == k),
                       "n": sum(e["kind"] == k for e in mine)} for k in KINDS}  # fmt: skip
            part = {
                p: [e for e in mine if written(e["kind"]) == (p == "written")] for p in ("written", "never written")
            }
            res["groups"][g] = {"all": {"right": sum(e["runs"][run]["right"] for e in mine), "n": len(mine)},
                                "by_kind": per,
                                "by_part": {p: {"right": sum(e["runs"][run]["right"] for e in v), "n": len(v)}
                                            for p, v in part.items()}}  # fmt: skip
        out[run] = res
    return out


def clustering(emails: list[dict], all_texts: list[str]) -> dict:
    """The two clusterings. Each is also held against the sender (the broker who wrote the email)."""
    stop = common_words(all_texts)
    kinds = [e["kind"] for e in emails]
    senders = [e["sender"] for e in emails]
    out = {"what": "cosine k-means on word counts, k = number of kinds, best of RESTARTS restarts",
           "seed": SEED, "restarts": RESTARTS, "stop_words": stop}  # fmt: skip
    for name, texts in (("email_text", [f"{e['subject']}\n{e['body']}" for e in emails]),
                        ("customer_route", [f"{e['customer']} {e['route']}" for e in emails])):  # fmt: skip
        rep = cluster_report(texts, kinds, set(stop))
        rep["purity_sender"] = purity(rep["cluster_of"], senders)
        rep["chance_sender"] = chance_purity(rep["cluster_of"], senders)
        out[name] = rep
    return out


def reading_lists(emails: list[dict], seed: int = SEED, skip: set[str] | None = None) -> dict[str, list[str]]:
    """Two lists of 10 ids, spread over the kinds: each kind's stream emails first, then its change exam emails
    (each part shuffled with the seed); then one id per kind in turn; Paul and Anton take turns. Ids in `skip`
    (the worked examples of the page) are left out, so nobody reads the answer first."""
    rng = random.Random(seed)
    skip = skip or set()
    queues = {}
    for k in KINDS:
        parts = [[e["request_id"] for e in emails if e["kind"] == k and e["group"] == g and e["request_id"] not in skip]
                 for g in GROUPS]  # fmt: skip
        for p in parts:
            rng.shuffle(p)
        queues[k] = [rid for p in parts for rid in p]
    picks: list[str] = []
    while len(picks) < 20 and any(queues.values()):
        for k in KINDS:
            if queues[k] and len(picks) < 20:
                picks.append(queues[k].pop(0))
    return {"Paul": picks[0::2], "Anton": picks[1::2]}


# ---------------------------------------------------------------- the page


def few(n: int) -> str:
    return " ⚠" if n < metrics.TOO_FEW else ""


def frac(d: dict | None) -> str:
    if not d or not d["n"]:
        return "-"
    return f"{d['right']}/{d['n']}{few(d['n'])}"


def md_counts(res: dict) -> list[str]:
    lines = ["| Kind of delta | Where the rule is written | Shape | Stream | Change exams | Both |",
             "|---|---|---|---:|---:|---:|"]  # fmt: skip
    for part in (True, False):
        ks = [k for k in KINDS if written(k) == part]
        for k in ks:
            b = res["by_kind"][k]
            s, c = b["groups"]["stream"]["n"], b["groups"]["change@own"]["n"]
            lines.append(
                f"| {SHORT[k]} | {b['where']} | {b['shape']} | {s}{few(s)} | {c}{few(c)} | {s + c}{few(s + c)} |"
            )
        s = sum(res["by_kind"][k]["groups"]["stream"]["n"] for k in ks)
        c = sum(res["by_kind"][k]["groups"]["change@own"]["n"] for k in ks)
        name = "Part 1, written down" if part else "Part 2, never written"
        lines.append(f"| **{name}** | | | **{s}** | **{c}** | **{s + c}** |")
    n = res["n"]
    lines.append(f"| **All delta emails** | | | **{n['stream']}** of {res['n_emails']['stream']} | "
                 f"**{n['change@own']}** of {res['n_emails']['change@own']} | **{n['all']}** |")  # fmt: skip
    return lines


def spread(d: dict | None) -> str:
    return "-" if not d else f"{d['median']:g} ({d['min']} to {d['max']})"


def md_tags(res: dict) -> list[str]:
    lines = ["| Kind | Where written | Shape | Seen in history/train (with a note) | Corrections before: stream "
             "| Corrections before: change exams | Reply gives a reason (stream): yes / vague / no |",
             "|---|---|---|---:|---:|---:|---:|"]  # fmt: skip
    for k in KINDS:
        b = res["by_kind"][k]
        st, ch = b["groups"]["stream"], b["groups"]["change@own"]
        r = st["reason"]
        lines.append(f"| {SHORT[k]} | {b['where']} | {b['shape']} | {b['history']['n']} ({b['history']['with_note']}) | "
                     f"{spread(st['corrections_before'])} | {spread(ch['corrections_before'])} | "
                     f"{r.get('yes', 0)} / {r.get('vague', 0)} / {r.get('no', 0)} (n = {st['n']}{few(st['n'])}) |")  # fmt: skip
    return lines


def md_tag_totals(res: dict) -> list[str]:
    lines = ["| Tag | Value | Stream | Change exams | Both |", "|---|---|---:|---:|---:|"]
    names = {"where": "where written", "shape": "shape", "seen_history": "seen in history/train",
             "seen_corrections": "corrections before", "reason": "reply gives a reason"}  # fmt: skip
    for t, name in names.items():
        vals = sorted(res["tags"]["all"]["tags"][t], key=lambda v: -res["tags"]["all"]["tags"][t][v])
        for v in vals:
            s = res["tags"]["stream"]["tags"][t].get(v, 0)
            c = res["tags"]["change@own"]["tags"][t].get(v, 0)
            lines.append(f"| {name} | {v} | {s} | {c} | {s + c} |")
    return lines


def md_runs(res: dict, g: str) -> list[str]:
    head = ("| Run | System | " + " | ".join(SHORT[k] for k in KINDS) +
            " | Part 1 written | Part 2 never written | All delta | Safe (calculator right) |")  # fmt: skip
    lines = [head, "|---|---|" + "---:|" * (len(KINDS) + 4)]
    for run, r in res["runs"].items():
        gr = r["groups"][g]
        if not gr["all"]["n"]:
            continue
        cells = [frac(gr["by_kind"][k]) for k in KINDS]
        cells += [frac(gr["by_part"]["written"]), frac(gr["by_part"]["never written"]), frac(gr["all"]),
                  frac(r["safe"].get(g))]  # fmt: skip
        lines.append(f"| `{run}` | {r['system']} | " + " | ".join(cells) + " |")
    return lines


def pick_examples(emails: list[dict], seed: int = SEED) -> dict[str, list[dict]]:
    """Up to 5 per kind: up to 3 stream emails (they have the operator's reply), the rest change exam emails."""
    rng = random.Random(seed)
    out = {}
    for k in KINDS:
        st = [e for e in emails if e["kind"] == k and e["group"] == "stream"]
        ch = [e for e in emails if e["kind"] == k and e["group"] != "stream"]
        rng.shuffle(st)
        rng.shuffle(ch)
        take = st[:3] + ch[: 5 - min(3, len(st))]
        out[k] = (take + st[3:])[:5]
    return out


def md_examples(emails: list[dict]) -> list[str]:
    lines = []
    for k, ex in pick_examples(emails).items():
        lines += [f"### {SHORT[k]} ({WHERE[k]}, {SHAPE[k]})", ""]
        for e in ex:
            where = "stream" if e["group"] == "stream" else f"change exam {e['exam_change']}"
            lines.append(f"- **{e['request_id']}** ({where}, {e['received_at'][:10]}). {e['customer']}, {e['route']}. "
                         f"Calculator: {e['calculator_ship']}. Right: {e['right_answer']}.  ")  # fmt: skip
            lines.append(f"  Why: {e['why']}" + (f' Operator: "{e["operator_reply"]}"' if e["operator_reply"] else ""))
        lines.append("")
    return lines


def md_cluster(rep: dict) -> list[str]:
    lines = ["| Cluster | n | Top words | " + " | ".join(SHORT[k] for k in KINDS) + " |",
             "|---|---:|---|" + "---:|" * len(KINDS)]  # fmt: skip
    for c, row in rep["cluster_x_kind"].items():
        n = sum(row.values())
        lines.append(
            f"| {c} | {n} | {', '.join(rep['top_words'][c])} | " + " | ".join(str(row.get(k, 0)) for k in KINDS) + " |"
        )
    return lines


def mixed_kinds(rep: dict) -> list[str]:
    """Kinds that lead no cluster, each with the cluster that holds most of its emails: 'a of n in the cluster led
    by <kind>'."""
    table = rep["cluster_x_kind"]
    lead = {c: max(row, key=row.get) for c, row in table.items()}
    out = []
    for k in KINDS:
        n = sum(row.get(k, 0) for row in table.values())
        if not n or k in lead.values():
            continue
        home = max(table, key=lambda c: table[c].get(k, 0))
        out.append(f"{SHORT[k]} ({table[home].get(k, 0)} of {n} sit in the cluster led by {SHORT[lead[home]]})")
    return out


def plain_reading(cl: dict) -> str:
    """What the two clusterings show, in plain words, from their purity against chance."""
    t, c = cl["email_text"], cl["customer_route"]
    gain_t, gain_c = t["purity"] - t["chance_purity"], c["purity"] - c["chance_purity"]
    how = "barely" if gain_t < 0.1 else "only partly" if gain_t < 0.3 else "fairly well"
    text = (f"**What it shows.** The whole email {how} sorts the delta by kind ({t['purity']:.2f} against chance "
            f"{t['chance_purity']:.2f}).")  # fmt: skip
    if t["purity_sender"] - t["chance_sender"] > gain_t + 0.1:
        text += (f" Its clusters follow the broker who wrote the email instead: held against the sender, the same "
                 f"clusters have purity {t['purity_sender']:.2f} (chance {t['chance_sender']:.2f}). Most of their top "
                 "words are greetings, abbreviations and broker names.")  # fmt: skip
    if gain_c > gain_t + 0.1:
        text += (f" The customer and route words alone sort it much better ({c['purity']:.2f}, chance "
                 f"{c['chance_purity']:.2f}). So the email text alone does not show the rule: the rule hides in a "
                 "name (the customer, the port), and most of the email is about other things.")  # fmt: skip
    mixed = mixed_kinds(c)
    if mixed:
        text += (" Even the names do not separate every kind: " + "; ".join(mixed) + ". Those emails share the "
                 "customer and the ports with another kind; only the ship table tells them apart.")  # fmt: skip
    return text


def why_hard(res: dict) -> str:
    n, k, h = res["n"], res["by_kind"], res["tags"]
    part1 = sum(k[x]["groups"]["stream"]["n"] for x in KINDS if written(x))
    part2 = n["stream"] - part1
    shape_s = h["stream"]["tags"]["shape"]
    rs = h["stream"]["tags"]["reason"]
    unseen = [x for x in KINDS if k[x]["history"]["n"] == 0]
    unseen_n = sum(k[x]["groups"]["stream"]["n"] + k[x]["groups"]["change@own"]["n"] for x in unseen)
    hist_total = sum(v["n"] for v in res["history"].values())
    ch0 = sum(1 for e in res["emails"] if e["group"] != "stream" and e["tags"]["seen_corrections"] == 0)
    b4 = res["runs"].get("ext1-b4-full", {}).get("groups", {}).get("stream")
    v2 = res["runs"].get("ext1-v2r-full", {}).get("groups", {}).get("stream")
    par = k["parana_scrubber"]["groups"]["stream"]
    cl = res["clustering"]
    text = (f"The delta of the look world is {n['stream']} of {res['n_emails']['stream']} stream emails and "
            f"{n['change@own']} of {res['n_emails']['change@own']} change exam emails (round own). Every one of them "
            f"is decided by one of {len(KINDS)} rules. In the stream, {part1} of {n['stream']} are part 1: the rule is "
            f"written in a news item, a memo or the handbook. The other {part2} are part 2: no document states the "
            f"rule. Three things make the delta hard. First, for most delta emails the rule cannot be seen in the "
            f"email alone. {shape_s.get('needs a check of every row', 0)} of {n['stream']} stream delta emails need a check of "
            f"every row of the ship table (age, scrubber, ballast distance), and "
            f"{shape_s.get('changes the money', 0)} need the money done again (EU carbon cost); only "
            f"{shape_s.get('names one thing', 0)} name one thing (a port, a customer, a ship). The plain clustering "
            f"agrees: the email words give clusters with purity {cl['email_text']['purity']:.2f} (chance "
            f"{cl['email_text']['chance_purity']:.2f}), the customer and route words "
            f"{cl['customer_route']['purity']:.2f} (chance {cl['customer_route']['chance_purity']:.2f}). Second, there "
            f"is almost nothing to learn from. History/train (the past emails the brain is trained on) has "
            f"{hist_total} delta emails, and "
            f"{len(unseen)} of the {len(KINDS)} kinds ({', '.join(SHORT[x] for x in unseen)}) never occur there; "
            f"these kinds hold {unseen_n} of {n['all']} delta emails (stream and change exams). In the change exams, "
            f"{ch0} of {n['change@own']} delta emails come before the operator corrected even one email of their kind. "
            f"Third, the operator often does not say "
            f"why: of the {n['stream']} stream corrections, {rs.get('yes', 0)} give a reason, {rs.get('vague', 0)} only "
            f"say \"Nothing we have fits\" and {rs.get('no', 0)} say only \"No. Take <ship>.\"; for the Parana rule it "
            f"is {par['reason'].get('yes', 0)} of {par['n']} with a reason.")  # fmt: skip
    if b4 and v2:
        bp, vp = b4["by_part"], v2["by_part"]
        text += (f" The result on the stream: the limit B4 (the calculator plus every written rule) gets "
                 f"{frac(bp['written'])} of part 1 and {frac(bp['never written'])} of part 2; the trained model V2-r "
                 f"gets {frac(vp['written'])} and {frac(vp['never written'])}: it copies the calculator.")  # fmt: skip
    best = max((r for r in res["runs"] if r != "ext1-b4-full"), default=None,
               key=lambda r: res["runs"][r]["groups"]["stream"]["by_part"]["never written"]["right"])  # fmt: skip
    if best:
        r = res["runs"][best]
        text += (f" The most part 2 emails right of the runs above: `{best}` with "
                 f"{frac(r['groups']['stream']['by_part']['never written'])}; its safe score is "
                 f"{frac(r['safe'].get('stream'))} (the calculator: all of them).")  # fmt: skip
    return text


def markdown(res: dict) -> str:
    n = res["n"]
    cl = res["clustering"]
    lists = res["reading"]
    fig = res["figure"]
    runs = ", ".join(f"`{r}`" for r in res["runs"])
    lines = [
        "# The delta of the look world, by hand",
        "",
        "Written by `scripts/delta_look.py` (step 1 of `docs/plans/delta-plan.md`, the professor's points F2 and F10). "
        "No model. Look world ext-1, from run logs that exist. Every number below comes from "
        "`results/delta_look.jsonl` and `results/delta_clusters.json`. ⚠ = fewer than 20 emails, too few to trust.",
        "",
        "## What the delta is",
        "",
        "The **calculator** (system B3) takes the ship that earns the most money: line A of the ship table, or no "
        "ship when the table is empty. The **delta** is every email where that answer is wrong. Only there can "
        "learning show, because on all other emails the calculator is already right. Each delta email is wrong "
        "because of one hidden **rule** (we call it the *kind*): a closed port, a blocked customer, an age limit, and "
        "so on. A **change exam** email is an extra test email about one change (a port closes, a customer is "
        "blocked, ...), asked at its own date while the change holds (round own); it never gets feedback. The "
        "**operator** is the simulated person who answers Argo; in the calculator run the operator corrects every "
        "delta email of the stream. The **safe score** is right / n on the other emails, where the calculator is "
        "right: a version that wins delta emails by breaking safe ones is not better.",
        "",
        f"Delta emails: **{n['stream']}** of {res['n_emails']['stream']} stream emails and **{n['change@own']}** of "
        f"{res['n_emails']['change@own']} change exam emails (round own); {n['all']} in all. These match "
        "`results/delta_scores_ext1.md` (B3: delta n = 100 and 243).",
        "",
        "## How many of each kind",
        "",
        *md_counts(res),
        "",
        "The plan's table said 25 closed-port emails; 5 of them have an empty table, so the calculator already says "
        "no ship and they are not in the delta.",
        "",
        "## The cluster table: five tags per delta email",
        "",
        "- **Kind:** the hidden rule that decides the right answer.",
        "- **Where written:** news, memo, handbook (part 1, written down), only in corrections (the operator says "
        "the rule in a correction, and for the ballast habit also in history notes), nowhere (not even the "
        "correction says why).",
        "- **Shape:** *names one thing* (a port, a customer, a ship), *needs a check of every row* (age, scrubber, "
        "ballast distance), *changes the money* (EU carbon cost).",
        "- **Seen before:** delta emails of the same kind in history/train (the training data; in brackets how many "
        "have an operator note), and the operator's corrections of the same kind in the calculator run "
        "(`runs/ext1-b3-full`) strictly before this email: median (lowest to highest).",
        "- **Reason:** does the operator's correction say why? *yes* (a reason in words), *vague* (\"Nothing we have "
        'fits this customer or this voyage. Decline."), *no* (only "No. Take <ship>."). Change exam emails get no '
        "reply.",
        "",
        *md_tags(res),
        "",
        "The same tags counted over all delta emails (each combination of the five tags, with n, is in "
        "`results/delta_clusters.json`, key `tags`):",
        "",
        *md_tag_totals(res),
        "",
    ]
    if fig:
        lines += [f"![Delta emails per kind]({fig})", "",
                  "Figure: delta emails per kind, stream (left) and change exams (right). Blue = the rule is written "
                  "down (part 1), orange = never written (part 2).", ""]  # fmt: skip
    else:
        lines += ["(No figure: matplotlib is not installed.)", ""]
    lines += [
        "## Which runs get which kind right",
        "",
        f"Right / n on the delta emails. Runs: {runs} (only finished runs). A run with `-calc-` in its name "
        "has no model: code applies the notes and the first line that is left is the answer.",
        "",
        "Stream:",
        "",
        *md_runs(res, "stream"),
        "",
        "Change exams, round own:",
        "",
        *md_runs(res, "change@own"),
        "",
        "## Example emails, 3 to 5 per kind",
        "",
        "Customer, route, the calculator's ship, the right answer, and why (from the hidden label, eval side). Stream "
        "examples also show the operator's correction.",
        "",
        *md_examples(res["emails"]),
        "## Plain clustering of the email texts (no model)",
        "",
        f"Each delta email becomes word counts: lower case words, numbers dropped, and the {STOP_N} most common "
        f"words of all {len(res['all_texts'])} stream and change exam emails dropped. Then **k-means** puts the emails "
        "into k groups (clusters) so that the emails of one group use similar words. *Cosine* means two emails count "
        "as alike when they use the same words in the same proportions, whatever their length. Here "
        f"k = {cl['email_text']['k']} (the number of kinds), seed {SEED}, best of {RESTARTS} restarts. **Purity** = "
        "the share of emails whose kind is the most common kind of their cluster (1.0 = each cluster holds one kind). "
        "**Chance** = the purity of clusters of the same sizes with the emails dealt at random (mean of 200 deals).",
        "",
        f"- Whole email (subject and body), n = {cl['email_text']['n']}, {cl['email_text']['words']} words: purity "
        f"**{cl['email_text']['purity']:.2f}**, chance {cl['email_text']['chance_purity']:.2f}.",
        f"- Customer and route words only, n = {cl['customer_route']['n']}, {cl['customer_route']['words']} words: "
        f"purity **{cl['customer_route']['purity']:.2f}**, chance {cl['customer_route']['chance_purity']:.2f}.",
        f"- Putting every email in one cluster would give {cl['email_text']['majority_share']:.2f}.",
        "",
        plain_reading(cl),
        "",
        "Whole email, cluster x kind:",
        "",
        *md_cluster(cl["email_text"]),
        "",
        "Customer and route words, cluster x kind:",
        "",
        *md_cluster(cl["customer_route"]),
        "",
        "## What is in the delta and why it is hard",
        "",
        why_hard(res),
        "",
        "## For Paul and Anton: read 10 delta emails each",
        "",
        "Print one email with its ship table, the calculator's ship and the right answer (no model, no kind shown):",
        "",
        "    PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python scripts/delta_look.py --show REQ-01479",
        "",
        "Write in a few lines why the calculator was wrong. Only then look at the kind in `results/delta_look.jsonl`. "
        f"The ids are spread over the kinds (seed {SEED}).",
        "",
    ]
    for who, ids in lists.items():
        lines += [f"**{who}:**", ""]
        lines += [f"{i}. `{rid}`: why was the calculator wrong? ..." for i, rid in enumerate(ids, 1)]
        lines.append("")
    return "\n".join(lines)


def figure(res: dict, path: Path) -> bool:
    """Delta emails per kind, written down (blue) or never written (orange). False when matplotlib is missing."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import Patch
    except ImportError:
        return False
    blue, orange, ink = "#2a78d6", "#eb6834", "#52514e"
    kinds = KINDS[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    for ax, g in zip(axes, GROUPS, strict=True):
        vals = [res["by_kind"][k]["groups"][g]["n"] for k in kinds]
        ax.barh(range(len(kinds)), vals, height=0.6, color=[blue if written(k) else orange for k in kinds])
        for i, v in enumerate(vals):
            ax.text(v + max(vals) * 0.02, i, str(v), va="center", fontsize=8, color=ink)
        ax.set_title(f"{GROUPS[g]} (n = {res['n'][g]})", fontsize=10)
        ax.set_xlim(0, max(vals) * 1.15)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(colors=ink, labelsize=8)
    axes[0].set_yticks(range(len(kinds)), [SHORT[k] for k in kinds])
    fig.legend(handles=[Patch(color=blue, label="written down (news, memo, handbook)"),
                        Patch(color=orange, label="never written (only in corrections, or nowhere)")],
               loc="lower center", ncol=2, frameon=False, fontsize=8)  # fmt: skip
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return True


def show(runs_dir: Path, rid: str) -> str:
    """One email to read by hand: email, ship table, the calculator's ship and the right answer, but not the kind."""
    course = metrics.course_for_run(metrics.read_run(runs_dir / CALC_RUN)[0])
    req = course.request(rid)
    right = metrics.answer_key(course, [rid])[rid].correct
    calc = req.table[0].vessel_id if req.table else NO_SHIP
    return "\n".join([f"{req.request_id}, received {req.received_at:%d %b %Y %H:%M}, week {req.week}",
                      f"Customer: {req.customer}. Route: {route(req)}.", "", f"Subject: {req.email.subject}", "",
                      req.email.body.strip(), "", f"Ship table ({len(req.table)} rows, most money first):",
                      *[f"  {row_text(q)}" for q in req.table], "",
                      f"The calculator takes: {ship_name(calc, req)}", f"The right answer: {ship_name(right, req)}",
                      "", "Why was the calculator wrong? Write it down before you look at the kind."])  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--runs-dir", default=str(REPO / "runs"))
    ap.add_argument(
        "--results", default=str(REPO / "results"), help="folder for delta_look.jsonl and delta_clusters.json"
    )
    ap.add_argument("--doc", default=str(REPO / "docs" / "DELTA_LOOK.md"))
    ap.add_argument("--figure", default=str(REPO / "docs" / "figures" / "delta_kinds.png"))
    ap.add_argument("--show", default=None, help="print one email to read by hand, then stop")
    a = ap.parse_args(argv)
    runs_dir = Path(a.runs_dir)
    if a.show:
        print(show(runs_dir, a.show))
        return 0
    run_ids = finished_runs(runs_dir)
    emails, extra = build(runs_dir, run_ids)
    n = {g: sum(e["group"] == g for e in emails) for g in GROUPS} | {"all": len(emails)}
    res = {"n": n, "n_emails": extra["n_emails"], "history": extra["history"], "emails": emails,
           "all_texts": extra["all_texts"], "by_kind": by_kind(emails, extra["history"]),
           "tags": {g: tag_counts([e for e in emails if e["group"] == g]) for g in GROUPS} | {"all": tag_counts(emails)},
           "runs": run_scores(emails, extra["systems"], extra["safe"]),
           "clustering": clustering(emails, extra["all_texts"])}  # fmt: skip
    shown = {e["request_id"] for ex in pick_examples(emails).values() for e in ex}
    res["reading"] = reading_lists(emails, skip=shown)
    for e, c1, c2 in zip(emails, res["clustering"]["email_text"]["cluster_of"],
                         res["clustering"]["customer_route"]["cluster_of"], strict=True):  # fmt: skip
        e["cluster"] = {"email_text": c1, "customer_route": c2}
    made = figure(res, Path(a.figure))
    res["figure"] = os.path.relpath(Path(a.figure).resolve(), Path(a.doc).resolve().parent) if made else None
    out = Path(a.results)
    out.mkdir(parents=True, exist_ok=True)
    (out / "delta_look.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in emails))
    keep = {k: v for k, v in res.items() if k not in ("emails", "all_texts")}
    keep = {"what": "the delta of world ext-1 by hand (scripts/delta_look.py)", "calculator_run": CALC_RUN,
            "seed": SEED, **keep}  # fmt: skip
    (out / "delta_clusters.json").write_text(json.dumps(keep, indent=1, ensure_ascii=False))
    Path(a.doc).parent.mkdir(parents=True, exist_ok=True)
    Path(a.doc).write_text(markdown(res))
    print(f"delta emails: stream {n['stream']}, change@own {n['change@own']}; runs: {', '.join(run_ids)}")
    print(f"wrote {out / 'delta_look.jsonl'}, {out / 'delta_clusters.json'}, {a.doc}, figure: {res['figure']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
