import os,sys,json,time,subprocess,shutil,importlib.util,hashlib,traceback,math,xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
from fractions import Fraction

ROOT=Path(r"C:\davinci ai")
WORK=ROOT/"_VideoProductionStudio"
MORNING=WORK/"Morning"
BASE=MORNING/"10_Cinematic_Studio_V3"
for d in ["00_System","01_Edit_Decisions","02_VFX_Assets/Blender_Title_Sequences","03_Master_Exports/Longform_16x9","03_Master_Exports/Shorts_9x16","04_NLE_Interchange/DaVinci_Resolve","04_NLE_Interchange/Adobe_Premiere_Pro_2020","05_QC/Review_Frames","06_Reports"]:
    (BASE/d).mkdir(parents=True,exist_ok=True)
REPORT=BASE/"06_Reports"/"v3_production_report.json"
LOG=BASE/"06_Reports"/"v3_build.log"
def log(s):
    with LOG.open("a",encoding="utf-8") as f:f.write(str(s)+"\n")
    print(s,flush=True)
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(4*1024*1024),b""):h.update(b)
    return h.hexdigest()
def run(cmd,timeout=900):
    return subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)

# Load the existing editorial/render engine without re-running its older batch.
renderer_path=MORNING/"00_Brief_and_Story"/"render_morning_v2.py"
spec=importlib.util.spec_from_file_location("morning_renderer_v3",renderer_path)
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)

LONG_OUT=BASE/"03_Master_Exports"/"Longform_16x9"
SHORT_OUT=BASE/"03_Master_Exports"/"Shorts_9x16"
VFX_OUT=BASE/"02_VFX_Assets"/"Blender_Title_Sequences"
m.OUT_LONG=LONG_OUT;m.OUT_SHORT=SHORT_OUT
m.TITLES=BASE/"00_System"/"titles";m.TITLES.mkdir(exist_ok=True)
m.LUTDIR=BASE/"00_System"/"creative_luts";m.LUTDIR.mkdir(exist_ok=True)
m.LOGS=BASE/"06_Reports"/"ffmpeg_logs";m.LOGS.mkdir(exist_ok=True)

# More restrained, film-oriented grades applied after the Rec.709 transform.
m.STYLE.update({
 "cinematic":"eq=contrast=1.065:brightness=0.004:saturation=1.035,colorbalance=rs=0.014:gs=0.003:bs=-0.012:rm=0.009:gm=0.002:bm=-0.006,curves=all='0/0.010 0.22/0.205 0.50/0.515 0.78/0.805 1/0.988',vignette=PI/9,unsharp=5:5:0.18:3:3:0.06,noise=alls=1.0:allf=t",
 "adventure":"eq=contrast=1.095:brightness=0.003:saturation=1.105,colorbalance=rs=0.006:gs=0.009:bs=0.021:rm=0.020:gm=0.004:bm=-0.013,curves=all='0/0.008 0.20/0.18 0.50/0.52 0.80/0.83 1/0.992',vignette=PI/8,unsharp=5:5:0.22:3:3:0.08",
 "social":"eq=contrast=1.08:brightness=0.008:saturation=1.08,colorbalance=rs=0.009:gs=0.007:bs=-0.005,vignette=PI/9"
})

