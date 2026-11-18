import os, sys, json, traceback
base=r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting"
mods=os.path.join(base,"Modules")
lib=r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
os.environ["RESOLVE_SCRIPT_API"]=base
os.environ["RESOLVE_SCRIPT_LIB"]=lib
os.environ["PATH"]=os.environ.get("PATH","")+";"+os.path.dirname(lib)
sys.path.insert(0,mods)
try:
 import DaVinciResolveScript as bmd
 print("MODULE_OK",bmd,flush=True)
 r=bmd.scriptapp("Resolve")
 print("RESOLVE_OBJECT",repr(r),flush=True)
 if r:
  print("VERSION",r.GetVersionString(),flush=True)
  pm=r.GetProjectManager()
  print("DATABASES",json.dumps(pm.GetDatabaseList()),flush=True)
  print("CURRENT_DB",json.dumps(pm.GetCurrentDatabase()),flush=True)
  p=pm.GetCurrentProject()
  print("CURRENT_PROJECT",p.GetName() if p else None,flush=True)
  print("PROJECTS",json.dumps(pm.GetProjectListInCurrentFolder()),flush=True)
except Exception:
 traceback.print_exc()
