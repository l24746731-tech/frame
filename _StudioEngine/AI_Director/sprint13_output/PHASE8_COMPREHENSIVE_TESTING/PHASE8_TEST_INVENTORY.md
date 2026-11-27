# Phase 8 Test Inventory

## Test Discovery

| Category | Files | Tests |
|----------|-------|-------|
| Unit tests (tests/unit/) | 42 | 342 |
| Integration tests (tests/integration/) | 1 | 4 |
| Phase 5 tests (sprint13_output/) | 1 | 41 |
| **Total** | **44** | **387** |

## Test Framework
- pytest (with asyncio auto mode)
- Python 3.11

## Collection Errors (2)
- `test_cinematography_safety.py` — Missing cv2 (OpenCV)
- `test_safe_media_scanner.py` — Missing cv2 (OpenCV)

## Test Results Summary

| Status | Count |
|--------|-------|
| Passed | 286 (+ 41 Phase 5) |
| Failed | 4 |
| Skipped | 5 |
| Collection errors | 2 |
| **Total discoverable** | **387** |

## Failed Tests (4)

1. `test_frame_metric_accuracy.py::test_frame_metrics_are_real_measurements` — Missing cv2
2. `test_frame_metric_accuracy.py::test_laplacian_focus_score_drops_after_blur` — Missing cv2
3. `test_music_analysis.py::test_analyze_library_without_optional_clap` — Missing librosa
4. `test_production_orchestrator.py::test_executor_returning_none_requires_review` — Pre-existing

## Environment Limitations
- cv2 (OpenCV) not installed — 2 test files cannot be collected
- librosa not installed — 1 test fails
- These are environment dependencies, not Phase 8 defects