# 1) Build restrained Blender-generated cartographic title sequences.
blender=Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\blender-5.2.4-lts\blender-5.2.4-windows-x64\blender.exe")
intro_script=BASE/"00_System"/"blender_topographic_titles.py"
intro_script.write_text(r'''
import bpy, math, sys, os
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
title=args[0] if len(args)>0 else "THE WAY TO THE CLOUDS"
subtitle=args[1] if len(args)>1 else "GUWAHATI  /  MEGHALAYA"
out=args[2] if len(args)>2 else r"C:\temp\blender_title.mp4"
accent_name=args[3] if len(args)>3 else "teal"
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
for db in (bpy.data.curves,bpy.data.meshes,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
    pass
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples=16
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
scene.render.fps=24;scene.frame_start=1;scene.frame_end=72
scene.render.image_settings.color_mode="RGB"
scene.render.image_settings.file_format="FFMPEG"
scene.render.ffmpeg.format="MPEG4";scene.render.ffmpeg.codec="H264"
scene.render.ffmpeg.constant_rate_factor="HIGH"
scene.render.filepath=out
scene.render.film_transparent=False
scene.view_settings.view_transform="Standard"
world=bpy.data.worlds.new("Studio Night World") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world=world;world.use_nodes=True
world.node_tree.nodes["Background"].inputs["Color"].default_value=(0.002,0.012,0.016,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.6
def emissive(name,color,strength):
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*color,1);mat.use_nodes=True
    nt=mat.node_tree;nt.nodes.clear();outn=nt.nodes.new("ShaderNodeOutputMaterial")
    em=nt.nodes.new("ShaderNodeEmission");em.inputs["Color"].default_value=(*color,1);em.inputs["Strength"].default_value=strength
    nt.links.new(em.outputs["Emission"],outn.inputs["Surface"])
    return mat,em
bgmat,_=emissive("Deep Teal Background",(0.004,0.028,0.034),1.0)
linecolor=(0.04,0.46,0.44) if accent_name=="teal" else (0.74,0.36,0.13)
linemat,_=emissive("Topographic Contours",linecolor,1.25)
brightmat,brightem=emissive("Title Ivory",(0.88,0.93,0.88),1.35)
accentmat,accentem=emissive("Accent",linecolor,1.6)
# Background plane
bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,-1.1))
plane=bpy.context.object;plane.name="Matte cartographic ground";plane.data.materials.append(bgmat)
# Topographic contour bands: irregular closed curves, animated with a small drift.
for ring in range(25):
    curve=bpy.data.curves.new("Contour_%02d"%ring,"CURVE");curve.dimensions="3D";curve.resolution_u=1
    curve.bevel_depth=0.009 if ring%4 else 0.014;curve.bevel_resolution=2
    spline=curve.splines.new("POLY");N=180;spline.points.add(N-1)
    radius=2.4+ring*0.31
    phase=ring*0.41
    for i in range(N):
        t=2*math.pi*i/(N-1)
        wobble=1+0.045*math.sin(3*t+phase)+0.024*math.sin(7*t-phase*0.7)
        x=radius*math.cos(t)*wobble
        y=radius*0.58*math.sin(t)*wobble+0.28*math.sin(2*t+phase)
        spline.points[i].co=(x,y,-0.15+0.003*ring,1)
    obj=bpy.data.objects.new("Contour line %02d"%ring,curve);scene.collection.objects.link(obj);obj.data.materials.append(linemat)
    obj.scale=(0.94,0.94,1);obj.keyframe_insert(data_path="scale",frame=1)
    obj.scale=(1.035,1.035,1);obj.keyframe_insert(data_path="scale",frame=72)
# Camera
camdata=bpy.data.cameras.new("Topographic Title Camera");cam=bpy.data.objects.new("Topographic Title Camera",camdata)
scene.collection.objects.link(cam);cam.location=(0,0,20);cam.rotation_euler=(0,0,0);camdata.type="ORTHO";camdata.ortho_scale=19
scene.camera=cam;camdata.ortho_scale=20.0;camdata.keyframe_insert(data_path="ortho_scale",frame=1)
camdata.ortho_scale=17.7;camdata.keyframe_insert(data_path="ortho_scale",frame=72)
def add_text(body,name,size,loc,mat,fontpath=None):
    cu=bpy.data.curves.new(name,"FONT");cu.body=body;cu.size=size;cu.align_x="CENTER";cu.align_y="CENTER";cu.space_character=1.08
    if fontpath and os.path.exists(fontpath):
        try:cu.font=bpy.data.fonts.load(fontpath)
        except:pass
    ob=bpy.data.objects.new(name,cu);scene.collection.objects.link(ob);ob.location=loc;ob.data.materials.append(mat)
    ob.scale=(0.94,0.94,0.94);ob.keyframe_insert(data_path="scale",frame=1)
    ob.scale=(1,1,1);ob.keyframe_insert(data_path="scale",frame=34)
    return ob
fontbold=r"C:\Windows\Fonts\segoeuib.ttf";fontreg=r"C:\Windows\Fonts\segoeui.ttf"
add_text("FIELD FILM  /  NORTH EAST INDIA","Eyebrow",0.25,(0,1.55,0.8),accentmat,fontreg)
add_text(title,"Main title",0.84,(0,0.30,0.8),brightmat,fontbold)
add_text(subtitle,"Subtitle",0.30,(0,-0.58,0.8),accentmat,fontreg)
# Thin editorial rules
for y in (1.12,-0.94):
    cu=bpy.data.curves.new("Editorial Rule","CURVE");cu.dimensions="3D";cu.bevel_depth=0.008
    sp=cu.splines.new("POLY");sp.points.add(1);sp.points[0].co=(-4.3,y,0.8,1);sp.points[1].co=(4.3,y,0.8,1)
    ob=bpy.data.objects.new("Editorial Rule",cu);scene.collection.objects.link(ob);ob.data.materials.append(accentmat)
# Small animated corner markers
for x in (-7.6,7.6):
    for y in (-3.9,3.9):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=0.045,location=(x,y,0.8))
        bpy.context.object.data.materials.append(accentmat)
# Lighting is not needed for emission materials, but provides a physically valid scene setup.
ld=bpy.data.lights.new("Soft top light","AREA");lo=bpy.data.objects.new("Soft top light",ld);scene.collection.objects.link(lo)
lo.location=(0,0,8);ld.energy=220;ld.shape="DISK";ld.size=10
scene.frame_set(1)
bpy.ops.render.render(animation=True)
print("BLENDER_TITLE_RENDERED",out,flush=True)
''',encoding="utf-8")

