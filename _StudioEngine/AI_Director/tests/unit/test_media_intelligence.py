"""Unit tests for Media Intelligence & Quality Analysis in FRAME Studio."""

import sqlite3
import numpy as np
import pytest
from pathlib import Path

from aidirector.studio.db import init_studio_db
from aidirector.studio.media_intelligence import (
    TechnicalQualityAnalyzer,
    TechnicalQualityMetrics,
    SemanticVisionTags,
    MediaAnalysisResult,
    MediaIntelligenceEngine,
    DuplicateVerifier,
)


@pytest.fixture
def test_db(tmp_path: Path) -> Path:
    db_file = tmp_path / "test_media_memory.sqlite3"
    conn = sqlite3.connect(str(db_file))
    init_studio_db(conn)
    conn.close()
    return db_file


def test_aspect_ratio_classification():
    # Landscape
    aspect_type, ratio = TechnicalQualityAnalyzer.classify_aspect_ratio(1920, 1080)
    assert aspect_type == "landscape"
    assert ratio == 1.7778

    # Portrait
    p_type, p_ratio = TechnicalQualityAnalyzer.classify_aspect_ratio(1080, 1920)
    assert p_type == "portrait"
    assert p_ratio == 0.5625

    # Square
    s_type, s_ratio = TechnicalQualityAnalyzer.classify_aspect_ratio(1080, 1080)
    assert s_type == "square"
    assert s_ratio == 1.0


def test_sharpness_and_blur_detection():
    # 1. High sharpness: checkerboard pattern
    sharp = np.zeros((200, 200, 3), dtype=np.uint8)
    sharp[::20, :, :] = 255
    sharp[:, ::20, :] = 255

    m_sharp = TechnicalQualityAnalyzer.analyze_frame_array(sharp)
    assert m_sharp["sharpness_laplacian"] > 100.0
    assert m_sharp["sharpness_sobel"] > 10.0

    # 2. Low sharpness: blurred / flat image
    blurry = np.full((200, 200, 3), 128, dtype=np.uint8)
    m_blurry = TechnicalQualityAnalyzer.analyze_frame_array(blurry)
    assert m_blurry["sharpness_laplacian"] == 0.0
    assert m_blurry["sharpness_sobel"] == 0.0


def test_luminance_and_clipping_detection():
    # Balanced mid-gray
    mid = np.full((100, 100, 3), 128, dtype=np.uint8)
    m_mid = TechnicalQualityAnalyzer.analyze_frame_array(mid)
    assert m_mid["mean_luminance"] == 128.0
    assert m_mid["highlight_clipping_ratio"] == 0.0
    assert m_mid["shadow_clipping_ratio"] == 0.0
    assert m_mid["exposure_quality"] == 1.0

    # Blown highlights
    blown = np.full((100, 100, 3), 250, dtype=np.uint8)
    m_blown = TechnicalQualityAnalyzer.analyze_frame_array(blown)
    assert m_blown["highlight_clipping_ratio"] == 1.0
    assert m_blown["exposure_quality"] < 0.2

    # Crushed shadows
    crushed = np.full((100, 100, 3), 5, dtype=np.uint8)
    m_crushed = TechnicalQualityAnalyzer.analyze_frame_array(crushed)
    assert m_crushed["shadow_clipping_ratio"] == 1.0
    assert m_crushed["exposure_quality"] < 0.2


def test_duplicate_verifier_sha256(tmp_path: Path):
    f_orig = tmp_path / "orig.mov"
    f_copy = tmp_path / "copy.mov"
    f_diff = tmp_path / "diff.mov"

    data_a = b"HEADER_FRAMES" * 1000 + b"VIDEO_PAYLOAD" * 2000
    data_b = b"OTHER_VIDEO_PAYLOAD" * 3000

    f_orig.write_bytes(data_a)
    f_copy.write_bytes(data_a)
    f_diff.write_bytes(data_b)

    # Identical pair
    is_match, orig_sha, dup_sha = DuplicateVerifier.verify_pair(f_orig, f_copy)
    assert is_match is True
    assert orig_sha == dup_sha
    assert len(orig_sha) == 64

    # Differing pair
    is_match_diff, _, diff_sha = DuplicateVerifier.verify_pair(f_orig, f_diff)
    assert is_match_diff is False
    assert orig_sha != diff_sha

    # Verify original files remain intact and untouched
    assert f_orig.exists()
    assert f_copy.exists()
    assert f_diff.exists()
    assert f_orig.stat().st_size == len(data_a)
    assert f_copy.stat().st_size == len(data_a)


