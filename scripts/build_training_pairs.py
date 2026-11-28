"""Build matched, oracle-labelled training pairs from history/train only.

Each pair holds cargo, time, market and fleet positions fixed and changes only the
customer within the same trade. One customer-specific rule changes the correct
answer; its counterpart is a control. No stream, probe, dev or final-exam row is
read. Output is a separate augmentation set, not a replacement for history/train.

    python3 scripts/build_training_pairs.py --out data/augmentation/customer_pairs
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = ROOT / "sim-ext" / "generate_course.py"


def load_generator():
    spec = importlib.util.spec_from_file_location("argo_pair_generator", GENERATOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))


def build(source: Path, out: Path, max_per_kind: int = 30) -> dict:
    g = load_generator()
    reqs = read_jsonl(source / "history" / "train_requests.jsonl")
    labs = read_jsonl(source / "history" / "train_labels.jsonl")
    vessels = json.loads((source / "world" / "vessels.json").read_text())
    if len(reqs) != len(labs):
        raise ValueError("history requests and labels have different lengths")
    targets = {"scrap_cont_turkey": "age_limit", "wheat_to_nafr_emed": "named_ship_refusal"}
    found: dict[str, list] = {kind: [] for kind in targets.values()}
    for req, lab in zip(reqs, labs, strict=True):
        if req["request_id"] != lab["request_id"]:
            raise ValueError("history request and label IDs differ")
        trade = lab["trade"]
        if trade not in targets:
            continue
        kind = targets[trade]
        if len(found[kind]) >= max_per_kind:
            continue
        t = g.ts(req["received_at"])
        fleet = [v for v in vessels if g.owned(v, t)]
        ctx = g.oracle_ctx(req["market"])
        customer_a, customer_b = g.CHARTERERS[trade]
        choices = []
        for customer in (customer_a, customer_b):
            decision, _ = g.decide(lab["cargo"], customer, fleet, req["fleet_positions"], ctx, t)
            choices.append(decision)
        original_arm = (customer_a, customer_b).index(lab["charterer"])
        if g.answer_of(choices[original_arm]) != g.answer_of(lab):
            raise ValueError(f"{req['request_id']}: reconstructed original answer differs from stored label")
        if g.answer_of(choices[0]) == g.answer_of(choices[1]):
            continue
        calculator = choices[0]["naive_best"] or "NO_SHIP"
        if sum(g.answer_of(choice) == calculator for choice in choices) != 1:
            continue  # require one true delta arm and one calculator-correct control
        # Both answers must be feasible model actions. The counterfactual customer
        # is the only intervention, so the rule-specific contrast is observable.
        found[kind].append((req, lab, (customer_a, customer_b), choices))

    requests, labels, manifest_rows = [], [], []
    for kind, cases in found.items():
        for pair_number, (req, lab, customers, choices) in enumerate(cases, 1):
            pair_id = f"{kind}-{pair_number:03d}"
            ids = []
            for arm, (customer, decision) in enumerate(zip(customers, choices, strict=True)):
                rid = f"AUG-{kind[:3].upper()}-{pair_number:03d}-{arm}"
                original_customer = lab["charterer"]
                if re.search(re.escape(original_customer), req["body"], re.I) is None:
                    raise ValueError(f"{req['request_id']}: customer is absent from email body")
                body = re.sub(re.escape(original_customer), customer, req["body"], flags=re.I)
                subject = re.sub(re.escape(original_customer), customer, req["subject"], flags=re.I)
                generated = {k: req[k] for k in ("phase", "kind", "week", "received_at", "fleet_positions", "market")}
                generated.update(request_id=rid, sender=req["sender"], subject=subject,
                                 body=body, style=req["style"])
                labelled = {k: lab[k] for k in ("kind", "week", "received_at", "trade", "cargo")}
                labelled.update(request_id=rid, charterer=customer, **decision)
                # `operator_note` is intentionally omitted: no synthetic explanation
                # is presented as a real operator's statement.
                requests.append(generated)
                labels.append(labelled)
                ids.append(rid)
            manifest_rows.append({"pair_id": pair_id, "source_train_request_id": req["request_id"],
                                  "rule_family": kind, "request_ids": ids,
                                  "answers": [g.answer_of(x) for x in choices]})

    # A past event with a different port name than the October Alexandria event:
    # Iskenderun was closed in June. Change that port to nearby Nemrut while
    # holding customer, time, market and fleet positions fixed. Keep only cases
    # where the open-port arm is an ordinary calculator-correct control.
    closure_pairs = 0
    for req, lab in zip(reqs, labs, strict=True):
        t = g.ts(req["received_at"])
        if not g.EVENTS["hist_closure"][0] <= t < g.EVENTS["hist_reopen"][0]:
            continue
        cargo = lab["cargo"]
        if "TRISK" not in [cargo["load_port"], *cargo["discharge_ports"]]:
            continue
        alternate = copy.deepcopy(cargo)
        alternate["load_port"] = "TRNEM" if alternate["load_port"] == "TRISK" else alternate["load_port"]
        alternate["discharge_ports"] = ["TRNEM" if p == "TRISK" else p for p in alternate["discharge_ports"]]
        fleet = [v for v in vessels if g.owned(v, t)]
        ctx = g.oracle_ctx(req["market"])
        closed, _ = g.decide(cargo, lab["charterer"], fleet, req["fleet_positions"], ctx, t)
        open_port, _ = g.decide(alternate, lab["charterer"], fleet, req["fleet_positions"], ctx, t)
        if g.answer_of(closed) != g.answer_of(lab):
            raise ValueError(f"{req['request_id']}: reconstructed historical closure differs from label")
        if closed["decline_reason"] != "port_closed" or open_port["correct_action"] != "offer":
            continue
        if open_port["correct_ship"] != open_port["naive_best"]:
            continue
        # Protect a customer name containing the port name, then replace the
        # port name and its common abbreviation in the email and subject.
        customer = lab["charterer"]
        def port_text(text: str, customer: str = customer) -> str:
            text = re.sub(re.escape(customer), "__CUSTOMER__", text, flags=re.I)
            text = re.sub(r"\bIskenderun\b|\bIsken\b", "Nemrut", text, flags=re.I)
            return text.replace("__CUSTOMER__", customer)
        body, subject = port_text(req["body"]), port_text(req["subject"])
        if body == req["body"]:
            continue
        closure_pairs += 1
        pair_id = f"past_port_closure-{closure_pairs:03d}"
        ids = []
        for arm, (this_cargo, decision, this_body, this_subject) in enumerate(
            ((cargo, closed, req["body"], req["subject"]),
             (alternate, open_port, body, subject))
        ):
            rid = f"AUG-PORT-{closure_pairs:03d}-{arm}"
            generated = {k: req[k] for k in ("phase", "kind", "week", "received_at", "fleet_positions", "market", "sender", "style")}
            generated.update(request_id=rid, subject=this_subject, body=this_body)
            labelled = {k: lab[k] for k in ("kind", "week", "received_at", "trade", "charterer")}
            labelled.update(request_id=rid, cargo=this_cargo, **decision)
            requests.append(generated)
            labels.append(labelled)
            ids.append(rid)
        manifest_rows.append({"pair_id": pair_id, "source_train_request_id": req["request_id"],
                              "rule_family": "past_port_closure", "request_ids": ids,
                              "answers": [g.answer_of(closed), g.answer_of(open_port)]})
    out.mkdir(parents=True, exist_ok=True)
    write_jsonl(out / "train_requests.jsonl", requests)
    write_jsonl(out / "train_labels.jsonl", labels)
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
              (out / "train_requests.jsonl", out / "train_labels.jsonl")}
    manifest = {"purpose": "matched training augmentation; keep both arms together in train",
                "source": str(source.relative_to(ROOT)), "seed": "argo-training-pair",
                "pair_counts": {k: len(v) for k, v in found.items()} | {"past_port_closure": closure_pairs},
                "rows": len(requests), "uses_stream_dev_or_exam": False,
                "hashes": hashes, "pairs": manifest_rows}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return {"pair_counts": manifest["pair_counts"], "rows": len(requests), "out": str(out)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=ROOT / "argo-sim" / "data")
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "augmentation" / "customer_pairs")
    parser.add_argument("--max-per-kind", type=int, default=30)
    args = parser.parse_args()
    print(json.dumps(build(args.source.resolve(), args.out.resolve(), args.max_per_kind), indent=2))


if __name__ == "__main__":
    main()
