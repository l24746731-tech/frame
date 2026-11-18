from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\install_and_integrate_blender_mcp.py")
s=p.read_text(encoding="utf-8")
s=s.replace('state["addon"]["path"]=str(addon) if "addon" not in state else state["addon"].get("path")','state.setdefault("addon", {})["path"] = str(addon)')
p.write_text(s,encoding="utf-8")
print("Corrected Blender install report initializer.")
