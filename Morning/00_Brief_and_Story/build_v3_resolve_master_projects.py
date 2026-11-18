import os,sys,json,traceback
from pathlib import Path
from datetime import datetime
api=Path(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
os.environ["RESOLVE_SCRIPT_LIB"]=r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
if str(api) not in sys.path:sys.path.insert(0,str(api))
M=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\10_Cinematic_Studio_V3")
LONG=M/"03_Master_Exports"/"Longform_16x9_Final"
SHORT=M/"03_Master_Exports"/"Shorts_9x16_Final"
NATIVE=M/"04_NLE_Interchange"/"DaVinci_Resolve"/"Native_Project";NATIVE.mkdir(parents=True,exist_ok=True)
out={"created_at":datetime.now().astimezone().isoformat(),"projects":[]}
try:
 import DaVinciResolveScript as dvr
 resolve=dvr.scriptapp("Resolve")
 if not resolve:raise RuntimeError("Resolve API is not attached")
 pm=resolve.GetProjectManager()
 try:pm.SaveProject()
 except:pass
 specs=[
  ("Morning_V3_Landscape_Masters_20261117",LONG,24,1920,1080),
  ("Morning_V3_Shorts_Masters_20261117",SHORT,30,1080,1920)]
 for name,folder,fps,w,h in specs:
  files=sorted(folder.glob("FINAL_*.mp4"))
  if len(files)!=2:raise RuntimeError("Expected two exports in "+str(folder)+" but found "+str(len(files)))
  project=pm.CreateProject(name)
  if not project:raise RuntimeError("Could not create native project "+name)
  for k,v in {"timelineResolutionWidth":str(w),"timelineResolutionHeight":str(h),"timelineFrameRate":str(fps),"timelinePlaybackFrameRate":str(fps),"colorScienceMode":"davinciYRGBColorManaged","isAutoColorManage":"1","colorSpaceOutput":"Rec.709 Gamma 2.4"}.items():
   try:project.SetSetting(k,v)
   except:pass
  mp=project.GetMediaPool()
  imported=mp.ImportMedia([str(f) for f in files])
  if not imported or len(imported)!=len(files):raise RuntimeError("MediaPool import count mismatch for "+name)
  rows=[]
  for f,clip in zip(files,imported):
   tlname=f.stem
   tl=mp.CreateTimelineFromClips(tlname,[clip])
   if not tl:raise RuntimeError("CreateTimelineFromClips failed for "+tlname)
   try:vitems=tl.GetItemListInTrack("video",1) or []
   except:vitems=[]
   try:aitems=tl.GetItemListInTrack("audio",1) or []
   except:aitems=[]
   rows.append({"timeline":tlname,"source":str(f),"video_items":len(vitems),"audio_items":len(aitems),
      "video_names":[x.GetName() for x in vitems],"audio_names":[x.GetName() for x in aitems]})
  pm.SaveProject()
  drp=NATIVE/(name+".drp")
  exported=pm.ExportProject(name,str(drp),True)
  out["projects"].append({"name":name,"fps":fps,"resolution":[w,h],"timelines":rows,"export_result":exported,
    "drp":str(drp),"drp_exists":drp.exists(),"drp_bytes":drp.stat().st_size if drp.exists() else 0})
 out["status"]="PASS" if all(p["drp_exists"] and len(p["timelines"])==2 for p in out["projects"]) else "PARTIAL"
except Exception as e:
 out["status"]="FAILED";out["error"]=repr(e);out["traceback"]=traceback.format_exc()
path=M/"06_Reports"/"resolve_final_master_projects.json"
path.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(out,indent=2,ensure_ascii=False)[:26000])
