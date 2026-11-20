# FRAME STUDIO — GPU AND DATABASE/RECOVERY AUDIT

**Document ID:** `CLINE-GPU-DB-RECOVERY-AUDIT-2026-11-20`  
**Audit Basis:** Static code inspection of `gpu_manager.py`, `db.py`, `supervisor.py` + live GPU process check. Read-only; no GPU stress, OOM, or crash-recovery testing performed (per non-destructive rules).

---

## 1. GPU RESOURCE MANAGER (`gpu_manager.py`)

**File:** `_StudioEngine/AI_Director/src/aidirector/studio/gpu_manager.py`

### GPU telemetry accuracy
`query_gpu()` runs `nvidia-smi --query-gpu=memory.total,memory.used,memory.free,temperature.gpu,utilization.gpu --format=csv,noheader,nounits`. Real telemetry when nvidia-smi is available.
### GPU lease release
Released in `finally` block: `_active_lease = None`, status="released", appended to `_lease_history`. Verified by `test_gpu_lease_acquisition` (active_lease returns None after context exit).

### Concurrent request handling
Single `asyncio.Lock` serializes lease acquisition. Only ONE heavy GPU workload holds a lease at a time within the process. Prevents in-process GPU contention.

### Queue behaviour
No actual queue — callers `async with acquire_lease(...)` and block on `asyncio.timeout` if another lease is active. `TimeoutError` → `RuntimeError`. No fair queuing, priority, or waitlist.

### Deadlock prevention
`asyncio.timeout` bounds wait. `asyncio.Lock` is async (not blocking). No nested lock acquisition observed. Deadlock unlikely within process.

### Timeout handling
Timeout raises `RuntimeError("GPU lease acquisition timed out...")`. Worker calling code does not show specific catch for lease timeout — would propagate as job failure.

### Model unloading
`purge_unused_models()` calls Ollama `/api/ps` then `/api/generate` with `keep_alive: 0` for each model, plus `torch.cuda.empty_cache()` and `ipc_collect()`. Exceptions swallowed. Effectiveness unverified.

### Ollama memory management
Ollama running on :11434 with 6 models. `purge_unused_models` attempts to offload them. No per-model VRAM reservation tracking.

### ComfyUI resource management
ComfyUI running on :8188. GPU manager does not directly control ComfyUI memory; ComfyUI manages its own VRAM. Lease is advisory (ComfyUI may already hold VRAM when lease acquired).

### Blender GPU resource management
Blender script does not select EEVEE/OptiX or GPU device explicitly. Lease wraps the subprocess but does not enforce Blender's VRAM usage.

---

## 2. SQLITE WAL DATABASE (`db.py`)

**File:** `_StudioEngine/AI_Director/src/aidirector/studio/db.py`

### Database integrity
`init_studio_db()` runs `PRAGMA journal_mode = WAL`, `PRAGMA foreign_keys = ON`, `PRAGMA synchronous = NORMAL`, `PRAGMA busy_timeout = 10000`. WAL mode confirmed. Verified by `test_studio_db_initialization`.

### Migration correctness
`STUDIO_MIGRATIONS` — single `CREATE TABLE IF NOT EXISTS` block (Migration v4) creating 7 tables: `studio_projects`, `production_bibles`, `storyboard_shots`, `studio_jobs`, `gpu_leases`, `asset_cache`, `qc_reports`. Idempotent. No version-tracking table; re-running is safe but cannot detect partial migrations.

### Schema consistency
Tables have proper PK/FK/ON DELETE CASCADE/SET NULL. Indexes on project_id and status. Schema matches worker usage.

### Foreign keys
`PRAGMA foreign_keys = ON`. `studio_jobs.shot_id REFERENCES storyboard_shots ON DELETE SET NULL`. `production_bibles.project_id`, `storyboard_shots.project_id`, `gpu_leases.job_id`, `qc_reports.project_id` — all `ON DELETE CASCADE` where specified.

### Transaction handling
`init_studio_db` commits once. `record_job`/`update_job` commit per call. `record_job` uses `ON CONFLICT(id) DO UPDATE`. No explicit `BEGIN/COMMIT` blocks for multi-statement atomicity (each operation autocommits). `supervisor.execute_autonomous_production` commits at bible, shots, project-completion stages — partial commits mean a crash mid-pipeline leaves partial state (not fully atomic).

### Concurrent access
`busy_timeout = 10000` + WAL allows concurrent reads and one writer. SQLite connection passed around; not pooled. `get_db` in api_routes opens/closes per request. Low concurrency risk for single-user local app.

### Job persistence
`studio_jobs` table: id, project_id, shot_id, worker_type, status (queued|leased_gpu|running|completed|failed|retrying), priority, progress, result_path, error, logs, execution_time, attempt, max_attempts=3. Persisted.

