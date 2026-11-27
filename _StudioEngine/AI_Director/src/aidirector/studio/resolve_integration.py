"""DaVinci Resolve Integration for FRAME Studio.

Supports dual-lane editorial handoff:
1. Universal NLE Interchange: FCPXML 1.8 / CMX 3600 EDL / OTIO generation for direct Resolve import.
2. Direct Scripting / MCP Automation via DaVinciResolveScript API when Resolve is active.
3. Safe FFmpeg fallback when Resolve is not running or headless.
"""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

log = logging.getLogger("studio.resolve_integration")

RESOLVE_SCRIPT_MODULE = Path(
    r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules"
)


class DaVinciResolveIntegration:
    """Manages DaVinci Resolve 19 timeline interchange and automation."""

    def __init__(self, output_dir: Optional[Path] = None) -> None:
        self.output_dir = output_dir or Path(r"C:\davinci ai\_VideoProductionStudio\Morning\02_Resolve_Project")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.resolve_version = "19.1.3.7"

    def probe_resolve_status(self) -> Dict[str, Any]:
        """Detect whether DaVinci Resolve is currently running and scripting is reachable."""
        is_process_running = False
        scripting_available = False

        try:
            cmd = ["powershell", "-NoProfile", "-Command", "Get-Process -Name 'Resolve' -ErrorAction SilentlyContinue | Measure-Object | Select-Object -ExpandProperty Count"]
            out = subprocess.check_output(cmd, text=True, timeout=5).strip()
            if out and int(out) > 0:
                is_process_running = True
        except Exception:
            pass

        # Do not import Blackmagic's native DaVinciResolveScript extension in
        # the AI Director process. Resolve 19 ships a version-specific native
        # module; loading it into an unsupported Python ABI can terminate the
        # interpreter with an access violation (not a catchable Python error).
        # The in-process API is therefore reported as unprobed. Live scripting
        # should be exercised through the separate Resolve MCP bridge, while
        # FCPXML/OTIO/EDL interchange remains available independently.
        return {
            "installed_version": self.resolve_version,
            "executable_found": Path(
                r"C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe"
            ).is_file(),
            "process_running": is_process_running,
            "scripting_api_active": scripting_available,
            "scripting_api_probe": "not_attempted_native_abi_safe_mode",
            "interchange_support": ["FCPXML", "OTIO", "EDL"],
            "fallback_engine": "FFmpeg Master Pipeline",
        }

    def export_fcpxml_timeline(
        self,
        project_title: str,
        shots: List[Dict[str, Any]],
        fps: int = 24,
        width: int = 1920,
        height: int = 1080,
    ) -> Path:
        """Generate an FCPXML v1.8 interchange file readable by DaVinci Resolve Studio 19."""
        safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', project_title.lower().replace(' ', '_'))
        xml_path = self.output_dir / f"{safe_name}.fcpxml"
        
        # Calculate frame counts
        total_frames = sum(int(float(s.get("duration", 5.0)) * fps) for s in shots)

        xml_lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<!DOCTYPE fcpxml>',
            '<fcpxml version="1.8">',
            '  <resources>',
            f'    <format id="r1" name="FFVideoFormat1080p24" frameDuration="1/{fps}s" width="{width}" height="{height}"/>',
        ]

        # Asset resources
        for i, s in enumerate(shots, start=2):
            p = Path(s.get("output_path", "")).resolve()
            dur_frames = int(float(s.get("duration", 5.0)) * fps)
            uri = p.as_uri()
            xml_lines.append(
                f'    <asset id="r{i}" name="{p.name}" src="{uri}" duration="{dur_frames}/{fps}s" format="r1" hasVideo="1" hasAudio="0"/>'
            )

        xml_lines.extend([
            '  </resources>',
            '  <library>',
            f'    <event name="{project_title}">',
            f'      <project name="{project_title}">',
            f'        <sequence format="r1" duration="{total_frames}/{fps}s">',
            '          <spine>',
        ])

        curr_frame = 0
        for i, s in enumerate(shots, start=2):
            dur_frames = int(float(s.get("duration", 5.0)) * fps)
            xml_lines.append(
                f'            <clip name="{s.get("title", f"Shot {i-1}")}" offset="{curr_frame}/{fps}s" ref="r{i}" duration="{dur_frames}/{fps}s" start="0s"/>'
            )
            curr_frame += dur_frames

        xml_lines.extend([
            '          </spine>',
            '        </sequence>',
            '      </project>',
            '    </event>',
            '  </library>',
            '</fcpxml>',
        ])

        xml_path.write_text("\n".join(xml_lines), encoding="utf-8")
        log.info("Generated DaVinci Resolve FCPXML interchange: %s", xml_path)
        return xml_path

    def export_cmx3600_edl(
        self,
        project_title: str,
        shots: List[Dict[str, Any]],
        fps: int = 24,
    ) -> Path:
        """Generate CMX 3600 standard EDL for DaVinci Resolve and Avid interchange."""
        safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', project_title.lower().replace(' ', '_'))
        edl_path = self.output_dir / f"{safe_name}.edl"
        lines = [
            f"TITLE:   {project_title.upper()}",
            "FCM:     NON-DROP FRAME",
            "",
        ]

        curr_record_frame = 0
        for i, s in enumerate(shots, start=1):
            dur_frames = int(float(s.get("duration", 5.0)) * fps)
            src_in = 0
            src_out = dur_frames
            rec_in = curr_record_frame
            rec_out = curr_record_frame + dur_frames

            def tc(f: int) -> str:
                hh = f // (fps * 3600)
                mm = (f // (fps * 60)) % 60
                ss = (f // fps) % 60
                ff = f % fps
                return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"

            reel = f"AX_{i:03d}"
            lines.append(
                f"{i:03d}  {reel:<8} V     C        {tc(src_in)} {tc(src_out)} {tc(rec_in)} {tc(rec_out)}"
            )
            lines.append(f"* FROM CLIP NAME: {Path(s.get('output_path', '')).name}")
            lines.append(f"* SHOT: {s.get('title', '')}")
            lines.append("")
            curr_record_frame = rec_out

        edl_path.write_text("\n".join(lines), encoding="utf-8")
        log.info("Generated CMX 3600 EDL: %s", edl_path)
        return edl_path
