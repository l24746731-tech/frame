# ROOT CAUSE INVESTIGATION: PROBLEM 2 (FOUR-HOUR PRODUCTION TIMEOUT)
**File Location:** `C:\davinci ai\_VideoProductionStudio\_Audit_Reports\PROBLEM_2_FOUR_HOUR_TIMEOUT.md`  
**Related Components:**  
- `_10_Film_Launcher\START_MORNING_FAST.bat`  
- `_10_Film_Launcher\RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1`  
- `_10_Film_Launcher\FRAME_STUDIO_10_FILMS_5_SHORTS.py`  
- `Morning\20_Five_Films_Five_Shorts_20261117_185638\08_Logs\production_run.log`

---

## 1. Summary of Confirmed Symptoms

At `2026-11-17T22:56:48+05:30`, the production launcher terminated unexpectedly with exit code 2.  
The production log records:
```
[2026-11-17T22:56:48+05:30] STOPPED (resume-safe): AI Director job exceeded 14400s; current status: {'status': 'running', 'phase': 'vision', 'progress': {'done': 197, 'total': 230, 'item': 'IMG_3593.MOV'} ...
```
At the time of termination, AI Director had completed 197 out of 230 segments and was actively processing segment 198.

---

## 2. In-Depth Root Cause Analysis

### Point 1: The Call Stack and Timeout Source
In `FRAME_STUDIO_10_FILMS_5_SHORTS.py`:
- In `main()` (lines 1395, 1405):
  ```python
  timeout_seconds = max(15, args.timeout_minutes) * 60
  stall_seconds = max(5, args.stall_minutes) * 60
  ...
  create_one_plan(spec, state, log_path,
                  timeout_seconds=timeout_seconds, stall_seconds=stall_seconds)
  ```
- In `create_one_plan()` (lines 480–499):
  ```python
  def create_one_plan(spec: dict, state: dict, log_path: Path,
                      *, timeout_seconds: int, stall_seconds: int) -> dict:
      prior = state["films"].get(spec["slug"], {})
      if prior.get("plan_id"):
          ...
      idle = wait_for_ai_job_idle(log_path, timeout_seconds=timeout_seconds, stall_seconds=stall_seconds)
  ```
- In `wait_for_ai_job_idle()` (lines 398–420):
  ```python
  def wait_for_ai_job_idle(log_path: Path, *, timeout_seconds: int, stall_seconds: int) -> dict:
      started = time.time()
      last_signature = None
      last_change = time.time()
      while True:
          status = http_json(AI_DIRECTOR_BASE + "/api/create/status", timeout=15)
          ...
          if status.get("status") != "running":
              return status
          if time.time() - started > timeout_seconds:
              raise TimeoutError(f"AI Director job exceeded {timeout_seconds}s; current status: {status}")
          if time.time() - last_change > stall_seconds:
              raise TimeoutError(f"AI Director progress did not change for {stall_seconds}s; current status: {status}")
          time.sleep(10)
  ```

### Point 2: The Timeline and Configuration Values
In `_10_Film_Launcher\START_MORNING_FAST.bat` line 8:
```bat
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0RUN_FRAME_STUDIO_10_FILMS_5_SHORTS.ps1" -SkipComfy -SkipResolve -TimeoutMinutes 240 -StallMinutes 60
```
- `-TimeoutMinutes 240` was translated into `timeout_seconds = 240 * 60 = 14,400`.
- The runner began at approximately `18:56:38`.
- Reanalyzing 230 segments via Ollama on CPU takes ~60–80 seconds per segment ($230 \times 70\text{s} = 16,100\text{s} \approx 4.47\text{ hours}$).
- At `22:56:48` (exactly 14,400 seconds / 4 hours from start), `time.time() - started > 14400` evaluated to **True**.
- `TimeoutError` was raised even though progress was advancing normally (at 197/230 segments).
- The exception handler in `main()` caught `TimeoutError`, logged `STOPPED (resume-safe)`, saved the state, and terminated the process with exit code 2.

---

## 3. Architecture Flaw: Wall-Clock vs. Stall Timeout

The fundamental design bug in `wait_for_ai_job_idle()` is treating **total wall-clock elapsed time** as a hard failure condition for long-running batch jobs.
- If a job is **actively progressing** (`progress.done` is incrementing), wall-clock duration is NOT an error.
- The only true error condition is a **stall** (i.e. `time.time() - last_change > stall_seconds`).
- Terminating an active job at 14,400s wasted the remaining 33 segments (~30 minutes of compute) and prevented the runner from ever reaching the plan generation phase.

---

## 4. Proposed Solution: Adaptive Progress-Aware Monitoring

Update `wait_for_ai_job_idle()` with an adaptive monitoring loop:
1. **Reset or Disable Total Timeout on Progress:**
   As long as `progress.done` or `progress.item` changes, the timeout clock for active jobs should be reset or only enforced against stall duration.
2. **Explicit Option `--timeout-minutes 0`:**
   Allow `timeout_minutes=0` to designate unbounded wall-clock monitoring while maintaining strict stall detection (e.g. `stall_minutes=45`).
3. **Safe Resume:**
   Ensure `--resume` re-attaches to the ongoing production run directory and checks `/api/create/status` without restarting or duplicating jobs.
