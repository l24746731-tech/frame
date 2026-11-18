# VFX Repair and Free Alternatives — 17 November 2026

## Working slow-motion pipeline

The proprietary NVIDIA Video Effects runtime was unavailable on this machine, so two free/open pipelines were installed:

1. ComfyUI built-in RIFE 4.26: official Comfy-Org checkpoint, SHA-256 checked, sample interpolated and full-decode verified.
2. Video2X 6.4.0: official Windows package SHA-256 checked, NVIDIA RTX 5070 detected through Vulkan (device index 1), RIFE 4.26 sample generated, FFprobe and FFmpeg full decode verified. Video2X's process exits with Windows code 0xC0000005 after writing valid output; our MCP wrapper accepts a non-zero exit only after independent file and full-decode validation. This is recorded as a shutdown defect, not hidden.

Verified examples are in Morning/05_VFX_and_Generative/Frame_Generated.

## Blender 5.2.4 LTS

Installed in portable form under C:/Tools/Obscura/VideoProductionStudio/tools/blender-5.2.4-lts. Official ZIP SHA-256 was verified. Headless startup confirmed Cycles, CPU compositor, FFmpeg, OpenColorIO, Movie Tracking and video editing support.

MCP for Blender 2.3.0 was installed in an isolated Python virtual environment. Add-on protocol 16 is installed for Blender 5.2 and the localhost socket handshake returns Blender 5.2.4 LTS. A safe-mode-only MCP entry called blender-vfx is registered in the CoWork local MCP configuration. Restart/reload CoWork OS to discover it. Keep the socket localhost-only; the add-on socket itself has no auth.

## Upstream project/licensing notes

- Video2X: GPL-3.0-or-later project, plus bundled processor libraries with their own licences; see upstream dependency notices.
- Comfy-Org Frame-Interpolation/RIFE weights: MIT and Apache-2.0 licensing stated on the model repository.
- MCP for Blender: MIT.
- Blender: GPL.
- NVIDIA's proprietary Video Effects SDK runtime is optional; do not attempt to fetch or bypass NGC-gated components.

## Not yet verified

- Video2X RealESRGAN upscaling did not produce a valid MP4 in the test. Do not use this path for production until a model-specific test passes.
- Blender is installed, its add-on socket is verified, and the MCP server is registered. CoWork itself must be restarted to load the new MCP entry; its in-client tool discovery is not claimed as complete until after reload.
- Blender's compositor/tracking capabilities were checked through its build flags, but no shot-specific Blender VFX composite has yet been rendered and approved.
- The complete source-footage AI-selected Resolve multi-cut editorial pipeline remains a separate unfinished task.
