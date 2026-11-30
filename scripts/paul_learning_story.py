"""Read-only reanalysis of saved full-system runs. No model, training or sealed data."""

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from argo.eval import fresh_eval as fe
from argo.sim.course import Course

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "paul-learning-story"
NAMES = {"r1": "Frozen", "r2": "Notes", "r3": "Weights + replay", "r4": "Notes + weights", "r5": "Weights, no replay"}
NEW = ["closed_port", "parana_scrubber", "blocked_customer"]


def error_curve(correct):
    """Position zero is immediately after feedback; only later decisions add errors."""
    errors = [0]
    for right in correct:
        errors.append(errors[-1] + int(not right))
    return errors


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    course = Course(data_dir=ROOT / "data/worlds/ext-1")
    evidence = {"base_run_commit": "b6eb029", "runs": {}, "source_hashes": {}}
    trace = []
    raw = {}
    for run, name in NAMES.items():
        folder = ROOT / f"runs/fresh-{run}-ext1-1"
        path = folder / "log.jsonl"
        logs = [json.loads(s) for s in path.read_text().splitlines()]
        saved = json.loads((folder / "fresh_scores.json").read_text())
        evidence["source_hashes"][str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
        decisions = [r for r in logs if r.get("kind") == "decision" and r.get("split") == "stream"]
        feedback = {r["request_id"]: r for r in logs if r.get("kind") == "feedback"}
        counted = [r for r in decisions if not fe.rule_is_out(course, r["request_id"])]
        by_kind = defaultdict(list)
        for r in counted:
            rid = r["request_id"]
            row = {
                **r,
                "correct": r["choice"] == course.truth(rid).correct,
                "truth": course.truth(rid).correct,
                "rule": fe.rule_kind(course, rid),
                "delta": fe.is_delta(course, rid),
                "reopened": fe.is_reopened(course, rid),
            }
            trace.append(
                {
                    "run": run,
                    **{
                        k: row[k]
                        for k in [
                            "request_id",
                            "week",
                            "received_at",
                            "choice",
                            "truth",
                            "correct",
                            "rule",
                            "delta",
                            "reopened",
                        ]
                    },
                }
            )
            by_kind[row["rule"]].append(row)
        rows = [r for r in trace if r["run"] == run]
        delta = [r for r in rows if r["delta"]]
        safe = [r for r in rows if not r["delta"]]
        assert len(rows) == saved["stream"]["n"] == 322
        assert sum(r["correct"] for r in delta) == saved["stream"]["delta_right"]
        assert sum(not r["correct"] for r in safe) == saved["stream"]["safe_broken"]
        rules = {}
        for kind in NEW:
            group = [r for r in by_kind[kind] if r["delta"]]
            first = saved["before_after"][kind]["first_correction"]
            pos = next(i for i, r in enumerate(group) if r["request_id"] == first)
            later = group[pos + 1 :]
            assert sum(r["correct"] for r in later) == saved["before_after"][kind]["after"]["right"], (
                run,
                kind,
                len(later),
                sum(r["correct"] for r in later),
                saved["before_after"][kind],
            )
            assert len(later) == saved["before_after"][kind]["after"]["n"]
            rules[kind] = {
                "first_request": first,
                "first_week": group[pos]["week"],
                "after_n": len(later),
                "after_right": sum(r["correct"] for r in later),
                "errors_after": error_curve([r["correct"] for r in later]),
                "later_ids": [r["request_id"] for r in later],
                "first_feedback": feedback[first]["message"],
            }
        old = [r for r in rows if r["rule"] in ["age_limit", "ballast_habit"]]
        reopened = [r for r in rows if r["reopened"]]
        evidence["runs"][run] = {
            "name": name,
            "n": len(rows),
            "right": sum(r["correct"] for r in rows),
            "delta_n": len(delta),
            "delta_right": sum(r["correct"] for r in delta),
            "safe_n": len(safe),
            "safe_broken": sum(not r["correct"] for r in safe),
            "old_rule_n": len(old),
            "old_rule_right": sum(r["correct"] for r in old),
            "after_right": sum(rules[k]["after_right"] for k in NEW),
            "after_n": sum(rules[k]["after_n"] for k in NEW),
            "rules": rules,
            "reopened": reopened,
            "grid": saved["grid"]["rows"],
        }
        raw[run] = logs
    # A paired comparison requires exactly the same requests, not merely the same counts.
    for kind in NEW:
        ref = evidence["runs"]["r2"]["rules"][kind]
        for run in NAMES:
            r = evidence["runs"][run]["rules"][kind]
            assert r["first_request"] == ref["first_request"] and r["later_ids"] == ref["later_ids"]
    for run in NAMES:
        a = {r["request_id"]: r for r in trace if r["run"] == run}
        b = {r["request_id"]: r for r in trace if r["run"] == "r2"}
        assert a.keys() == b.keys()
        if run == "r4":
            assert all(a[k]["choice"] == b[k]["choice"] for k in a)
    # A fixed probe cohort: check actual IDs and choices at each saved round.
    probe = {}
    for run, logs in raw.items():
        rounds = defaultdict(list)
        for r in logs:
            if r.get("kind") == "decision" and r.get("split") == "grid":
                rounds[r["round"]].append(r)
        assert set(rounds) == {f"after{i}" for i in range(1, 9)}
        cohorts = [{r["request_id"] for r in rs} for rs in rounds.values()]
        assert all(c == cohorts[0] for c in cohorts)
        # Old-rule delta cases only: stable task, same items, no incoming probe feedback.
        ids = {
            rid
            for rid in cohorts[0]
            if fe.is_delta(course, rid) and fe.rule_kind(course, rid) in ["age_limit", "ballast_habit"]
        }
        assert len(ids) == 27
        probe[run] = [
            {
                "week": i,
                "right": sum(
                    r["choice"] == course.truth(r["request_id"]).correct
                    for r in rounds[f"after{i}"]
                    if r["request_id"] in ids
                ),
                "n": len(ids),
            }
            for i in range(1, 9)
        ]
        evidence["source_hashes"][f"{run}_retention_ids"] = sorted(ids)
        if run != "r1":
            assert sorted(ids) == evidence["source_hashes"]["r1_retention_ids"]
    evidence["fixed_old_rule_probes"] = probe
    # Copy a real change/reversal sequence, including stored notes and subsequent decisions.
    notes_log = raw["r2"]
    example = []
    for anchor in ["REQ-01531", "REQ-01811"]:
        idx = next(
            i
            for i, r in enumerate(notes_log)
            if r.get("kind") == "decision" and r.get("request_id") == anchor and r.get("split") == "stream"
        )
        relevant = []
        for r in notes_log[idx:]:
            if (
                r.get("kind") == "decision"
                and r.get("split") == "stream"
                and not r.get("automatic", False)
                and (
                    fe.rule_kind(course, r["request_id"]) == "closed_port"
                    if anchor == "REQ-01531"
                    else fe.is_reopened(course, r["request_id"])
                )
            ):
                relevant.append(r["request_id"])
                if len(relevant) == 3:
                    break
        example.append(
            {
                "anchor": anchor,
                "records": [
                    r
                    for r in notes_log
                    if r.get("request_id") in relevant and r.get("kind") in ["decision", "feedback"]
                ],
                "notes": [
                    r for r in notes_log if r.get("kind") == "notebook" and r.get("entry", {}).get("origin") == anchor
                ],
            }
        )
    evidence["worked_example"] = example
    rid = "REQ-90393"
    assert fe.rule_kind(course, rid) == "blocked_customer" and not fe.rule_is_out(course, rid)
    evidence["context_failure"] = {
        "request_id": rid,
        "truth": course.truth(rid).correct,
        "decisions": [r for r in raw["r2"] if r.get("kind") == "decision" and r.get("request_id") == rid],
        "questions": [
            r
            for r in map(json.loads, (ROOT / "runs/fresh-r2-ext1-1/questions.jsonl").read_text().splitlines())
            if r.get("request_id") == rid
        ],
        "interpretation": "The relevant customer block was retrieved, but the model still offered a ship with closure and reopening notes also present. This is evidence of failure to apply available context, not proof of a retrieval miss or of the causal effect of one note.",
    }
    (OUT / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n")
    with (OUT / "stream_decisions.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(trace[0]))
        writer.writeheader()
        writer.writerows(trace)
    print(
        json.dumps(
            {
                k: {x: v[x] for x in ["right", "delta_right", "safe_broken", "after_right", "old_rule_right"]}
                for k, v in evidence["runs"].items()
            },
            indent=2,
        )
    )
    plot(evidence)


def plot(evidence):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = {"r1": "#888888", "r2": "#003262", "r3": "#C4820E", "r5": "#B7472A"}
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), layout="constrained")
    titles = [
        "Port closure (19 later requests)",
        "No scrubbers (27 later requests)",
        "Customer block (13 later requests)",
    ]
    for ax, kind, title in zip(axes, NEW, titles, strict=True):
        for run in ["r1", "r2", "r3"]:
            ys = evidence["runs"][run]["rules"][kind]["errors_after"]
            ax.step(range(len(ys)), ys, where="post", label=NAMES[run], color=colors[run], linewidth=2.5)
        ax.set(
            title=title,
            xlabel="Relevant requests after first correction",
            ylabel="Additional wrong decisions",
            ylim=(-0.5, None),
        )
        ax.grid(alpha=0.15)
    axes[0].legend(fontsize=9)
    fig.suptitle(
        "Full Argo system: do corrected mistakes stop?\nSame request sequence; one synthetic development world",
        fontsize=12,
    )
    fig.savefig(OUT / "adaptation.png", dpi=180)
    fig.savefig(OUT / "adaptation.pdf")
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for run in ["r1", "r2", "r3", "r5"]:
        series = evidence["fixed_old_rule_probes"][run]
        axes[0].plot(
            [r["week"] for r in series],
            [100 * r["right"] / r["n"] for r in series],
            marker="o",
            label=NAMES[run],
            color=colors[run],
        )
    axes[0].set(
        title="Retention: same 27 old-rule probes",
        xlabel="End of simulated week",
        ylabel="Correct (%)",
        ylim=(0, 105),
        xticks=list(range(1, 9)),
    )
    axes[0].legend(fontsize=8)
    ids = ["r1", "r2", "r3", "r5"]
    axes[1].bar(
        [NAMES[r] for r in ids], [evidence["runs"][r]["safe_broken"] for r in ids], color=[colors[r] for r in ids]
    )
    axes[1].set(title="Previously calculator-correct stream cases", ylabel="Wrong decisions out of 231")
    axes[1].tick_params(axis="x", rotation=20)
    fig.suptitle("Learning must preserve useful behavior — synthetic development data", fontsize=12)
    fig.savefig(OUT / "retention.png", dpi=180)
    fig.savefig(OUT / "retention.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
