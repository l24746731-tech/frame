# OPEN-SOURCE TOOL & ECOSYSTEM EVALUATION
**Document ID:** `FRAME-AUDIT-2026-11-18-08`  
**Evaluation Scope:** Open-Source Repositories, License Compliance, Integration Overhead  

---

## 1. Candidate Evaluation Matrix

| Category | Candidate Project | License | Maintenance Activity | VRAM / Hardware Footprint | Production Recommendation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Interchange** | **OpenTimelineIO (OTIO)** | Apache 2.0 | Active (ASWF) | Zero (Pure Python/C++) | **ESSENTIAL (Installed).** Universal bridge between AI Director, Resolve, Premiere, and Final Cut. |
| **Shot Detection** | **PySceneDetect (Adaptive)** | BSD 3-Clause | Active | CPU only (< 2% CPU) | **HIGH VALUE.** Perfect for boundary detection; eliminates arbitrary fixed-interval slicing. |
| **Speech-to-Text** | **faster-whisper** | MIT | Active | CPU (CTranslate2 INT8) | **ALREADY INTEGRATED.** Flawless performance on Ryzen 9 HX. Keep as baseline. |
| **VLM Perception** | **Qwen3-VL 4B (Ollama)** | Apache 2.0 | Active (Alibaba/Ollama) | 3.8 GB VRAM (RTX 5070) | **TOP PICK.** Fixes the 8B CPU bottleneck; restores 10x faster scene ingestion. |
| **Audio Loudness** | **pyloudnorm** | MIT | Stable | CPU (Lightweight) | **RECOMMENDED.** Programmatic Python EBU R128 compliance before final mux. |
| **Audio Stems** | **Demucs v4 (Hybrid)** | MIT | Active (Meta) | ~3.8 GB VRAM (CPU fallback) | **DEFER TO P3.** Stem separation is useful for extracting dialogue from loud traffic, but heavy. |
| **Video Upscale** | **Video2X / Real-CUGAN** | AGPL 3.0 | Intermittent | > 6.0 GB VRAM | **AVOID ON 8 GB LAPTOP.** High crash rate (`0xc0000005` logged earlier) due to VRAM thrashing. |
| **Optical Flow** | **RIFE v4.6 (Practical-RIFE)** | MIT | Active | ~4.2 GB VRAM | **OPTIONAL (P2).** For high-quality 60fps slow-motion ramps on landscape pans. |
| **Face Tracking** | **YuNet (OpenCV Zoo)** | Apache 2.0 | Active | ~20 MB RAM / 0 VRAM | **ESSENTIAL (Installed).** Lightweight, real-time vertical reframing. |

---

## 2. Recommended Additions (Zero Cost / Zero Risk)

1. **Adaptive Scene Boundary Refinement (`PySceneDetect` Integration):**
   * Currently, AI Director segments footage using a mix of recording cuts and fixed long-take subdivision. Adding an adaptive threshold pass prevents dividing continuous shots mid-motion.
2. **OpenTimelineIO Timeline Verification:**
   * Validate that all `SequencePlan` JSON outputs convert cleanly to `.otio` and `.fcpxml` for drag-and-drop interchange directly into DaVinci Resolve Studio 19.