def blender_title(title,subtitle,name,accent):
    out=VFX_OUT/(name+".mp4")
    if out.exists() and out.stat().st_size>500000:return out
    if not blender.exists():return None
    p=run([str(blender),"--background","--factory-startup","--python",str(intro_script),"--",title,subtitle,str(out),accent],timeout=900)
    log("BLENDER "+name+" exit="+str(p.returncode)+" "+p.stdout[-1000:]+" "+p.stderr[-1000:])
    return out if p.returncode==0 and out.exists() and out.stat().st_size>500000 else None

# 2) RIFE frame interpolation of a genuine original camera shot for the adventure cut.
rife_tool=Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\rife_slow_motion.py")
rife_out=MORNING/"05_VFX_and_Generative"/"Frame_Generated"/"V3_Road_Reveal_RIFE_2xSlowMotion.mp4"
if not (rife_out.exists() and rife_out.stat().st_size>500000):
    source=ROOT/"IMG_3407.MOV"
    if rife_tool.exists() and source.exists():
        p=run([sys.executable,str(rife_tool),"--source",str(source),"--start","0.4","--duration","4.0",
               "--name","V3_Road_Reveal_RIFE","--width","1280","--height","720"],timeout=1800)
        log("RIFE exit="+str(p.returncode)+" "+p.stdout[-1200:]+" "+p.stderr[-1800:])
        candidate=MORNING/"05_VFX_and_Generative"/"Frame_Generated"/"V3_Road_Reveal_RIFE_2xSlowMotion.mp4"
        if candidate.exists():rife_out=candidate
rife_ok=rife_out.exists() and rife_out.stat().st_size>500000

# 3) Blender titles. If Blender rendering fails, the original NLE title overlays remain as fallback.
intro1=blender_title("THE WAY TO THE CLOUDS","GUWAHATI  /  MEGHALAYA","V3_Title_Cloud_Country","teal")
intro2=blender_title("MONSOON MILES","ROADS  /  RAIN  /  MOUNTAIN AIR","V3_Title_Monsoon_Miles","amber")
def relroot(p):return str(p.resolve().relative_to(ROOT.resolve())).replace("/","\\")
intro1rel=relroot(intro1) if intro1 else None
intro2rel=relroot(intro2) if intro2 else None
riferel=relroot(rife_out) if rife_ok else None

