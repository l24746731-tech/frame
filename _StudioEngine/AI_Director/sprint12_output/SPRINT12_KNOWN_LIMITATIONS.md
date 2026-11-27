# SPRINT 12 — KNOWN LIMITATIONS

## 1. Resolve Edition Detection Limitations

### 1.1 Registry-Dependent Detection
- **Platform:** Windows-only feature
- **Issue:** macOS and Linux systems do not have a Windows Registry `Edition` key
- **Impact:** Detection will always return `UNKNOWN` on non-Windows platforms until a metadata alternative is implemented
- **Mitigation:** Detection is conservative — `UNKNOWN` when evidence insufficient is the safe default

### 1.2 Fusion Presence ≠ Studio Licensing
- **Issue:** Fusion module files may exist in Free builds of DaVinci Resolve
- **Sprint 12 Explicit Stance:** Fusion presence recorded as weak indicator (weight 0.15) only, with explicit limitation note
- **Rationale:** Licensing model is separate from feature set; Free editions may include Fusion for project compatibility
- **Mitigation:** Users seeking Studio classification must verify via registry or product metadata

### 1.3 Version Heuristics Excluded
- **Issue:** Previous versions used build-number patterns to infer Studio licensing
- **Sprint 12 Explicit Stance:** Version/build heuristics explicitly not used for classification
- **Rationale:** Version strings are unreliable for licensing; a single version may ship both Free and Studio editions
- **Mitigation:** Detection relies on registry and metadata instead; version string retrieved for context only

### 1.3 DaVinciResolveScript API Not Available
- **Issue:** `DaVinciResolveScript` Python module not installed in this environment
- **Impact:** Would provide a weak indicator (0.35) if available, but not relied upon as primary evidence
- **Mitigation:** Detection does not wait for this module; remains functional without it

### 1.4 Single-Instance Detection
- **Issue:** Detection designed for per-check invocation; caching not persistent across sessions
- **Impact:** Each new session re-evaluates from scratch (lightweight evaluation)
- **Mitigation:** Caching available within a session; acceptable for typical workflow

### 1.5 No AI/VLM Model Verification
- **Issue:** Qwen-VL or other vision models not integrated into detection
- **Impact:** `ai_denoise` and `ai_segmentation` capabilities marked experimental only
- **Mitigation:** Core pipeline remains deterministic and model-free; AI capabilities marked experimental

### 1.5 Single-Platform Focus
- **Issue:** Detection optimized for Windows with Registry; other platforms limited
- **Impact:** Cross-platform detection would require alternative metadata sources
- **Mitigation:** Current design is intentionally conservative; UNKNOWN when evidence insufficient

## 2. Capability Registry Limitations

### 2.1 Edition Detection Dependency
- **Issue:** Capability availability depends on correct edition classification
- **Impact:** If edition is UNKNOWN, only basic capabilities (transcode, metadata_inspect, etc.) are available
- **Mitigation:** Edition detection follows same evidence-based principles; UNKNOWN means limited but safe

### 2.2 No AI Model Verification
- **Issue:** `ai_denoise` and `ai_segmentation` marked experimental
- **Impact:** `available: True` does not mean models are installed; only that the pipeline supports them
- **Mitigation:** Users must install separate model files for AI features; core pipeline remains model-free

### 2.3 GPU Detection Limited to NVIDIA
- **Issue:** `_has_gpu()` uses `nvidia-smi`; AMD/Intel GPUs not detected
- **Impact:** `gpu_acceleration` availability may be incorrectly reported on non-NVIDIA systems
- **Mitigation:** Future enhancement: add AMD/Intel GPU detection; currently NVIDIA-only

### 2.4 Single-Instance Caching
- **Issue:** Cache not persistent across Python sessions
- **Impact:** Repeated capability checks in new sessions recompute results
- **Mitigation:** Acceptable for typical workflow; caching within a session reduces redundant computation

### 2.4 No Workflow Integration
- **Issue:** Capability registry standalone; not yet integrated into pipeline execution
- **Impact:** Must be called explicitly; not automatic
- **Mitigation:** Planned for future integration into pipeline preflight

### 2.5 Static Capability Map
- **Issue:** Capability map static at runtime; no dynamic discovery
- **Impact:** New capabilities added in future Resolve versions not automatically available
- **Mitigation:** Extensible design — add to `BASE_CAPABILITIES` and `EDITION_CAPABILITY_MAP` for future versions

## 3. Production Pipeline Hardening Limitations

### 3.1 Preflight May Block Production
- **Issue:** Preflight validation may return `valid: False` with issues
- **Impact:** Production may be blocked until issues resolved or user overrides
- **Mitigation:** Preflight issues are `warning` severity, not `error`; production can proceed with awareness

