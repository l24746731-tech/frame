import sys,json,os,traceback
sys.path.append(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
import DaVinciResolveScript as bmd
r=bmd.scriptapp("Resolve"); pm=r.GetProjectManager(); p=pm.GetCurrentProject()
def methods(o): return [x for x in dir(o) if not x.startswith("_") and callable(getattr(o,x,None))]
out={"version":r.GetVersionString(),"current":p.GetName() if p else None,"pm_methods":methods(pm),"project_methods":methods(p) if p else [],"media_pool_methods":methods(p.GetMediaPool()) if p else [],"timeline_methods":methods(p.GetCurrentTimeline()) if p and p.GetCurrentTimeline() else []}
open(r"C:\davinci ai\_VideoProductionStudio\03_DaVinci_Resolve\api_probe.json","w",encoding="utf-8").write(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items() if k.endswith("_methods")},indent=2))
