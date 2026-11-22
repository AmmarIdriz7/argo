"""Wrapper around a world's own operator (operator_sim.py of its code folder, used as is).

Paul's world uses argo-sim/operator_sim.py; our extended worlds use sim-ext/operator_sim.py (docs/DATA_EXT.md).
Systems get `Feedback` (accepted, correct choice, message). The reason code is kept in `FeedbackRecord` for
scoring only.

Silent scrubber rule (docs/NIGHT_RUN.md B4.4): the scrubber rule of Parana Grains must stay silent. When the
world's operator already has it built in (sim-ext with --silent-scrubber: `Operator.silent_scrubber` is True), the
message is passed on unchanged. Otherwise (Paul's version 1) the wrapper replaces it by "No. Take {ship}." with the
same ship name the operator used.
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
    def __init__(self, sim_dir: Path | str = SIM_DIR, data_dir: Path | str | None = None):
        """`sim_dir` is the code folder with operator_sim.py, `data_dir` the world (default `sim_dir`/data)."""
        sim_dir = Path(sim_dir)
        self.op = _load_operator_module(sim_dir).Operator(Path(data_dir) if data_dir is not None else sim_dir / "data")
        self.built_in_silent = bool(getattr(self.op, "silent_scrubber", False))

    @classmethod
    def for_course(cls, course) -> OperatorDoor:
        """The operator of the course's own world (argo.sim.course.Course)."""
        return cls(course.sim_dir, course.data)

    def feedback(self, decision: Decision) -> FeedbackRecord:
        """Judge the top choice of a decision."""
        rid = decision.request_id
        pred = decision.ranking[0]
        reply = self.op.feedback(rid, "decline" if pred == NO_SHIP else pred)
        correct = NO_SHIP if reply["correct"] == "decline" else reply["correct"]
        message = reply["message"]
        if reply["reason_code"] in SILENT_CODES and not self.built_in_silent:
            message = f"No. Take {self.op._name(reply['correct'], rid)}."
        fb = Feedback(request_id=rid, accepted=reply["accepted"], correct=correct, message=message)
        return FeedbackRecord(feedback=fb, reason_code=reply["reason_code"])
