import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("story", Path(__file__).parents[1] / "scripts/paul_learning_story.py")
story = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story)


def test_curve_starts_after_feedback_and_counts_only_later_errors():
    assert story.error_curve([True, False, True, False]) == [0, 0, 1, 1, 2]


def test_no_future_decisions_is_not_an_accuracy_estimate():
    assert story.error_curve([]) == [0]
