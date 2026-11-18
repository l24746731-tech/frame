# Morning Studio — Production & QC Report

Production date: 17 November 2026  
Workspace: C:\davinci ai\_VideoProductionStudio\Morning  
Primary output: 09_Exports\FFmpeg_StudioEngine

## Executive result

- 20 finished MP4 masters: 8 long-form films and 12 vertical Shorts.
- Total runtime: 18.23 minutes.
- Total MP4 size: 1.11 GB (decimal).
- Automated file QC: 20/20 full decodes passed; 20/20 have audio streams; 0 QC-flagged files.
- Photo outputs: 195 graded aspect-ratio/style variants plus 6 square alternates.
- DaVinci Resolve: two native DRP projects, 20 timelines created and readback-verified.
- Premiere Pro: 20 XMEML interchange packages generated and XML-validated; no new native PRPROJ could be verified.

## Video deliverables

| # | Deliverable | Runtime | Frame rate | Resolution |
|---:|---|---:|---:|---:|
| 1 | 01_The_Way_to_the_Clouds.mp4 | 66.0s | 18648/793 | 1920x1080 |
| 2 | 02_Shillong_After_Dark.mp4 | 90.1s | 24/1 | 1920x1080 |
| 3 | 03_Monsoon_Miles.mp4 | 69.2s | 24/1 | 1920x1080 |
| 4 | 04_People_Places_Memories.mp4 | 117.2s | 24/1 | 1920x1080 |
| 5 | 05_The_Quieter_Side.mp4 | 112.0s | 32028/1345 | 1920x1080 |
| 6 | L06_Luxury_The_Quiet_Luxury.mp4 | 112.0s | 32028/1345 | 1920x1080 |
| 7 | L07_Documentary_Road_Journal.mp4 | 69.2s | 24/1 | 1920x1080 |
| 8 | L08_Nostalgic_The_Days_We_Carry.mp4 | 117.2s | 24/1 | 1920x1080 |
| 9 | S01_Meghalaya_in_Motion.mp4 | 27.5s | 30/1 | 1080x1920 |
| 10 | S02_Shillong_After_Dark.mp4 | 26.3s | 30/1 | 1080x1920 |
| 11 | S03_The_Road_to_the_Hills.mp4 | 25.9s | 30/1 | 1080x1920 |
| 12 | S04_Golden_Hour.mp4 | 30.4s | 30/1 | 1080x1920 |
| 13 | S05_Friends_on_the_Road.mp4 | 26.9s | 30/1 | 1080x1920 |
| 14 | S06_Guwahati_City_Pulse.mp4 | 28.6s | 30/1 | 1080x1920 |
| 15 | S07_Monsoon_Mood.mp4 | 30.0s | 30/1 | 1080x1920 |
| 16 | S08_Culture_in_Colour.mp4 | 26.9s | 30/1 | 1080x1920 |
| 17 | S09_River_Reset.mp4 | 28.5s | 30/1 | 1080x1920 |
| 18 | S10_The_Journey_Home.mp4 | 30.9s | 30/1 | 1080x1920 |
| 19 | S11_Memories_in_Monochrome.mp4 | 29.5s | 30/1 | 1080x1920 |
| 20 | S12_The_Trip_in_Frames.mp4 | 29.0s | 30/1 | 1080x1920 |

Long-form treatments: cinematic travel, night/city, adventure, people-and-memories, scenic, luxury, documentary and nostalgic.
Shorts: 12 distinct 9:16 edits with adventure, scenic, social, nostalgic, monochrome and travel treatments.

## Photo deliverables

- 195 style/aspect-ratio variants and 6 square alternates.
- Output folders: 06_Photo_Stills\Graded_16x9, Graded_9x16, Graded_1x1.
- These are graded still variants derived from the photo analysis stills; they are not claimed as AI object removal, portrait retouch or generative fill.

## DaVinci Resolve Studio 19

| Project | Timeline canvas | Timelines | Verified |
|---|---:|---:|---:|
| _mcp_morning_v2_longform_20261117 | 1920x1080 @ 24 fps | 8 | 8 |
| _mcp_morning_v2_shorts_20261117 | 1080x1920 @ 30 fps | 12 | 12 |

Project files are in 02_Resolve_Project\Morning_V2_Native. Each sequence contains its finished master on V1 and its embedded audio on A1. Timeline item counts were read back successfully. The MP4s themselves were authored by the FFmpeg Studio Engine; Resolve projects are native review/finishing containers, not source-footage multi-cut edits, and Resolve did not render these masters.

## Adobe Premiere Pro 2020

- Premiere Pro 2020 was launched with a safe copy of the existing working project.
- The installed Premiere MCP server is present and its bridge telemetry reported healthy/idle, but project operations (open_project, get_project_info, list_sequences) returned Unknown error exception.
- Twenty Final Cut Pro 7 XML interchange files were generated and parsed successfully. Import folder: 03_Premiere_Project\Interchange_XMEML_Legacy\Morning_V2.
- Media is staged in 09_Exports\Adobe_Premiere_Pro_2020\Import_Ready.
- No new native Premiere PRPROJ containing the 20 V2 sequences is claimed. The previous PRPROJ working copy and rollback copy remain preserved in 03_Premiere_Project\Native_PRPROJ.

## Automated QC performed

