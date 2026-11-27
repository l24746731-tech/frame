# ComfyUI Studio Report — Phase 7

## Dashboard Panel

### Connection Status
- Connected/Disconnected indicator
- GPU name and VRAM usage
- Queue status (idle/processing)
- Model count

### Model Browser
- Available checkpoints list
- Model size and license
- VRAM requirements
- Select model for generation

### Workflow Selector
- Available workflows list
- Workflow description
- Input parameters
- Output preview

### Generation Controls
- Prompt input
- Resolution selector
- Seed input
- Style selector
- Generate button
- Cancel button

### Output Gallery
- Generated images grid
- Image preview
- Metadata display
- Register to Asset Catalogue button

## Backend Integration
- GET /api/comfyui/status — Connection status
- GET /api/comfyui/models — Available models
- GET /api/comfyui/workflows — Available workflows
- POST /api/comfyui/generate — Submit generation
- GET /api/comfyui/queue — Queue status
- GET /api/comfyui/history/{id} — Generation history

## Security
- ComfyUI backend not exposed to arbitrary clients
- All requests proxied through FRAME Studio backend
- Path validation for output files
