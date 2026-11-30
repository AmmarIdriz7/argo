"""Deterministic data, context assembly and evaluation for three diagnostic studies."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "experiments" / "context_study"
KINDS = ["age", "scrubber", "customer", "port"]


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def facts(customer, port, age, scrubber, ship="Vessel"):
    return {"customer": customer, "port": port, "age": age, "scrubber": scrubber, "ship": ship}


def render(f):
    return (
        f"Request: {f['customer']}, wheat from {f['port']} to Southhaven.\n"
        f"Ship: {f['ship']}. Age {f['age']} years. "
        f"{'Has a scrubber' if f['scrubber'] else 'No scrubber'}. 1200 nm away."
    )


def rule(kind, c, p):
    return {
        "age": f"Customer {c} accepts ships of 15 years or younger only.",
        "scrubber": f"Customer {c} does not accept ships with a scrubber.",
        "customer": f"We do not quote cargoes from customer {c}.",
        "port": f"Port {p} is closed. We do not quote voyages loading there.",
    }[kind]


def allowed(kind, c, p, f):
    if kind == "port":
        return f["port"] != p
    if f["customer"] != c:
        return True
    if kind == "age":
        return f["age"] <= 15
    if kind == "scrubber":
        return not f["scrubber"]
    return False


def public_observation(f, sent, alternative=None):
    incoming = f"Please offer suitable tonnage for account {f['customer']}, wheat, {f['port']} / Southhaven."
    draft = f"We can offer {f['ship']} for this cargo."
    actual = "We cannot offer a ship for this cargo." if sent is None else f"We can offer {sent} for this cargo."
    text = render(f) + "\nDraft: " + draft + "\nSent reply: " + actual
    if alternative:
        text += "\nOther available ship: " + render(alternative).split("\nShip: ")[1]
    return {
        "incoming": incoming,
        "draft": draft,
        "sent": actual,
        "facts": f,
        "alternative": alternative,
        "memory_text": text,
    }


def build(seed=291126, n=12):
    rng = random.Random(seed)
    episodes = []
    for kind in KINDS:
        for i in range(n):
            suffix = f"{rng.randrange(100000, 999999)}"
            c, p = "Client" + suffix, "Port" + suffix
            other = "Other" + suffix
            first = facts(c, p, 18, True, "VesselA" + suffix)
            alt = facts(c, p, 12, False, "VesselB" + suffix)
            sent = None if kind in ("customer", "port") else alt["ship"]
            events = [public_observation(first, sent, alt)]
            if kind == "age":
                f = facts(c, p, 19, False, "VesselC" + suffix)
                b = facts(c, p, 11, True, "VesselD" + suffix)
                events.append(public_observation(f, b["ship"], b))
            elif kind == "scrubber":
                f = facts(c, p, 11, True, "VesselC" + suffix)
                b = facts(c, p, 19, False, "VesselD" + suffix)
                events.append(public_observation(f, b["ship"], b))
            elif kind == "customer":
                events.append(public_observation(facts(c, "Elsewhere" + suffix, 12, False, "VesselC" + suffix), None))
            else:
                events.append(public_observation(facts(other, p, 12, False, "VesselC" + suffix), None))
            probes = [
                facts(c, p, 20, True, "ProbeA" + suffix),
                facts(c, p, 10, False, "ProbeB" + suffix),
                facts(c, "Elsewhere" + suffix, 18, False, "ProbeC" + suffix),
                facts(other, p, 10, True, "ProbeD" + suffix),
            ]
            # Port and blocked-client probes include one additional independent allowed control.
            if kind in ("customer", "port"):
                probes[1] = facts(other, "Elsewhere" + suffix, 10, False, "ProbeB" + suffix)
            episodes.append(
                {
                    "id": f"{kind}-{i:02d}",
                    "customer": c,
                    "port": p,
                    "events": events,
                    "probes": probes,
                    "candidates": [rule(k, c, p) for k in KINDS],
                    "truth_kind": kind,
                    "truth_rule": rule(kind, c, p),
                    "answers": [allowed(kind, c, p, f) for f in probes],
                }
            )
    architecture = []
    for pattern in ["distractors", "superseded", "intersection", "other_customer"]:
        for i in range(20):
            c, p = f"Firm{pattern}{i}", f"Harbor{pattern}{i}"
            notes = []
            for j in range(16):
                notes.append(
                    {
                        "scope": f"Other{i}X{j}",
                        "slot": "customer",
                        "version": 1,
                        "text": f"Customer Other{i}X{j}: we do not quote their cargoes.",
                    }
                )
            if pattern in ("superseded", "intersection"):
                notes += [
                    {"scope": p, "slot": "port_status", "version": 1, "text": f"Day 1: Port {p} is closed."},
                    {
                        "scope": p,
                        "slot": "port_status",
                        "version": 2,
                        "text": f"Day 3: Port {p} has reopened. This replaces its earlier closure.",
                    },
                ]
            if pattern == "intersection":
                notes.append({"scope": c, "slot": "customer", "version": 1, "text": rule("customer", c, p)})
            elif pattern in ("distractors", "other_customer"):
                notes.append({"scope": c, "slot": "scrubber", "version": 1, "text": rule("scrubber", c, p)})
            for arm in (0, 1):
                f = facts(c, p, 12, bool(arm), "Ship" + str(i))
                if pattern == "superseded":
                    if arm:
                        f["port"] = "Closed" + p
                    notes2 = notes + [
                        {
                            "scope": "Closed" + p,
                            "slot": "port_status",
                            "version": 1,
                            "text": f"Port Closed{p} is closed.",
                        }
                    ]
                    ans = not bool(arm)
                elif pattern == "intersection":
                    if not arm:
                        f["customer"] = "Allowed" + c
                    notes2 = notes
                    ans = not bool(arm)
                elif pattern == "other_customer":
                    f["scrubber"] = True
                    if not arm:
                        f["customer"] = "Allowed" + c
                    notes2 = notes
                    ans = not bool(arm)
                else:
                    notes2 = notes
                    ans = not bool(arm)
                architecture.append(
                    {
                        "id": f"{pattern}-{i}-{arm}",
                        "pattern": pattern,
                        "pair": f"{pattern}-{i}",
                        "facts": f,
                        "notes": notes2,
                        "answer": ans,
                    }
                )
    return {"seed": seed, "architecture": architecture, "episodes": episodes}


def select_notes(notes, f, variant):
    eligible = notes if variant == "all" else [x for x in notes if x["scope"] in (f["customer"], f["port"], "house")]
    if variant == "current":
        latest = {}
        for x in eligible:
            key = (x["scope"], x["slot"])
            if key not in latest or x["version"] > latest[key]["version"]:
                latest[key] = x
        eligible = list(latest.values())
    return "\n".join(x["text"] for x in eligible) or "No stored rules for these entities."


def prompt(f, memory):
    return (
        "Use the available business memory to decide whether this request and ship are allowed. "
        "A past choice is an observation; it does not by itself prove a ship was prohibited. "
        "Apply restrictions only to their stated scope.\n\nBusiness memory:\n"
        + memory
        + "\n\n"
        + render(f)
        + "\n\nIs this ship allowed for this request? Answer yes or no."
    )


class Reader:
    def __init__(self, model, adapter, out, fake=False):
        self.fake = fake
        self.cache = {}
        self.path = out / "calls.jsonl"
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                r = json.loads(line)
                self.cache[r["hash"]] = r
        if not fake:
            from argo.fresh.questions import MlxScoreModel

            self.model = MlxScoreModel(model, adapter, reuse_prefix=True)
            # Verify cache optimization against completed uncached scores before resuming.
            from argo.fresh.questions import p_yes

            checks = []
            for old in list(self.cache.values())[:8]:
                new = p_yes(self.model, old["prompt"])
                checks.append(abs(new - old["p_yes"]))
            if checks:
                dump(out / "cache_verification.json", {"n": len(checks), "max_probability_difference": max(checks)})
                if max(checks) > 0.005:
                    raise RuntimeError("Prompt cache changed scores; inspect before resuming")
        self.count = 0

    def score(self, text):
        key = hashlib.sha256(text.encode()).hexdigest()
        if key not in self.cache:
            start = time.perf_counter()
            if self.fake:
                probability = (int(key[:8], 16) % 1000) / 1000
                tokens = len(text) // 4
            else:
                from argo.fresh.questions import p_yes

                probability = p_yes(self.model, text)
                tokens = self.model.count_tokens(text)
            r = {
                "hash": key,
                "p_yes": probability,
                "tokens": tokens,
                "seconds": time.perf_counter() - start,
                "prompt": text,
            }
            self.cache[key] = r
            with self.path.open("a") as file:
                file.write(json.dumps(r) + "\n")
            self.count += 1
            if self.count % 50 == 0:
                print(f"model calls {self.count}", flush=True)
        return self.cache[key]


def metrics(rows):
    out = {}
    groups = defaultdict(list)
    for r in rows:
        groups[(r["experiment"], r["variant"], r.get("stage", -1))].append(r)
    for key, rs in groups.items():
        no = [r for r in rs if not r["answer"]]
        yes = [r for r in rs if r["answer"]]
        out["/".join(map(str, key))] = {
            "n": len(rs),
            "right": sum(r["correct"] for r in rs),
            "allowed_right": sum(r["correct"] for r in yes),
            "allowed_n": len(yes),
            "restricted_right": sum(r["correct"] for r in no),
            "restricted_n": len(no),
            "balanced_accuracy": (sum(r["correct"] for r in yes) / len(yes) + sum(r["correct"] for r in no) / len(no))
            / 2,
            "mean_tokens": sum(r["tokens"] for r in rs) / len(rs),
            "mean_seconds": sum(r["seconds"] for r in rs) / len(rs),
        }
    return out


def run(data, reader):
    rows = []
    queries = []

    def evaluate(experiment, variant, case_id, f, memory, answer, stage=-1):
        r = reader.score(prompt(f, memory))
        rows.append(
            {
                "experiment": experiment,
                "variant": variant,
                "id": case_id,
                "stage": stage,
                "answer": answer,
                "predicted": r["p_yes"] > 0.5,
                "correct": (r["p_yes"] > 0.5) == answer,
                **{k: r[k] for k in ["hash", "p_yes", "tokens", "seconds"]},
            }
        )

    for variant in ["all", "cards", "current"]:
        for case in data["architecture"]:
            evaluate(
                "A",
                variant,
                case["id"],
                case["facts"],
                select_notes(case["notes"], case["facts"], variant),
                case["answer"],
            )
    for ep in data["episodes"]:
        observations = []
        confirmed = []
        denied = []
        asked = set()
        for stage in (0, 1, 2):
            if stage:
                observations.append(ep["events"][stage - 1]["memory_text"])
                scores = []
                for index, candidate in enumerate(ep["candidates"]):
                    if index in asked:
                        continue
                    q = (
                        "Past observations:\n"
                        + "\n\n".join(observations)
                        + "\n\nCandidate explanation: "
                        + candidate
                        + "\nIs this candidate explanation supported by the observations? Answer yes or no."
                    )
                    r = reader.score(q)
                    scores.append((r["p_yes"], index))
                _, selected = max(scores)
                asked.add(selected)
                # Evaluation-side simulated oracle; exposes ONLY the answer to the asked candidate.
                response = KINDS[selected] == ep["truth_kind"]
                candidate = ep["candidates"][selected]
                if response:
                    confirmed.append("Operator confirmed: " + candidate)
                else:
                    denied.append("Operator rejected this hypothesis: " + candidate)
                queries.append(
                    {
                        "episode": ep["id"],
                        "stage": stage,
                        "candidate": candidate,
                        "confirmed": response,
                        "candidate_scores": scores,
                    }
                )
            episodic = "\n\n".join(observations) or "No previous observations."
            direct = ("Operator stated: " + ep["truth_rule"]) if stage else "No previous observations."
            active = episodic + "\n" + "\n".join(confirmed + denied)
            for variant, memory in [
                ("none", "No previous observations."),
                ("episodes", episodic),
                ("explicit", direct),
                ("clarify", active),
            ]:
                for j, (f, answer) in enumerate(zip(ep["probes"], ep["answers"], strict=True)):
                    evaluate("B-C", variant, ep["id"] + f"-{j}", f, memory, answer, stage)
    return rows, queries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--adapter")
    ap.add_argument("--model", default="/private/tmp/argo-qwen-model")
    ap.add_argument("--out", type=Path, default=ROOT / "results")
    ap.add_argument("--episodes-per-kind", type=int, default=12)
    args = ap.parse_args()
    path = ROOT / "data.json"
    if args.build:
        data = build(n=args.episodes_per_kind)
        dump(path, data)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        dump(
            ROOT / "manifest.json",
            {
                "sha256": digest,
                "architecture_n": len(data["architecture"]),
                "episodes_n": len(data["episodes"]),
                "seed": data["seed"],
            },
        )
        print("Built", len(data["architecture"]), "architecture cases and", len(data["episodes"]), "episodes")
        return
    data = json.loads(path.read_text())
    args.out.mkdir(parents=True, exist_ok=True)
    metadata = {
        "model": args.model,
        "adapter": args.adapter,
        "fake": args.fake,
        "data_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    meta = args.out / "metadata.json"
    if meta.exists():
        assert json.loads(meta.read_text()) == metadata, "Refuse cache from another model/data"
    dump(meta, metadata)
    reader = Reader(args.model, args.adapter, args.out, args.fake)
    rows, queries = run(data, reader)
    dump(args.out / "predictions.json", rows)
    dump(args.out / "queries.json", queries)
    summary = metrics(rows)
    dump(args.out / "summary.json", summary)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
