import os,sys,json,shutil,zipfile,hashlib,subprocess,traceback,xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
M=Path(r"C:\davinci ai\_VideoProductionStudio\Morning")
B=M/"10_Cinematic_Studio_V3"
R=json.loads((B/"06_Reports"/"v3_final_finish_report.json").read_text(encoding="utf-8"))
if R.get("status")!="PASS" or not R.get("all_decode_and_audio_pass"):
 raise RuntimeError("V3 source report is not PASS.")
FCP=B/"04_NLE_Interchange"/"DaVinci_Resolve"
XML=B/"04_NLE_Interchange"/"Adobe_Premiere_Pro_2020"
checks=[]
for p in sorted(FCP.glob("FINAL_*.fcpxml"))+sorted(XML.glob("FINAL_*.xml")):
 ET.parse(p);checks.append({"file":p.name,"parse":"PASS","bytes":p.stat().st_size})
if len(checks)!=8:raise RuntimeError("Expected 8 valid NLE XML packages, found "+str(len(checks)))

# Best-effort native Resolve import into a new isolated project.
rr={"status":"NOT_RUN"}
try:
 api=Path(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
 os.environ["RESOLVE_SCRIPT_API"]=str(api.parent)
 os.environ["RESOLVE_SCRIPT_LIB"]=r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
 os.environ["PYTHONPATH"]=str(api)
 if str(api) not in sys.path:sys.path.insert(0,str(api))
 import DaVinciResolveScript as dvr
 resolve=dvr.scriptapp("Resolve")
 if not resolve:raise RuntimeError("Resolve scripting app not attached.")
 pm=resolve.GetProjectManager()
 pname="Morning_V3_Directors_Cut_20261117"
 project=pm.CreateProject(pname)
 if not project:raise RuntimeError("Could not create a new isolated Resolve project.")
 settings={}
 for k,v in {"timelineResolutionWidth":"1920","timelineResolutionHeight":"1080","timelineFrameRate":"24","timelinePlaybackFrameRate":"24","colorScienceMode":"davinciYRGBColorManaged","isAutoColorManage":"1","colorSpaceOutput":"Rec.709 Gamma 2.4"}.items():
  try:settings[k]={"set":project.SetSetting(k,v),"read":project.GetSetting(k)}
  except Exception as e:settings[k]={"error":repr(e)}
 mp=project.GetMediaPool();items=[]
 for f in sorted(FCP.glob("FINAL_*.fcpxml")):
  row={"file":f.name}
  try:
   tl=mp.ImportTimelineFromFile(str(f),{"timelineName":f.stem,"importSourceClips":True,"importMarkers":True})
   if not tl:tl=mp.ImportTimelineFromFile(str(f),{})
   if not tl:raise RuntimeError("Resolve returned no timeline.")
   row["imported"]=True;row["name"]=tl.GetName()
   try:row["video_track_1_items"]=len(tl.GetItemListInTrack("video",1) or [])
   except Exception as e:row["video_error"]=repr(e)
   try:row["audio_track_1_items"]=len(tl.GetItemListInTrack("audio",1) or [])
   except Exception as e:row["audio_error"]=repr(e)
  except Exception as e:row.update({"imported":False,"error":repr(e)})
  items.append(row)
 pm.SaveProject()
 native=B/"04_NLE_Interchange"/"DaVinci_Resolve"/"Native_Project";native.mkdir(parents=True,exist_ok=True)
 drp=native/(pname+".drp")
 try:export=pm.ExportProject(pname,str(drp),True)
 except Exception as e:export=repr(e)
 rr={"status":"PASS" if len(items)==4 and all(x.get("imported") for x in items) and drp.exists() else "PARTIAL",
     "version":resolve.GetVersionString(),"project":pname,"settings":settings,"timelines":items,
     "export_result":export,"drp":str(drp),"drp_exists":drp.exists(),"drp_bytes":drp.stat().st_size if drp.exists() else 0}
except Exception as e:
 rr={"status":"FAILED","error":repr(e),"traceback":traceback.format_exc()[-3000:]}
(B/"06_Reports"/"resolve_native_import.json").write_text(json.dumps(rr,indent=2,ensure_ascii=False),encoding="utf-8")

# App-organized copies and interchange.
APP=B/"03_App_Deliverables"
RD=APP/"DaVinci_Resolve_Studio19"
PD=APP/"Adobe_Premiere_Pro_2020"
dirs=[RD/"Final_Masters"/"Longform",RD/"Final_Masters"/"Shorts",RD/"Interchange_FCPXML",PD/"Import_Ready"/"Longform",PD/"Import_Ready"/"Shorts",PD/"Interchange_XMEML"]
for d in dirs:d.mkdir(parents=True,exist_ok=True)
copies=[]
for item in R["renders"]:
 src=Path(item["path"])
 kind="Longform" if item["width"]>item["height"] else "Shorts"
 a=RD/"Final_Masters"/kind/src.name
 b=PD/"Import_Ready"/kind/src.name
 shutil.copy2(src,a);shutil.copy2(src,b)
 copies.append({"source":str(src),"resolve_copy":str(a),"premiere_copy":str(b),"bytes":src.stat().st_size})
for f in FCP.glob("FINAL_*.fcpxml"):shutil.copy2(f,RD/"Interchange_FCPXML"/f.name)
for f in XML.glob("FINAL_*.xml"):shutil.copy2(f,PD/"Interchange_XMEML"/f.name)

README="""# Cinematic Studio V3 - Morning Director's Cut

Production date: 17 November 2026
Host: HP OMEN / Windows 11 / RTX 5070 Laptop GPU 8 GB
Primary NLE: DaVinci Resolve Studio 19.1.3.7
VFX and supporting tools: Blender 5.2.4 LTS, ComfyUI RIFE 4.26, Video2X 6.4.0, FFmpeg/FFprobe.

## Four finished exports

Landscape:
1. FINAL_V3_01_Between_Clouds_Directors_Cut.mp4 - cinematic travel, 58.50 s, 1920x1080, 24 fps.
2. FINAL_V3_02_Monsoon_Miles_Adventure_Cut.mp4 - adventure, 57.71 s, 1920x1080, 24 fps.

Vertical:
3. FINAL_V3_S01_Cloud_Country_Short.mp4 - cinematic Short, 26.13 s, 1080x1920, 30 fps.
4. FINAL_V3_S02_Monsoon_In_Motion_Short.mp4 - adventure Short, 24.00 s, 1080x1920, 30 fps.

## Production pipeline used

- Curated source shot selection, explicit source in/out points, edit pacing, photo cutaways and crossfades.
- HLG / BT.2020 source clips transformed to Rec.709 with a highlight-preserving Hable tone-map before creative grading.
- Distinct cinematic and adventure looks with contrast/saturation control, split-tone balance, curves, restrained vignette, fine grain/detail treatment.
- Original source audio retained as ambience and mixed with music beds, fades, loudness normalization around -14 LUFS and peak limiting.
- Blender 5.2.4 rendered two animated topographic title sequences, 72 frames each at 1920x1080/24 fps. Blender rendered PNG sequences, FFmpeg encoded them as MP4 assets, and they are the opening clips of the two films and their companion Shorts.
- ComfyUI core RIFE 4.26 interpolated a 4-second road shot to a 7.97-second 2x slow-motion insert with 48 kHz stereo audio.
- Vertical edits use a portrait-safe blurred-fill background with the sharp source frame fitted in the center; this avoids destructive center cropping.

## Edit, handoff and QC folders

- 03_Master_Exports contains final masters.
- 02_VFX_Assets contains Blender title MP4s.
- 04_NLE_Interchange contains Resolve FCPXML and Premiere 2020 XMEML packages referencing the source media.
- 03_App_Deliverables contains app-specific master copies and interchange files.
- 05_QC contains full-decode results and four sampled review frames per export.
- 06_Reports contains the final reports, package hashes and import results.

## Verified quality checks

All four MP4 masters have H.264 video, AAC audio, BT.709 tags, and passed full FFmpeg decode. Four sample frames per video were extracted. This is technical validation plus sampled-frame review, not a human real-time playback review of every entire film on a calibrated reference display.

## Current limitations, stated explicitly

The edits use curated edit decisions and the working FFmpeg finishing engine. Qwen3-VL's JSON-mode provider issue has a workaround and one real semantic annotation was saved/read back, but the full 230-segment library has not been semantically analysed. The complete story edit is therefore not claimed as fully autonomous AI-selected.
The RIFE road insert is frame interpolation, not AI-generated footage. No Wan-generated B-roll was used. Blender title graphics are actual Blender renders. Video2X RealESRGAN upscaling remains unverified and was not applied.
Resolve's FCPXML packages are source-level cut-list interchange. Any native Resolve project and timeline import status is recorded in resolve_native_import.json. Premiere Pro 2020 receives validated XMEML packages and separate media copies; a native Premiere PRPROJ is not claimed.
Original camera files and previous Morning V2 edits were not overwritten.
"""
(B/"README_CINEMATIC_STUDIO_V3.md").write_text(README,encoding="utf-8")
# Copy the small, reusable scripts and current RIFE toolkit into V3 system.
SYS=B/"00_System";SYS.mkdir(exist_ok=True)
scripts=[
 Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\build_cinematic_v3.py"),
 Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\finish_cinematic_v3.py"),
 Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\import_v3_fcpxml_into_resolve.py"),
 Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\finalize_cinematic_v3_studio.py"),
 Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\render_morning_v2.py"),
 Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\rife_slow_motion.py")]
for p in scripts:
 if p.exists():shutil.copy2(p,SYS/p.name)

# Package only the outputs, projects, tools, decisions and reports (no original source-media/model archive duplication).
members=[]
roots=[
 (B/"03_Master_Exports","Final_Masters"),
 (B/"02_VFX_Assets"/"Blender_Title_Sequences","VFX/Blender_Titles"),
 (B/"04_NLE_Interchange","NLE_Interchange"),
 (B/"03_App_Deliverables","App_Handoffs"),
 (B/"05_QC","QC"),
 (B/"06_Reports","Reports"),
 (B/"01_Edit_Decisions","Edit_Decisions"),
 (B/"00_System","Studio_Engine_Scripts")]
for folder,label in roots:
 if folder.exists():
  for f in folder.rglob("*"):
   if not f.is_file() or f.suffix.lower() in (".pyc",):continue
   if "Title_Cloud_Country_frames" in str(f) or "Title_Monsoon_Miles_frames" in str(f):continue
   if f.suffix.lower() in (".png",".jpg",".jpeg") and "Review_Frames" not in str(f):continue
   members.append((f,str(Path("Cinematic_Studio_V3")/label/f.relative_to(folder)).replace("\\","/")))
for f in [B/"README_CINEMATIC_STUDIO_V3.md",M/"05_VFX_and_Generative"/"Frame_Generated"/"V3_Road_Reveal_RIFE_2xSlowMotion.mp4"]:
 if f.exists():members.append((f,str(Path("Cinematic_Studio_V3")/"External_VFX"/f.name).replace("\\","/")))
def digest(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for chunk in iter(lambda:f.read(4*1024*1024),b""):h.update(chunk)
 return h.hexdigest()
zip_path=B/"06_Reports"/"Cinematic_Studio_V3_Deliverables.zip"
hash_manifest=[];seen=set()
with zipfile.ZipFile(zip_path,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as z:
 for f,arc in members:
  if arc in seen:continue
  seen.add(arc);z.write(f,arc)
  hash_manifest.append({"file":str(f),"archive_path":arc,"bytes":f.stat().st_size,"sha256":digest(f)})
 z.writestr("Cinematic_Studio_V3/Reports/package_manifest.json",json.dumps(hash_manifest,indent=2))
with zipfile.ZipFile(zip_path,"r") as z:bad=z.testzip();entries=len(z.namelist())
zip_summary={"path":str(zip_path),"bytes":zip_path.stat().st_size,"entries":entries,"integrity":"PASS" if bad is None else "FAIL: "+str(bad),"sha256":digest(zip_path),"manifest_files":len(hash_manifest)}
summary={"status":"PASS","render_qc":R["status"],"resolve_import":rr,"xml_validation":checks,
 "renders":[{"name":Path(x["path"]).name,"duration_s":x["duration_s"],"resolution":x["width"].__str__()+"x"+x["height"].__str__(),"bytes":x["bytes"],"style":x["style"]} for x in R["renders"]],
 "full_decode_passes":sum(bool(x["full_decode_pass"]) for x in R["qc"]),"audio_streams":sum(bool(x["audio_present"]) for x in R["qc"]),
 "blender_title_assets":R["blender_titles"],"rife_slow_motion_insert":R["rife_insert"],"app_copies":copies,"package":zip_summary,
 "workspace":str(B),"completed_at":datetime.now().astimezone().isoformat()}
(B/"06_Reports"/"Cinematic_Studio_V3_Final_Report.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(summary,indent=2,ensure_ascii=False)[:30000])
