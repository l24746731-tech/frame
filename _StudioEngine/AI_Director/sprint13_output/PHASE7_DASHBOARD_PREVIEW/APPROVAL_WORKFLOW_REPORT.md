# Approval Workflow Report — Phase 7

## Workflow

```
Creative Plan → Timeline → Preview → Quality Control → User Review → Explicit Approval → Final Export → Final Delivery
```

## Approval Display

- Current stage in workflow
- Timeline revision ID awaiting approval
- Preview version awaiting approval
- QC status (must be PASS or WARNING for approval)
- Approve button (enabled when QC passes)
- Reject button (with feedback input)
- Stale approval warning (if timeline modified)

## Security

- Approval tied to specific production session
- Approval tied to specific timeline revision
- Modified timelines invalidate approvals
- Rejected previews allow targeted revisions
- No automatic publishing
- No silent replacement of approved media

## Backend Integration

- POST /api/approve — Submit approval
- POST /api/reject — Submit rejection with feedback
- GET /api/approval-status — Check approval state
- GET /api/approval-history — Retrieve approval history
