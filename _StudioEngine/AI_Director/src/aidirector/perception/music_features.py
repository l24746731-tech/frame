"""Local music analysis for editorial beat, key and energy awareness.

The primary analyser uses the already-installed librosa stack. No audio is
uploaded and no remote model is required. FFprobe is used only for metadata.
"""

from __future__ import annotations

import logging
import math
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

log = logging.getLogger("aidirector.music_features")
KEY_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def _probe_audio(path: Path) -> Dict[str, Any]:
    """Read duration, sample rate and channel count without decoding the file."""
    result: Dict[str, Any] = {
        "duration": 0.0,
        "sample_rate": 22050,
        "channels": 1,
    }
    try:
        proc = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "a:0",
                "-show_entries", "stream=sample_rate,channels:format=duration",
                "-of", "json", str(path),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            check=False,
        )
        if proc.returncode == 0:
            import json

            data = json.loads(proc.stdout or "{}")
            streams = data.get("streams") or []
            if streams:
                result["sample_rate"] = int(streams[0].get("sample_rate") or 22050)
                result["channels"] = int(streams[0].get("channels") or 1)
            result["duration"] = float((data.get("format") or {}).get("duration") or 0.0)
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        log.debug("ffprobe metadata unavailable for %s", path, exc_info=True)
    return result


def _extract_librosa(wav_path: Path | str) -> Dict[str, Any]:
    """Extract tempo, beat times, chroma key and RMS energy using librosa."""
    import numpy as np
    import librosa

    path = Path(wav_path)
    y, sr = librosa.load(str(path), sr=22050, mono=True)
    if y.size == 0:
        raise ValueError(f"Audio file contains no samples: {path}")

    duration = float(librosa.get_duration(y=y, sr=sr))
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)
    tempo, beat_frames = librosa.beat.beat_track(
        onset_envelope=onset_env,
        sr=sr,
        trim=False,
        units="frames",
    )
    tempo_values = np.asarray(tempo, dtype=float).reshape(-1)
    bpm = float(tempo_values[0]) if tempo_values.size else 0.0
    if not math.isfinite(bpm) or bpm <= 0:
        bpm = 120.0

    beat_frames = np.asarray(beat_frames, dtype=int).reshape(-1)
    beat_times = librosa.frames_to_time(beat_frames, sr=sr).astype(float).tolist()
    beat_times = [round(t, 4) for t in beat_times if 0.0 <= t <= duration]

    chroma = librosa.feature.chroma_stft(y=y, sr=sr)
    if chroma.size:
        key_index = int(np.argmax(np.mean(chroma, axis=1)))
        key = KEY_NAMES[key_index]
    else:
        key = "Unknown"

    rms = librosa.feature.rms(y=y)[0]
    rms_mean = float(np.mean(rms)) if rms.size else 0.0
    energy = "low" if rms_mean < 0.05 else "medium" if rms_mean < 0.20 else "high"

    energy_profile: List[float] = []
    for start in range(0, len(y), sr):
        chunk = y[start : start + sr]
        value = float(np.sqrt(np.mean(np.square(chunk)))) if chunk.size else 0.0
        energy_profile.append(value)

    if energy_profile:
        ceiling = max(energy_profile) or 1.0
        normalized_energy = [round(value / ceiling, 4) for value in energy_profile]
    else:
        normalized_energy = []

    confidence = 0.0
    if beat_times and onset_env.size:
        beat_strength = librosa.frames_to_time(beat_frames, sr=sr)
        frame_idx = np.clip(
            np.round(librosa.time_to_frames(beat_strength, sr=sr)).astype(int),
            0,
            max(0, len(onset_env) - 1),
        )
        selected = onset_env[frame_idx] if len(frame_idx) else np.asarray([])
        if selected.size:
            baseline = float(np.mean(onset_env)) + 1e-8
            confidence = float(np.clip(np.mean(selected) / (baseline * 3.0), 0.0, 1.0))

    metadata = _probe_audio(path)
    return {
        "backend": "librosa",
        "bpm": round(bpm, 2),
        "beat_times": beat_times,
        "confidence": round(confidence, 3),
        "duration": duration if duration > 0 else metadata["duration"],
        "sample_rate": metadata["sample_rate"] or sr,
        "channels": metadata["channels"],
        "key": key,
        "energy": energy,
        "rms": round(rms_mean, 6),
        "energy_profile": normalized_energy,
    }