def test_composite_quality_scoring():
    # Excellent asset
    tech_exc = TechnicalQualityMetrics(
        sharpness_laplacian=450.0,
        sharpness_sobel=35.0,
        mean_luminance=125.0,
        luminance_std=60.0,
        highlight_clipping_ratio=0.01,
        shadow_clipping_ratio=0.01,
        exposure_quality=0.98,
        aspect_ratio_type="landscape",
        aspect_ratio_val=1.7778,
        framing_scale="wide",
        width=1920,
        height=1080,
    )
    score_exc, tier_exc = MediaIntelligenceEngine.calculate_composite_score(tech_exc)
    assert score_exc >= 0.75
    assert tier_exc == "excellent"

    # Poor asset (blurry, underexposed, small)
    tech_poor = TechnicalQualityMetrics(
        sharpness_laplacian=5.0,
        sharpness_sobel=1.0,
        mean_luminance=15.0,
        luminance_std=5.0,
        highlight_clipping_ratio=0.0,
        shadow_clipping_ratio=0.85,
        exposure_quality=0.10,
        aspect_ratio_type="landscape",
        aspect_ratio_val=1.7778,
        framing_scale="wide",
        width=320,
        height=180,
    )
    score_poor, tier_poor = MediaIntelligenceEngine.calculate_composite_score(tech_poor)
    assert score_poor < 0.35
    assert tier_poor == "poor"


def test_database_persistence(test_db: Path):
    engine = MediaIntelligenceEngine(db_path=test_db)
    
    # Insert mock inventory item first to satisfy foreign key
    conn = sqlite3.connect(str(test_db))
    conn.execute(
        """
        INSERT INTO user_media_inventory (
            asset_id, file_path, file_name, file_extension, media_kind,
            file_size_bytes, partial_hash, is_duplicate
        ) VALUES ('ast_mock_1', 'C:/mock/video.mp4', 'video.mp4', '.mp4', 'video', 1000000, 'phash', 0)
        """
    )
    conn.commit()
    conn.close()

    tech = TechnicalQualityMetrics(
        sharpness_laplacian=250.0,
        sharpness_sobel=22.0,
        mean_luminance=120.0,
        luminance_std=50.0,
        highlight_clipping_ratio=0.02,
        shadow_clipping_ratio=0.02,
        exposure_quality=0.95,
        aspect_ratio_type="landscape",
        aspect_ratio_val=1.7778,
        framing_scale="medium",
        width=1920,
        height=1080,
        video_sampled_frames_count=3,
        temporal_stability_score=0.92,
    )
    semantic = SemanticVisionTags(
        description="A serene cinematic landscape at dusk.",
        subjects=["mountains", "river"],
        framing="medium",
        lighting_mood="dusk",
        environment="nature",
        model_used="qwen3-vl:4b",
        inference_duration_seconds=12.5,
    )
    result = MediaAnalysisResult(
        asset_id="ast_mock_1",
        file_path="C:/mock/video.mp4",
        media_kind="video",
        technical=tech,
        semantic=semantic,
        composite_quality_score=0.825,
        quality_tier="excellent",
        verified_full_sha256="abc123mockhash",
        is_verified_duplicate=0,
        analysis_duration_seconds=14.2,
        analyzed_at="2026-11-20T09:00:00Z",
    )

    engine._save_analysis_record(result)

    # Query back
    conn = sqlite3.connect(str(test_db))
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM media_intelligence_analysis WHERE asset_id='ast_mock_1'").fetchone()
    conn.close()

    assert row is not None
    assert row["asset_id"] == "ast_mock_1"
    assert row["composite_quality_score"] == 0.825
    assert row["quality_tier"] == "excellent"
    assert row["framing_scale"] == "medium"
    assert row["aspect_ratio_type"] == "landscape"
    assert row["temporal_stability_score"] == 0.92
    assert row["model_used"] == "qwen3-vl:4b"
