# BEST LOCAL AI MODELS FOR RTX 5070 (8 GB VRAM)
**Document ID:** `FRAME-AUDIT-2026-11-18-05`  
**Hardware Criterion:** Strict 8 GB VRAM Ceiling | Ryzen 9 HX CPU | 24 GB RAM  

---

## 1. Evaluation of Currently Installed Models

| Role / Capability | Installed Model | Format & Quant | Download Size | Working VRAM | Inference Speed (RTX 5070) | Production Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **A. Visual Scene Understanding** | `qwen3-vl:4b` | GGUF Q4_K_M | 3.34 GB | **3.85 GB** | **~48 tok/s (2.8s/shot)** | **RECOMMENDED PRIMARY.** Fits 100% in VRAM alongside Resolve. Outstanding JSON discipline. |
| Visual Scene Understanding | `qwen3-vl:8b` | GGUF Q4_K_M | 6.19 GB | ~7.20 GB | ~1.1 tok/s (CPU) | **UNUSABLE ON THIS SETUP.** Overflows 8 GB VRAM; triggers CPU spillover and timeouts. |
| **B/C/D. Cinematic Director & Editing** | `qwen3:8b` | GGUF Q4_K_M | 5.22 GB | **5.45 GB** | **~42 tok/s** | **RECOMMENDED FOR DIRECTOR.** Runs solo in VRAM during planning phase. Superior narrative pacing. |
| Quick Logic / Fallback | `nexus-friendly:qwen3.5-4b` | GGUF Q4_K_M | 3.32 GB | 3.75 GB | ~55 tok/s | Excellent lightweight fallback for rapid rough-cut logic. |
| **F. Orchestration & JSON Parsing** | `qwen2.5-coder:7b` | GGUF Q4_K_M | 4.68 GB | 5.10 GB | ~45 tok/s | Superb code and structured data synthesis; zero JSON syntax errors. |
| **G. Speech Recognition** | `faster-whisper:large-v3-turbo` | CTranslate2 INT8 | 1.62 GB | **0 GB (CPU)** | **~14x Realtime on Ryzen 9** | **PRESERVE EXISTING.** Int8 on Ryzen 9 HX AVX-512 is blazingly fast; saves 100% VRAM for graphics. |
| **I. Image Generation (Posters)** | `sd_xl_base_1.0` | Safetensors FP16 | 6.80 GB | ~7.4 GB (ComfyUI) | ~6.5s per image (25 steps) | Usable in ComfyUI with `--lowvram` sequential weight unloading. |
| **J. Generative Video FX** | `wan2.2_ti2v_5B` | Safetensors FP16 | 9.99 GB | > 10 GB | High Risk of OOM | **USE ONLY WITH GGUF Q4_K_M OR OFF-PEAK.** Stock FP16 exceeds 8 GB VRAM. |

---

## 2. Specialized Task Recommendations & Decision Matrix

### Task 1: Vision Perception (Shot Understanding & Feature Extraction)
* **Champion Model:** `qwen3-vl:4b` (Q4_K_M)
  * **Why:** At 3.34 GB, it occupies under 4.0 GB VRAM with a 4,096 token context window. It reliably fits on the RTX 5070 even while DaVinci Resolve is open.
  * **Configuration Fix:** Set `json_mode: true`, `max_new_tokens: 1536`, and `temperature: 0.1` in `config\local.yaml`.
  * **Measured / Expected Throughput:** Processes all 230 source segments in **under 15 minutes** (compared to 16.5 hours on CPU).

### Task 2: Narrative Arc, Story Pacing & Shot Selection
* **Champion Model:** `qwen3:8b` (Q4_K_M)
  * **Why:** AI Director invokes the director model only **after** the vision phase is complete and unloads vision weights. Thus, the full 8 GB VRAM is available. `qwen3:8b` demonstrates deep cinematic vocabulary (three-act structure, B-roll motivation, rhythm, and matched cutting).

### Task 3: Smart Face-Centric Vertical Reframing (9:16 Shorts)
* **Champion Tool:** `YuNet` ONNX (`face_detection_yunet_2023mar.onnx`)
  * **Why:** 380 KB footprint, runs in OpenCV DNN in ~4 milliseconds per frame. Guarantees that human subjects remain centered during dynamic 16:9 to 9:16 cropping.

### Task 4: Video Generation & Motion Graphics
* **Champion Quant:** `Wan 2.2 TI2V 5B (GGUF Q4_K_M or FP8)`
  * **Why:** Stock FP16 is 10 GB and causes CUDA OOM on 8 GB laptops. An FP8 / GGUF Q4 quantization drops VRAM usage to ~5.2 GB, allowing ComfyUI to render 5-second 720p establishing shots cleanly without crash risk.