def detect_beats(
    audio_path: Path | str,
    *,
    threshold: float = 0.02,
    min_bpm: float = 60.0,
    max_bpm: float = 180.0,
) -> Dict[str, Any]:
    """Detect musical beats locally; return an explicit low-confidence fallback."""
    try:
        features = _extract_librosa(audio_path)
        bpm = float(features["bpm"])
        # Keep detector output within its documented editorial range. This does
        # not double/half tempo silently; downstream code receives the estimate.
        if not min_bpm <= bpm <= max_bpm:
            bpm = max(min_bpm, min(max_bpm, bpm))
        return {
            "bpm": round(bpm, 1),
            "beat_times": features["beat_times"],
            "confidence": features["confidence"],
            "backend": "librosa",
        }
    except Exception as exc:
        log.warning("Local beat analysis failed for %s: %s", audio_path, exc)
        return {
            "bpm": 120.0,
            "beat_times": [],
            "confidence": 0.0,
            "backend": "fallback",
            "warning": str(exc),
        }


def bpm_from_beats(beat_times: List[float]) -> float:
    """Convert beat timestamps to BPM using the median positive interval."""
    intervals = [
        float(beat_times[i + 1]) - float(beat_times[i])
        for i in range(len(beat_times) - 1)
        if float(beat_times[i + 1]) > float(beat_times[i])
    ]
    if not intervals:
        return 120.0
    intervals.sort()
    middle = len(intervals) // 2
    median_interval = (
        intervals[middle]
        if len(intervals) % 2
        else (intervals[middle - 1] + intervals[middle]) / 2.0
    )
    return round(60.0 / median_interval, 1) if median_interval > 0 else 120.0


def beat_times_from_bpm(
    bpm: float,
    duration: float,
    *,
    beats_per_cycle: int = 4,
) -> List[float]:
    """Generate beat timestamps from a tempo and duration."""
    if bpm <= 0 or duration < 0 or beats_per_cycle < 1:
        raise ValueError("bpm must be positive, duration non-negative and beats_per_cycle >= 1")
    interval = 60.0 / bpm
    count = int(math.floor(duration / interval)) + 1
    return [round(i * interval, 4) for i in range(count)]


def nudge_to_beat(
    time_sec: float,
    bpm: float,
    *,
    frame_rate: float = 24.0,
) -> float:
    """Return the frame-aligned offset to the nearest beat."""
    if bpm <= 0 or frame_rate <= 0:
        return 0.0
    interval = 60.0 / bpm
    nearest = round(time_sec / interval) * interval
    offset = nearest - time_sec
    return round(round(offset * frame_rate) / frame_rate, 4)


def generate_soundtrack(
    narration_segments: List[Dict[str, Any]],
    bpm: float,
    total_duration: float,
    *,
    output_path: Path,
    fade_in: float = 1.5,
    fade_out: float = 3.0,
    ducking: bool = True,
) -> Path:
    """Return the planned soundtrack output path; does not render or mix audio.

    The current API has no background-music input, so it deliberately avoids
    fabricating an FFmpeg command or claiming a soundtrack was generated.
    """
    if bpm <= 0 or total_duration <= 0:
        raise ValueError("bpm and total_duration must be positive")
    for segment in narration_segments:
        if float(segment.get("start_time", 0.0)) < 0:
            raise ValueError("Narration start times cannot be negative")
    log.info(
        "Soundtrack mix planned only (not rendered): output=%s bpm=%.2f duration=%.2fs "
        "narration_segments=%d fade_in=%.2f fade_out=%.2f ducking=%s",
        output_path, bpm, total_duration, len(narration_segments),
        fade_in, fade_out, ducking,
    )
    return Path(output_path)


def analyze_audio_for_editing(audio_path: Path | str) -> Dict[str, Any]:
    """Create beat, key, energy and cut-window hints from one local audio file."""
    features = _extract_librosa(audio_path)
    beats = features["beat_times"]
    interval = 60.0 / max(1.0, float(features["bpm"]))
    duration = float(features["duration"])
    recommended: List[Tuple[float, float]] = []
    for index in range(0, max(0, len(beats) - 1), 2):
        start = float(beats[index])
        end = min(duration, start + interval * 2.0)
        if end > start:
            recommended.append((round(start, 3), round(end, 3)))

    return {
        "bpm": features["bpm"],
        "beat_times": beats,
        "key": features["key"],
        "energy_profile": features["energy_profile"],
        "recommended_cut_windows": recommended,
        "confidence": features["confidence"],
        "backend": features["backend"],
        "duration": duration,
    }


def extract_music_features(wav_path: Path | str) -> Dict[str, Any]:
    """Extract editorial music features; prefer librosa with a safe fallback."""
    try:
        return _extract_librosa(wav_path)
    except Exception as exc:
        metadata = _probe_audio(Path(wav_path))
        log.warning("librosa feature extraction failed for %s: %s", wav_path, exc)
        return {
            "backend": "fallback",
            "bpm": 120.0,
            "beat_times": [],
            "confidence": 0.0,
            "duration": metadata["duration"],
            "sample_rate": metadata["sample_rate"],
            "channels": metadata["channels"],
            "key": "Unknown",
            "energy": "low",
            "rms": 0.0,
            "energy_profile": [],
            "warning": str(exc),
        }