def V(file,start,duration,speed=1.0):return m.V(file,start,duration,speed)
def P(file,duration=3.6):return m.P(file,duration)
cin_segments=[]
if intro1rel:cin_segments.append(V(intro1rel,0,3.0))
cin_segments += [
 V("VID_20260824_235223085.mp4",4.0,5.0),V("VID_20260825_170045871.mp4",1.0,4.7),
 V("IMG_3406.MOV",0.6,5.3),V("IMG_3407.MOV",0.6,6.0,speed=0.84),
 V("IMG_E3069.MOV",52.0,6.5),V("IMG_2983.MOV",8.0,5.2),V("IMG_3287.MOV",0.0,4.2),
 V("IMG_3044.MOV",0.5,5.4),P("IMG_3108.HEIC",3.5),P("IMG_3182.HEIC",3.5),
 P("IMG_3207.HEIC",3.5),P("IMG_3414.HEIC",3.5),P("IMG_3439.HEIC",3.5),
 P("IMG_3445.HEIC",3.5),P("IMG_3501.HEIC",3.5),V("IMG_3517.MOV",0.4,5.2),
 P("IMG_3258.HEIC",3.3),P("IMG_3565.HEIC",3.4),V("IMG_3580.MOV",2.5,5.4),P("IMG_3594.HEIC",4.0)
]
adv_segments=[]
if intro2rel:adv_segments.append(V(intro2rel,0,3.0))
adv_segments += [
 V("IMG_3045.MOV",86.0,7.2),V("IMG_3063.MOV",48.0,6.2,speed=1.08),
 V("IMG_3329.MOV",55.0,6.0),V("IMG_3330.MOV",12.0,5.2),
 V("IMG_E3069.MOV",90.0,6.0), 
 V(riferel,0,7.7) if riferel else V("IMG_3407.MOV",0.4,6.0,speed=0.82),
 V("IMG_3406.MOV",0.2,6.0),V("IMG_3409.MOV",2.0,5.6,speed=1.12),V("IMG_3315.MOV",6.5,5.6),
 P("IMG_2985.HEIC",3.1),P("IMG_2986.HEIC",3.1),P("IMG_2987.HEIC",3.1),
 P("IMG_3332.HEIC",3.0),P("IMG_3408.HEIC",3.2),P("IMG_3414.HEIC",3.0),
 P("IMG_3421.HEIC",3.0),P("IMG_3485.HEIC",3.2),P("IMG_3508.HEIC",3.0),
 P("IMG_3509.HEIC",3.0),P("IMG_3511.HEIC",3.0)
]
edits=[
 {"id":"V3_01_Between_Clouds_Directors_Cut","type":"long","title":"BETWEEN CLOUD & STONE",
  "subtitle":"A CINEMATIC JOURNEY THROUGH GUWAHATI & MEGHALAYA","tagline":"THE JOURNEY STAYS WITH YOU",
  "style":"cinematic","music":"Vastness","music_volume":0.54,"ambient_volume":0.28,
  "width":1920,"height":1080,"fps":24,"crossfade":0.46,"transition":"fade","blender_intro":bool(intro1rel),"segments":cin_segments},
 {"id":"V3_02_Monsoon_Miles_Adventure_Cut","type":"long","title":"MONSOON MILES",
  "subtitle":"ROADS / RAIN / MOUNTAIN AIR","tagline":"TAKE THE LONG WAY",
  "style":"adventure","music":"Forest_Walk","music_volume":0.57,"ambient_volume":0.30,
  "width":1920,"height":1080,"fps":24,"crossfade":0.32,"transition":"smoothleft","blender_intro":bool(intro2rel),"segments":adv_segments}
]
# Two companion vertical cuts. Full-fit sharp foreground plus blurred fill keeps wide-shot subjects in frame.
short1={"id":"V3_S01_Cloud_Country_Short","type":"short","title":"CLOUD COUNTRY","subtitle":"A LITTLE MEGHALAYA MAGIC",
 "tagline":"FOLLOW THE CLOUDS","style":"cinematic","music":"Vastness","music_volume":0.52,"ambient_volume":0.18,
 "width":1080,"height":1920,"fps":30,"crossfade":0.18,"transition":"fade",
 "blender_intro":bool(intro1rel),"segments":[]
}
short1["segments"] = ([V(intro1rel,0,3.0)] if intro1rel else []) + [
 V("IMG_3406.MOV",0.6,3.2),V("IMG_3407.MOV",0.6,3.3),V("IMG_E3069.MOV",52,3.5),
 V("IMG_3287.MOV",0,3.0),P("IMG_3108.HEIC",2.7),P("IMG_3439.HEIC",2.7),
 P("IMG_3501.HEIC",2.7),V("IMG_3580.MOV",2.5,3.3)]
