# MULTI-AI CINEMATIC EDITORIAL ARCHITECTURE
**Document ID:** `FRAME-AUDIT-2026-11-18-06`  
**Philosophy:** "AI judges meaning; code guarantees facts."  

---

## 1. Multi-Tier Editorial Hierarchy

Rather than relying on a single monolithic LLM prompt to both understand video files and make edit cuts, FRAME Studio implements a **4-tier decoupled editorial intelligence stack**:

```
[ LEVEL 1: Signal & Computer Vision Perception ]
• OpenCV: Mean Luma, Highlight/Shadow Clipping, Laplacian Sharpness Variance
• EBU R128: Integrated Loudness (LUFS), True-Peak, Silence-to-Speech Ratio
• YuNet: Face Presence, Bounding Boxes, Head Pose, Eye Contact
                     ↓
[ LEVEL 2: Visual Semantics & Temporal Narrative Tags ]
• VLM (Qwen3-VL 4B): Shot Scale (Wide/Med/CU), Camera Motion (Pan/Tilt/Dolly/Static)
• Composition: Subject Dominance, Horizon Stability, Lighting Quality (Golden Hour/Overcast)
• Mood & Narrative Role: Establishing, Build, Conflict, Emotional Center, Transition, Resolution
                     ↓
[ LEVEL 3: Macro Story Architecture (Director Profile) ]
• Story Planner: Infers overarching thematic journey from user prompt + project summary
• Beat Planner: Converts story arc into concrete duration-governed structural beats
• Outline Enforcer: Guarantees user-specified sequence flow with exact beat identities
                     ↓
[ LEVEL 4: Sequence Editor & Deterministic Assembly Engine ]
• Candidate Scoring: Selects top 3-5 clips per beat based on technical quality + semantic fit
• Chronology Engine: Sorts clips chronologically within story beats using metadata timestamps
• Boundary Clamping & Deduplication: Prevents overlapping cuts or repeated hero shots
• Pacing & Rhythm: Trims tails proportionally, protecting natural dialogue and ambient pauses
```

---

## 2. Automated Shot Classification Taxonomy

Every video segment in `media_memory.sqlite3` is classified across 5 independent orthogonal axes:

1. **Shot Scale:**
   * `Extreme Wide / Establishing`: Landscapes, city horizons, route overviews.
   * `Wide`: Environment with visible subjects moving through space.
   * `Medium`: Human interactions, vehicle travel, waist-up framing.
   * `Close-Up / Macro`: Hands, coffee cups, vehicle controls, emotional facial reactions.

2. **Camera Motion Dynamics:**
   * `Static`: Tripod or stable locked shot (ideal for contemplative pauses).
   * `Pan / Tilt`: Environmental reveals.
   * `Tracking / Dolly / Forward Motion`: Driving, walking, forward energy (ideal for build-up beats).
   * `Unstable / Erratic`: Flagged with `quality_flags: ["excessive_camera_shake"]` and penalized.

3. **Lighting & Atmosphere:**
   * `Golden Hour`: High score bonus for cold opens and closing images.
   * `Overcast / Mood`: Used for atmospheric transitions and reflective moments.
   * `Low-Light / Night`: Filtered by sharpness score to avoid noisy sensor mush.

4. **Audio Context:**
   * `Speech Intelligible`: Preserves natural sync sound; triggers dialog-driven cut points.
   * `Ambient Rich`: Preserves rainfall, road noise, street murmur as scene glue.
   * `Silence / Dead Air`: Scored for music-driven montage or trimmed.

5. **Editorial Usability Filtering (Quality Gates):**
   * *Rejected Automatically:* Segments with `sharpness < 15.0`, `clipped_highlight_ratio > 0.40`, or duration `< 1.2s`.

---

## 3. Intelligent Footage Ranking & Selection Algorithm

To assemble **Film 01: THE LONG WAY HOME**, the sequence editor calculates a composite **Cinematic Selection Score ($S_{clip}$)** for each candidate segment $i$ against story beat $j$:

$$S_{clip}(i, j) = w_1 \cdot \text{SemanticRelevance}(i, j) + w_2 \cdot \text{Sharpness}(i) + w_3 \cdot \text{LightingScore}(i) - w_4 \cdot \text{DuplicatePenalty}(i)$$

Where:
* $\text{SemanticRelevance}$: Cosine similarity between beat prompt embedding and segment embedding, boosted by narrative tags matching beat purpose.
* $\text{Sharpness}$: Normalized Laplacian variance (normalized 0.0 to 1.0).
* $\text{DuplicatePenalty}$: Heavy penalty ($1.0$) if another segment from the same source asset has already been placed in the sequence, enforcing wide coverage across the 58 source media files.
* **Chronological Consistency:** If clips have real GPS/EXIF recording timestamps, they are strictly ordered in temporal progression within each story group.
