"""Storyboard and Animatic Manager for FRAME Studio.

Manages visual storyboard panels, shot status, take approvals,
and compiles rapid animatics for client and director review before final mastering.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

log = logging.getLogger("studio.storyboard_manager")

FFMPEG = Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")


class StoryboardAndAnimaticManager:
    """Manages storyboard panels, approvals, and animatic generation."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        output_dir: Optional[Path] = None,
    ) -> None:
        self.conn = conn
        self.output_dir = output_dir or Path(r"C:\davinci ai\_VideoProductionStudio\Morning\10_QC_and_Playback")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def persist_shots(
        self,
        project_id: str,
        shots: List[Dict[str, Any]],
    ) -> None:
        """Store shot breakdown into storyboard_shots table."""
        for s in shots:
            shot_id = s.get("id") or f"shot_{project_id[:6]}_{s['scene_idx']}_{s['shot_idx']}"
            self.conn.execute(
                """
                INSERT INTO storyboard_shots (
                    id, project_id, scene_idx, shot_idx, title, visual_method,
                    duration, prompt, camera_movement, lighting_mood, narration,
                    audio_cue, params_json, status, output_path, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                ON CONFLICT(id) DO UPDATE SET
                    title = excluded.title,
                    visual_method = excluded.visual_method,
                    duration = excluded.duration,
                    prompt = excluded.prompt,
                    camera_movement = excluded.camera_movement,
                    lighting_mood = excluded.lighting_mood,
                    narration = excluded.narration,
                    params_json = excluded.params_json,
                    status = excluded.status,
                    output_path = excluded.output_path,
                    updated_at = datetime('now')
                """,
                (
                    shot_id,
                    project_id,
                    s["scene_idx"],
                    s["shot_idx"],
                    s["title"],
                    s["visual_method"],
                    float(s["duration"]),
                    s["prompt"],
                    s.get("camera_movement", ""),
                    s.get("lighting_mood", ""),
                    s.get("narration"),
                    s.get("audio_cue"),
                    json.dumps(s.get("params", {}), ensure_ascii=False),
                    s.get("status", "pending"),
                    s.get("output_path"),
                ),
            )
        self.conn.commit()

    def update_shot_output(
        self,
        shot_id: str,
        output_path: Path,
        status: str = "completed",
        actual_method: Optional[str] = None,
        params_json: Optional[str] = None,
    ) -> None:
        """Update shot output path, status, and actual generation method."""
        self.conn.execute(
            """
            UPDATE storyboard_shots
            SET output_path = ?, status = ?,
                actual_method = COALESCE(?, actual_method),
                params_json = COALESCE(?, params_json),
                updated_at = datetime('now')
            WHERE id = ?
            """,
            (str(output_path), status, actual_method, params_json, shot_id),
        )
        self.conn.commit()

    def generate_animatic(
        self,
        project_id: str,
        shot_files: List[Path],
        output_file: Optional[Path] = None,
    ) -> Path:
        """Render a fast, lightweight animatic preview MP4 for pacing verification."""
        target = output_file or (self.output_dir / f"animatic_{project_id}.mp4")

        concat_txt = self.output_dir / f"animatic_concat_{project_id}.txt"
        lines = [f"file '{str(sf.resolve()).replace('\\', '/')}'" for sf in shot_files]
        concat_txt.write_text("\n".join(lines), encoding="utf-8")

        cmd = [
            str(FFMPEG), "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-vf", "scale=960:540,format=yuv420p",  # 540p fast review draft
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
            "-an",
            str(target),
        ]
        subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            concat_txt.unlink(missing_ok=True)
        except Exception:
            pass
        log.info("Animatic preview rendered: %s", target)
        return target
