from pathlib import Path
import shutil,time
p=Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\rife_slow_motion.py")
s=p.read_text(encoding="utf-8")
backup=p.with_name("rife_slow_motion.py.bak_"+time.strftime("%Y%m%d_%H%M%S"))
shutil.copy2(p,backup)
insert=r'''

VIDEO2X = Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\video2x-6.4.0\video2x.exe")

def video2x_slow_motion(source, start_s, duration_s, output_name=None, width=1280, height=720, fps=30, factor=2):
    """Vulkan RIFE 4.26 slow motion. Accept a non-zero Video2X exit only if output is valid and fully decodes."""
    src = safe_source(source)
    if factor != 2:
        raise ValueError("This validated Video2X preset supports 2x interpolation only.")
    if duration_s <= 0 or duration_s > 6:
        raise ValueError("Choose one shot between 0.1 and 6.0 seconds.")
    if not VIDEO2X.exists():
        raise FileNotFoundError("Video2X 6.4.0 is not installed.")
    if http_get("/queue").get("queue_running") or http_get("/queue").get("queue_pending"):
        raise RuntimeError("ComfyUI has an active queue; serialize GPU work before Video2X.")
    srcmeta = probe(src)
    srcdur = float(srcmeta["format"]["duration"])
    if start_s < 0 or start_s + duration_s > srcdur:
        raise ValueError("Requested source range exceeds media duration.")
    report_id = uuid.uuid4().hex[:10]
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", output_name or (src.stem + "_Video2X_RIFE"))[:80]
    temp_dir = OUTDIR / "_working" / report_id
    temp_dir.mkdir(parents=True, exist_ok=True)
    input_file = temp_dir / "shot_input.mp4"
    interpolation_file = temp_dir / "rife_60fps.mp4"
    clip_cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-ss", str(start_s), "-i", str(src),
                "-t", str(duration_s), "-map", "0:v:0", "-vf",
                f"fps={fps},scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
                "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", "-y", str(input_file)]
    run(clip_cmd, 240)
    command = [str(VIDEO2X), "-i", str(input_file), "-o", str(interpolation_file), "-m", "2",
               "-p", "rife", "--rife-model", "rife-v4.26", "-d", "1", "-c", "libx264",
               "-e", "crf=17", "-e", "preset=fast"]
    proc = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    if not interpolation_file.exists() or interpolation_file.stat().st_size < 100000:
        raise RuntimeError("Video2X failed to produce an output file; exit="+str(proc.returncode)+"; "+proc.stderr[-2000:])
    interpolated_probe = probe(interpolation_file)
    decode = subprocess.run([FFMPEG, "-hide_banner", "-v", "error", "-i", str(interpolation_file), "-f", "null", "-"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    if decode.returncode != 0:
        raise RuntimeError("Video2X output failed FFmpeg decode: "+decode.stderr[-2000:])
    final = OUTDIR / (stem + "_2xSlowMotion_Video2X.mp4")
    has_audio = any(x.get("codec_type") == "audio" for x in srcmeta.get("streams", []))
    if has_audio:
        merge = [FFMPEG, "-hide_banner", "-loglevel", "error", "-i", str(interpolation_file),
                 "-ss", str(start_s), "-t", str(duration_s), "-i", str(src),
                 "-filter_complex", "[0:v]setpts=2.0*PTS[v];[1:a]atempo=0.5[a]",
                 "-map", "[v]", "-map", "[a]", "-r", str(fps), "-fps_mode", "cfr",
                 "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
                 "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", "-y", str(final)]
    else:
        merge = [FFMPEG, "-hide_banner", "-loglevel", "error", "-i", str(interpolation_file),
                 "-vf", "setpts=2.0*PTS", "-r", str(fps), "-fps_mode", "cfr",
                 "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
                 "-movflags", "+faststart", "-y", str(final)]
    run(merge, 240)
    final_probe = probe(final)
    final_decode = subprocess.run([FFMPEG, "-hide_banner", "-v", "error", "-i", str(final), "-f", "null", "-"],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    if final_decode.returncode != 0:
        raise RuntimeError("Final Video2X slow-motion output failed FFmpeg decode: "+final_decode.stderr[-2000:])
    data = {
        "status": "completed_with_process_exit_warning" if proc.returncode != 0 else "completed",
        "method": "Video2X 6.4.0 / Vulkan RIFE 4.26 on NVIDIA RTX 5070",
        "source": str(src), "source_range": {"start_s": start_s, "duration_s": duration_s},
        "model": "rife-v4.26", "gpu_index": 1, "fps": fps, "resolution": [width, height],
        "factor": factor, "audio_slowed": has_audio, "video2x_exit_code": proc.returncode,
        "video2x_stdout": proc.stdout[-3000:], "video2x_stderr": proc.stderr[-3000:],
        "interpolation_probe": interpolated_probe, "interpolation_decode_pass": True,
        "final_output": str(final), "final_bytes": final.stat().st_size,
        "final_probe": final_probe, "final_decode_pass": True,
        "created_at": datetime.now().astimezone().isoformat()
    }
    report = OUTDIR / (stem + "_Video2X_SlowMotion.json")
    report.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data

'''
if "def video2x_slow_motion(" not in s:
 s=s.replace("def mcp_main():",insert+"\ndef mcp_main():",1)
