from pathlib import Path
import json,time,subprocess
base=Path(r"C:\Tools\Obscura\VideoProductionStudio")
root=Path(r"C:\davinci ai\_VideoProductionStudio\Morning")
reports=root/"12_Reports"
# Current process and socket status.
ps=r'''$pids=@(62804,52464); foreach($id in $pids){$p=Get-Process -Id $id -ErrorAction SilentlyContinue;if($p){Write-Output ("PID "+$id+" "+$p.ProcessName+" CPU="+[math]::Round($p.CPU,1)+" MEM="+[math]::Round($p.WorkingSet64/1MB,0)+"MB")}else{Write-Output ("PID "+$id+" EXITED")}}; Get-NetTCPConnection -State Listen -LocalPort 9876 -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort,OwningProcess | ConvertTo-Json'''
p=subprocess.run(["powershell.exe","-NoProfile","-Command",ps],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=30)
runtime={"process_and_socket":p.stdout,"stderr":p.stderr,"exit":p.returncode}
note=base/"vault"/"04-Workflow-SOPs"/"RIFE and Video2X VFX Workflow.md"
note.parent.mkdir(parents=True,exist_ok=True)
note.write_text("""# VFX Tools and Interpolation Workflow

Updated: 2026-11-17

## Verified open VFX components

### ComfyUI RIFE 4.26
- Official Comfy-Org Frame-Interpolation checkpoint is installed at ComfyUI/models/frame_interpolation/rife_v4.26.safetensors.
- SHA-256: 151874592c877740e5db11522f4514df569eeafb0a0fcb2696f16e9e8d317c94.
- ComfyUI built-in FrameInterpolationModelLoader + FrameInterpolate completed a 2x interpolation test from a 4-second 1280x720/30fps clip, output 7.9667 seconds at 30fps with slowed audio; FFmpeg full decode passed.
- Reusable MCP: tools/rife_slow_motion.py exposes rife_slow_motion with per-shot max 6 sec, source preservation.

### Video2X 6.4.0
- Official Windows portable release installed, archive SHA-256 0337b6dcae2bad2fd13e43fbdb73ef728d2f6289f37cc3617e87ac3a1a5cf793.
- Vulkan device enumeration identifies NVIDIA GeForce RTX 5070 Laptop GPU as device 1.
- RIFE v4.26 run produced a 60fps intermediate and a final 2x slow-motion MP4 with slowed source audio, 7.8333 seconds at 1280x720/30fps. FFprobe and full FFmpeg decode pass.
- Video2X exits with Windows access-violation code 0xC0000005 after it writes some valid outputs. The wrapper accepts a nonzero exit only after the output file exists, has expected metadata and fully decodes. Treat this as an application shutdown defect, not an unqualified success.
- RealESRGAN upscale trial did not produce a valid MP4; upscaling is NOT yet verified.

### Blender 5.2.4 LTS + MCP
- Blender 5.2.4 LTS portable installed at tools/blender-5.2.4-lts/blender-5.2.4-windows-x64/blender.exe.
- Archive checked against official Blender SHA-256 sidecar; exact SHA-256 bbd78f8931dc940444da4ff2983374930f9f5c092ae0e330588e9760bb9d967c.
- Headless app startup test passed: Cycles, CPU compositor, FFmpeg, video editor and movie tracking build flags are available.
- MCP for Blender 2.3.0 (MIT) installed into isolated tools/mcp-for-blender-venv, addon protocol v16 copied to the 5.2 user add-ons directory.
- blender-vfx is registered in the CoWork local MCP config at mcp/video-production-studio.local.json, localhost:9876 only, safe mode enabled. The addon socket handshake returns Blender 5.2.4 LTS and protocol 16.
- MCP stdio smoke test status is tracked in Morning/12_Reports/blender_mcp_smoke_test.json. Restart/reload CoWork OS to load the newly registered server.
- MCP server socket has no authentication: keep host bound to 127.0.0.1 and do not expose port 9876 to a network.

## NVIDIA VFX node fallback
NVIDIA's ComfyUI VFX nodes were registered but could not load proprietary NVVideoEffects.dll (NvVFX_CreateEffect code -11). The optional proprietary SDK is not required for RIFE; do not bypass NGC authentication.

## Production guardrails
- One GPU-heavy task at a time on the RTX 5070 8GB.
- Split footage by shot before frame interpolation; never interpolate across cuts.
- Do short ranges (up to 6 seconds per RIFE tool call); inspect occlusions, fast pans and motion artifacts.
- Preserve source audio and slow it to match 2x slow motion.
- Verify every final output with FFprobe and full FFmpeg decode.
- Do not apply unverified RealESRGAN upscaling to the Morning masters.
- Resolve remains the primary finishing NLE; Blender is an additional compositor/tracker/VSE tool, not a replacement.

## Upstream
- https://github.com/k4yt3x/video2x
- https://github.com/Comfy-Org/ComfyUI
- https://huggingface.co/Comfy-Org/Frame-Interpolation
- https://github.com/ahujasid/mcp-for-blender
- https://www.blender.org/download/releases/5-2/
""",encoding="utf-8")
readme=base/"README.md"
s=readme.read_text(encoding="utf-8")
if "Blender 5.2.4 LTS VFX" not in s:
 s+="\n## Blender 5.2.4 LTS VFX\n- Portable Blender 5.2.4 LTS is installed and passed headless startup capability checks for Cycles, FFmpeg, Compositor and Movie Tracking.\n- MCP for Blender 2.3.0 is installed in an isolated venv, add-on protocol 16 is installed, and the local Blender add-on socket responds on 127.0.0.1:9876.\n- CoWork local config has blender-vfx, safe mode enabled and localhost-only binding. Restart CoWork OS to load this server.\n"
 readme.write_text(s,encoding="utf-8")
