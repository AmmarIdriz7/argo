"""Wrapper around Paul's operator (argo-sim/operator_sim.py, used as is).

Systems get `Feedback` (accepted, correct choice, message). The reason code is kept in `FeedbackRecord` for
scoring only.

Version-1 rule (docs/NIGHT_RUN.md B4.4): the scrubber rule of Parana Grains must stay silent, so its message is
replaced by "No. Take {ship}." with the same ship name Paul's operator used.
"""

from __future__ import annotations

import types
from pathlib import Path

from argo.schemas import NO_SHIP, Decision, Feedback, FeedbackRecord
from argo.sim.course import SIM_DIR

SILENT_CODES = ("customer_no_scrubber",)


def _load_operator_module(sim_dir: Path):
    """Run Paul's file as a module without writing __pycache__ into argo-sim/ (it must stay byte-identical)."""
    path = sim_dir / "operator_sim.py"
    module = types.ModuleType("operator_sim")
    module.__file__ = str(path)
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


class OperatorDoor:
    def __init__(self, sim_dir: Path | str = SIM_DIR):
        sim_dir = Path(sim_dir)
        self.op = _load_operator_module(sim_dir).Operator(sim_dir / "data")

    def feedback(self, decision: Decision) -> FeedbackRecord:
        """Judge the top choice of a decision."""
        rid = decision.request_id
        pred = decision.ranking[0]
        reply = self.op.feedback(rid, "decline" if pred == NO_SHIP else pred)
        correct = NO_SHIP if reply["correct"] == "decline" else reply["correct"]
        message = reply["message"]
        if reply["reason_code"] in SILENT_CODES:
            message = f"No. Take {self.op._name(reply['correct'], rid)}."
        fb = Feedback(request_id=rid, accepted=reply["accepted"], correct=correct, message=message)
        return FeedbackRecord(feedback=fb, reason_code=reply["reason_code"])
