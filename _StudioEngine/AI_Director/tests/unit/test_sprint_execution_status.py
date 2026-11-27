"""Tests that partial or merely planned work is not reported as complete."""
from aidirector.director_sprint9 import director_sprint9_execute
from aidirector.director_sprint10 import director_sprint10_execute


def test_sprint9_transition_planned_is_not_success(tmp_path):
    result = director_sprint9_execute(
        [{"type": "apply_transition", "duration": 0.5}], output_dir=str(tmp_path)
    )
    assert result["status"] == "failed"
    assert result["execution_results"][0]["status"] == "planned"


def test_sprint10_unknown_operation_is_not_success(tmp_path):
    result = director_sprint10_execute(
        [{"type": "not_a_real_operation"}], output_dir=str(tmp_path)
    )
    assert result["status"] == "failed"
