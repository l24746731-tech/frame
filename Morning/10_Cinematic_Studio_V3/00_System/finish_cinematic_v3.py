import os,sys,json,subprocess,time,importlib.util,traceback,xml.etree.ElementTree as ET
from pathlib import Path
from fractions import Fraction
from datetime import datetime
from PIL import Image,ImageDraw
ROOT=Path(r"C:\davinci ai")
MORNING=ROOT/"_VideoProductionStudio"/"Morning"
BASE=MORNING/"10_Cinematic_Studio_V3"
SYS=BASE/"00_System";VFX=BASE/"02_VFX_Assets"/"Blender_Title_Sequences"
LONG=BASE/"03_Master_Exports"/"Longform_16x9_Final"
SHORT=BASE/"03_Master_Exports"/"Shorts_9x16_Final"
for p in [LONG,SHORT,VFX,BASE/"04_NLE_Interchange"/"DaVinci_Resolve",BASE/"04_NLE_Interchange"/"Adobe_Premiere_Pro_2020",BASE/"05_QC"/"Review_Frames",BASE/"06_Reports"]:p.mkdir(parents=True,exist_ok=True)
REPORT=BASE/"06_Reports"/"v3_final_finish_report.json"
def log(s):
    with open(BASE/"06_Reports"/"v3_final_finish.log","a",encoding="utf-8") as f:f.write(str(s)+"\n")
    print(s,flush=True)
def run(cmd,timeout=1200):
    return subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
def sha(p):
    import hashlib
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(4*1024*1024),b""):h.update(b)
    return h.hexdigest()
# 1. Render actual Blender 5.2.4 topographic title cards using the corrected engine enum.
blender=Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\blender-5.2.4-lts\blender-5.2.4-windows-x64\blender.exe")
blscript=SYS/"blender_topographic_titles.py"
titles=[]
for title,subtitle,name,accent in [
 ("THE WAY TO THE CLOUDS","GUWAHATI  /  MEGHALAYA","V3_Title_Cloud_Country","teal"),
 ("MONSOON MILES","ROADS  /  RAIN  /  MOUNTAIN AIR","V3_Title_Monsoon_Miles","amber")]:
    out=VFX/(name+".mp4")
    if out.exists() and out.stat().st_size>400000:
        titles.append(out);continue
    if not blender.exists() or not blscript.exists():
        titles.append(None);continue
    p=run([str(blender),"--background","--factory-startup","--python",str(blscript),"--",title,subtitle,str(out),accent],timeout=900)
    frame_dir=Path(os.path.splitext(str(out))[0]+"_frames")
    frames=frame_dir/"frame_%04d.png"
    ffmpeg=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")
    enc=None
    if p.returncode==0 and (frame_dir/"frame_0001.png").exists():
        enc=run([str(ffmpeg),"-hide_banner","-loglevel","error","-framerate","24","-start_number","1","-i",str(frames),
                 "-vf","setsar=1,format=yuv420p","-r","24","-fps_mode","cfr","-c:v","libx264",
                 "-preset","medium","-crf","17","-movflags","+faststart","-y",str(out)],timeout=300)
    log("BLENDER_TITLE "+name+" blender_exit="+str(p.returncode)+" encode_exit="+str(enc.returncode if enc else None)+
        " frames="+str(len(list(frame_dir.glob("*.png"))) if frame_dir.exists() else 0)+
        " stdout="+p.stdout[-900:]+" stderr="+p.stderr[-900:]+
        " encode="+(enc.stderr[-1200:] if enc else "no PNG sequence"))
    titles.append(out if enc and enc.returncode==0 and out.exists() and out.stat().st_size>400000 else None)
# import original renderer module
renderer=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\render_morning_v2.py")
spec=importlib.util.spec_from_file_location("morning_renderer_v3_finish",renderer)
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
m.OUT_LONG=LONG;m.OUT_SHORT=SHORT
m.TITLES=SYS/"titles";m.TITLES.mkdir(exist_ok=True)
m.LUTDIR=SYS/"creative_luts";m.LUTDIR.mkdir(exist_ok=True)
m.LOGS=BASE/"06_Reports"/"ffmpeg_logs";m.LOGS.mkdir(exist_ok=True)
m.STYLE.update({
 "cinematic":"eq=contrast=1.065:brightness=0.004:saturation=1.035,colorbalance=rs=0.014:gs=0.003:bs=-0.012:rm=0.009:gm=0.002:bm=-0.006,curves=all='0/0.010 0.22/0.205 0.50/0.515 0.78/0.805 1/0.988',vignette=PI/9,unsharp=5:5:0.18:3:3:0.06,noise=alls=1.0:allf=t",
 "adventure":"eq=contrast=1.095:brightness=0.003:saturation=1.105,colorbalance=rs=0.006:gs=0.009:bs=0.021:rm=0.020:gm=0.004:bm=-0.013,curves=all='0/0.008 0.20/0.18 0.50/0.52 0.80/0.83 1/0.992',vignette=PI/8,unsharp=5:5:0.22:3:3:0.08",
 "social":"eq=contrast=1.08:brightness=0.008:saturation=1.08,colorbalance=rs=0.009:gs=0.007:bs=-0.005,vignette=PI/9"
})
old_title_filter=m.title_filter
def new_title_filter(edit,seg_index,seg_dur,first=False,last=False):
    if edit.get("blender_intro") and first and seg_index==0:return ""
    return old_title_filter(edit,seg_index,seg_dur,first=first,last=last)
