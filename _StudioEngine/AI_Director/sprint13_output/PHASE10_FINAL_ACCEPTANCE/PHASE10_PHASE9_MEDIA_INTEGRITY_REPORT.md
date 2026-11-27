# Phase 10C — Phase 9 Media Integrity Report

## File: phase9_cinematic_preview.mp4

### FFprobe Results
- File size: 162,977 bytes
- Container: MP4 (mov,mp4,m4a,3gp,3g2,mj2)
- Duration: 45.0 seconds
- Bitrate: 28,973 bps (very low - source clips are tiny test files)
- Video codec: H.264 (High profile)
- Resolution: 1920x1080
- Frame rate: 30/1 (30 fps)
- Pixel format: yuv420p
- Audio streams: 0 (no audio - only 1 of 15 source clips has audio)

### Full Decode Test
- Result: PASS (no decode errors)
- Return code: 0
- Frames: 1350 (45s @ 30fps)

### Representative Frames
| Time | Avg Brightness | Assessment |
|------|---------------|------------|
| 0s | 0.0 | Black (title_opening.mp4 is black test clip) |
| 10s | 99.3 | Dark content (clip_0.mp4) |
| 20s | 99.3 | Dark content (clip_1.mp4) |
| 30s | 99.3 | Dark content (clip_2.mp4) |
| 40s | 1.6 | Near-black (credits.mp4) |

### Source Clip Brightness (for comparison)
- title_opening.mp4: 0.0 (black)
- clip_0.mp4: 99.3 (dark)
- credits.mp4: 1.6 (near-black)

### Assessment
The video is valid and decodes without errors. The low brightness is a characteristic of the source test clips, not a rendering defect. The video contains actual source footage concatenated via FFmpeg.

### Audio
- No audio track in final video (source limitation)
- Only sprint9_demo.mp4 has audio (not included in concat)
- Audio QC reported as WARNING (not FAIL)

### Conclusion
The Phase 9 preview is a valid, playable MP4 video with actual source footage. The low bitrate and dark frames are artifacts of the test source material, not rendering failures. The video fully decodes without errors.
