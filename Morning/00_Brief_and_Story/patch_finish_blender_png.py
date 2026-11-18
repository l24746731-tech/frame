from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\finish_cinematic_v3.py")
s=p.read_text(encoding="utf-8")
old='''    p=run([str(blender),"--background","--factory-startup","--python",str(blscript),"--",title,subtitle,str(out),accent],timeout=900)
    log("BLENDER_TITLE "+name+" exit="+str(p.returncode)+" "+p.stdout[-1400:]+" "+p.stderr[-1400:])
    titles.append(out if p.returncode==0 and out.exists() and out.stat().st_size>400000 else None)'''
new='''    p=run([str(blender),"--background","--factory-startup","--python",str(blscript),"--",title,subtitle,str(out),accent],timeout=900)
    frame_dir=Path(os.path.splitext(str(out))[0]+"_frames")
    frames=frame_dir/"frame_%04d.png"
    ffmpeg=Path(r"C:\\Users\\AMITH REDDY YANALA\\AppData\\Local\\Microsoft\\WinGet\\Links\\ffmpeg.exe")
    enc=None
    if p.returncode==0 and (frame_dir/"frame_0001.png").exists():
        enc=run([str(ffmpeg),"-hide_banner","-loglevel","error","-framerate","24","-start_number","1","-i",str(frames),
                 "-vf","setsar=1,format=yuv420p","-r","24","-fps_mode","cfr","-c:v","libx264",
                 "-preset","medium","-crf","17","-movflags","+faststart","-y",str(out)],timeout=300)
    log("BLENDER_TITLE "+name+" blender_exit="+str(p.returncode)+" encode_exit="+str(enc.returncode if enc else None)+
        " frames="+str(len(list(frame_dir.glob("*.png"))) if frame_dir.exists() else 0)+
        " stdout="+p.stdout[-900:]+" stderr="+p.stderr[-900:]+
        " encode="+(enc.stderr[-1200:] if enc else "no PNG sequence"))
    titles.append(out if enc and enc.returncode==0 and out.exists() and out.stat().st_size>400000 else None)'''
if old not in s:raise SystemExit("Exact Blender render wrapper block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("FINISH_SCRIPT_PATCHED")
