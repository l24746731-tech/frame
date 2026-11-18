import os,sys,json,traceback,time
from pathlib import Path
from datetime import datetime
report=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\10_Cinematic_Studio_V3\06_Reports\resolve_native_import.json")
log=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\10_Cinematic_Studio_V3\06_Reports\resolve_native_import.log")
def write(s):
 with log.open("a",encoding="utf-8") as f:f.write(str(s)+"\n")
 print(s,flush=True)
out={"started":datetime.now().astimezone().isoformat(),"status":"starting"}
try:
 api=Path(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
 os.environ["RESOLVE_SCRIPT_API"]=str(api.parent)
 os.environ["RESOLVE_SCRIPT_LIB"]=r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
 os.environ["PYTHONPATH"]=str(api)
 if str(api) not in sys.path:sys.path.insert(0,str(api))
 write("Importing DaVinciResolveScript via "+str(api))
 import DaVinciResolveScript as dvr
 resolve=dvr.scriptapp("Resolve")
 if not resolve:raise RuntimeError("scriptapp('Resolve') did not connect. Launch Resolve before import.")
 out["resolve_version"]=resolve.GetVersionString()
 pm=resolve.GetProjectManager()
 if not pm:raise RuntimeError("Resolve project manager unavailable")
 try:pm.SaveProject()
 except:pass
 name="Morning_V3_Directors_Cut_20261117"
 project=pm.CreateProject(name)
 if not project:
  name="Morning_V3_Directors_Cut_20261117b"
  project=pm.CreateProject(name)
 if not project:raise RuntimeError("Could not create a new Resolve project.")
 out["project"]=name
 settings={}
 for k,v in {"timelineResolutionWidth":"1920","timelineResolutionHeight":"1080","timelineFrameRate":"24","timelinePlaybackFrameRate":"24","colorScienceMode":"davinciYRGBColorManaged","isAutoColorManage":"1","colorSpaceOutput":"Rec.709 Gamma 2.4"}.items():
  try:settings[k]={"set":project.SetSetting(k,v),"read":project.GetSetting(k)}
  except Exception as e:settings[k]={"error":repr(e)}
 out["settings"]=settings
 mp=project.GetMediaPool()
 folder=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\10_Cinematic_Studio_V3\04_NLE_Interchange\DaVinci_Resolve")
 xmls=sorted(folder.glob("FINAL_*.fcpxml"))
 if len(xmls)!=4:raise RuntimeError("Four FCPXML cutlists expected; found "+str(len(xmls)))
 timelines=[]
 for f in xmls:
  row={"file":f.name}
  try:
   t=mp.ImportTimelineFromFile(str(f),{"timelineName":f.stem,"importSourceClips":True,"importMarkers":True})
   if not t:t=mp.ImportTimelineFromFile(str(f),{})
   if not t:raise RuntimeError("ImportTimelineFromFile returned empty timeline.")
   row["imported"]=True;row["name"]=t.GetName()
   try:row["video_track_1_items"]=len(t.GetItemListInTrack("video",1) or [])
   except Exception as e:row["video_error"]=repr(e)
   try:row["audio_track_1_items"]=len(t.GetItemListInTrack("audio",1) or [])
   except Exception as e:row["audio_error"]=repr(e)
  except Exception as e:row["imported"]=False;row["error"]=repr(e)
  timelines.append(row);write("TIMELINE "+json.dumps(row,ensure_ascii=False))
 pm.SaveProject()
 native=folder/"Native_Project";native.mkdir(parents=True,exist_ok=True)
 drp=native/(name+".drp")
 try:exp=pm.ExportProject(name,str(drp),True)
 except Exception as e:exp={"error":repr(e)}
 out.update({"timelines":timelines,"export":exp,"drp":str(drp),"drp_exists":drp.exists(),"drp_bytes":drp.stat().st_size if drp.exists() else 0})
 out["status"]="PASS" if len(timelines)==4 and all(x.get("imported") for x in timelines) and drp.exists() else "PARTIAL"
except Exception as e:
 out["status"]="FAILED";out["error"]=repr(e);out["traceback"]=traceback.format_exc()
write(json.dumps(out,indent=2,ensure_ascii=False))
report.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
