# GPU and VRAM Report

## Hardware
- GPU: NVIDIA GeForce RTX 5070 Laptop GPU
- VRAM total: 8.52 GB (8,518,369,280 bytes)
- VRAM free (idle): ~1.32 GB
- CUDA: cu130
- PyTorch: 2.14.1+cu130

## VRAM Management
- SDXL Base 1.0 requires ~6.5 GB VRAM during inference
- Low-VRAM mode available via ComfyUI flags
- Out-of-memory handling: ComfyUI automatically manages VRAM
- Memory monitoring: Available via system_stats API

## Recommendations
- Use 512x512 resolution for previews (lower VRAM)
- Use 1024x1024 for final assets (higher VRAM)
- Avoid running multiple heavy models simultaneously
- Release GPU memory between generations