m.title_filter=new_title_filter

# Load the saved V3 creative plans, add the Blender-generated title sequences where available.
edits=json.loads((BASE/"01_Edit_Decisions"/"V3_edit_decisions.json").read_text(encoding="utf-8"))
title_by_edit={"V3_01_Between_Clouds_Directors_Cut":titles[0],"V3_02_Monsoon_Miles_Adventure_Cut":titles[1],
               "V3_S01_Cloud_Country_Short":titles[0],"V3_S02_Monsoon_In_Motion_Short":titles[1]}
final_edits=[]
for e in edits:
    e=dict(e);oldid=e["id"]
    if oldid not in title_by_edit:continue
    titleclip=title_by_edit[oldid]
    if titleclip:
        rel=str(titleclip.resolve().relative_to(ROOT.resolve())).replace("/","\\")
        e["segments"]=[m.V(rel,0,3.0)]+e["segments"]
        e["blender_intro"]=True
    e["id"]="FINAL_"+oldid
    e["crossfade"]=0.38 if e["type"]=="long" else 0.16
    final_edits.append(e)

# Build a consistent portrait pipeline with AVTB normalization before xfade.
def portrait_segment_filter(seg,idx,edit,meta,first,last,output_dur):
    W,H,FPS=edit["width"],edit["height"],edit["fps"]
    if seg["kind"]=="video" and meta.get("transfer")=="arib-std-b67":
        color=("zscale=transferin=arib-std-b67:primariesin=bt2020:matrixin=bt2020nc:rangein=tv:transfer=linear:npl=203,"
               "format=gbrpf32le,zscale=primaries=bt709,tonemap=hable:desat=2,"
               "zscale=transfer=bt709:primaries=bt709:matrix=bt709:range=tv,format=yuv420p")
    else:color="format=yuv420p"
    tag=str(idx)
    filters=[
      f"[{idx}:v]{color},split=2[bg{tag}][fg{tag}]",
      f"[bg{tag}]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=24:12,eq=brightness=-0.23:saturation=0.76[bgf{tag}]",
      f"[fg{tag}]scale={W}:{H}:force_original_aspect_ratio=decrease[fgf{tag}]",
      f"[bgf{tag}][fgf{tag}]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={FPS},format=yuv420p,{m.STYLE[edit['style']]},settb=AVTB,setpts=PTS-STARTPTS,trim=duration={output_dur:.4f}[v{idx}]"
    ]
    title=m.title_filter(edit,idx,output_dur,first=first,last=last)
    if title:filters[-1]=filters[-1].replace(f"[v{idx}]",","+title+f"[v{idx}]")
    return ";".join(filters)

# Preflight selected sources.
preflight={}
for e in final_edits:
    for s in e["segments"]:
        src=m.find_asset(s)
        if src.exists() and s["kind"]=="video" and str(src) not in preflight:
            preflight[str(src)]=m.probe_video(src)
m.make_luts()
results=[]
for e in final_edits:
    m.OUT_LONG=LONG if e["type"]=="long" else LONG
    m.OUT_SHORT=SHORT
    if e["type"]=="short":m.segment_filter=portrait_segment_filter
    else:m.segment_filter=renderer_module_segment_filter if False else m.segment_filter # long path is the stock renderer
    log("FINAL_RENDER_START "+e["id"])
    res=m.render_edit(e,preflight,force=True)
    results.append(res);log("FINAL_RENDER_RESULT "+json.dumps(res,ensure_ascii=False))
    if not res.get("ok"):raise RuntimeError("Final render failed "+e["id"]+": "+json.dumps(res,ensure_ascii=False))
    if e["type"]=="long":m.segment_filter=old_segment_filter if False else m.segment_filter
