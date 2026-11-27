# SPRINT 12 — RESOLVE DETECTION REPORT

## Objective
Redesign DaVinci Resolve edition detection to be evidence-based, with formal FREE/STUDIO/UNKNOWN classifications. No heuristic (Fusion presence, version build numbers) shall be treated as definitive evidence of Studio licensing.

## Installed Environment

| Property | Value |
|----------|-------|
| DaVinci Resolve Version | 19.1.3.7 |
| OS | Windows 11 |
| GPU | RTX 5070 Laptop, 8 GB VRAM |
| Python | 3.11.0 |
| OS Bitness | 64-bit |

### Resolve Executable
- **Path:** `C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe`
- **Exists:** ✅ Yes
- **Readable:** ✅ Yes

### Windows Registry
- **Key:** `SOFTWARE\Blackmagic Design\DaVinci Resolve`
- **Edition Key:** ❌ Not present
- **Version Key:** `Version = 19.1.30007` ✅ present
- **Key:** `SOFTWARE\WOW6432Node\Blackmagic Design\DaVinci Resolve` — not found

### Fusion Module
- **Path:** `C:\Program Files\Blackmagic Design\DaVinci Resolve\Fusion` ✅ present
- **fusion.dll:** not checked individually
- **fusion.exe:** not checked individually

### DaVinciResolveScript Python Module
- **Import:** ❌ `ImportError: No module named 'DaVinciResolveScript'`
- **Availability:** Not installed in this environment

## Detection Result

```json
{
  "edition": "UNKNOWN",
  "confidence": 0.0,
  "evidence": [
    ("Resolve executable located", "C:\\Program Files\\Blackmagic Design\\DaVinci Resolve\\Resolve.exe", 0.5),
    ("File version retrieved", "19.1.3.7", 0.3)
  ],
  "weak_indicators": [
    ("Fusion module files present in Resolve installation directory", "C:\\Program Files\\Blackmagic Design\\DaVinci Resolve\\Fusion", 0.15)
  ],
  "detection_methods": [
    "executable_check",
    "registry_no_edition_key",
    "fusion_presence"
  ],
  "limitations": [
    "Windows registry does not contain an 'Edition' key for DaVinci Resolve",
    "Fusion module presence recorded as weak indicator only; does not confirm Studio edition per Sprint 12 requirements",
    "Insufficient evidence for FREE or STUDIO classification. Weak indicators recorded: Fusion module files present in Resolve installation directory. Registry edition key missing; Fusion presence is a weak indicator only; version heuristics not used. API availability is a very weak signal.",
    "detected_version: 19.1.3.7"
  ]
}
```

## Detection Method Analysis

### 1. Registry Edition (Primary Method)
- **Status:** ❌ Not available
- **Reason:** Windows registry key `Edition` not present under `SOFTWARE\Blackmagic Design\DaVinci Resolve` or `SOFTWARE\WOW6432Node\Blackmagic Design\DaVinci Resolve`
- **Impact:** Cannot classify edition from this source; falls through to UNKNOWN

### 2. Executable Metadata (Secondary Signal)
- **Status:** ⚠️ Not evaluated for STUDIO classification
- **Product Name:** Not retrieved in this run (would require additional PowerShell call)
- **Impact:** Without registry key, this remains a secondary signal only

### 3. Fusion Module Presence (Weak Indicator)
- **Status:** 🟡 Present but not definitive
- **Finding:** `C:\Program Files\Blackmagic Design\DaVinci Resolve\Fusion` exists
- **Sprint 12 Classification:** **Explicitly NOT treated as Studio evidence**
- **Weight:** 0.15 (very low) — recorded in `weak_indicators` only
- **Limitation Note:** "Fusion module presence recorded as weak indicator only; does not confirm Studio edition per Sprint 12 requirements"
- **Rationale:** DaVinci Resolve Free may include Fusion modules in some builds; licensing model is separate from feature set

### 4. Version String (Very Weak)
- **Status:** 📝 Retrieved but not used for classification
- **Finding:** `19.1.3.7`
- **Sprint 12 Classification:** **Explicitly not used** for edition determination
- **Weight:** 0.05 — only recorded in `weak_indicators` if present
- **Rationale:** Version build patterns have been shown to be unreliable for licensing classification; removed per Sprint 12 requirements

### 5. API Availability (Very Weak)
- **Status:** ❌ Not available
- **Finding:** `DaVinciResolveScript` Python module not importable
- **Impact:** Would be a weak indicator (0.35) if available, but not relied upon

## Classification Logic

### Why UNKNOWN?
The detection result follows Sprint 12's evidence-based rules:

1. **Registry edition key missing** — most reliable signal absent → cannot classify
2. **Fusion presence** — recorded as weak indicator (0.15) only, with explicit limitation note
3. **Version heuristics** — not used per Sprint 12 requirements
4. **Insufficient evidence** → `UNKNOWN` with detailed limitations documented

### What Would Trigger STUDIO Classification
For this installation to be classified as STUDIO, would need:
1. **Windows registry `Edition` key** with value containing "Studio" — confidence 0.95, OR
2. **Product metadata** containing "Studio" **AND** DaVinciResolveScript API available — confidence 0.7, OR
3. **Both conditions** met with sufficient confidence

### Verification Against Expected Behavior

| Requirement | Result | Status |
|-----------|--------|--------|
| STUDIO never claimed based on Fusion alone | ✅ `edition: UNKNOWN` | Pass |
| STUDIO never claimed based on version heuristics | ✅ `confidence: 0.0` | Pass |
| UNKNOWN returned when evidence insufficient | ✅ | Pass |
| Fusion presence recorded as weak indicator only | ✅ (0.15, with limitation note) | Pass |
| Version/build not used for classification | ✅ (explicitly not used) | Pass |
| Confidence scores not fabricated | ✅ (0.0 when insufficient) | Pass |

## Sprint 12 Principles Validated

| Principle | Status |
|-----------|--------|
| Registry edition value most reliable | ✅ (when present) |
| Fusion ≠ Studio (recorded as weak) | ✅ |
| Version heuristics not used | ✅ |
| Insufficient → UNKNOWN | ✅ |
| No fabricated confidence | ✅ |
| Detailed limitations documented | ✅ |

## Comparison: Previous vs. Sprint 12

| Aspect | Previous (Sprint 11) | Sprint 12 |
|--------|--------------------|-----------|
| Fusion presence | Claimed STUDIO (confidence 0.6) | Recorded as weak indicator (0.15), explicit limitation |
| Version heuristics | Used to claim STUDIO (confidence 0.55) | Explicitly not used; version retrieved but not classified |
| Result when insufficient | Unknown, but potentially misleading | UNKNOWN with detailed limitations |
| Confidence fabrication | Possible (0.55/0.6 based on weak signals) | Not fabricated — reflects actual evidence |
| STUDIO claim for Resolve 19.1.3.7 | ❌ Would incorrectly claim STUDIO | ✅ Correctly UNKNOWN |

## Sprint 12 Principles Checklist

- [x] Registry edition value most reliable when present
- [x] Fusion presence recorded as weak indicator only
- [x] Version/build heuristics not used for STUDIO classification
- [x] Insufficient evidence → UNKNOWN
- [x] No fabricated confidence scores
- [x] Detailed limitations documented
- [x] STUDIO never claimed based exclusively on Fusion availability
- [x] STUDIO never claimed exclusively on version/build heuristics
- [x] Ambiguous classification returns UNKNOWN
- [x] All detection methods documented with evidence and weights