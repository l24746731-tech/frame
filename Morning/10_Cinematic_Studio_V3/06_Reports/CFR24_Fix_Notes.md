# CFR24 master correction

Date: 2026-11-17T08:28:59+05:30

The first landscape master was initially nominally tagged 24 fps, but its measured average frame rate was 2762/117 (about 23.607 fps). It was normalized to constant 24 fps.

- Master: FINAL_V3_01_Between_Clouds_Directors_Cut.mp4
- Output: H.264, 1920x1080, 24/1 nominal and average frame rate, 1,404 frames, 58.500 seconds.
- Method: FFmpeg fps=24, libx264 CRF 17, AAC audio stream copied, BT.709 tags retained.
- Full audio/video decode: PASS.
- Original pre-correction master preserved at 06_Reports/CFR24_Original_Backup/FINAL_V3_01_Between_Clouds_Directors_Cut_PreCFR24.mp4.
- Resolve/Premiere import-ready copies synchronized: 2.

This update changes only this final master and its packaged copies. It does not alter camera-source media or the other three final exports.
