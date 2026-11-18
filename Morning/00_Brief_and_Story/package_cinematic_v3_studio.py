import json,shutil,zipfile,hashlib,xml.etree.ElementTree as ET,traceback
from pathlib import Path
from datetime import datetime
M=Path(r"C:\davinci ai\_VideoProductionStudio\Morning")
B=M/"10_Cinematic_Studio_V3"
LOG=B/"06_Reports"/"package_build_diagnostic.log"
def note(s):
 with LOG.open("a",encoding="utf-8") as f:f.write(str(s)+"\n")
 print(s,flush=True)
try:
 note("START "+datetime.now().astimezone().isoformat())
 rp=B/"06_Reports"/"v3_final_finish_report.json"
 R=json.loads(rp.read_text(encoding="utf-8"))
 note("REPORT status="+str(R.get("status"))+" key="+str(R.get("all_decode_and_audio_pass")))
 if R.get("status")!="PASS" or not R.get("all_decode_and_audio_pass"):raise RuntimeError("Source final QC report not PASS.")
 FCP=B/"04_NLE_Interchange"/"DaVinci_Resolve"
 XML=B/"04_NLE_Interchange"/"Adobe_Premiere_Pro_2020"
 checks=[]
 for p in sorted(FCP.glob("FINAL_*.fcpxml"))+sorted(XML.glob("FINAL_*.xml")):
  ET.parse(p);checks.append({"file":p.name,"parse":"PASS","bytes":p.stat().st_size})
 note("XML_VALIDATED "+str(len(checks)))
 if len(checks)!=8:raise RuntimeError("Expected 4 FCPXML + 4 XMEML, got "+str(len(checks)))
 APP=B/"03_App_Deliverables";RD=APP/"DaVinci_Resolve_Studio19";PD=APP/"Adobe_Premiere_Pro_2020"
 for p in [RD/"Final_Masters"/"Longform",RD/"Final_Masters"/"Shorts",RD/"Interchange_FCPXML",PD/"Import_Ready"/"Longform",PD/"Import_Ready"/"Shorts",PD/"Interchange_XMEML"]:p.mkdir(parents=True,exist_ok=True)
 copies=[]
 for item in R["renders"]:
  src=Path(item["path"]);kind="Longform" if item["width"]>item["height"] else "Shorts"
  a=RD/"Final_Masters"/kind/src.name;b=PD/"Import_Ready"/kind/src.name
  shutil.copy2(src,a);shutil.copy2(src,b)
  copies.append({"source":str(src),"resolve_copy":str(a),"premiere_copy":str(b),"bytes":src.stat().st_size})
 for f in FCP.glob("FINAL_*.fcpxml"):shutil.copy2(f,RD/"Interchange_FCPXML"/f.name)
 for f in XML.glob("FINAL_*.xml"):shutil.copy2(f,PD/"Interchange_XMEML"/f.name)
 note("APP_HANDOFF_COPIES "+str(len(copies)))
 README="""# Cinematic Studio V3 - Morning Director's Cut

Production date: 17 November 2026
Host: HP OMEN / Windows 11 / RTX 5070 Laptop GPU 8 GB
Primary NLE: DaVinci Resolve Studio 19.1.3.7
Additional VFX: Blender 5.2.4 LTS, ComfyUI RIFE 4.26, Video2X 6.4.0, FFmpeg/FFprobe.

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
- Blender 5.2.4 rendered two animated topographic title sequences, 72 frames each at 1920x1080/24 fps. Blender rendered PNG sequences; FFmpeg encoded them as MP4 assets and they open the related films and Shorts.
- ComfyUI core RIFE 4.26 interpolated a 4-second road shot to a 7.97-second 2x slow-motion insert with 48 kHz stereo audio.
- Vertical edits use a portrait-safe blurred-fill background with a sharp source frame fitted in the center; this avoids destructive center cropping.

## Edit, handoff and QC folders

- 03_Master_Exports contains final masters.
- 02_VFX_Assets contains Blender title MP4s.
- 04_NLE_Interchange contains Resolve FCPXML and Premiere 2020 XMEML packages referencing source media.
- 03_App_Deliverables contains app-specific master copies and interchange files.
- 05_QC contains full-decode results and four sampled review frames per export.
- 06_Reports contains final reports and package hashes.

## Verified quality checks

All four final MP4s have H.264 video, AAC audio, BT.709 tags, and passed full FFmpeg decode. Four sample frames per video were extracted. This is technical validation plus sampled-frame review, not a human real-time playback review of every entire film on a calibrated reference display.

## Current limitations

These edits use curated edit decisions and the FFmpeg Studio Engine. Qwen3-VL's JSON-mode provider issue has a workaround and one real semantic annotation was saved/read back, but the full 230-segment library has not been semantically analysed. The story edits are therefore not claimed as fully autonomous AI-selected.
The RIFE clip is frame interpolation, not generated footage. No Wan-generated B-roll was used. Blender title graphics are actual Blender renders. Video2X RealESRGAN upscaling remains unverified and was not applied.
Resolve receives source-level FCPXML cutlists. Premiere Pro 2020 receives validated XMEML cutlists and separate media copies; no native Premiere PRPROJ is claimed.
Original camera files and the previous Morning V2 masters were not overwritten.
"""
 (B/"README_CINEMATIC_STUDIO_V3.md").write_text(README,encoding="utf-8")
 note("README_WRITTEN")
 SYS=B/"00_System";SYS.mkdir(exist_ok=True)
 scripts=[
  M/"00_Brief_and_Story"/"build_cinematic_v3.py",
  M/"00_Brief_and_Story"/"finish_cinematic_v3.py",
  M/"00_Brief_and_Story"/"import_v3_fcpxml_into_resolve.py",
  M/"00_Brief_and_Story"/"render_morning_v2.py",
  Path(r"C:\Tools\Obscura\VideoProductionStudio\tools\rife_slow_motion.py")]
 copied_scripts=[]
 for p in scripts:
  if p.exists():shutil.copy2(p,SYS/p.name);copied_scripts.append(p.name)
 note("SCRIPTS_COPIED "+str(copied_scripts))
 # ZIP: actual final masters, Blender titles, interchange, app handoffs, sampled QC frames and build scripts.
 members=[];roots=[(B/"03_Master_Exports","Final_Masters"),(B/"02_VFX_Assets"/"Blender_Title_Sequences","Blender_Titles"),
  (B/"04_NLE_Interchange","NLE_Interchange"),(B/"03_App_Deliverables","App_Handoffs"),(B/"05_QC","QC"),
  (B/"06_Reports","Reports"),(B/"01_Edit_Decisions","Edit_Decisions"),(SYS,"Studio_Engine_Scripts")]
 for folder,label in roots:
  if folder.exists():
   for f in folder.rglob("*"):
    if not f.is_file() or f.suffix.lower()==".pyc":continue
    if "Title_Cloud_Country_frames" in str(f) or "Title_Monsoon_Miles_frames" in str(f):continue
    if f.suffix.lower() in (".png",".jpg",".jpeg") and "Review_Frames" not in str(f):continue
    members.append((f,str(Path("Cinematic_Studio_V3")/label/f.relative_to(folder)).replace("\\","/")))
 for f in [B/"README_CINEMATIC_STUDIO_V3.md",M/"05_VFX_and_Generative"/"Frame_Generated"/"V3_Road_Reveal_RIFE_2xSlowMotion.mp4"]:
  if f.exists():members.append((f,str(Path("Cinematic_Studio_V3")/"External_VFX"/f.name).replace("\\","/")))
 def digest(p):
  h=hashlib.sha256()
  with p.open("rb") as f:
   for c in iter(lambda:f.read(4*1024*1024),b""):h.update(c)
  return h.hexdigest()
 zp=B/"06_Reports"/"Cinematic_Studio_V3_Deliverables.zip"
 manifest=[];seen=set()
 with zipfile.ZipFile(zp,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as z:
  for f,arc in members:
   if arc in seen:continue
   seen.add(arc);z.write(f,arc);manifest.append({"path":str(f),"archive_path":arc,"bytes":f.stat().st_size,"sha256":digest(f)})
  z.writestr("Cinematic_Studio_V3/Reports/package_manifest.json",json.dumps(manifest,indent=2))
 with zipfile.ZipFile(zp) as z:bad=z.testzip();n=len(z.namelist())
 pkg={"path":str(zp),"bytes":zp.stat().st_size,"entries":n,"integrity":"PASS" if bad is None else "FAIL: "+str(bad),"sha256":digest(zp),"manifest_count":len(manifest)}
 summary={"status":"PASS","render_qc":"PASS","renders":R["renders"],
  "decode_passes":sum(bool(x.get("full_decode_pass")) for x in R["qc"]),
  "audio_streams":sum(bool(x.get("audio_present")) for x in R["qc"]),
  "xml_validation":checks,"app_handoff_copies":copies,
  "blender_titles":R["blender_titles"],"rife_insert":R["rife_insert"],
  "resolve_interchange":"4 FCPXML packages; native Resolve project import tested separately",
  "premiere_interchange":"4 validated XMEML packages; no native PRPROJ claimed",
  "package":pkg,"workspace":str(B),"completed_at":datetime.now().astimezone().isoformat()}
 (B/"06_Reports"/"Cinematic_Studio_V3_Final_Report.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding="utf-8")
 note("DONE "+json.dumps({"package":pkg,"summary":str(B/"06_Reports"/"Cinematic_Studio_V3_Final_Report.json")}))
 print(json.dumps(summary,indent=2,ensure_ascii=False)[:26000])
except Exception as e:
 note("ERROR "+repr(e));note(traceback.format_exc());raise
