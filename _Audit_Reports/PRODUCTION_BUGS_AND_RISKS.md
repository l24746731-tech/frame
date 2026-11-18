# PRODUCTION BUGS, SYSTEM BOTTLENECK & RISK ANALYSIS
**Document ID:** `FRAME-AUDIT-2026-11-18-03`  
**Severity Classification:** Forensic Diagnostic Log  

---

## 1. Root Cause Breakdown of Active Incidents

### Incident 1: AI Director Server Hard Crash (Port 8484 Offline)
* **Timestamp:** `2026-11-18 00:49:37`
* **Process ID:** `45524` (`0xB1D4`) -> Child of `40980` (`aidirector.exe app --port 8484`)
* **Faulting Binary:** `torch_cpu.dll` (located in `AI_Director\.venv\Lib\site-packages\torch\lib\`)
* **Exception Code:** `0xc0000005` (STATUS_ACCESS_VIOLATION)
* **Mechanics:** AI Director was configured in `config\local.yaml` to run `sentence-transformers: Qwen/Qwen3-VL-Embedding-2B` on `device: cpu`. Under prolonged high-concurrency CPU inference with PyTorch MKL threading on an AMD Ryzen 9 HX, while system RAM and disk cache were squeezed by concurrent processes and low free disk space (112 MB), `torch_cpu.dll` hit an unhandled memory allocation/pointer fault and collapsed without catching the exception.
* **Impact:** Port 8484 stopped responding.

### Incident 2: Runner Timeout (`STOPPED (resume-safe)`)
* **Timestamp:** `2026-11-17 22:56:48`
* **Trigger:** `time.time() - started > timeout_seconds` in `FRAME_STUDIO_10_FILMS_5_SHORTS.py`.
* **Configured Limit:** 14,400 seconds (240 minutes = 4.0 hours).
* **Progress When Interrupted:** 197/230 segments processed.
* **Root Cause:** Due to running on CPU instead of GPU, each segment vision inference took ~260 seconds (4.3 minutes). At 4.3 minutes per item, 230 items require ~16.5 hours! The 4-hour runner ceiling expired before analysis could complete.
* **Design Note:** The exit was clean and state-safe (`production_state.json` and `media_memory.sqlite3` were not corrupted).

### Incident 3: High Failure Rate in Segment Vision Output
* **Observed Errors in Log:**
  * `invalid VisionAnalysis: no JSON object found in model output: None`
  * `invalid VisionAnalysis: no JSON object found in model output: Unterminated string starting at: line 1 column ...`
  * `invalid VisionAnalysis: no JSON object found in model output: Expecting property name enclosed in double quotes`
* **Success / Attempt Ratio:** Out of ~201 segments attempted, only 89 were persisted to `semantic_annotations`.
* **Root Cause in `config\local.yaml`:**
  ```yaml
  max_new_tokens: 768
  temperature: 0.0
  json_mode: false
  think: false
  ```
  1. `json_mode: false` allowed Qwen3-VL 8B to generate free-form text or Markdown formatting before or after the JSON structure.
  2. `max_new_tokens: 768` cut off the JSON payload mid-string whenever the model described scenes with extensive subjects and camera actions.
  3. `temperature: 0.0` caused deterministic repeating loops on certain complex frames, triggering premature token exhaust.

---

## 2. Process Sprawl & Zombie Worker Inventory

Our diagnostic inspection discovered 18 background processes where only 4 are required:

| Service | Target Port | Observed Process State | Root Cause |
| :--- | :--- | :--- | :--- |
| **Ollama** | 11434 | 1 Main App (`37860`), 1 Active Server (`2028`), **2 Zombie Servers (`45704`, `3980`)** | Prior detached PowerShell sessions spawned extra background servers. |
| **ComfyUI** | 8188 | 1 Venv Wrapper (`52076`), **1 Active Server (`57552`)** | Normal Windows venv parent-child architecture. |
| **Studio Server** | 8777 | 1 Venv Wrapper (`55544`), **1 Active Server (`64432`)** | Normal Windows venv parent-child architecture. |
| **Resolve MCP** | stdio | **6 Instances (`22444/8120`, `55980/27336`, `68436/64500`)** | Multiple IDE sessions/terminals opened separate MCP stdio servers without terminating previous instances. |
| **Obscura MCP** | stdio | **4 Instances (`22116/8240`, `42892`, `66952`, `67800`)** | Stale editor sidecar processes. |
| **NEXUS MCP** | stdio | **3 Instances (`39960`, `59572`, `62920`)** | Multiple agent integration bridges. |

**Memory Cost of Redundant Workers:** Approximately **3.2 GB RAM** is locked by inactive stdio child processes.

---

## 3. Storage Depletion Risk (Critical P0)

* During overnight processing, free space on drive `C:` plummeted to **112 MB**.
* Windows systems experience extreme degradation when free disk space falls below 1% (pagefile collapse, SQLite WAL flush failures, temp directory write failures).
* Free space has temporarily recovered to **16.8 GB**, but `RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1` explicitly asserts:
  ```powershell
  if ($free -lt 20) { throw "Only $([math]::Round($free,1)) GiB is free on C:... Keep at least 20 GiB free..." }
  ```
* Launching `RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1` right now will immediately abort at line 14 unless disk space is cleaned to >= 20 GB or the threshold in the launcher is temporarily aligned.
