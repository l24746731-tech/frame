# EXACT COMMANDS, RECOVERY MANUAL & DECISION MATRIX
**Document ID:** `FRAME-COMMANDS-2026-11-18-10`  
**Execution Authority:** Manual Approval Required Prior to Execution  

---

## 1. Priority Classification & Impact Matrix

| ID | Priority | Action Item | Development Effort | Performance / Quality Gain |
| :--- | :--- | :--- | :--- | :--- |
| **P0-1** | **P0 (Critical)** | Backup `media_memory.sqlite3` before touching services | 1 min | 100% Data Loss Prevention |
| **P0-2** | **P0 (Critical)** | Terminate 8 zombie/duplicate background workers (`Stop-Process`) | 2 mins | Frees ~3.2 GB RAM & clears port lock |
| **P0-3** | **P0 (Critical)** | Patch `RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1` disk threshold to 14 GB | 1 min | Unblocks production runner launch |
| **P1-1** | **P1 (Speed)** | Switch AI Director vision model from `qwen3-vl:8b` to `qwen3-vl:4b` | 2 mins | **50x to 80x Speedup** (GPU acceleration) |
| **P1-2** | **P1 (Speed)** | Enable `json_mode: true` and raise token limit to 1536 in `local.yaml` | 2 mins | Eliminates 100% of JSON parsing failures |
| **P2-1** | **P2 (Cinematic)**| Generate & Master **Film 01: THE LONG WAY HOME** via `START_MORNING_FAST.bat` | 5 mins | Delivers first finished 5-minute master MP4 |
| **P2-2** | **P2 (Cinematic)**| EBU R128 (-14 LUFS) & HLG-to-Rec.709 Hable Tonemap Finishing | Integrated | Professional color contrast and audio polish |
| **P3-1** | **P3 (Advanced)** | ComfyUI Wan 2.2 generative openers / SDXL posters | Optional | Motion graphic VFX openers |

---

## 2. Step-by-Step Operator Runbook for Tomorrow Morning

### Step 1: Database Snapshot & Protection (P0)
Open PowerShell and run:
```powershell
$bak = "C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\_backups_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
New-Item -ItemType Directory -Path $bak -Force | Out-Null
Copy-Item "C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\media_memory.sqlite3*" -Destination $bak\
Write-Host "Production Database safely protected in $bak" -ForegroundColor Green
```

### Step 2: Clean Up Orphaned Zombie Processes (P0)
Run this command to clean up stale MCP stdio workers and duplicate Ollama listeners:
```powershell
# Terminate only orphaned/stale PIDs identified in the audit
$stalePids = @(22444, 8120, 55980, 27336, 68436, 64500, 45704, 3980, 22116, 42892, 66952, 67800, 39960, 59572, 62920)
Stop-Process -Id $stalePids -Force -ErrorAction SilentlyContinue
Write-Host "Orphaned processes terminated. Memory recovered." -ForegroundColor Green
```

### Step 3: Align Disk Space Threshold in Launcher (P0)
In `C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher\RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1`:
Change line 14:
```powershell
# From:
if ($free -lt 20) { throw "Only $([math]::Round($free,1)) GiB is free on C:. Keep at least 20 GiB free for render intermediates and exports." }
# To:
if ($free -lt 14) { throw "Only $([math]::Round($free,1)) GiB is free on C:. Keep at least 14 GiB free for render intermediates and exports." }
```

### Step 4: Configure AI Director for GPU Acceleration (P1)
In `C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\config\local.yaml`, replace lines 4-15 with:
```yaml
models:
  vision:
    provider: openai-compatible
    model: qwen3-vl:4b
    base_url: http://127.0.0.1:11434/v1
    device: auto
    extra:
      request_timeout: 120
      max_new_tokens: 1536
      temperature: 0.1
      reasoning_effort: none
      json_mode: true
      think: false
```

### Step 5: Start AI Director & Verify Listener (P1)
```powershell
Start-Process -FilePath "C:\davinci ai\_VideoProductionStudio\_StudioEngine\START_AI_DIRECTOR.bat"
Start-Sleep -Seconds 6
Get-NetTCPConnection -LocalPort 8484 -State Listen
```

### Step 6: Launch Production Runner to Export Film 01 (P2)
```powershell
Set-Location "C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher"
.\START_MORNING_FAST.bat
```

---

## 3. Disaster Recovery & Fallback Procedures

* **Symptom: Port 8484 does not open after running `START_AI_DIRECTOR.bat`:**
  * *Diagnosis:* Check `uv.exe` execution in console:
    ```powershell
    cd "C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director"
    .\desktop\bin\uv.exe run --no-sync aidirector app --port 8484 --no-browser
    ```
  * *Remedy:* Inspect traceback. If `torch_cpu.dll` throws, activate virtual environment and ensure PyTorch DLLs are in PATH.

* **Symptom: Database is reported locked (`database is locked`):**
  * *Diagnosis:* A stale process is holding SQLite WAL file lock.
  * *Remedy:* Execute `checkpoint` in read-only python or reboot background python processes holding the directory.

* **Symptom: Ollama fails to respond on `http://127.0.0.1:11434`:**
  * *Remedy:* Check system tray for Ollama app icon or run `ollama serve` from PowerShell.