- FFprobe stream/format inspection for every MP4.
- Full FFmpeg decode to null for every MP4.
- Sustained black detection: blackdetect=d=2:pix_th=0.10.
- Sustained silence detection: silencedetect=noise=-50dB:d=2.
- Four sampled frames per video extracted into the contact sheet for visual review.
- XML well-formedness validation for Premiere interchange files.
- Resolve timeline video/audio track readback verification.

QC limitation: this is automated technical validation plus contact-sheet inspection, not a human real-time playback review of every complete film. Music licensing and usage rights have not been verified.

## Open-source / local tools installed

- ComfyUI and ComfyUI-VideoHelperSuite are installed; video loading, frame extraction and video combining nodes are registered.
- ComfyUI NVIDIA VFX Nodes are installed (Apache-2.0 code) and registered. The first frame-generation test reached the node but failed with NvVFX_CreateEffect failed: Error loading the dynamic library (code -11). The NVIDIA VFX SDK core runtime (NVVideoEffects.dll) is absent from the machine. NVIDIA distributes the SDK core/features through NGC and requires an NGC account/API key, so that proprietary runtime was not downloaded or bypassed.
- MakeMyClip editor CLI doctor passed Node.js, FFmpeg, drawtext, vidstab, workspace, font and Whisper checks. The MCP config was updated to point to the Morning workspace.
- Whisper.cpp binary and base model are present.
- Wan 2.2 TI2V 5B model files are present locally (about 17.8 GB combined); a generative clip was not run for this batch.

## Critical limitations / not yet completed

1. The AI Director analysis database contained 142 assets, 230 segments, 690 representative frames, 58 transcripts and 119 embeddings, but 0 semantic annotations. The vision phase failed JSON parsing. The raw Qwen3-VL 8B test was slow on CPU, so semantic vision was not used as a reliable per-shot director for these edits.
2. The video edit plans were built from the existing curated segment plans and deterministic render script; they are not a new fully AI-selected, semantic story edit.
3. The Resolve projects contain finished MP4s as single-clip sequences; they do not contain the original footage as a fully editable multi-shot timeline with individual source cuts, grading nodes, Fusion VFX, Fairlight mixes or subtitle tracks.
4. The Premiere bridge could not verify project operations; only XML import packages and media staging are provided.
5. NVIDIA VFX frame generation did not complete because the SDK runtime DLL is missing. No AI-generated B-roll or RTX interpolation is included in the masters.
6. The source originals were not overwritten. However, a pre-run SHA-256 baseline was not captured, so this report does not claim cryptographic proof of source immutability.

## Main folders

- 09_Exports\FFmpeg_StudioEngine\Longform_16x9 — 8 long-form MP4 masters.
- 09_Exports\FFmpeg_StudioEngine\Shorts_9x16 — 12 Shorts MP4 masters.
- 09_Exports\DaVinci_Resolve_Studio19\Final_Masters — app-specific handoff media (hardlinks to the masters).
- 09_Exports\Adobe_Premiere_Pro_2020\Import_Ready — app-specific handoff media (hardlinks to the masters).
- 06_Photo_Stills — 201 graded still outputs.
- 02_Resolve_Project\Morning_V2_Native — two Resolve DRP projects.
- 03_Premiere_Project\Interchange_XMEML_Legacy\Morning_V2 — 20 Premiere XML imports.
- 11_Comparison_and_Review\video_contact_sheet_4frames.jpg — four sampled frames from each video.
- 12_Reports — QC data, manifests, tool audits and project verification logs.

## Official tool references

- NVIDIA VFX Nodes for ComfyUI: https://github.com/Comfy-Org/ComfyUI_Nvidia_VFX_Nodes
- ComfyUI VideoHelperSuite: https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite
- NVIDIA VFX SDK installation requirements: https://docs.nvidia.com/maxine/vfx/latest/WindowsVFXSDK/InstalltheVFXSDK.html

---

Status: the Morning V2 media deliverable set and Resolve handoff projects are built and technically checked. The complete AI-directed, native multi-cut finishing pipeline across both Resolve and Premiere is not complete; the blockers above are recorded rather than presented as finished work.

## VFX repair addendum — 17 November 2026

- **ComfyUI RIFE 4.26:** installed with verified SHA-256; 2x slow-motion sample produced with audio slowed to match and full-decode verified.
- **Video2X 6.4.0:** installed; NVIDIA RTX 5070 detected via Vulkan; RIFE v4.26 2x sample passed FFprobe and full FFmpeg decode. The executable exits with 0xC0000005 after output writing; wrapper validation guards delivery. RealESRGAN test failed and remains disabled.
- **Blender 5.2.4 LTS:** installed; ZIP checksum verified; headless startup confirms Cycles, compositor, FFmpeg and tracking support.
- **MCP for Blender 2.3.0:** MIT package installed in isolated venv; protocol-v16 add-on installed; localhost socket handshake verified. CoWork config registers blender-vfx with safe mode enabled; reload CoWork OS to load the new server. The final stdio tools/list smoke result is recorded separately.
- **Blender VFX rendering:** no finished production composite has yet been approved. Blender is an additional compositor/tracker/VSE tool, not a replacement for Resolve.
- See VFX_Repair_and_Free_Alternatives_Addendum.md for installation, verification and remaining blockers.
