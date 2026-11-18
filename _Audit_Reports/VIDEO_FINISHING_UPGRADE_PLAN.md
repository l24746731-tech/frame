# PROFESSIONAL VIDEO FINISHING UPGRADE PLAN
**Document ID:** `FRAME-AUDIT-2026-11-18-07`  
**Color Standard:** Rec.709 / BT.1886 | Audio Standard: EBU R128 (-14.0 LUFS)  

---

## 1. Color Management & HLG Tonemapping

### Observed Footage Characteristics
* **Format:** Apple HLG / BT.2020 10-bit HEVC in `.MOV` container.
* **Database State:** 58 video assets are logged in `asset_color_profiles` with `profile: hlg` (confidence: 0.97).
* **Current Issue:** Without proper color transformation, HLG footage exported directly to Rec.709 displays washed-out contrast, blown highlights, and desaturated skin tones.

### Dual-Path Finishing Strategy

```
[ INGESTION ] Apple HLG 10-bit (BT.2020 / ARIB STD-B67)
      │
      ├──────────────────────────────────────┬──────────────────────────────────────┐
      ↓                                      ↓                                      ↓
[ PATH A: Fast Headless Render ]    [ PATH B: Resolve Native Grading ]   [ PATH C: Perception Proxy ]
FFmpeg zscale / 3D LUT               DaVinci YRGB Color Managed (RCM)     FFmpeg Reinhard Tonemap
• Transfer: arib-std-b67 -> bt709    • Input Color Space: Rec.2100 HLG    • 720p 8-bit Rec.709 proxy
• Primaries: bt2020 -> bt709         • Timeline: DaVinci Wide Gamut/Int   • Used by VLM & review UI
• Matrix: bt2020nc -> bt709          • Output: Rec.709 (Scene / Gamma 2.4)• Zero clipping on faces
• Output: 1080p Rec.709 Master       • Deliver Page: Native Studio Master
```

#### Exact FFmpeg Command for Path A (Fast Headless Mastering):
```bash
ffmpeg -y -i input_hlg.mov -vf "zscale=tin=arib-std-b67:pin=bt2020:min=bt2020nc:t=bt709:p=bt709:m=bt709:r=limited,tonemap=hable:desat=0.5,format=yuv420p" -c:v h264_nvenc -preset p6 -cq 18 -c:a aac -b:a 256k output_rec709.mp4
```

---

## 2. Professional Audio Engineering & Mastering

All outputs must adhere to streaming delivery loudness standards without human intervention:

1. **Integrated Loudness Normalization:**
   * Target: **-14.0 LUFS (±0.5 LUFS)** for digital web platforms; **-23.0 LUFS** for broadcast.
   * Dual-pass EBU R128 filter in FFmpeg (`loudnorm=I=-14:LRA=7:TP=-1.0`).
2. **True Peak Limiting:**
   * Ceiling set to **-1.0 dBFS** to prevent inter-sample clipping during AAC transcoding.
3. **Dialogue & Acoustic Smoothing:**
   * Seamless 35ms equal-power crossfades (`acrossfade`) on all video cut points to eliminate zero-crossing pops and click artifacts.
   * High-pass filter (`highpass=f=60`) to remove rumble, wind noise, and vehicle chassis vibration.

---

## 3. Aspect-Ratio Conversion & Intelligent Reframing (9:16 Shorts)

For vertical social shorts (1080x1920), naive center cropping frequently clips heads or cuts off focal points.

### The YuNet AI Dynamic Reframe Pipeline
* **Model:** `face_detection_yunet_2023mar.onnx` (located in `_StudioEngine\models\`).
* **Inference Speed:** ~4.2 ms per frame in OpenCV DNN.
* **Smoothing Algorithm:**
  * Sample face center coordinate $(x_f, y_f)$ at 1.0-second keyframes.
  * Apply a moving Gaussian temporal smoothing window ($\sigma = 1.5s$) to eliminate pan jitter.
  * Crop a 1080x1920 window centered on smoothed coordinate $x_s$, ensuring subject is framed in the golden third.
  * Fall back to safe center crop if no face is detected in the shot.