# Restore original segment filter for a later script/session.
# Render report and QC.
ff=m.FF;fp=m.FP;qc=[]
for row in results:
    path=Path(row["path"])
    probe=run([str(fp),"-v","error","-show_entries","format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,color_primaries,color_transfer,color_space,sample_rate,channels","-of","json",str(path)],90)
    d=json.loads(probe.stdout);v=next(x for x in d["streams"] if x.get("codec_type")=="video");a=next((x for x in d["streams"] if x.get("codec_type")=="audio"),None)
    dec=run([str(ff),"-hide_banner","-v","error","-i",str(path),"-f","null","-"],900)
    dur=float(d.get("format",{}).get("duration",0));frames=[]
    for i,frac in enumerate((0.12,0.38,0.64,0.88),1):
        jpg=BASE/"05_QC"/"Review_Frames"/(path.stem+f"_f{i}.jpg")
        run([str(ff),"-hide_banner","-loglevel","error","-ss",str(dur*frac),"-i",str(path),"-frames:v","1","-vf","scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2","-q:v","4","-y",str(jpg)],90)
        if jpg.exists():frames.append(str(jpg))
    qc.append({"file":str(path),"bytes":path.stat().st_size,"duration_s":dur,"resolution":[v.get("width"),v.get("height")],
      "fps":v.get("avg_frame_rate"),"video_codec":v.get("codec_name"),"audio_codec":a.get("codec_name") if a else None,
      "audio_present":bool(a),"full_decode_pass":dec.returncode==0 and not dec.stderr.strip(),
      "color_tags":{"primaries":v.get("color_primaries"),"transfer":v.get("color_transfer"),"matrix":v.get("color_space")},
      "review_frames":frames})
pass_qc=all(x["full_decode_pass"] and x["audio_present"] for x in qc)
(BASE/"05_QC"/"v3_final_full_qc.json").write_text(json.dumps(qc,indent=2),encoding="utf-8")
# FCPXML source edit timelines (title video is a media source clip, not a flattened master).
def write_fcpxml(e):
    out=BASE/"04_NLE_Interchange"/"DaVinci_Resolve"/(e["id"]+".fcpxml")
    fps=e["fps"];root=ET.Element("fcpxml",{"version":"1.10"});res=ET.SubElement(root,"resources")
    ET.SubElement(res,"format",{"id":"r1","name":f"FFVideoFormat{e['width']}x{e['height']}p{fps}","frameDuration":f"1/{fps}s","width":str(e["width"]),"height":str(e["height"]),"colorSpace":"1-1-1 (Rec. 709)"})
    refmap={};rid=2
    for s in e["segments"]:
        file=m.find_asset(s).resolve();key=str(file).casefold()
        if key not in refmap:
            refmap[key]=f"r{rid}";rid+=1
            md=preflight.get(str(file),{})
            duration=md.get("duration",max(10,float(s["duration"])+2))
            asset=ET.SubElement(res,"asset",{"id":refmap[key],"name":file.name,"start":"0s","duration":f"{max(duration,float(s['duration'])):.6f}s","hasVideo":"1","format":"r1","hasAudio":"1" if md.get("audio") else "0"})
            ET.SubElement(asset,"media-rep",{"kind":"original-media","src":file.as_uri()})
    lib=ET.SubElement(root,"library");ev=ET.SubElement(lib,"event",{"name":e["id"]});proj=ET.SubElement(ev,"project",{"name":e["title"]})
    seq=ET.SubElement(proj,"sequence",{"format":"r1","duration":f"{sum(s['duration'] for s in e['segments']):.6f}s","tcStart":"0s","tcFormat":"NDF","audioLayout":"stereo","audioRate":"48k"})
    spine=ET.SubElement(seq,"spine");off=0.0
    for s in e["segments"]:
        file=m.find_asset(s).resolve();attrs={"name":file.name,"ref":refmap[str(file).casefold()],"offset":f"{off:.6f}s","start":f"{s.get('start',0):.6f}s","duration":f"{s['duration']:.6f}s"}
        ET.SubElement(spine,"asset-clip",attrs);off+=float(s["duration"])
    ET.indent(root,space="  ");ET.ElementTree(root).write(out,encoding="utf-8",xml_declaration=True)
    return out
fcpxml=[str(write_fcpxml(e)) for e in final_edits]
# XMEML for Premiere 2020.
def node(parent,tag,text=None,attrs=None):
    e=ET.SubElement(parent,tag,attrs or {})
    if text is not None:e.text=str(text)
    return e
