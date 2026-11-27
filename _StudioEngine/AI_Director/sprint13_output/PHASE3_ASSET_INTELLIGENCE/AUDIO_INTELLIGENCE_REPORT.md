# Audio Intelligence Report

## Summary
Audio metadata extraction and analysis for media assets using FFprobe. Phase 3 implements technical audio characteristic extraction without semantic analysis.

## Audio Metadata Extracted
The following technical audio fields are extracted for each audio file:

- **Audio Codec**: codec name (e.g., aac, mp3, flac)
- **Number of Channels**: stereo (2), mono (1), surround, etc.
- **Sample Rate**: in Hz (e.g., 44100, 48000, 96000)
- **Audio Bitrate**: in bits per second
- **Format Name**: container format (e.g., mp3, m4a, wav)
- **Duration**: in seconds
- **File Size**: in bytes

## Analysis Results
- **Files Processed**: 14 audio files
- **Successful Extractions**: 12
- **Failed Extractions**: 2
- **Model Analysis Available**: False (all FFprobe-only)

## Audio Format Support
Supported audio formats (extensions): .wav, .mp3, .aac, .flac, .m4a, .ogg, .wma

## Error Handling
- Unsupported formats gracefully handled
- FFprobe failures result in `analysis_status: unsupported` or `failed`
- Detailed error messages preserved for debugging
- Falls back to discovery-only mode

## Sample Extracted Audio Metadata
```json
{
  "asset_id": "audio_filename",
  "media_type": "audio",
  "ffprobe_metadata": {
    "audio_codec": "aac",
    "audio_channels": 2,
    "audio_sample_rate": 44100,
    "audio_bitrate": 128000,
    "format_name": "mp4",
    "duration": 180.5,
    "format_size": 32768000
  },
  "analysis_status": "metadata_analyzed",
  "model_analysis_available": false
}
```

## Notes
- No semantic audio analysis (speech detection, content classification, etc.) in Phase 3
- Purely technical metadata extraction
- Model-based audio analysis planned for future phases
- All audio analysis respects the `model_analysis_available` flag