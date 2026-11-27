# Backend Integration Report — Phase 7

## API Endpoints

### Production
- GET /api/production/status — Production state
- POST /api/production/start — Start production
- POST /api/production/cancel — Cancel production
- POST /api/production/retry/{stage} — Retry failed stage

### Assets
- GET /api/assets — List assets
- GET /api/assets/{id} — Asset details
- GET /api/assets/{id}/thumbnail — Thumbnail
- POST /api/assets/import — Import media

### Timeline
- GET /api/timeline — Current timeline
- GET /api/timeline/validate — Validation report
- POST /api/timeline/revise — Submit revision

### Preview
- GET /api/preview/{id} — Preview metadata
- GET /api/media/{path} — Media file serving (safe path validation)

### ComfyUI
- GET /api/comfyui/status — Connection status
- GET /api/comfyui/models — Available models
- POST /api/comfyui/generate — Submit generation

### Quality Control
- GET /api/qc/{production_id} — QC results

### Approval
- POST /api/approve — Submit approval
- POST /api/reject — Submit rejection
- GET /api/approval-status — Approval state

## Live Updates
- WebSocket: /ws/production — Real-time status updates
- Polling fallback: 5s interval
- Server-sent events: /api/events

## Security
- Path validation for media serving
- No direct ComfyUI exposure
- Validated requests/responses
- CORS configured for localhost