summary={
 "rife":{"model":"rife_v4.26.safetensors","sha256":"151874592c877740e5db11522f4514df569eeafb0a0fcb2696f16e9e8d317c94","comfy_sample":"Morning_RIFE_SlowMotion_2x.mp4","decode_verified":True},
 "video2x":{"version":"6.4.0","sha256":"0337b6dcae2bad2fd13e43fbdb73ef728d2f6289f37cc3617e87ac3a1a5cf793","vulkan_device":"NVIDIA GeForce RTX 5070 Laptop GPU (index 1)","sample":"Morning_Video2X_RIFE_Validation_2xSlowMotion_Video2X.mp4","sample_duration_s":7.833333,"sample_resolution":"1280x720","sample_fps":"30/1","audio":"AAC 48kHz stereo slowed 0.5x","full_decode_pass":True,"process_exit_warning":"0xC0000005 after valid output produced","realesrgan_upscale":"failed/unverified; do not use"},
 "blender":{"version":"5.2.4 LTS","archive_sha256":"bbd78f8931dc940444da4ff2983374930f9f5c092ae0e330588e9760bb9d967c","headless_test":"passed, cycles/compositor/ffmpeg/movie tracking supported","mcp_package":"mcp-for-blender 2.3.0 MIT","addon_protocol":16,"addon_socket":"127.0.0.1:9876 handshake verified, Blender 5.2.4 LTS","mcp_config":"CoWork local config blender-vfx registered, safe-mode on; user must reload CoWork OS"},
 "runtime":runtime,
 "completed_at":time.strftime("%Y-%m-%dT%H:%M:%S")
}
(reports/"vfx_repair_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
vaultlog=base/"vault"/"06-Test-Reports";vaultlog.mkdir(parents=True,exist_ok=True)
vaultnote=vaultlog/"Morning VFX Integration Validation.md"
vaultnote.write_text("""# Morning VFX Integration Validation

Date: 2026-11-17

- ComfyUI RIFE 4.26: passed 2x slow-motion sample with matching audio and full decode.
- Video2X 6.4.0: detected discrete NVIDIA RTX 5070 Vulkan device and produced 2x RIFE output; final output verified with FFprobe and full decode. Process exits with Windows access-violation warning after output. RealESRGAN test failed; do not rely on that feature until retested.
- Blender 5.2.4 LTS: archive verified against official checksum; headless API startup passed with Cycles, compositor, FFmpeg and Movie Tracking support.
- MCP for Blender 2.3.0: add-on protocol 16 installed; add-on socket handshake returned Blender 5.2.4 LTS. CoWork local MCP config updated to localhost-only with safe mode enabled; reload CoWork OS to load it.
- NVIDIA Video Effects SDK runtime was unavailable, so open RIFE is the replacement path.
- Full report: Morning/12_Reports/vfx_repair_summary.json.
""",encoding="utf-8")
print(json.dumps({"note":str(note),"readme_updated":str(readme),"summary":str(reports/"vfx_repair_summary.json"),"vault_validation_note":str(vaultnote),"runtime":runtime},indent=2))
