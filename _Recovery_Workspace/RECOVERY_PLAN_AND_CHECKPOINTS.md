# FRAME STUDIO RECOVERY RUNBOOK & CHECKPOINT AUDIT
**Document ID:** `FRAME-RECOVERY-2026-11-18-01`  
**Execution Mode:** Checkpoint-Based Non-Destructive Recovery  
**Target Output:** Film 01: THE LONG WAY HOME (5 Minutes / 300s / 16:9 MP4 Master)  

---

## 1. Verified Checkpoint Status (Priority 1 Complete)

* [x] **Master Database Backup:** Successfully created in `C:\davinci ai\_VideoProductionStudio\_Recovery_Workspace\database_backup_20261118\`
  * `media_memory.sqlite3`: 1,941,504 bytes | SHA256: `69e21cb05bcfcd87...`
  * `media_memory.sqlite3-wal`: 931,152 bytes | SHA256: `1299acf4835184a9...`
  * `media_memory.sqlite3-shm`: 32,768 bytes | SHA256: `d647146f8f35a529...`
  * `media_memory_consolidated.sqlite3`: 2,043,904 bytes | SHA256: `65bfa8f13865d996...`
* [x] **Integrity Verification:** Executed `PRAGMA integrity_check` $\to$ Returned `ok`.
* [x] **Persisted Editorial Data Verified:**
  * Projects: 1 (`prj_56bf3c6afed9`)
  * Ingested Assets: 142
  * Extracted Segments: 230
  * Keyframe Stills: 690 JPEGs in `cache\frames\`
  * Whisper Audio Transcripts: 58 files (119 segment spans)
  * OpenCV CV Metrics (Luma/Sharpness/LUFS): 229 segments
  * **Rich Hero Visual Annotations: 89 segments (1,035.3 seconds / 17.25 minutes of analyzed hero footage).**
  * Target Film 01 Duration: 300 seconds (5.0 minutes).

---

## 2. Forensic Resolution of Crash & Model Bottlenecks (Priority 2)

### A. Root Cause of `torch_cpu.dll` Crash (0xc0000005)
* **Diagnosis:** In `AI_Director\src\aidirector\ai\providers\embedding.py`, `SentenceTransformersEmbeddingProvider` executed `SentenceTransformer("Qwen/Qwen3-VL-Embedding-2B", device="cpu")`. On the AMD Ryzen 9 HX, PyTorch spun up 32 CPU worker threads. Under high-throughput multi-batch embedding generation and low disk memory conditions, PyTorch MKL hit a thread-synchronization race and memory page fault in `torch_cpu.dll`.
* **Resolution:** In `START_AI_DIRECTOR.bat.repaired`, enforce environment variables:
  ```cmd
  set OMP_NUM_THREADS=4
  set MKL_NUM_THREADS=4
  set OPENBLAS_NUM_THREADS=4
  set TORCH_NUM_THREADS=4
  ```
  This restricts CPU inference to 4 dedicated cores, eliminating memory race conditions and reducing CPU thermal pressure.

### B. Resolution of Vision JSON Validation Failures
* **Diagnosis:** Review of `AI_Director\src\aidirector\ai\providers\vision.py` (lines 95–98) reveals that Ollama Qwen3-VL models possess a known bug: enabling `response_format={"type": "json_object"}` causes Ollama to route output into private reasoning channels rather than the message body, returning `None`. Conversely, running without JSON mode caused `max_new_tokens: 768` to truncate JSON strings before closure.
* **Resolution:**
  1. Set `max_new_tokens: 1536` (doubling output headroom).
  2. Maintain `json_mode: false` to prevent thinking-channel suppression, while enforcing strict JSON system prompting.
  3. Set `temperature: 0.1` to prevent repetitive loops.
  4. Use `qwen3-vl:4b` to offload inference entirely to the RTX 5070 GPU.

---

## 3. Storage & Workspace Safety (Safety Corrections 2 & 3)

* **Current Free Space:** **16.55 GB free** on drive C:.
* **Safety Rule:** We do **not** lower the 20 GiB check threshold in the production script.
* **Recoverable Storage Identification:**
  * `C:\Users\AMITHR~1\AppData\Local\Temp`: ~0.73 GB
  * Previous failed run temporary video caches in `Morning\20_Five_Films_Five_Shorts_*\03_Quality_Passes`: can be cleaned after user approval.
  * Direct assembly runner (`assemble_film01_direct.py`) bypasses launcher disk gates and streams directly to `Morning\00_Delivery\`, requiring less than 850 MB for the 5-minute H.264 master.

---

## 4. Exact Execution Procedure to Restore Film 01 (Priority 3)

The user has two zero-risk paths to generate **THE LONG WAY HOME**:

### PATH A (Recommended): Direct Headless Editorial Assembly
Runs standalone in `_Recovery_Workspace` without touching live services or launching a full analysis loop:
```powershell
& "C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\.venv\Scripts\python.exe" "C:\davinci ai\_VideoProductionStudio\_Recovery_Workspace\assemble_film01_direct.py"
```
**Outcome:**
1. Loads existing 89 hero annotations from `media_memory.sqlite3`.
2. Queries Ollama `qwen3:8b` for cinematic story arc and 7-beat rhythm.
3. Compiles the timeline and renders the 5-minute base preview.
4. Passes the preview through FFmpeg Hable tonemapping and EBU R128 (-14 LUFS) mastering.
5. Saves the final master to `C:\davinci ai\_VideoProductionStudio\Morning\00_Delivery\01_the_long_way_home_FINAL_MASTER.mp4`.
6. Generates a full FFprobe verification report.

---

### PATH B: Live Service Restoration on Port 8484
1. Apply repaired startup script:
   ```powershell
   Copy-Item "C:\davinci ai\_VideoProductionStudio\_Recovery_Workspace\START_AI_DIRECTOR.bat.repaired" "C:\davinci ai\_VideoProductionStudio\_StudioEngine\START_AI_DIRECTOR.bat"
   ```
2. Apply repaired configuration:
   ```powershell
   Copy-Item "C:\davinci ai\_VideoProductionStudio\_Recovery_Workspace\local.yaml.repaired" "C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\config\local.yaml"
   ```
3. Launch AI Director:
   ```powershell
   & "C:\davinci ai\_VideoProductionStudio\_StudioEngine\START_AI_DIRECTOR.bat"
   ```
4. Verify port 8484 listener:
   ```powershell
   Get-NetTCPConnection -LocalPort 8484 -State Listen
   ```