short2={"id":"V3_S02_Monsoon_In_Motion_Short","type":"short","title":"MONSOON IN MOTION","subtitle":"MEGHALAYA / INDIA",
 "tagline":"TAKE THE LONG WAY","style":"adventure","music":"Epical_Drums_01","music_volume":0.58,"ambient_volume":0.20,
 "width":1080,"height":1920,"fps":30,"crossfade":0.16,"transition":"smoothleft",
 "blender_intro":bool(intro2rel),"segments":[]}
short2["segments"]=([V(intro2rel,0,3.0)] if intro2rel else []) + [
 V("IMG_3045.MOV",86,3.2),V("IMG_3063.MOV",48,3.0),V("IMG_3329.MOV",55,3.0),
 V(riferel,0,4.4) if riferel else V("IMG_3407.MOV",0.4,3.5),
 V("IMG_3406.MOV",0.2,3.1),P("IMG_3408.HEIC",2.7),P("IMG_3485.HEIC",2.7)]
edits.extend([short1,short2])

# Override title text on the first Blender-generated clip (avoid duplicate typography).
old_title=m.title_filter
def title_filter(edit,seg_index,seg_dur,first=False,last=False):
    if first and seg_index==0 and edit.get("blender_intro"):return ""
    return old_title(edit,seg_index,seg_dur,first=first,last=last)
m.title_filter=title_filter

# Vertical social treatment: preserve the entire landscape frame as a sharp central image,
# with a softly blurred, darkened full-bleed background rather than destructive center-cropping.
old_seg_filter=m.segment_filter
def segment_filter(seg,idx,edit,meta,first,last,output_dur):
    if edit["type"]!="short":
        return old_seg_filter(seg,idx,edit,meta,first,last,output_dur)
    W,H,FPS=edit["width"],edit["height"],edit["fps"]
    if seg["kind"]=="video" and meta.get("transfer")=="arib-std-b67":
        color=("zscale=transferin=arib-std-b67:primariesin=bt2020:matrixin=bt2020nc:rangein=tv:transfer=linear:npl=203,"
               "format=gbrpf32le,zscale=primaries=bt709,tonemap=hable:desat=2,"
               "zscale=transfer=bt709:primaries=bt709:matrix=bt709:range=tv,format=yuv420p")
    else:color="format=yuv420p"
    tag=f"{idx}"
    filters=[
      f"[{idx}:v]{color},split=2[bg{tag}][fg{tag}]",
      f"[bg{tag}]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=24:12,eq=brightness=-0.23:saturation=0.76[bgf{tag}]",
      f"[fg{tag}]scale={W}:{H}:force_original_aspect_ratio=decrease[fgf{tag}]",
      f"[bgf{tag}][fgf{tag}]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={FPS},format=yuv420p,{m.STYLE[edit['style']]}[v{idx}]"
    ]
    title=m.title_filter(edit,idx,output_dur,first=first,last=last)
    if title:filters[-1]=filters[-1].replace(f"[v{idx}]",","+title+f"[v{idx}]")
    return ";".join(filters)

m.segment_filter=segment_filter
m.EDITS=edits
m.make_luts()
# Preflight only the selected source assets rather than probing the whole camera roll again.
preflight={}
all_sources=[]
for e in edits:
    for seg in e["segments"]:
        src=m.find_asset(seg)
        if not src.exists():
            log("SOURCE_MISSING "+str(src));continue
        if seg["kind"]=="video" and str(src) not in preflight:
            preflight[str(src)]=m.probe_video(src)
        all_sources.append({"edit":e["id"],"kind":seg["kind"],"file":str(src),"start":seg.get("start",0),
                            "duration":seg["duration"],"speed":seg.get("speed",1.0)})
# Reject edit plans with clips that go out of source bounds; the renderer will also enforce this.
for e in edits:
    valid=0
    for seg in e["segments"]:
        src=m.find_asset(seg)
        if not src.exists():continue
        if seg["kind"]=="video":
            md=preflight[str(src)]
            if seg["start"]<0 or seg["start"]>=md["duration"]-0.1:continue
            if seg["start"]+seg["duration"]*seg.get("speed",1.0)>md["duration"]+0.01:continue
        valid+=1
    if valid<3:raise RuntimeError("Fewer than 3 valid shots in "+e["id"])
    log("PREFLIGHT "+e["id"]+" valid_segments="+str(valid))