### Project persistence
`studio_projects` table persisted. Status lifecycle: created|planning|generating|editing|mastering|completed|failed.


---

## 3. JOB RECOVERY AFTER DIRECTOR RESTART

### Can unfinished jobs be identified and recovered?
`supervisor.py` has no startup recovery routine. On `ProductionSupervisor.__init__`, it does not scan `studio_jobs` for incomplete jobs. `_active_jobs` (in-memory) is empty on restart. Unfinished jobs remain in SQLite with `status='queued'|'running'|'retrying'` but are **not reclaimed or resumed**.

### WAL mode alone is not recovery evidence
WAL ensures durability of committed transactions, not job resumption. No recovery path observed.

### Classification: NOT TESTED / GAP
No restart-recovery mechanism implemented or verified.

---

## 4. GPU/DATABASE FINDINGS

| # | Finding | Severity | Classification |
|---|---|---|---|
| GPU-1 | Hardcoded fallback VRAM/temp telemetry when nvidia-smi fails | High | Fabricated metrics |
| GPU-2 | GPU lease in-memory only; not persisted to `gpu_leases` table | Medium | Recovery gap |
| GPU-3 | No external-process GPU revocation; worker may outlive lease | High | Resource leak risk |
| GPU-4 | No fair queue/priority for lease contention | Low | Usability gap |
| DB-1 | Multi-statement pipeline not atomic (partial commits) | Medium | Partial-state risk |
| DB-2 | Retry columns (`attempt`/`max_attempts`) present but unused | Low | Unused feature |
| DB-3 | No restart recovery for unfinished jobs | High | Reliability gap |
| DB-4 | No approvals table; human approval workflow absent | Medium | Missing feature |

### Asset references
`storyboard_shots.output_path`, `cache_key` persisted. `asset_cache` table for content-addressed storage.

### Execution history
`studio_jobs` created_at/started_at/completed_at. `qc_reports` created_at.

### Retry history
`attempt` and `max_attempts` columns exist but **no retry invocation logic observed** in supervisor. Retry column present but unused.

### Approval records
No `approvals` table or approval columns found. Human approval workflow not implemented.

### QC records
`qc_reports` table exists with full metrics (duration, resolution, fps, codecs, lufs, peak, black_frames, frozen_frames, audio_clipping_events, metrics_json, report_json). Populated by `run_automated_qc`.

### Classification: PASS (database) / NOT TESTED (restart recovery)
Database schema, WAL, migrations, FKs verified by unit tests. Restart recovery of unfinished jobs NOT tested and no recovery logic observed.


### Recovery after worker crashes
Lease is in-memory only (`_active_lease`, `_lease_history`). Not persisted to `gpu_leases` table despite the table existing. If the Python process crashes, the in-memory lease is lost (which is actually correct — no stale lock). But no cross-process enforcement: a rogue ComfyUI/Blender process outside the supervisor could hold GPU without a lease.

### RAM / VRAM pressure handling
`query_gpu` + purge path. No proactive pre-emption based on pressure thresholds other than the `*0.7` free-VRAM check at lease time.

### Can a worker use GPU after lease expires?
The `async with` block releases on exit, but a worker that spawns an external process (ComfyUI, Blender) and keeps it running beyond the `async with` scope could continue using GPU. No mechanism revokes an external process's GPU access. **Potential leak.**

### Classification: PARTIAL
Real nvidia-smi telemetry + async exclusive lease verified by unit tests. BUT: (1) hardcoded fallback telemetry fabricates metrics; (2) lease not persisted to DB; (3) no external-process GPU revocation; (4) fallback masks nvidia-smi failure.


**CRITICAL GAP:** On any exception (nvidia-smi missing, permission, parse failure), it falls back to **hardcoded values**: `vram_total=8151`, `vram_used=1000`, `vram_free=7151`, `temp=45.0`, `util=0`. RAM similarly defaults to `24000/6000` MB if psutil fails. These fabricated values are returned as if real. The acceptance-test `gpu_telemetry` shows `vram_used_mb=5105`, `temperature_c=52.31`, `utilization=0` — plausibly real, but the fallback path can silently report false telemetry.

### VRAM monitoring
Real via nvidia-smi. `get_status()` returns `vram_utilization_pct` computed from real values.

### GPU lease acquisition
`acquire_lease()` is an `@asynccontextmanager` using `asyncio.Lock` + `asyncio.timeout(timeout_seconds)`. Checks free VRAM vs `required_vram_mb * 0.7`; if insufficient, calls `purge_unused_models()` then re-queries. Grants exclusive in-process lease. Workers pass `required_vram_mb`: visual=4096, video=6144, blender=3072.
