"""Deterministic FFmpeg render/finishing primitives for Sprint 11.

All operations are non-destructive: source media is read only, intermediates
and masters are written under the caller's output directory. No AI model or
GPU is required for this assembly pass.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any


def _run(command: list[str], *, timeout: int = 900, cwd: Path | None = None) -> subprocess.CompletedProcess:
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, cwd=str(cwd) if cwd else None, check=False)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "FFmpeg returned a non-zero exit code")[-5000:]
        raise RuntimeError(detail)
    return result


def probe(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise RuntimeError(f"Expected output file is missing: {path}")
    result = _run([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate,channels,color_primaries,color_transfer,color_space,pix_fmt",
        "-of", "json", str(path),
    ], timeout=60)
    data = json.loads(result.stdout or "{}")
    video = next((item for item in data.get("streams", []) if item.get("codec_type") == "video"), None)
    if video is None:
        raise RuntimeError(f"No video stream found in {path.name}")
    duration = float(data.get("format", {}).get("duration") or 0.0)
    if duration <= 0:
        raise RuntimeError(f"Invalid/unknown duration in {path.name}")
    return {"duration": duration, "format": data.get("format", {}), "video": video,
            "audio": next((item for item in data.get("streams", []) if item.get("codec_type") == "audio"), None)}


def render_shots(shots: list[dict], resolution: tuple[int, int], fps: int, output_dir: Path) -> list[dict]:
    """Reframe every selected source range into a consistent, edit-ready H.264 clip."""
    if not shots:
        raise RuntimeError("No selected shots to render.")
    width, height = map(int, resolution)
    if width < 160 or height < 160 or width > 4096 or height > 4096:
        raise ValueError("Unsupported target resolution.")
    if not 1 <= int(fps) <= 120:
        raise ValueError("Target frame rate must be between 1 and 120.")
    output_dir.mkdir(parents=True, exist_ok=True)
    clips = []
    for index, shot in enumerate(shots, 1):
        source = Path(shot["source_path"]).resolve()
        if not source.is_file():
            raise RuntimeError(f"Selected source disappeared: {source}")
        start = max(0.0, float(shot["source_in"]))
        duration = float(shot["duration"])
        if duration <= 0.10:
            raise RuntimeError(f"Shot {index} is too short to render ({duration:.3f}s).")
        target = output_dir / f"shot_{index:03d}_reframed.mp4"
        filters = (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps={fps},format=yuv420p"
        )
        command = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(source), "-ss", f"{start:.6f}", "-t", f"{duration:.6f}",
            "-vf", filters, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-r", str(fps), "-threads", "4",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-movflags", "+faststart", str(target),
        ]
        _run(command, timeout=max(180, int(duration * 60)))
        meta = probe(target)
        clips.append({**shot, "render_path": str(target), "duration": meta["duration"]})
    return clips


def apply_video_filter(clips: list[dict], filter_chain: str, suffix: str, output_dir: Path, fps: int) -> list[dict]:
    """Apply a conservative video-only finishing filter to each intermediate."""
    output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for index, clip in enumerate(clips, 1):
        source = Path(clip["render_path"])
        target = output_dir / f"shot_{index:03d}_{suffix}.mp4"
        _run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(source),
            "-vf", filter_chain, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-r", str(fps), "-threads", "4",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-movflags", "+faststart", str(target),
        ], timeout=max(180, int(float(clip["duration"]) * 60)))
        meta = probe(target)
        results.append({**clip, "render_path": str(target), "duration": meta["duration"]})
    return results


def apply_opening_title(clips: list[dict], title: str, output_dir: Path, fps: int) -> list[dict]:
    """Overlay a safe, UTF-8 title on the first shot only."""
    if not clips:
        raise RuntimeError("No clips available for title overlay.")
    output_dir.mkdir(parents=True, exist_ok=True)
    title = re.sub(r"\s+", " ", str(title)).strip()[:90]
    if not title:
        raise ValueError("Title text is empty.")
    title_file = output_dir / "opening_title.txt"
    title_file.write_text(title, encoding="utf-8")
    results = list(clips)
    source = Path(results[0]["render_path"])
    target = output_dir / "shot_001_opening_title.mp4"
    # A textfile avoids injection/escaping problems with user-supplied title text.
    vf = (
        "drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':textfile='opening_title.txt':"
        "fontcolor=white:fontsize=h/18:box=1:boxcolor=black@0.30:boxborderw=24:"
        "x=(w-text_w)/2:y=h*0.78:enable='between(t,0,4)':alpha='if(lt(t,1),t,1)'"
    )
    _run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(source),
        "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-r", str(fps), "-threads", "4",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-movflags", "+faststart", str(target),
    ], cwd=output_dir, timeout=max(180, int(float(results[0]["duration"]) * 60)))
    meta = probe(target)
    results[0] = {**results[0], "render_path": str(target), "duration": meta["duration"]}
    return results


def apply_xfade(clips: list[dict], transition: str, duration: float, output_path: Path, fps: int) -> list[dict]:
    """Apply a real FFmpeg xfade chain to two or more selected clips."""
    if len(clips) < 2:
        raise RuntimeError("A requested transition needs at least two selected shots.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    allowed = {"fade", "fadeblack", "fadewhite", "wipeleft", "wiperight", "smoothleft", "smoothright", "zoomin", "dissolve"}
    if transition not in allowed:
        raise ValueError(f"Unsupported xfade transition: {transition}")
    duration = min(max(0.25, float(duration)), 1.0)
    shortest = min(float(clip["duration"]) for clip in clips)
    duration = min(duration, shortest * 0.25)
    if duration < 0.1:
        raise RuntimeError("Selected shots are too short for a safe transition.")
    command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for clip in clips:
        command.extend(["-i", str(Path(clip["render_path"]))])
    graph = [f"[{idx}:v]settb=AVTB,setsar=1[v{idx}]" for idx in range(len(clips))]
    previous = "v0"
    accumulated = float(clips[0]["duration"])
    for idx in range(1, len(clips)):
        offset = max(0.0, accumulated - duration)
        label = f"x{idx}"
        graph.append(f"[{previous}][v{idx}]xfade=transition={transition}:duration={duration:.3f}:offset={offset:.6f}[{label}]")
        accumulated += float(clips[idx]["duration"]) - duration
        previous = label
    command.extend([
        "-filter_complex", ";".join(graph), "-map", f"[{previous}]", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-r", str(fps), "-threads", "4", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-colorspace", "bt709", "-movflags", "+faststart", str(output_path),
    ])
    _run(command, timeout=max(300, int(accumulated * 60)))
    meta = probe(output_path)
    return [{"source_path": "xfade_sequence", "render_path": str(output_path), "duration": meta["duration"], "transition_duration": duration}]


def render_audio(shots: list[dict], asset_meta: dict[str, dict], output_path: Path, crossfade_duration: float = 0.0) -> dict[str, Any] | None:
    """Join original source audio at selected in/out points and loudness-normalize.

    When the video timeline uses xfade, audio uses matching acrossfade overlaps
    so the mastered sound and picture durations stay synchronized.
    """
    if not shots:
        raise RuntimeError("No selected shots for audio timeline.")
    any_audio = any(bool(asset_meta.get(str(Path(s["source_path"]).resolve()), {}).get("has_audio")) for s in shots)
    if not any_audio:
        return None
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    sources = []
    for shot in shots:
        source = Path(shot["source_path"]).resolve()
        metadata = asset_meta.get(str(source), {})
        if metadata.get("has_audio"):
            command.extend(["-i", str(source)])
            sources.append((True, source))
        else:
            command.extend(["-f", "lavfi", "-t", f"{float(shot['duration']):.6f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"])
            sources.append((False, source))
    filters = []
    labels = []
    actual_crossfade = max(0.0, float(crossfade_duration))
    if len(shots) > 1 and actual_crossfade > 0:
        actual_crossfade = min(actual_crossfade, min(float(s["duration"]) for s in shots) * 0.25)
    else:
        actual_crossfade = 0.0
    for idx, (shot, (has_audio, _source)) in enumerate(zip(shots, sources)):
        duration = float(shot["duration"])
        start = max(0.0, float(shot["source_in"])) if has_audio else 0.0
        fade = min(0.05, duration / 10.0)
        input_index = idx
        chain = (
            f"[{input_index}:a:0]atrim=start={start:.6f}:duration={duration:.6f},"
            "asetpts=PTS-STARTPTS,aresample=48000,"
            "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
        )
        if actual_crossfade <= 0:
            chain += f",afade=t=in:st=0:d={fade:.4f},afade=t=out:st={max(0.0,duration-fade):.6f}:d={fade:.4f}"
        filters.append(chain + f"[a{idx}]")
        labels.append(f"[a{idx}]")
    if actual_crossfade > 0:
        previous = "a0"
        for idx in range(1, len(shots)):
            label = f"ax{idx}"
            filters.append(f"[{previous}][a{idx}]acrossfade=d={actual_crossfade:.6f}:c1=tri:c2=tri[{label}]")
            previous = label
        filters.append(f"[{previous}]aresample=48000,loudnorm=I=-16:TP=-1.5:LRA=11[aout]")
    else:
        filters.append("".join(labels) + f"concat=n={len(shots)}:v=0:a=1,aresample=48000,loudnorm=I=-16:TP=-1.5:LRA=11[aout]")
    command.extend([
        "-filter_complex", ";".join(filters), "-map", "[aout]", "-c:a", "pcm_s16le",
        "-ar", "48000", "-ac", "2", str(output_path),
    ])
    total = sum(float(shot["duration"]) for shot in shots) - actual_crossfade * max(0, len(shots) - 1)
    _run(command, timeout=max(300, int(total * 45)))
    if not output_path.is_file() or output_path.stat().st_size < 1024:
        raise RuntimeError("Audio mix was not created or is unexpectedly small.")
    return {"audio_path": str(output_path), "duration": total, "crossfade_duration": actual_crossfade, "sample_rate": 48000, "channels": 2, "normalization": "EBU R128 target -16 LUFS / -1.5 dBTP"}


def assemble_master(clips: list[dict], output_path: Path, audio_path: Path | None = None) -> dict[str, Any]:
    """Concatenate uniform H.264 clips and optionally attach the mastered audio."""
    if not clips:
        raise RuntimeError("Cannot assemble a master without video clips.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    concat_path = output_path.parent / "video_concat_manifest.txt"
    lines = []
    for clip in clips:
        media = Path(clip["render_path"]).resolve().as_posix()
        media = media.replace("'", "'\\''")
        lines.append(f"file '{media}'")
    concat_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_path)]
    if audio_path is not None:
        if not audio_path.is_file():
            raise RuntimeError(f"Mastered audio file missing: {audio_path}")
        command.extend(["-i", str(audio_path), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"])
    else:
        command.extend(["-map", "0:v:0", "-c:v", "copy", "-an"])
    command.extend(["-movflags", "+faststart", str(output_path)])
    _run(command, timeout=max(600, int(sum(float(c["duration"]) for c in clips) * 90)))
    meta = probe(output_path)
    return {"master_path": str(output_path), "duration": meta["duration"], "video": meta["video"], "audio": meta["audio"], "size_bytes": output_path.stat().st_size}


def quality_check(master_path: Path, expected_resolution: tuple[int, int], expected_fps: int) -> dict[str, Any]:
    """Probe and fully decode the rendered master before allowing preview/export."""
    metadata = probe(master_path)
    video = metadata["video"]
    expected_width, expected_height = expected_resolution
    mismatches = []
    if int(video.get("width") or 0) != expected_width or int(video.get("height") or 0) != expected_height:
        mismatches.append(f"resolution is {video.get('width')}x{video.get('height')}, expected {expected_width}x{expected_height}")
    if video.get("codec_name") != "h264":
        mismatches.append(f"video codec is {video.get('codec_name')}, expected h264")
    if metadata["audio"] is not None and metadata["audio"].get("codec_name") not in ("aac", "mp3"):
        mismatches.append(f"unexpected audio codec: {metadata['audio'].get('codec_name')}")
    try:
        rate_num, rate_den = str(video.get("avg_frame_rate", "0/1")).split("/", 1)
        actual_fps = float(rate_num) / max(float(rate_den), 1.0)
        if abs(actual_fps - float(expected_fps)) > 0.15:
            mismatches.append(f"frame rate is {actual_fps:.3f}, expected {expected_fps}")
    except (ValueError, ZeroDivisionError):
        mismatches.append("frame rate metadata is invalid")
    if mismatches:
        raise RuntimeError("Master validation failed: " + "; ".join(mismatches))
    decode = _run(["ffmpeg", "-v", "error", "-i", str(master_path), "-f", "null", "-"], timeout=max(600, int(metadata["duration"] * 90)))
    return {
        "status": "passed", "duration": metadata["duration"], "resolution": [int(video["width"]), int(video["height"])],
        "fps": video.get("avg_frame_rate"), "video_codec": video.get("codec_name"),
        "audio_codec": metadata["audio"].get("codec_name") if metadata["audio"] else None,
        "color_primaries": video.get("color_primaries"), "color_transfer": video.get("color_transfer"),
        "color_space": video.get("color_space"), "decode_errors": 0, "full_decode": True,
        "master_bytes": master_path.stat().st_size,
    }


def render_preview(master_path: Path, preview_path: Path, aspect_ratio: str) -> dict[str, Any]:
    """Create a light review proxy without altering the master."""
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    if aspect_ratio in ("9:16", "portrait"):
        width, height = 540, 960
    else:
        width, height = 960, 540
    _run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(master_path),
        "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,setsar=1",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(preview_path),
    ], timeout=max(300, int(probe(master_path)["duration"] * 60)))
    meta = probe(preview_path)
    return {"preview_path": str(preview_path), "duration": meta["duration"], "size_bytes": preview_path.stat().st_size, "resolution": [meta["video"]["width"], meta["video"]["height"]]}


def publish_approved_master(master_path: Path, output_dir: Path, title: str) -> dict[str, Any]:
    """Copy only a QC-passed master into a unique deliverables folder after approval."""
    if not master_path.is_file():
        raise RuntimeError("Cannot publish: QC-approved master is missing.")
    safe_title = re.sub(r"[^A-Za-z0-9_-]+", "_", title).strip("_-")[:64] or "FRAME_Studio"
    destination_dir = output_dir / "08_Deliverables"
    destination_dir.mkdir(parents=True, exist_ok=True)
    import datetime
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    destination = destination_dir / f"{safe_title}_{stamp}.mp4"
    shutil.copy2(master_path, destination)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    return {"deliverable_path": str(destination), "size_bytes": destination.stat().st_size, "sha256": digest}
