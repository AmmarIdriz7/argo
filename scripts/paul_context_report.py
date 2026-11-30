"""Summarize completed model calls; no model loading and no tuning."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[1] / "experiments" / "context_study"
out = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "results-paul-adapter"
rows = json.loads((out / "predictions.json").read_text())
summary = json.loads((out / "summary.json").read_text())
queries = json.loads((out / "queries.json").read_text())
meta = json.loads((out / "metadata.json").read_text())
if meta["fake"]:
    raise ValueError("Fake scores are a plumbing check, not reportable model results")
lines = [
    "# Three context experiments: local diagnostic results",
    "",
    "**This is an exploratory synthetic microtask study, not the Argo stream benchmark.**",
    "The model reads structured public ship facts and memory. It does not parse arbitrary email text or rank voyage profits. "
    "All variants use the same checkpoint and a 0.5 yes/no threshold. The sealed exam world was not read.",
    "",
    f"Model: `{meta['model']}`. Adapter: `{meta['adapter']}`. Fake: `{meta['fake']}`.",
    "Ammar’s original adapter weights were not available in Git. A local reproduction of his 6,000-case practice "
    "was stopped by the memory guard. This run therefore uses Paul’s earlier 336-case adapter. "
    "Do not compare these absolute scores with Ammar’s reported 99%.",
    "",
    "## A. Context organization",
    "",
    "160 cases: 80 yes/no contrast pairs covering irrelevant notes, superseded port closure, a reopened port "
    "plus a blocked customer, and customer-specific restrictions. Structured scope/version keys are given. "
    "No language-model extraction of those keys is tested.",
    "",
    "| Context | Right | False refusals | Wrongly allowed restricted cases | Balanced accuracy | Mean prompt tokens | Mean scored-call seconds |",
    "|---|---:|---:|---:|---:|---:|---:|",
]
for variant in ["all", "cards", "current"]:
    s = summary[f"A/{variant}/-1"]
    lines.append(
        f"| {variant} | {s['right']}/{s['n']} | {s['allowed_n'] - s['allowed_right']}/{s['allowed_n']} | {s['restricted_n'] - s['restricted_right']}/{s['restricted_n']} | {s['balanced_accuracy']:.1%} | {s['mean_tokens']:.0f} | {s['mean_seconds']:.2f} |"
    )
pairs = defaultdict(list)
for row in rows:
    if row["experiment"] == "A":
        pairs[(row["variant"], row["id"].rsplit("-", 1)[0])].append(row)
lines += [
    "",
    "A contrast pair counts as correct only when both the allowed and restricted request are correct.",
    "",
    "| Context | Both arms correct |",
    "|---|---:|",
]
for variant in ["all", "cards", "current"]:
    group = [rs for (v, _), rs in pairs.items() if v == variant]
    assert len(group) == 80 and all(len(rs) == 2 for rs in group)
    lines.append(f"| {variant} | {sum(all(r['correct'] for r in rs) for rs in group)}/80 |")
lines += [
    "",
    "## B and C. Experience and clarification",
    "",
    "48 episodes, 12 per underlying rule family. Each episode has two prior operator replies and four later "
    "probe decisions, evaluated after zero, one and two feedback events. Probe answers never enter memory. "
    "The events include drafts and sent replies; the runner receives their structured rendering. "
    "Different sent choices are observations, not automatic prohibited-ship labels.",
    "",
    "The clarification variant asks at most two yes/no questions per episode from a supplied menu of four "
    "candidate explanations (age, scrubber, customer block, port closure). Candidate selection uses model scores. "
    "The simulated operator answers that question only; the correct rule is not otherwise disclosed. "
    "This tests a constrained confirmation interface, not unrestricted rule induction.",
    "",
    "| Variant | Feedback events seen | Right | False refusals | Wrongly allowed | Balanced accuracy | Mean tokens |",
    "|---|---:|---:|---:|---:|---:|---:|",
]
for variant in ["none", "episodes", "clarify", "explicit"]:
    for stage in [0, 1, 2]:
        s = summary[f"B-C/{variant}/{stage}"]
        lines.append(
            f"| {variant} | {stage} | {s['right']}/{s['n']} | {s['allowed_n'] - s['allowed_right']}/{s['allowed_n']} | {s['restricted_n'] - s['restricted_right']}/{s['restricted_n']} | {s['balanced_accuracy']:.1%} | {s['mean_tokens']:.0f} |"
        )
lines += [
    "",
    "The same probe requests are scored at every stage, without probe feedback.",
    "",
    "| Variant | Stage-0 errors fixed by stage 2 | Stage-0 correct answers broken by stage 2 |",
    "|---|---:|---:|",
]
for variant in ["none", "episodes", "clarify", "explicit"]:
    before = {r["id"]: r for r in rows if r["experiment"] == "B-C" and r["variant"] == variant and r["stage"] == 0}
    after = {r["id"]: r for r in rows if r["experiment"] == "B-C" and r["variant"] == variant and r["stage"] == 2}
    fixed = sum(not before[k]["correct"] and after[k]["correct"] for k in before)
    broken = sum(before[k]["correct"] and not after[k]["correct"] for k in before)
    lines.append(f"| {variant} | {fixed} | {broken} |")
lines += [
    "",
    "`explicit` is the informed reference using an operator-stated rule; it is not a theoretical upper bound. "
    "The supplied candidate menu and perfect clarification answers make C a favorable diagnostic condition.",
    "",
    f"Clarification burden: {len(queries)} questions; {sum(q['confirmed'] for q in queries)} confirmed candidates.",
    f"Episodes with at least one confirmation: {len({q['episode'] for q in queries if q['confirmed']})}/48.",
    "",
    "## Per-pattern checks",
    "",
    "| Experiment / variant / stage / pattern | Right | n |",
    "|---|---:|---:|",
]
groups = defaultdict(list)
for r in rows:
    pattern = r["id"].rsplit("-", 2)[0] if r["experiment"] == "A" else r["id"].split("-")[0]
    groups[(r["experiment"], r["variant"], r["stage"], pattern)].append(r)
for key, group in sorted(groups.items()):
    lines.append(f"| {' / '.join(map(str, key))} | {sum(r['correct'] for r in group)} | {len(group)} |")
lines += [
    "",
    "## Interpretation limits",
    "",
    "- One local checkpoint, one data seed; no statistical claim about all shipping tasks.",
    "- Per-family episodes are few. Probe decisions within an episode are correlated.",
    "- Rules and scopes in A are given; current-version selection is deterministic and requires correct metadata.",
    "- B and C deliberately start with ambiguous evidence. A decision is not necessarily proof of a prohibition.",
    "- All conditions are frozen before scoring. These cases are now development diagnostics, not a sealed final test.",
    "- Identical prompts are cached. Seconds describe the original scored model call, not end-to-end production latency.",
    "- This machine was under memory pressure. Timing is descriptive and hardware-specific.",
    "- The explicit reference can fail because the local adapter or prompt is weak; check that before blaming retrieval.",
    "",
    "Data and protocol: `experiments/context_study/{data.json,manifest.json,PLAN.md,provenance.json}`. "
    "Run evidence in this folder: `calls.jsonl`, `predictions.json`, `queries.json`, and `summary.json`.",
    "",
    "![Context selection and adaptation](context-study.png)",
]
(out / "REPORT.md").write_text("\n".join(lines) + "\n")
print(out / "REPORT.md")

# All plotted values come from the saved completed summary, not hand-entered scores.
plt.switch_backend("Agg")

fig, axes = plt.subplots(1, 3, figsize=(14, 4.5), layout="constrained")
colors = {"none": "#999999", "episodes": "#007C91", "explicit": "#003262", "clarify": "#C4820E"}
variants = ["all", "cards", "current"]
labels = ["All notes", "Entity cards", "Current cards"]
axes[0].bar(labels, [100 * summary[f"A/{v}/-1"]["balanced_accuracy"] for v in variants], color="#003262")
axes[0].set(title="A: context selection (160 cases)", ylabel="Balanced accuracy (%)", ylim=(0, 105))
axes[0].tick_params(axis="x", rotation=15)
axes[1].bar(labels, [summary[f"A/{v}/-1"]["mean_tokens"] for v in variants], color="#007C91")
axes[1].set(title="A: context size", ylabel="Mean input tokens")
axes[1].tick_params(axis="x", rotation=15)
for v in ["none", "episodes", "clarify", "explicit"]:
    axes[2].plot(
        [0, 1, 2],
        [100 * summary[f"B-C/{v}/{stage}"]["balanced_accuracy"] for stage in [0, 1, 2]],
        marker="o",
        label=v,
        color=colors[v],
    )
axes[2].set(
    title="B/C: adaptation (48 episodes)",
    xlabel="Prior feedback events",
    ylabel="Balanced accuracy (%)",
    ylim=(0, 105),
    xticks=[0, 1, 2],
)
axes[2].legend(fontsize=8)
fig.suptitle("Exploratory synthetic diagnostics — Paul's 336-case adapter", fontsize=13)
fig.savefig(out / "context-study.png", dpi=180)
fig.savefig(out / "context-study.pdf")
plt.close(fig)