# Render a separate copy of the edit decisions. Never overwrite the earlier Morning V2 masters.
(BASE/"01_Edit_Decisions"/"V3_edit_decisions.json").write_text(json.dumps(edits,indent=2,ensure_ascii=False),encoding="utf-8")
(BASE/"01_Edit_Decisions"/"V3_source_manifest.json").write_text(json.dumps(all_sources,indent=2,ensure_ascii=False),encoding="utf-8")

render_results=[]
for edit in edits:
    log("RENDER_START "+edit["id"])
    result=m.render_edit(edit,preflight,force=True)
    render_results.append(result);log("RENDER_RESULT "+json.dumps(result,ensure_ascii=False))
    if not result.get("ok"):raise RuntimeError("Render failed for "+edit["id"]+": "+json.dumps(result,ensure_ascii=False))

# Export NLE interchange referencing the ORIGINAL source files / RIFE insert, not flattened final masters.
def write_fcpxml(edit,path):
    fps=int(edit["fps"]);frame=Fraction(1,fps)
    total=sum(Fraction(str(s["duration"])) for s in edit["segments"])
    root=ET.Element("fcpxml",{"version":"1.10"})
    resources=ET.SubElement(root,"resources")
    fmt=ET.SubElement(resources,"format",{"id":"r1","name":f"FFVideoFormat{edit['width']}x{edit['height']}p{fps}","frameDuration":f"1/{fps}s",
       "width":str(edit["width"]),"height":str(edit["height"]),"colorSpace":"1-1-1 (Rec. 709)"})
    refs={};rid=2
    for s in edit["segments"]:
        file=m.find_asset(s).resolve()
        key=str(file).casefold()
        if key not in refs:
            ref=f"r{rid}";rid+=1;refs[key]=ref
            srcdur=preflight[str(file)]["duration"] if s["kind"]=="video" else 3600.0
            attrs={"id":ref,"name":file.name,"start":"0s","duration":f"{max(srcdur,3600 if s['kind']=='photo' else srcdur):.6f}s",
                   "hasVideo":"1","format":"r1"}
            if s["kind"]=="video" and preflight[str(file)]["audio"]:attrs["hasAudio"]="1";attrs["audioSources"]="1";attrs["audioChannels"]="2";attrs["audioRate"]="48k"
            asset=ET.SubElement(resources,"asset",attrs)
            ET.SubElement(asset,"media-rep",{"kind":"original-media","src":file.as_uri()})
    library=ET.SubElement(root,"library")
    event=ET.SubElement(library,"event",{"name":edit["id"]})
    project=ET.SubElement(event,"project",{"name":edit["title"]})
    seqdur=sum(Fraction(str(s["duration"])) for s in edit["segments"])
    sequence=ET.SubElement(project,"sequence",{"format":"r1","duration":f"{float(seqdur):.6f}s","tcStart":"0s","tcFormat":"NDF","audioLayout":"stereo","audioRate":"48k"})
    spine=ET.SubElement(sequence,"spine");offset=Fraction(0,1)
    for s in edit["segments"]:
        file=m.find_asset(s).resolve();key=str(file).casefold()
        dur=Fraction(str(s["duration"]))
        start=Fraction(str(s.get("start",0)))
        attrs={"name":file.name,"ref":refs[key],"offset":f"{float(offset):.6f}s","start":f"{float(start):.6f}s","duration":f"{float(dur):.6f}s"}
        if s["kind"]=="video" and preflight[str(file)]["audio"]:attrs["audioRole"]="dialogue"
        ET.SubElement(spine,"asset-clip",attrs)
        offset+=dur
    ET.indent(root,space="  ")
    ET.ElementTree(root).write(path,encoding="utf-8",xml_declaration=True)
    return path

for e in edits:
    if e["type"]=="long":dest=BASE/"04_NLE_Interchange"/"DaVinci_Resolve"/(e["id"]+".fcpxml")
    else:dest=BASE/"04_NLE_Interchange"/"DaVinci_Resolve"/(e["id"]+".fcpxml")
    write_fcpxml(e,dest)