s=s.replace('"video2x_available":exe.exists()','"video2x_available":exe.exists()',1)
# add Vulkan devices to capabilities with bounded runtime and parsed text
old='''      "video2x_available":exe.exists()
    }'''
new='''      "video2x_available":exe.exists(),
      "video2x_gpu_devices":(subprocess.run([str(exe),"--list-devices"],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=30).stdout if exe.exists() else "")
    }'''
if old in s:s=s.replace(old,new,1)
toolneedle='''      {"name":"rife_slow_motion","description":"Create a verified 2x slow-motion version of one source shot using ComfyUI RIFE 4.26. Keep each range to 6 seconds or less; source originals are never overwritten.","inputSchema":{"type":"object","properties":{"source":{"type":"string"},"start_s":{"type":"number","minimum":0},"duration_s":{"type":"number","exclusiveMinimum":0,"maximum":6},"output_name":{"type":"string"},"width":{"type":"integer","enum":[854,1280,1920]},"height":{"type":"integer","enum":[480,720,1080]}},"required":["source","start_s","duration_s"],"additionalProperties":False}}
'''
addition=toolneedle+'''      ,{"name":"video2x_rife_slow_motion","description":"Create shot-level 2x slow motion with Video2X 6.4.0 Vulkan RIFE 4.26 on the RTX 5070. The process exit can be non-zero after writing an MP4; this tool accepts it only if the output passes FFprobe and a full FFmpeg decode. Max 6 seconds.","inputSchema":{"type":"object","properties":{"source":{"type":"string"},"start_s":{"type":"number","minimum":0},"duration_s":{"type":"number","exclusiveMinimum":0,"maximum":6},"output_name":{"type":"string"},"width":{"type":"integer","enum":[854,1280,1920]},"height":{"type":"integer","enum":[480,720,1080]}},"required":["source","start_s","duration_s"],"additionalProperties":False}}
'''
if toolneedle in s and "video2x_rife_slow_motion" not in s:s=s.replace(toolneedle,addition,1)
dispatch='''                elif name=="rife_slow_motion":data=slow_motion(a["source"],float(a["start_s"]),float(a["duration_s"]),a.get("output_name"),int(a.get("width",1280)),int(a.get("height",720)))
                else:raise ValueError("Unknown tool: "+str(name))'''
dispatchnew='''                elif name=="rife_slow_motion":data=slow_motion(a["source"],float(a["start_s"]),float(a["duration_s"]),a.get("output_name"),int(a.get("width",1280)),int(a.get("height",720)))
                elif name=="video2x_rife_slow_motion":data=video2x_slow_motion(a["source"],float(a["start_s"]),float(a["duration_s"]),a.get("output_name"),int(a.get("width",1280)),int(a.get("height",720)))
                else:raise ValueError("Unknown tool: "+str(name))'''
if dispatch in s:s=s.replace(dispatch,dispatchnew,1)
p.write_text(s,encoding="utf-8")
print("Patched Video2X RIFE MCP; backup="+str(backup))
