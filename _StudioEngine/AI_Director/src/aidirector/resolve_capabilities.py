"""Resolve capability registry for FRAME Studio.

Maps Resolve edition and available features to a structured capability
registry. Capabilities are separated into Free-edition, Studio-specific,
hardware-dependent, and AI-assisted categories.

Usage:
    from aidirector.resolve_capabilities import get_resolve_capabilities,
    check_capability, validate_production_requirements

    caps = get_resolve_capabilities(edition)
    if check_capability("color_grading", caps):
        # Proceed with colour grading
"""

from __future__ import annotations

import logging
import os
import subprocess
from typing import Any, Dict, List, Optional

log = logging.getLogger("resolve.capabilities")

# ---------------------------------------------------------------------------
# Base capability definitions
# ---------------------------------------------------------------------------

BASE_CAPABILITIES: Dict[str, Dict[str, Any]] = {
    "transcode": {
        "description": "Transcode video between formats/codecs",
        "category": "general",
        "requires": ["ffmpeg"],
    },
    "metadata_inspect": {
        "description": "Inspect media metadata (duration, codec, resolution)",
        "category": "general",
        "requires": ["ffprobe"],
    },
    "audio_extract": {
        "description": "Extract audio track from video",
        "category": "general",
        "requires": ["ffmpeg"],
    },
    "thumbnail_generate": {
        "description": "Generate a thumbnail frame from video",
        "category": "general",
        "requires": ["ffmpeg"],
    },
    "free_edition": {
        "description": "Free edition specific operations",
        "category": "free_edition",
    },
    "fusion": {
        "description": "Fusion node-based compositing",
        "category": "studio_edition",
        "note": "Fusion module presence does NOT guarantee Studio licensing; "
                "see resolve_edition detection limitations.",
    },
    "fairlight": {
        "description": "Fairlight audio post-production tools",
        "category": "studio_edition",
        "note": "Studio edition includes full Fairlight integration.",
    },
    "multi_user": {
        "description": "Collaborative project features",
        "category": "studio_edition",
    },
    "gpu_acceleration": {
        "description": "GPU-accelerated decoding/encoding",
        "category": "hardware_dep",
        "requires_gpu": True,
    },
    "ai_denoise": {
        "description": "AI-based noise reduction",
        "category": "ai_assisted",
        "note": "Requires compatible GPU and optional model files.",
    },
    "ai_segmentation": {
        "description": "AI-based scene/shot segmentation",
        "category": "ai_assisted",
        "note": "May require Qwen-VL or other VLM; not integrated into core pipeline.",
    },
}

# ---------------------------------------------------------------------------
# Edition-to-capability mapping
# ---------------------------------------------------------------------------

EDITION_CAPABILITY_MAP: Dict[str, List[str]] = {
    "FREE": [
        "transcode",
        "metadata_inspect",
        "audio_extract",
        "thumbnail_generate",
    ],
    "STUDIO": [
        "transcode",
        "metadata_inspect",
        "audio_extract",
        "thumbnail_generate",
        "fusion",
        "fairlight",
        "multi_user",
    ],
    "UNKNOWN": [
        "transcode",
        "metadata_inspect",
        "audio_extract",
        "thumbnail_generate",
    ],
}


# ---------------------------------------------------------------------------
# Capability Registry class
# -------------------------------------------------------------------------__


