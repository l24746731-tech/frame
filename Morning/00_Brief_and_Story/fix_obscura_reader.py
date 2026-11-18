from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\obscura_research_vfx.py")
s=p.read_text(encoding="utf-8")
s=s.replace('text=True,encoding="utf-8",bufsize=1','text=True,encoding="utf-8",errors="replace",bufsize=1')
p.write_text(s,encoding="utf-8")
print("Configured replacement for non-UTF8 browser output.")
