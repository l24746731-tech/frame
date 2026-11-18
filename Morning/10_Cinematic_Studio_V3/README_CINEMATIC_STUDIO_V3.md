# Cinematic Studio V3 - Morning Director's Cut

Production date: 17 November 2026
Host: HP OMEN / Windows 11 / RTX 5070 Laptop GPU 8 GB
Primary NLE: DaVinci Resolve Studio 19.1.3.7
Additional VFX: Blender 5.2.4 LTS, ComfyUI RIFE 4.26, Video2X 6.4.0, FFmpeg/FFprobe.

## Four finished exports

Landscape:
1. FINAL_V3_01_Between_Clouds_Directors_Cut.mp4 - cinematic travel, 58.50 s, 1920x1080, 24 fps.
2. FINAL_V3_02_Monsoon_Miles_Adventure_Cut.mp4 - adventure, 57.71 s, 1920x1080, 24 fps.

Vertical:
3. FINAL_V3_S01_Cloud_Country_Short.mp4 - cinematic Short, 26.13 s, 1080x1920, 30 fps.
4. FINAL_V3_S02_Monsoon_In_Motion_Short.mp4 - adventure Short, 24.00 s, 1080x1920, 30 fps.

## Production pipeline used

- Curated source shot selection, explicit source in/out points, edit pacing, photo cutaways and crossfades.
- HLG / BT.2020 source clips transformed to Rec.709 with a highlight-preserving Hable tone-map before creative grading.
- Distinct cinematic and adventure looks with contrast/saturation control, split-tone balance, curves, restrained vignette, fine grain/detail treatment.
- Original source audio retained as ambience and mixed with music beds, fades, loudness normalization around -14 LUFS and peak limiting.
- Blender 5.2.4 rendered two animated topographic title sequences, 72 frames each at 1920x1080/24 fps. Blender rendered PNG sequences; FFmpeg encoded them as MP4 assets and they open the related films and Shorts.
- ComfyUI core RIFE 4.26 interpolated a 4-second road shot to a 7.97-second 2x slow-motion insert with 48 kHz stereo audio.
- Vertical edits use a portrait-safe blurred-fill background with a sharp source frame fitted in the center; this avoids destructive center cropping.

## Edit, handoff and QC folders

- 03_Master_Exports contains final masters.
- 02_VFX_Assets contains Blender title MP4s.
- 04_NLE_Interchange contains Resolve FCPXML and Premiere 2020 XMEML packages referencing source media.
- 03_App_Deliverables contains app-specific master copies and interchange files.
- 05_QC contains full-decode results and four sampled review frames per export.
- 06_Reports contains final reports and package hashes.

## Verified quality checks

All four final MP4s have H.264 video, AAC audio, BT.709 tags, and passed full FFmpeg decode. Four sample frames per video were extracted. This is technical validation plus sampled-frame review, not a human real-time playback review of every entire film on a calibrated reference display.

## Current limitations

These edits use curated edit decisions and the FFmpeg Studio Engine. Qwen3-VL's JSON-mode provider issue has a workaround and one real semantic annotation was saved/read back, but the full 230-segment library has not been semantically analysed. The story edits are therefore not claimed as fully autonomous AI-selected.
The RIFE clip is frame interpolation, not generated footage. No Wan-generated B-roll was used. Blender title graphics are actual Blender renders. Video2X RealESRGAN upscaling remains unverified and was not applied.
Resolve has two native master-review projects: one 1920x1080/24fps landscape project and one 1080x1920/30fps Shorts project. Each contains two validated final-master timelines with linked audio, one finished master clip per timeline. A separate attempt to import source-level FCPXML was not satisfactory (Resolve reported only the opener clip), so those FCPXML files are retained as interchange packages, not certified native editable multi-cut timelines. Premiere Pro 2020 receives four XMEML cutlists and separate media copies; no native Premiere PRPROJ is claimed.
Original camera files and the previous Morning V2 masters were not overwritten.
