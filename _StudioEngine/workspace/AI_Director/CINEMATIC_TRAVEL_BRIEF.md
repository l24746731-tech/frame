# Guwahati + Meghalaya — Cinematic Travel Production Brief (Draft)

## Editorial objective
Create a high-quality, emotionally coherent travel documentary from the original camera footage and photos. Prefer a clear story and purposeful shot selection over a generic montage. The director must only assign scenes after local visual analysis and must not invent unseen places, activities, people or chronology.

## Editorial profile
cinematic_travel: slow, mood-driven, strong compositions; atmosphere before information; let exceptional images breathe; natural sound as texture; quiet emotional closing note; flexible chronology where it improves narrative; high visual variety; avoid repeated compositions, rushed cutting and excessive transitions.

## Source and colour
- Source collection is the AI Director source_media staging folder.
- It contains 144 NTFS hard links to original media (no second copy of the 4.43 GB media set).
- Camera masters stay in their original locations. Do not write to or transcode over them.
- Preserve source frame rate, camera metadata and timestamps.
- Inspect the embedded iPhone HLG / BT.2020 / 10-bit material. Use the AI Director HLG-to-Rec.709 Hable preview transform only for the analysis and preview path. Do not apply a blind LUT to every shot.

## Main deliverables (to draft after AI analysis)
1. A main cinematic travel documentary, 16:9, target 4–6 minutes (choose actual length from meaningful footage).
2. Four distinct alternative long-form treatments, each with a different narrative/pacing approach and clear editorial purpose.
3. Twelve vertical shorts, 9:16, normally 15–45 seconds, selected for a strong opening image/hook, self-contained moment and clean ending. Do not force a vertical crop where the source composition cannot survive it.

## Story requirements
- Let scene analysis establish the actual locations, activities and chronology.
- Build an opening that creates curiosity, then establish place and movement, discover meaningful moments, balance scale with human detail, leave breathing room and close on a memorable image.
- Preserve meaningful location transitions and recording order unless a deliberate, justified non-linear structure improves the story.
- Avoid repetitive landscapes, near-identical clips, arbitrary speed ramps, default transitions and music-only edits.
- Use original ambient sound deliberately. Select music based on mood/tempo/energy and source dialog. Duck music under intelligible speech.
- Keep subtitles/captions editable where possible; verify all transcript wording before final delivery.

## Review gates
- First deliverable is an AI Director preview and an editable plan, not a final export.
- Review every cut reason, every source in/out, scene repetition, chronology, crop, exposure, motion and audio.
- Save each alternative as a separate plan/version.
- Export OTIO/FCPXML/EDL only after the edit plan has been reviewed.
- Run FFprobe/FFmpeg QC and actual playback on every export.
- DaVinci Resolve is explicitly not to be opened or connected. This brief produces local editorial plans and NLE interchange files only.