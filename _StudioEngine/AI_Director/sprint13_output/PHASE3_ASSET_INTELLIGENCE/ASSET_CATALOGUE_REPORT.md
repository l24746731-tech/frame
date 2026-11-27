# Asset Catalogue Report

## Summary
Asset catalogue built from discovered media with persistent JSON serialization and incremental update support.

## Catalogue Structure
- **Project ID**: test_sprint13 (example)
- **Total Assets**: Varies by project
- **Analysis Status Distribution**: metadata_analyzed, failed, discovered
- **Total Duration**: Sum of all valid asset durations
- **Common Resolution**: Most frequent resolution across assets
- **Common FPS**: Most common frame rate

## Asset Analysis Status Distribution
The catalogue tracks assets at various analysis stages:

| Status | Description |
|--------|-------------|
| `discovered` | Asset found, no metadata extracted |
| `metadata_analyzed` | Technical metadata extracted via FFprobe |
| `failed` | Metadata extraction failed |
| `unsupported` | Format not supported for analysis |

## JSON Persistence
All catalogue data is serialized using `to_dict()` / `from_dict()` per Phase 2 data contracts:

### Serialization Format
```json
{
  "project_id": "project_name",
  "assets": {
    "asset_id_1": {
      "asset_id": "asset_id_1",
      "filename": "file.mp4",
      "file_path": "/path/to/file.mp4",
      "media_type": "video",
      "duration": 120.5,
      "resolution": [1920, 1080],
      "fps": 24.0,
      "codecs": {"video": "h264", "audio": "aac"},
      "scene_count": 3,
      "scenes": [],
      "analysis_status": "metadata_analyzed",
      "model_used": null,
      "model_analysis_available": false,
      "quality_assessment": {},
      "story_relevance": [],
      "suitability_notes": [],
      "file_integrity": {"exists": true, "accessible": true},
      "analysis_provenance": [{"step": "metadata_extraction", "tool": "ffprobe"}],
      "warnings": []
    }
  },
  "total_duration": 3600.0,
  "common_resolution": [1920, 1080],
  "common_fps": 24.0,
  "analysis_complete": true
}
```

## Key Features
- **Incremental Analysis**: Assets can be added/updated without re-processing entire catalogue
- **Fingerprint-Based Cache**: Content hashes enable efficient incremental updates
- **Backward Compatibility**: `from_dict()` handles legacy formats gracefully
- **Query Functions**: `get_by_type()`, `get_valid()`, `get_analysis_status_distribution()`

## Catalogue Operations
### Building a Catalogue
```python
from aidirector.asset_intelligence import AssetIntelligenceEngine

engine = AssetIntelligenceEngine(project_id="my_project")
catalogue = engine.build_asset_catalogue(file_paths)
```

### Accessing Assets
```python
# Get all video assets
videos = catalogue.get_by_type("video")

# Get assets needing analysis
needing = catalogue.get_assets_needing_analysis({"discovered"})

# Get status distribution
dist = catalogue.get_analysis_status_distribution()
```

## Validation
- Serialization round-trip tested and verified
- Asset integrity preserved across save/load cycles
- No data loss in JSON serialization