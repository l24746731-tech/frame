FRAME STUDIO — QUALITY / SMART REFRAME / CGI UPGRADE

DELIVERY LOCATION
C:\davinci ai\_VideoProductionStudio\Morning\16_Quality_Reframe_Studio

MASTERS
The Masters folder holds the validated sample outputs. Five originals/pilots are represented:
- IMG_3406 landscape and portrait versions (HLG tone-mapped to Rec.709).
- IMG_3407 landscape and portrait versions (HLG tone-mapped to Rec.709).
- IMG_3517 portrait social version.

CGI
CGI\FRAME_STUDIO_CGI_IDENT.mp4 is a five-second 1920x1080 Blender 5.2.4 LTS procedural 3D ident.
CGI\FRAME_Studio_CGI_Ident.blend is the editable source scene.
CGI\frames contains its 120 render frames for future re-renders.

QUALITY / SMART REFRAME PIPELINE
- Source clips are read-only. All derivatives are written to a separate output folder.
- Portrait into landscape: keep the whole portrait image upright, using a blurred and darkened copy as the side fill; do not stretch or rotate people.
- Landscape into portrait: 9:16 centre crop; YuNet can provide a face-centre hint from sampled frames, with a safe centre fallback when no confident face is found.
- HLG / PQ BT.2020 sources are tone-mapped to BT.709. The output metadata is checked as BT.709.
- Conservative hqdn3d denoise, light sharpening, editorial grade presets and optional deshake are available.
- Audio is loudness-normalized and re-encoded as AAC; output is constant-frame-rate H.264 with full decode verification.
- The dashboard at http://127.0.0.1:8777/ now includes Footage Quality & Smart Reframing controls. Choose a file or folder within C:\davinci ai, target aspect ratio, grade and clip limit. A root-folder run excludes the existing _VideoProductionStudio workspace to avoid re-processing old renders.

IMPORTANT QUALITY LIMITS
No filter or AI model can truly recover missing detail from severe motion blur, missed focus, or clipped highlights. Video2X is installed but its live-action super-resolution tests were not reliable enough to enable as the default. Use careful source-dependent enhancement rather than global aggressive upscaling.

NOT CLAIMED COMPLETE
Wan 2.2 generation remains unvalidated. SDXL remains unavailable. Resolve MCP is installed, but no CoWork OS registration was identified from the package's supported clients, and Resolve was not opened or changed. Fully autonomous story/take selection and calibrated human playback review are still outstanding. No custom model training was performed; the available source material is not a paired training dataset.

For source hashes, codecs, frame rates, output metadata and decode status, see Quality_CGI_Studio_Report.json.
