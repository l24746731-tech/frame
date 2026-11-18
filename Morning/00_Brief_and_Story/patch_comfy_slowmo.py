from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\run_comfy_slowmo.py")
s=p.read_text(encoding="utf-8")
s=s.replace('     "save_metadata":True\n','     "save_metadata":True,\n     "pingpong":False,\n     "save_output":True\n',1)
p.write_text(s,encoding="utf-8")
print("Added required VHS output flags.")
