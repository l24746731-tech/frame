"""Sprint 7 regression tests for VFX Engine module."""

import sys
import numpy as np
import pytest

# Skip all tests if cv2 is not available
pytest.importorskip("cv2", reason="cv2 (OpenCV) not installed in this environment")

import numpy as np
import pytest

sys.path.insert(0, r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\src")
from aidirector.vfx_engine import (
    create_bezier_mask, chroma_key, remove_object,
    track_object, camera_track, replace_screen,
    composite_environment, add_light_rays,
    generate_particles, update_particles,
    add_shadow, add_reflection
)


class TestBezierMask:
    """Test Bezier mask creation for rotoscoping."""
    
    def test_basic_mask_creation(self):
        """Test basic Bezier mask creation."""
        result = create_bezier_mask(
            image_size=(1920, 1080),
            control_points=[(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)],
            closure=True
        )
        assert result["status"] == "success"
        assert result["mask"].shape == (1080, 1920)
        assert result["contour"].size > 0
    
    def test_mask_without_closure(self):
        """Test mask creation without closure."""
        result = create_bezier_mask(
            image_size=(1920, 1080),
            control_points=[(0.1, 0.1), (0.5, 0.5), (0.9, 0.1)],
            closure=False
        )
        assert result["status"] == "success"


class TestChromaKey:
    """Test green-screen chroma key operations."""
    
    def test_chroma_key_basic(self):
        """Test basic chroma key operation."""
        foreground = np.zeros((1080, 1920, 3), dtype=np.uint8)
        foreground[:, :] = (0, 255, 0)  # Solid green
        background = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        
        result = chroma_key(foreground, background, tolerance=30, edge_feather=5)
        assert result["status"] == "success"
        assert "result" in result
        assert "alpha_mask" in result
        assert result["alpha_mask"].shape == (1080, 1920)
    
    def test_chroma_key_with_different_tolerance(self):
        """Test chroma key with different tolerance values."""
        foreground = np.full((1080, 1920, 3), (0, 255, 0), dtype=np.uint8)
        background = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        
        for tol in [10, 30, 50]:
            result = chroma_key(foreground, background, tolerance=tol, edge_feather=3)
            assert result["status"] == "success"


class TestObjectRemoval:
    """Test object removal operations."""
    
    def test_object_removal_telea(self):
        """Test object removal using TELEA algorithm."""
        frame = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        mask = np.zeros((1080, 1920), dtype=np.uint8)
        mask[400:600, 500:700] = 255
        
        result = remove_object(frame, mask, patch_method="telepaint")
        assert result["status"] == "success"
        assert "result" in result
        assert result["removed_area"] > 0
    
    def test_object_removal_ns(self):
        """Test object removal using NS algorithm."""
        frame = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        mask = np.zeros((1080, 1920), dtype=np.uint8)
        mask[300:500, 400:600] = 255
        
        result = remove_object(frame, mask, patch_method="content_aware")
        assert result["status"] == "success"


class TestMotionTracking:
    """Test motion tracking operations."""
    
    def test_track_object_basic(self):
        """Test basic object tracking across frames."""
        frame_sequence = [
            np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
            for _ in range(5)
        ]
        initial_bbox = (500, 400, 200, 200)
        
        result = track_object(frame_sequence, initial_bbox, tracker_type="csrt")
        assert result["status"] in ("completed", "partially_lost")
        assert len(result["results"]) == 5
    
    def test_tracker_types(self):
        """Test different tracker types."""
        frame_sequence = [
            np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
            for _ in range(3)
        ]
        
        for tracker in ["csrt", "mosse", "kcf", "mil"]:
            result = track_object(frame_sequence, (500, 400, 200, 200), tracker_type=tracker)
            assert result["status"] in ("completed", "partially_lost")


class TestCameraTracking:
    """Test camera motion tracking."""
    
    def test_camera_track_basic(self):
        """Test basic camera tracking."""
        frame_sequence = [
            np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
            for _ in range(5)
        ]
        
        result = camera_track(frame_sequence, feature_count=100, quality_level=0.01)
        assert result["status"] == "completed"
        assert len(result["translations"]) == 5
        assert len(result["rotations"]) == 5


class TestScreenReplacement:
    """Test screen/replacement operations."""
    
    def test_screen_replace_basic(self):
        """Test basic screen replacement."""
        frame = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        new_content = np.random.randint(0, 255, (200, 200, 3), dtype=np.uint8)
        
        result = replace_screen(frame, (960 - 100, 540 - 100, 200, 200), new_content)
        assert result["status"] == "success"
        assert "result" in result


class TestEnvironmentalCompositing:
    """Test environmental compositing with depth awareness."""
    
    def test_compositing_basic(self):
        """Test basic environmental compositing."""
        h, w = 1080, 1920
        foreground = np.random.randint(0, 255, (h, w, 3), dtype=np.uint8)
        background = np.random.randint(0, 255, (h, w, 3), dtype=np.uint8)
        mask = np.ones((h, w), dtype=np.uint8)  # Full mask
        
        result = composite_environment(
            foreground, background, mask,
            background_depth=np.ones((h, w), dtype=np.float32) * 0.8,
            foreground_depth=np.ones((h, w), dtype=np.float32) * 0.3,
        )
        assert result["status"] == "success"
        assert "result" in result


class TestLightRays:
    """Test light rays effect."""
    
    def test_light_rays_basic(self):
        """Test basic light rays effect."""
        footage = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        
        result = add_light_rays(footage, light_source=(0.5, 0.5), intensity=0.8, ray_count=10)
        assert result.shape == footage.shape


class TestParticleEffects:
    """Test particle/smoke/fire effects."""
    
    def test_particle_generation(self):
        """Test particle effect generation."""
        frame = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        emit_region = (960 - 200, 540 - 200, 400, 400)
        
        result = generate_particles(
            frame, emit_region, particle_count=100, lifespan=30, gravity=0.5
        )
        assert result["status"] == "initialized"
        assert "particles" in result
    
    def test_particle_update(self):
        """Test particle update and rendering."""
        particles = [
            {
                "pos": [960.0, 540.0],
                "vel": [1.0, 1.0],
                "life": 30.0,
                "max_life": 30.0,
                "size": 2.0,
                "color": (255, 255, 255),
            }
        ]
        frame = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        emit_region = (960 - 200, 540 - 200, 400, 400)
        
        result_frame = update_particles(particles, frame, emit_region)
        assert result_frame.shape == frame.shape


class TestShadowsAndReflections:
    """Test shadow and reflection operations."""
    
    def test_add_shadow_basic(self):
        """Test basic shadow addition."""
        footage = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        obj_bbox = (960 - 200, 540 - 200, 400, 400)
        
        result = add_shadow(footage, obj_bbox, light_direction=(0.5, -1.0), softness=0.3)
        assert result.shape == footage.shape
    
    def test_add_reflection_basic(self):
        """Test basic reflection addition."""
        footage = np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
        obj_bbox = (960 - 200, 540 - 200, 400, 400)
        
        result = add_reflection(footage, obj_bbox, reflection_intensity=0.3, reflection_blur=3.0)
        assert result.shape == footage.shape


class TestVFXPipeline:
    """Test VFX pipeline execution."""
    
    def test_vfx_pipeline_basic(self):
        """Test basic VFX pipeline execution."""
        frames = [
            np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)
            for _ in range(3)
        ]
        
        operations = [
            {"type": "light_rays", "light_source": (0.5, 0.5), "intensity": 0.5, "ray_count": 10},
        ]
        
        result = __import__("aidirector.vfx_engine", fromlist=["vfx_pipeline"]).vfx_pipeline(frames, operations)
        assert isinstance(result, list)
        assert len(result) == 3


# Run tests if called directly
if __name__ == "__main__":
    pytest.main([__file__, "-v"])