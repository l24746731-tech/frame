# AI Director UI Report — Phase 7

## Creative Brief Interface

- Textarea for detailed creative instructions
- Project type dropdown (travel_vlog, documentary, commercial, etc.)
- Target duration slider (30s - 600s)
- Visual style selector (cinematic, warm, adventure, etc.)
- Aspect ratio selector (16:9, 9:16, 1:1, 4:3)
- Music requirements toggle
- Effects preferences multi-select
- Titles input field
- Additional constraints textarea

## Creative Intelligence Display

- Interpreted brief summary
- Story structure visualization (hero_journey, three_act, etc.)
- Creative recommendations list
- Selected shots with thumbnails
- Visual treatment description
- Sound design plan summary
- Creative plan version number

## Revision Interface

- Natural language feedback input
- Quick action buttons (make opening faster, reduce transitions, etc.)
- Revision history list
- Affected elements display
- Validation status after revision

## Backend Integration

- POST /api/creative-brief — Submit creative brief
- GET /api/creative-plan — Retrieve current plan
- POST /api/revision — Submit revision feedback
- GET /api/revision-history — Retrieve revision history
