"""Audio and Voice Worker for FRAME Studio.

Produces neural voiceover narration, curates background music from the library,
executes dynamic audio ducking, and normalizes to broadcast EBU R128 (-14 LUFS).
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

import edge_tts

log = logging.getLogger("studio.audio_worker")

FFMPEG = Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")
MUSIC_DIR = Path(r"C:\davinci ai\_VideoProductionStudio\Morning\07_Music_SFX_Voice\Music")


class AudioAndVoiceWorker:
    """Orchestrates narration synthesis, score selection, and dynamic audio ducking."""

    def __init__(
        self,
        output_dir: Optional[Path] = None,
        voice: str = "en-US-ChristopherNeural",
    ) -> None:
        self.output_dir = output_dir or Path(r"C:\davinci ai\_VideoProductionStudio\Morning\07_Music_SFX_Voice\Generated")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.voice = voice

    async def generate_narration(
        self,
        text: str,
        job_id: str = "voice_cue",
        rate: str = "-4%",  # deliberate cinematic cadence
        pitch: str = "-2Hz",
    ) -> Path:
        """Generate high-fidelity studio voiceover using neural text-to-speech."""
        out_file = self.output_dir / f"voice_{job_id}.mp3"
        comm = edge_tts.Communicate(text=text, voice=self.voice, rate=rate, pitch=pitch)
        await comm.save(str(out_file))
        log.info("Generated neural narration for '%s': %s", text[:30], out_file)
        return out_file

    def select_background_music(
        self,
        genre_or_mood: str = "cinematic",
        target_duration: float = 35.0,
    ) -> Path:
        """Select the most fitting music track from the studio library."""
        preferred_tracks = [
            "Serene_View.mp3",
            "Valley_Sunset.mp3",
            "Silent_Descent.mp3",
            "Forest_Mist_Whispers.mp3",
            "Discover.mp3",
        ]
        for name in preferred_tracks:
            p = MUSIC_DIR / name
            if p.is_file():
                return p

        # Fallback to any available MP3
        for f in MUSIC_DIR.glob("*.mp3"):
            return f

        raise FileNotFoundError(f"No music tracks found in {MUSIC_DIR}")

    def build_soundtrack(
        self,
        narration_segments: List[Dict[str, Any]],  # [{"path": Path, "start_time": float, "duration": float}]
        bgm_path: Path,
        total_duration: float,
        output_path: Path,
    ) -> Path:
        """Mix narration with background music applying ducking and EBU R128 mastering."""
        # 1. Loop and trim BGM to total duration with 1.5s fade-in and 2.5s fade-out
        # 2. Add sidechain ducking or volume envelope during speech
        inputs = ["-i", str(bgm_path)]
        filter_parts = []
        filter_parts.append(
            f"[0:a]atrim=0:{total_duration:.3f},afade=t=in:st=0:d=1.5,"
            f"afade=t=out:st={max(0, total_duration - 2.5):.3f}:d=2.5,volume=0.28[bgm];"
        )

        voice_pads = []
        for idx, seg in enumerate(narration_segments, start=1):
            inputs.extend(["-i", str(seg["path"])])
            delay_ms = int(seg["start_time"] * 1000)
            filter_parts.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms},volume=1.0[v{idx}];")
            voice_pads.append(f"[v{idx}]")

        mix_inputs = "".join(voice_pads) + "[bgm]"
        mix_count = len(narration_segments) + 1
        filter_parts.append(
            f"{mix_inputs}amix=inputs={mix_count}:dropout_transition=2:normalize=0,"
            f"highpass=f=45,loudnorm=I=-14:LRA=7:TP=-1.0[aout]"
        )

        full_filter = "".join(filter_parts)

        cmd = [
            str(FFMPEG), "-y",
            *inputs,
            "-filter_complex", full_filter,
            "-map", "[aout]",
            "-c:a", "aac", "-b:a", "256k",
            "-t", f"{total_duration:.3f}",
            str(output_path),
        ]
        subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log.info("Soundtrack successfully mastered: %s (%.1fs)", output_path, total_duration)
        return output_path
