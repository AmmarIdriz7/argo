"""What did the weights learn? A probe of the trained adapters of the watching night (analysis, not a system).

    .venv/bin/python scripts/guard.py --name watch-probe -- .venv/bin/python scripts/watch_probe.py \
        --adapters W=runs/watch-night/W/ckpt/final,T=runs/watch-night/T/ckpt/final --out results/watch

Real cases of the test worlds are copied and one fact is changed step by step, the rest stays fixed:
  age       Anatolia Steel and other customers, age 10 to 22 years (ships 2,500 nm away, in August)
  distance  other customers, young ships, 2,000 to 7,000 nm away
  date      Iskenderun requests, 1 June to 20 July 2026 (Iskenderun was closed from 15 June to 6 July)
The right answer follows the office's rules (more than 15 years for Anatolia, more than 4,500 nm, the closure
window). For each adapter and each value: the share of "no" (P(no) above 0.5), with n. Writes probe.json and
probe.png. This tells whether a run learned the rule (the "no" share jumps at the limit) or only the values it saw
in training (in training the age rule only refused ships of 16 and 17 years).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

from argo.config import REPO
from argo.eval import watch as W

MODEL = "mlx-community/Qwen2.5-3B-Instruct-4bit"
AGES = (10, 12, 14, 15, 16, 17, 18, 19, 20, 22)
DISTANCES = (2000, 3000, 3500, 4000, 4400, 4600, 5000, 5500, 6000, 7000)
DAYS = [date(2026, 6, 1) + timedelta(days=d) for d in range(0, 50, 4)]  # 1 June to 17 July
PER_VALUE = 20


def variant_of(name: str) -> str:
    return "T" if name.startswith("T") else "names" if name.startswith("names") else "W"


def probes(pool: list[W.Case]) -> list[tuple[str, str, object, bool, W.Case]]:
    """(probe, group, value, right answer is no, case)."""
    out = []
    anatolia = [c for c in pool if c.customer == W.ANATOLIA][:PER_VALUE]
    others = [c for c in pool if c.customer != W.ANATOLIA and W.ISKENDERUN not in c.ports][:PER_VALUE]
    isk = [c for c in pool if W.ISKENDERUN in c.ports and c.customer != W.ANATOLIA][:PER_VALUE]

    def copy(c: W.Case, tag: str, **kw) -> W.Case:
        return W.Case.from_dict({**c.to_dict(), "case_id": f"probe-{tag}-{c.case_id}", "hard": "", **kw})

    for group, base in (("Anatolia Steel", anatolia), ("other customers", others)):
        for a in AGES:
            for c in base:
                out.append(("age", group, a, group == "Anatolia Steel" and a > 15,
                            copy(c, f"age{a}", age=a, ballast_nm=2500, received="2026-08-12")))  # fmt: skip
    for d in DISTANCES:
        for c in others:
            out.append(("distance", "other customers", d, d > 4500, copy(c, f"nm{d}", age=8, ballast_nm=d,
                                                                       received="2026-08-12")))  # fmt: skip
    for day in DAYS:
        for c in isk:
            closed = W.CLOSED_FROM <= day < W.CLOSED_UNTIL
            out.append(("date", "Iskenderun", day.isoformat(), closed,
                        copy(c, f"d{day}", age=8, ballast_nm=2500, received=day.isoformat())))  # fmt: skip
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--adapters", required=True, help="name=folder,name=folder (a name starting with T uses the told prompt)")
    ap.add_argument("--pool", default=str(REPO / "runs" / "watch-night" / "cases" / "test.jsonl") + ","
                    + str(REPO / "runs" / "watch-night" / "cases" / "heldout.jsonl"))  # fmt: skip
    ap.add_argument("--out", type=Path, default=REPO / "results" / "watch")
    a = ap.parse_args(argv)

    from argo.models.mlx_safe import apply_limits

    apply_limits()
    from argo.fresh.questions import NO, YES, MlxScoreModel
    from argo.models.brain import free_model

    pool = [c for p in a.pool.split(",") for c in W.read_cases(Path(p))]
    items = probes(pool)
    result: dict = {"made": W.now(), "per_value": PER_VALUE, "adapters": {}, "n_cases": len(items)}
    for spec in a.adapters.split(","):
        name, _, folder = spec.partition("=")
        if not Path(folder).exists():
            print(f"watch_probe: {folder} is missing, {name} skipped", flush=True)
            continue
        model = MlxScoreModel(MODEL, folder)
        try:
            cells: dict = {}
            for probe, group, value, want_no, c in items:
                said_no = model.p_first(W.render(c, variant_of(name)), "", YES, NO) < 0.5
                cell = cells.setdefault(f"{probe}|{group}|{value}", {"probe": probe, "group": group, "value": value,
                                                                     "right_is_no": want_no, "no": 0, "n": 0})  # fmt: skip
                cell["no"] += said_no
                cell["n"] += 1
            result["adapters"][name] = {"folder": folder, "cells": list(cells.values())}
            right = sum((x["no"] if x["right_is_no"] else x["n"] - x["no"]) for x in cells.values())
            print(f"watch_probe: {name}: {right} of {len(items)} probe answers right", flush=True)
        finally:
            model.close()
            del model
            free_model()
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "probe.json").write_text(json.dumps(result, indent=1) + "\n")
    chart(result, a.out / "probe.png")
    return 0


def chart(result: dict, path: Path) -> None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:  # noqa: BLE001
        return
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    for name, data in result["adapters"].items():
        cells = data["cells"]
        for group, style in (("Anatolia Steel", "-"), ("other customers", ":")):
            xs = [(c["value"], c["no"] / c["n"]) for c in cells if c["probe"] == "age" and c["group"] == group]
            if xs:
                axes[0].plot(*zip(*xs, strict=True), ls=style, marker="o", label=f"{name}, {group}")
        xs = [(c["value"], c["no"] / c["n"]) for c in cells if c["probe"] == "distance"]
        if xs:
            axes[1].plot(*zip(*xs, strict=True), marker="o", label=name)
        xs = [(date.fromisoformat(c["value"]).toordinal() - date(2026, 6, 1).toordinal(), c["no"] / c["n"])
              for c in cells if c["probe"] == "date"]  # fmt: skip
        if xs:
            axes[2].plot(*zip(*xs, strict=True), marker="o", label=name)
    axes[0].axvline(15.5, color="grey", ls="--", lw=0.8)
    axes[0].set(xlabel="ship age (years)", ylabel="share answered no", title="Age (rule: Anatolia, more than 15)")
    axes[1].axvline(4500, color="grey", ls="--", lw=0.8)
    axes[1].set(xlabel="distance to the load port (nm)", title="Distance (rule: more than 4,500 nm)")
    axes[2].axvspan(14, 35, color="grey", alpha=0.15)
    axes[2].set(xlabel="days after 1 June 2026", title="Iskenderun (closed 15 June to 6 July)")
    for ax in axes:
        ax.set_ylim(-0.02, 1.02)
        ax.legend(fontsize=7)
    fig.suptitle("What the weights learned: one fact changed at a time. Synthetic data (Argo simulator)")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    sys.exit(main())
