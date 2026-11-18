from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\10_Cinematic_Studio_V3\00_System\blender_topographic_titles.py")
s=p.read_text(encoding="utf-8-sig")
old="BLENDER_EEVEE_NEXT"
new="BLENDER_EEVEE"
if old not in s: raise SystemExit("Expected old Blender enum not found")
s=s.replace(old,new)
p.write_text(s,encoding="utf-8")
print("PATCHED",old,"->",new,"count",s.count(new))