class CapabilityRegistry:
    """Manages Resolve capability discovery and validation."""

    def __init__(self, edition: str = "UNKNOWN", version: Optional[str] = None):
        self.edition = edition
        self.version = version
        self._base_caps = dict(BASE_CAPABILITIES)
        self._edition_caps = list(EDITION_CAPABILITY_MAP.get(edition, []))
        self._cache: Dict[str, Dict[str, Any]] = {}

    def get_edition(self) -> str:
        return self.edition

    def get_version(self) -> Optional[str]:
        return self.version

    def get_capabilities(self) -> Dict[str, Dict[str, Any]]:
        """Return all base capabilities with edition suitability flags."""
        result: Dict[str, Dict[str, Any]] = {}
        for name, cap in self._base_caps.items():
            is_available = name in self._edition_caps
            info = dict(cap)  # copy
            info["edition_available"] = is_available
            info["edition"] = self.edition
            # Add category
            info["category"] = cap.get("category", "general")
            # Add notes/requirements
            if "note" in cap:
                info["note"] = cap["note"]
            if "requires_gpu" in cap:
                info["requires_gpu"] = cap["requires_gpu"]
            if "requires" in cap:
                info["requires"] = cap["requires"]
            result[name] = info
        return result

    def check_capability(self, capability_name: str) -> Dict[str, Any]:
        """Check if a capability is available for the current edition.

        Returns a dict with:
            - available: bool
            - edition_restricted: bool
            - evidence: str
        """
        key = capability_name
        if key in self._cache:
            return self._cache[key]

        cap_info = self._base_caps.get(capability_name)
        if cap_info is None:
            result = {
                "available": False,
                "edition_restricted": True,
                "evidence": f"Unknown capability: {capability_name}",
            }
            self._cache[key] = result
            return result

        is_edition_available = capability_name in self._edition_caps

        if cap_info["category"] == "ai_assisted":
            result = {
                "available": False,
                "edition_restricted": False,
                "evidence": f"AI capability '{capability_name}' is experimental; "
                "requires separate model installation and is not part of the core pipeline.",
            }
        elif not is_edition_available:
            result = {
                "available": False,
                "edition_restricted": True,
                "evidence": f"Capability '{capability_name}' requires {self.edition} edition; "
                f"current edition is {self.edition}.",
            }
        else:
            # Check hardware requirements
            requires_gpu = cap_info.get("requires_gpu", False)
            has_gpu = self._has_gpu()
            if requires_gpu and not has_gpu:
                result = {
                    "available": False,
                    "edition_restricted": False,
                    "evidence": f"Capability '{capability_name}' requires GPU hardware not detected.",
                }
            else:
                result = {
                    "available": True,
                    "edition_restricted": False,
                    "evidence": f"Capability '{capability_name}' is available for {self.edition} edition.",
                }

        self._cache[key] = result
        return result

    def _has_gpu(self) -> bool:
        """Check if a compatible GPU is available."""
        try:
            result = subprocess.run(
                ["nvidia-smi", "-q", "gpu_name"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return result.returncode == 0
        except Exception:
            return False

    def validate_production_requirements(
        self, plan: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Validate that production plan requirements are met.

        Args:
            plan: Optional dict with 'resolution', 'fps', and other attributes.

        Returns a dict with:
            - valid: bool
            - issues: List[Dict] with 'capability', 'issue', 'severity'
            - recommendations: List[str]
        """
        issues: List[Dict[str, Any]] = []
        recommendations: List[str] = []

        # Check edition capabilities
        caps = self.get_capabilities()
        for name, info in caps.items():
            if not info.get("edition_available", False):
                issues.append(
                    {
                        "capability": name,
                        "issue": f"Not available for {self.edition} edition",
                        "severity": "warning",
                    }
                )

        # Check resolution/FPS compatibility
        if plan and isinstance(plan, dict):
            res = plan.get("resolution")
            if res and len(res) >= 1 and res[0] > 4096:
                issues.append(
                    {
                        "capability": "resolution",
                        "issue": f"Resolution {res} may be too high for H.264 encoding",
                        "severity": "warning",
                    }
                )
            if res and len(res) >= 2 and res[1] > 4096:
                issues.append(
                    {
                        "capability": "resolution",
                        "issue": f"Resolution {res} may be too high for H.264 encoding",
                        "severity": "warning",
                    }
                )
            fps = plan.get("fps")
            if fps and fps > 120:
                issues.append(
                    {
                        "capability": "frame_rate",
                        "issue": f"Frame rate {fps}fps exceeds typical H.264 limits",
                        "severity": "info",
                    }
                )

        # Sort by severity
        severity_order = {"info": 0, "warning": 1, "error": 2}
        # Separate errors from warnings/info
        errors = [i for i in issues if i.get("severity") == "error"]
        other_issues = [i for i in issues if i.get("severity") != "error"]
        other_issues.sort(key=lambda x: severity_order.get(x.get("severity", "info"), 0))
        sorted_issues = errors + other_issues

        valid = len(errors) == 0

        return {
            "valid": valid,
            "issues": sorted_issues,
            "recommendations": recommendations,
        }


# ---------------------------------------------------------------------------
# Convenience wrappers
# -------------------------------------------------------------------------__


def get_resolve_capabilities(edition: str = None, version: str = None) -> Dict[str, Any]:
    """Convenience function to get capabilities for a given edition.

    Args:
        edition: One of FREE, STUDIO, UNKNOWN
        version: Optional Resolve version string

    Returns:
        Dict with edition, capabilities (dict), and registry summary.
    """
    registry = CapabilityRegistry(edition=edition, version=version)
    caps = registry.get_capabilities()
    validation = registry.validate_production_requirements(None)

    return {
        "edition": registry.edition,
        "version": registry.version,
        "capabilities": caps,
        "validation": validation,
    }


def check_capability(capability_name: str, edition: str = None) -> Dict[str, Any]:
    """Convenience function to check a single capability.

    Args:
        capability_name: Name of the capability (e.g., 'color_grading')
        edition: One of FREE, STUDIO, UNKNOWN. If None, uses global setting.

    Returns:
        Dict with 'available', 'edition_restricted', 'evidence'.
    """
    registry = CapabilityRegistry(edition=edition)
    return registry.check_capability(capability_name)


def validate_production_requirements(plan: Optional[Dict[str, Any]] = None, edition: str = None) -> Dict[str, Any]:
    """Convenience function to validate production plan requirements.

    Args:
        plan: Optional dict with 'resolution', 'fps', etc.
        edition: One of FREE, STUDIO, UNKNOWN. If None, uses global setting.

    Returns:
        Dict with 'valid', 'issues', 'recommendations'.
    """
    registry = CapabilityRegistry(edition=edition)
    return registry.validate_production_requirements(plan)