# Full file-level QC, black/silence checks, and four-frame review stills.
ff=m.FF;fp=m.FP
qc=[]
for result in render_results:
    f=Path(result["path"])
    probe=run([str(fp),"-v","error","-show_entries","format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,color_primaries,color_transfer,color_space,sample_rate,channels","-of","json",str(f)],timeout=90)
    data=json.loads(probe.stdout);v=next(x for x in data["streams"] if x["codec_type"]=="video")
    a=next((x for x in data["streams"] if x["codec_type"]=="audio"),None)
    dec=run([str(ff),"-hide_banner","-v","error","-i",str(f),"-f","null","-"],timeout=900)
    analysis=run([str(ff),"-hide_banner","-nostats","-i",str(f),"-vf","blackdetect=d=1.5:pix_th=0.10","-af","silencedetect=noise=-50dB:d=1.5","-f","null","-"],timeout=900)
    samples=[]
    duration=float(data.get("format",{}).get("duration",0))
    for j,frac in enumerate((0.12,0.38,0.64,0.88),1):
        jpg=BASE/"05_QC"/"Review_Frames"/(f.stem+f"_f{j}.jpg")
        r=run([str(ff),"-hide_banner","-loglevel","error","-ss",str(duration*frac),"-i",str(f),"-frames:v","1","-vf","scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2","-q:v","4","-y",str(jpg)],timeout=90)
        if jpg.exists():samples.append(str(jpg))
    qc.append({"file":str(f),"bytes":f.stat().st_size,"duration_s":duration,
      "resolution":[v.get("width"),v.get("height")],"fps":v.get("avg_frame_rate"),"video_codec":v.get("codec_name"),
      "audio_codec":a.get("codec_name") if a else None,"audio_present":bool(a),
      "color":{"primaries":v.get("color_primaries"),"transfer":v.get("color_transfer"),"matrix":v.get("color_space")},
      "full_decode_pass":dec.returncode==0 and not dec.stderr.strip(),
      "black_detect_log":analysis.stderr[:1800],"silence_detect_log":analysis.stderr[-1800:],"review_frames":samples})
qcpass=all(x["full_decode_pass"] and x["audio_present"] for x in qc)
(BASE/"05_QC"/"v3_full_qc.json").write_text(json.dumps(qc,indent=2,ensure_ascii=False),encoding="utf-8")
# Composite review contact sheet.
from PIL import Image,ImageDraw
frames=[]
for row in qc:
    ims=[]
    for p in row["review_frames"]:
        try:ims.append(Image.open(p).convert("RGB"))
        except:pass
    frames.append((row["file"],ims))
sheet=Image.new("RGB",(4*490,max(1,len(frames))*300),(14,18,22));draw=ImageDraw.Draw(sheet)
for ri,(name,ims) in enumerate(frames):
    draw.text((8,ri*300+3),Path(name).name,fill=(245,245,240))
    for ci,im in enumerate(ims[:4]):
        im.thumbnail((480,270));sheet.paste(im,(ci*490+5,ri*300+24))
sheet.save(BASE/"05_QC"/"v3_contact_sheet.jpg",quality=92)

report={"status":"PASS" if qcpass else "QC_REVIEW_REQUIRED","workspace":str(BASE),
 "generated_at":datetime.now().astimezone().isoformat(),"rife_insert":str(rife_out) if rife_ok else None,
 "blender_titles":[str(x) for x in (intro1,intro2) if x],
 "renders":render_results,"qc":qc,"all_full_decodes_passed":qcpass,
 "nle_fcpxml":[str(BASE/"04_NLE_Interchange"/"DaVinci_Resolve"/(e["id"]+".fcpxml")) for e in edits],
 "next_stage":"Import FCPXML source-cut timelines into new Resolve projects; grade/finishing pass and Premiere XMEML import"}
REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
log("V3_PRODUCTION_COMPLETE "+json.dumps({"qc":qcpass,"renders":len(render_results),"rife":rife_ok,"blender_titles":[bool(intro1),bool(intro2)]}))
if not qcpass:raise RuntimeError("One or more V3 outputs failed technical QC; inspect v3_full_qc.json")
print(json.dumps(report,indent=2,ensure_ascii=False)[:28000])
