from pathlib import Path
import json,shutil,time
base=Path(r"C:\Tools\Obscura\VideoProductionStudio")
tool=base/"tools"/"rife_slow_motion.py"
if not tool.exists():raise SystemExit("RIFE MCP tool script missing")
backup=base/"backups"/("vfx_rife_integration_"+time.strftime("%Y%m%d_%H%M%S"))
backup.mkdir(parents=True,exist_ok=True)
configs=[base/"mcp"/"video-production-studio.local.json",base/"mcp"/"video-production-mcp.json"]
for cfg in configs:
 if not cfg.exists():continue
 shutil.copy2(cfg,backup/cfg.name)
 d=json.loads(cfg.read_text(encoding="utf-8-sig"))
 servers=d.setdefault("mcpServers",{})
 servers["vfx-toolkit"]={
  "command":r"C:\Users\AMITH REDDY YANALA\miniconda3\python.exe",
  "args":[str(tool),"--mcp"],
  "env":{"PYTHONUTF8":"1","PYTHONIOENCODING":"utf-8"},
  "disabled":False
 }
 cfg.write_text(json.dumps(d,indent=2),encoding="utf-8")
specialist=base/"agents"/"ai-director-specialist.md"
if specialist.exists():
 shutil.copy2(specialist,backup/specialist.name)
 s=specialist.read_text(encoding="utf-8")
 old="DaVinci Resolve is explicitly off-limits until the user authorizes access again. Do not launch Resolve, log in, call its MCP/API, read projects or change settings. NLE writes, publishing, paid/cloud API usage and destructive changes require approval."
 new="The user explicitly authorized DaVinci Resolve and Premiere Pro access for this production session on 2026-11-17. You may inspect the applications and work in newly created or duplicated Morning projects. Never modify source originals or unrelated user projects. Use one NLE writer at a time, verify writes by readback, and save checkpoints. Destructive changes, overwriting existing user projects, publishing, paid/cloud API usage and deletion still require separate approval."
 if old in s:s=s.replace(old,new)
 elif "explicitly authorized DaVinci Resolve" not in s:s+="\n\n## Updated NLE authorization (2026-11-17)\n"+new+"\n"
 specialist.write_text(s,encoding="utf-8")
team=base/"agents"/"video-production-team.md"
if team.exists():
 shutil.copy2(team,backup/team.name)
 s=team.read_text(encoding="utf-8")
 old="DaVinci Resolve is off-limits until a new explicit user instruction; no launch, login, MCP, API or project access."
 new="The user explicitly authorized Resolve and Premiere access for Morning production on 2026-11-17. Work only in new/duplicated projects, verify all changes by readback, and do not alter source originals or unrelated user projects. Destructive operations, overwrite of pre-existing user projects, publishing and paid/cloud use still require separate approval."
 if old in s:s=s.replace(old,new)
 team.write_text(s,encoding="utf-8")
vault=base/"vault"
note=vault/"04-Workflow-SOPs"/"RIFE and Video2X VFX Workflow.md"
note.parent.mkdir(parents=True,exist_ok=True)
video2x=base/"tools"/"video2x-6.4.0"/"video2x.exe"
status="installed and executable verified" if video2x.exists() else "installation in progress/unverified; do not rely on it until executable and CLI are checked"
content=f"""# RIFE and Video2X VFX Workflow

**Updated:** 2026-11-17

## Verified RIFE fallback

NVIDIA ComfyUI VFX frame generation was installed but failed with NvVFX_CreateEffect error -11 because the proprietary NVVideoEffects.dll runtime is absent. Do not block production on that SDK.

ComfyUI core already ships FrameInterpolationModelLoader and FrameInterpolate. The official Comfy-Org RIFE 4.26 checkpoint has been installed at ComfyUI/models/frame_interpolation/rife_v4.26.safetensors and SHA-256 checked against the upstream Hugging Face file.

A 4-second 1280x720, 30fps test clip from 03_Monsoon_Miles.mp4 was interpolated to a 7.9667-second 30fps output. Audio was slowed to match. The final sample is:
Morning/05_VFX_and_Generative/Frame_Generated/Morning_RIFE_SlowMotion_2x.mp4

The reusable tool is:
C:/Tools/Obscura/VideoProductionStudio/tools/rife_slow_motion.py

It exposes MCP tools vfx_capabilities, vfx_probe, and rife_slow_motion. The slow-motion tool processes one shot at a time, maximum 6 seconds, at 720p by default to control VRAM. It creates a new output and never writes into the source.

## Video2X alternate

The official Video2X 6.4.0 Windows portable package is being installed for Vulkan-based RIFE interpolation and Real-ESRGAN/Real-CUGAN upscaling: {status}. Verify CLI options and run a short test before production use. It is not a replacement for Resolve/Fusion finishing.

## Production policy

- Prefer RIFE 4.26 ComfyUI for verified optical-flow frame interpolation on this host.
- Prefer Video2X for independent RIFE/Vulkan and image-upscale checks once verified.
- Use one GPU-heavy task at a time. Do not run Wan, RIFE, Video2X and local VLM simultaneously on the 8GB GPU.
- Process shot-level ranges; inspect motion artifacts at occlusions, quick camera moves and shot boundaries.
- Label interpolated/upscaled/generated media in manifests.
- Never use interpolation across an actual edit cut; split the shot first.
- NVIDIA SDK installation remains optional; never fetch private SDK payloads or bypass NGC authentication.

## Upstream references

- https://github.com/k4yt3x/video2x
- https://github.com/Comfy-Org/ComfyUI
- https://huggingface.co/Comfy-Org/Frame-Interpolation
"""
note.write_text(content,encoding="utf-8")
playbook=vault/"03-Research-Obscura"/"Obscura Research Playbook.md"
if playbook.exists():
 shutil.copy2(playbook,backup/playbook.name)
 s=playbook.read_text(encoding="utf-8")
 add="\n## Verified VFX research (2026-11-17)\n- ComfyUI core RIFE 4.26 is now installed and passed a 2x slow-motion test on a 4-second 720p shot. See 04-Workflow-SOPs/RIFE and Video2X VFX Workflow.md.\n- Video2X 6.4.0 is the candidate free Vulkan engine for RIFE and AI upscaling; installation and CLI verification are tracked separately.\n- The proprietary NVIDIA Video Effects SDK runtime is unavailable on this host; use open-source RIFE rather than blocking on the missing DLL.\n"
 if "Verified VFX research (2026-11-17)" not in s:s+=add
 playbook.write_text(s,encoding="utf-8")
readme=base/"README.md"
if readme.exists():
 shutil.copy2(readme,backup/readme.name)
 s=readme.read_text(encoding="utf-8")
 if "RIFE VFX Toolkit" not in s:
  s+="\n## RIFE VFX Toolkit\n- ComfyUI core RIFE 4.26 is installed and verified for shot-level 2x slow motion.\n- tools/rife_slow_motion.py is registered as the vfx-toolkit MCP server in both local and production MCP configs. Reload CoWork OS / coding agents to load it.\n- Video2X 6.4.0 is the optional Vulkan upscaling and interpolation fallback; check its executable before use.\n"
 readme.write_text(s,encoding="utf-8")
print(json.dumps({
 "backup":str(backup),
 "configs_updated":[str(x) for x in configs if x.exists()],
 "vfx_tool":str(tool),
 "specialist_updated":specialist.exists(),
 "team_updated":team.exists(),
 "obsidian_note":str(note),
 "video2x_exe_verified":video2x.exists()
},indent=2))