def write_xmeml(e):
    fps=e["fps"];out=BASE/"04_NLE_Interchange"/"Adobe_Premiere_Pro_2020"/(e["id"]+".xml")
    root=ET.Element("xmeml",{"version":"5"});seq=ET.SubElement(root,"sequence",{"id":"sequence-1"})
    node(seq,"name",e["title"]);node(seq,"duration",round(sum(float(s["duration"]) for s in e["segments"])*fps))
    rate=node(seq,"rate");node(rate,"timebase",fps);node(rate,"ntsc","FALSE")
    media=node(seq,"media");video=node(media,"video");fmt=node(video,"format");sc=node(fmt,"samplecharacteristics")
    node(sc,"width",e["width"]);node(sc,"height",e["height"]);node(sc,"pixelaspectratio","square");node(sc,"fielddominance","none")
    vtrack=node(video,"track");atrack=node(node(media,"audio"),"track")
    offset=0;file_ids={}
    for idx,s in enumerate(e["segments"],1):
        path=m.find_asset(s).resolve();key=str(path).casefold()
        if key not in file_ids:file_ids[key]="file-"+str(len(file_ids)+1)
        media_meta=preflight.get(str(path),{})
        srcdur=int(round(float(s["duration"])*float(s.get("speed",1.0))*fps))
        srcin=int(round(float(s.get("start",0))*fps));srcout=srcin+srcdur
        clip=ET.SubElement(vtrack,"clipitem",{"id":f"clipitem-{idx}"})
        node(clip,"name",path.name);node(clip,"enabled","TRUE");node(clip,"duration",round(float(s["duration"])*fps))
        cr=node(clip,"rate");node(cr,"timebase",fps);node(cr,"ntsc","FALSE")
        node(clip,"start",offset);node(clip,"end",offset+round(float(s["duration"])*fps));node(clip,"in",srcin);node(clip,"out",srcout)
        fnode=ET.SubElement(clip,"file",{"id":file_ids[key]});node(fnode,"name",path.name);node(fnode,"pathurl",path.as_uri())
        fr=node(fnode,"rate");node(fr,"timebase",fps);node(fr,"ntsc","FALSE")
        fmedia=node(fnode,"media");fv=node(fmedia,"video");vsc=node(fv,"samplecharacteristics")
        node(vsc,"width",media_meta.get("width",e["width"]));node(vsc,"height",media_meta.get("height",e["height"]))
        node(fmedia,"audio");link=node(clip,"link");node(link,"linkclipref",f"clipitem-{idx}");node(link,"mediatype","video")
        aclip=ET.SubElement(atrack,"clipitem",{"id":f"audio-{idx}"});node(aclip,"name",path.name);node(aclip,"enabled","TRUE")
        node(aclip,"duration",round(float(s["duration"])*fps))
        ar=node(aclip,"rate");node(ar,"timebase",fps);node(ar,"ntsc","FALSE")
        node(aclip,"start",offset);node(aclip,"end",offset+round(float(s["duration"])*fps));node(aclip,"in",srcin);node(aclip,"out",srcout)
        afile=ET.SubElement(aclip,"file",{"id":file_ids[key]});node(afile,"name",path.name);node(afile,"pathurl",path.as_uri())
        am=node(afile,"media");aa=node(am,"audio");asc=node(aa,"samplecharacteristics");node(asc,"samplerate",48000);node(asc,"depth",24)
        node(aclip,"sourcetrack");link=node(aclip,"link");node(link,"linkclipref",f"clipitem-{idx}");node(link,"mediatype","audio")
        offset+=round(float(s["duration"])*fps)
    ET.indent(root,space="  ");ET.ElementTree(root).write(out,encoding="utf-8",xml_declaration=True)
    return out
xmeml=[str(write_xmeml(e)) for e in final_edits]
report={"status":"PASS" if pass_qc else "QC_REVIEW_REQUIRED","workspace":str(BASE),"completed_at":datetime.now().astimezone().isoformat(),
 "blender_titles":[str(x) if x else None for x in titles],"renders":results,"qc":qc,"all_decode_and_audio_pass":pass_qc,
 "resolve_fcpxml":fcpxml,"premiere_xmeml":xmeml,"rife_insert":str(MORNING/"05_VFX_and_Generative"/"Frame_Generated"/"V3_Road_Reveal_RIFE_2xSlowMotion.mp4")}
REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
log("FINAL_FINISH_DONE "+json.dumps({"renders":len(results),"qc":pass_qc,"blender":[bool(x) for x in titles],"fcpxml":len(fcpxml),"xmeml":len(xmeml)}))
print(json.dumps(report,indent=2,ensure_ascii=False)[:30000])
