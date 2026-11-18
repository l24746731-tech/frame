# Installed Studio Tools and Models

## Verified local stack

- Windows 11; Ryzen 9 HX; RTX 5070 Laptop GPU (8 GB VRAM); 24 GB RAM.
- DaVinci Resolve Studio 19.1.3.7; Adobe Premiere Pro 2020 14.5.0.51.
- ComfyUI 0.45.0; PyTorch 2.14.1+cu130; VideoHelperSuite.
- NVIDIA VFX Nodes registered; NVIDIA VFX SDK runtime missing (NVVideoEffects.dll).
- MakeMyClip CLI installed; doctor status: PASS.
- Whisper.cpp installed; whisper-cli and ggml-base.bin present.
- Ollama local models: qwen3-vl:8b, qwen3:8b, qwen3-vl-embedding-2b, qwen3.5:4b, qwen2.5-coder:7b, nemotron-3-nano:4b, nexus-2b-think and NEXUS Qwen3.5 variants.

## Local video-generation weights

- Wan 2.2 TI2V 5B diffusion: 9,999,658,848 bytes.
- Wan 2.2 VAE: 1,409,400,960 bytes.
- UMT5 FP8: 6,735,906,897 bytes.
- Model files are already in the local ComfyUI models directory; they are not duplicated into the deliverables ZIP.

## Notes

- The NVIDIA VFX custom-node source is open source, but the NVIDIA SDK runtime and feature packages are separately licensed and distributed through NGC.
- The MakeMyClip doctor passed its required local checks. This does not mean Premiere MCP host operations succeeded.
- No additional paid software or API subscriptions were purchased.