# CONTROLLED REPAIR AND EXECUTION PLAN (TOMORROW'S ROADMAP)
**File Location:** `C:\davinci ai\_VideoProductionStudio\_Audit_Reports\CONTROLLED_REPAIR_AND_EXECUTION_PLAN.md`  
**Goal:** Deliver the first finished MP4 ("The Long Way Home") followed sequentially by the remaining 4 films and 5 shorts.  

---

## 1. Safety and Invariant Rules
- **DO NOT** restart Ollama, AI Director, or ComfyUI while the current background job is active.
- **DO NOT** modify active production scripts directly; create isolated backups and test repaired copies first.
- **PRESERVE** all 77+ existing semantic annotations in `media_memory.sqlite3`.
- **RESOLVE** the 71 MB drive C: exhaustion before initiating Phase 3 rendering.

---

## 2. Phase 1: Wait for Background Job Completion
- The active AI Director analysis is progressing through the final 24 segments (206/230).
- Check status via:
  ```powershell
  Invoke-RestMethod -Uri "http://127.0.0.1:8484/api/create/status" -Method Get
  ```
- Once `status` transitions from `"running"` to `"done"` (or idle), Phase 1 is complete.

---

## 3. Phase 2: Controlled Repair Procedure

### Step 2.1: Back Up Production Scripts
Create timestamped copies in `_10_Film_Launcher\_backups`:
```powershell
New-Item -ItemType Directory -Path "C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher\_backups" -Force
Copy-Item "C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher\FRAME_STUDIO_10_FILMS_5_SHORTS.py" "C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher\_backups\FRAME_STUDIO_10_FILMS_5_SHORTS.py.bak"
Copy-Item "C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher\START_MORNING_FAST.bat" "C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher\_backups\START_MORNING_FAST.bat.bak"
Copy-Item "C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher\RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1" "C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher\_backups\RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1.bak"
Copy-Item "C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\config\local.yaml" "C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\config\local.yaml.bak"
```

### Step 2.2: Patch Vision Configuration (`AI_Director\config\local.yaml`)
Increase token generation headroom so `<think>` tokens do not exhaust the budget:
```yaml
models:
  vision:
    provider: openai-compatible
    model: qwen3-vl:8b
    base_url: http://127.0.0.1:11434/v1
    device: auto
    extra:
      request_timeout: 900
      max_new_tokens: 2048   # Increased from 768 to accommodate thinking + JSON
      temperature: 0.0
      reasoning_effort: none
      json_mode: false
      think: false
```

### Step 2.3: Patch JSON Extraction (`AI_Director\src\aidirector\ai\providers\_http.py`)
Enhance `extract_json_object()` to strip `<think>...</think>` tags and auto-repair unterminated strings or missing closing braces if a truncated response occurs:
```python
def extract_json_object(text: str) -> dict[str, Any]:
    # Strip <think>...</think> reasoning traces emitted by thinking VLMs
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    
    candidates: list[str] = []
    if cleaned.startswith("{"):
        candidates.append(cleaned)
    candidates.extend(m.group(1) for m in _JSON_BLOCK.finditer(cleaned))
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        candidates.append(cleaned[start : end + 1])
    elif start != -1 and end <= start:
        # Truncated without closing brace - attempt auto-repair by closing strings & braces
        repaired = cleaned[start:].rstrip() + '"}'
        candidates.append(repaired)

    last_error: Exception | None = None
    for candidate in candidates:
        try:
            obj = json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_error = exc
            continue
        if isinstance(obj, dict):
            return obj
    raise ProviderError(f"no JSON object found in model output: {last_error}")
```

### Step 2.4: Patch Launcher Timeout Logic (`FRAME_STUDIO_10_FILMS_5_SHORTS.py`)
Modify `wait_for_ai_job_idle()` so that active jobs are never aborted by total wall-clock time as long as progress is advancing:
```python
def wait_for_ai_job_idle(log_path: Path, *, timeout_seconds: int, stall_seconds: int) -> dict:
    started = time.time()
    last_signature = None
    last_change = time.time()
    last_log = 0.0
    while True:
        status = http_json(AI_DIRECTOR_BASE + "/api/create/status", timeout=15)
        phase = status.get("phase")
        progress = status.get("progress") or {}
        signature = (status.get("status"), phase, progress.get("done"), progress.get("total"), progress.get("item"))
        if signature != last_signature:
            last_signature = signature
            last_change = time.time()
            # RESET wall-clock timer on progress to allow long-running batch jobs
            started = time.time()
            if time.time() - last_log > 8:
                log_line(log_path, f"AI Director job: status={status.get('status')} phase={phase} progress={progress}")
                last_log = time.time()
        if status.get("status") != "running":
            return status
        # Only enforce timeout if stall occurs or timeout_seconds > 0 and stalled
        if time.time() - last_change > stall_seconds:
            raise TimeoutError(f"AI Director progress stalled for {stall_seconds}s; current status: {status}")
        if timeout_seconds > 0 and (time.time() - started > timeout_seconds):
            raise TimeoutError(f"AI Director job exceeded {timeout_seconds}s between progress steps; status: {status}")
        time.sleep(10)
```

---

## 4. Phase 3: Deliver First Master Video ("The Long Way Home")

1. **Verify AI Director Ready:**
   Ensure `http://127.0.0.1:8484/api/create/status` reports `"idle"` or `"done"`.
2. **Launch Fast Morning Production with Resume:**
   ```powershell
   & "C:\davinci ai\_VideoProductionStudio\_10_Film_Launcher\RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1" -Resume -SkipComfy -SkipResolve -TimeoutMinutes 0 -StallMinutes 45
   ```
3. **Execution Steps Monitored:**
   - Plan Generation: Calls `/api/create` for Film 1 (`the-long-way-home`, 90s, `cinematic_travel`).
   - Plan Export: Downloads plan JSON, EDL, and FCPXML into `01_Plans_and_Interchange`.
   - Preview Render: Downloads preview MP4 into `02_AI_Director_Previews`.
   - Final Master: Assembles final master with title/audio into `04_Final_Masters\the-long-way-home_master.mp4`.
4. **Validation:**
   - Execute `ffprobe` to verify video/audio streams, duration, and encoding bitrate.
   - Run video QC check.

---

## 5. Phase 4: Sequential Delivery of Remaining Films and Shorts
Once Film 1 is validated and delivered:
1. Film 2: `golden-hour-odyssey` (120s, `cinematic_travel`)
2. Film 3: `pulse-of-the-city` (60s, `adventure_fast`)
3. Film 4: `whispers-of-stone` (90s, `documentary`)
4. Film 5: `monsoon-memories` (75s, `nostalgic_memory`)
5. Five Vertical Shorts (9:16 reframes and cutdowns).

Checkpoints are saved after every film into `production_state.json`. Any interruption can be cleanly resumed without re-analyzing or re-rendering completed films.
