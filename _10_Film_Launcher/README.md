# FRAME Studio — 5 Feature Films + 5 Vertical Shorts

This bundle contains a Windows-local production orchestrator for the existing FRAME Studio installation. It is **not** a set of already-rendered videos. The laptop automation quota was reached before the 10-film production could be launched from this session; this runner is prepared for execution on the Windows workstation where AI Director, ComfyUI, Ollama, the quality pipeline and DaVinci Resolve are installed.

## Production brief

The runner reads the existing AI Director source project at:

`C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\source_media`

The inspected library contained 58 videos (about 44.3 minutes of source footage) and 84 photos. It creates ten distinct edit plans rather than ten identical montages:

| # | Film / short | Runtime target | Edit profile | Output |
|---:|---|---:|---|---|
| 1 | THE LONG WAY HOME | 5:00 | Cinematic travel | 1920×1080 |
| 2 | MONSOON MILES | 4:30 | Adventure fast | 1920×1080 |
| 3 | BETWEEN THE MOMENTS | 5:00 | Documentary | 1920×1080 |
| 4 | INTO THE GREEN | 4:00 | Nature escape | 1920×1080 |
| 5 | POSTCARDS TO MYSELF | 4:00 | Nostalgic memory | 1920×1080 |
| 6 | ONE MORE TURN | 0:35 | Social vertical | 1080×1920 |
| 7 | THE QUIET SIDE | 0:35 | Social vertical | 1080×1920 |
| 8 | RAIN ON THE ROAD | 0:35 | Social vertical | 1080×1920 |
| 9 | SMALL MOMENTS, BIG WORLD | 0:35 | Social vertical | 1080×1920 |
| 10 | THE WAY IT FELT | 0:35 | Social vertical | 1080×1920 |

The same real source footage can be reused across different story cuts. The prompts require visual continuity, distinct shot scales, purposeful pacing, a clear beginning/development/payoff/ending, and no invented locations, people, conversations or events.

## What the runner does

1. Checks AI Director, ComfyUI, Ollama, the existing source directory, FFmpeg/FFprobe and the installed quality pipeline.
2. Waits for the in-progress AI Director visual reanalysis to finish before creating new plans. The last inspected status was 1 of 230 segments in the local vision phase; it was not yet complete.
3. Creates five 4–5 minute long-form plans and five 35-second short-form plans in AI Director, reusing the existing local scene index.
4. Saves each plan JSON, preview and available FCPXML, OTIO, EDL and SRT interchange files.
5. Runs the existing footage-quality pipeline on each preview: HDR/HLG tone mapping to Rec.709, conservative denoise, restrained grade, audio normalisation, and aspect conversion. Landscape masters are 16:9; shorts are converted to 9:16 with YuNet face-centre guidance where a face is detected.
6. Uses Wan 2.2 TI2V-5B for one short **abstract AI-generated motion-graphics insert**. It is explicitly labelled in the opener and is not represented as real travel footage. Five SDXL images are produced as poster/key-art concepts only, never inserted as factual footage.
7. Adds the existing Blender CGI ident and editorial title treatment to the long-form films, with title overlays for shorts.
8. Performs FFprobe checks, full decode, resolution/frame-rate checks, and diagnostic black/silence/peak scans. Black and silence intervals are reported for context; they are not automatically treated as defects.
9. Uses the installed DaVinci Resolve MCP connection to create new, isolated Resolve projects: an original-media/FCPXML source-edit project plus separate landscape and vertical delivery-master projects. Each completed master is placed on its own timeline. Existing Resolve projects are not deleted or overwritten.
10. Packages plans, masters, generated assets, Resolve integration records, QC results and checksums.

## Important quality / integration boundaries