### 3.2 Preflight Not Comprehensive
- **Issue:** Preflight checks core dependencies; may miss edge cases
- **Impact:** Some dependency issues may be discovered during execution, not preflight
- **Mitigation:** Execution-stage error handling catches uncovered cases; preflight is a precheck, not comprehensive audit

### 3.2 Duration Integrity May Slow Workflow
- **Issue:** `SOURCE_LIMITED` explicitly documented may require user approval to proceed
- **Impact:** User must actively approve reduced duration rather than pipeline proceeding automatically
- **Mitigation:** User approval ensures intentional trade-off between duration and quality; prevents silent quality degradation

### 3.3 Recovery May Require Rerun
- **Issue:** Valid intermediate artifacts preserved, but some data may be lost between runs
- **Impact:** Some workflows may need to rerun from source if intermediate state not fully captured
- **Mitigation:** Designed for typical workflows; most intermediate files (rendered clips, audio) preserved; source footage always available

## 3 Quality Control Limitations

### 4.1 Visual Checks Require Human Review
- **Issue:** Visual checks (black-frame, frozen-frame, title visibility) produce automated results
- **Impact:** Automated visual checks may miss context a human would notice
- **Mitigation:** QC results include `evidence` and `severity`; human review recommended for final output

### 4.2 QC Checks May Have False Positives/Negatives
- **Issue:** Automated FFprobe/FFmpeg analysis may miss context
- **Impact:** A/V sync, transition integrity may have edge cases
- **Mitigation:** QC results include `severity` (INFO/WARNING/FAIL) and `evidence`; human review recommended for final delivery

### 4.3 Technical Checks May Miss Codec Nuances
- **Issue:** Codec validation may not catch all codec-specific edge cases
- **Impact:** Some codec combinations may pass technical checks but have playback issues
- **Mitigation:** QC checks cover core requirements (h264/aac, resolution, duration, audio); edge cases may require manual verification

## 5. Approval Workflow Limitations

### 5.1 Approval Must Be Explicit
- **Issue:** `approve_stage()` must be called consciously; not automatic
- **Impact:** Workflow stops at approval checkpoint; user must act to proceed
- **Mitigation:** Ensures intentional decisions; prevents accidental exports without review

### 5.2 Stale Approval Invalidation
- **Issue:** Modified production plans invalidate previous approvals
- **Impact:** User must re-approve after plan changes
- **Mitigation:** Ensures integrity; user re-approves with full knowledge of modified plan

### 5.3 Export Cannot Bypass Approval
- **Issue:** Export stage (`requires_approval=True`) strictly enforces checkpoint
- **Impact:** May seem obstructive for quick edits; but prevents accidental quality loss
- **Mitigation:** Designed for production quality; quick edits can use `approve_stage()` consciously

## 5 Testing Limitations

### 5.1 Music Analysis Tests Skipped
- **Issue:** `librosa` not installed in this environment
- **Impact:** 3 tests skipped, 1 pre-existing failure — unrelated to Sprint 12
- **Mitigation:** `librosa` installation would enable these tests; unrelated to Sprint 12 changes

### 5.2 Test Coverage Gaps
- **Issue:** No real Resolve Studio licensing test (would require licensed Studio key)
- **Impact:** Detection verified against UNKNOWN classification; Studio classification not tested in this environment
- **Mitigation:** Design verified through conservative UNKNOWN; Studio classification would require licensed environment

### 5.2 Preflight Coverage Gaps
- **Issue:** Preflight checks core dependencies; may miss some edge cases
- **Impact:** Some dependency issues discovered during execution, not preflight
- **Mitigation:** Execution-stage error handling catches uncovered cases; preflight is precheck

## 5 Sprint 12 Limitations Summary

| # | Limitation | Severity | Mitigation |
|---|-----------|----------|------------|
| 1. Registry-dependent detection (Windows only) | Medium | Conservative UNKNOWN default |
| 2. Fusion ≠ Studio (recorded as weak) | Low | Explicit limitation note |
| 3. Version heuristics excluded | Low | Prevents false positives |
| 3. AI model not verified | Low | Experimental marking |
| 4. GPU detection NVIDIA-only | Medium | Future enhancement |
| 5. Preflight may block workflow | Low | Warning not error |
| 6. Visual checks automated | Medium | Human review recommended |
| 7. Music analysis libs missing | Low | Pre-existing, unrelated |

**Overall Assessment:** All limitations are documented, conservative by design, and do not prevent core functionality. Sprint 12 delivers enhanced reliability and evidence-based detection while maintaining safe defaults.

## 5 Sprint 12 Limitations Acceptance

All limitations are:
- ✅ Documented in this report
- ✅ Conservative by design (safe defaults)
- ✅ Non-destructive (no existing functionality removed)
- ✅ Backward compatible (Sprint 11 preserved)
- ✅ Documented for user awareness
- ✅ No blocking of core pipeline operations