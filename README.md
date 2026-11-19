# FRAME STUDIO — Autonomous Cinematic Production Engine

An autonomous, local-first cinematic video production system orchestrated by the central **AI Director**.

Designed for Windows 11 with the AMD Ryzen 9 8940HX and NVIDIA GeForce RTX 5070 Laptop GPU (8 GB VRAM).

---

## 1. Quick Start

### Start AI Director & Production Dashboard:
Double-click:
```cmd
C:\davinci ai\_VideoProductionStudio\_StudioEngine\START_AI_DIRECTOR.bat
```
Or run from PowerShell:
```powershell
& "C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\desktop\bin\uv.exe" run --directory "C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director" --no-sync aidirector app --port 8484 --no-browser
```

### Access Points:
* **Interactive Production Dashboard:** [http://127.0.0.1:8484/studio](http://127.0.0.1:8484/studio)
* **Classic AI Director Story Editor:** [http://127.0.0.1:8484/](http://127.0.0.1:8484/)
* **OpenAPI REST Documentation:** [http://127.0.0.1:8484/api/docs](http://127.0.0.1:8484/api/docs)
* **ComfyUI Console:** [http://127.0.0.1:8188/](http://127.0.0.1:8188/)

---

## 2. Start ComfyUI Background Service (When not running):
```cmd
C:\davinci ai\_VideoProductionStudio\_StudioEngine\START_COMFYUI.bat
```
Or run from PowerShell:
```powershell
& "C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\.venv\Scripts\python.exe" "C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\main.py" --listen 127.0.0.1 --port 8188 --lowvram --preview-method auto
```

---

## 3. Run Autonomous Production Acceptance Test:
To execute a complete autonomous video production run from creative brief to final 1080p master:
```powershell
& "C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\.venv\Scripts\python.exe" "C:\davinci ai\_VideoProductionStudio\_StudioEngine\run_acceptance_test.py"
```

---

## 4. Run PyTest Test Suite:
To execute the 208-test automated regression suite:
```powershell
& "C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\desktop\bin\uv.exe" run --directory "C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director" --no-sync pytest "C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\tests"
```

---

## 5. Master Deliverables Directory:
* **Master MP4 Exports:** `C:\davinci ai\_VideoProductionStudio\Morning\00_Delivery\`
* **Animatics & Review Previews:** `C:\davinci ai\_VideoProductionStudio\Morning\10_QC_and_Playback\`
* **DaVinci Resolve Interchange (FCPXML/EDL):** `C:\davinci ai\_VideoProductionStudio\Morning\02_Resolve_Project\`
* **Blender 3D Renders:** `C:\davinci ai\_VideoProductionStudio\Morning\05_VFX_and_Generative\Blender_Renders\`
* **AI Generated Stills:** `C:\davinci ai\_VideoProductionStudio\Morning\06_Photo_Stills\Generated\`
* **Quality Control Reports:** `C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\`

---

## 6. Comprehensive Documentation:
Located in `C:\davinci ai\_VideoProductionStudio\docs\`:
1. `FRAME_STUDIO_FINAL_IMPLEMENTATION_REPORT.md` — Full forensic audit, architecture, and handover.
2. `FRAME_STUDIO_FINAL_ARCHITECTURE.md` — Detailed component architecture, data flow, and Mermaid diagrams.
3. `FRAME_STUDIO_FILE_CHANGELOG.md` — Granular file-by-file record of changes and additions.
4. `FRAME_STUDIO_TEST_RESULTS.md` — 209-test verification results and evidence.
5. `FRAME_STUDIO_INTEGRATION_STATUS.md` — Status and evidence for Blender, ComfyUI, FFmpeg, Resolve, Ollama.
6. `FRAME_STUDIO_NEXT_STEPS.md` — Platform limitations and recommended next engineering milestones.
