#!/usr/bin/env python3
"""Asset Catalogue Builder for FRAME Studio.

Manages a persistent catalogue of assets with their analysis results,
providing stable identifiers, persistence, and incremental update support.

Follows the Phase 2 approved data contracts (DATA_CONTRACTS.md).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set

import logging

log = logging.getLogger("asset.catalogue")


class AnalysisStatus(Enum):
    """Status of asset analysis."""
    DISCOVERED = "discovered"
    METADATA_ANALYZED = "metadata_analyzed"
    VISUAL_ANALYZED = "visual_analyzed"
    AUDIO_ANALYZED = "audio_analyzed"
    PARTIALLY_ANALYZED = "partially_analyzed"
    FULLY_ANALYZED = "fully_analyzed"
    FAILED = "failed"
    UNSUPPORTED = "unsupported"


@dataclass
class AssetAnalysis:
    """Analysis result for a single asset."""
    asset_id: str
    """Stable asset identifier."""
    
    filename: str
    """Original filename."""
    
    file_path: str
    """Path reference (original file must remain untouched)."""
    
    media_type: str
    """"video", "image", or "audio"."""
    
    # Metadata
    duration: Optional[float] = None
    resolution: Optional[Tuple[int, int]] = None
    fps: Optional[float] = None
    codecs: Optional[Dict[str, str]] = field(default_factory=dict)
    
    # Scene info
    scene_count: int = 0
    scenes: List[Dict[str, Any]] = field(default_factory=list)
    
    # Analysis status
    analysis_status: AnalysisStatus = AnalysisStatus.DISCOVERED
    
    # Model transparency
    model_used: Optional[str] = None
    model_analysis_available: bool = False
    
    # Quality
    quality_assessment: Dict[str, Any] = field(default_factory=dict)
    
    # Story relevance
    story_relevance: List[str] = field(default_factory=list)
    suitability_notes: List[str] = field(default_factory=list)
    
    # File integrity
    file_integrity: Dict[str, Any] = field(default_factory=dict)
    
    # Provenance
    analysis_provenance: List[Dict[str, Any]] = field(default_factory=list)
    """List of analysis steps performed, tools used, timestamps."""
    
    # Warnings
    warnings: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict for JSON persistence."""
        return {
            "asset_id": self.asset_id,
            "filename": self.filename,
            "file_path": self.file_path,
            "media_type": self.media_type,
            "duration": self.duration,
            "resolution": list(self.resolution) if self.resolution else None,
            "fps": self.fps,
            "codecs": self.codecs,
            "scene_count": self.scene_count,
            "scenes": self.scenes,
            "analysis_status": self.analysis_status.value,
            "model_used": self.model_used,
            "model_analysis_available": self.model_analysis_available,
            "quality_assessment": self.quality_assessment,
            "story_relevance": self.story_relevance,
            "suitability_notes": self.suitability_notes,
            "file_integrity": self.file_integrity,
            "analysis_provenance": self.analysis_provenance,
            "warnings": self.warnings,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> AssetAnalysis:
        """Deserialize from dict."""
        analysis_status = AnalysisStatus(data.get("analysis_status", "discovered"))
        
        # Parse scenes list
        scenes_data = data.get("scenes", [])
        scenes = []
        for s in scenes_data:
            scenes.append(s)  # Scenes are simple dicts
        
        return cls(
            asset_id=data.get("asset_id", ""),
            filename=data.get("filename", ""),
            file_path=data.get("file_path", ""),
            media_type=data.get("media_type", "video"),
            duration=data.get("duration"),
            resolution=tuple(data["resolution"]) if data.get("resolution") else None,
            fps=data.get("fps"),
            codecs=data.get("codecs", {}),
            scene_count=data.get("scene_count", 0),
            scenes=scenes,
            analysis_status=analysis_status,
            model_used=data.get("model_used"),
            model_analysis_available=data.get("model_analysis_available", False),
            quality_assessment=data.get("quality_assessment", {}),
            story_relevance=data.get("story_relevance", []),
            suitability_notes=data.get("suitability_notes", []),
            file_integrity=data.get("file_integrity", {}),
            analysis_provenance=data.get("analysis_provenance", []),
            warnings=data.get("warnings", []),
        )


@dataclass
class AssetCatalogue:
    """Structured catalogue of all assets for a project."""
    project_id: str
    """Identifier of the project."""
    
    assets: Dict[str, AssetAnalysis] = field(default_factory=dict)
    """Dictionary of asset_id -> AssetAnalysis."""
    
    total_duration: Optional[float] = None
    """Sum of all valid asset durations."""
    
    common_resolution: Optional[Tuple[int, int]] = None
    """Most common resolution across assets."""
    
    common_fps: Optional[float] = None
    """Most common FPS across assets."""
    
    analysis_complete: bool = False
    """Whether all assets have been through the full analysis pipeline."""
    
    def add_asset(self, analysis: AssetAnalysis) -> None:
        """Add an asset to the catalogue."""
        self.assets[analysis.asset_id] = analysis
        # Recompute aggregates
        valid_assets = [a for a in self.assets.values() if a.duration and a.duration > 0]
        if valid_assets:
            self.total_duration = sum(a.duration for a in valid_assets)
    
    def get_by_type(self, media_type: str) -> List[AssetAnalysis]:
        """Get all assets of a particular media type."""
        return [a for a in self.assets.values() if a.media_type == media_type]
    
    def get_valid(self) -> List[AssetAnalysis]:
        """Get all assets with valid duration > 0."""
        return [a for a in self.assets.values() if a.duration and a.duration > 0]
    
    def get_analysis_status_distribution(self) -> Dict[str, int]:
        """Get count of assets at each analysis status."""
        distribution: Dict[str, int] = {}
        for a in self.assets.values():
            status = a.analysis_status.value
            distribution[status] = distribution.get(status, 0) + 1
        return distribution
    
    def get_assets_needing_analysis(self, required_statuses: Set[AnalysisStatus]) -> List[AssetAnalysis]:
        """Get assets that need specific types of analysis."""
        needing = []
        for a in self.assets.values():
            if a.analysis_status in required_statuses:
                needing.append(a)
        return needing
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict for JSON persistence."""
        return {
            "project_id": self.project_id,
            "assets": {aid: a.to_dict() for aid, a in self.assets.items()},
            "total_duration": self.total_duration,
            "common_resolution": (
                list(self.common_resolution) if self.common_resolution else None
            ),
            "common_fps": self.common_fps,
            "analysis_complete": self.analysis_complete,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> AssetCatalogue:
        """Deserialize from dict."""
        catalogue = cls(
            project_id=data.get("project_id", ""),
            assets={},
            total_duration=data.get("total_duration"),
            common_resolution=(
                tuple(data["common_resolution"]) if data.get("common_resolution") else None
            ),
            common_fps=data.get("common_fps"),
            analysis_complete=data.get("analysis_complete", False),
        )
        
        # Reconstruct assets
        assets_data = data.get("assets", {})
        for asset_id, adata in assets_data.items():
            analysis = AssetAnalysis.from_dict(adata)
            catalogue.assets[asset_id] = analysis
        
        return catalogue


class AssetCataloguePersistence:
    """Handles persistent storage of asset catalogues."""
    
    @staticmethod
    def save_catalogue(catalogue: AssetCatalogue, file_path: str) -> bool:
        """Save an asset catalogue to disk as JSON.
        
        Args:
            catalogue: The catalogue to save.
            file_path: Path where the JSON file will be written.
        
        Returns:
            True if save was successful, False otherwise.
        """
        try:
            # Ensure the directory exists
            directory = os.path.dirname(file_path)
            if directory and not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)
            
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(catalogue.to_dict(), f, indent=2)
            
            log.info("Asset catalogue saved to %s", file_path)
            return True
            
        except (IOError, OSError) as e:
            log.error("Failed to save asset catalogue to %s: %s", file_path, e)
            return False
    
    @staticmethod
    def load_catalogue(file_path: str, project_id: str = "") -> Optional[AssetCatalogue]:
        """Load an asset catalogue from disk.
        
        Args:
            file_path: Path to the JSON file.
            project_id: Expected project ID (optional, for validation).
        
        Returns:
            The loaded catalogue, or None if loading failed.
        """
        try:
            if not os.path.exists(file_path):
                log.warning("Asset catalogue file not found: %s", file_path)
                return None
            
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # Validate project ID if provided
            if project_id and data.get("project_id", "") != project_id:
                log.warning(
                    "Project ID mismatch: expected '%s', got '%s'",
                    project_id,
                    data.get("project_id", ""),
                )
            
            catalogue = AssetCatalogue.from_dict(data)
            log.info("Asset catalogue loaded from %s (%d assets)", file_path, len(catalogue.assets))
            return catalogue
            
        except (json.JSONDecodeError, IOError, OSError) as e:
            log.error("Failed to load asset catalogue from %s: %s", file_path, e)
            return None