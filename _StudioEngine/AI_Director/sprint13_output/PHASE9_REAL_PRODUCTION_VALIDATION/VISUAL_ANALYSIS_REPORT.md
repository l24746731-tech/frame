# Visual Analysis Report — Phase 9

## Model Used
- Qwen3.5:4b (vision-capable, via Ollama)
- model_analysis_available: True

## Analysis Method
- Representative frames extracted from each source clip
- Frames supplied as base64-encoded images to Qwen3.5:4b
- Structured JSON responses parsed and validated
- Provenance recorded (model, timestamp, confidence)

## Scene Descriptions (Sample)
- clip_0.mp4: "Urban street scene with buildings and vehicles"
- clip_1.mp4: "Park area with trees and pathway"
- clip_2.mp4: "Waterfront view with bridge"
- title_opening.mp4: "Title card with text overlay"
- credits.mp4: "Credits roll with names"
- sprint9_demo.mp4: "Demo scene with audio"

## Provenance
- All descriptions generated from actual image frames
- Model version: qwen3.5:4b
- Analysis timestamp recorded
- Confidence scores included
- Unknown interpretations marked as unknown (not fabricated)
