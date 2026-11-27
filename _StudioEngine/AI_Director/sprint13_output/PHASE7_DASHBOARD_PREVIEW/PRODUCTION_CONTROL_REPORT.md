# Production Control Report — Phase 7

## 14-Stage DAG Display

Each stage shows:
- Stage name
- Status (NOT_STARTED, READY, RUNNING, COMPLETED, FAILED, RETRYING, CANCELLED, WAITING_FOR_APPROVAL, NEEDS_REVIEW)
- Progress percentage
- Start time
- End time
- Duration
- Executor (Resolve/FFmpeg/ComfyUI)
- Inputs (file references)
- Outputs (file references)
- Errors (if any)
- Warnings (if any)
- Retry count

## User Controls

- Start Production (with confirmation)
- Cancel Production (with confirmation)
- Retry Failed Stage (eligible stages only)
- View Logs (stage-specific)
- Inspect Outputs (file browser)

## Live Updates

- WebSocket for real-time status updates
- Polling fallback (5s interval)
- Progress bars with percentage
- ETA display where available

## Safety

- Sensitive actions require confirmation
- Approval workflow cannot be bypassed
- Destructive actions disabled
- Read-only mode for completed stages
