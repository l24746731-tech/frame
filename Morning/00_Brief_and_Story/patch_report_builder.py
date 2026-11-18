from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\build_final_report_and_package.py")
s=p.read_text(encoding="utf-8")
s=s.replace('read_text(encoding="utf-8")','read_text(encoding="utf-8-sig")')
p.write_text(s,encoding="utf-8")
print("JSON readers now accept UTF-8 BOM.")
