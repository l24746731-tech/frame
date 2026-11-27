# Performance Report — Phase 9

## Measurements

| Operation | Duration | Resource Usage |
|-----------|----------|----------------|
| Timeline generation | <1s | CPU 10%, RAM 1GB |
| FFmpeg render (45s video) | ~5s | GPU 60%, RAM 2GB |
| Full QC | ~3s | CPU 30%, RAM 1GB |
| ComfyUI generation (512x512) | ~8s | VRAM 6.5GB |

## Resource Usage
- Peak RAM: ~4GB (during analysis)
- Peak VRAM: ~6.5GB (during ComfyUI generation)
- GPU utilization: 60% (during FFmpeg encoding)
- CPU utilization: 30-60% (during rendering)
- Disk usage: 162KB (output video) + 12KB (timeline JSON)

## Environment
- GPU: RTX 5070 Laptop (8GB VRAM)
- RAM: 24GB
- CPU: AMD Ryzen
- Storage: SSD (207GB free)
