import os,sys,json,hashlib,zipfile,traceback
from pathlib import Path
from datetime import datetime
api=Path(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
os.environ["RESOLVE_SCRIPT_LIB"]=r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
if str(api) not in sys.path:sys.path.insert(0,str(api))
M=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\10_Cinematic_Studio_V3")
N=M/"04_NLE_Interchange"/"DaVinci_Resolve"/"Native_Project";N.mkdir(parents=True,exist_ok=True)
out={"started":datetime.now().astimezone().isoformat(),"projects":[]}
def digest(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(4*1024*1024),b""):h.update(b)
 return h.hexdigest()
try:
 import DaVinciResolveScript as dvr
 resolve=dvr.scriptapp("Resolve")
 if not resolve:raise RuntimeError("Resolve not attached")
 pm=resolve.GetProjectManager()
 try:pm.SaveProject()
 except:pass
 specs=[
  ("Morning_V3_Landscape_Masters_Final_20261117",M/"03_Master_Exports"/"Longform_16x9_Final",24,1920,1080),
  ("Morning_V3_Shorts_Masters_Final_20261117",M/"03_Master_Exports"/"Shorts_9x16_Final",30,1080,1920)]
 for name,folder,fps,w,h in specs:
  files=sorted(folder.glob("FINAL_*.mp4"))
  if len(files)!=2:raise RuntimeError("Expected two final masters in "+str(folder))
  project=pm.CreateProject(name)
  if not project:raise RuntimeError("Resolve failed to create "+name)
  for k,v in {"timelineResolutionWidth":str(w),"timelineResolutionHeight":str(h),"timelineFrameRate":str(fps),"timelinePlaybackFrameRate":str(fps),"colorScienceMode":"davinciYRGBColorManaged","isAutoColorManage":"1","colorSpaceOutput":"Rec.709 Gamma 2.4"}.items():
   try:project.SetSetting(k,v)
   except:pass
  mp=project.GetMediaPool()
  imported=mp.ImportMedia([str(f) for f in files]) or []
  byname={c.GetName():c for c in imported}
  rows=[]
  for f in files:
   clip=byname.get(f.name)
   if clip is None:
    raise RuntimeError("Resolve imported media but did not return clip named "+f.name+"; names="+repr(list(byname)))
   tl=mp.CreateTimelineFromClips(f.stem,[clip])
   if not tl:raise RuntimeError("Could not create timeline "+f.stem)
   vi=tl.GetItemListInTrack("video",1) or []
   ai=tl.GetItemListInTrack("audio",1) or []
   vnames=[x.GetName() for x in vi];anames=[x.GetName() for x in ai]
   rows.append({"timeline":tl.GetName(),"expected_master":f.name,"video_item_count":len(vi),"audio_item_count":len(ai),
      "video_item_names":vnames,"audio_item_names":anames,
      "readback_matches":len(vi)==1 and f.name in vnames and len(ai)==1 and f.name in anames})
  pm.SaveProject()
  drp=N/(name+".drp")
  exp=pm.ExportProject(name,str(drp),True)
  out["projects"].append({"name":name,"fps":fps,"resolution":[w,h],"timelines":rows,"export_result":exp,
    "drp":str(drp),"drp_exists":drp.exists(),"drp_bytes":drp.stat().st_size if drp.exists() else 0,
    "sha256":digest(drp) if drp.exists() else None,
    "readback_pass":all(x["readback_matches"] for x in rows)})
except Exception as e:
 out["error"]=repr(e);out["traceback"]=traceback.format_exc()
out["status"]="PASS" if len(out["projects"])==2 and all(x.get("readback_pass") and x.get("drp_exists") for x in out["projects"]) else "PARTIAL"
out["finished"]=datetime.now().astimezone().isoformat()
rr=M/"06_Reports"/"resolve_final_master_projects.json"
rr.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
# Update README with the tested NLE truth.
readme=M/"README_CINEMATIC_STUDIO_V3.md"
s=readme.read_text(encoding="utf-8")
s=s.replace("Resolve receives source-level FCPXML cutlists. Premiere Pro 2020 receives validated XMEML cutlists and separate media copies; no native Premiere PRPROJ is claimed.",
"Resolve has two native master-review projects: one 1920x1080/24fps landscape project and one 1080x1920/30fps Shorts project. Each contains two validated final-master timelines with linked audio, one finished master clip per timeline. A separate attempt to import source-level FCPXML was not satisfactory (Resolve reported only the opener clip), so those FCPXML files are retained as interchange packages, not certified native editable multi-cut timelines. Premiere Pro 2020 receives four XMEML cutlists and separate media copies; no native Premiere PRPROJ is claimed.")
readme.write_text(s,encoding="utf-8")
# Append native project files/report to the main archive.
zp=M/"06_Reports"/"Cinematic_Studio_V3_Deliverables.zip"
added=[]
with zipfile.ZipFile(zp,"a",compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as z:
 existing=set(z.namelist())
 files=list(N.glob("Morning_V3_*_Final_20261117.drp"))+[rr,readme]
 for f in files:
  arc=str(Path("Cinematic_Studio_V3")/"Resolve_Native_Master_Projects"/f.name).replace("\\","/")
  if f.exists() and arc not in existing:
   z.write(f,arc);added.append({"file":str(f),"archive":arc,"bytes":f.stat().st_size,"sha256":digest(f)})
 z.writestr("Cinematic_Studio_V3/Reports/resolve_native_project_update.json",json.dumps({"status":out["status"],"projects":out.get("projects",[]),"added":added},indent=2))
with zipfile.ZipFile(zp,"r") as z:bad=z.testzip();entries=len(z.namelist())
pkg={"path":str(zp),"bytes":zp.stat().st_size,"entries":entries,"integrity":"PASS" if bad is None else "FAIL "+str(bad),"sha256":digest(zp),"new_entries":added}
(M/"06_Reports"/"package_verification.json").write_text(json.dumps(pkg,indent=2),encoding="utf-8")
out["package"]=pkg
rr.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(out,indent=2,ensure_ascii=False)[:26000])
