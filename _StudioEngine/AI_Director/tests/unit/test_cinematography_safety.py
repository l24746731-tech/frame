"""Regression checks for the FRAME cinematography crop/tracking helpers."""
import numpy as np
import pytest

from aidirector.cinematography_crop import track_subject_across_frames


def test_tracking_uses_frame_dimensions_when_motion_is_detected():
    first = np.zeros((100, 100, 3), dtype=np.uint8)
    second = first.copy()
    second[30:65, 35:70] = 255  # >1% motion region
    result = track_subject_across_frames([first, second], subject_detection_interval=1)
    assert result["status"] == "completed"
    assert len(result["tracking_data"]) == 2
    assert result["tracking_data"][1]["motion_vector"] is not None


def test_zero_detection_interval_is_safely_normalized():
    first = np.zeros((64, 64, 3), dtype=np.uint8)
    second = first.copy()
    result = track_subject_across_frames([first, second], subject_detection_interval=0)
    assert result["status"] == "completed"
    assert all(row["subject_detected"] for row in result["tracking_data"])


def test_mismatched_frame_dimensions_are_rejected():
    first = np.zeros((64, 64, 3), dtype=np.uint8)
    second = np.zeros((64, 80, 3), dtype=np.uint8)
    with pytest.raises(ValueError, match="same dimensions"):
        track_subject_across_frames([first, second])
