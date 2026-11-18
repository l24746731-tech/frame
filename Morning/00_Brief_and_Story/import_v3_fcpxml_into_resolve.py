import os,sys,json,time,traceback
from pathlib import Path
from datetime import datetime
HOME=Path.home()
ROOT=Path(r"C:\davinci ai\_VideoProductionStudio\Morning")
BASE=ROOT/"10_Cinematic_Studio_V3"
FCP=BASE/"04_NLE_Interchange"/"DaVinci_Resolve"
OUT=BASE/"04_NLE_Interchange"/"DaVinci_Resolve"/"Native_Project"
OUT.mkdir(parents=True,exist_ok=True)
LOG=BASE/"06_Reports"/"resolve_native_import.json"
env=os.environ.copy()
env.update({
 "RESOLVE_SCRIPT_API":r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting",
 "RESOLVE_SCRIPT_LIB":r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll",
 "PYTHONPATH":r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules"
})
try:
 import DaVinciResolveScript as dvr
except Exception as e:
 report={"status":"FAILED","stage":"import_module","error":repr(e)}
 LOG.write_text(json.dumps(report,indent=2),encoding="utf-8");print(json.dumps(report));raise SystemExit(1)
resolve=dvr.scriptapp("Resolve")
if not resolve:
 report={"status":"FAILED","stage":"connect","error":"DaVinci Resolve scripting app did not attach. Launch Resolve and retry."}
 LOG.write_text(json.dumps(report,indent=2),encoding="utf-8");print(json.dumps(report));raise SystemExit(1)
pm=resolve.GetProjectManager()
if not pm:raise RuntimeError("Resolve returned no project manager")
name="Morning_V3_Directors_Cut_20261117"
project=pm.CreateProject(name)
if not project:
 report={"status":"FAILED","stage":"create_project","error":"Could not create a new Resolve project; existing project was not changed."}
 LOG.write_text(json.dumps(report,indent=2),encoding="utf-8");print(json.dumps(report));raise SystemExit(1)
report={"status":"IMPORTING","project":name,"resolve_version":resolve.GetVersionString(),"timelines":[],"created_at":datetime.now().astimezone().isoformat()}
# Configure a 1080p 24fps baseline; imported FCPXML sequence format may override per-timeline canvas/frame rate.
settings={
 "timelineResolutionWidth":"1920","timelineResolutionHeight":"1080",
 "timelineFrameRate":"24","timelinePlaybackFrameRate":"24",
 "colorScienceMode":"davinciYRGBColorManaged","isAutoColorManage":"1",
 "colorSpaceOutput":"Rec.709 Gamma 2.4"
}
report["settings"]={}
for k,v in settings.items():
 try:report["settings"][k]={"result":project.SetSetting(k,v),"readback":project.GetSetting(k)}
 except Exception as e:report["settings"][k]={"error":repr(e)}
mp=project.GetMediaPool()
if not mp:raise RuntimeError("Project Media Pool unavailable")
xmls=sorted(FCP.glob("FINAL_*.fcpxml"))
if len(xmls)!=4:
 raise RuntimeError(f"Expected 4 final FCPXML packages but found {len(xmls)} at {FCP}")
for x in xmls:
 row={"file":x.name,"timeline_name":x.stem}
 try:
  timeline=mp.ImportTimelineFromFile(str(x),{"timelineName":x.stem,"importSourceClips":True,"importMarkers":True})
  if not timeline:
   timeline=mp.ImportTimelineFromFile(str(x),{})
  if not timeline:raise RuntimeError("ImportTimelineFromFile returned no timeline")
  row["imported"]=True
  row["timeline_name"]=timeline.GetName()
  try:row["video_track_1_items"]=len(timeline.GetItemListInTrack("video",1) or [])
  except Exception as e:row["track_readback_error"]=repr(e)
  try:row["audio_track_1_items"]=len(timeline.GetItemListInTrack("audio",1) or [])
  except Exception as e:pass
  try:row["duration_frames"]=timeline.GetEndFrame()
  except:pass
 except Exception as e:
  row["imported"]=False;row["error"]=repr(e);traceback.print_exc()
 report["timelines"].append(row)
pm.SaveProject()
drp=OUT/(name+".drp")
try:
 report["export_project"]=pm.ExportProject(name,str(drp),True)
except Exception as e:
 report["export_project_error"]=repr(e)
report["drp"]={"path":str(drp),"exists":drp.exists(),"bytes":drp.stat().st_size if drp.exists() else 0}
report["imported_count"]=sum(bool(x.get("imported")) for x in report["timelines"])
report["total"]=len(report["timelines"])
report["status"]="PASS" if report["imported_count"]==report["total"] and drp.exists() and drp.stat().st_size>1000000 else "PARTIAL"
report["finished_at"]=datetime.now().astimezone().isoformat()
LOG.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(report,indent=2,ensure_ascii=False))