- The first automated output is based on AI Director preview renders. The report records each preview's actual input resolution. Scaling a low-resolution preview to 1080p does not recover camera detail; use the imported source-edit timelines in Resolve for higher-grade finishing if an AI Director preview is below source resolution.
- The ComfyUI Wan workflow follows the official Wan 2.2 5B TI2V node structure. It renders a small, short abstract title atmosphere as a capability test and opening graphic, not five fully generated narrative sequences. Wan 2.2 workflow reference: <https://github.com/Comfy-Org/workflow_templates/blob/main/templates/video_wan2_2_5B_ti2v.json>.
- SDXL poster generation is gated by the official model file's approximate 6.94 GB size and SHA-256 (`31e35c80fc4829d14f90153f4c74cd59c90b779f6afe05a74cd6120b893f7e5b`). If the file is still partial at launch, the runner checks for an existing curl download, waits for it rather than starting a second writer, or resumes the same file with HTTP Range; it then validates the exact SHA-256 before loading. An incomplete or hash-mismatched file is never loaded. Model file reference: <https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/blob/main/sd_xl_base_1.0.safetensors>.
- Resolve FCPXML interchange is only partially supported in the installed MCP's own published test notes. The runner performs guarded import and runs a missing-media probe, but those imported source timelines still require inspection. Final master timelines are imported separately, so a flattened delivery copy remains available even if source-interchange relinking needs repair.
- **Fusion graph mutations are deliberately not automated in this run.** The available Fusion kernel's live validation was performed on a newer Resolve build than the user's Resolve 19.1.3.7. Creating an unverified graph and claiming it rendered correctly would risk blank or broken output. The Blender CGI ident and FFmpeg graphics are integrated; native Fusion effects remain a separate, live-probed finishing stage.
- AI take selection and edit quality are not fully autonomous. The plans are AI-assisted and source-grounded; playback review on a calibrated display and headphones is still required.
- The runner reads original sources and writes only to a new output folder. Existing V3 masters, the prior 860 MiB V3 archive, and existing Resolve projects are left intact.

## How to run on the Windows production laptop

1. Extract this bundle anywhere on the same Windows computer that hosts FRAME Studio.
2. Run `CHECK_PREREQUISITES.ps1` to inspect services, model files, free space and Resolve MCP prerequisites. An active AI Director analysis is shown as `WAIT`; the fast runner waits for it automatically.
3. Make sure FRAME Studio's local services are running: AI Director (`127.0.0.1:8484`), ComfyUI (`127.0.0.1:8188`) and Ollama (`127.0.0.1:11434`). DaVinci Resolve Studio should be open and its MCP connection working.
4. Double-click `START_FRAME_STUDIO_10_FILMS.bat`, or run PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1
```

The launcher runs the script with the installed Resolve MCP Python environment so the `mcp` client dependency is available. The runner launches the installed Resolve MCP server itself; it does not rewrite CoWork's MCP registration/configuration.

Useful options:

```powershell
powershell -ExecutionPolicy Bypass -File .\RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1 -Resume
powershell -ExecutionPolicy Bypass -File .\RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1 -SkipComfy
powershell -ExecutionPolicy Bypass -File .\RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1 -SkipResolve
```

`-Resume` reuses the newest run folder's `production_state.json`, saved plans, previews and completed masters. It does not start a new project unless the saved Resolve project was never completed; interrupted Resolve project creation uses a new retry-suffixed project name rather than overwriting an existing project.

For quickest first MP4 delivery, run `START_MORNING_FAST.bat` or add `-SkipComfy -SkipResolve` to the PowerShell launcher. In this mode, each film is finalised immediately after its own AI Director preview is ready, so the first master is written before the remaining nine plans are created. Optional Wan/SDXL assets and Resolve project import are skipped; standalone MP4 files and QC are still produced.

## Output folder

The runner creates:

`C:\davinci ai\_VideoProductionStudio\Morning\20_Five_Films_Five_Shorts_<timestamp>\`

Main folders:

- `01_Plans_and_Interchange` — plan JSON and FCPXML/OTIO/EDL/SRT exports.
- `02_AI_Director_Previews` — first assemblies.
- `03_Quality_Passes` — intermediate technical finishing.
- `04_Final_Masters\Longform_16x9` — five feature masters.
- `04_Final_Masters\Shorts_9x16` — five vertical masters.
- `05_AI_Generated` — Wan motion graphics and SDXL poster art, when validated.
- `06_Resolve_Handoff` — Resolve project integration records.
- `07_Reports` — final production report, checksums and contact sheet.
- `08_Logs` — full logs and progress traces.

The run is resumable and writes state after each successful plan/master/project. If a render or service fails, inspect `08_Logs\production_run.log` and rerun with `-Resume`.

## Local test status

The runner's Python syntax and static configuration tests are validated in this package. It has **not** been executed against the live laptop services in this session because the monthly Remote Desktop Commander execution allowance was exhausted before the ten-film run could be launched. This package therefore does not contain or claim to contain the ten finished films.
