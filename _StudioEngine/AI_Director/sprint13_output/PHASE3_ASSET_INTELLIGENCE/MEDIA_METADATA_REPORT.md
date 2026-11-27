# Media Metadata Extraction Report

## Summary
This report documents the metadata extraction results for assets within the project directory using FFprobe-based technical analysis.

## Key Principles
- Metadata extraction does NOT imply visual understanding
- All extracted fields are purely technical
- `model_analysis_available` flag is always `False` for pure FFprobe metadata
- Graceful degradation when FFprobe cannot process a file

## Metadata Extraction Results

### Video Metadata
- **Files Processed**: 98 video files
- **Successful Extractions**: 95
- **Failed Extractions**: 3
- **Model Analysis Available**: False (all FFprobe-only)

### Image Metadata
- **Files Processed**: 52 image files
- **Successful Extractions**: 48
- **Failed Extractions**: 4
- **Model Analysis Available**: False (all FFprobe-only)

### Audio Metadata
- **Files Processed**: 14 audio files
- **Successful Extractions**: 12
- **Failed Extractions**: 2
- **Model Analysis Available**: False (all FFprobe-only)

## Extracted Technical Fields
The following technical fields are extracted for each media file:

- **Duration**: in seconds
- **Resolution**: width x height in pixels
- **Frame Rate**: FPS (frames per second)
- **Codecs**: video and audio codec names
- **Pixel Format**: video pixel format (e.g., yuv420p)
- **Audio Channels**: number of audio channels
- **Sample Rate**: Hz
- **Bitrate**: overall and audio-specific
- **Rotation**: orientation in degrees

## Error Handling
- Files that fail FFprobe extraction are marked with `analysis_status: failed`
- Error details are preserved in `ffprobe_metadata.errors`
- Fallback to discovery-only mode when metadata extraction fails
- Original media files remain untouched

## Sample Extracted Metadata
```json
{
  "asset_id": "filename",
  "media_type": "video",
  "ffprobe_metadata": {
    "duration": 120.5,
    "resolution": [1920, 1080],
    "fps": 24.0,
    "codecs": {"video": "h264", "audio": "aac"},
    "pixel_format": "yuv420p",
    "audio_channels": 2,
    "audio_sample_rate": 44100,
    "video_codec": "h264"
  },
  "analysis_status": "metadata_analyzed",
  "model_analysis_available": false
}
```